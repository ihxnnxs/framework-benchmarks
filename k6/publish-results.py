#!/usr/bin/env python3
"""Publish a complete, successful main-branch benchmark to the README."""

import argparse
import json
import math
import pathlib
import re
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
START = "<!-- BENCHMARK_RESULTS_START -->"
END = "<!-- BENCHMARK_RESULTS_END -->"


def publish(directory, run_id, repository):
    registry = json.loads((ROOT / "benchmarks.json").read_text())
    rows = json.loads((directory / "trials.json").read_text())
    environment = (directory / "environment.txt").read_text()
    settings = json.loads(environment[environment.rindex("\n{") + 1:])
    if settings["repeats"] != 3 or settings["duration"] != 60 or settings["fixed_rps"] != 50:
        print("Skipping non-standard benchmark run.")
        return
    if len(rows) != len(registry) * 6 or {row["variant"] for row in rows} != set(registry):
        print("Skipping incomplete framework set.")
        return
    if not all(row["valid"] and row["duration_seconds"] == 60 for row in rows):
        raise ValueError("Invalid benchmark results")

    readme = ROOT / "README.md"
    original = readme.read_text()
    previous = original.split(START, 1)[1].split(END, 1)[0]
    existing = re.search(r"/actions/runs/(\d+)", previous)
    if existing and int(existing[1]) >= run_id:
        print("An equal or newer benchmark is already published.")
        return

    labels = {
        "laravel": "Laravel PHP",
        "fastlara": "[FastLara](https://github.com/FastLara/laravel)",
        "laravel-projection": "Laravel PHP (projection)",
        "rust": "Laravel Rust",
        "symfony": "Symfony + Swoole",
        "symfony-frankenphp": "Symfony + FrankenPHP",
        "tempest": "Tempest + FrankenPHP",
    }

    def median(variant, phase, metric):
        values = [row[metric] for row in rows if row["variant"] == variant and row["phase"] == phase]
        if len(values) != 3 or not all(isinstance(value, (int, float)) and math.isfinite(value)
                                       and value >= 0 for value in values):
            raise ValueError(f"Invalid {variant}/{phase}/{metric}")
        return statistics.median(values)

    split_memory = all("peak_app_runtime_memory_mib" in row and "peak_app_file_cache_mib" in row for row in rows)
    memory_columns = ("Peak anon + shmem (MiB) | Peak file cache (MiB) | Peak total RAM (MiB)"
                      if split_memory else "Peak total RAM (MiB)")
    memory_alignment = "---: | ---: | ---:" if split_memory else "---:"

    lines = [
        f"Latest complete benchmark: [GitHub Actions #{run_id}](https://github.com/{repository}/actions/runs/{run_id}).",
    ]
    for category, label in (("orm", "ORM"), ("raw", "Raw SQL / Query Builder")):
        ordered = sorted(
            (name for name, entry in registry.items() if entry["category"] == category),
            key=lambda name: median(name, "capacity", "rps"), reverse=True,
        )
        if not ordered:
            continue
        lines += [
            "", f"### {label}", "",
            f"| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | {memory_columns} | p95 at 50 RPS (ms) |",
            f"| --- | ---: | ---: | ---: | ---: | {memory_alignment} | ---: |",
        ]
        for name in ordered:
            capacity = lambda metric: median(name, "capacity", metric)
            memory = f"{capacity('peak_app_memory_mib'):.1f}"
            if split_memory:
                memory = (f"{capacity('peak_app_runtime_memory_mib'):.1f} | "
                          f"{capacity('peak_app_file_cache_mib'):.1f} | {memory}")
            lines.append(
                f"| {labels.get(name, name)} | {capacity('rps'):.1f} | "
                f"{capacity('p95_ms'):.2f} | {capacity('p99_ms'):.2f} | "
                f"{capacity('app_cpu_ms_per_request'):.3f} | {memory} | "
                f"{median(name, 'latency', 'p95_ms'):.2f} |"
            )
    lines += ["", "Median of three 60-second measurements on the same GitHub-hosted runner."]
    if split_memory:
        lines += ["", "Runtime memory is anonymous + shared memory; file cache excludes shared memory. "
                  "The independently sampled peaks need not add up to peak total RAM."]
    content = "\n\n" + "\n".join(lines) + "\n\n"
    readme.write_text(original.replace(START + previous + END, START + content + END, 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=pathlib.Path)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--repository", required=True)
    args = parser.parse_args()
    publish(args.directory, args.run_id, args.repository)
