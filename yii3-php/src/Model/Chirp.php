<?php

declare(strict_types=1);

namespace App\Model;

use Yiisoft\ActiveRecord\ActiveQueryInterface;
use Yiisoft\ActiveRecord\ActiveRecord;

final class Chirp extends ActiveRecord
{
    public int|string $id;
    public string $text;
    public int|string $author_id;
    public \DateTimeInterface|string|null $created_at = null;
    public \DateTimeInterface|string|null $updated_at = null;

    public function tableName(): string
    {
        return 'chirps';
    }

    public function relationQuery(string $name): ActiveQueryInterface
    {
        return match ($name) {
            'author' => $this->hasOne(Author::class, ['id' => 'author_id']),
            default => parent::relationQuery($name),
        };
    }

    public function author(): Author
    {
        return $this->relation('author');
    }
}
