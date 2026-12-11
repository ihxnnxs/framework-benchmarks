# Webman + Cycle ORM benchmark app

The Chirper API on [webman](https://www.workerman.net) (Workerman, Fiber coroutines)
with [Cycle ORM 2](https://cycle-orm.com) wired in through the
[klobanov/webman-cycle-orm](https://packagist.org/packages/klobanov/webman-cycle-orm)
plugin: coroutine-safe pooled connections, per-request ORM heaps, annotated entities
(`app/model`), and `cycle:*` console commands (`php webman cycle:…`, requires the
bundled `webman/console`).

Caddy terminates gzip and reverse-proxies to webman on `127.0.0.1:8081`
(The benchmark requires `Content-Encoding: gzip`; Workerman does not compress responses itself).

## Configuration

| Env var | Default | Meaning |
| --- | --- | --- |
| `WEBMAN_WORKERS` | `2` | webman worker processes. |
| `WEBMAN_EVENT_LOOP` | `fiber` | `fiber` — PHP Fibers on ext-event loop; `swoole` — Swoole 6.2.6 event loop and coroutines; `swow` — Swow 2.2.0 event loop and coroutines. The coroutine driver follows the loop, and the ORM connection pool works on all three. Each loop has its own image and compose service (`webman`, `webman-swoole`, `webman-swow`): Swoole and Swow conflict and never share a container. |
| `WEBMAN_PORT` | `8081` | Internal webman listen port (behind Caddy). |
| `WEBMAN_JIT` / `WEBMAN_JIT_BUFFER_SIZE` | `tracing` / `64M` | opcache JIT mode and buffer. |
| `DB_CONNECTION_SOURCE` | `pooled` | Plugin connection strategy: `per-context` \| `pooled` \| `process-shared`. |
| `DB_MIN_CONNECTIONS` / `DB_MAX_CONNECTIONS` | `1` / `20` | Pool bounds per worker (pooled source). |
| `DB_HOST` / `DB_PORT` / `DB_DATABASE` / `DB_USERNAME` / `DB_PASSWORD` | see `config/plugin/klobanov/cycle-orm/config.php` | MySQL connection. |
| `BENCHMARK_HYDRATION` | `object` (`scalar` in compose) | `object` — Cycle ORM entity hydration with eager `load('author')`; `scalar` — raw SQL join through `Cycle::database()` with array rows, like the other frameworks' scalar mode. |
| `DATABASE_URL` | — | Used by `bin/seed.php` only (same schema/seed as the other apps: 10 authors, 200 chirps). |

The ORM schema is compiled per worker from entity attributes and cached in
`runtime/cycle-orm/schema.php`; run `php webman cycle:schema:dump` at deploy time to
pre-compile it. Table schema is created by `bin/seed.php` (no migrations run).

## Run

From the repository root (one service per event loop; Swoole and Swow live in
separate images and containers because the extensions conflict):

```sh
docker compose build webman webman-swoole webman-swow
docker compose up -d webman          # Fiber + ext-event, port 28384
docker compose up -d webman-swoole   # Swoole 6.2.6, port 28390
docker compose up -d webman-swow     # Swow 2.2.0, port 28387
curl --compressed http://127.0.0.1:28384/api/v1/chirps
```

To run the shared zrk suite from the repository root:

```sh
python3 benchmarks/run.py --variants webman,webman-swoole,webman-swow,webman-orm,webman-swoole-orm,webman-swow-orm
```
