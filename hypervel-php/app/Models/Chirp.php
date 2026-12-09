<?php

declare(strict_types=1);

namespace App\Models;

use Hypervel\Database\Eloquent\Relations\BelongsTo;

final class Chirp extends Model
{
    public function author(): BelongsTo
    {
        return $this->belongsTo(Author::class);
    }
}
