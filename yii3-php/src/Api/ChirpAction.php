<?php

declare(strict_types=1);

namespace App\Api;

use App\Model\Chirp;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;
use Yiisoft\DataResponse\ResponseFactory\DataResponseFactoryInterface;
use Yiisoft\Router\CurrentRoute;

final class ChirpAction
{
    public function health(DataResponseFactoryInterface $factory): ResponseInterface
    {
        return $factory->createResponse(['status' => 'ok']);
    }

    public function index(ServerRequestInterface $request, DataResponseFactoryInterface $factory): ResponseInterface
    {
        $page = max(1, (int) ($request->getQueryParams()['page'] ?? 1));
        $total = (int) Chirp::query()->count();
        $last = max(1, (int) ceil($total / 50));
        $rows = Chirp::query()->with('author')->orderBy(['id' => SORT_DESC])->offset(($page - 1) * 50)->limit(50)->all();
        $path = '/api/v1/chirps';
        $url = static fn (int $number): string => $path . '?page=' . $number;
        $links = [['url' => $page > 1 ? $url($page - 1) : null, 'label' => '&laquo; Previous', 'active' => false]];
        for ($i = 1; $i <= $last; $i++) {
            $links[] = ['url' => $url($i), 'label' => (string) $i, 'active' => $i === $page];
        }
        $links[] = ['url' => $page < $last ? $url($page + 1) : null, 'label' => 'Next &raquo;', 'active' => false];
        return $factory->createResponse([
            'current_page' => $page,
            'data' => array_map(self::serializeChirp(...), $rows),
            'first_page_url' => $url(1),
            'from' => $rows ? ($page - 1) * 50 + 1 : null,
            'last_page' => $last,
            'last_page_url' => $url($last),
            'links' => $links,
            'next_page_url' => $page < $last ? $url($page + 1) : null,
            'path' => $path,
            'per_page' => 50,
            'prev_page_url' => $page > 1 ? $url($page - 1) : null,
            'to' => $rows ? ($page - 1) * 50 + count($rows) : null,
            'total' => $total,
        ]);
    }

    public function show(CurrentRoute $route, DataResponseFactoryInterface $factory): ResponseInterface
    {
        $chirp = Chirp::query()->with('author')->where(['id' => (int) $route->getArgument('id')])->one();
        return $chirp === null
            ? $factory->createResponse(['message' => 'Not found'])->withStatus(404)
            : $factory->createResponse(self::serializeChirp($chirp));
    }

    private static function serializeChirp(Chirp $chirp): array
    {
        $author = $chirp->author();
        return [
            'id' => (int) $chirp->id,
            'text' => $chirp->text,
            'author_id' => (int) $chirp->author_id,
            'created_at' => self::timestamp($chirp->created_at),
            'updated_at' => self::timestamp($chirp->updated_at),
            'author' => [
                'id' => (int) $author->id,
                'username' => $author->username,
                'created_at' => self::timestamp($author->created_at),
                'updated_at' => self::timestamp($author->updated_at),
            ],
        ];
    }

    private static function timestamp(\DateTimeInterface|string|null $value): ?string
    {
        if ($value instanceof \DateTimeInterface) {
            return $value->format('Y-m-d\TH:i:s.u\Z');
        }

        return $value === null ? null : str_replace(' ', 'T', $value) . '.000000Z';
    }
}
