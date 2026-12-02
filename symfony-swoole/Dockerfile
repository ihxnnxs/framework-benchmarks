FROM php:8.5-cli
COPY --from=mlocati/php-extension-installer:2 /usr/bin/install-php-extensions /usr/local/bin/
RUN install-php-extensions pdo_mysql opcache zip swoole-6.2.6
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
WORKDIR /app
COPY . .
RUN composer install --no-dev --prefer-dist --no-interaction --optimize-autoloader \
    && DATABASE_URL=mysql://benchmark:benchmark@localhost:3306/benchmark php bin/console cache:warmup
RUN printf 'opcache.enable_cli=1\nopcache.validate_timestamps=0\ndate.timezone=UTC\n' > /usr/local/etc/php/conf.d/benchmark.ini
CMD ["sh", "-c", "php bin/seed.php && exec php -d opcache.jit=${SWOOLE_JIT:-disable} -d opcache.jit_buffer_size=${SWOOLE_JIT_BUFFER_SIZE:-0} bin/server.php"]
