from .ingredients import capitalised

ENTRY = ("ingredient_id", "name", "place", "expires")


def expired(conn):
    warnings = []
    for row in conn.execute(
        """SELECT s.id, COALESCE(i.name, s.item) AS name, s.ingredient_id, i.image, s.place, s.expires, s.date_label, s.days_left
           FROM stock_status s LEFT JOIN ingredients i ON i.id = s.ingredient_id
           WHERE s.status = 'off'
           ORDER BY s.expires IS NULL, s.expires, lower(COALESCE(i.name, s.item)), s.place, s.id"""
    ):
        row = {**dict(row), "name": capitalised(row["name"])}
        same = next((w for w in warnings if all(w[k] == row[k] for k in ENTRY)), None)
        if same:
            same["stock_ids"].append(row["id"])
        else:
            warnings.append(
                {
                    "name": row["name"],
                    "ingredient_id": row["ingredient_id"],
                    "image": row["image"],
                    "place": row["place"],
                    "expires": row["expires"],
                    "date_label": row["date_label"],
                    "days_left": row["days_left"],
                    "stock_ids": [row["id"]],
                }
            )
    return warnings
