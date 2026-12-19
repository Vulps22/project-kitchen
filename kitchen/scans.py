import asyncio
import logging
import shutil
import uuid
from pathlib import Path

from . import card_reader
from .errors import BadRequest, NotFound

IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/heic": ".heic"}
DISH = "dish.jpg"


class Scans:
    def __init__(self, folder, db_path):
        self.folder = Path(folder)
        self.db_path = db_path
        self.jobs = {}
        shutil.rmtree(self.folder, ignore_errors=True)

    def _job(self, scan_id):
        job = self.jobs.get(scan_id)
        if job is None:
            raise NotFound("no such scan")
        return job

    def path(self, scan_id):
        return self.folder / self._job(scan_id)["id"]

    async def start(self, parts):
        scan_id = uuid.uuid4().hex
        folder = self.folder / scan_id
        folder.mkdir(parents=True)
        names = []
        async for part in parts:
            suffix = IMAGE_TYPES.get(part.headers.get("Content-Type", "").split(";")[0].strip())
            if part.name != "image" or suffix is None:
                continue
            name = f"photo-{len(names) + 1}{suffix}"
            with open(folder / name, "wb") as out:
                while chunk := await part.read_chunk():
                    out.write(chunk)
            names.append(name)
        if not names:
            shutil.rmtree(folder)
            raise BadRequest("no photos in the upload")
        job = {"id": scan_id, "status": "reading", "error": None, "draft": None, "progress": []}
        job["task"] = asyncio.create_task(self._read(job, folder, names))
        self.jobs[scan_id] = job
        return scan_id

    async def _read(self, job, folder, names):
        try:
            draft, _ = await card_reader.read(folder, names, self.db_path, folder / DISH, job["progress"].append)
            if draft["image"] == "found" and not (folder / DISH).is_file():
                draft["image"] = "none"
            job.update(status="ready", draft=draft)
        except asyncio.CancelledError:
            raise
        except Exception as err:
            logging.exception("scan failed")
            job.update(status="failed", error=str(err) or type(err).__name__)

    def state(self, scan_id):
        job = self._job(scan_id)
        return {k: job[k] for k in ("id", "status", "error", "draft", "progress")}

    def image(self, scan_id):
        path = self.path(scan_id) / DISH
        if not path.is_file():
            raise NotFound("no dish photo")
        return path

    def discard(self, scan_id):
        job = self.jobs.pop(scan_id, None)
        if job is None:
            return
        job["task"].cancel()
        shutil.rmtree(self.folder / scan_id, ignore_errors=True)
