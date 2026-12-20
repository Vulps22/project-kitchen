import asyncio
import json
from pathlib import Path

from .claude_job import NUMBER, TEXT, fill, run, schema_object

PROMPT = Path(__file__).with_name("card_prompt.md")
POSITION = {"type": ["integer", "null"], "minimum": 0}
NUTRIENTS = ("serving_g", "energy_kj", "energy_kcal", "fat_g", "sat_fat_g", "carbs_g", "sugars_g", "fibre_g", "protein_g", "salt_g")


SCHEMA = schema_object(
    {
        "existing_recipe_id": {"type": ["integer", "null"]},
        "recipe": schema_object({"name": {"type": "string"}, "source": {"type": "string"}, "card_code": TEXT, "notes": TEXT}),
        "ingredients": {
            "type": "array",
            "items": schema_object(
                {
                    "ingredient": {
                        "anyOf": [
                            schema_object({"id": {"type": "integer"}}),
                            schema_object({"new": {"type": "string"}}),
                        ]
                    },
                    "alternative_to": POSITION,
                    "pantry": {"type": "boolean"},
                    "notes": TEXT,
                    "amounts": {
                        "type": "array",
                        "items": schema_object(
                            {
                                "serves": {"type": "integer", "minimum": 1},
                                "printed": {"type": "string"},
                                "count": NUMBER,
                                "size": NUMBER,
                                "unit": TEXT,
                                "notes": TEXT,
                            }
                        ),
                    },
                }
            ),
        },
        "nutrition": {
            "type": "array",
            "items": schema_object(
                {"variant": {"type": "string"}, "serves": {"type": "integer", "minimum": 1}, "swap": POSITION}
                | {name: NUMBER for name in NUTRIENTS}
                | {"notes": TEXT}
            ),
        },
        "image": {"enum": ["found", "none"]},
        "unsure": {"type": "array", "items": schema_object({"where": {"type": "string"}, "why": {"type": "string"}})},
    }
)


async def read(folder, images, db, image_out, on_progress=lambda line: None, timeout=900):
    prompt = fill(PROMPT, {"images": ", ".join(images), "db": Path(db).resolve(), "image_out": Path(image_out).resolve()})
    return await run(prompt, SCHEMA, folder, [Path(image_out).parent], on_progress, timeout, "Writing up the recipe")


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Read one recipe from images in a folder")
    parser.add_argument("folder")
    parser.add_argument("--db", required=True)
    parser.add_argument("--image-out", required=True)
    parser.add_argument("--save", required=True)
    args = parser.parse_args()
    names = sorted(p.name for p in Path(args.folder).iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
    data, reply = asyncio.run(read(args.folder, names, args.db, args.image_out, lambda line: print(line["text"], file=sys.stderr)))
    Path(args.save).write_text(json.dumps({"data": data, "meta": {k: v for k, v in reply.items() if k != "structured_output"}}, indent=1))
    print(json.dumps(data, indent=1))
