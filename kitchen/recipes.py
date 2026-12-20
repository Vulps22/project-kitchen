import json

from . import cravings, stock
from .card_reader import NUTRIENTS
from .errors import BadRequest, NotFound

OPINIONS = ("none", "liked", "disliked")

SUMMARY_SQL = """
SELECT w.recipe_id AS id, w.recipe AS name, w.source, w.card_code, w.needed, w.have, w.missing,
  (SELECT MIN(s.days_left) FROM recipe_ingredients ri JOIN counts_for c ON c.ingredient_id = ri.ingredient_id
    JOIN stock_status s ON s.ingredient_id = c.stocked_id
    WHERE ri.recipe_id = w.recipe_id AND s.status = 'ok') AS soonest_days_left,
  (SELECT n.energy_kcal FROM recipe_nutrition n WHERE n.recipe_id = w.recipe_id AND n.variant = 'standard'
    ORDER BY n.serves LIMIT 1) AS kcal,
  r.opinion, r.image,
  (SELECT json_group_array(DISTINCT i.name) FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
    WHERE ri.recipe_id = w.recipe_id) AS ingredients
FROM what_can_i_cook w JOIN recipes r ON r.id = w.recipe_id"""


def _summary(row):
    return {**dict(row), "ingredients": json.loads(row["ingredients"])}


def summaries(conn):
    return [_summary(row) for row in conn.execute(f"{SUMMARY_SQL} ORDER BY w.needed - w.have, w.recipe")]


def detail(conn, recipe_id):
    row = conn.execute(f"{SUMMARY_SQL} WHERE w.recipe_id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise NotFound("no such recipe")
    amounts = {}
    for a in conn.execute(
        """SELECT a.recipe_ingredient_id, a.serves, a.printed, a.count, a.size, a.unit, a.estimated, a.notes
           FROM recipe_amounts a JOIN recipe_ingredients ri ON ri.id = a.recipe_ingredient_id
           WHERE ri.recipe_id = ? ORDER BY a.serves""",
        (recipe_id,),
    ):
        amounts.setdefault(a["recipe_ingredient_id"], []).append(
            {k: a[k] for k in ("serves", "printed", "count", "size", "unit", "notes")} | {"estimated": bool(a["estimated"])}
        )
    ingredients = [
        {**dict(r), "pantry": bool(r["pantry"]), "have": bool(r["have"]), "amounts": amounts.get(r["row"], [])}
        for r in conn.execute(
            """SELECT ri.id AS row, i.id, i.name, ri.alternative_to, ri.pantry, ri.notes,
                 EXISTS(SELECT 1 FROM on_hand h WHERE h.ingredient_id = i.id) AS have
               FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
               WHERE ri.recipe_id = ?
               ORDER BY COALESCE(ri.alternative_to, ri.id), ri.alternative_to IS NOT NULL, i.name""",
            (recipe_id,),
        )
    ]
    nutrition = [
        dict(n)
        for n in conn.execute(
            f"""SELECT n.variant, n.serves, i.name AS swap, {", ".join(f"n.{k}" for k in NUTRIENTS)}
               FROM recipe_nutrition n LEFT JOIN ingredients i ON i.id = n.swap_ingredient_id
               WHERE n.recipe_id = ? ORDER BY n.serves, n.variant <> 'standard', n.variant""",
            (recipe_id,),
        )
    ]
    return {
        **dict(row),
        "sizes": sorted({a["serves"] for found in amounts.values() for a in found} | {n["serves"] for n in nutrition}),
        "nutrition": nutrition,
        "craving": cravings.is_open(conn, recipe_id),
        "ingredients": ingredients,
        "stock": stock.for_ingredients(conn, [i["id"] for i in ingredients]),
    }


def ready(conn, recipe_id):
    row = conn.execute("SELECT needed - have FROM what_can_i_cook WHERE recipe_id = ?", (recipe_id,)).fetchone()
    return row is not None and row[0] == 0


def set_opinion(conn, recipe_id, opinion):
    if opinion not in OPINIONS:
        raise BadRequest(f"opinion must be one of {', '.join(OPINIONS)}")
    if conn.execute("UPDATE recipes SET opinion = ? WHERE id = ?", (opinion, recipe_id)).rowcount == 0:
        raise NotFound("no such recipe")


def expiring_by_recipe(conn, within_days):
    found = {}
    for row in conn.execute(
        """SELECT DISTINCT ri.recipe_id, s.item, s.days_left
           FROM recipe_ingredients ri JOIN counts_for c ON c.ingredient_id = ri.ingredient_id
           JOIN stock_status s ON s.ingredient_id = c.stocked_id
           WHERE s.status = 'ok' AND s.days_left <= ?
           ORDER BY s.days_left, s.item""",
        (within_days,),
    ):
        found.setdefault(row["recipe_id"], []).append({"item": row["item"], "days_left": row["days_left"]})
    return found
