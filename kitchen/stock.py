from .errors import NotFound

COLUMNS = "id, place, section, item, ingredient_id, qty, expires, date_label, notes, status, days_left, opened_at"


def list_all(conn):
    rows = conn.execute(f"SELECT {COLUMNS} FROM stock_status ORDER BY expires IS NULL, expires, item")
    return [dict(row) for row in rows]


def for_ingredients(conn, ingredient_ids):
    if not ingredient_ids:
        return []
    marks = ", ".join("?" * len(ingredient_ids))
    rows = conn.execute(
        f"SELECT {COLUMNS} FROM stock_status WHERE ingredient_id IN ({marks}) ORDER BY expires IS NULL, expires, item",
        ingredient_ids,
    )
    return [dict(row) for row in rows]


def remove(conn, stock_id):
    if conn.execute("DELETE FROM stock WHERE id = ?", (stock_id,)).rowcount == 0:
        raise NotFound("no such stock item")


def mark_opened(conn, stock_id):
    changed = conn.execute(
        "UPDATE stock SET opened_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ? AND opened_at IS NULL",
        (stock_id,),
    ).rowcount
    if changed == 0 and conn.execute("SELECT 1 FROM stock WHERE id = ?", (stock_id,)).fetchone() is None:
        raise NotFound("not found")
