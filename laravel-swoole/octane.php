<?php

$config = require dirname(__DIR__) . '/octane-base.php';
$config['listeners'][\Laravel\Octane\Events\RequestHandled::class][] = \App\Listeners\AddCompressionVary::class;
$config['swoole'] = [
    'mode' => SWOOLE_BASE,
    'options' => [
        'http_compression' => true,
        'http_compression_level' => 6,
        'compression_min_length' => 1,
    ],
];

return $config;
