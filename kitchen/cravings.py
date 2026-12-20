from .db import transaction
from .errors import NotFound

KEEP_DAYS = 14
NOW = "strftime('%Y-%m-%dT%H:%M:%SZ', 'now')"


def tidy(conn):
    conn.execute(
        f"""UPDATE cravings SET cleared_at = strftime('%Y-%m-%dT%H:%M:%SZ', flagged_at, '+{KEEP_DAYS} days'), cleared_by = 'expired'
            WHERE cleared_at IS NULL AND flagged_at < strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-{KEEP_DAYS} days')"""
    )


def is_open(conn, recipe_id):
    tidy(conn)
    return conn.execute("SELECT 1 FROM cravings WHERE recipe_id = ? AND cleared_at IS NULL", (recipe_id,)).fetchone() is not None


def open_list(conn):
    tidy(conn)
    return [
        dict(row)
        for row in conn.execute(
            """SELECT recipe_id, flagged_at, planned_day,
                 CAST(julianday('now') - julianday(flagged_at) AS INTEGER) AS days_ago
               FROM cravings WHERE cleared_at IS NULL ORDER BY flagged_at"""
        )
    ]


def flag(conn, recipe_id, on):
    if conn.execute("SELECT 1 FROM recipes WHERE id = ?", (recipe_id,)).fetchone() is None:
        raise NotFound("no such recipe")
    with transaction(conn):
        tidy(conn)
        if on:
            conn.execute("INSERT OR IGNORE INTO cravings (recipe_id) VALUES (?)", (recipe_id,))
        else:
            conn.execute(
                f"UPDATE cravings SET cleared_at = {NOW}, cleared_by = 'unflagged' WHERE recipe_id = ? AND cleared_at IS NULL",
                (recipe_id,),
            )


def planned(conn, recipe_id, day):
    conn.execute("UPDATE cravings SET planned_day = ? WHERE recipe_id = ? AND cleared_at IS NULL", (day, recipe_id))
