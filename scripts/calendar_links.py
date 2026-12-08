"""Calendar buttons for the dashboard.

Every dated decision on the dashboard (On deck, Updates "act" cards, Follow-ups) gets one button:
- "See on calendar" when the agent already made a reminder for it (plan/calendar-events.json, matched by pipeline row
  and date), linking to that Google Calendar event;
- otherwise "Add reminder to calendar": a Google Calendar link that opens a prefilled 15-minute event at the start of
  the work block on the due day, titled "[Search] ...", for the user to save. No calendar connection needed.
Text stays minimal: company, pipeline row and action only. Settings (profile/config.json): "work_block_start" ("09:00")
and "timezone" (an IANA name like "America/Chicago"; empty = the calendar's own time zone).
"""
import datetime, json, pathlib, urllib.parse

import agency_config

ROOT = pathlib.Path(__file__).resolve().parent.parent
_p = ROOT / "plan" / "calendar-events.json"
try:
    _ev = json.loads(_p.read_text(encoding="utf-8")) if _p.exists() else {}
except ValueError:
    _ev = {}
EVENTS = [e for e in _ev.get("events", []) if not e.get("deleted")]
_cfg = agency_config.load()


def _start():
    try:
        h, m = (int(x) for x in str(_cfg.get("work_block_start") or "09:00").split(":")[:2])
        return datetime.time(h, m)
    except ValueError:
        return datetime.time(9, 0)


def _next_weekday(today):
    d = today + datetime.timedelta(days=1)
    while d.weekday() > 4:
        d += datetime.timedelta(days=1)
    return d


def cal(rows, date, title, today, note=""):
    """rows: pipeline ids; date: ISO day or None; today: datetime.date. Returns {"on": url} or {"add": url}."""
    rows = [r for r in (rows or []) if r]
    for e in EVENTS:
        d = e.get("start", "")[:10]
        if e.get("row") in rows and (d == date if date else d >= today.isoformat()):
            return {"on": e.get("link") or "https://calendar.google.com/"}
    try:
        day = datetime.date.fromisoformat(date) if date else _next_weekday(today)
    except ValueError:
        day = _next_weekday(today)
    day = max(day, today)
    s = datetime.datetime.combine(day, _start())
    e = s + datetime.timedelta(minutes=15)
    det = (note + " · " if note else "") + (f"Pipeline row {', '.join(rows[:4])}. " if rows else "") + "From the agentCV dashboard."
    q = {"action": "TEMPLATE", "text": "[Search] " + title[:90],
         "dates": f"{s:%Y%m%dT%H%M%S}/{e:%Y%m%dT%H%M%S}", "details": det}
    if _cfg.get("timezone"):
        q["ctz"] = _cfg["timezone"]
    return {"add": "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(q)}
