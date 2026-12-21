import logging
import sqlite3

from aiohttp import web

from . import cravings, ingredients, meals, photos, plans, recipe_save, recipes, rerolls, salt, shopping, stock, warnings
from .errors import BadPath, BadRequest, NotFound
from .version import fingerprint

routes = web.RouteTableDef()
DB = web.AppKey("db")
WEB = web.AppKey("web")
SCANS = web.AppKey("scans")
CHANGES = web.AppKey("changes")
IMAGES = web.AppKey("images")
FOOD = web.AppKey("food")
OPTIONS = web.AppKey("options")
PLANNER = web.AppKey("planner")


def _db(request):
    return request.app[DB]


def _number_in(request, key):
    try:
        return int(request.match_info[key])
    except ValueError:
        raise BadPath(f"{key} must be a number") from None


def _id(request):
    return _number_in(request, "id")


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


@routes.get("/api/changes")
async def changes(request):
    return web.json_response({"token": await request.app[CHANGES].wait(request.query.get("since"))})


@routes.get("/api/today")
async def today(request):
    return web.json_response(meals.today(_db(request)))


@routes.get("/api/carousel")
async def carousel(request):
    return web.json_response(meals.cards(_db(request)))


@routes.post("/api/today/eaten")
async def eaten(request):
    if meals.eaten(_db(request), await _body(request, "recipe_id", int)):
        request.app[PLANNER].request_light("ate something else")
    return web.json_response(meals.today(_db(request)))


@routes.post("/api/today/choose")
async def choose(request):
    if meals.choose(_db(request), await _body(request, "recipe_id", int)):
        request.app[PLANNER].request_light("picked something else tonight")
    schedule = request.app[OPTIONS].get("salt_grinds", salt.SCHEDULE)
    return web.json_response({**meals.today(_db(request)), "salt_grinds": salt.grinds(_db(request), schedule)})


@routes.get("/api/plan")
async def plan_view(request):
    planner = request.app[PLANNER]
    return web.json_response({**plans.view(_db(request), planner.today()), **planner.state()})


@routes.post("/api/plan")
async def plan_start(request):
    request.app[PLANNER].start_full()
    return done()


@routes.post("/api/plan/meals/{id}/skip")
async def plan_skip(request):
    day = meals.skip(_db(request), _id(request))
    request.app[PLANNER].request_light("skipped a meal", day=day)
    return done()


@routes.post("/api/plan/meals/{id}/swap")
async def plan_swap(request):
    meal = meals.open_meal(_db(request), _id(request))
    swap = {"day": meal["day"], "recipe_id": meal["recipe_id"], "name": meal["name"]}
    if not request.app[PLANNER].request_light("asked to swap a meal", day=meal["day"], swap=swap):
        raise BadRequest("that meal is not part of a plan")
    rerolls.add(_db(request), meal["day"], meal["recipe_id"])
    return done()


@routes.post("/api/plan/meals/{id}/pick")
async def plan_pick(request):
    day = meals.pick(_db(request), _id(request), await _body(request, "recipe_id", int))
    if day:
        request.app[PLANNER].request_light("picked a meal for a day", day=day)
    return done()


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


@routes.put("/api/recipes/{id}/craving")
async def recipe_craving(request):
    on = await _body(request, "on", bool)
    cravings.flag(_db(request), _id(request), on)
    if on and recipes.ready(_db(request), _id(request)):
        request.app[PLANNER].request_light("fancied a recipe that is all in")
    return done()


@routes.get("/api/ingredient-names")
async def ingredient_names(request):
    return web.json_response(ingredients.names(_db(request)))


@routes.post("/api/scans")
async def scan_start(request):
    return web.json_response({"id": await request.app[SCANS].start(await request.multipart())})


@routes.get("/api/scans/{scan}")
async def scan_state(request):
    return web.json_response(request.app[SCANS].state(request.match_info["scan"]))


@routes.get("/api/scans/{scan}/image")
async def scan_image(request):
    return web.FileResponse(request.app[SCANS].image(request.match_info["scan"]))


@routes.delete("/api/scans/{scan}")
async def scan_discard(request):
    request.app[SCANS].discard(request.match_info["scan"])
    return done()


@routes.post("/api/scans/{scan}/confirm")
async def scan_confirm(request):
    scans, scan_id = request.app[SCANS], request.match_info["scan"]
    draft = await _body(request, "draft", dict)
    keep = (await request.json()).get("keep_image") is True
    images, conn = request.app[IMAGES], _db(request)

    def store(recipe_id):
        photos.point(conn, images, "recipe", recipe_id, photos.keep(scans.image(scan_id), images, "recipe", recipe_id))

    saved = recipe_save.save(conn, draft, store if keep else None)
    scans.discard(scan_id)
    return web.json_response(saved)


@routes.get("/api/food")
async def food_state(request):
    return web.json_response(request.app[FOOD].state(_db(request)))


@routes.delete("/api/food")
async def food_discard(request):
    request.app[FOOD].discard()
    return done()


@routes.get("/api/food/listen")
async def food_listen(request):
    ws = web.WebSocketResponse(heartbeat=20)
    await ws.prepare(request)
    await request.app[FOOD].listen(ws)
    return ws


@routes.post("/api/food/lines/{line}/retry")
async def food_retry(request):
    request.app[FOOD].retry(_number_in(request, "line"))
    return done()


@routes.delete("/api/food/lines/{line}")
async def food_remove_line(request):
    request.app[FOOD].remove_line(_number_in(request, "line"))
    return done()


@routes.patch("/api/food/rows/{row}")
async def food_edit_row(request):
    request.app[FOOD].edit_row(_number_in(request, "row"), await _body(request, "changes", dict), _db(request))
    return done()


@routes.delete("/api/food/rows/{row}")
async def food_remove_row(request):
    request.app[FOOD].remove_row(_number_in(request, "row"))
    return done()


@routes.post("/api/food/rows/{row}/image")
async def food_row_image(request):
    await request.app[FOOD].set_image(_number_in(request, "row"), await request.multipart())
    return done()


@routes.get("/api/food/rows/{row}/image")
async def food_row_image_file(request):
    return web.FileResponse(request.app[FOOD].image(_number_in(request, "row")))


@routes.post("/api/food/confirm")
async def food_confirm(request):
    return web.json_response({"added": request.app[FOOD].confirm(_db(request), request.app[IMAGES])})


@routes.get("/api/images/{name}")
async def image(request):
    name = request.match_info["name"]
    path = request.app[IMAGES] / name
    if "/" in name or name.startswith(".") or not path.is_file():
        raise NotFound("no such image")
    response = web.FileResponse(path)
    if photos.cacheable(name):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return response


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
    response.headers.setdefault("Cache-Control", "no-cache")
    return response
