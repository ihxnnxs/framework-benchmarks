<?php

declare(strict_types=1);

namespace app\controller;

use app\model\Chirp;
use Cycle\ORM\Select\Options\JoinableLoadOptions;
use Cycle\ORM\Select\Options\LoadMethod;
use KLobanov\CycleOrm\Cycle;
use support\Request;
use support\Response;

final class ChirpController
{
    private const PER_PAGE = 50;
    private const PROJECTION = 'chirps.id, chirps.text, chirps.author_id, chirps.created_at, chirps.updated_at, '
        . 'authors.username, authors.created_at AS author_created_at, authors.updated_at AS author_updated_at';

    private readonly string $hydration;

    public function __construct()
    {
        $this->hydration = $hydration = getenv('BENCHMARK_HYDRATION') ?: 'object';
        if (!in_array($hydration, ['object', 'scalar', 'dql'], true)) {
            throw new \InvalidArgumentException('BENCHMARK_HYDRATION must be object, scalar or dql.');
        }
    }

    public function index(Request $request): Response
    {
        $page = max(1, (int) $request->get('page', 1));
        $total = $this->count();
        $last = max(1, (int) ceil($total / self::PER_PAGE));
        $data = match ($this->hydration) {
            'scalar' => array_map(self::serializeRow(...), $this->scalarRows(($page - 1) * self::PER_PAGE)),
            'dql' => array_map(self::serializeDqlRow(...), $this->dqlRows(($page - 1) * self::PER_PAGE)),
            default => array_map(static fn (Chirp $chirp): array => $chirp->toArray(), $this->entityRows(($page - 1) * self::PER_PAGE)),
        };

        $path = '/api/v1/chirps';
        $url = static fn (int $number): string => $path . '?page=' . $number;
        $links = [['url' => $page > 1 ? $url($page - 1) : null, 'label' => '&laquo; Previous', 'active' => false]];
        for ($i = 1; $i <= $last; $i++) {
            $links[] = ['url' => $url($i), 'label' => (string) $i, 'active' => $i === $page];
        }
        $links[] = ['url' => $page < $last ? $url($page + 1) : null, 'label' => 'Next &raquo;', 'active' => false];

        return json([
            'current_page' => $page,
            'data' => $data,
            'first_page_url' => $url(1),
            'from' => $data ? ($page - 1) * self::PER_PAGE + 1 : null,
            'last_page' => $last,
            'last_page_url' => $url($last),
            'links' => $links,
            'next_page_url' => $page < $last ? $url($page + 1) : null,
            'path' => $path,
            'per_page' => self::PER_PAGE,
            'prev_page_url' => $page > 1 ? $url($page - 1) : null,
            'to' => $data ? ($page - 1) * self::PER_PAGE + count($data) : null,
            'total' => $total,
        ]);
    }

    public function show(Request $request, int $id): Response
    {
        if ($this->hydration === 'scalar') {
            $rows = Cycle::database()->query(
                'SELECT ' . self::PROJECTION . ' FROM chirps INNER JOIN authors ON authors.id = chirps.author_id WHERE chirps.id = ?',
                [$id],
            )->fetchAll();
            $chirp = isset($rows[0]) ? self::serializeRow($rows[0]) : null;
        } elseif ($this->hydration === 'dql') {
            $rows = [
                ...Cycle::orm()->getRepository(Chirp::class)->select()
                    ->load('author', new JoinableLoadOptions(method: LoadMethod::SingleQuery))
                    ->where('id', $id)
                    ->fetchData(false),
            ];
            $chirp = isset($rows[0]) ? self::serializeDqlRow($rows[0]) : null;
        } else {
            $entity = Cycle::orm()
                ->getRepository(Chirp::class)
                ->select()
                ->load('author', new JoinableLoadOptions(method: LoadMethod::SingleQuery))
                ->where('id', $id)
                ->fetchOne();
            $chirp = $entity?->toArray();
        }

        return $chirp !== null ? json($chirp) : json(['message' => 'Not found'])->withStatus(404);
    }

    private function count(): int
    {
        if ($this->hydration === 'scalar') {
            return (int) Cycle::database()->query('SELECT COUNT(*) AS aggregate FROM chirps')->fetchAll()[0]['aggregate'];
        }

        return Cycle::orm()->getRepository(Chirp::class)->select()->count();
    }

    /** @return array<int, array<string, mixed>> */
    private function scalarRows(int $offset): array
    {
        return Cycle::database()->query(
            'SELECT ' . self::PROJECTION . ' FROM chirps INNER JOIN authors ON authors.id = chirps.author_id'
            . ' ORDER BY chirps.id DESC LIMIT ' . self::PER_PAGE . ' OFFSET ' . $offset,
        )->fetchAll();
    }

    /** @return array<int, Chirp> */
    private function entityRows(int $offset): array
    {
        return [
            ...Cycle::orm()
                ->getRepository(Chirp::class)
                ->select()
                ->load('author', new JoinableLoadOptions(method: LoadMethod::SingleQuery))
                ->orderBy('id', 'DESC')
                ->offset($offset)
                ->limit(self::PER_PAGE)
                ->fetchAll(),
        ];
    }

    /**
     * ORM-generated scalar projection: the SQL (including the author JOIN) is
     * compiled by Cycle ORM's Select pipeline, but rows are returned as plain
     * arrays without entity hydration or ORM typecasting — the Cycle
     * equivalent of Doctrine's HYDRATE_SCALAR.
     *
     * @return array<int, array<string, mixed>>
     */
    private function dqlRows(int $offset): array
    {
        return [
            ...Cycle::orm()
                ->getRepository(Chirp::class)
                ->select()
                ->load('author', new JoinableLoadOptions(method: LoadMethod::SingleQuery))
                ->orderBy('id', 'DESC')
                ->offset($offset)
                ->limit(self::PER_PAGE)
                ->fetchData(false),
        ];
    }

    private static function serializeDqlRow(array $row): array
    {
        $author = $row['author'];

        return [
            'id' => (int) $row['id'],
            'text' => $row['text'],
            'author_id' => (int) $row['author_id'],
            'created_at' => self::formatDate($row['created_at']),
            'updated_at' => self::formatDate($row['updated_at']),
            'author' => [
                'id' => (int) $author['id'],
                'username' => $author['username'],
                'created_at' => self::formatDate($author['created_at']),
                'updated_at' => self::formatDate($author['updated_at']),
            ],
        ];
    }

    private static function formatDate(mixed $value): ?string
    {
        return $value instanceof \DateTimeInterface
            ? $value->format('Y-m-d\TH:i:s.u\Z')
            : self::timestamp(is_string($value) ? $value : null);
    }

    private static function serializeRow(array $row): array
    {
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
        // The schema uses second-precision UTC timestamps. Preserve the entity JSON format.
        return $timestamp === null ? null : str_replace(' ', 'T', $timestamp) . '.000000Z';
    }
}
