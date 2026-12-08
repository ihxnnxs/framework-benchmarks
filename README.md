# Framework Benchmarks

An open, community-driven benchmark project comparing web frameworks, runtimes, and programming languages under identical workloads and resource constraints.

[![Benchmarks](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml/badge.svg)](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml)

## Results

<!-- BENCHMARK_RESULTS_START -->

Latest complete benchmark: [GitHub Actions #48096851779](https://github.com/ihxnnxs/framework-benchmarks/actions/runs/48096851779).

### ORM

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Symfony + Swoole | 1754.3 | 47.76 | 61.81 | 0.552 | 56.4 | 3.27 |
| Laravel Rust | 1527.5 | 34.75 | 39.72 | 0.654 | 38.6 | 3.55 |
| Symfony + FrankenPHP | 1347.3 | 38.32 | 43.14 | 0.737 | 102.1 | 3.17 |
| [FastLara](https://github.com/FastLara/laravel) | 495.8 | 90.77 | 98.00 | 2.006 | 106.6 | 9.75 |
| Laravel PHP | 144.5 | 303.93 | 318.75 | 6.910 | 142.9 | 27.82 |

### Raw SQL / Query Builder

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Webman + Swoole | 2063.0 | 34.66 | 42.40 | 0.480 | 65.6 | 2.91 |
| Webman + Swow | 1942.1 | 35.29 | 43.35 | 0.512 | 60.2 | 2.49 |
| Webman + Fiber | 1885.2 | 35.71 | 43.83 | 0.502 | 50.0 | 2.27 |
| Laravel PHP (projection) | 572.1 | 79.00 | 85.46 | 1.733 | 155.5 | 8.71 |
| Tempest + FrankenPHP | 346.9 | 129.08 | 139.27 | 2.851 | 74.0 | 12.36 |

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
