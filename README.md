# Framework benchmarks

Based on the original [Laravel framework benchmarking repository](https://github.com/laravel/laravel-framework-benchmarking-2026) and [blog post](https://laravel.com/blog/laravel-rust-benchmark).

## Automated benchmarks

[![Framework benchmarks](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml/badge.svg)](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml)

### Latest results

<!-- BENCHMARK_RESULTS_START -->

The leaderboard is updated automatically after a complete successful benchmark on the main branch.

<!-- BENCHMARK_RESULTS_END -->

The weekly and manually triggered GitHub Actions suite runs all selected frameworks sequentially on the same Ubuntu runner. Pull requests automatically benchmark only new or changed implementations; changes to the shared benchmark harness test every implementation. Merging a pull request does not trigger another run. The application and database each use one logical CPU; the load generator uses the remaining two. Every variant must return four correct feed pages and all 200 correct detail responses with JSON and gzip before it can be measured.

Each variant runs a 15-second warmup, a 60-second closed-loop capacity test (40 concurrent clients), and a 60-second fixed-rate latency test (50 RPS), repeated three times in rotating order. Pull requests use 30-second measurement profiles and the same contract. The summary reports median successful throughput, p95/p99 latency, CPU per request and peak cgroup memory. Failed responses, checks and dropped arrivals invalidate a trial; a failing implementation does not prevent other implementations from being measured. The table, logs and environment metadata are available in the [workflow runs](https://github.com/ihxnnxs/framework-benchmarks/actions/workflows/benchmark.yml). Compare results from the same run; hosted runner hardware can vary.

To reproduce on a dedicated four-CPU Linux host with Docker and cgroup v2:

```sh
python3 k6/run-ci.py --variants laravel,fastlara --repeats 3 --duration 60
```

The historical local results below use a different overload methodology and are not part of the automated ranking. Contributions for additional frameworks, runtimes and workloads are welcome.

To add a framework or runtime, provide its application and Dockerfile, register its application/database services in `compose.yaml`, allocate its CPUs in `compose.ci.yaml`, and add its service name, database, host port and source paths to `benchmarks.json`. Open a pull request; the benchmark job will verify the contract and produce its results table.

The framework configurations implement the same small JSON API. Each uses MySQL and exposes `GET /api/v1/chirps` for a paginated feed and `GET /api/v1/chirps/{id}` for a single chirp.

| Application | Stack |
| --- | --- |
| [Laravel Rust](laravel-rust/) | Laravel Rust 0.2.0, built-in MySQL support, Caddy for gzip. Historical measurements use 0.1.0. |
| [Laravel PHP](laravel-php/) | PHP 8.5, Laravel 13, Eloquent, Octane on FrankenPHP. |
| [FastLara](https://github.com/FastLara/laravel) | PHP 8.5, optimized Laravel 13, Eloquent, Octane on FrankenPHP. |
| [Symfony](symfony-swoole/) | PHP 8.5, Symfony 8.2, Doctrine ORM 3.8, Swoole 6.2.6 or FrankenPHP 1.14.0. |
| [Tempest](tempest-php/) | PHP 8.5, Tempest 3.21, native query builder, FrankenPHP worker mode. |
| [Webman](workerman-webman/) | PHP 8.5, Webman (Workerman) with Fiber, Swoole 6.2.6 or Swow 2.2.0 event loop, Cycle ORM 2, Caddy for gzip. |

## Reproduce the HTTP benchmarks

### 1. Configure and start the benchmark apps

These tests run locally in Docker on an AMD Ryzen 7 8845HS (8 cores, 16 threads), with 14.9 GiB usable RAM and a 1 TB NVMe SSD, on Linux. They are not directly comparable to Laravel Cloud HTTPS results.

| Resource | Configuration |
| --- | --- |
| Each app | 1 vCPU / 4 GiB |
| Each app's database | Dedicated MySQL 8.4, 1 vCPU / 4 GiB |
| Load generator | 2 vCPU / 8 GiB, k6 v2.3.0 |

Symfony uses a persistent kernel per worker, Doctrine scalar hydration, and ORM joins. The final run used two workers, base mode, tracing JIT with a 64 MiB buffer, and worker recycling every 10,000 requests. No SQL results or HTTP responses are cached. Laravel PHP uses four Octane workers; Laravel Rust uses a maximum of 20 database connections. The HTTP servers differ, and all local requests use HTTP with gzip.

Symfony + FrankenPHP uses the same Symfony application and scalar hydration, four persistent workers, tracing JIT (64 MiB), and worker recycling every 500 requests, matching the local Octane worker settings.

An additional Laravel PHP run uses tracing JIT (64 MiB), `toBase()`, an SQL join and explicit JSON serialization instead of Eloquent model hydration. The original Eloquent implementation remains the default.

Tempest uses two persistent FrankenPHP workers, persistent database connections, production discovery caches, function JIT (64 MiB), and worker recycling every 10,000 requests. Tracing JIT crashed during startup in this configuration, so it was not used for the measured run. Queries use the framework's native query builder and scalar projections, without model hydration.

```sh
export SWOOLE_MODE=base SWOOLE_WORKERS=2 SWOOLE_REACTORS=1
export SWOOLE_MAX_REQUESTS=10000 SWOOLE_JIT=tracing SWOOLE_JIT_BUFFER_SIZE=64M
export BENCHMARK_HYDRATION=scalar
export BENCH_UID=$(id -u) BENCH_GID=$(id -g)
docker compose build symfony symfony-frankenphp laravel rust tempest
```

### 2. Verify the deployment

Each application seeds the original 10 authors and 200 chirps. The original k6 script verifies gzip, pagination and detail responses. A separate comparison of 615 responses (all 200 detail IDs and five feed requests per framework) found equivalent JSON data after normalizing timestamp precision and URL origins, and accounting for Laravel PHP's additional pagination-link `page` field.

### 3. Run k6 from the separate generator

Run on an otherwise idle machine. The original workload is unchanged: `steady` holds 50 RPS for five minutes; `ramp` increases offered load linearly from 1 to 2,000 RPS over 20 minutes. Both use 200 preallocated VUs, a 1,500-VU cap, and five-second request timeouts. The mix is 50% latest feed, 20% next page, 10% previous page, and 20% detail reads.

```sh
mkdir -p results
for variant in symfony symfony-frankenphp laravel rust laravel-projection-jit tempest; do
  app="$variant"
  export BENCHMARK_PROJECTION=false LARAVEL_JIT=disable
  if [ "$variant" = laravel-projection-jit ]; then
    app=laravel
    export BENCHMARK_PROJECTION=true LARAVEL_JIT=tracing LARAVEL_JIT_BUFFER_SIZE=64M
  fi
  docker compose up -d "$app"
  case "$app" in symfony) port=28381;; symfony-frankenphp) port=28389;; laravel) port=28382;; rust) port=28383;; tempest) port=28385;; esac
  until curl -fsS --compressed -H "Host: $app:8080" "http://127.0.0.1:$port/api/v1/chirps" >/dev/null; do sleep 1; done
  for profile in steady ramp; do
    dir="results/$variant-$profile"
    mkdir -p "$dir"
    docker stats --format '{{json .}}' "$(docker compose ps -q "$app")" > "$dir/resources.jsonl" &
    monitor=$!
    date -u +%Y-%m-%dT%H:%M:%S.%3NZ > "$dir/start-utc.txt"
    docker compose run --rm k6 run -e BASE_URL="http://$app:8080" -e PROFILE="$profile" \
      --out "json=/$dir/samples.json.gz" /benchmark.js > "$dir/summary.txt" 2>&1
    kill "$monitor"
    date -u +%Y-%m-%dT%H:%M:%S.%3NZ > "$dir/end-utc.txt"
  done
  db="$app-db"
  [ "$app" != symfony-frankenphp ] || db=symfony-db
  docker compose stop "$app" "$db"
done
```

### 4. Read the results

Use the original methodology: select the full ten-second ramp window with the most successful requests and zero HTTP failures; report its latency percentiles and dropped iterations separately. For steady, select the earliest full window with the highest successful throughput. RAM is the peak over the entire run.

```sh
python symfony-swoole/score.py results/symfony-ramp 1200 ramp
python symfony-swoole/score.py results/symfony-steady 300 steady
```

| Application | Ramp RPS | p50 (ms) | p95 (ms) | p99 (ms) | Peak RAM (MiB) | Window drops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Symfony + Swoole | 1990.4 | 0.590 | 1.588 | 8.074 | 72.67 | 0 |
| Symfony + FrankenPHP | 1991.1 | 0.788 | 18.530 | 32.581 | 100.2 | 0 |
| Laravel Rust | 1991.0 | 0.681 | 2.167 | 10.016 | 85.94 | 0 |
| [FastLara](https://github.com/FastLara/laravel) | 1141.6 | 1316.445 | 1373.086 | 1381.969 | 415.86 (RSS) | 8160 |
| Laravel PHP (JIT + `toBase()`) | 1061.1 | 1399.674 | 1486.400 | 1499.084 | 537.5 | 8313 |
| Tempest + FrankenPHP | 616.2 | 2409.861 | 2704.643 | 2745.452 | 244.5 | 12083 |
| Laravel PHP (original Eloquent) | 137.0 | 4091.344 | 4308.881 | 4413.266 | 313.8 | 19 |

Both Symfony variants, Laravel Rust and the optimized Laravel PHP run recorded zero HTTP failures across their full ramp runs. The optimized Laravel PHP run dropped 285,733 iterations over the full ramp; the original Eloquent run recorded 93.26% HTTP failures overall. Both Symfony variants and Laravel Rust also recorded zero dropped iterations across the full ramp. These are local measurements, with Symfony tuned across several runtime configurations; they do not establish language-wide performance rankings.

At 50 RPS for five minutes, Symfony + FrankenPHP recorded p50/p95/p99 of 1.350/2.204/2.553 ms, mean application CPU of 4.45%, peak RAM of 79 MiB, and zero HTTP failures or drops.

Tempest recorded zero HTTP failures and 607,516 dropped iterations across the ramp. At 50 RPS, its full-run mean was 3.61 ms (p50/p95/p99: 3.29/5.66/6.75 ms). See the [Tempest benchmark notes](tempest-php/README.md) for details.

[FastLara](https://github.com/FastLara/laravel) was measured separately using the unchanged Eloquent Chirper application, PHP 8.5.13, one logical application CPU, four FrankenPHP workers, recycling every 500 requests, tracing JIT with a 64 MiB buffer, and the original 25-minute workload. It achieved 1,141.6 peak successful RPS (8.3× the historical Laravel PHP baseline), with zero HTTP failures and failed checks, and 282,087 dropped iterations across the ramp. Peak memory is process RSS rather than container-accounted RAM. The peak is an overload window, not sustainable throughput.

### 5. Clean up

```sh
docker compose stop
```
