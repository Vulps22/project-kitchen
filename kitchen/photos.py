import asyncio
import hashlib
import logging
import re
import subprocess
from pathlib import Path

LONGEST = 800
VERSIONED = re.compile(r"^(ingredient|recipe)-\d+-[0-9a-f]{10}\.jpg$")
OWNERS = {"ingredient": "ingredients", "recipe": "recipes"}


def shrink(src, dest):
    subprocess.run(
        ["magick", str(src), "-auto-orient", "-resize", f"{LONGEST}x{LONGEST}>", "-strip", "-quality", "82", f"jpg:{dest}"],
        check=True, capture_output=True,
    )


def keep(src, images, kind, owner_id):
    data = Path(src).read_bytes()
    name = f"{kind}-{owner_id}-{hashlib.sha1(data).hexdigest()[:10]}.jpg"
    images.mkdir(parents=True, exist_ok=True)
    (images / name).write_bytes(data)
    return name


def point(conn, images, kind, owner_id, name):
    table = OWNERS[kind]
    old = conn.execute(f"SELECT image FROM {table} WHERE id = ?", (owner_id,)).fetchone()["image"]
    conn.execute(f"UPDATE {table} SET image = ? WHERE id = ?", (name, owner_id))
    if old and old != name:
        (images / old).unlink(missing_ok=True)


def cacheable(name):
    return bool(VERSIONED.match(name))


def _convert(path, kind, owner_id):
    small = path.with_name(f".{path.name}.small.jpg")
    try:
        shrink(path, small)
        return keep(small, path.parent, kind, owner_id)
    finally:
        small.unlink(missing_ok=True)


async def tidy(conn, images):
    loop = asyncio.get_running_loop()
    for kind, table in OWNERS.items():
        for row in conn.execute(f"SELECT id, image FROM {table} WHERE image IS NOT NULL").fetchall():
            path = images / row["image"]
            if cacheable(row["image"]) or not path.is_file():
                continue
            try:
                name = await loop.run_in_executor(None, _convert, path, kind, row["id"])
            except (OSError, subprocess.CalledProcessError):
                logging.exception("could not shrink %s", path.name)
                continue
            point(conn, images, kind, row["id"], name)
