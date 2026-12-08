<?php

declare(strict_types=1);

use support\Log;
use support\Request;
use app\process\Http;

return [
    'webman' => [
        'handler' => Http::class,
        // Caddy terminates gzip and proxies here (see Caddyfile.benchmark).
        'listen' => 'http://127.0.0.1:' . (getenv('WEBMAN_PORT') ?: 8081),
        'count' => (int) (getenv('WEBMAN_WORKERS') ?: 2),
        'user' => '',
        'group' => '',
        'reusePort' => false,
        'max_requests' => (int) (getenv('WEBMAN_MAX_REQUESTS') ?: 0),
        'context' => [],
        'constructor' => [
            'requestClass' => Request::class,
            'logger' => Log::channel('default'),
            'appPath' => app_path(),
            'publicPath' => public_path(),
        ],
    ],
];
