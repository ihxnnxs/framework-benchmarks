<?php

declare(strict_types=1);

use App\Http\Controllers\ChirpController;
use Hypervel\Support\Facades\Route;

Route::get('/v1/chirps', [ChirpController::class, 'index']);
Route::get('/v1/chirps/{id}', [ChirpController::class, 'show']);
