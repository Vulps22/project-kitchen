from .errors import NotFound

COLUMNS = "id, place, section, item, ingredient_id, qty, expires, date_label, notes, status, days_left, opened_at"


def list_all(conn):
    rows = conn.execute(f"SELECT {COLUMNS} FROM stock_status ORDER BY expires IS NULL, expires, item")
    return [dict(row) for row in rows]


def for_ingredients(conn, ingredient_ids):
    if not ingredient_ids:
        return []
    marks = ", ".join("?" * len(ingredient_ids))
    found = {}
    for row in conn.execute(
        f"""SELECT {", ".join(f"s.{c}" for c in COLUMNS.split(", "))}, c.ingredient_id AS counts_for
            FROM stock_status s JOIN counts_for c ON c.stocked_id = s.ingredient_id
            WHERE c.ingredient_id IN ({marks})
            ORDER BY s.expires IS NULL, s.expires, s.item""",
        ingredient_ids,
    ):
        item = found.setdefault(row["id"], {k: row[k] for k in row.keys() if k != "counts_for"} | {"counts_for": []})
        item["counts_for"].append(row["counts_for"])
    return list(found.values())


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
