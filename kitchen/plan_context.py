import json

from . import cravings, plans, preferences, rerolls, shopping

HISTORY_DAYS = 90
RECENT_DAYS = 14
NUTRIENTS = ("energy_kcal", "fat_g", "sat_fat_g", "salt_g", "fibre_g", "protein_g", "carbs_g", "sugars_g")
GUIDE_PER_DINNER = {
    "energy_kcal": 800,
    "sat_fat_g": 10,
    "salt_g": 2,
    "fibre_g": 10,
    "source": "a third of the NHS daily guide for an adult man (2,500 kcal, 30 g saturates, 6 g salt, 30 g fibre); soft goals, never limits",
}


def _nutrition(conn):
    found = {}
    for row in conn.execute(
        f"""SELECT recipe_id, serves, {", ".join(NUTRIENTS)} FROM recipe_nutrition
            WHERE variant = 'standard' ORDER BY recipe_id, serves DESC"""
    ):
        found[row["recipe_id"]] = {k: row[k] for k in NUTRIENTS if row[k] is not None} | {"per_person_of": row["serves"]}
    return found


def _slots(conn):
    slots = {}
    for row in conn.execute(
        """SELECT ri.recipe_id, COALESCE(ri.alternative_to, ri.id) AS slot, i.id, i.name,
             EXISTS(SELECT 1 FROM on_hand h WHERE h.ingredient_id = i.id) AS have,
             EXISTS(SELECT 1 FROM short_life_foods f WHERE f.ingredient_id = i.id) AS short_life
           FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
           ORDER BY ri.recipe_id, slot, ri.alternative_to IS NOT NULL"""
    ):
        slots.setdefault(row["recipe_id"], {}).setdefault(row["slot"], []).append(row)
    return slots


def _history(conn):
    found = {}
    for row in conn.execute(
        f"""SELECT recipe_id,
              SUM(status = 'planned' AND source = 'plan' AND outcome IS NOT 'replaced') AS planned,
              SUM(status = 'eaten') AS eaten,
              SUM(outcome = 'skipped') AS skipped,
              SUM(outcome = 'swapped') AS swapped,
              CAST(julianday('now', 'localtime') - julianday(MAX(CASE WHEN status = 'eaten' THEN day END)) AS INTEGER) AS last_eaten_days_ago
            FROM meals WHERE day >= date('now', 'localtime', '-{HISTORY_DAYS} days') GROUP BY recipe_id"""
    ):
        found[row["recipe_id"]] = {k: row[k] for k in row.keys() if k != "recipe_id" and row[k]}
    for row in conn.execute(
        f"""SELECT recipe_id, COUNT(*) AS n FROM cravings
            WHERE flagged_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-{HISTORY_DAYS} days') GROUP BY recipe_id"""
    ):
        found.setdefault(row["recipe_id"], {})["times_craved"] = row["n"]
    return found


def _stock(conn):
    return [
        {k: row[k] for k in row.keys() if row[k] is not None}
        for row in conn.execute(
            """SELECT s.ingredient_id, i.name, s.place, s.qty, s.days_left, s.status = 'undated' AS undated,
                 s.opened_at IS NOT NULL AS opened,
                 EXISTS(SELECT 1 FROM short_life_foods f WHERE f.ingredient_id = s.ingredient_id) AS short_life
               FROM stock_status s JOIN ingredients i ON i.id = s.ingredient_id
               WHERE s.status != 'off' ORDER BY s.days_left IS NULL, s.days_left, i.name"""
        )
    ]


def _recent(conn, nutrition):
    rows = []
    for row in conn.execute(
        f"""SELECT m.day, m.recipe_id, r.name, m.status, m.outcome FROM meals m JOIN recipes r ON r.id = m.recipe_id
            WHERE m.day >= date('now', 'localtime', '-{RECENT_DAYS} days')
              AND (m.status = 'eaten' OR m.outcome IN ('skipped', 'eaten') OR (m.status = 'planned' AND m.outcome IS NULL))
            ORDER BY m.day, m.id"""
    ):
        what = "eaten" if row["status"] == "eaten" else f"planned, {row['outcome']}" if row["outcome"] else "planned"
        rows.append({"day": row["day"], "recipe_id": row["recipe_id"], "name": row["name"], "what": what,
                     "nutrition": nutrition.get(row["recipe_id"])})
    return rows


def build(conn, mode, days, today, taken, swap=None, shop=False):
    excluded = preferences.excluded_recipes(conn) | rerolls.for_week(conn, plans.week_start(days[0]))
    nutrition = _nutrition(conn)
    slots = _slots(conn)
    history = _history(conn)
    flagged = {c["recipe_id"]: c for c in cravings.open_list(conn)}
    ordered = shopping.on_order(conn)
    candidates = []
    for row in conn.execute("SELECT id, name, opinion FROM recipes ORDER BY name"):
        if row["id"] in excluded or row["opinion"] == "disliked":
            continue
        missing, coming = [], []
        for options in slots.get(row["id"], {}).values():
            if any(o["have"] for o in options):
                continue
            item = {"ingredient_id": options[0]["id"], "name": " or ".join(o["name"] for o in options),
                    **({"short_life": True} if any(o["short_life"] for o in options) else {})}
            (coming if any(o["id"] in ordered for o in options) else missing).append(item)
        if mode == "light" and not shop and missing:
            continue
        uses = sorted({o["name"] for options in slots.get(row["id"], {}).values() for o in options})
        craving = flagged.get(row["id"])
        candidates.append({
            "id": row["id"],
            "name": row["name"],
            **({"opinion": row["opinion"]} if row["opinion"] != "none" else {}),
            **({"craving_flagged_days_ago": craving["days_ago"]} if craving else {}),
            "uses": uses,
            **({"missing_now": missing} if missing else {}),
            **({"coming_in_the_order": coming} if coming else {}),
            **({"nutrition_per_person": nutrition[row["id"]]} if row["id"] in nutrition else {}),
            **({"history": history[row["id"]]} if row["id"] in history else {}),
        })
    context = {
        "today": f"{today:%A} {today.isoformat()}",
        "mode": f"{mode}, before the shopping" if shop else mode,
        "days_to_plan": [f"{d:%A} {d.isoformat()}" for d in days],
        "days_already_decided": taken,
        **({"swap": swap} if swap else {}),
        "guide_per_dinner": GUIDE_PER_DINNER,
        "preferences": preferences.listed(conn),
        "in_the_house": _stock(conn),
        "always_in": [r["name"] for r in conn.execute("SELECT name FROM ingredients WHERE always_in = 1")],
        "recent_meals": _recent(conn, nutrition),
        "recipes": candidates,
    }
    return json.dumps(context, ensure_ascii=False, separators=(",", ":"))
