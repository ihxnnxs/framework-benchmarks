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
    artifacts = sorted(directory.rglob("environment.txt"))
    rows = []
    settings = []
    for artifact in artifacts:
        environment = artifact.read_text()
        setting = json.loads(environment[environment.rindex("\n{") + 1:])
        shard_rows = json.loads((artifact.parent / "trials.json").read_text())
        settings.append(setting)
        if len(shard_rows) != len(registry) * setting["repeats"] * 2 or {
            row["variant"] for row in shard_rows
        } != set(registry):
            print("Skipping incomplete framework set.")
            return
        for name in registry:
            for phase in ("capacity", "latency"):
                if sum(row["variant"] == name and row["phase"] == phase
                       for row in shard_rows) != setting["repeats"]:
                    raise ValueError(f"Invalid shard results for {name}/{phase}")
        rows.extend(shard_rows)
    if (not settings or sum(s["repeats"] for s in settings) != 3
            or any(s["duration"] != 60 or s["fixed_rps"] != 50 for s in settings)):
        print("Skipping non-standard benchmark run.")
        return
    if len(settings) > 1 and (
        len(settings) != 3 or any(s["repeats"] != 1 for s in settings)
        or {s.get("trial_offset") for s in settings} != {0, 1, 2}
    ):
        raise ValueError("Invalid benchmark shards")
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
        "symfony-php-object": "Symfony PHP (objects)",
        "symfony-frankenphp-object": "Symfony + FrankenPHP (objects)",
        "symfony-object": "Symfony + Swoole (objects)",
        "laravel": "Laravel PHP",
        "fastlara": "[FastLara](https://github.com/FastLara/laravel)",
        "laravel-projection": "Laravel PHP (projection)",
        "rust": "Laravel Rust",
        "symfony": "Symfony + Swoole",
        "symfony-frankenphp": "Symfony + FrankenPHP",
        "symfony-php": "Symfony PHP",
        "tempest": "Tempest + FrankenPHP",
        "webman": "Webman + Fiber (Cycle DBAL, scalar)",
        "webman-swoole": "Webman + Swoole (Cycle DBAL, scalar)",
        "webman-swow": "Webman + Swow (Cycle DBAL, scalar)",
        "webman-orm": "Webman + Fiber (Cycle ORM, dql)",
        "webman-swoole-orm": "Webman + Swoole (Cycle ORM, dql)",
        "webman-swow-orm": "Webman + Swow (Cycle ORM, dql)",
        "webman-objects": "Webman + Fiber (Cycle ORM, objects)",
        "webman-swoole-objects": "Webman + Swoole (Cycle ORM, objects)",
        "webman-swow-objects": "Webman + Swow (Cycle ORM, objects)",
        "fastlara-projection": "FastLara (projection)",
        "fastlara-classic": "FastLara (classic)",
        "laravel-classic": "Laravel PHP (classic)",
        "symfony-php-dbal": "Symfony PHP (DBAL)",
        "symfony-frankenphp-dbal": "Symfony + FrankenPHP (DBAL)",
        "symfony-dbal": "Symfony + Swoole (DBAL)",
        "tempest-orm": "Tempest + FrankenPHP",
        "hypervel": "Hypervel + Swoole",
        "yii3": "Yii3 + FrankenPHP",
    }

    def median(variant, phase, metric):
        values = [row[metric] for row in rows if row["variant"] == variant and row["phase"] == phase]
        if len(values) != 3 or not all(isinstance(value, (int, float)) and math.isfinite(value)
                                       and value >= 0 for value in values):
            raise ValueError(f"Invalid {variant}/{phase}/{metric}")
        return statistics.median(values)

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
            "| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for name in ordered:
            capacity = lambda metric: median(name, "capacity", metric)
            lines.append(
                f"| {labels.get(name, name)} | {capacity('rps'):.1f} | "
                f"{capacity('p95_ms'):.2f} | {capacity('p99_ms'):.2f} | "
                f"{capacity('app_cpu_ms_per_request'):.3f} | {capacity('peak_app_memory_mib'):.1f} | "
                f"{median(name, 'latency', 'p95_ms'):.2f} |"
            )
    lines += ["", ("Median of three 60-second measurements; each repetition compares all frameworks sequentially on one GitHub-hosted runner."
                   if len(settings) > 1 else "Median of three 60-second measurements on the same GitHub-hosted runner.")]
    content = "\n\n" + "\n".join(lines) + "\n\n"
    readme.write_text(original.replace(START + previous + END, START + content + END, 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=pathlib.Path)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--repository", required=True)
    args = parser.parse_args()
    publish(args.directory, args.run_id, args.repository)
