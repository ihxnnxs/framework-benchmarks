#!/usr/bin/env python3
"""Publish a complete, successful main-branch benchmark to the README."""

import argparse
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
START = "<!-- BENCHMARK_RESULTS_START -->"
END = "<!-- BENCHMARK_RESULTS_END -->"


LABELS = {
    "symfony-php-object": "Symfony PHP (objects)",
    "symfony-frankenphp-object": "Symfony + FrankenPHP (objects)",
    "symfony-object": "Symfony + Swoole (objects)",
    "laravel": "Laravel PHP",
    "fastlara": "[FastLara](https://github.com/FastLara/laravel)",
    "laravel-projection": "Laravel PHP (projection)",
    "laravel-go": "Laravel Go",
    "laravel-go-raw": "Laravel Go (Query Builder)",
    "rust": "Laravel Rust",
    "symfony-spawn": "Symfony + TrueAsync (Spawn)",
    "symfony-spawn-dbal": "Symfony + TrueAsync (Spawn, DBAL)",
    "symfony": "Symfony + Swoole",
    "symfony-frankenphp": "Symfony + FrankenPHP",
    "symfony-php": "Symfony PHP",
    "tempest": "Tempest + FrankenPHP",
    "webman": "Webman + Fiber",
    "webman-swoole": "Webman + Swoole",
    "webman-swow": "Webman + Swow",
    "webman-orm": "Webman + Fiber",
    "webman-swoole-orm": "Webman + Swoole",
    "webman-swow-orm": "Webman + Swow",
    "fastlara-projection": "FastLara (projection)",
    "fastlara-classic": "FastLara (classic)",
    "laravel-classic": "Laravel PHP (classic)",
    "symfony-php-dbal": "Symfony PHP (DBAL)",
    "symfony-frankenphp-dbal": "Symfony + FrankenPHP (DBAL)",
    "symfony-dbal": "Symfony + Swoole (DBAL)",
    "tempest-orm": "Tempest + FrankenPHP",
    "hypervel": "Hypervel + Swoole",
    "yii3": "Yii3 + FrankenPHP",
    "symfony-swoole-bundle": "Symfony + swoole-bundle (coroutines)",
    "symfony-swoole-bundle-dbal": "Symfony + swoole-bundle (coroutines, DBAL)",
    "symfony-swoole-bundle-blocking": "Symfony + swoole-bundle (no coroutines)",
    "symfony-swoole-bundle-blocking-dbal": "Symfony + swoole-bundle (no coroutines, DBAL)",
}

def publish(directory, run_id, repository):
    registry = json.loads((ROOT / "benchmarks.json").read_text())
    rows = [row for path in directory.rglob("trials.json") for row in json.loads(path.read_text())]
    expected = {(name, cpus, phase, trial) for name in registry
                for cpus in (1, 2) for phase in ("capacity", "latency") for trial in (1, 2, 3)}
    actual = {(row["variant"], row["app_cpus"], row["phase"], row["trial"]) for row in rows}
    if len(rows) != len(expected) or actual != expected:
        print("Skipping incomplete benchmark set.")
        return
    if not all(row["valid"] and row["duration_seconds"] == 60 for row in rows):
        print("Skipping invalid or non-standard benchmark trials.")
        return

    # The trusted main-branch workflow generates this summary from the three
    # shards. Identify its artifact explicitly, rather than per-shard summaries.
    summaries = list(directory.glob("multicpu-summary-*/summary.md"))
    if len(summaries) != 1:
        raise ValueError("Expected one aggregate multi-CPU summary")
    summary = summaries[0].read_text().strip()
    if not summary.startswith("All paired values are **1 vCPU / 2 vCPU**."):
        raise ValueError("Unexpected multi-CPU summary format")

    readme = ROOT / "README.md"
    original = readme.read_text()
    previous = original.split(START, 1)[1].split(END, 1)[0]
    existing = re.search(r"/actions/runs/(\d+)", previous)
    if existing and int(existing[1]) >= run_id:
        print("An equal or newer benchmark is already published.")
        return
    link = f"Latest complete benchmark: [GitHub Actions #{run_id}](https://github.com/{repository}/actions/runs/{run_id})."
    content = f"\n\n{link}\n\n{summary}\n\nMedian of three 60-second measurements per CPU profile.\n\n"
    readme.write_text(original.replace(START + previous + END, START + content + END, 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=pathlib.Path)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--repository", required=True)
    args = parser.parse_args()
    publish(args.directory, args.run_id, args.repository)
