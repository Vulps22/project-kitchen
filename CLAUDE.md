# Kitchen

Local dashboard over `data/kitchen.db`: tonight's meal, dates, stock, recipes. Rust (axum + rusqlite) serves a JSON API and the static page in `web/`.

## Run

`cargo run --release` then open http://127.0.0.1:8420. Env: `KITCHEN_DB` (default `data/kitchen.db`), `KITCHEN_WEB` (default `web`), `KITCHEN_ADDR` (default `127.0.0.1:8420`).

`data/kitchen.original.db` is the untouched copy from ~/Downloads. Never write to it.

## Rules

- Best before is treated as use by. An item is off from the day after its date. Never soften this.
- `stock.expires` is a calendar date (`YYYY-MM-DD`), compared to the local date. Events (`added_at`, `updated_at`) are UTC timestamps (`...Z`).
- Month-only labels mean the last day of that month; ranges use the earliest month.
- "Off" and "days left" are computed in the `stock_status` view, never stored. `marked_off` is only for undated items known to be gone.
- Schema changes go in a new numbered file in `migrations/`, added to `MIGRATIONS` in `src/db.rs`. `PRAGMA user_version` tracks what ran.
- One job per module: `db` (open, migrate, today), `stock`, `recipes`, `ingredients` (pantry cards: packs merged per ingredient), `shopping` (shopping list), `warnings` (hazard panel: expired stock grouped per ingredient, date and place), `meals` (today state, actions, carousel inputs), `carousel` (ranking only, no SQL), `api` (routes only). Same split in `web/js/views/`.
- Recipe ingredient quantities came from photos of Gousto cards and are not reliable yet. Don't build arithmetic on `qty`.
- `web/index.html` is only a shell: a full-screen iframe of `web/app.html` (the real page). The shell owns full screen, keep-awake and live reload (polls `/api/version`, which changes when any file in `web/` changes or the server restarts, then reloads only the frame). Changes to the shell itself (`index.html`, `shell.css`, `js/shell.js`, `js/awake.js`, `js/fullscreen.js`) need a manual refresh on the Echo.
- Static files are served with `Cache-Control: no-cache` so a reload never runs stale modules.
- Design: see `design_system/README.md`.
