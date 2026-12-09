<?php

declare(strict_types=1);

namespace App;

use Tempest\Database\BelongsTo;
use Tempest\Database\PrimaryKey;
use Tempest\Database\Table;

#[Table('chirps')]
final class Chirp
{
    public PrimaryKey $id;
    public string $text;
    public ?string $created_at = null;
    public ?string $updated_at = null;

    #[BelongsTo(ownerJoin: 'author_id', relationJoin: 'id')]
    public Author $author;
}
