import asyncio
import json
import os
import ssl
from pathlib import Path

from aiohttp import web

from . import photos, preferences, shopping_sync
from .api import CHANGES, DB, FOOD, IMAGES, OPTIONS, PLANNER, SCANS, WEB, errors, no_cache, routes
from .changes import Changes
from .food import FoodList
from .home_assistant import HomeAssistant
from .planner import Planner
from .db import open_db
from .scans import Scans


async def watch_changes(app):
    app[CHANGES] = Changes(app[DB])
    task = asyncio.create_task(app[CHANGES].watch())
    yield
    task.cancel()


async def tidy_photos(app):
    task = asyncio.create_task(photos.tidy(app[DB], app[IMAGES]))
    yield
    task.cancel()


async def follow_calendar(app):
    task = asyncio.create_task(app[PLANNER].follow_calendar())
    yield
    task.cancel()


async def follow_shopping(app):
    ha = HomeAssistant.from_env()
    if ha is None:
        yield
        return
    entity = app[OPTIONS].get("shopping_list") or os.environ.get("KITCHEN_HA_TODO", "todo.shopping_list")
    task = asyncio.create_task(shopping_sync.follow(app[DB], app[CHANGES], ha, entity))
    yield
    task.cancel()
    await ha.close()


def load_options():
    path = os.environ.get("KITCHEN_OPTIONS")
    if not path or not Path(path).exists():
        return {}
    options = json.loads(Path(path).read_text())
    if token := options.get("claude_token"):
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = token
    return options


def main():
    options = load_options()
    db_path = os.environ.get("KITCHEN_DB", "data/kitchen.db")
    web_dir = Path(os.environ.get("KITCHEN_WEB", "web")).resolve()
    host, _, port = os.environ.get("KITCHEN_ADDR", "127.0.0.1:8420").rpartition(":")

    data = Path(db_path).resolve().parent
    app = web.Application(middlewares=[no_cache, errors])
    app[DB] = open_db(db_path)
    app[OPTIONS] = options
    preferences.from_options(app[DB], options)
    app[SCANS] = Scans(data / "scans", db_path)
    app[IMAGES] = data / "images"
    speech_model = Path(os.environ.get("KITCHEN_SPEECH_MODEL", "data/models/kroko")).resolve()
    app[FOOD] = FoodList(data / "food", db_path, speech_model, lambda: app[CHANGES].bump())
    app.cleanup_ctx.append(watch_changes)
    app.cleanup_ctx.append(tidy_photos)
    app.cleanup_ctx.append(follow_shopping)
    app[PLANNER] = Planner(app[DB], data / "plans", lambda: app[CHANGES].bump())
    app.cleanup_ctx.append(follow_calendar)
    app[WEB] = web_dir
    app.add_routes(routes)
    app.router.add_get("/", lambda _: web.FileResponse(web_dir / "index.html"))
    app.router.add_static("/", web_dir)
    tls = None
    if cert := os.environ.get("KITCHEN_CERT"):
        tls = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        tls.load_cert_chain(cert, os.environ["KITCHEN_KEY"])
    print(f"kitchen on {'https' if tls else 'http'}://{host}:{port}", flush=True)
    web.run_app(app, host=host, port=int(port), ssl_context=tls, print=None, access_log=None)


main()
