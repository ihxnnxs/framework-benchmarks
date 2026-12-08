# Framework Benchmarks

An open, community-driven benchmark project comparing web frameworks, runtimes, and programming languages under identical workloads and resource constraints.

[![Benchmarks](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml/badge.svg)](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml)

## Results

<!-- BENCHMARK_RESULTS_START -->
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

- Every implementation must pass response validation, including JSON, gzip and all 200 seeded records.
- Caching query results or HTTP responses is prohibited.
- Framework-specific optimizations are allowed.
- Implementations in a comparison run sequentially on the same runner.
- Failed requests, checks or dropped iterations invalidate a trial.

## Contributing

All languages, frameworks and runtimes are welcome. Submit a [pull request](https://github.com/ihxnnxs/framework-benchmarks/pulls) with your implementation, Docker configuration and an entry in [`benchmarks.json`](benchmarks.json). GitHub Actions automatically validates and benchmarks new or changed implementations.

## Run locally

```bash
python3 k6/run-ci.py --variants all
```

Requirements: Linux, Docker and cgroup v2.

Based on [Laravel's original benchmark](https://github.com/laravel/laravel-framework-benchmarking-2026). [Historical results](https://github.com/ihxnnxs/framework-benchmarks/blob/9207832/README.md#reproduce-the-http-benchmarks).
