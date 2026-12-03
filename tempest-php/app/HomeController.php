<?php

namespace App;

use Tempest\Http\Responses\Json;
use Tempest\Router\Get;
use Tempest\View\View;

use function Tempest\View\view;

final readonly class HomeController
{
    #[Get('/up')]
    public function health(): Json
    {
        return new Json(['status' => 'ok']);
    }

    #[Get('/')]
    public function __invoke(): View
    {
        return view('./home.view.php');
    }
}
