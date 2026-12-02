<?php

namespace App\Entity;

use Doctrine\ORM\Mapping as ORM;

#[ORM\Entity]
#[ORM\Table(name: 'chirps')]
class Chirp
{
    #[ORM\Id, ORM\Column(type: 'bigint'), ORM\GeneratedValue]
    public int $id;

    #[ORM\Column(length: 255)]
    public string $text;

    #[ORM\ManyToOne(targetEntity: Author::class)]
    #[ORM\JoinColumn(name: 'author_id', nullable: false)]
    public Author $author;

    #[ORM\Column(name: 'created_at', type: 'datetime_immutable', nullable: true)]
    public ?\DateTimeImmutable $createdAt;

    #[ORM\Column(name: 'updated_at', type: 'datetime_immutable', nullable: true)]
    public ?\DateTimeImmutable $updatedAt;

    public function toArray(): array
    {
        return [
            'id' => $this->id,
            'text' => $this->text,
            'author_id' => $this->author->id,
            'created_at' => $this->createdAt?->format('Y-m-d\TH:i:s.u\Z'),
            'updated_at' => $this->updatedAt?->format('Y-m-d\TH:i:s.u\Z'),
            'author' => $this->author->toArray(),
        ];
    }
}
