from . import plans


def add(conn, day, recipe_id):
    conn.execute(
        "INSERT INTO rerolls (week_start, day, recipe_id) VALUES (?, ?, ?)",
        (plans.week_start(plans.parse(day)).isoformat(), day, recipe_id),
    )


def for_week(conn, week_start):
    return {row[0] for row in conn.execute("SELECT recipe_id FROM rerolls WHERE week_start = ?", (week_start.isoformat(),))}
