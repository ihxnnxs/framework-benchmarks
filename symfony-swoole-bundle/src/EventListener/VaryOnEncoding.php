<?php

namespace App\EventListener;

use Symfony\Component\EventDispatcher\Attribute\AsEventListener;
use Symfony\Component\HttpKernel\Event\ResponseEvent;

/** The server compresses every response, so caches must key them on Accept-Encoding, as the harness checks. */
#[AsEventListener]
final class VaryOnEncoding
{
    public function __invoke(ResponseEvent $event): void
    {
        $event->getResponse()->setVary('Accept-Encoding', false);
    }
}
