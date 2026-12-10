package main

import (
	"os"

	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/db"
	"go.laravel.com/db/mysql"
	"go.laravel.com/routing"
)

func main() {
	laravel.Run(laravel.Options{
		Routes: laravel.Routes{
			APIPrefix: "/api/v1",
			Health:    "/up",
			API: func(route *routing.Router, _ *config.Config) {
				if os.Getenv("BENCHMARK_HYDRATION") == "raw" {
					route.Get("/chirps", rawIndex)
					route.Get("/chirps/{id}", rawShow)
				} else {
					route.Get("/chirps", index)
					route.Get("/chirps/{id}", show)
				}
			},
		},
		Drivers: []db.Driver{mysql.Driver},
		Migrations: []db.Migration{
			{Name: "2026_01_01_000000_create_chirper_tables", Run: migrate, NoTransaction: true},
		},
		Seeders: []laravel.Seeder{{Name: "chirper", Run: seed}},
	})
}
