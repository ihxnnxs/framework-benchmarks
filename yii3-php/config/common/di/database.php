<?php

declare(strict_types=1);

use Yiisoft\Cache\File\FileCache;
use Yiisoft\Db\Cache\SchemaCache;
use Yiisoft\Db\Connection\ConnectionInterface;
use Yiisoft\Db\Mysql\Connection;
use Yiisoft\Db\Mysql\Driver;
use Yiisoft\Definitions\Reference;

return [
    SchemaCache::class => [
        '__construct()' => [
            'psrCache' => Reference::to(FileCache::class),
        ],
    ],
    ConnectionInterface::class => [
        'class' => Connection::class,
        '__construct()' => [
            'driver' => new Driver(
                'mysql:host=' . getenv('DB_HOST') . ';port=3306;dbname=benchmark;charset=utf8mb4',
                'benchmark',
                'benchmark',
                [PDO::ATTR_PERSISTENT => true, PDO::ATTR_STRINGIFY_FETCHES => false],
            ),
            'schemaCache' => Reference::to(SchemaCache::class),
        ],
    ],
];
