import logging
import sqlite3

from aiohttp import web

from . import ingredients, meals, recipes, shopping, stock, warnings
from .errors import BadPath, BadRequest, NotFound
from .version import fingerprint

routes = web.RouteTableDef()
DB = web.AppKey("db")
WEB = web.AppKey("web")


def _db(request):
    return request.app[DB]


def _id(request):
    try:
        return int(request.match_info["id"])
    except ValueError:
        raise BadPath("id must be a number") from None


async def _body(request, key, kind):
    try:
        body = await request.json()
        value = body[key]
    except (ValueError, KeyError, TypeError):
        raise BadRequest(f"body must be JSON with {key}") from None
    if not isinstance(value, kind) or isinstance(value, bool) and kind is int:
        raise BadRequest(f"{key} has the wrong type")
    return value


def done():
    return web.Response(status=204)


@routes.get("/api/version")
async def version(request):
    return web.Response(text=fingerprint(request.app[WEB]))


@routes.get("/api/today")
async def today(request):
    return web.json_response(meals.today(_db(request)))


@routes.get("/api/carousel")
async def carousel(request):
    return web.json_response(meals.cards(_db(request)))


@routes.post("/api/today/eaten")
async def eaten(request):
    meals.eaten(_db(request), await _body(request, "recipe_id", int))
    return web.json_response(meals.today(_db(request)))


@routes.post("/api/today/choose")
async def choose(request):
    meals.choose(_db(request), await _body(request, "recipe_id", int))
    return web.json_response(meals.today(_db(request)))


@routes.delete("/api/stock/{id}")
async def stock_remove(request):
    stock.remove(_db(request), _id(request))
    return done()


@routes.post("/api/stock/{id}/opened")
async def stock_opened(request):
    stock.mark_opened(_db(request), _id(request))
    return done()


@routes.get("/api/ingredients")
async def ingredient_cards(request):
    return web.json_response(ingredients.cards(_db(request)))


@routes.post("/api/shopping")
async def shopping_add(request):
    added = shopping.add_missing(_db(request), await _body(request, "recipe_id", int))
    return web.json_response({"added": added})


@routes.get("/api/warnings")
async def warning_list(request):
    return web.json_response(warnings.expired(_db(request)))


@routes.get("/api/recipes")
async def recipe_list(request):
    return web.json_response(recipes.summaries(_db(request)))


@routes.get("/api/recipes/{id}")
async def recipe_detail(request):
    return web.json_response(recipes.detail(_db(request), _id(request)))


@routes.put("/api/recipes/{id}/opinion")
async def recipe_opinion(request):
    recipes.set_opinion(_db(request), _id(request), await _body(request, "opinion", str))
    return done()


@web.middleware
async def errors(request, handler):
    try:
        return await handler(request)
    except NotFound as err:
        return web.json_response({"error": str(err)}, status=404)
    except BadRequest as err:
        return web.json_response({"error": str(err)}, status=err.status)
    except sqlite3.Error as err:
        logging.exception("database error")
        return web.json_response({"error": f"database error: {err}"}, status=500)


@web.middleware
async def no_cache(request, handler):
    response = await handler(request)
    response.headers["Cache-Control"] = "no-cache"
    return response
