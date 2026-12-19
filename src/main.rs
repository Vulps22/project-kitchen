mod api;
mod carousel;
mod db;
mod error;
mod ingredients;
mod meals;
mod recipes;
mod shopping;
mod stock;
mod version;
mod warnings;

use std::env;
use std::path::PathBuf;

use axum::http::{HeaderValue, header};
use tower_http::services::ServeDir;
use tower_http::set_header::SetResponseHeaderLayer;

#[tokio::main]
async fn main() {
    let db_path = PathBuf::from(env::var("KITCHEN_DB").unwrap_or_else(|_| "data/kitchen.db".into()));
    let web_dir = env::var("KITCHEN_WEB").unwrap_or_else(|_| "web".into());
    let addr = env::var("KITCHEN_ADDR").unwrap_or_else(|_| "127.0.0.1:8420".into());

    let db = db::Db::open(&db_path).unwrap_or_else(|err| panic!("open {}: {err}", db_path.display()));
    let app = api::router(db)
        .merge(version::router(PathBuf::from(&web_dir)))
        .fallback_service(ServeDir::new(web_dir))
        .layer(SetResponseHeaderLayer::overriding(header::CACHE_CONTROL, HeaderValue::from_static("no-cache")));

    let listener = tokio::net::TcpListener::bind(&addr)
        .await
        .unwrap_or_else(|err| panic!("bind {addr}: {err}"));
    println!("kitchen on http://{addr}");
    axum::serve(listener, app)
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
        })
        .await
        .expect("server error");
}
