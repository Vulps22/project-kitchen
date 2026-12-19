import asyncio
import time

CHECK_SECONDS = 1
WAIT_SECONDS = 25


class Changes:
    def __init__(self, conn):
        self.conn = conn
        self.started = time.time_ns()
        self.token = self._read()
        self.changed = asyncio.Event()

    def _read(self):
        data_version = self.conn.execute("PRAGMA data_version").fetchone()[0]
        return f"{self.started}-{data_version}-{self.conn.total_changes}"

    async def watch(self):
        while True:
            await asyncio.sleep(CHECK_SECONDS)
            token = self._read()
            if token != self.token:
                self.token = token
                self.changed.set()
                self.changed = asyncio.Event()

    async def wait(self, since):
        if since != self.token:
            return self.token
        try:
            await asyncio.wait_for(self.changed.wait(), WAIT_SECONDS)
        except TimeoutError:
            pass
        return self.token
