from . import stock
from .errors import BadRequest


def capitalised(name):
    return name[:1].upper() + name[1:]


def resolve(conn, ref, made):
    if "id" in ref:
        if conn.execute("SELECT 1 FROM ingredients WHERE id = ?", (ref["id"],)).fetchone() is None:
            raise BadRequest(f"ingredient {ref['id']} does not exist")
        return ref["id"]
    name = ref["new"]
    if name not in made:
        made[name] = find(conn, name) or conn.execute("INSERT INTO ingredients (name) VALUES (?)", (name,)).lastrowid
    return made[name]


def find(conn, name):
    row = conn.execute(
        """SELECT id FROM ingredients WHERE name = :name
           UNION ALL SELECT ingredient_id FROM ingredient_names WHERE name = :name LIMIT 1""",
        {"name": name.strip().lower()},
    ).fetchone()
    return row[0] if row else None


def learn_name(conn, name, ingredient_id):
    name = (name or "").strip().lower()
    if name and find(conn, name) is None:
        conn.execute("INSERT INTO ingredient_names (name, ingredient_id) VALUES (?, ?)", (name, ingredient_id))


def names(conn):
    return [dict(r) for r in conn.execute(
        """SELECT id, name FROM ingredients
           UNION ALL SELECT ingredient_id, name FROM ingredient_names
           ORDER BY name""")]


def _recipes_by_ingredient(conn):
    found = {}
    for row in conn.execute(
        """SELECT DISTINCT c.stocked_id AS ingredient_id, w.recipe_id, w.recipe, w.needed, w.have, w.missing
           FROM recipe_ingredients ri JOIN counts_for c ON c.ingredient_id = ri.ingredient_id
           JOIN what_can_i_cook w ON w.recipe_id = ri.recipe_id
           ORDER BY w.needed - w.have, w.recipe"""
    ):
        found.setdefault(row["ingredient_id"], []).append(
            {"id": row["recipe_id"], "name": row["recipe"], "needed": row["needed"], "have": row["have"], "missing": row["missing"]}
        )
    return found


def cards(conn):
    known = {row["id"]: row for row in conn.execute("SELECT id, name, image FROM ingredients")}
    recipes = _recipes_by_ingredient(conn)
    by_ingredient = {}
    result = []
    for item in stock.list_all(conn):
        if item["ingredient_id"] is None:
            result.append({"id": None, "name": item["item"], "image": None, "packs": [item], "recipes": []})
        else:
            by_ingredient.setdefault(item["ingredient_id"], []).append(item)
    for ingredient_id, packs in by_ingredient.items():
        found = known.get(ingredient_id)
        name = capitalised(found["name"]) if found else packs[0]["item"]
        result.append({"id": ingredient_id, "name": name, "image": found and found["image"], "packs": packs,
                       "recipes": recipes.get(ingredient_id, [])})
    result.sort(key=lambda card: card["name"].lower())
    return result
