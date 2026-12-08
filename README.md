# Framework Benchmarks

An open, community-driven benchmark project comparing web frameworks, runtimes, and programming languages under identical workloads and resource constraints.

[![Benchmarks](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml/badge.svg)](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml)

## Results

<!-- BENCHMARK_RESULTS_START -->

Preliminary results ([validation run](https://github.com/ihxnnxs/framework-benchmarks/actions/runs/48070085437), 5-second measurements; Rust tested [separately](https://github.com/ihxnnxs/framework-benchmarks/actions/runs/48072354640)).

### ORM

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Laravel Rust | 2966.3 | 22.58 | 36.37 | 0.327 | 38.5 | 2.17 |
| Symfony + Swoole | 2261.1 | 33.57 | 42.16 | 0.412 | 54.7 | 2.77 |
| Symfony + FrankenPHP | 1857.0 | 30.95 | 37.23 | 0.531 | 102.9 | 3.60 |
| [FastLara](https://github.com/FastLara/laravel) | 696.9 | 66.02 | 69.95 | 1.427 | 96.1 | 7.91 |
| Laravel PHP | 219.9 | 194.42 | 202.62 | 4.540 | 133.0 | 18.46 |

### Raw SQL / Query Builder

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Laravel PHP (projection) | 785.8 | 59.36 | 64.07 | 1.256 | 146.6 | 7.02 |
| Tempest + FrankenPHP | 484.1 | 86.76 | 89.72 | 2.034 | 75.6 | 10.10 |

<!-- BENCHMARK_RESULTS_END -->

## Methodology

| Resource | Allocation |
| --- | --- |
| Application | 1 vCPU / 4 GiB |
| Database | 1 vCPU / 4 GiB |
| Load generator | 2 vCPU / 8 GiB |

- Identical datasets and API contracts.
- 15-second warmup, 60-second measurements, three repetitions.
- Closed-loop throughput with 40 concurrent clients and no RPS cap; fixed-rate latency at 50 RPS.
- Median RPS, p95/p99 latency, CPU per request and peak memory.

## Rules

- Production-grade implementations must use normal HTTP routing, request handling and JSON serialization.
- Each request must query the database. Hardcoded responses and caching query results or HTTP responses are prohibited.
- Every implementation must pass response validation, including JSON, gzip, all 200 seeded records and live database updates.
- **ORM:** queries go through an ORM, including ORM-generated scalar projections. **Raw SQL / Query Builder:** direct SQL, DBAL and query builders without ORM hydration. Results are ranked separately.
- Prepared statements, connection pools, JIT, eager loading and production-safe framework optimizations are allowed.
- Implementations in a comparison run sequentially on the same runner.
- Failed requests, checks or dropped iterations invalidate a trial.

## Contributing

All languages, frameworks and runtimes are welcome. Submit a [pull request](https://github.com/ihxnnxs/framework-benchmarks/pulls) with your implementation, Docker configuration and an entry in [`benchmarks.json`](benchmarks.json) declaring `orm` or `raw`. GitHub Actions automatically validates and benchmarks new or changed implementations.

## Run locally

```bash
python3 k6/run-ci.py --variants all
```

Requirements: Linux, Docker and cgroup v2.

Based on [Laravel's original benchmark](https://github.com/laravel/laravel-framework-benchmarking-2026). [Historical results](https://github.com/ihxnnxs/framework-benchmarks/blob/9207832/README.md#reproduce-the-http-benchmarks).
