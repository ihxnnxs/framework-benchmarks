<?php

declare(strict_types=1);

// The coroutine driver follows the event loop (workerman/coroutine maps
// Events\Swoole -> Swoole coroutines, Events\Swow -> Swow, anything else -> Fiber),
// so the loop is selected globally here rather than per process.
$eventLoop = match (getenv('WEBMAN_EVENT_LOOP') ?: 'fiber') {
    'fiber' => extension_loaded('event') ? Workerman\Events\Event::class : '',
    'swoole' => Workerman\Events\Swoole::class,
    'swow' => Workerman\Events\Swow::class,
    default => throw new RuntimeException('WEBMAN_EVENT_LOOP must be fiber, swoole or swow.'),
};

return [
    'event_loop' => $eventLoop,
    'stop_timeout' => 2,
    'pid_file' => runtime_path() . '/webman.pid',
    'status_file' => runtime_path() . '/webman.status',
    'stdout_file' => runtime_path() . '/logs/stdout.log',
    'log_file' => runtime_path() . '/logs/workerman.log',
    'max_package_size' => 10 * 1024 * 1024,
];
