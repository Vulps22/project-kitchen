import asyncio
import datetime as dt
import logging

from . import plan_context, plan_job, plan_save, plans
from .db import today as local_today
from .errors import BadRequest

log = logging.getLogger(__name__)

ATTEMPTS = 2
AUTO_WEEKDAY = 5
AUTO_HOUR = 9
AUTO_CHECK_SECONDS = 600


class Planner:
    def __init__(self, conn, folder, notify):
        self.conn = conn
        self.folder = folder
        self.notify = notify
        self.running = None
        self.error = None
        self.queue = []
        self.auto_tried = set()

    def state(self):
        return {"running": self.running, "error": self.error}

    def today(self):
        return dt.date.fromisoformat(local_today(self.conn))

    def _decided(self, day):
        eaten = self.conn.execute(
            "SELECT r.name FROM meals m JOIN recipes r ON r.id = m.recipe_id WHERE m.day = ? AND m.status = 'eaten'", (day,)
        ).fetchone()
        if eaten:
            return f"{eaten['name']} (eaten)"
        picked = self.conn.execute(
            """SELECT r.name FROM meals m JOIN recipes r ON r.id = m.recipe_id
               WHERE m.day = ? AND m.status = 'planned' AND m.outcome IS NULL AND m.source != 'plan'""",
            (day,),
        ).fetchone()
        return f"{picked['name']} (he picked it)" if picked else None

    def _skipped(self, day):
        return self.conn.execute(
            """SELECT 1 FROM meals WHERE day = ? AND outcome = 'skipped'
               AND NOT EXISTS (SELECT 1 FROM meals o WHERE o.day = meals.day AND o.status = 'planned' AND o.outcome IS NULL)""",
            (day,),
        ).fetchone() is not None

    def _days(self, mode, week, today):
        days, taken = [], {}
        for day in plans.week_days(week):
            if day < today:
                continue
            decided = self._decided(day.isoformat())
            if decided:
                taken[f"{day:%A} {day.isoformat()}"] = decided
            elif mode == "full" or not self._skipped(day.isoformat()):
                days.append(day)
        return days, taken

    def start_full(self):
        if self.running:
            raise BadRequest("already planning")
        today = self.today()
        self._start("full", plans.target_week(self.conn, today), reason="planned the week")

    def request_light(self, reason, day=None, swap=None):
        week = plans.week_start(dt.date.fromisoformat(day) if day else self.today())
        if plans.full_plan(self.conn, week) is None:
            return False
        self.queue.append((reason, week, swap))
        if not self.running:
            self._next()
        return True

    def _next(self):
        if self.queue:
            reason, week, swap = self.queue.pop(0)
            self._start("light", week, reason=reason, swap=swap)

    def _start(self, mode, week, reason, swap=None):
        days = [swap["day"]] if swap else [d.isoformat() for d in self._days(mode, week, self.today())[0]]
        self.running = {"mode": mode, "week_start": week.isoformat(), "days": days, "step": None}
        self.error = None
        self.notify()
        asyncio.create_task(self._run(mode, week, reason, swap))

    def _progress(self, line):
        if line["kind"] == "step" and self.running:
            self.running["step"] = line["text"]
            self.notify()

    async def _run(self, mode, week, reason, swap):
        try:
            today = self.today()
            days, taken = self._days(mode, week, today)
            shop = mode == "light" and plans.order_open(self.conn, week, today)
            if days:
                await self._plan(mode, week, days, taken, reason, swap, today, shop)
            elif shop:
                plan_save.reorder(self.conn, week, reason)
        except Exception as err:
            log.exception("planning failed")
            self.error = str(err) or type(err).__name__
        finally:
            self.running = None
            self.notify()
            self._next()

    async def _plan(self, mode, week, days, taken, reason, swap, today, shop):
        self.folder.mkdir(parents=True, exist_ok=True)
        context = plan_context.build(self.conn, mode, days, today, taken, swap, shop)
        refused = None
        for _ in range(ATTEMPTS):
            answer = await plan_job.plan(context, mode, self.folder, refused, self._progress, shop=shop)
            try:
                plan_save.save(self.conn, mode=mode, week_start=week, days=days, answer=answer, reason=reason, swap=swap, shop=shop)
                return
            except BadRequest as err:
                refused = str(err)
        raise BadRequest(f"the plan was refused twice: {refused}")

    async def follow_calendar(self):
        while True:
            today = self.today()
            hour = dt.datetime.now().hour
            due = today.weekday() == 6 or today.weekday() == AUTO_WEEKDAY and hour >= AUTO_HOUR
            week = plans.upcoming(today)
            if due and not self.running and week not in self.auto_tried and plans.full_plan(self.conn, week) is None:
                self.auto_tried.add(week)
                self._start("full", week, reason="the Saturday plan")
            await asyncio.sleep(AUTO_CHECK_SECONDS)
