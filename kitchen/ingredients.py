from . import stock


def capitalised(name):
    return name[:1].upper() + name[1:]


def names(conn):
    return [dict(r) for r in conn.execute("SELECT id, name FROM ingredients ORDER BY name")]


def _recipes_by_ingredient(conn):
    found = {}
    for row in conn.execute(
        """SELECT DISTINCT ri.ingredient_id, w.recipe_id, w.recipe, w.needed, w.have, w.missing
           FROM recipe_ingredients ri JOIN what_can_i_cook w ON w.recipe_id = ri.recipe_id
           ORDER BY w.needed - w.have, w.recipe"""
    ):
        found.setdefault(row["ingredient_id"], []).append(
            {"id": row["recipe_id"], "name": row["recipe"], "needed": row["needed"], "have": row["have"], "missing": row["missing"]}
        )
    return found


def cards(conn):
    names = dict(conn.execute("SELECT id, name FROM ingredients").fetchall())
    recipes = _recipes_by_ingredient(conn)
    by_ingredient = {}
    result = []
    for item in stock.list_all(conn):
        if item["ingredient_id"] is None:
            result.append({"id": None, "name": item["item"], "packs": [item], "recipes": []})
        else:
            by_ingredient.setdefault(item["ingredient_id"], []).append(item)
    for ingredient_id, packs in by_ingredient.items():
        name = capitalised(names[ingredient_id]) if ingredient_id in names else packs[0]["item"]
        result.append({"id": ingredient_id, "name": name, "packs": packs, "recipes": recipes.get(ingredient_id, [])})
    result.sort(key=lambda card: card["name"].lower())
    return result
