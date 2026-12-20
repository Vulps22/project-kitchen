import os

import aiohttp

SUPERVISOR_URL = "http://supervisor/core/api"
TIMEOUT = aiohttp.ClientTimeout(total=20)


class HomeAssistantError(Exception):
    pass


class HomeAssistant:
    def __init__(self, url, token):
        self.url = url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {token}"}
        self.session = None

    @classmethod
    def from_env(cls):
        if token := os.environ.get("SUPERVISOR_TOKEN"):
            return cls(SUPERVISOR_URL, token)
        if (url := os.environ.get("KITCHEN_HA_URL")) and (token := os.environ.get("KITCHEN_HA_TOKEN")):
            return cls(f"{url.rstrip('/')}/api", token)
        return None

    async def call(self, domain, service, data, response=False):
        if self.session is None:
            self.session = aiohttp.ClientSession(headers=self.headers, timeout=TIMEOUT)
        path = f"{self.url}/services/{domain}/{service}" + ("?return_response" if response else "")
        try:
            async with self.session.post(path, json=data) as reply:
                if reply.status >= 400:
                    raise HomeAssistantError(f"{domain}.{service}: {reply.status} {await reply.text()}")
                return await reply.json()
        except aiohttp.ClientError as err:
            raise HomeAssistantError(f"{domain}.{service}: {err}") from err

    async def todo_items(self, entity):
        reply = await self.call("todo", "get_items", {"entity_id": entity}, response=True)
        return reply["service_response"][entity]["items"]

    async def todo_add(self, entity, summary):
        await self.call("todo", "add_item", {"entity_id": entity, "item": summary})

    async def todo_remove(self, entity, uids):
        await self.call("todo", "remove_item", {"entity_id": entity, "item": list(uids)})

    async def close(self):
        if self.session is not None:
            await self.session.close()
