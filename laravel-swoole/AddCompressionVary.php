<?php

namespace App\Listeners;

use Laravel\Octane\Events\RequestHandled;

final class AddCompressionVary
{
    public function handle(RequestHandled $event): void
    {
        $event->response->setVary('Accept-Encoding', false);
    }
}
