<?php

declare(strict_types=1);

use Tempest\Database\Config\MysqlConfig;

use function Tempest\env;

return MysqlConfig::fromConnectionString(env('DATABASE_URL', default: 'mysql://benchmark:benchmark@localhost:3306/benchmark'), persistent: true);
