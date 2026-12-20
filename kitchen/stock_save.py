import re

from . import checks, ingredients, photos
from .db import transaction
from .errors import BadRequest

PLACES = ("fridge", "cupboard")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _amount(value):
    return f"{value:g}"


def qty_text(row):
    count, size, unit = row["count"], row["size"], row["unit"] or ""
    if size is None:
        return _amount(count) if count is not None else None
    each = f"{_amount(size)}{unit}"
    return each if count in (None, 1) else f"{_amount(count)} x {each}"


def clean(row, where):
    if not isinstance(row, dict):
        raise BadRequest(f"{where} is malformed")
    expires = checks.text(row.get("expires"), f"{where} use by")
    if expires is not None and not DATE.match(expires):
        raise BadRequest(f"{where} use by must be a date")
    if row.get("place") not in PLACES:
        raise BadRequest(f"{where} needs fridge or cupboard")
    return {
        "ingredient": checks.ingredient_ref(row.get("ingredient"), where),
        "count": checks.number(row.get("count"), f"{where} quantity"),
        "size": checks.number(row.get("size"), f"{where} size"),
        "unit": checks.text(row.get("unit"), f"{where} unit"),
        "expires": expires,
        "date_label": checks.text(row.get("date_label"), f"{where} date label"),
        "place": row["place"],
        "notes": checks.text(row.get("notes"), f"{where} note"),
        "heard_as": checks.text(row.get("heard_as"), f"{where} heard name"),
    }


def save(conn, rows, images, image_of):
    checked = [(clean(row, f"row {n + 1}"), image_of(row)) for n, row in enumerate(rows)]
    if not checked:
        raise BadRequest("nothing to add")
    made = {}
    with transaction(conn):
        for row, image in checked:
            ingredient_id = ingredients.resolve(conn, row["ingredient"], made)
            if row["heard_as"]:
                ingredients.learn_name(conn, row["heard_as"], ingredient_id)
            name = conn.execute("SELECT name FROM ingredients WHERE id = ?", (ingredient_id,)).fetchone()["name"]
            conn.execute(
                """INSERT INTO stock (place, item, ingredient_id, qty, count, size, unit, expires, date_label, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (row["place"], ingredients.capitalised(name), ingredient_id, qty_text(row), row["count"], row["size"],
                 row["unit"], row["expires"], row["date_label"], row["notes"]),
            )
            if image is not None:
                photos.point(conn, images, "ingredient", ingredient_id, photos.keep(image, images, "ingredient", ingredient_id))
    return len(checked)
