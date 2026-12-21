import datetime as dt

from . import cravings, recipes

WEEK = dt.timedelta(days=7)
DAY = dt.timedelta(days=1)


def parse(day):
    return dt.date.fromisoformat(day)


def week_start(day):
    return day - dt.timedelta(days=(day.weekday() + 1) % 7)


def upcoming(day):
    return day + dt.timedelta(days=(6 - day.weekday()) % 7)


def week_days(start):
    return [start + dt.timedelta(days=n) for n in range(7)]


def full_plan(conn, start):
    return conn.execute(
        "SELECT id, created_at FROM plans WHERE week_start = ? AND mode = 'full' ORDER BY id DESC LIMIT 1",
        (start.isoformat(),),
    ).fetchone()


def shopping_started(conn, start):
    return conn.execute(
        """SELECT EXISTS(SELECT 1 FROM shopping_list s JOIN plans p ON p.id = s.plan_id
                         WHERE p.week_start = ? AND s.done_at IS NOT NULL AND (s.stored_at IS NULL OR s.done_at < s.stored_at))""",
        (start.isoformat(),),
    ).fetchone()[0] == 1


def order_open(conn, start, today):
    return today <= start and not shopping_started(conn, start)


def locked(conn, start, today):
    return full_plan(conn, start) is not None and today >= start - DAY


def target_week(conn, today):
    start = upcoming(today)
    return start + WEEK if locked(conn, start, today) else start


def _day_states(conn, first):
    days = {}
    for row in conn.execute(
        """SELECT id, day, recipe_id, status, outcome, source, notes FROM meals
           WHERE day >= ? AND NOT (status = 'planned' AND COALESCE(outcome, '') IN ('replaced', 'swapped', 'eaten'))
           ORDER BY day, status = 'eaten', id""",
        (first,),
    ):
        state = "eaten" if row["status"] == "eaten" else "skipped" if row["outcome"] == "skipped" else "planned"
        current = days.get(row["day"])
        if current is None or state == "eaten" or current["state"] == "skipped":
            days[row["day"]] = {
                "day": row["day"],
                "meal_id": row["id"] if state == "planned" else None,
                "recipe_id": row["recipe_id"],
                "state": state,
                "source": row["source"],
                "why": row["notes"] if state == "planned" else None,
            }
    return [days[d] for d in sorted(days)]


def _order(conn, first_week):
    return [
        {
            "id": row["id"],
            "ingredient_id": row["ingredient_id"],
            "name": row["name"],
            "image": row["image"],
            "amount": row["amount"],
            "week_start": row["week_start"],
            "state": "stored" if row["stored_at"] else "dropped" if row["dropped_at"] else "bought" if row["done_at"] else "open",
        }
        for row in conn.execute(
            """SELECT s.id, s.ingredient_id, i.name, i.image, s.amount, s.done_at, s.stored_at, s.dropped_at, p.week_start
               FROM shopping_list s JOIN plans p ON p.id = s.plan_id JOIN ingredients i ON i.id = s.ingredient_id
               WHERE p.week_start >= ? AND p.id IN (SELECT MAX(id) FROM plans WHERE ordered = 1 GROUP BY week_start)
               ORDER BY p.week_start, i.name""",
            (first_week,),
        )
    ]


def view(conn, today):
    first = today - DAY
    summaries = {r["id"]: r for r in recipes.summaries(conn)}
    flagged = {c["recipe_id"] for c in cravings.open_list(conn)}
    days = [
        {**d, "recipe": summaries.get(d["recipe_id"]), "craving": d["recipe_id"] in flagged}
        for d in _day_states(conn, first.isoformat())
    ]
    target = target_week(conn, today)
    summaries = {
        row["week_start"]: row["notes"]
        for row in conn.execute(
            """SELECT week_start, notes FROM plans WHERE mode = 'full' AND week_start >= ?
               AND id IN (SELECT MAX(id) FROM plans WHERE mode = 'full' GROUP BY week_start)""",
            (week_start(first).isoformat(),),
        )
    }
    return {
        "summaries": summaries,
        "today": today.isoformat(),
        "days": days,
        "order": _order(conn, week_start(first).isoformat()),
        "target_week": target.isoformat(),
        "target_planned": full_plan(conn, target) is not None,
    }
