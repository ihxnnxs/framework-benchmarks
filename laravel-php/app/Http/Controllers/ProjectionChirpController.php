<?php

namespace App\Http\Controllers;

use App\Models\Chirp;
use Illuminate\Contracts\Pagination\LengthAwarePaginator;
use Illuminate\Database\Query\Builder;
use Illuminate\Http\JsonResponse;

class ProjectionChirpController extends Controller
{
    private function query(): Builder
    {
        return Chirp::query()
            ->join('authors', 'authors.id', '=', 'chirps.author_id')
            ->select('chirps.*', 'authors.username', 'authors.created_at as author_created_at', 'authors.updated_at as author_updated_at')
            ->toBase();
    }

    public function index(): LengthAwarePaginator
    {
        return $this->query()->orderByDesc('chirps.id')->paginate(50)
            ->through($this->serialize(...));
    }

    public function show(int $chirp): JsonResponse
    {
        $row = $this->query()->where('chirps.id', $chirp)->first();

        return $row === null
            ? response()->json(['message' => 'Not found'], 404)
            : response()->json($this->serialize($row));
    }

    private function serialize(object $row): array
    {
        return [
            'id' => (int) $row->id,
            'text' => $row->text,
            'author_id' => (int) $row->author_id,
            'created_at' => $this->timestamp($row->created_at),
            'updated_at' => $this->timestamp($row->updated_at),
            'author' => [
                'id' => (int) $row->author_id,
                'username' => $row->username,
                'created_at' => $this->timestamp($row->author_created_at),
                'updated_at' => $this->timestamp($row->author_updated_at),
            ],
        ];
    }

    private function timestamp(?string $value): ?string
    {
        return $value === null ? null : str_replace(' ', 'T', $value).'.000000Z';
    }
}
