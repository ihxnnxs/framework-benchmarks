<?php

declare(strict_types=1);

namespace app\model;

use Cycle\Annotated\Annotation\Column;
use Cycle\Annotated\Annotation\Entity;
use Cycle\Annotated\Annotation\Relation\BelongsTo;

#[Entity(table: 'chirps')]
class Chirp
{
    #[Column(type: 'primary')]
    public int $id;

    #[Column(type: 'string')]
    public string $text;

    #[BelongsTo(target: Author::class)]
    public Author $author;

    #[Column(type: 'datetime', nullable: true)]
    public ?\DateTimeImmutable $created_at;

    #[Column(type: 'datetime', nullable: true)]
    public ?\DateTimeImmutable $updated_at;

    public function toArray(): array
    {
        return [
            'id' => $this->id,
            'text' => $this->text,
            'author_id' => $this->author->id,
            'created_at' => $this->created_at?->format('Y-m-d\TH:i:s.u\Z'),
            'updated_at' => $this->updated_at?->format('Y-m-d\TH:i:s.u\Z'),
            'author' => $this->author->toArray(),
        ];
    }
}
