<?php

// Plain PDO seed: avoids booting the coroutine-aware kernel outside the Swoole server.
$url = parse_url(getenv('DATABASE_URL'));
$pdo = new PDO(sprintf('mysql:host=%s;port=%d;dbname=%s', $url['host'], $url['port'] ?? 3306, ltrim($url['path'], '/')), $url['user'], $url['pass'], [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('CREATE TABLE IF NOT EXISTS authors (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, username VARCHAR(255) NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL)');
$pdo->exec('CREATE TABLE IF NOT EXISTS chirps (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, text VARCHAR(255) NOT NULL, author_id BIGINT UNSIGNED NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL, FOREIGN KEY (author_id) REFERENCES authors(id))');
$timestamp = '2026-01-01 00:00:00';
$pdo->beginTransaction();
$author = $pdo->prepare('INSERT IGNORE INTO authors VALUES (?, ?, ?, ?)');
for ($id = 1; $id <= 10; $id++) {
    $author->execute([$id, "author{$id}", $timestamp, $timestamp]);
}
$chirp = $pdo->prepare('INSERT IGNORE INTO chirps VALUES (?, ?, ?, ?, ?)');
for ($id = 1; $id <= 200; $id++) {
    $chirp->execute([$id, "Chirp {$id}", (($id - 1) % 10) + 1, $timestamp, $timestamp]);
}
$pdo->commit();
echo "seeded\n";
