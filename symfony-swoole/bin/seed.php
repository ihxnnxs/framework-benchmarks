<?php

require dirname(__DIR__) . '/vendor/autoload.php';

$kernel = new App\Kernel('prod', false);
$kernel->boot();
$db = $kernel->getContainer()->get('doctrine')->getConnection();
$db->executeStatement('CREATE TABLE IF NOT EXISTS authors (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, username VARCHAR(255) NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL)');
$db->executeStatement('CREATE TABLE IF NOT EXISTS chirps (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, text VARCHAR(255) NOT NULL, author_id BIGINT UNSIGNED NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL, FOREIGN KEY (author_id) REFERENCES authors(id))');
$db->transactional(static function ($db): void {
    $timestamp = '2026-01-01 00:00:00';
    for ($id = 1; $id <= 10; $id++) {
        $db->executeStatement('INSERT IGNORE INTO authors VALUES (?, ?, ?, ?)', [$id, "author{$id}", $timestamp, $timestamp]);
    }
    for ($id = 1; $id <= 200; $id++) {
        $db->executeStatement('INSERT IGNORE INTO chirps VALUES (?, ?, ?, ?, ?)', [$id, "Chirp {$id}", (($id - 1) % 10) + 1, $timestamp, $timestamp]);
    }
});
