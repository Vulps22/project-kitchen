import asyncio
import json
import os
from pathlib import Path

from aiohttp import web

from .api import CHANGES, DB, IMAGES, SCANS, WEB, errors, no_cache, routes
from .changes import Changes
from .db import open_db
from .scans import Scans


async def watch_changes(app):
    app[CHANGES] = Changes(app[DB])
    task = asyncio.create_task(app[CHANGES].watch())
    yield
    task.cancel()


def load_options():
    path = os.environ.get("KITCHEN_OPTIONS")
    if not path or not Path(path).exists():
        return
    token = json.loads(Path(path).read_text()).get("claude_token")
    if token:
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = token


def main():
    load_options()
    db_path = os.environ.get("KITCHEN_DB", "data/kitchen.db")
    web_dir = Path(os.environ.get("KITCHEN_WEB", "web")).resolve()
    host, _, port = os.environ.get("KITCHEN_ADDR", "127.0.0.1:8420").rpartition(":")

    data = Path(db_path).resolve().parent
    app = web.Application(middlewares=[no_cache, errors])
    app[DB] = open_db(db_path)
    app[SCANS] = Scans(data / "scans", db_path)
    app[IMAGES] = data / "images"
    app.cleanup_ctx.append(watch_changes)
    app[WEB] = web_dir
    app.add_routes(routes)
    app.router.add_get("/", lambda _: web.FileResponse(web_dir / "index.html"))
    app.router.add_static("/", web_dir)
    print(f"kitchen on http://{host}:{port}", flush=True)
    web.run_app(app, host=host, port=int(port), print=None, access_log=None)


main()
