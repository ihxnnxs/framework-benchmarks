use laravel::Application;
use laravel::foundation::ApplicationBuilder;

use crate::routes;

laravel::db::migrations!(fn migrations = "database/migrations");

pub fn configure() -> ApplicationBuilder {
    Application::configure()
        .with_migrations(migrations())
        .with_routing(|routing, _| {
            routing
                .api(routes::api::routes)
                .api_prefix("/api/v1")
                .routes(|route| {
                    route.get("/up", async || laravel::http::StatusCode::OK);
                });
        })
}
