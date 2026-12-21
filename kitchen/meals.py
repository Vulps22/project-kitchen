from . import carousel, preferences, recipes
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
                WHERE status = 'planned' AND outcome IS NULL AND day >= ?1 AND day < date(?1, '+{PLAN_DAYS} days')
                GROUP BY recipe_id""",
            (day,),
        )
    }


def cards(conn):
    day = local_today(conn)
    ranked = carousel.build(
        today=day,
        recipes=[r for r in recipes.summaries(conn) if r["id"] not in preferences.excluded_recipes(conn)],
        expiring=recipes.expiring_by_recipe(conn, carousel.RESCUE_DAYS),
        planned=_planned(conn, day),
        hidden_today=_ids(
            conn,
            """SELECT recipe_id FROM meals WHERE day = ?1 AND (status = 'eaten' OR outcome IN ('skipped', 'swapped'))
               EXCEPT SELECT recipe_id FROM meals WHERE day = ?1 AND status = 'planned' AND outcome IS NULL""",
            day,
        ),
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


def open_planned(conn, day):
    return conn.execute(
        "SELECT id, recipe_id, source, plan_id FROM meals WHERE day = ? AND status = 'planned' AND outcome IS NULL", (day,)
    ).fetchone()


def close(conn, meal_id, outcome):
    conn.execute(
        """UPDATE meals SET outcome = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
           WHERE id = ? AND status = 'planned' AND outcome IS NULL""",
        (outcome, meal_id),
    )


def eaten(conn, recipe_id):
    _ensure_recipe(conn, recipe_id)
    with transaction(conn):
        day = local_today(conn)
        planned = open_planned(conn, day)
        matched = planned is not None and planned["recipe_id"] == recipe_id
        if planned is not None:
            close(conn, planned["id"], "eaten" if matched else "skipped")
        conn.execute(
            "INSERT INTO meals (day, recipe_id, status, source) VALUES (?, ?, 'eaten', ?)",
            (day, recipe_id, planned["source"] if matched else "suggested"),
        )
    return planned is not None and not matched and planned["plan_id"] is not None


def choose(conn, recipe_id):
    _ensure_recipe(conn, recipe_id)
    with transaction(conn):
        day = local_today(conn)
        planned = open_planned(conn, day)
        if planned is not None and planned["recipe_id"] == recipe_id:
            return False
        if planned is not None:
            close(conn, planned["id"], "swapped")
        conn.execute(
            "INSERT INTO meals (day, recipe_id, status, source) VALUES (?, ?, 'planned', 'picked')", (day, recipe_id)
        )
    return planned is not None and planned["plan_id"] is not None


def open_meal(conn, meal_id):
    row = conn.execute(
        """SELECT m.id, m.day, m.recipe_id, r.name FROM meals m JOIN recipes r ON r.id = m.recipe_id
           WHERE m.id = ? AND m.status = 'planned' AND m.outcome IS NULL""",
        (meal_id,),
    ).fetchone()
    if row is None:
        raise NotFound("no open planned meal with that id")
    return row


def pick(conn, meal_id, recipe_id):
    _ensure_recipe(conn, recipe_id)
    with transaction(conn):
        row = open_meal(conn, meal_id)
        if row["recipe_id"] == recipe_id:
            return None
        close(conn, meal_id, "swapped")
        conn.execute(
            "INSERT INTO meals (day, recipe_id, status, source) VALUES (?, ?, 'planned', 'picked')", (row["day"], recipe_id)
        )
    return row["day"]


def skip(conn, meal_id):
    row = open_meal(conn, meal_id)
    close(conn, meal_id, "skipped")
    return row["day"]
