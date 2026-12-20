#!/bin/sh
# With coroutines one worker serves many requests at once, so the server runs one worker per CPU the container
# may use (its CPU quota, and the CPUs it is pinned to): more workers on the same CPUs only switch between them.
set -eu
if [ -z "${SWOOLE_WORKERS:-}" ]; then
    SWOOLE_WORKERS=$(nproc)
    if [ -r /sys/fs/cgroup/cpu.max ]; then
        read -r quota period < /sys/fs/cgroup/cpu.max
        if [ "$quota" != max ] && [ $(((quota + period - 1) / period)) -lt "$SWOOLE_WORKERS" ]; then
            SWOOLE_WORKERS=$(((quota + period - 1) / period))
        fi
    fi
    export SWOOLE_WORKERS
fi
php bin/seed.php
exec php -d opcache.jit="${SWOOLE_JIT:-disable}" -d opcache.jit_buffer_size="${SWOOLE_JIT_BUFFER_SIZE:-0}" \
    bin/console swoole:server:run --env=prod --no-debug
