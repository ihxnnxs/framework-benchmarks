<?php

use App\Kernel;
use Symfony\Component\HttpFoundation\Request;

require dirname(__DIR__) . '/vendor/autoload.php';

ignore_user_abort(true);
$kernel = new Kernel('prod', false);
$kernel->boot();

$handler = static function () use ($kernel): void {
    $request = Request::createFromGlobals();
    $response = $kernel->handle($request);
    $response->send();
    $kernel->terminate($request, $response);
};

$maxRequests = (int) getenv('FRANKENPHP_MAX_REQUESTS');
for ($requestCount = 0; $maxRequests === 0 || $requestCount < $maxRequests; ++$requestCount) {
    if (!frankenphp_handle_request($handler)) {
        break;
    }
}

$kernel->shutdown();
