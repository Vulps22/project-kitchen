from .card_reader import NUTRIENTS
from .db import transaction
from .errors import BadRequest, NotFound

AMOUNT_FIELDS = ("printed", "count", "size", "unit", "notes")


def _text(value, where, required=False):
    if value is None or isinstance(value, str) and not value.strip():
        if required:
            raise BadRequest(f"{where} is empty")
        return None
    if not isinstance(value, str):
        raise BadRequest(f"{where} must be text")
    return value.strip()


def _number(value, where, zero=False):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value == 0 and not zero:
        raise BadRequest(f"{where} must be a number {'of 0 or more' if zero else 'above 0'}")
    return value


def _serves(value, where):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise BadRequest(f"{where} must be a whole number of people")
    return value


def _position(value, where, size):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < size:
        raise BadRequest(f"{where} points at no ingredient")
    return value


def _list(draft, key):
    value = draft.get(key)
    if not isinstance(value, list):
        raise BadRequest(f"{key} must be a list")
    return value


def clean(draft):
    if not isinstance(draft, dict):
        raise BadRequest("draft must be an object")
    recipe = draft.get("recipe")
    if not isinstance(recipe, dict):
        raise BadRequest("recipe is missing")
    existing = draft.get("existing_recipe_id")
    if existing is not None and (isinstance(existing, bool) or not isinstance(existing, int)):
        raise BadRequest("existing_recipe_id must be a recipe id")
    raw = _list(draft, "ingredients")
    if not raw:
        raise BadRequest("the recipe has no ingredients")
    ingredients = []
    for n, item in enumerate(raw):
        where = f"ingredient {n + 1}"
        if not isinstance(item, dict) or not isinstance(item.get("ingredient"), dict):
            raise BadRequest(f"{where} is malformed")
        ref = item["ingredient"]
        if "id" in ref:
            if isinstance(ref["id"], bool) or not isinstance(ref["id"], int):
                raise BadRequest(f"{where} has a bad id")
            ref = {"id": ref["id"]}
        else:
            ref = {"new": _text(ref.get("new"), f"{where} name", required=True).lower()}
        amounts = []
        for a in item.get("amounts") or []:
            if not isinstance(a, dict):
                raise BadRequest(f"{where} has a malformed amount")
            serves = _serves(a.get("serves"), f"{where} people")
            amounts.append({
                "serves": serves,
                "printed": _text(a.get("printed"), f"{where} amount for {serves}", required=True),
                "count": _number(a.get("count"), f"{where} count for {serves}"),
                "size": _number(a.get("size"), f"{where} size for {serves}"),
                "unit": _text(a.get("unit"), f"{where} unit for {serves}"),
                "notes": _text(a.get("notes"), f"{where} amount note"),
            })
        if len({a["serves"] for a in amounts}) != len(amounts):
            raise BadRequest(f"{where} has two amounts for the same number of people")
        ingredients.append({
            "ingredient": ref,
            "alternative_to": _position(item.get("alternative_to"), f"{where} swap", len(raw)),
            "pantry": bool(item.get("pantry")),
            "notes": _text(item.get("notes"), f"{where} note"),
            "amounts": amounts,
        })
    for n, item in enumerate(ingredients):
        target = item["alternative_to"]
        if target is not None and (target == n or ingredients[target]["alternative_to"] is not None):
            raise BadRequest(f"ingredient {n + 1} can only swap for an ingredient that is not itself a swap")
    nutrition = []
    for n, item in enumerate(_list(draft, "nutrition")):
        if not isinstance(item, dict):
            raise BadRequest(f"nutrition {n + 1} is malformed")
        nutrition.append(
            {"variant": _text(item.get("variant"), f"nutrition {n + 1} variant") or "standard",
             "serves": _serves(item.get("serves"), f"nutrition {n + 1} people"),
             "swap": _position(item.get("swap"), f"nutrition {n + 1} swap", len(ingredients)),
             "notes": _text(item.get("notes"), f"nutrition {n + 1} note")}
            | {k: _number(item.get(k), f"nutrition {n + 1} {k}", zero=True) for k in NUTRIENTS}
        )
    if len({(x["variant"], x["serves"]) for x in nutrition}) != len(nutrition):
        raise BadRequest("two nutrition entries for the same variant and number of people")
    return {
        "existing_recipe_id": existing,
        "recipe": {
            "name": _text(recipe.get("name"), "recipe name", required=True),
            "source": _text(recipe.get("source"), "recipe source", required=True),
            "card_code": _text(recipe.get("card_code"), "card code"),
            "notes": _text(recipe.get("notes"), "recipe note"),
        },
        "ingredients": ingredients,
        "nutrition": nutrition,
    }


def _ingredient_id(conn, ref, made):
    if "id" in ref:
        if conn.execute("SELECT 1 FROM ingredients WHERE id = ?", (ref["id"],)).fetchone() is None:
            raise BadRequest(f"ingredient {ref['id']} does not exist")
        return ref["id"]
    name = ref["new"]
    if name not in made:
        row = conn.execute("SELECT id FROM ingredients WHERE name = ?", (name,)).fetchone()
        made[name] = row["id"] if row else conn.execute("INSERT INTO ingredients (name) VALUES (?)", (name,)).lastrowid
    return made[name]


def _recipe(conn, draft):
    recipe = draft["recipe"]
    recipe_id = draft["existing_recipe_id"]
    if recipe_id is None:
        taken = conn.execute("SELECT id FROM recipes WHERE name = ? AND source = ?", (recipe["name"], recipe["source"])).fetchone()
        if taken:
            raise BadRequest(f"{recipe['name']} from {recipe['source']} is already a recipe: choose it to update it")
        return conn.execute(
            "INSERT INTO recipes (name, source, card_code, notes) VALUES (:name, :source, :card_code, :notes)", recipe
        ).lastrowid, True
    if conn.execute("SELECT 1 FROM recipes WHERE id = ?", (recipe_id,)).fetchone() is None:
        raise NotFound("the recipe to update no longer exists")
    for field in ("name", "source", "card_code", "notes"):
        if recipe[field] is not None:
            conn.execute(f"UPDATE recipes SET {field} = ? WHERE id = ?", (recipe[field], recipe_id))
    return recipe_id, False


def _rows(conn, recipe_id, items, ingredient_ids):
    existing = [dict(r) for r in conn.execute(
        "SELECT id, ingredient_id, notes FROM recipe_ingredients WHERE recipe_id = ? ORDER BY id", (recipe_id,)
    )]

    def match(ingredient_id, notes):
        for wanted in (lambda r: (r["notes"] or "").lower() == (notes or "").lower(), lambda r: r["notes"] is None):
            for row in existing:
                if row["ingredient_id"] == ingredient_id and wanted(row):
                    existing.remove(row)
                    return row["id"]
        return None

    rows = [match(ingredient_ids[n], item["notes"]) for n, item in enumerate(items)]
    for swaps in (False, True):
        for n, item in enumerate(items):
            if (item["alternative_to"] is not None) != swaps:
                continue
            values = {
                "recipe_id": recipe_id,
                "ingredient_id": ingredient_ids[n],
                "alternative_to": rows[item["alternative_to"]] if swaps else None,
                "pantry": int(item["pantry"]),
                "notes": item["notes"],
            }
            if rows[n] is None:
                rows[n] = conn.execute(
                    """INSERT INTO recipe_ingredients (recipe_id, ingredient_id, alternative_to, pantry, notes)
                       VALUES (:recipe_id, :ingredient_id, :alternative_to, :pantry, :notes)""",
                    values,
                ).lastrowid
            else:
                conn.execute(
                    """UPDATE recipe_ingredients SET alternative_to = :alternative_to, pantry = :pantry,
                         notes = COALESCE(:notes, notes) WHERE id = :row""",
                    values | {"row": rows[n]},
                )
    return rows


def save(conn, draft, image=None):
    draft = clean(draft)
    sizes = sorted({a["serves"] for i in draft["ingredients"] for a in i["amounts"]} | {x["serves"] for x in draft["nutrition"]})
    with transaction(conn):
        recipe_id, created = _recipe(conn, draft)
        made = {}
        ingredient_ids = [_ingredient_id(conn, item["ingredient"], made) for item in draft["ingredients"]]
        rows = _rows(conn, recipe_id, draft["ingredients"], ingredient_ids)
        for row, item in zip(rows, draft["ingredients"]):
            for a in item["amounts"]:
                conn.execute(
                    """INSERT INTO recipe_amounts (recipe_ingredient_id, serves, printed, count, size, unit, notes)
                       VALUES (?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT DO UPDATE SET printed = excluded.printed, count = excluded.count, size = excluded.size,
                         unit = excluded.unit, notes = excluded.notes, estimated = 0""",
                    (row, a["serves"], *(a[k] for k in AMOUNT_FIELDS)),
                )
        for x in draft["nutrition"]:
            conn.execute(
                f"""INSERT OR REPLACE INTO recipe_nutrition
                      (recipe_id, variant, serves, swap_ingredient_id, {", ".join(NUTRIENTS)}, notes)
                    VALUES (?, ?, ?, ?, {", ".join("?" * len(NUTRIENTS))}, ?)""",
                (recipe_id, x["variant"], x["serves"], None if x["swap"] is None else ingredient_ids[x["swap"]],
                 *(x[k] for k in NUTRIENTS), x["notes"]),
            )
        if image is not None:
            conn.execute("UPDATE recipes SET image = ? WHERE id = ?", (image(recipe_id), recipe_id))
    return {"recipe_id": recipe_id, "created": created, "sizes": sizes}
