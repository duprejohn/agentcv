"""Shared settings for the scripts, read from profile/config.json (every key is optional; defaults below)."""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULTS = {
    "desk_title": "",                     # dashboard heading override; empty = "<first name>'s agentCV Dashboard" from the primary resume
    "desk_subtitle": "",                  # one line under it: target roles, location, pay floor
    "work_block_start": "09:00",          # daily work block start (HH:MM); calendar reminders sit here on the due day
    "timezone": "",                       # IANA name for calendar links, e.g. "America/Chicago"; empty = your calendar's zone
    "pay_floor_k": 0,                     # older pay floor ($K); companies/sweep-filters.txt [settings] pay floor wins
    "recent_employers": 0,                # resumes show this many most-recent employers in full; older ones use the
                                          # primary resume's "## Early Career" section when early="condensed". 0 = show all in full
    "resume_checks": {                    # scripts/resume_checks.py thresholds (recommendations only)
        "age_signal_years": 15,           # "N years of experience" and role start dates older than this get flagged
        "quantified_target": 0.6,         # share of bullets that should carry a real number
        "long_bullet_chars": 230,         # about 2 printed lines
        "repeat_at": 4,                   # a verb used this many times is "overused"
        "short_last_line_words": 2,       # a bullet whose last printed line has this many words or fewer gets flagged
    },
    "search": {                           # older sweep filters, used only without companies/sweep-filters.txt
        "title": "",                      # filled in from profile/targets.md during setup, e.g. "account (manager|director)|customer success"
        "exclude": r"\bintern\b",        # titles to skip
        "location": r"remote|united states|anywhere|hybrid|^$",
        "workday_terms": [],              # search phrases for Workday boards, e.g. ["account manager"]
    },
}


def load():
    p = ROOT / "profile" / "config.json"
    cfg = json.loads(json.dumps(DEFAULTS))
    if p.exists():
        user = json.loads(p.read_text(encoding="utf-8"))
        cfg.update({k: v for k, v in user.items() if k != "search"})
        cfg["search"].update(user.get("search", {}))
    return cfg


# ---- companies/sweep-filters.txt: the plain-text search filters (added in 0.9.5) ----
# One [section] per list, one phrase or pattern per line, "#" starts a comment. The user (or the dashboard's Search
# criteria panel, through scripts/apply_filter_edits.py) edits it; scripts/sweep.py, linkedin_jobs.py, holds.py and
# build_dashboard.py read it. Idea credited to Mariia Bubley (https://www.linkedin.com/in/mariia-bubley-02b681b6/).
FILTERS = ROOT / "companies" / "sweep-filters.txt"
SETTING_DEFAULTS = {"max age days": 30, "pay floor": 0, "backlog window days": 60}


def filters(path=None):
    """{section: [lines]} from companies/sweep-filters.txt; {} if the file doesn't exist."""
    import re as _re
    path = path or FILTERS
    sec, out = None, {}
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if _re.fullmatch(r"\[[^\]]+\]", line):
            sec = line[1:-1].strip().lower(); out.setdefault(sec, []); continue
        if sec:
            out[sec].append(line)
    return out


def settings(f=None):
    """The [settings] numbers, with defaults. Pay floor falls back to profile/config.json pay_floor_k."""
    f = filters() if f is None else f
    s = dict(SETTING_DEFAULTS)
    s["pay floor"] = int(load().get("pay_floor_k") or 0) * 1000
    for line in f.get("settings", []):
        if ":" in line:
            k, v = [x.strip() for x in line.split(":", 1)]
            try: s[k.lower()] = int(v.replace(",", "").replace("$", ""))
            except ValueError: pass
    return s


def pattern(lines):
    """One case-insensitive regex from a list of lines. A line that isn't valid regex (e.g. 'remote (us') is matched as
    plain text. None for an empty list."""
    import re as _re
    def one(l):
        try: _re.compile(l); return l
        except _re.error: return _re.escape(l)
    return _re.compile("|".join(f"(?:{one(l)})" for l in lines), _re.I) if lines else None
