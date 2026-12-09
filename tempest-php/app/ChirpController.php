<?php

declare(strict_types=1);

namespace App;

use Tempest\Database\Builder\QueryBuilders\SelectQueryBuilder;
use Tempest\Database\Database;
use Tempest\Http\Request;
use Tempest\Http\Responses\Json;
use Tempest\Http\Status;
use Tempest\Router\Get;

use function Tempest\Database\query;

final readonly class ChirpController
{
    public function __construct(
        private Database $database,
    ) {}

    #[Get('/api/v1/chirps')]
    public function index(Request $request): Json
    {
        $page = max(1, (int) ($request->query['page'] ?? 1));
        $orm = getenv('BENCHMARK_HYDRATION') === 'object';
        $total = query($orm ? Chirp::class : 'chirps')->count()->execute();
        $last = max(1, (int) ceil($total / 50));
        $rows = $orm
            ? query(Chirp::class)->select()->with('author')->orderByRaw('chirps.id DESC')->offset(($page - 1) * 50)->limit(50)->all()
            : $this->database->fetch(
            $this
                ->projection()
                ->orderByRaw('chirps.id DESC')
                ->offset(($page - 1) * 50)
                ->limit(50),
        );
        $path = '/api/v1/chirps';
        $url = static fn (int $number): string => $path . '?page=' . $number;
        $links = [['url' => $page > 1 ? $url($page - 1) : null, 'label' => '&laquo; Previous', 'page' => $page > 1 ? $page - 1 : null, 'active' => false]];
        for ($i = 1; $i <= $last; $i++) {
            $links[] = ['url' => $url($i), 'label' => (string) $i, 'page' => $i, 'active' => $i === $page];
        }
        $links[] = ['url' => $page < $last ? $url($page + 1) : null, 'label' => 'Next &raquo;', 'page' => $page < $last ? $page + 1 : null, 'active' => false];

        return new Json([
            'current_page' => $page,
            'data' => array_map(self::serializeChirp(...), $rows),
            'first_page_url' => $url(1),
            'from' => $rows ? (($page - 1) * 50) + 1 : null,
            'last_page' => $last,
            'last_page_url' => $url($last),
            'links' => $links,
            'next_page_url' => $page < $last ? $url($page + 1) : null,
            'path' => $path,
            'per_page' => 50,
            'prev_page_url' => $page > 1 ? $url($page - 1) : null,
            'to' => $rows ? (($page - 1) * 50) + count($rows) : null,
            'total' => $total,
        ]);
    }

    #[Get('/api/v1/chirps/{id}')]
    public function show(int $id): Json
    {
        $row = getenv('BENCHMARK_HYDRATION') === 'object'
            ? query(Chirp::class)->select()->with('author')->where('chirps.id = ?', $id)->first()
            : $this->database->fetchFirst($this->projection()->where('chirps.id = ?', $id));

        return $row === null ? new Json(['message' => 'Not found'], Status::NOT_FOUND) : new Json(self::serializeChirp($row));
    }

    private function projection(): SelectQueryBuilder
    {
        return query('chirps')
            ->select(
                'chirps.id',
                'chirps.text',
                'chirps.author_id',
                'chirps.created_at',
                'chirps.updated_at',
                'authors.username',
                'authors.created_at AS author_created_at',
                'authors.updated_at AS author_updated_at',
            )
            ->join('INNER JOIN authors ON authors.id = chirps.author_id');
    }

    private static function serializeChirp(Chirp|array $row): array
    {
        if ($row instanceof Chirp) {
            return [
                'id' => (int) $row->id->value,
                'text' => $row->text,
                'author_id' => (int) $row->author->id->value,
                'created_at' => self::timestamp($row->created_at),
                'updated_at' => self::timestamp($row->updated_at),
                'author' => [
                    'id' => (int) $row->author->id->value,
                    'username' => $row->author->username,
                    'created_at' => self::timestamp($row->author->created_at),
                    'updated_at' => self::timestamp($row->author->updated_at),
                ],
            ];
        }

        return [
            'id' => (int) $row['id'],
            'text' => $row['text'],
            'author_id' => (int) $row['author_id'],
            'created_at' => self::timestamp($row['created_at']),
            'updated_at' => self::timestamp($row['updated_at']),
            'author' => [
                'id' => (int) $row['author_id'],
                'username' => $row['username'],
                'created_at' => self::timestamp($row['author_created_at']),
                'updated_at' => self::timestamp($row['author_updated_at']),
            ],
        ];
    }

    private static function timestamp(?string $timestamp): ?string
    {
        return $timestamp === null ? null : str_replace(' ', 'T', $timestamp) . '.000000Z';
    }
}
