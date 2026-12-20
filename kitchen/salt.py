import datetime as dt

from .db import today as local_today

SCHEDULE = (16, 12, 8, 6)
STARTED = "salt_reminder_started"


def grinds(conn, schedule):
    if not schedule:
        return None
    today = local_today(conn)
    conn.execute(
        "INSERT OR IGNORE INTO settings (key, value, notes) VALUES (?, ?, 'week 1 of the salt grinds schedule')",
        (STARTED, today),
    )
    started = conn.execute("SELECT value FROM settings WHERE key = ?", (STARTED,)).fetchone()[0]
    week = (dt.date.fromisoformat(today) - dt.date.fromisoformat(started)).days // 7
    return schedule[min(week, len(schedule) - 1)]
