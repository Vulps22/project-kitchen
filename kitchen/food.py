import asyncio
import itertools
import logging
import shutil
from pathlib import Path

from aiohttp import WSMsgType

from . import food_reader, ingredients, photos, speech, stock_save
from .errors import BadRequest, NotFound
from .scans import IMAGE_TYPES

JOBS_AT_ONCE = 2
REPLACE = "replace:"
EDITABLE = ("count", "size", "unit", "expires", "date_label", "place", "notes")


class FoodList:
    def __init__(self, folder, db_path, model_dir, notify):
        self.folder = Path(folder)
        self.db_path = db_path
        self.model_dir = model_dir
        self.notify = notify
        self.lines = []
        self.ids = itertools.count(1)
        self.jobs = asyncio.Semaphore(JOBS_AT_ONCE)
        self.listener = None
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder.mkdir(parents=True)

    def _line(self, line_id):
        for line in self.lines:
            if line["id"] == line_id:
                return line
        raise NotFound("no such line")

    def _row(self, row_id):
        for line in self.lines:
            for row in line["rows"]:
                if row["id"] == row_id:
                    return line, row
        raise NotFound("no such row")

    def state(self, conn):
        ids = {row["ingredient"]["id"] for line in self.lines for row in line["rows"] if "id" in row["ingredient"]}
        known = {
            r["id"]: r
            for r in conn.execute(
                f"SELECT id, name, image FROM ingredients WHERE id IN ({', '.join('?' * len(ids))})", tuple(ids)
            )
        } if ids else {}

        def show(row):
            ref = row["ingredient"]
            stored = known.get(ref.get("id"))
            if row["image"]:
                image = f"api/food/rows/{row['id']}/image?v={row['image_version']}"
            elif stored and stored["image"]:
                image = f"api/images/{stored['image']}"
            else:
                image = None
            return {
                "id": row["id"],
                "name": stored["name"] if stored else ref.get("new", ""),
                "new": stored is None,
                "image": image,
                "unsure": row["unsure"],
                **{key: row[key] for key in EDITABLE},
            }

        return {
            "listening": self.listener is not None,
            "lines": [
                {"id": line["id"], "said": line["said"], "status": line["status"], "error": line["error"],
                 "rows": [show(row) for row in line["rows"]]}
                for line in self.lines
            ],
        }

    def add_line(self, said):
        line = {"id": next(self.ids), "said": said, "status": "reading", "error": None, "rows": []}
        line["task"] = asyncio.create_task(self._read(line))
        self.lines.append(line)
        self.notify()

    async def _read(self, line):
        try:
            async with self.jobs:
                answer = await food_reader.read(line["said"], self.folder, self.db_path)
            rows = []
            for n, found in enumerate(answer["rows"]):
                doubts = [u for u in answer["unsure"] if u["row"] == n]
                rows.append({
                    "id": next(self.ids),
                    "ingredient": found["ingredient"],
                    "heard_as": found["ingredient"].get("new"),
                    **{key: found[key] for key in EDITABLE},
                    "unsure": [{"field": u["field"], "why": u["why"]} for u in doubts],
                    "image": None,
                    "image_version": 0,
                })
            line.update(status="ready", rows=rows,
                        error="; ".join(u["why"] for u in answer["unsure"] if u["row"] is None) or None)
        except asyncio.CancelledError:
            raise
        except Exception as err:
            logging.exception("food line failed")
            line.update(status="failed", error=str(err) or type(err).__name__)
        self.notify()

    def retry(self, line_id):
        line = self._line(line_id)
        if line["status"] == "reading":
            return
        line.update(status="reading", error=None, rows=[])
        line["task"] = asyncio.create_task(self._read(line))
        self.notify()

    def remove_line(self, line_id):
        line = self._line(line_id)
        line["task"].cancel()
        self.lines.remove(line)
        self.notify()

    def edit_row(self, row_id, changes, conn):
        _, row = self._row(row_id)
        if not isinstance(changes, dict):
            raise BadRequest("changes must be an object")
        for key, value in changes.items():
            if key == "name":
                name = (value or "").strip().lower()
                found = ingredients.find(conn, name)
                row["ingredient"] = {"id": found} if found else {"new": name}
                key = "ingredient"
            elif key in EDITABLE:
                row[key] = value
            else:
                raise BadRequest(f"{key} cannot be changed")
            row["unsure"] = [u for u in row["unsure"] if u["field"] != key]
        self.notify()

    def remove_row(self, row_id):
        line, row = self._row(row_id)
        line["rows"].remove(row)
        if not line["rows"]:
            self.lines.remove(line)
        self.notify()

    async def set_image(self, row_id, parts):
        _, row = self._row(row_id)
        async for part in parts:
            suffix = IMAGE_TYPES.get(part.headers.get("Content-Type", "").split(";")[0].strip())
            if part.name != "image" or suffix is None:
                continue
            upload = self.folder / f".upload-{row_id}{suffix}"
            with open(upload, "wb") as out:
                while chunk := await part.read_chunk():
                    out.write(chunk)
            name = f"row-{row_id}.jpg"
            try:
                await asyncio.get_running_loop().run_in_executor(None, photos.shrink, upload, self.folder / name)
            finally:
                upload.unlink(missing_ok=True)
            row.update(image=name, image_version=row["image_version"] + 1)
            self.notify()
            return
        raise BadRequest("no photo in the upload")

    def image(self, row_id):
        _, row = self._row(row_id)
        if not row["image"]:
            raise NotFound("no photo")
        return self.folder / row["image"]

    def discard(self):
        for line in self.lines:
            line["task"].cancel()
        self.lines = []
        for path in self.folder.iterdir():
            path.unlink()
        self.notify()

    def confirm(self, conn, images):
        waiting = sum(line["status"] == "reading" for line in self.lines)
        if waiting:
            raise BadRequest(f"still reading {waiting} line{'s' if waiting > 1 else ''}")
        rows = [row for line in self.lines if line["status"] == "ready" for row in line["rows"]]
        added = stock_save.save(conn, rows, images, lambda row: self.folder / row["image"] if row["image"] else None)
        self.discard()
        return added

    async def listen(self, ws):
        if self.listener is not None:
            await self.listener.close()
        self.listener = ws
        self.notify()
        loop = asyncio.get_running_loop()
        hearing, finished = None, False
        try:
            hearing = await loop.run_in_executor(None, speech.Hearing, self.model_dir)
            await ws.send_json({"ready": True})
            async for message in ws:
                if message.type == WSMsgType.BINARY:
                    heard, lines = await loop.run_in_executor(None, hearing.feed, message.data)
                elif message.type == WSMsgType.TEXT and message.data == "stop":
                    heard, lines = await loop.run_in_executor(None, hearing.finish)
                    finished = True
                elif message.type == WSMsgType.TEXT and message.data == "hold":
                    heard, lines = await loop.run_in_executor(None, hearing.hold)
                elif message.type == WSMsgType.TEXT and message.data.startswith(REPLACE):
                    heard, lines = await loop.run_in_executor(None, hearing.replace, message.data[len(REPLACE):])
                else:
                    continue
                for said in lines:
                    self.add_line(said)
                    await ws.send_json({"line": said})
                await ws.send_json({"heard": heard})
                if finished:
                    break
        except Exception as err:
            logging.exception("listening failed")
            if not ws.closed:
                await ws.send_json({"error": str(err) or type(err).__name__})
        finally:
            if hearing is not None and not finished:
                for said in (await loop.run_in_executor(None, hearing.finish))[1]:
                    self.add_line(said)
            if self.listener is ws:
                self.listener = None
                self.notify()
            await ws.close()
