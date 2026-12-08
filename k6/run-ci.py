#!/usr/bin/env python3
"""Run the Chirper performance suite sequentially on one Linux runner."""

import argparse
import json
import os
import pathlib
import statistics
import subprocess
import time
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "ci"
COMPOSE = ["docker", "compose", "-f", "compose.yaml", "-f", "compose.ci.yaml"]
VARIANTS = {
    "laravel": ("laravel-db", 28382),
    "fastlara": ("fastlara-db", 28386),
    "symfony": ("symfony-db", 28381),
    "symfony-frankenphp": ("symfony-db", 28389),
    "rust": ("rust-db", 28383),
    "tempest": ("tempest-db", 28385),
}


def run(*args, **kwargs):
    return subprocess.run(args, cwd=ROOT, check=True, text=True, **kwargs)


def compose(*args, **kwargs):
    return run(*COMPOSE, *args, **kwargs)


def container_cgroup(service):
    container = compose("ps", "-q", service, capture_output=True).stdout.strip()
    pid = run("docker", "inspect", "--format", "{{.State.Pid}}", container,
              capture_output=True).stdout.strip()
    return cgroup_for_pid(pid)


def cgroup_for_pid(pid):
    for line in pathlib.Path(f"/proc/{pid}/cgroup").read_text().splitlines():
        if line.startswith("0::"):
            return pathlib.Path("/sys/fs/cgroup") / line[3:].lstrip("/")
    raise RuntimeError("The suite requires cgroup v2")


def cpu_usec(cgroup):
    return int(dict(line.split() for line in (cgroup / "cpu.stat").read_text().splitlines())["usage_usec"])


def memory_mib(cgroup):
    return int((cgroup / "memory.current").read_text()) / 1024**2


def wait_ready(port):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/chirps", timeout=3) as response:
                if response.status == 200 and json.load(response):
                    return
        except (OSError, ValueError):
            pass
        time.sleep(2)
    raise RuntimeError(f"Application on port {port} did not become ready")


def measure(variant, phase, seconds, fixed_rps, directory, app, database):
    output = directory / f"{phase}.json"
    command = COMPOSE + [
        "run", "--rm", "-T", "-e", f"BASE_URL=http://{variant}:8080",
        "-e", f"PROFILE={phase}", "-e", f"DURATION_SECONDS={seconds}",
        "-e", f"FIXED_RPS={fixed_rps}", "-e", "K6_NO_USAGE_REPORT=true",
        "k6", "run", "--quiet", "--summary-export",
        f"/results/ci/{directory.name}/{output.name}", "/benchmark.js",
    ]
    app_start = cpu_usec(app)
    db_start = cpu_usec(database)
    started = time.monotonic()
    peak = memory_mib(app)
    with (directory / f"{phase}.log").open("w") as log:
        process = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        while process.poll() is None:
            peak = max(peak, memory_mib(app))
            time.sleep(0.5)
        if process.returncode:
            raise RuntimeError(f"k6 {variant}/{phase} failed; see {directory}/{phase}.log")
    elapsed = time.monotonic() - started
    app_cpu = cpu_usec(app) - app_start
    db_cpu = cpu_usec(database) - db_start
    metrics = json.loads(output.read_text())["metrics"]
    requests = metrics["http_reqs{phase:load}"]
    failures = metrics["http_req_failed{phase:load}"]
    checks = metrics["checks{phase:load}"]
    latency = metrics["http_req_duration{phase:load}"]
    # On a Rate metric, passes counts true values (HTTP failures).
    failed = failures["passes"]
    success = requests["count"] - failed
    drops = metrics.get("dropped_iterations", {}).get("count", 0)
    result = {
        "variant": variant, "phase": phase, "duration_seconds": seconds,
        "successful_requests": success, "http_failures": failed,
        "failed_checks": checks["fails"], "drops": drops,
        "rps": requests["rate"] * success / requests["count"],
        "p50_ms": latency["med"], "p95_ms": latency["p(95)"], "p99_ms": latency["p(99)"],
        "app_cpu_ms_per_request": app_cpu / 1000 / success if success else None,
        "app_cpu_percent": app_cpu / 1e6 / elapsed * 100,
        "db_cpu_percent": db_cpu / 1e6 / elapsed * 100,
        "peak_app_memory_mib": peak,
    }
    result["valid"] = success > 0 and failed == 0 and checks["fails"] == 0 and drops == 0
    (directory / f"{phase}-metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def report(rows, variants, repeats):
    data = []
    for variant in variants:
        for phase in ("capacity", "latency"):
            trials = [row for row in rows if row["variant"] == variant and row["phase"] == phase]
            if len(trials) != repeats or not all(row["valid"] for row in trials):
                data.append(f"| {variant} | {phase} | incomplete/invalid | - | - | - | - |")
                continue
            med = lambda key: statistics.median(row[key] for row in trials)
            data.append(f"| {variant} | {phase} | {med('rps'):.1f} | {med('p95_ms'):.2f} | "
                        f"{med('p99_ms'):.2f} | {med('app_cpu_ms_per_request'):.3f} | "
                        f"{med('peak_app_memory_mib'):.1f} |")
    text = "\n".join([
        "## Chirper benchmark (median of valid trials)", "",
        "| Framework/runtime | Profile | RPS | p95 ms | p99 ms | CPU ms/request | Peak app MiB |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        *data, "",
        "Capacity is a closed-loop workload; latency uses a common fixed offered request rate.",
        "Raw summaries and all failures/drops are included in the artifact.", "",
    ])
    (RESULTS / "summary.md").write_text(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            summary.write(text)
    print(text, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variants", default="laravel,fastlara,symfony,symfony-frankenphp,rust,tempest")
    parser.add_argument("--repeats", type=int, default=3, choices=range(1, 6))
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--fixed-rps", type=int, default=50)
    args = parser.parse_args()
    variants = args.variants.split(",")
    if not variants or len(set(variants)) != len(variants) or not set(variants) <= VARIANTS.keys():
        parser.error("Select unique comma-separated supported variants")
    if not 5 <= args.duration <= 600 or not 1 <= args.fixed_rps <= 10000:
        parser.error("Invalid duration or fixed RPS")
    RESULTS.mkdir(parents=True, exist_ok=True)
    os.environ.update(BENCH_UID=str(os.getuid()), BENCH_GID=str(os.getgid()),
                      LARAVEL_JIT="tracing", SWOOLE_JIT="tracing",
                      SWOOLE_JIT_BUFFER_SIZE="64M", SWOOLE_MODE="base",
                      SWOOLE_WORKERS="4", FRANKENPHP_WORKERS="4",
                      BENCHMARK_PROJECTION="false")
    (RESULTS / "environment.txt").write_text(
        run("lscpu", capture_output=True).stdout + "\n" +
        run("git", "rev-parse", "HEAD", capture_output=True).stdout +
        run("docker", "version", capture_output=True).stdout +
        json.dumps(vars(args), indent=2) + "\n"
    )
    (RESULTS / "compose.resolved.yaml").write_text(compose("config", capture_output=True).stdout)
    rows = []
    try:
        compose("build", *variants)
        compose("pull", "k6", *sorted({VARIANTS[variant][0] for variant in variants}))
        for trial in range(args.repeats):
            # Rotate order so every variant does not always run first or last.
            order = variants[trial % len(variants):] + variants[:trial % len(variants)]
            for variant in order:
                database, port = VARIANTS[variant]
                directory = RESULTS / f"{trial + 1}-{variant}"
                directory.mkdir(exist_ok=True)
                try:
                    compose("up", "-d", "--no-build", variant)
                    wait_ready(port)
                    app = container_cgroup(variant)
                    db = container_cgroup(database)
                    for phase, duration in (("warmup", 15), ("capacity", args.duration), ("latency", args.duration)):
                        row = measure(variant, phase, duration, args.fixed_rps, directory, app, db)
                        print(json.dumps(row), flush=True)
                        if phase != "warmup":
                            rows.append(row)
                            (RESULTS / "trials.json").write_text(json.dumps(rows, indent=2) + "\n")
                finally:
                    with (directory / "containers.log").open("w") as log:
                        subprocess.run(COMPOSE + ["logs", "--no-color", variant, database],
                                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                    compose("stop", variant, database)
    finally:
        report(rows, variants, args.repeats)
        compose("down")
    if len(rows) != len(variants) * args.repeats * 2 or not all(row["valid"] for row in rows):
        raise SystemExit("One or more benchmark trials were incomplete or invalid")


if __name__ == "__main__":
    main()
