<?php

declare(strict_types=1);

namespace App\Model;

use Yiisoft\ActiveRecord\ActiveRecord;

final class Author extends ActiveRecord
{
    public int|string $id;
    public string $username;
    public \DateTimeInterface|string|null $created_at = null;
    public \DateTimeInterface|string|null $updated_at = null;

    public function tableName(): string
    {
        return 'authors';
    }
}
