import importlib.util
import json
import os
import statistics

spec = importlib.util.spec_from_file_location("bench", "k6/run-ci.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
b.COMPOSE += ["-f", "profile/compose.health.yaml"]
os.environ.update(BENCH_UID=str(os.getuid()), BENCH_GID=str(os.getgid()),
                  LARAVEL_JIT="tracing", BENCHMARK_PROJECTION="false")
repeats = int(os.environ.get("REPEATS", 3))
seconds = int(os.environ.get("DURATION", 15))
fixed_rps = int(os.environ.get("FIXED_RPS", 50))
variants = ["fastlara", "fastlara-current"]
rows = []
root = b.RESULTS
try:
    for trial in range(repeats):
        order = variants[trial % 2:] + variants[:trial % 2]
        for variant in order:
            db, port = b.VARIANTS[variant]
            directory = root / f"health-{trial + 1}-{variant}"
            directory.mkdir(exist_ok=True)
            try:
                b.compose("up", "-d", "--no-build", variant)
                b.wait_ready(variant, port)
                app = b.container_cgroup(variant)
                database = b.container_cgroup(db)
                for phase, duration in (("warmup", 15), ("capacity", seconds), ("latency", seconds)):
                    row = b.measure(variant, phase, duration, fixed_rps, directory, app, database)
                    print(json.dumps({"workload": "/up", **row}), flush=True)
                    if phase != "warmup":
                        rows.append(row)
                        (root / "health-trials.json").write_text(json.dumps(rows, indent=2) + "\n")
            finally:
                b.compose("stop", variant, db)
finally:
    b.compose("down")

lines = [
    "## /up benchmark (median of valid trials)",
    "",
    "| Variant | Profile | RPS | CPU ms/request | Peak anon + shmem MiB | Peak file cache MiB | Peak total MiB |",
    "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
]
for variant in variants:
    for phase in ["capacity", "latency"]:
        trials = [row for row in rows if row["variant"] == variant and row["phase"] == phase]
        if len(trials) != repeats or not all(row["valid"] for row in trials):
            raise SystemExit(f"Invalid /up result: {variant}/{phase}")
        median = lambda key: statistics.median(row[key] for row in trials)
        lines.append(f"| {variant} | {phase} | {median('rps'):.1f} | "
                     f"{median('app_cpu_ms_per_request'):.3f} | "
                     f"{median('peak_app_runtime_memory_mib'):.1f} | "
                     f"{median('peak_app_file_cache_mib'):.1f} | "
                     f"{median('peak_app_memory_mib'):.1f} |")
text = "\n".join(lines) + "\n"
(root / "health-summary.md").write_text(text)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        summary.write("\n" + text)
print(text, flush=True)
