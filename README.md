# Framework Benchmarks

An open, community-driven benchmark project comparing web frameworks, runtimes, and programming languages under identical workloads and resource constraints.

[Explore the interactive benchmark tables](https://ihxnnxs.github.io/framework-benchmarks/).

[![Benchmarks](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/multicpu.yml/badge.svg)](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/multicpu.yml)

## Results

<!-- BENCHMARK_RESULTS_START -->

Latest complete benchmark: [GitHub Actions #48468890867](https://github.com/ihxnnxs/framework-benchmarks/actions/runs/48468890867).

All paired values are **1 vCPU / 2 vCPU**. Ranked by 1 vCPU throughput.

### ORM

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) | zrk CPU % | DB CPU % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Symfony + Swoole | 2053.7 / 2923.5 | 42.22 / 38.86 | 72.29 / 52.75 | 0.480 / 0.587 | 56.7 / 57.4 | 1.42 / 1.45 | 9.2 / 14.2 | 49.0 / 77.8 |
| Laravel Rust | 1784.4 / 2407.6 | 29.05 / 23.48 | 32.17 / 29.03 | 0.560 / 0.823 | 34.3 / 70.5 | 1.62 / 1.77 | 7.5 / 12.5 | 39.8 / 61.9 |
| Symfony + TrueAsync (Spawn) | 1739.7 / 1713.5 | 26.55 / 26.78 | 28.60 / 28.68 | 0.575 / 0.584 | 57.8 / 57.8 | 1.56 / 2.01 | 7.6 / 7.4 | 39.8 / 38.8 |
| Laravel Go | 1390.0 / 1789.9 | 42.10 / 33.55 | 49.58 / 39.31 | 0.719 / 1.103 | 37.0 / 52.9 | 2.46 / 2.65 | 6.4 / 9.4 | 45.9 / 63.4 |
| Symfony + FrankenPHP | 1245.7 / 2159.9 | 42.22 / 21.74 | 50.16 / 24.09 | 0.621 / 0.903 | 96.8 / 88.1 | 1.68 / 2.17 | 5.8 / 10.4 | 29.9 / 56.5 |
| Symfony + Swoole (objects) | 987.6 / 1313.4 | 82.14 / 45.46 | 147.01 / 85.41 | 0.963 / 1.385 | 57.9 / 57.9 | 2.20 / 2.31 | 4.7 / 6.8 | 24.9 / 34.0 |
| Symfony + FrankenPHP (objects) | 772.2 / 1051.0 | 64.37 / 42.70 | 75.74 / 45.71 | 1.139 / 1.885 | 102.5 / 88.8 | 2.58 / 3.25 | 4.0 / 5.7 | 20.7 / 28.9 |
| Symfony PHP | 588.4 / 796.6 | 76.58 / 55.02 | 82.27 / 58.22 | 1.696 / 2.487 | 92.5 / 92.2 | 3.23 / 4.26 | 2.8 / 4.1 | 16.8 / 23.2 |
| [FastLara](https://github.com/FastLara/laravel) | 557.1 / 737.6 | 80.42 / 58.45 | 86.69 / 61.94 | 1.790 / 2.675 | 108.5 / 102.8 | 3.38 / 4.32 | 2.8 / 3.8 | 22.3 / 30.0 |
| Webman + Swoole | 550.3 / 714.4 | 175.94 / 108.96 | 187.20 / 126.69 | 1.819 / 2.794 | 87.9 / 93.1 | 3.99 / 4.49 | 2.6 / 4.0 | 18.0 / 23.3 |
| Webman + Fiber | 549.8 / 737.4 | 133.44 / 96.54 | 150.21 / 116.96 | 1.820 / 2.700 | 77.3 / 83.1 | 3.77 / 4.00 | 2.7 / 4.0 | 17.3 / 22.8 |
| Webman + Swow | 543.4 / 697.4 | 122.59 / 89.63 | 152.13 / 106.72 | 1.842 / 2.865 | 83.6 / 89.1 | 4.17 / 4.20 | 2.5 / 3.8 | 16.6 / 21.8 |
| Symfony PHP (objects) | 444.9 / 575.1 | 100.70 / 75.23 | 108.70 / 78.56 | 2.243 / 3.457 | 94.7 / 95.3 | 4.33 / 5.07 | 2.3 / 3.2 | 13.8 / 17.6 |
| Hypervel + Swoole | 366.7 / 418.6 | 216.64 / 152.77 | 229.18 / 158.02 | 2.728 / 4.723 | 93.1 / 93.3 | 4.93 / 4.85 | 2.4 / 2.6 | 16.5 / 19.7 |
| FastLara (classic) | 187.0 / 244.8 | 232.38 / 178.88 | 245.44 / 185.66 | 5.316 / 7.996 | 74.3 / 77.7 | 8.22 / 8.84 | 1.3 / 1.7 | 11.9 / 15.6 |
| Laravel PHP | 136.8 / 154.9 | 312.45 / 275.07 | 325.76 / 283.52 | 7.310 / 12.887 | 146.4 / 152.8 | 10.87 / 10.88 | 0.9 / 1.3 | 7.5 / 8.7 |
| Yii3 + FrankenPHP ⚠ | 136.6 / 185.8 | 314.50 / 242.37 | 363.39 / 255.04 | 4.403 / 5.738 | 53.1 / 59.3 | 11.76 / 11.52 | 1.3 / 1.8 | 64.9 / 85.3 |
| Laravel PHP (classic) | 98.8 / 118.5 | 428.93 / 355.71 | 445.06 / 363.90 | 10.115 / 16.850 | 70.0 / 74.3 | 13.64 / 14.72 | 0.8 / 1.0 | 7.6 / 8.7 |
| Tempest + FrankenPHP | 81.6 / 89.8 | 502.14 / 460.93 | 526.08 / 472.70 | 12.222 / 21.885 | 76.7 / 79.0 | 15.88 / 16.94 | 0.7 / 0.9 | 4.8 / 5.6 |

### Raw SQL / Query Builder

| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) | zrk CPU % | DB CPU % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Webman + Fiber ⚠ | 2446.2 / 3210.1 | 25.86 / 21.46 | 31.56 / 28.52 | 0.408 / 0.585 | 60.5 / 80.9 | 1.61 / 1.57 | 10.6 / 16.2 | 55.5 / 88.2 |
| Symfony + Swoole (DBAL) ⚠ | 2231.3 / 3111.3 | 33.65 / 33.52 | 57.33 / 48.91 | 0.435 / 0.515 | 52.2 / 52.5 | 1.60 / 1.61 | 10.5 / 16.0 | 55.3 / 85.0 |
| Webman + Swoole ⚠ | 2195.9 / 3409.7 | 28.14 / 20.18 | 35.28 / 28.02 | 0.455 / 0.569 | 77.1 / 109.9 | 1.55 / 1.74 | 9.3 / 16.9 | 51.2 / 94.5 |
| Webman + Swow ⚠ | 2154.2 / 3232.5 | 28.55 / 21.53 | 35.89 / 27.18 | 0.464 / 0.606 | 69.0 / 105.4 | 1.64 / 1.72 | 8.8 / 15.7 | 48.8 / 87.9 |
| Symfony + TrueAsync (Spawn, DBAL) | 2052.5 / 1983.5 | 22.68 / 23.51 | 24.30 / 25.26 | 0.487 / 0.504 | 52.7 / 52.5 | 1.49 / 1.96 | 8.9 / 8.9 | 46.8 / 46.1 |
| Laravel Go (Query Builder) | 1570.7 / 1977.8 | 38.26 / 32.44 | 45.36 / 39.18 | 0.636 / 0.997 | 36.9 / 63.7 | 1.98 / 2.30 | 7.4 / 10.3 | 43.5 / 59.6 |
| Symfony + FrankenPHP (DBAL) | 1541.1 / 2299.3 | 35.22 / 20.30 | 42.00 / 22.71 | 0.577 / 0.842 | 102.1 / 81.6 | 1.82 / 2.23 | 6.8 / 11.8 | 36.6 / 61.7 |
| Symfony PHP (DBAL) | 832.8 / 1151.7 | 54.93 / 38.48 | 59.31 / 41.17 | 1.192 / 1.702 | 91.7 / 83.3 | 2.84 / 3.33 | 4.1 / 6.2 | 23.6 / 33.3 |
| FastLara (projection) | 737.3 / 1026.0 | 62.00 / 43.60 | 66.98 / 46.51 | 1.342 / 1.886 | 114.9 / 105.1 | 3.13 / 3.49 | 3.9 / 5.6 | 29.4 / 40.2 |
| Laravel PHP (projection) | 638.5 / 836.6 | 71.26 / 52.56 | 76.64 / 55.34 | 1.555 / 2.348 | 155.3 / 156.8 | 3.45 / 3.40 | 3.3 / 4.5 | 24.9 / 33.9 |
| Tempest + FrankenPHP | 327.8 / 379.1 | 133.31 / 110.05 | 141.63 / 114.14 | 3.020 / 5.031 | 76.5 / 88.3 | 4.89 / 5.11 | 2.1 / 2.3 | 11.4 / 12.9 |

⚠ Generator or database reached 85% average CPU in at least one capacity trial; scaling may be limited.

Median of three 60-second measurements per CPU profile.

<!-- BENCHMARK_RESULTS_END -->

## Methodology

| Resource | Allocation |
| --- | --- |
| Application | 1 or 2 vCPU / 4 GiB |
| Database | 1 vCPU / 4 GiB |
| Load generator | 1 vCPU (zrk 3.0.5) |

- Identical datasets and API contracts.
- 15-second warmup, 60-second measurements, three repetitions on parallel runners.
- Closed-loop throughput with 40 concurrent clients and no RPS cap; fixed-rate latency at 50 RPS.
- Median RPS, p95/p99 latency, CPU per request and peak memory.

Symfony + TrueAsync uses Symfony 8.2, Spawn 0.2.3 and TrueAsync 1.1.0 (PHP 8.6 development build), with one native server worker, function JIT and Spawn’s PDO pool. Both ORM scalar projections and DBAL reuse the existing Symfony application.

## Multi-CPU profile

The [multi-CPU workflow](.github/workflows/multicpu.yml) compares 1 and 2 application vCPUs on the same free four-vCPU runner, keeping MySQL pinned to CPU 2 and zrk 3.0.5 to CPU 3. Both profiles use the same 40 concurrent connections and 50 RPS fixed-rate latency test. Full response contract validation runs before each measurement; during load zrk checks status, gzip and content type. Vary is checked in the full contract because zrk’s Lua API collapses repeated header fields. Generator and database utilization are reported, and trials with either reaching 85% are flagged as potentially limited. Three repetitions run in parallel, each comparing all selected variants sequentially on the same runner: first the complete 1-vCPU pass, then the complete 2-vCPU pass. In both passes zrk stays on one CPU with one load thread; the unused CPU in the single-core pass remains outside the application, database and generator allocations. The combined report has separate ORM and Raw SQL tables, with every value shown as `1 vCPU / 2 vCPU`. Previous single-core k6 results are available in the [historical benchmark run](https://github.com/ihxnnxs/framework-benchmarks/actions/runs/48231214173).

## Database latency

On one host, an application reaches its MySQL in a few microseconds, so a query costs only the CPU it takes. In
production the database is another server: in one data center, or one availability zone of a cloud, a round trip is
about 100–500 µs. A runtime that blocks a worker on every query loses that time on each request; one that serves
other requests while a query is in flight, with coroutines or an event loop, does not.

[`compose.latency.yaml`](compose.latency.yaml) puts [`delayproxy`](delayproxy/delayproxy.c) in front of every
database. It holds each reply for `DELAY_US` microseconds (250 by default), and no application's settings change:

```bash
python3 k6/run-multicpu.py --variants all --db-latency-us 250
DELAY_US=250 docker compose -f compose.yaml -f compose.latency.yaml up -d symfony
```

Both workflows measure every runner twice, each on runners of its own: as it is, and with a 250 µs round trip
(their `db_latency_us` input; 0 skips it). Each summary, and the published results, then have a second ORM and Raw SQL
table with the latency. GitHub's runners differ in CPU, so the two halves of a shard can land on different machines:
compare rankings within a table, or dispatch the multi-CPU workflow with `same_runner`, which measures both latencies
back to back on each runner (`--db-latency-us 0,250`) and takes twice as long. The proxy shares the database's CPU and logs every ten seconds how late its replies went out. It sleeps on a timer until a reply is due;
on a virtual machine whose timers wake up late, `SPIN=1` makes it busy-poll instead, which uses a CPU.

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
python3 k6/run-multicpu.py --variants all
```

Requirements: Linux, Docker, cgroup v2, four available CPU cores and zrk 3.0.5.

Based on [Laravel's original benchmark](https://github.com/laravel/laravel-framework-benchmarking-2026). [Historical results](https://github.com/ihxnnxs/framework-benchmarks/blob/9207832/README.md#reproduce-the-http-benchmarks).
