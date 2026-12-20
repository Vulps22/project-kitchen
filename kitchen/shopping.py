from .db import transaction

NOW = "strftime('%Y-%m-%dT%H:%M:%SZ', 'now')"
OPEN = "done_at IS NULL AND stored_at IS NULL AND dropped_at IS NULL"


def printed_amount(conn, recipe_id, ingredient_id):
    row = conn.execute(
        """SELECT a.printed FROM recipe_amounts a JOIN recipe_ingredients ri ON ri.id = a.recipe_ingredient_id
           WHERE ri.recipe_id = ? AND ri.ingredient_id = ? AND a.printed IS NOT NULL
           ORDER BY a.serves LIMIT 1""",
        (recipe_id, ingredient_id),
    ).fetchone()
    return row["printed"] if row else None


def missing_for(conn, recipe_id):
    return [
        row["ingredient_id"]
        for row in conn.execute(
            """SELECT ri.ingredient_id FROM recipe_ingredients ri
               WHERE ri.recipe_id = ? AND ri.alternative_to IS NULL
                 AND NOT EXISTS (
                   SELECT 1 FROM recipe_ingredients opt JOIN on_hand h ON h.ingredient_id = opt.ingredient_id
                   WHERE opt.recipe_id = ri.recipe_id AND (opt.id = ri.id OR opt.alternative_to = ri.id))""",
            (recipe_id,),
        )
    ]


def add(conn, ingredient_id, recipe_id=None, amount=None):
    return conn.execute(
        "INSERT OR IGNORE INTO shopping_list (ingredient_id, recipe_id, amount) VALUES (?, ?, ?)",
        (ingredient_id, recipe_id, amount),
    ).rowcount


def add_missing(conn, recipe_id):
    with transaction(conn):
        return sum(
            add(conn, ingredient_id, recipe_id, printed_amount(conn, recipe_id, ingredient_id))
            for ingredient_id in missing_for(conn, recipe_id)
        )


def summary(row):
    return f"{row['name']} · {row['amount']}" if row["amount"] else row["name"]


def to_push(conn):
    return conn.execute(
        f"""SELECT s.id, i.name, s.amount FROM shopping_list s JOIN ingredients i ON i.id = s.ingredient_id
            WHERE {OPEN} AND s.ha_uid IS NULL ORDER BY s.id"""
    ).fetchall()


def on_list(conn):
    return conn.execute(
        "SELECT id, ha_uid, done_at, stored_at, dropped_at FROM shopping_list WHERE ha_uid IS NOT NULL"
    ).fetchall()


def pushed(conn, row_id, uid):
    conn.execute("UPDATE shopping_list SET ha_uid = ? WHERE id = ?", (uid, row_id))


def bought(conn, row_id, done):
    if done:
        conn.execute(f"UPDATE shopping_list SET done_at = {NOW} WHERE id = ? AND done_at IS NULL", (row_id,))
        return
    conn.execute(
        """UPDATE shopping_list SET done_at = NULL
           WHERE id = ? AND done_at IS NOT NULL AND stored_at IS NULL AND dropped_at IS NULL AND NOT EXISTS (
              SELECT 1 FROM shopping_list o WHERE o.id != shopping_list.id AND o.ingredient_id = shopping_list.ingredient_id
                AND o.done_at IS NULL AND o.stored_at IS NULL AND o.dropped_at IS NULL)""",
        (row_id,),
    )


def dropped(conn, row_id):
    conn.execute(f"UPDATE shopping_list SET dropped_at = {NOW} WHERE id = ? AND dropped_at IS NULL", (row_id,))
