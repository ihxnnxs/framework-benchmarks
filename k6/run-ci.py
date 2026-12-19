#!/usr/bin/env python3
"""Run the Chirper performance suite sequentially on one Linux runner."""

import argparse
import gzip
import json
import os
import pathlib
import statistics
import subprocess
import time
import urllib.error
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "ci"
COMPOSE = ["docker", "compose", "-f", "compose.yaml", "-f", "compose.ci.yaml"]
REGISTRY = json.loads((ROOT / "benchmarks.json").read_text())
VARIANTS = {name: (entry["database"], entry["port"]) for name, entry in REGISTRY.items()}
CATEGORIES = {"orm": "ORM", "raw": "Raw SQL / Query Builder"}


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


def validate_resources(variants, services):
    def check(service, cpus, cpuset, memory):
        config = services[service]
        if (float(config.get("cpus", 0)) != cpus
                or config.get("cpuset") != cpuset
                or int(config.get("mem_limit", 0)) != memory * 1024**3):
            raise ValueError(f"{service}: CPU or memory limits do not match the benchmark contract")

    check("k6", 2, "2,3", 8)
    for variant in variants:
        if REGISTRY[variant].get("category") not in CATEGORIES:
            raise ValueError(f"{variant}: declare an ORM or Raw SQL category")
        database, port = VARIANTS[variant]
        check(variant, 1, "0", 4)
        check(database, 1, "1", 4)
        config = services[variant]
        if set(config.get("depends_on", {})) != {database}:
            raise ValueError(f"{variant}: expected one dedicated database dependency")
        if not any(p.get("host_ip") == "127.0.0.1" and int(p["published"]) == port
                   and p["target"] == 8080 for p in config.get("ports", [])):
            raise ValueError(f"{variant}: incorrect benchmark port")


def fetch(variant, port, path):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers={
        "Host": f"{variant}:8080", "Accept": "application/json", "Accept-Encoding": "gzip",
    })
    try:
        response = urllib.request.urlopen(request, timeout=5)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        body = response.read()
        if response.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
        return response.status, response.headers, body


def wait_ready(variant, port):
    deadline = time.monotonic() + 120
    error = None
    while time.monotonic() < deadline:
        try:
            status, _, _ = fetch(variant, port, "/up")
            if status == 200:
                return
            error = f"HTTP {status}"
        except (OSError, ValueError) as exception:
            error = str(exception)
        time.sleep(2)
    raise RuntimeError(f"{variant} on port {port} did not become ready: {error}")


def verify_contract(variant, port, directory):
    def get(path):
        status, headers, body = fetch(variant, port, path)
        if status != 200 or headers.get("Content-Encoding") != "gzip":
            raise ValueError(
                f"{path}: expected HTTP 200 and gzip, got {status}, "
                f"encoding={headers.get('Content-Encoding')}, body={body[:300]!r}"
            )
        vary = ",".join(headers.get_all("Vary", [])).lower().split(",")
        if "accept-encoding" not in {value.strip() for value in vary}:
            raise ValueError(f"{path}: missing Vary: Accept-Encoding")
        if not headers.get("Content-Type", "").lower().startswith("application/json"):
            raise ValueError(f"{path}: expected JSON")
        return json.loads(body)

    def verify_chirp(chirp, identifier, text=None, username=None):
        author = (identifier - 1) % 10 + 1
        if (chirp["id"], chirp["text"], chirp["author"]["id"], chirp["author"]["username"]) != (
            identifier, text if text is not None else f"Chirp {identifier}",
            author, username if username is not None else f"author{author}",
        ):
            raise ValueError(f"Unexpected chirp data for ID {identifier}")

    for page in range(1, 5):
        body = get(f"/api/v1/chirps?page={page}")
        rows = body.get("data", body.get("results"))
        if not isinstance(rows, list) or len(rows) != 50:
            raise ValueError(f"Page {page} must contain exactly 50 chirps")
        for index, chirp in enumerate(rows):
            verify_chirp(chirp, 200 - (page - 1) * 50 - index)
    for identifier in range(1, 201):
        verify_chirp(get(f"/api/v1/chirps/{identifier}"), identifier)

    # A response based on cached or hardcoded seed data must fail even if the
    # initial fixture matches. Restore the dedicated database before measuring.
    database, _ = VARIANTS[variant]
    def sql(statement):
        compose("exec", "-T", database, "mysql", "-ubenchmark", "-pbenchmark",
                "benchmark", "-e", statement, capture_output=True)

    def verify_latest(text=None, username=None):
        verify_chirp(get("/api/v1/chirps/200"), 200, text, username)
        feed = get("/api/v1/chirps")
        verify_chirp(feed.get("data", feed.get("results"))[0], 200, text, username)

    try:
        sql("UPDATE chirps SET text='Chirp 200 verification' WHERE id=200; "
            "UPDATE authors SET username='author10 verification' WHERE id=10;")
        verify_latest("Chirp 200 verification", "author10 verification")
    finally:
        sql("UPDATE chirps SET text='Chirp 200' WHERE id=200; "
            "UPDATE authors SET username='author10' WHERE id=10;")
    verify_latest()
    (directory / "contract.json").write_text(json.dumps({
        "variant": variant, "pages": 4, "details": 200, "fresh_database_reads": True, "valid": True,
    }, indent=2) + "\n")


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
        "variant": variant, "category": REGISTRY[variant]["category"],
        "phase": phase, "duration_seconds": seconds,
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


def latency_title(db_latency_us):
    return f", {db_latency_us} µs database round trip" if db_latency_us else ""


def use_db_latency(db_latency_us, databases):
    """Put the delay proxy in front of every database, on the database's CPU; 0 leaves them as they are."""
    global COMPOSE
    os.environ["DELAY_US"] = str(db_latency_us)
    if not db_latency_us:
        return
    override = RESULTS / "latency.json"
    override.write_text(json.dumps({"services": {f"{database}-latency": {"cpuset": "1"} for database in databases}}))
    COMPOSE = COMPOSE + ["-f", "compose.latency.yaml", "-f", str(override)]


def report(rows, variants, repeats, db_latency_us=0):
    data = []
    for variant in variants:
        for phase in ("capacity", "latency"):
            trials = [row for row in rows if row["variant"] == variant and row["phase"] == phase]
            if len(trials) != repeats or not all(row["valid"] for row in trials):
                data.append(f"| {variant} | {CATEGORIES[REGISTRY[variant]['category']]} | {phase} | incomplete/invalid | - | - | - | - |")
                continue
            med = lambda key: statistics.median(row[key] for row in trials)
            data.append(f"| {variant} | {CATEGORIES[REGISTRY[variant]['category']]} | {phase} | {med('rps'):.1f} | {med('p95_ms'):.2f} | "
                        f"{med('p99_ms'):.2f} | {med('app_cpu_ms_per_request'):.3f} | "
                        f"{med('peak_app_memory_mib'):.1f} |")
    text = "\n".join([
        f"## Chirper benchmark{latency_title(db_latency_us)} (median of valid trials)", "",
        "| Framework/runtime | Category | Profile | RPS | p95 ms | p99 ms | CPU ms/request | Peak app MiB |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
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
    parser.add_argument("--variants", default="all")
    parser.add_argument("--repeats", type=int, default=3, choices=range(1, 6))
    parser.add_argument("--trial-offset", type=int, default=0, choices=range(5))
    parser.add_argument("--prebuilt", action="store_true", help="Use locally loaded application images")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--fixed-rps", type=int, default=50)
    parser.add_argument("--db-latency-us", type=int, default=0, choices=range(0, 5001), metavar="0-5000",
                        help="Hold every database reply this long, as a network round trip in a data center would")
    args = parser.parse_args()
    variants = list(VARIANTS) if args.variants == "all" else args.variants.split(",")
    if not variants or len(set(variants)) != len(variants) or not set(variants) <= VARIANTS.keys():
        parser.error("Select unique comma-separated supported variants")
    if not 5 <= args.duration <= 600 or not 1 <= args.fixed_rps <= 10000:
        parser.error("Invalid duration or fixed RPS")
    RESULTS.mkdir(parents=True, exist_ok=True)
    databases = sorted({VARIANTS[variant][0] for variant in variants})
    use_db_latency(args.db_latency_us, databases)
    os.environ.update(BENCH_UID=str(os.getuid()), BENCH_GID=str(os.getgid()),
                      LARAVEL_JIT="tracing", SWOOLE_JIT="tracing",
                      SWOOLE_JIT_BUFFER_SIZE="64M", SWOOLE_MODE="base",
                      SWOOLE_MAX_REQUESTS="0", FRANKENPHP_MAX_REQUESTS="0",
                      TEMPEST_MAX_REQUESTS="0", WEBMAN_MAX_REQUESTS="0",
                      SWOOLE_WORKERS="4", FRANKENPHP_WORKERS="4",
                      BENCHMARK_PROJECTION="false")
    (RESULTS / "environment.txt").write_text(
        run("lscpu", capture_output=True).stdout + "\n" +
        run("git", "rev-parse", "HEAD", capture_output=True).stdout +
        run("docker", "version", capture_output=True).stdout +
        json.dumps(vars(args), indent=2) + "\n"
    )
    (RESULTS / "compose.resolved.yaml").write_text(compose("--profile", "tools", "config", capture_output=True).stdout)
    config = json.loads(compose("--profile", "tools", "config", "--format", "json",
                                capture_output=True).stdout)
    services = config["services"]
    validate_resources(variants, services)
    rows = []
    errors = []
    try:
        if not args.prebuilt:
            compose("build", *variants)
        else:
            for variant in variants:
                image = services[variant].get("image", f"{config['name']}-{variant}")
                run("docker", "image", "inspect", image, stdout=subprocess.DEVNULL)
        compose("pull", "k6", *databases)
        if args.db_latency_us:
            # One image serves every database's proxy.
            compose("build", f"{databases[0]}-latency")
        for trial in range(args.trial_offset, args.trial_offset + args.repeats):
            # Rotate order so every variant does not always run first or last.
            order = variants[trial % len(variants):] + variants[:trial % len(variants)]
            for variant in order:
                database, port = VARIANTS[variant]
                directory = RESULTS / f"{trial + 1}-{variant}"
                directory.mkdir(exist_ok=True)
                try:
                    compose("up", "-d", "--no-build", variant)
                    wait_ready(variant, port)
                    verify_contract(variant, port, directory)
                    app = container_cgroup(variant)
                    db = container_cgroup(database)
                    for phase, duration in (("warmup", 15), ("capacity", args.duration), ("latency", args.duration)):
                        row = measure(variant, phase, duration, args.fixed_rps, directory, app, db)
                        row["db_latency_us"] = args.db_latency_us
                        print(json.dumps(row), flush=True)
                        if phase != "warmup":
                            rows.append(row)
                            (RESULTS / "trials.json").write_text(json.dumps(rows, indent=2) + "\n")
                except Exception as error:
                    failure = {"variant": variant, "trial": trial + 1, "error": str(error)}
                    errors.append(failure)
                    (directory / "error.json").write_text(json.dumps(failure, indent=2) + "\n")
                    print(json.dumps(failure), flush=True)
                finally:
                    with (directory / "containers.log").open("w") as log:
                        logged = [variant, database] + ([f"{database}-latency"] if args.db_latency_us else [])
                        subprocess.run(COMPOSE + ["logs", "--no-color", *logged],
                                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                    compose("stop", *logged)
    finally:
        report(rows, variants, args.repeats, args.db_latency_us)
        compose("down")
    if errors or len(rows) != len(variants) * args.repeats * 2 or not all(row["valid"] for row in rows):
        raise SystemExit("One or more benchmark trials were incomplete or invalid")


if __name__ == "__main__":
    main()
