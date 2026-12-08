# Framework Benchmarks

An open, community-driven benchmark project comparing web frameworks, runtimes, and programming languages under identical workloads and resource constraints.

[![Benchmarks](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml/badge.svg)](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml)

## Results

<!-- BENCHMARK_RESULTS_START -->

Latest complete benchmark: [GitHub Actions #48073152528](https://github.com/ihxnnxs/framework-benchmarks/actions/runs/48073152528).

### ORM

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Symfony + Swoole | 1786.3 | 46.31 | 62.35 | 0.537 | 57.0 | 2.44 |
| Laravel Rust | 1531.0 | 34.65 | 39.18 | 0.653 | 42.8 | 3.61 |
| Symfony + FrankenPHP | 1394.2 | 37.29 | 42.26 | 0.711 | 92.4 | 3.97 |
| [FastLara](https://github.com/FastLara/laravel) | 508.8 | 89.14 | 97.05 | 1.956 | 99.2 | 9.03 |
| Laravel PHP | 152.3 | 287.07 | 300.44 | 6.556 | 134.1 | 25.74 |

### Raw SQL / Query Builder

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Laravel PHP (projection) | 593.0 | 76.25 | 82.32 | 1.671 | 137.8 | 7.96 |
| Tempest + FrankenPHP | 359.5 | 124.43 | 133.04 | 2.749 | 75.3 | 11.69 |

Median of three 60-second measurements on the same GitHub-hosted runner.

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
