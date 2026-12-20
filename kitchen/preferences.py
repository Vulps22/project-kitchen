from .db import transaction

CATEGORIES = ("food_preference", "diet", "household", "exclusion")


def listed(conn):
    return [dict(row) for row in conn.execute("SELECT category, topic, note FROM preferences ORDER BY category, id")]


def excluded_ingredients(conn):
    return {
        row[0]
        for row in conn.execute(
            """SELECT DISTINCT c.stocked_id FROM preferences p
               JOIN ingredients i ON i.name LIKE '%' || lower(trim(p.topic)) || '%'
               JOIN counts_for c ON c.ingredient_id = i.id
               WHERE p.category = 'exclusion'"""
        )
    }


def excluded_recipes(conn):
    banned = excluded_ingredients(conn)
    if not banned:
        return set()
    marks = ", ".join("?" * len(banned))
    return {
        row[0]
        for row in conn.execute(f"SELECT DISTINCT recipe_id FROM recipe_ingredients WHERE ingredient_id IN ({marks})", tuple(banned))
    }


def from_options(conn, options):
    rows = options.get("preferences")
    if rows is None:
        return
    wanted = [
        {
            "category": row.get("category") if row.get("category") in CATEGORIES else "household",
            "topic": (row.get("topic") or "").strip(),
            "note": (row.get("note") or "").strip(),
        }
        for row in rows
    ]
    wanted = [row for row in wanted if row["topic"] and row["note"]]
    if sorted(map(tuple, map(dict.values, wanted))) == sorted(map(tuple, map(dict.values, listed(conn)))):
        return
    with transaction(conn):
        conn.execute("DELETE FROM preferences")
        conn.executemany("INSERT INTO preferences (category, topic, note) VALUES (:category, :topic, :note)", wanted)
