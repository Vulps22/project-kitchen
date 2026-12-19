use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use axum::Router;
use axum::extract::State;
use axum::routing::get;

#[derive(Clone)]
struct Source {
    web_dir: PathBuf,
    started: u128,
}

fn nanos(time: SystemTime) -> u128 {
    time.duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0)
}

fn newest(dir: &Path) -> u128 {
    let Ok(entries) = std::fs::read_dir(dir) else { return 0 };
    entries
        .flatten()
        .map(|entry| match entry.file_type() {
            Ok(kind) if kind.is_dir() => newest(&entry.path()),
            _ => entry.metadata().and_then(|m| m.modified()).map(nanos).unwrap_or(0),
        })
        .max()
        .unwrap_or(0)
}

async fn fingerprint(State(source): State<Source>) -> String {
    format!("{}-{}", source.started, newest(&source.web_dir))
}

pub fn router(web_dir: PathBuf) -> Router {
    let source = Source { web_dir, started: nanos(SystemTime::now()) };
    Router::new().route("/api/version", get(fingerprint)).with_state(source)
}
