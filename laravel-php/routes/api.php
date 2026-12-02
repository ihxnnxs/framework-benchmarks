<?php

use App\Http\Controllers\ChirpController;
use App\Http\Controllers\ProjectionChirpController;
use Illuminate\Support\Facades\Route;

$controller = env('BENCHMARK_PROJECTION', false) ? ProjectionChirpController::class : ChirpController::class;

Route::get('/chirps', [$controller, 'index']);
Route::get('/chirps/{chirp}', [$controller, 'show']);
