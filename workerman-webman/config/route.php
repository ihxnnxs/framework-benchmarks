<?php

declare(strict_types=1);

use Webman\Route;
use app\controller\ChirpController;

Route::get('/api/v1/chirps', [ChirpController::class, 'index']);
Route::get('/api/v1/chirps/{id:\d+}', [ChirpController::class, 'show']);
