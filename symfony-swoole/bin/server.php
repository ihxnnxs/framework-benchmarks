<?php

use App\Kernel;
use Swoole\Http\Server;
use Symfony\Component\HttpFoundation\Request;

require dirname(__DIR__) . '/vendor/autoload.php';

$mode = getenv('SWOOLE_MODE') === 'base' ? SWOOLE_BASE : SWOOLE_PROCESS;
$server = new Server('0.0.0.0', (int) (getenv('PORT') ?: 8080), $mode);
$settings = [
    'worker_num' => (int) (getenv('SWOOLE_WORKERS') ?: 4),
    'enable_coroutine' => false,
    'http_compression' => true,
    'http_compression_level' => 6,
    'compression_min_length' => 1,
    'max_request' => (int) (getenv('SWOOLE_MAX_REQUESTS') ?: 500),
];
if (getenv('SWOOLE_REACTORS')) {
    $settings['reactor_num'] = (int) getenv('SWOOLE_REACTORS');
}
$server->set($settings);
$kernel = null;
$server->on('workerStart', static function () use (&$kernel): void {
    $kernel = new Kernel('prod', false);
    $kernel->boot();
});
$server->on('request', static function ($incoming, $outgoing) use (&$kernel): void {
    $uri = $incoming->server['request_uri'];
    if (!empty($incoming->server['query_string'])) {
        $uri .= '?' . $incoming->server['query_string'];
    }
    $parameters = [];
    foreach ($incoming->header ?? [] as $name => $value) {
        $parameters['HTTP_' . strtoupper(str_replace('-', '_', $name))] = $value;
    }
    $request = Request::create($uri, $incoming->server['request_method'], server: $parameters);
    $response = $kernel->handle($request);
    $response->setVary('Accept-Encoding', false);
    $outgoing->status($response->getStatusCode());
    foreach ($response->headers->all() as $name => $values) {
        $outgoing->header($name, implode(', ', $values));
    }
    $outgoing->end($response->getContent());
    $kernel->terminate($request, $response);
});
$server->start();
