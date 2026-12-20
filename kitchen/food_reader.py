import datetime
from pathlib import Path

from .claude_job import NUMBER, TEXT, fill, run, schema_object

PROMPT = Path(__file__).with_name("food_prompt.md")
FIELDS = ("ingredient", "count", "size", "unit", "expires", "date_label", "place", "notes")

SCHEMA = schema_object(
    {
        "rows": {
            "type": "array",
            "items": schema_object(
                {
                    "ingredient": {
                        "anyOf": [schema_object({"id": {"type": "integer"}}), schema_object({"new": {"type": "string"}})]
                    },
                    "count": NUMBER,
                    "size": NUMBER,
                    "unit": TEXT,
                    "expires": {"type": ["string", "null"], "pattern": r"^\d{4}-\d{2}-\d{2}$"},
                    "date_label": TEXT,
                    "place": {"enum": ["fridge", "cupboard"]},
                    "notes": TEXT,
                }
            ),
        },
        "unsure": {
            "type": "array",
            "items": schema_object(
                {"row": {"type": ["integer", "null"]}, "field": {"enum": [*FIELDS, None]}, "why": {"type": "string"}}
            ),
        },
    }
)


async def read(said, folder, db, timeout=300):
    today = datetime.date.today()
    prompt = fill(PROMPT, {"said": said.replace('"', "'"), "today": f"{today:%A} {today.isoformat()}", "db": Path(db).resolve()})
    answer, _ = await run(prompt, SCHEMA, folder, timeout=timeout)
    return answer
