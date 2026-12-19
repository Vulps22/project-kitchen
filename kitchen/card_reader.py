import asyncio
import json
from pathlib import Path

PROMPT = Path(__file__).with_name("card_prompt.md")
LINE_LIMIT = 64 * 1024 * 1024
NUMBER = {"type": ["number", "null"]}
TEXT = {"type": ["string", "null"]}
POSITION = {"type": ["integer", "null"], "minimum": 0}
NUTRIENTS = ("serving_g", "energy_kj", "energy_kcal", "fat_g", "sat_fat_g", "carbs_g", "sugars_g", "fibre_g", "protein_g", "salt_g")


def _object(properties):
    return {"type": "object", "additionalProperties": False, "required": list(properties), "properties": properties}


SCHEMA = _object(
    {
        "existing_recipe_id": {"type": ["integer", "null"]},
        "recipe": _object({"name": {"type": "string"}, "source": {"type": "string"}, "card_code": TEXT, "notes": TEXT}),
        "ingredients": {
            "type": "array",
            "items": _object(
                {
                    "ingredient": {
                        "anyOf": [
                            _object({"id": {"type": "integer"}}),
                            _object({"new": {"type": "string"}}),
                        ]
                    },
                    "alternative_to": POSITION,
                    "pantry": {"type": "boolean"},
                    "notes": TEXT,
                    "amounts": {
                        "type": "array",
                        "items": _object(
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
            "items": _object(
                {"variant": {"type": "string"}, "serves": {"type": "integer", "minimum": 1}, "swap": POSITION}
                | {name: NUMBER for name in NUTRIENTS}
                | {"notes": TEXT}
            ),
        },
        "image": {"enum": ["found", "none"]},
        "unsure": {"type": "array", "items": _object({"where": {"type": "string"}, "why": {"type": "string"}})},
    }
)


class ReadFailed(Exception):
    pass


def _step(block):
    name, given = block["name"], block.get("input", {})
    if name == "Read":
        return f"Looking at {Path(given.get('file_path', '')).name}"
    if name == "StructuredOutput":
        return "Writing up the recipe"
    return given.get("description") or name


def _progress(event):
    if event.get("type") != "assistant":
        return
    for block in event["message"].get("content", []):
        if block.get("type") == "text" and block["text"].strip():
            yield {"kind": "say", "text": block["text"].strip()}
        elif block.get("type") == "tool_use":
            yield {"kind": "step", "text": _step(block)}


async def read(folder, images, db, image_out, on_progress=lambda line: None, timeout=900):
    folder = Path(folder).resolve()
    prompt = PROMPT.read_text()
    for key, value in {"images": ", ".join(images), "db": Path(db).resolve(), "image_out": Path(image_out).resolve()}.items():
        prompt = prompt.replace("{" + key + "}", str(value))
    proc = await asyncio.create_subprocess_exec(
        "claude", "-p", prompt,
        "--output-format", "stream-json", "--verbose",
        "--json-schema", json.dumps(SCHEMA),
        "--allowedTools", "Read", "Bash",
        "--add-dir", str(Path(image_out).resolve().parent),
        cwd=folder, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        limit=LINE_LIMIT,
    )

    async def events():
        reply = None
        async for line in proc.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            for found in _progress(event):
                on_progress(found)
            if event.get("type") == "result":
                reply = event
        return reply

    try:
        reply, stderr, _ = await asyncio.wait_for(asyncio.gather(events(), proc.stderr.read(), proc.wait()), timeout)
    except BaseException:
        proc.kill()
        await proc.wait()
        raise
    if reply is None:
        raise ReadFailed(stderr.decode().strip() or f"exit {proc.returncode}")
    if reply.get("is_error") or "structured_output" not in reply:
        raise ReadFailed(reply.get("result") or "no structured output")
    return reply["structured_output"], reply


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
