package main

import (
	"strconv"
	"time"

	"go.laravel.com/db"
	"go.laravel.com/model"
	"go.laravel.com/web"
)

type Author struct {
	ID        int64
	Username  string
	CreatedAt *time.Time
	UpdatedAt *time.Time
}

type Chirp struct {
	ID        int64
	Text      string
	AuthorID  int64
	CreatedAt *time.Time
	UpdatedAt *time.Time
	Author    *Author `model:"belongs_to"`
}

type authorResponse struct {
	ID        int64   `json:"id"`
	Username  string  `json:"username"`
	CreatedAt *string `json:"created_at"`
	UpdatedAt *string `json:"updated_at"`
}

type chirpResponse struct {
	ID        int64          `json:"id"`
	Text      string         `json:"text"`
	AuthorID  int64          `json:"author_id"`
	CreatedAt *string        `json:"created_at"`
	UpdatedAt *string        `json:"updated_at"`
	Author    authorResponse `json:"author"`
}

func timestamp(value *time.Time) *string {
	if value == nil {
		return nil
	}
	formatted := value.UTC().Format("2006-01-02T15:04:05.000000Z")
	return &formatted
}

func serialize(chirp Chirp) chirpResponse {
	return chirpResponse{
		ID: chirp.ID, Text: chirp.Text, AuthorID: chirp.AuthorID,
		CreatedAt: timestamp(chirp.CreatedAt), UpdatedAt: timestamp(chirp.UpdatedAt),
		Author: authorResponse{ID: chirp.Author.ID, Username: chirp.Author.Username,
			CreatedAt: timestamp(chirp.Author.CreatedAt), UpdatedAt: timestamp(chirp.Author.UpdatedAt)},
	}
}

func index(r *web.Request) *web.Response {
	page, err := model.Query[Chirp]().With("author").Latest("id").Paginate(r, r.Page(50))
	if err != nil {
		return web.Fail(err)
	}
	return web.JSON(page.Map(serialize))
}

func show(r *web.Request) *web.Response {
	chirp, err := model.Query[Chirp]().With("author").FromRoute(r, "id")
	if err != nil {
		return web.Fail(err)
	}
	return web.JSON(serialize(chirp))
}

type projection struct {
	ID              int64
	Text            string
	AuthorID        int64
	CreatedAt       *time.Time
	UpdatedAt       *time.Time
	Username        string
	AuthorCreatedAt *time.Time
	AuthorUpdatedAt *time.Time
}

func rawQuery() *db.Query {
	return db.Table("chirps").Join("authors", "authors.id", "=", "chirps.author_id").Select(
		"chirps.id", "chirps.text", "chirps.author_id", "chirps.created_at", "chirps.updated_at",
		"authors.username", "authors.created_at as author_created_at", "authors.updated_at as author_updated_at",
	)
}

func serializeProjection(row projection) chirpResponse {
	return chirpResponse{
		ID: row.ID, Text: row.Text, AuthorID: row.AuthorID,
		CreatedAt: timestamp(row.CreatedAt), UpdatedAt: timestamp(row.UpdatedAt),
		Author: authorResponse{ID: row.AuthorID, Username: row.Username,
			CreatedAt: timestamp(row.AuthorCreatedAt), UpdatedAt: timestamp(row.AuthorUpdatedAt)},
	}
}

func rawIndex(r *web.Request) *web.Response {
	page, err := rawQuery().OrderByDesc("chirps.id").Paginate[projection](r, r.Page(50))
	if err != nil {
		return web.Fail(err)
	}
	return web.JSON(page.Map(serializeProjection))
}

func rawShow(r *web.Request) *web.Response {
	id, err := strconv.ParseInt(r.PathValue("id"), 10, 64)
	if err != nil || id < 1 {
		return web.Abort(404)
	}
	row, err := rawQuery().WhereEq("chirps.id", id).First[projection](r)
	if err != nil {
		return web.Fail(err)
	}
	return web.JSON(serializeProjection(row))
}
