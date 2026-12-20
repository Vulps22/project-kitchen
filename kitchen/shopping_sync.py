import logging

from . import shopping
from .home_assistant import HomeAssistantError

log = logging.getLogger(__name__)


async def sync(conn, ha, entity):
    items = {item["uid"]: item for item in await ha.todo_items(entity)}
    gone = []
    for row in shopping.on_list(conn):
        item = items.get(row["ha_uid"])
        if row["stored_at"] or row["dropped_at"]:
            if item is not None:
                gone.append(row["ha_uid"])
        elif item is None:
            shopping.dropped(conn, row["id"])
        else:
            shopping.bought(conn, row["id"], item["status"] == "completed")
    if gone:
        await ha.todo_remove(entity, gone)
    fresh = shopping.to_push(conn)
    if not fresh:
        return
    for row in fresh:
        await ha.todo_add(entity, shopping.summary(row))
    added = [item for item in await ha.todo_items(entity) if item["uid"] not in items]
    for row in fresh:
        match = next((item for item in added if item["summary"] == shopping.summary(row)), None)
        if match is not None:
            added.remove(match)
            shopping.pushed(conn, row["id"], match["uid"])


async def follow(conn, changes, ha, entity):
    token, failing = None, False
    while True:
        token = await changes.wait(token)
        try:
            await sync(conn, ha, entity)
        except HomeAssistantError as err:
            if not failing:
                log.warning("shopping list sync failing: %s", err)
            failing = True
            continue
        if failing:
            log.warning("shopping list sync working again")
        failing = False
