# Kitchen

Local dashboard over `data/kitchen.db`: tonight's meal, dates, stock, recipes. A Python server (`kitchen/`, aiohttp 3.13 on Python 3.14, the same versions Alpine ships on Home Assistant) serves a JSON API and the static page in `web/`. Dependencies: aiohttp, and sherpa-onnx with numpy for speech.

## Run

`python3 -m kitchen` from the project root, then open http://127.0.0.1:8420. Env: `KITCHEN_DB` (default `data/kitchen.db`), `KITCHEN_WEB` (default `web`), `KITCHEN_ADDR` (default `127.0.0.1:8420`), `KITCHEN_SPEECH_MODEL` (default `data/models/kroko`, the Kroko streaming model: `encoder`, `decoder`, `joiner` .onnx and `tokens.txt` from Hugging Face `csukuangfj/sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06`), `KITCHEN_HA_URL` + `KITCHEN_HA_TOKEN` (a Home Assistant address and long-lived token; without them the dev server leaves the Home Assistant to-do list alone), `KITCHEN_HA_TODO` (default `todo.shopping_list`).

Work happens locally (this folder, PC server, test copies of the database). Home Assistant is production: it only changes through the push-to-prod step, never by editing on the box.

## Production (Home Assistant)

- Push to prod: `ha-app/push.sh`. It copies `kitchen/`, `migrations/`, `web/` and `ha-app/{config.yaml,Dockerfile}` to `/local_apps/kitchen` over `ssh homeassistant`, rebuilds the local app `local_kitchen` (about 40 s on the Pi) and starts it. Run it only when asked.
- Recipe scans on prod: the image installs Claude Code (native installer, auto-update off), `sqlite3` and ImageMagick with JPEG/WebP/HEIC. Claude logs in with the app option `claude_token` (a `claude setup-token` token, set by the owner in the app's Configuration tab); the server reads it from `/data/options.json` into `CLAUDE_CODE_OAUTH_TOKEN`. Claude's own files live in `/data/claude`.
- The image is plain `alpine:3.24` with Docker's init. The Home Assistant base image runs s6, which strips the environment (KITCHEN_*, TZ) before the server starts.
- The live database is `/app_configs/local_kitchen/kitchen.db` on the box (`/config/kitchen.db` in the container), included in Home Assistant backups. `data/kitchen.db` here is only a dev copy; pull prod with `scp homeassistant:/app_configs/local_kitchen/kitchen.db data/` when fresh data is needed.
- Home Assistant API: `homeassistant_api: true` gives the app `SUPERVISOR_TOKEN`, used against `http://supervisor/core/api`. The to-do entity is the app option `shopping_list` (default `todo.shopping_list`). The built-in shopping list has no item descriptions, so the amount goes in the item name ("basil · (5g)").
- Sidebar: ingress panel "Kitchen" (admins only). All page addresses are relative so they work under the ingress path.
- No host port: the page is only reachable through Home Assistant. The Echo Show (IoT network) opens http://192.168.10.2/local_kitchen; `homeassistant.local` does not resolve across networks.

`data/kitchen.original.db` is the untouched copy from ~/Downloads. Never write to it.

Next to the database live `images/` (kept dish photos `recipe-<id>.jpg` and ingredient photos `ingredient-<id>.<ext>`), `scans/` (photos being read) and `food/` (photos for the food list), both emptied at start. Adding a recipe or food needs the `claude` command on the machine running the server.

## Rules

- Best before is treated as use by. An item is off from the day after its date. Never soften this.
- `stock.expires` is a calendar date (`YYYY-MM-DD`), compared to the local date. Events (`added_at`, `updated_at`) are UTC timestamps (`...Z`).
- Month-only labels mean the last day of that month; ranges use the earliest month.
- "Off" and "days left" are computed in the `stock_status` view, never stored. `marked_off` is only for undated items known to be gone.
- "Have" means the `on_hand` view: stock that is not off, plus ingredients with `always_in` set (water). Use it, never `stock_status` directly, when deciding what is missing.
- Kinds: `ingredients.kind_of` says a food is a kind of another (mature cheddar → cheddar, white potato → potatoes). The `counts_for` view maps each stocked ingredient to itself and every ancestor; `on_hand`, recipe packs, soonest dates and pantry-card recipes all go through it, so stock of a kind counts for the general food but never the other way. A trigger refuses kind loops.
- Interchangeable: the `interchangeable` table (pair `a < b`) holds foods that stand in for each other both ways (olive oil and vegetable oil). `counts_for` follows these pairs as well as kinds.
- Other names: `ingredient_names` holds lowercase other names for an ingredient ("mayo", "blue milk"). `ingredients.find` resolves a name through both tables; every typed, spoken or scanned name goes through it, and both Claude prompts treat another name as the same name. The food list learns one on tick when the owner renamed a row Claude had returned as new.
- Ingredient names are lowercase, enforced by a trigger on `ingredients`. A name is the whole food name without any brand; "oil" and "olive oil" are different ingredients.
- Every table has a free-text `notes` column (semicolon-separated context for the owner and for Claude); new tables get one too.
- Schema changes go in a new numbered file in `migrations/`, picked up in file-name order by `kitchen/db.py`. `PRAGMA user_version` tracks what ran. Every migration also updates `DATABASE.md` (the schema in plain words).
- One job per module: `db` (open, migrate, today), `stock`, `recipes`, `ingredients` (pantry cards: packs merged per ingredient), `shopping` (shopping list rows), `home_assistant` (calls Home Assistant services), `shopping_sync` (mirrors the shopping list to the Home Assistant to-do list: pushes open rows, reads ticks and removals, takes stored items off), `warnings` (hazard panel: expired stock grouped per ingredient, date and place), `meals` (today state, actions, carousel inputs), `carousel` (ranking only, no SQL), `cravings` (the craving flag: flag, unflag, quiet 14-day clearing), `claude_job` (runs one headless Claude job), `card_reader` (recipe photos to a draft), `scans` (photo uploads and read jobs), `recipe_save` (checks and writes a confirmed recipe), `speech` (streaming speech to text, cut at "next"), `food_reader` (one spoken line to stock rows), `food` (the shared food list: lines, Claude jobs, edits, the microphone socket), `stock_save` (checks and writes confirmed stock), `checks` (shared input checks), `changes` (spots any database change, and in-memory changes such as the food list), `api` (routes only). Same split in `web/js/views/`.
- Recipe amounts live in `recipe_amounts`, one row per recipe, ingredient and box size (`serves`), as printed plus count, size and unit. Rows with `estimated` set are halved guesses from an early read: never do arithmetic on them. Only sizes a source printed are stored; never scale to a size that isn't there.
- `web/index.html` is only a shell: a full-screen iframe of `web/app.html` (the real page). The shell owns the expand button (full screen of the outermost page plus keep-awake, never on a plain tap) and live reload (polls `/api/version`, which changes when any file in `web/` changes or the server restarts, then reloads only the frame). Changes to the shell itself (`index.html`, `shell.css`, `js/shell.js`, `js/awake.js`, `js/fullscreen.js`) need a manual refresh on the Echo.
- Static files are served with `Cache-Control: no-cache` so a reload never runs stale modules.
- Every open page follows data changes live: `kitchen/changes.py` checks the database every second (any writer, also Claude or the sqlite3 command line) and `GET api/changes?since=<token>` waits up to 25 s for a new token. On a new token the page reloads its data and any open card. A card being ticked off after Eaten is left alone so ticked rows stay.
- Design: see `design_system/README.md`.
