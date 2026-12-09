<?php

declare(strict_types=1);

namespace App;

use Tempest\Database\PrimaryKey;
use Tempest\Database\Table;

#[Table('authors')]
final class Author
{
    public PrimaryKey $id;
    public string $username;
    public ?string $created_at = null;
    public ?string $updated_at = null;
}
