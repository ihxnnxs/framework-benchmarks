<?php

declare(strict_types=1);

$parts = parse_url(getenv('DATABASE_URL'));
$db = new PDO('mysql:host=' . $parts['host'] . ';port=' . ($parts['port'] ?? 3306) . ';dbname=' . ltrim($parts['path'], '/'), $parts['user'], $parts['pass']);
$db->exec('CREATE TABLE IF NOT EXISTS authors (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, username VARCHAR(255) NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL)');
$db->exec('CREATE TABLE IF NOT EXISTS chirps (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, text VARCHAR(255) NOT NULL, author_id BIGINT UNSIGNED NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL, FOREIGN KEY (author_id) REFERENCES authors(id))');
$db->beginTransaction();
$timestamp = '2026-01-01 00:00:00';
$authors = $db->prepare('INSERT IGNORE INTO authors VALUES (?, ?, ?, ?)');
$chirps = $db->prepare('INSERT IGNORE INTO chirps VALUES (?, ?, ?, ?, ?)');
for ($id = 1; $id <= 10; $id++) {
    $authors->execute([$id, "author{$id}", $timestamp, $timestamp]);
}
for ($id = 1; $id <= 200; $id++) {
    $chirps->execute([$id, "Chirp {$id}", (($id - 1) % 10) + 1, $timestamp, $timestamp]);
}
$db->commit();
