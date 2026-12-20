<?php

namespace App\Entity;

use Doctrine\ORM\Mapping as ORM;

#[ORM\Entity]
#[ORM\Table(name: 'authors')]
class Author
{
    #[ORM\Id, ORM\Column(type: 'bigint'), ORM\GeneratedValue]
    public int $id;

    #[ORM\Column(length: 255)]
    public string $username;

    #[ORM\Column(name: 'created_at', type: 'datetime_immutable', nullable: true)]
    public ?\DateTimeImmutable $createdAt;

    #[ORM\Column(name: 'updated_at', type: 'datetime_immutable', nullable: true)]
    public ?\DateTimeImmutable $updatedAt;

    public function toArray(): array
    {
        return [
            'id' => $this->id,
            'username' => $this->username,
            'created_at' => $this->createdAt?->format('Y-m-d\TH:i:s.u\Z'),
            'updated_at' => $this->updatedAt?->format('Y-m-d\TH:i:s.u\Z'),
        ];
    }
}
