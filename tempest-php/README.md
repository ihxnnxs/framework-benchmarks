# Tempest + FrankenPHP benchmark

Tempest 3.21.0, PHP 8.5.13 ZTS, FrankenPHP worker mode, two workers, function JIT (64 MiB), persistent MySQL connections and production discovery cache. Each application and database is limited to 1 CPU / 4 GiB; k6 uses 2 CPUs / 8 GiB. The same original workload and seed data are used. The feed performs a count and a joined scalar projection through Tempest's native query builder; detail uses the same projection. No response or query result caching is used.

Tracing JIT crashed during discovery cache generation and when starting FrankenPHP workers. The measured run used function JIT, which passed the preflight checks. The worker lifecycle includes Tempest's normal shutdown/reset and garbage collection.

From the repository root:

```sh
export BENCH_UID=$(id -u) BENCH_GID=$(id -g)
docker compose up -d --build tempest
mkdir -p results
for profile in steady ramp; do
  docker compose run --rm k6 run -e BASE_URL=http://tempest:8080 -e PROFILE="$profile" \
    --out "json=/results/tempest-$profile.json.gz" /benchmark.js
done
docker compose stop tempest tempest-db
```

## Measured results (2026-12-03)

| Profile | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Window drops |
| --- | ---: | ---: | ---: | ---: | ---: |
| Steady | 50.0 | 3.324 | 5.820 | 6.760 | 0 |
| Ramp | 616.2 | 2409.861 | 2704.643 | 2745.452 | 12083 |

These are the selected ten-second windows, consistent with the root README's scoring methodology. The ramp recorded 593,083 HTTP requests, zero HTTP failures and zero failed response checks, and 607,516 dropped iterations across the entire run. Peak application RAM was 244.5 MiB. The full steady run had mean latency 3.61 ms and zero failures or drops.

Separate instrumented diagnostic runs suggest that a substantial part of the per-request cost occurs outside the application controller, including routing, dependency resolution and the framework shutdown/reset lifecycle. These are wall-clock measurements, not a CPU flame graph, and are not included in the benchmark scores.
