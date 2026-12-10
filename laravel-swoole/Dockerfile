FROM php:8.5-cli
COPY --from=mlocati/php-extension-installer:2 /usr/bin/install-php-extensions /usr/local/bin/
RUN install-php-extensions pdo_mysql opcache pcntl zip swoole-6.2.6
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
WORKDIR /app
COPY laravel-php/ ./
COPY laravel-swoole/octane.php /tmp/octane.php
COPY laravel-swoole/AddCompressionVary.php /app/app/Listeners/AddCompressionVary.php
RUN mv config/octane.php /app/octane-base.php \
    && mv /tmp/octane.php config/octane.php \
    && mkdir -p storage/framework/cache storage/framework/sessions storage/framework/views storage/logs bootstrap/cache \
    && composer install --no-dev --prefer-dist --optimize-autoloader --no-interaction
RUN printf 'opcache.enable_cli=1\nopcache.validate_timestamps=0\ndate.timezone=UTC\n' > /usr/local/etc/php/conf.d/benchmark.ini
CMD ["sh", "-c", "printf 'opcache.jit=%s\nopcache.jit_buffer_size=%s\n' \"${LARAVEL_JIT:-tracing}\" \"${LARAVEL_JIT_BUFFER_SIZE:-64M}\" > /usr/local/etc/php/conf.d/benchmark-jit.ini && php artisan config:cache && php artisan route:cache && php artisan migrate --force && exec php artisan octane:swoole --host=0.0.0.0 --port=${PORT:-8080} --workers=4 --task-workers=0 --max-requests=0"]
