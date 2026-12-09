<?php

declare(strict_types=1);

use App\Http\Controllers\ChirpController;
use Hypervel\Support\Facades\Route;

Route::get('/up', [ChirpController::class, 'health']);
