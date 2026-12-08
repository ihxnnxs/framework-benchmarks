<?php

declare(strict_types=1);

namespace app\model;

use Cycle\Annotated\Annotation\Column;
use Cycle\Annotated\Annotation\Entity;

#[Entity(table: 'authors')]
class Author
{
    #[Column(type: 'primary')]
    public int $id;

    #[Column(type: 'string')]
    public string $username;

    #[Column(type: 'datetime', nullable: true)]
    public ?\DateTimeImmutable $created_at;

    #[Column(type: 'datetime', nullable: true)]
    public ?\DateTimeImmutable $updated_at;

    public function toArray(): array
    {
        return [
            'id' => $this->id,
            'username' => $this->username,
            'created_at' => $this->created_at?->format('Y-m-d\TH:i:s.u\Z'),
            'updated_at' => $this->updated_at?->format('Y-m-d\TH:i:s.u\Z'),
        ];
    }
}
