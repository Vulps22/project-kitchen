from . import carousel, recipes
from .db import today as local_today, transaction
from .errors import NotFound

RECENT_DAYS = 7
PLAN_DAYS = 7


def today(conn):
    date = local_today(conn)
    row = conn.execute(
        "SELECT recipe_id FROM meals WHERE day = ? AND status = 'eaten' ORDER BY id DESC LIMIT 1", (date,)
    ).fetchone()
    return {"date": date, "eaten": recipes.detail(conn, row[0]) if row else None}


def _ids(conn, sql, day):
    return {row[0] for row in conn.execute(sql, (day,))}


def _planned(conn, day):
    return {
        row[0]: row[1]
        for row in conn.execute(
            f"""SELECT recipe_id, MIN(day) FROM meals
                WHERE status = 'planned' AND day >= ?1 AND day < date(?1, '+{PLAN_DAYS} days')
                GROUP BY recipe_id""",
            (day,),
        )
    }


def cards(conn):
    day = local_today(conn)
    ranked = carousel.build(
        today=day,
        recipes=recipes.summaries(conn),
        expiring=recipes.expiring_by_recipe(conn, carousel.RESCUE_DAYS),
        planned=_planned(conn, day),
        hidden_today=_ids(conn, "SELECT recipe_id FROM meals WHERE day = ? AND status IN ('skipped', 'eaten')", day),
        eaten_recently=_ids(
            conn, f"SELECT recipe_id FROM meals WHERE status = 'eaten' AND day >= date(?, '-{RECENT_DAYS} days')", day
        ),
    )
    return [
        {**recipes.detail(conn, r.recipe["id"]), "reason": r.reason, "saves": r.saves, "planned_day": r.planned_day}
        for r in ranked
    ]


def _ensure_recipe(conn, recipe_id):
    if conn.execute("SELECT 1 FROM recipes WHERE id = ?", (recipe_id,)).fetchone() is None:
        raise NotFound("no such recipe")


def eaten(conn, recipe_id):
    _ensure_recipe(conn, recipe_id)
    with transaction(conn):
        day = local_today(conn)
        conn.execute(
            """UPDATE meals SET status = 'skipped', updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
               WHERE day = ? AND status = 'planned' AND recipe_id != ?""",
            (day, recipe_id),
        )
        updated = conn.execute(
            """UPDATE meals SET status = 'eaten', updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
               WHERE day = ? AND status = 'planned' AND recipe_id = ?""",
            (day, recipe_id),
        ).rowcount
        if updated == 0:
            conn.execute(
                "INSERT INTO meals (day, recipe_id, status, source) VALUES (?, ?, 'eaten', 'suggested')",
                (day, recipe_id),
            )


def choose(conn, recipe_id):
    _ensure_recipe(conn, recipe_id)
    with transaction(conn):
        day = local_today(conn)
        conn.execute(
            """UPDATE meals SET status = 'skipped', updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
               WHERE day = ? AND status = 'planned'""",
            (day,),
        )
        conn.execute(
            "INSERT INTO meals (day, recipe_id, status, source) VALUES (?, ?, 'planned', 'picked')", (day, recipe_id)
        )
