from . import stock
from .errors import BadRequest, NotFound

OPINIONS = ("none", "liked", "disliked")

SUMMARY_SQL = """
SELECT w.recipe_id AS id, w.recipe AS name, w.source, w.card_code, w.needed, w.have, w.missing,
  (SELECT MIN(s.days_left) FROM recipe_ingredients ri JOIN stock_status s ON s.ingredient_id = ri.ingredient_id
    WHERE ri.recipe_id = w.recipe_id AND s.status = 'ok') AS soonest_days_left,
  (SELECT n.energy_kcal FROM recipe_nutrition n WHERE n.recipe_id = w.recipe_id AND n.variant = 'standard'
    ORDER BY n.serves LIMIT 1) AS kcal,
  (SELECT r.opinion FROM recipes r WHERE r.id = w.recipe_id) AS opinion
FROM what_can_i_cook w"""


def summaries(conn):
    return [dict(row) for row in conn.execute(f"{SUMMARY_SQL} ORDER BY w.needed - w.have, w.recipe")]


def detail(conn, recipe_id):
    row = conn.execute(f"{SUMMARY_SQL} WHERE w.recipe_id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise NotFound("no such recipe")
    amounts = {}
    for a in conn.execute(
        """SELECT ingredient_id, serves, printed, count, size, unit, estimated
           FROM recipe_amounts WHERE recipe_id = ? ORDER BY serves""",
        (recipe_id,),
    ):
        amounts.setdefault(a["ingredient_id"], []).append(
            {k: a[k] for k in ("serves", "printed", "count", "size", "unit")} | {"estimated": bool(a["estimated"])}
        )
    ingredients = [
        {**dict(r), "have": bool(r["have"]), "amounts": amounts.get(r["id"], [])}
        for r in conn.execute(
            """SELECT i.id, i.name, ri.alternative_to,
                 EXISTS(SELECT 1 FROM stock_status s WHERE s.ingredient_id = i.id AND s.status != 'off') AS have
               FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
               WHERE ri.recipe_id = ?
               ORDER BY COALESCE(ri.alternative_to, ri.ingredient_id), ri.alternative_to IS NOT NULL, i.name""",
            (recipe_id,),
        )
    ]
    return {
        **dict(row),
        "sizes": sorted({a["serves"] for found in amounts.values() for a in found}),
        "ingredients": ingredients,
        "stock": stock.for_ingredients(conn, [i["id"] for i in ingredients]),
    }


def set_opinion(conn, recipe_id, opinion):
    if opinion not in OPINIONS:
        raise BadRequest(f"opinion must be one of {', '.join(OPINIONS)}")
    if conn.execute("UPDATE recipes SET opinion = ? WHERE id = ?", (opinion, recipe_id)).rowcount == 0:
        raise NotFound("no such recipe")


def expiring_by_recipe(conn, within_days):
    found = {}
    for row in conn.execute(
        """SELECT DISTINCT ri.recipe_id, s.item, s.days_left
           FROM recipe_ingredients ri JOIN stock_status s ON s.ingredient_id = ri.ingredient_id
           WHERE s.status = 'ok' AND s.days_left <= ?
           ORDER BY s.days_left, s.item""",
        (within_days,),
    ):
        found.setdefault(row["recipe_id"], []).append({"item": row["item"], "days_left": row["days_left"]})
    return found
