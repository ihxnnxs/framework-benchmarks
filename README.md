# Framework Benchmarks

An open, community-driven benchmark project comparing web frameworks, runtimes, and programming languages under identical workloads and resource constraints.

[![Benchmarks](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml/badge.svg)](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml)

## Results

<!-- BENCHMARK_RESULTS_START -->

Latest complete benchmark: [GitHub Actions #48231214173](https://github.com/ihxnnxs/framework-benchmarks/actions/runs/48231214173).

### ORM

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Laravel Rust | 2442.1 | 26.24 | 34.06 | 0.405 | 43.1 | 2.78 |
| Symfony + Swoole | 2331.5 | 41.41 | 55.50 | 0.412 | 56.9 | 2.99 |
| Symfony + FrankenPHP | 1406.9 | 38.46 | 44.18 | 0.548 | 97.4 | 3.45 |
| Symfony + Swoole (objects) | 1284.0 | 80.73 | 96.71 | 0.770 | 57.4 | 4.32 |
| Symfony + FrankenPHP (objects) | 928.5 | 54.50 | 62.21 | 0.929 | 98.0 | 4.95 |
| Webman + Swoole | 806.2 | 71.55 | 76.23 | 1.240 | 74.1 | 6.39 |
| Webman + Swow | 791.6 | 68.99 | 93.02 | 1.262 | 71.1 | 7.33 |
| Webman + Fiber | 748.5 | 91.94 | 109.94 | 1.322 | 66.2 | 6.56 |
| [FastLara](https://github.com/FastLara/laravel) | 703.0 | 64.60 | 69.25 | 1.416 | 107.4 | 8.51 |
| Symfony PHP | 690.3 | 66.70 | 71.90 | 1.443 | 102.4 | 8.81 |
| Symfony PHP (objects) | 551.1 | 82.26 | 88.22 | 1.807 | 98.4 | 10.01 |
| Hypervel + Swoole | 541.6 | 94.96 | 99.78 | 1.845 | 92.2 | 8.61 |
| FastLara (classic) | 254.2 | 169.13 | 175.53 | 3.913 | 77.1 | 19.86 |
| Laravel PHP | 215.8 | 199.05 | 206.08 | 4.630 | 147.3 | 19.50 |
| Yii3 + FrankenPHP | 197.7 | 214.99 | 227.33 | 2.803 | 52.9 | 23.54 |
| Laravel PHP (classic) | 148.8 | 287.86 | 299.16 | 6.711 | 71.8 | 28.88 |
| Tempest + FrankenPHP | 135.9 | 301.72 | 310.90 | 7.331 | 82.1 | 29.84 |

### Raw SQL / Query Builder

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Webman + Swoole | 2998.9 | 26.31 | 34.59 | 0.319 | 65.5 | 2.40 |
| Webman + Swow | 2950.0 | 26.10 | 34.26 | 0.328 | 62.2 | 2.43 |
| Webman + Fiber | 2666.1 | 28.22 | 37.69 | 0.340 | 52.5 | 2.35 |
| Symfony + Swoole (DBAL) | 2532.2 | 33.43 | 48.62 | 0.370 | 51.9 | 2.53 |
| Symfony + FrankenPHP (DBAL) | 1579.7 | 35.99 | 41.90 | 0.497 | 107.5 | 3.39 |
| Symfony PHP (DBAL) | 984.3 | 47.81 | 52.09 | 1.003 | 100.3 | 6.02 |
| FastLara (projection) | 907.5 | 51.30 | 55.58 | 1.086 | 116.5 | 6.67 |
| Laravel PHP (projection) | 775.6 | 59.43 | 64.76 | 1.276 | 165.0 | 8.01 |
| Tempest + FrankenPHP | 476.8 | 87.86 | 90.66 | 2.068 | 77.8 | 10.46 |

Median of three 60-second measurements; each repetition compares all frameworks sequentially on one GitHub-hosted runner.

<!-- BENCHMARK_RESULTS_END -->

## Methodology

| Resource | Allocation |
| --- | --- |
| Application | 1 vCPU / 4 GiB |
| Database | 1 vCPU / 4 GiB |
| Load generator | 2 vCPU / 8 GiB |

- Identical datasets and API contracts.
- 15-second warmup, 60-second measurements, three repetitions on parallel runners.
- Closed-loop throughput with 40 concurrent clients and no RPS cap; fixed-rate latency at 50 RPS.
- Median RPS, p95/p99 latency, CPU per request and peak memory.

Symfony + TrueAsync uses Symfony 8.2, Spawn 0.2.3 and TrueAsync 1.1.0 (PHP 8.6 development build), with one native server worker, function JIT and Spawn’s PDO pool. Both ORM scalar projections and DBAL reuse the existing Symfony application.

## Experimental multi-CPU profile

The separate [multi-CPU workflow](.github/workflows/multicpu.yml) compares 1 and 2 application vCPUs on the same free four-vCPU runner, keeping MySQL pinned to CPU 2 and zrk 3.0.5 to CPU 3. Both profiles use the same 40 concurrent connections and 50 RPS fixed-rate latency test. Full response contract validation runs before each measurement; during load zrk checks status, gzip and content type. Vary is checked in the full contract because zrk’s Lua API collapses repeated header fields. Generator and database utilization are reported, and trials with either reaching 85% are flagged as potentially limited. Three repetitions run in parallel, each comparing all selected variants sequentially on the same runner: first the complete 1-vCPU pass, then the complete 2-vCPU pass. In both passes zrk stays on one CPU with one load thread; the unused CPU in the single-core pass remains outside the application, database and generator allocations. The combined report has separate ORM and Raw SQL tables, with every value shown as `1 vCPU / 2 vCPU`. These experimental results are not mixed with the k6 leaderboard.

## Rules

- Production-grade implementations must use normal HTTP routing, request handling and JSON serialization.
- Each request must query the database. Hardcoded responses and caching query results or HTTP responses are prohibited.
- Every implementation must pass response validation, including JSON, gzip, all 200 seeded records and live database updates.
- **ORM:** queries go through an ORM, including ORM-generated scalar projections. **Raw SQL / Query Builder:** direct SQL, DBAL and query builders without ORM hydration. Results are ranked separately.
- Prepared statements, connection pools, JIT, eager loading and production-safe framework optimizations are allowed.
- Within each repetition, all implementations run sequentially on the same runner.
- Failed requests, checks or dropped iterations invalidate a trial.

## Contributing

All languages, frameworks and runtimes are welcome. Submit a [pull request](https://github.com/ihxnnxs/framework-benchmarks/pulls) with your implementation, Docker configuration and an entry in [`benchmarks.json`](benchmarks.json) declaring `orm` or `raw`. GitHub Actions automatically validates and benchmarks new or changed implementations.

## Run locally

```bash
python3 k6/run-ci.py --variants all
```

Requirements: Linux, Docker and cgroup v2.

Based on [Laravel's original benchmark](https://github.com/laravel/laravel-framework-benchmarking-2026). [Historical results](https://github.com/ihxnnxs/framework-benchmarks/blob/9207832/README.md#reproduce-the-http-benchmarks).
