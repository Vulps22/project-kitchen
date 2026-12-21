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


def add(conn, ingredient_id, recipe_id=None, amount=None, plan_id=None, notes=None):
    added = conn.execute(
        "INSERT OR IGNORE INTO shopping_list (ingredient_id, recipe_id, amount, plan_id, notes) VALUES (?, ?, ?, ?, ?)",
        (ingredient_id, recipe_id, amount, plan_id, notes),
    ).rowcount
    if not added and plan_id is not None:
        conn.execute(
            f"UPDATE shopping_list SET plan_id = ? WHERE ingredient_id = ? AND plan_id IS NULL AND {OPEN}",
            (plan_id, ingredient_id),
        )
    return added


def reorder(conn, old_plans, plan_id, wants):
    marks = ", ".join("?" * len(old_plans))
    for row in conn.execute(
        f"SELECT id, ingredient_id, amount FROM shopping_list WHERE plan_id IN ({marks}) AND {OPEN}", tuple(old_plans)
    ).fetchall():
        want = wants.get(row["ingredient_id"])
        if want and want[1] == row["amount"]:
            conn.execute(
                "UPDATE shopping_list SET plan_id = ?, recipe_id = ?, notes = ? WHERE id = ?",
                (plan_id, want[0], want[2], row["id"]),
            )
        else:
            dropped(conn, row["id"])
    for ingredient_id, (recipe_id, amount, notes) in wants.items():
        add(conn, ingredient_id, recipe_id, amount, plan_id, notes)


def add_missing(conn, recipe_id):
    with transaction(conn):
        return sum(
            add(conn, ingredient_id, recipe_id, printed_amount(conn, recipe_id, ingredient_id))
            for ingredient_id in missing_for(conn, recipe_id)
        )


def on_order(conn):
    return {
        row[0]
        for row in conn.execute(
            "SELECT ingredient_id FROM shopping_list WHERE stored_at IS NULL AND dropped_at IS NULL"
        )
    }


def summary(row):
    return f"{row['name']} · {row['amount']}" if row["amount"] else row["name"]


def to_push(conn):
    return conn.execute(
        f"""SELECT s.id, i.name, s.amount FROM shopping_list s JOIN ingredients i ON i.id = s.ingredient_id
            LEFT JOIN plans p ON p.id = s.plan_id
            WHERE {OPEN} AND s.ha_uid IS NULL
              AND (p.week_start IS NULL OR p.week_start <= date('now', 'localtime', '+1 day'))
            ORDER BY s.id"""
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
