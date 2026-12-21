import json

from . import cravings, meals, plans, preferences, rerolls, shopping
from .db import transaction
from .errors import BadRequest


def _check_recipe(conn, recipe_id, excluded, light):
    row = conn.execute("SELECT name, opinion FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise BadRequest(f"recipe {recipe_id} does not exist")
    if row["opinion"] == "disliked":
        raise BadRequest(f"{row['name']} is disliked")
    if recipe_id in excluded:
        raise BadRequest(f"{row['name']} contains a food that is never recommended")
    if light and set(shopping.missing_for(conn, recipe_id)) - shopping.on_order(conn):
        raise BadRequest(f"{row['name']} needs food that is not in the house or on the order")


def _check(conn, mode, days, answer, swap, ordering):
    planned = answer["meals"]
    wanted = {d.isoformat() for d in days}
    given = [m["day"] for m in planned]
    if len(given) != len(set(given)):
        raise BadRequest("a day has more than one meal")
    if set(given) != wanted:
        raise BadRequest(f"plan exactly these days: {', '.join(sorted(wanted))}")
    excluded = preferences.excluded_recipes(conn)
    rerolled = rerolls.for_week(conn, plans.week_start(days[0]))
    for meal in planned:
        _check_recipe(conn, meal["recipe_id"], excluded, not ordering)
        if meal["recipe_id"] in rerolled or swap and meal["recipe_id"] == swap["recipe_id"]:
            raise BadRequest(f"recipe {meal['recipe_id']} was rerolled this week: he does not want it on any day")
    if not ordering and answer["top_ups"]:
        raise BadRequest("nothing is bought midweek: top_ups must be empty")
    for top_up in answer["top_ups"]:
        row = conn.execute(
            """SELECT i.name, EXISTS(SELECT 1 FROM short_life_foods f WHERE f.ingredient_id = i.id) AS short_life
               FROM ingredients i WHERE i.id = ?""",
            (top_up["ingredient_id"],),
        ).fetchone()
        if row is None:
            raise BadRequest(f"ingredient {top_up['ingredient_id']} does not exist")
        if row["short_life"]:
            raise BadRequest(f"{row['name']} is short-life: it is only bought for a planned meal")


def needed(conn, planned):
    wants, used = {}, set()
    for meal in sorted(planned, key=lambda m: m["day"]):
        slots = {}
        for row in conn.execute(
            """SELECT COALESCE(ri.alternative_to, ri.id) AS slot, ri.ingredient_id, ri.alternative_to IS NULL AS main,
                 i.always_in, EXISTS(SELECT 1 FROM short_life_foods f WHERE f.ingredient_id = ri.ingredient_id) AS short_life,
                 (SELECT json_group_array(s.id) FROM counts_for c JOIN stock_status s ON s.ingredient_id = c.stocked_id
                  WHERE c.ingredient_id = ri.ingredient_id AND s.status != 'off'
                    AND (s.expires IS NULL OR s.expires >= ?)) AS packs
               FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id WHERE ri.recipe_id = ?""",
            (meal["day"], meal["recipe_id"]),
        ):
            slots.setdefault(row["slot"], []).append(row)
        for options in slots.values():
            main = next((o["ingredient_id"] for o in options if o["main"]), None)
            if main is None or any(o["always_in"] for o in options):
                continue
            pack = next((p for o in options for p in json.loads(o["packs"]) if not (o["short_life"] and p in used)), None)
            if pack is None:
                wants.setdefault(main, []).append(meal["recipe_id"])
            elif any(o["short_life"] for o in options):
                used.add(pack)
    return wants


def save(conn, *, mode, week_start, days, answer, reason=None, swap=None, shop=False):
    ordering = mode == "full" or shop
    _check(conn, mode, days, answer, swap, ordering)
    planned = sorted(answer["meals"], key=lambda m: m["day"])
    with transaction(conn):
        plan_id = conn.execute(
            "INSERT INTO plans (week_start, mode, reason, notes, ordered) VALUES (?, ?, ?, ?, ?)",
            (week_start.isoformat(), mode, reason, answer["summary"], int(ordering)),
        ).lastrowid
        for meal in planned:
            current = meals.open_planned(conn, meal["day"])
            if mode == "light" and current is not None and current["recipe_id"] == meal["recipe_id"]:
                continue
            if current is not None:
                meals.close(conn, current["id"], "replaced" if mode == "full" else "swapped")
            conn.execute(
                "INSERT INTO meals (day, recipe_id, status, source, plan_id, notes) VALUES (?, ?, 'planned', 'plan', ?, ?)",
                (meal["day"], meal["recipe_id"], plan_id, meal["why"]),
            )
            cravings.planned(conn, meal["recipe_id"], meal["day"])
        if ordering:
            _order(conn, week_start, plan_id, [(t["ingredient_id"], t["why"]) for t in answer["top_ups"]])
    return plan_id


def _older(conn, week_start, plan_id):
    return [row[0] for row in conn.execute(
        "SELECT id FROM plans WHERE week_start = ? AND ordered = 1 AND id != ?", (week_start.isoformat(), plan_id)
    )]


def _order(conn, week_start, plan_id, top_ups):
    week = [dict(row) for row in conn.execute(
        "SELECT day, recipe_id FROM meals WHERE status = 'planned' AND outcome IS NULL AND day BETWEEN ? AND ?",
        (week_start.isoformat(), (week_start + plans.WEEK - plans.DAY).isoformat()),
    )]
    wants = {}
    for ingredient_id, recipe_ids in needed(conn, week).items():
        amounts = [a for a in (shopping.printed_amount(conn, r, ingredient_id) for r in recipe_ids) if a]
        wants[ingredient_id] = (recipe_ids[0], "; ".join(amounts) or None, None)
    for ingredient_id, why in top_ups:
        wants.setdefault(ingredient_id, (None, None, why))
    shopping.reorder(conn, _older(conn, week_start, plan_id), plan_id, wants)


def reorder(conn, week_start, reason):
    with transaction(conn):
        plan_id = conn.execute(
            "INSERT INTO plans (week_start, mode, reason, ordered) VALUES (?, 'light', ?, 1)", (week_start.isoformat(), reason)
        ).lastrowid
        older = _older(conn, week_start, plan_id)
        marks = ", ".join("?" * len(older))
        top_ups = [tuple(row) for row in conn.execute(
            f"""SELECT ingredient_id, notes FROM shopping_list WHERE plan_id IN ({marks}) AND recipe_id IS NULL
                AND done_at IS NULL AND stored_at IS NULL AND dropped_at IS NULL""",
            tuple(older),
        )]
        _order(conn, week_start, plan_id, top_ups)
    return plan_id
