from dataclasses import dataclass, field

MAX_CARDS = 10
RESCUE_DAYS = 2
REASONS = ("rescue", "tonight", "this_week", "liked", "liked_mostly", "ready", "mostly")
NEVER = float("inf")


@dataclass
class Ranked:
    recipe: dict
    reason: str
    saves: list = field(default_factory=list)
    planned_day: str | None = None


def reason(recipe, saves, planned_day, today):
    missing = recipe["needed"] - recipe["have"]
    liked = recipe["opinion"] == "liked"
    if planned_day is None and recipe["opinion"] == "disliked":
        return None
    if saves and missing <= 1:
        return "rescue"
    if planned_day is not None:
        return "tonight" if planned_day == today else "this_week"
    if missing == 0:
        return "liked" if liked else "ready"
    if missing == 1:
        return "liked_mostly" if liked else "mostly"
    return None


def sort(cards, eaten_recently):
    def key(card):
        planned = card.reason in ("tonight", "this_week")
        if card.reason == "rescue":
            urgency = card.saves[0]["days_left"] if card.saves else None
        elif planned:
            urgency = None
        else:
            urgency = card.recipe["soonest_days_left"]
        return (
            REASONS.index(card.reason),
            not planned and card.recipe["id"] in eaten_recently,
            NEVER if urgency is None else urgency,
            card.planned_day is None,
            card.planned_day or "",
            card.recipe["needed"] - card.recipe["have"],
            card.recipe["opinion"] != "liked",
            card.recipe["name"],
        )

    cards.sort(key=key)


def one_rescue_per_item(cards, today):
    covered = set()
    for card in cards:
        if card.reason != "rescue":
            continue
        if all(e["item"] in covered for e in card.saves):
            fallback = reason(card.recipe, False, card.planned_day, today)
            if fallback is not None:
                card.reason = fallback
        covered.update(e["item"] for e in card.saves)


def build(today, recipes, expiring, planned, hidden_today, eaten_recently):
    cards = []
    for recipe in recipes:
        if recipe["id"] in hidden_today:
            continue
        saves = expiring.get(recipe["id"], [])
        planned_day = planned.get(recipe["id"])
        why = reason(recipe, bool(saves), planned_day, today)
        if why is not None:
            cards.append(Ranked(recipe, why, saves, planned_day))
    sort(cards, eaten_recently)
    one_rescue_per_item(cards, today)
    sort(cards, eaten_recently)
    return cards[:MAX_CARDS]
