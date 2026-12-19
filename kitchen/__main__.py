import os
from pathlib import Path

from aiohttp import web

from .api import DB, WEB, errors, no_cache, routes
from .db import open_db


def main():
    db_path = os.environ.get("KITCHEN_DB", "data/kitchen.db")
    web_dir = Path(os.environ.get("KITCHEN_WEB", "web")).resolve()
    host, _, port = os.environ.get("KITCHEN_ADDR", "127.0.0.1:8420").rpartition(":")

    app = web.Application(middlewares=[no_cache, errors])
    app[DB] = open_db(db_path)
    app[WEB] = web_dir
    app.add_routes(routes)
    app.router.add_get("/", lambda _: web.FileResponse(web_dir / "index.html"))
    app.router.add_static("/", web_dir)
    print(f"kitchen on http://{host}:{port}", flush=True)
    web.run_app(app, host=host, port=int(port), print=None, access_log=None)


main()
