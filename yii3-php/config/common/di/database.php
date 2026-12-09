<?php

declare(strict_types=1);

use Yiisoft\Db\Connection\ConnectionInterface;
use Yiisoft\Db\Mysql\Connection;
use Yiisoft\Db\Mysql\Driver;

return [
    ConnectionInterface::class => [
        'class' => Connection::class,
        '__construct()' => [
            'driver' => new Driver(
                'mysql:host=' . getenv('DB_HOST') . ';port=3306;dbname=benchmark;charset=utf8mb4',
                'benchmark',
                'benchmark',
                [PDO::ATTR_PERSISTENT => true, PDO::ATTR_STRINGIFY_FETCHES => false],
            ),
        ],
    ],
];
