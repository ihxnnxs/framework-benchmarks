<?php

declare(strict_types=1);

use Tempest\Router\WorkerModeApplication;

ignore_user_abort(true);
require_once __DIR__ . '/../vendor/autoload.php';
$app = WorkerModeApplication::boot(root: __DIR__ . '/..');
$handler = static function () use ($app): void {
    $app->run();
};
$maxRequests = (int) ($_SERVER['MAX_REQUESTS'] ?? 10000);
for ($n = 0; $maxRequests === 0 || $n < $maxRequests; $n++) {
    $keepRunning = frankenphp_handle_request(callback: $handler);
    gc_collect_cycles();
    if (! $keepRunning) {
        break;
    }
}
