# syntax=docker/dockerfile:1

# Symfony on swoole-bundle (its develop branch, from Packagist): PHP 8.6 (NTS) on Debian, OpenSwoole compiled in.
# Swoole does not build on PHP 8.6. Coroutines are on; SWOOLE_COROUTINES=off builds the same image without them.
ARG PHP_TAG="8.6-nts-bookworm"

FROM php:${PHP_TAG} AS extensions
RUN apt-get update && apt-get install -y --no-install-recommends git libssl-dev libcurl4-openssl-dev libffi-dev \
        zlib1g-dev libbrotli-dev && rm -rf /var/lib/apt/lists/*
RUN docker-php-ext-install -j"$(nproc)" pdo_mysql pcntl ffi && \
    if ! php -m | grep -qi '^zend opcache$'; then docker-php-ext-install opcache; fi
ARG SWOOLE_VERSION="v26.11.1"
RUN set -eux; \
    git clone --depth 1 --branch "${SWOOLE_VERSION}" https://github.com/openswoole/ext-openswoole.git /tmp/swoole; \
    cd /tmp/swoole && phpize && ./configure --enable-openssl --enable-hook-curl && make -j"$(nproc)" && make install; \
    docker-php-ext-enable openswoole; rm -rf /tmp/swoole

FROM php:${PHP_TAG}
RUN apt-get update && apt-get install -y --no-install-recommends git unzip libffi8 libcurl4 libbrotli1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=extensions /usr/local/lib/php/extensions/ /usr/local/lib/php/extensions/
COPY --from=extensions /usr/local/etc/php/conf.d/ /usr/local/etc/php/conf.d/
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
RUN printf 'opcache.enable_cli=1\nopcache.validate_timestamps=0\ndate.timezone=UTC\nffi.enable=1\n' > /usr/local/etc/php/conf.d/benchmark.ini
# With coroutines on, the tracing JIT needs more side exits than its default 8192 counters (one pool for all
# traces) hold: once they are used up, every new trace aborts with "too many side exits", is blacklisted, and its
# code stays in the interpreter. These limits keep the hot code compiled.
RUN printf 'opcache.jit_max_exit_counters=65536\nopcache.jit_max_root_traces=4096\n' > /usr/local/etc/php/conf.d/jit.ini
# swoole-bundle refuses to boot without it
ENV APP_RUNTIME_MODE="web=1&worker=1"
# Read as the container is compiled below (config/packages/coroutines.php).
ARG SWOOLE_COROUTINES="on"
ENV SWOOLE_COROUTINES="${SWOOLE_COROUTINES}"
WORKDIR /app
COPY . .
ARG SWOOLE_BUNDLE_VERSION="dev-develop"
RUN composer require --no-interaction --no-scripts --update-no-dev --with-all-dependencies \
        "swoole-bundle/swoole-bundle:${SWOOLE_BUNDLE_VERSION}" 'swoole-bundle/resetter-bundle:^2.3' \
        'lisachenko/z-engine:8.6.x-dev' 'openswoole/core:^26.11' 'symfony/http-client:^8.0' \
    && composer install --no-dev --prefer-dist --no-interaction --optimize-autoloader \
    && APP_ENV=prod APP_DEBUG=0 DATABASE_URL=mysql://benchmark:benchmark@localhost:3306/benchmark php bin/console cache:warmup
CMD ["sh", "bin/start.sh"]
