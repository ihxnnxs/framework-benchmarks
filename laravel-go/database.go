package main

import (
	"context"
	"fmt"

	"go.laravel.com/db"
)

func migrate(ctx context.Context) error {
	for _, statement := range []string{
		"CREATE TABLE IF NOT EXISTS authors (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, username VARCHAR(255) NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL)",
		"CREATE TABLE IF NOT EXISTS chirps (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, text VARCHAR(255) NOT NULL, author_id BIGINT UNSIGNED NOT NULL, created_at TIMESTAMP NULL, updated_at TIMESTAMP NULL, FOREIGN KEY (author_id) REFERENCES authors(id))",
	} {
		if _, err := db.Exec(ctx, statement); err != nil {
			return err
		}
	}
	return nil
}

func seed(ctx context.Context) error {
	const timestamp = "2026-01-01 00:00:00"
	authors := make([]db.Values, 0, 10)
	for id := 1; id <= 10; id++ {
		authors = append(authors, db.Values{"id": id, "username": fmt.Sprintf("author%d", id), "created_at": timestamp, "updated_at": timestamp})
	}
	if _, err := db.Table("authors").InsertOrIgnore(ctx, authors...); err != nil {
		return err
	}
	chirps := make([]db.Values, 0, 200)
	for id := 1; id <= 200; id++ {
		chirps = append(chirps, db.Values{"id": id, "text": fmt.Sprintf("Chirp %d", id), "author_id": (id-1)%10 + 1, "created_at": timestamp, "updated_at": timestamp})
	}
	_, err := db.Table("chirps").InsertOrIgnore(ctx, chirps...)
	return err
}
