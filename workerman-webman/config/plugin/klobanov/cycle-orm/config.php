<?php

declare(strict_types=1);

use Cycle\Database\Config\MySQL\TcpConnectionConfig;
use Cycle\Database\Config\SQLite\FileConnectionConfig;
use KLobanov\CycleOrm\Config\MySQLDriverConfig;
use KLobanov\CycleOrm\Config\SQLiteDriverConfig;

$env = static fn (string $key, mixed $default = null): mixed => getenv($key) !== false ? getenv($key) : $default;

return [
    // How database connections are acquired by each request/coroutine:
    //   per-context     - a new connection per request, released on request end (safest)
    //   pooled          - coroutine-safe pool reuse (recommended for production)
    //   process-shared  - one connection per process (fastest, only for blocking PDO)
    'connection_source' => $env('DB_CONNECTION_SOURCE', 'pooled'),

    // Pool options for the `pooled` source (can be overridden per connection).
    'pool' => [
        'min_connections' => (int) $env('DB_MIN_CONNECTIONS', 1),
        'max_connections' => (int) $env('DB_MAX_CONNECTIONS', 20),
        'wait_timeout' => (float) $env('DB_WAIT_TIMEOUT', 3.0),
        'idle_timeout' => (float) $env('DB_IDLE_TIMEOUT', 60.0),
        'heartbeat_interval' => (float) $env('DB_HEARTBEAT_INTERVAL', 50.0),
    ],

    // Cycle DatabaseProvider configuration (native format).
    'database' => [
        'default' => 'default',
        'aliases' => [],
        'databases' => [
            'default' => ['connection' => $env('DB_CONNECTION', 'mysql')],
        ],
        'connections' => [
            'mysql' => new MySQLDriverConfig(
                connection: new TcpConnectionConfig(
                    database: $env('DB_DATABASE', 'benchmark'),
                    host: $env('DB_HOST', '127.0.0.1'),
                    port: (int) $env('DB_PORT', 3306),
                    charset: $env('DB_CHARSET', 'utf8mb4'),
                    user: $env('DB_USERNAME', 'root'),
                    password: $env('DB_PASSWORD', ''),
                ),
                reconnect: true,
                queryCache: true,
            ),
            'sqlite' => new SQLiteDriverConfig(
                connection: new FileConnectionConfig(runtime_path('cycle-orm/database.sqlite')),
                queryCache: true,
            ),
        ],
    ],

    // ORM configuration.
    'orm' => [
        // 'annotated' — scan `entities` directories for PHP attributes
        // 'array'     — use the plain `schema` array below
        'mode' => 'annotated',

        // Directories scanned for entities/embeddings (annotated mode).
        'entities' => [
            app_path('model'),
        ],
        'exclude_entities' => [],

        // Plain Cycle schema (array mode).
        'schema' => [],

        // Default schema fragments applied to every entity.
        'default_schema_classes' => [],

        // Enable cycle/entity-behavior listeners (#[CreatedAt], #[UpdatedAt], …).
        'behaviors' => true,

        // Compile the schema once at deploy time (`php webman cycle:schema:dump`).
        // Set to null to disable caching and always compile at worker start.
        'schema_cache' => runtime_path('cycle-orm/schema.php'),
    ],

    // Versioned migrations (cycle/migrations).
    'migrations' => [
        // Where migration files are stored and generated. MUST be set.
        'directory' => base_path('database/cycle-orm/migrations'),

        // Table tracking executed migrations.
        'table' => 'cycle_orm_migrations',

        // Namespace of generated migration classes.
        'namespace' => 'Database\CycleOrm\Migrations',

        // true -> run migrations without confirmation prompts.
        'safe' => false,

        // Extra read-only migration directories (e.g. from vendor packages).
        'vendor_directories' => [],
    ],

    // SQL query logging through webman's `support\Log`.
    'logger' => [
        'enabled' => (bool) $env('DB_QUERY_LOG', false),
        'channel' => 'default',
        'level' => 'debug',
    ],
];
