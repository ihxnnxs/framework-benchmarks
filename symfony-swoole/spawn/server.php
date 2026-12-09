<?php

use App\Kernel;
use Spawn\Symfony\Server\TrueAsyncServer;

require dirname(__DIR__) . '/vendor/autoload.php';

$server = new TrueAsyncServer('0.0.0.0', 8080, [
    'kernel_class' => Kernel::class,
    'kernel_env' => 'prod',
    'kernel_debug' => false,
    'workers' => 1,
    'compression' => true,
]);
$server->start();
