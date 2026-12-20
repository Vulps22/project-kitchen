from .errors import BadRequest


def text(value, where, required=False):
    if value is None or isinstance(value, str) and not value.strip():
        if required:
            raise BadRequest(f"{where} is empty")
        return None
    if not isinstance(value, str):
        raise BadRequest(f"{where} must be text")
    return value.strip()


def number(value, where, zero=False):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value == 0 and not zero:
        raise BadRequest(f"{where} must be a number {'of 0 or more' if zero else 'above 0'}")
    return value


def ingredient_ref(ref, where):
    if not isinstance(ref, dict):
        raise BadRequest(f"{where} is malformed")
    if "id" in ref:
        if isinstance(ref["id"], bool) or not isinstance(ref["id"], int):
            raise BadRequest(f"{where} has a bad id")
        return {"id": ref["id"]}
    return {"new": text(ref.get("new"), f"{where} name", required=True).lower()}
