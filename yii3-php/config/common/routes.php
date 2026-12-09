<?php

declare(strict_types=1);

use App\Api\ChirpAction;
use Yiisoft\Router\Route;

return [
    Route::get('/up')->action([ChirpAction::class, 'health'])->name('health'),
    Route::get('/api/v1/chirps')->action([ChirpAction::class, 'index'])->name('chirps.index'),
    Route::get('/api/v1/chirps/{id:\\d+}')->action([ChirpAction::class, 'show'])->name('chirps.show'),
];
