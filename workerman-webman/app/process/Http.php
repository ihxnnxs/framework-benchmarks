<?php

declare(strict_types=1);

namespace app\process;

use Webman\App;
use Webman\Http\Request;
use Workerman\Connection\TcpConnection;

class Http extends App
{
    private static int $requests = 0;
    private static ?int $maxRequests = null;
    private static bool $reloadSent = false;

    /**
     * @param TcpConnection $connection
     * @param Request $request
     */
    public function onMessage($connection, $request)
    {
        self::$maxRequests ??= (int) config('process.webman.max_requests', 0);
        if (self::$maxRequests > 0 && ++self::$requests >= self::$maxRequests && !self::$reloadSent) {
            self::$reloadSent = true;
            // SIGUSR2 = graceful reload: the master replaces workers one by one,
            // letting in-flight requests finish. The counter resets in the new process.
            posix_kill(posix_getppid(), SIGUSR2);
        }
        parent::onMessage($connection, $request);
    }
}
