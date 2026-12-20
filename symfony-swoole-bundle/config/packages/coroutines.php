<?php

use Symfony\Component\DependencyInjection\Loader\Configurator\ContainerConfigurator;

// Coroutines are on unless the image was built with SWOOLE_COROUTINES=off (Dockerfile): the container is compiled
// while the image is built, so the switch is read here and not from the environment at run time.
return static function (ContainerConfigurator $container): void {
    $container->extension('swoole', [
        'platform' => ['coroutines' => ['enabled' => getenv('SWOOLE_COROUTINES') !== 'off']],
    ]);
};
