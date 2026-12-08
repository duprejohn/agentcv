#!/usr/bin/env python3
"""Write dashboard/data.js from pipeline.csv, outreach.csv, agencies.csv, apply plans, companies/sweep-filters.txt and
scripts/holds.py. Active conversations, On deck and agency freshness are derived from each lead's live status on every
rebuild; plan/next-actions.json only holds undated reminders.
The pages (dashboard/index.html overview, prepare.html, apply.html, followups.html, roles.html, holds.html, network.html,
resume.html, bio.html) and dashboard/app.js + app.css
are static; run this after any change, then republish the artifact with its files (see AGENTS.md)."""
import csv, json, re, datetime, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
import agency_config as ac
cfg = ac.load()
_f = ac.filters()
_set = ac.settings(_f)
today = datetime.date.today().isoformat()
CLOSED = {"rejected", "passed", "withdrawn", "declined"}
FLOOR_K = _set["pay floor"] // 1000  # dashboard flags roles whose listed pay starts below the floor; 0 = off

def pay_low(comp):
    nums = [int(n) for n in re.findall(r"\$(\d+)K", comp)]
    return bool(nums) and bool(FLOOR_K) and min(nums) < FLOOR_K

def desk_title():
    """"<first name>'s agentCV Dashboard" from the primary resume's first line ("# Name | Tagline"); desk_title in
    profile/config.json overrides it (the old default "Search Desk" counts as unset)."""
    t = (cfg.get("desk_title") or "").strip()
    if t and t != "Search Desk": return t
    for p in ("profile/primary-resume.md", "profile/master-resume.md"):
        f = root / p
        if f.exists():
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.startswith("# "):
                    first = line[2:].split("|")[0].strip().split(" ")[0]
                    if first and not first.startswith(("[", "<")): return f"{first}'s agentCV Dashboard"
                    break
    return "agentCV Dashboard"

roles = [{
    "co": r["company"], "role": r["role"], "stage": r["stage"], "fit": int(r["fit"] or 0),
    "pay": r["comp_range"] or "Not listed", "payLow": pay_low(r["comp_range"]),
    "where": r["location"], "link": r["link"], "next": r["next_action"],
    "due": r["next_action_due"] if r["stage"] not in CLOSED else "", "note": r["notes"],
    "closed": r["stage"] in CLOSED, "track": r.get("track") or "full-time", "src": r.get("source") or "",
    "id": r["id"].zfill(3), "found": r["date_found"][:10], "applied": r["date_applied"][:10], "last": r["last_contact"][:10],
    "contact": r.get("contact") or "",
} for r in csv.DictReader(open(root / "pipeline.csv", encoding="utf-8"))]

OUT_CLOSED = {"closed", "no-response", "declined"}
outreach = [{
    "name": o["name"], "org": o["organization"], "rel": o["relationship"], "channel": o["channel"],
    "purpose": o["purpose"], "stage": o["stage"], "sent": o["date_sent"], "next": o["next_action"],
    "due": o["next_action_due"] if o["stage"] not in OUT_CLOSED else "", "note": o["notes"],
} for o in csv.DictReader(open(root / "outreach.csv", encoding="utf-8"))] if (root / "outreach.csv").exists() else []

agencies = [{
    "name": a["agency"], "cat": a["category"], "model": a["model"], "pri": int(a["priority"] or 3), "how": a["how_to_get_on_roster"],
    "url": a["url"], "contact": a["contact"], "stage": a["stage"], "next": a["next_action"],
    "due": a["next_action_due"] if a["stage"] not in ("skip", "dormant") else "", "note": a["notes"],
} for a in csv.DictReader(open(root / "agencies.csv", encoding="utf-8"))] if (root / "agencies.csv").exists() else []

# ---- Dynamic Overview sections: everything below is derived from each lead's live status ----
prow = list(csv.DictReader(open(root / "pipeline.csv", encoding="utf-8")))
T = datetime.date.today()
def dd(s):
    try: return datetime.date.fromisoformat((s or "")[:10])
    except ValueError: return None
def ago(d): return (T - d).days if d else None
short = lambda c: re.sub(r"\s*\(.*?\)", "", c or "").strip()
ACTIVE_ROLE = {"recruiter-screen", "interviewing", "final", "offer"}

# Interview checkpoints for live roles. pipeline.csv column `checkpoints`: "screen:2026-10-27;hm:2026-10-29;panel:|status"
# (a step with no date counts as passed). Without it, the stage decides where the role sits.
STEPS = [("applied", "Applied"), ("screen", "Recruiter screen"), ("hm", "Hiring manager"), ("panel", "Panel / onsite"), ("offer", "Offer")]
STAGE_AT = {"recruiter-screen": "screen", "interviewing": "hm", "final": "panel", "offer": "offer"}
def checkpoints(r):
    raw = (r.get("checkpoints") or "").strip()
    done, status = {"applied": r.get("date_applied", "")}, ""
    if raw:
        parts, _, status = raw.partition("|")
        for p in parts.split(";"):
            if p.strip():
                k, _, d = p.partition(":"); done[k.strip()] = d.strip()
    else:
        at = STAGE_AT.get(r["stage"])
        for k, _ in STEPS:
            if k == at: break
            done.setdefault(k, "")
    keys = [k for k, _ in STEPS]
    last = max((keys.index(k) for k in done if k in keys), default=0)
    if not raw and STAGE_AT.get(r["stage"]): last = keys.index(STAGE_AT[r["stage"]]) - 1
    steps = []
    for i, (k, label) in enumerate(STEPS):
        state = "done" if i <= last else "current" if i == last + 1 else "todo"
        steps.append({"key": k, "label": label, "state": state, "date": done.get(k, "") if state == "done" else ""})
    return {"steps": steps, "status": status.strip(), "waitingOn": STEPS[min(last + 1, len(STEPS) - 1)][1]}

# Active conversations: live interview stages, replied/meeting outreach, agencies in conversation. Freshness from last contact.
hot = []
for r in prow:
    if r["stage"] in ACTIVE_ROLE:
        lc = dd(r["last_contact"]) or dd(r["date_applied"])
        hot.append({"kind": "Role", "rid": r["id"], "co": short(r["company"]), "what": r["role"], "stage": r["stage"], "link": r["link"], "track": r.get("track") or "full-time",
                    "last": lc.isoformat() if lc else "", "days": ago(lc), "next": r["next_action"], "due": r["next_action_due"],
                    **checkpoints(r)})
if (root / "outreach.csv").exists():
    for o in csv.DictReader(open(root / "outreach.csv", encoding="utf-8")):
        if o["stage"] in ("replied", "meeting"):
            lc = dd(o["last_contact"]) or dd(o["date_sent"])
            hot.append({"kind": "Network", "co": o["name"], "what": o["purpose"], "stage": o["stage"], "link": "",
                        "last": lc.isoformat() if lc else "", "days": ago(lc), "next": o["next_action"], "due": o["next_action_due"]})
if (root / "agencies.csv").exists():
    for a in csv.DictReader(open(root / "agencies.csv", encoding="utf-8")):
        if a["stage"] in ("in-conversation", "active"):
            lc = dd(a["last_contact"])
            hot.append({"kind": "Agency", "co": a["agency"], "what": a["model"], "stage": a["stage"], "link": a["url"],
                        "last": lc.isoformat() if lc else "", "days": ago(lc), "next": a["next_action"], "due": a["next_action_due"]})
for h in hot: h["stale"] = h["days"] is not None and h["days"] > 14
hot.sort(key=lambda h: (h["stale"], h["days"] if h["days"] is not None else 999))

# On deck: built fresh every rebuild. Nothing here is typed by hand except undated reminders in plan/next-actions.json.
ondeck = []
def add(**k): ondeck.append(k)
# 1) Check-ins for live conversations with a due date
for h in hot:
    d = dd(h["due"])
    if d and T - datetime.timedelta(days=7) <= d <= T + datetime.timedelta(days=7):
        add(id=f"checkin:{h.get('rid') or h['co']}:{d.isoformat()}", rows=[h["rid"]] if h.get("rid") else [],
            date=d.isoformat(), when="", kind="Interview" if h["kind"] == "Role" else "Outreach",
            title=f"{h['co']}: {h['next'][:90]}", detail=f"Last contact {h['days']} days ago" if h["days"] is not None else "")
# 2) Apply plans: any plan/apply-*.md (by platform; plan/sprint-*.md from before 0.9.7 still counts) or
#    plan/wheel-of-pain.md with ids still waiting to be sent
for pf in sorted(f for f in list((root / "plan").glob("apply-*.md")) + list((root / "plan").glob("sprint-*.md")) if f.name != "apply-queue.md") + [root / "plan/wheel-of-pain.md"]:
    if not pf.exists(): continue
    ids = set(re.findall(r"^\|\s*\d+\s*\|\s*(\d{3})\s*\|", pf.read_text(encoding="utf-8"), re.M))
    left = [r for r in prow if r["id"] in ids and r["stage"] == "shortlisted"]
    if left:
        name = pf.stem.replace("apply-", "").replace("sprint-", "").replace("-", " ").title()
        kit_ids = {d.name[:3] for d in (root / "applications/1-upcoming").glob("*/[0-9][0-9][0-9]-*") if d.is_dir()}
        ready = [r for r in left if "applications/1-upcoming" in r["next_action"] or r["id"].zfill(3) in kit_ids]
        status = f"{len(ready)} ready" + (f", {len(left) - len(ready)} need kits" if len(left) > len(ready) else "")
        add(id=f"apply:{pf.name}:{len(left)}", rows=[r["id"] for r in left], date=None, when="Ready to send" if ready else "Kits needed", kind="Apply", title=f"{name} applications ({status})",
            ref=f"plan/{pf.name}", count=len(left),
            detail=", ".join(f"{short(r['company'])} {r['id']}" + ("" if r in ready else " (no kit)") for r in left[:6]))
# 3) Kits to build: queued roles with no kit folder yet
kitless = [r for r in prow if r["stage"] == "shortlisted" and "applications/1-upcoming" not in r["next_action"]]
if kitless:
    kitless.sort(key=lambda r: -int(r["fit"] or 0))
    add(id=f"kits:{len(kitless)}", rows=[], date=None, when="Prep", kind="Prep", title=f"Build kits for {len(kitless)} queued roles", count=len(kitless),
        detail="Top fit: " + ", ".join(f"{short(r['company'])} {r['id']}" for r in kitless[:6]) + ' · say "prep tomorrow"')
# 4) Follow-ups: overdue (split into recent vs. long-silent) and the next two weeks
fus = [r for r in prow if r["stage"] == "applied" and dd(r["next_action_due"])]
over = [r for r in fus if dd(r["next_action_due"]) < T]
silent = [r for r in over if ago(dd(r["date_applied"]) or T) > 30]
recent_over = [r for r in over if r not in silent]
if recent_over:
    add(id="fu:" + "-".join(sorted(r["id"] for r in recent_over)), rows=[r["id"] for r in recent_over], followup=True,
        date=min(r["next_action_due"] for r in recent_over), when="Overdue", kind="Follow-up", count=len(recent_over),
        title=f"Follow up on {len(recent_over)} application{'s' if len(recent_over) != 1 else ''}",
        detail=", ".join(sorted({short(r["company"]) for r in recent_over}))[:220])
if silent:
    add(id="fu:" + "-".join(sorted(r["id"] for r in silent)), rows=[r["id"] for r in silent], followup=True,
        date=None, when="Clean up", kind="Follow-up", count=len(silent),
        title=f"Close out {len(silent)} applications with no reply in 30+ days",
        detail='Say "check my inbox" first, then mark the rest no-response. ' + ", ".join(sorted({short(r["company"]) for r in silent}))[:160])
soon = {}
for r in fus:
    d = dd(r["next_action_due"])
    if T <= d <= T + datetime.timedelta(days=14):
        wk = d - datetime.timedelta(days=d.weekday()); soon.setdefault(wk, []).append(r)
for wk, rs in sorted(soon.items()):
    add(id="fu:" + "-".join(sorted(r["id"] for r in rs)), rows=[r["id"] for r in rs], followup=True,
        date=min(r["next_action_due"] for r in rs), when=f"Week of {wk.strftime('%b')} {wk.day}", kind="Follow-up", count=len(rs),
        title=f"Follow up on {len(rs)} application{'s' if len(rs) != 1 else ''}", detail=", ".join(sorted({short(r["company"]) for r in rs}))[:220])
# 5) Holds: eligible now, or opening in the next 14 days (from scripts/holds.py, added below)
# 6) Undated reminders kept by hand in plan/next-actions.json (only kind Reminder/Consulting/Outreach without a date, not done)
agenda = json.loads((root / "plan/next-actions.json").read_text()) if (root / "plan/next-actions.json").exists() else {"items": []}
for it in agenda.get("items", []):
    if it.get("done") or it.get("date") or it.get("plan") or it.get("kind") in ("Apply", "Sprint", "Interview", "Prep"): continue
    add(id="rem:" + re.sub(r"[^a-z0-9]+", "-", it.get("title", "").lower())[:60], rows=[], date=None, when="Anytime", kind="Reminder",
        title=it.get("title", ""), detail=it.get("detail", ""))

# Agency freshness
agfresh = {}
if (root / "agencies.csv").exists():
    A = [a for a in csv.DictReader(open(root / "agencies.csv", encoding="utf-8")) if a["stage"] not in ("skip", "dormant")]
    reg = [a for a in A if a["stage"] == "registered"]
    quiet = [a for a in reg if (ago(dd(a["last_contact"])) or 999) > 30]
    agfresh = {"registered": len(reg), "quiet": len(quiet), "quietNames": [a["agency"].split(" (")[0] for a in quiet],
               "toRegister": sum(a["stage"] == "to-register" for a in A),
               "lastTouch": max((a["last_contact"] for a in A if a["last_contact"]), default="")}
    if quiet:
        add(id="agnudge:" + str(len(quiet)) + ":" + T.strftime("%Y-%W"), rows=[], date=None, when="This week", kind="Outreach", count=len(quiet), title=f"Nudge {len(quiet)} agencies quiet for 30+ days",
            detail=", ".join(agfresh["quietNames"][:6]) + (f" +{len(quiet) - 6} more" if len(quiet) > 6 else ""))

# Funnel flow (Sankey): found -> passed / held / queued / applied -> no response / rejected / screened -> active / rejected after screen
SCREEN_STAGES = {"recruiter-screen", "interviewing", "final", "offer", "accepted", "declined"}
def screened(r):  # a rejection counts as post-screen when the notes record an interview
    return r["stage"] in SCREEN_STAGES or (r["stage"] == "rejected" and re.search(r"first[- ]round|recruiter screen|interview", r["notes"], re.I))
applied = [r for r in prow if r["date_applied"].strip() or r["stage"] == "rejected" or r["stage"] in SCREEN_STAGES]
scr = [r for r in applied if screened(r)]
flow = {
    "found": len(prow),
    "passed": sum(r["stage"] in ("passed", "withdrawn") and r not in applied for r in prow),
    "held": sum(r["stage"] == "sourced" for r in prow),
    "queued": sum(r["stage"] == "shortlisted" for r in prow),
    "applied": len(applied),
    "waiting": sum(r["stage"] == "applied" for r in applied),
    "rejected": sum(r["stage"] == "rejected" and not screened(r) for r in applied),
    "screened": len(scr),
    "active": sum(r["stage"] not in ("rejected", "withdrawn", "declined") for r in scr),
    "rejectedAfter": sum(r["stage"] in ("rejected", "withdrawn", "declined") for r in scr),
}


# Profile pages: primary resume + bios (read straight from the source files, so the pages always match them)
def md_sections(path, level="## "):
    out, cur, buf = [], None, []
    for line in (root / path).read_text(encoding="utf-8").splitlines():
        if line.startswith(level) or (level == "**" and line.startswith("**") and line.rstrip().endswith("**")):
            if cur: out.append((cur, "\n".join(buf).strip()))
            cur, buf = line.strip("#* ").strip(), []
        elif cur is not None:
            buf.append(line)
    if cur: out.append((cur, "\n".join(buf).strip()))
    return out
def unwrap(t):  # join hard-wrapped lines into paragraphs
    return re.sub(r"(?<!\n)\n(?!\n|- |\d\. )", " ", t).strip()
bios = []
kit = dict(md_sections("profile/agency-kit.md")) if (root / "profile/agency-kit.md").exists() else {}
for k in ("300-character bio (character-limited forms)", "Short bio (~50 words)", "Longer bio (~120 words)"):
    if k in kit: bios.append({"title": k.split(" (")[0], "note": k[k.find("(")+1:-1] if "(" in k else "", "src": "profile/agency-kit.md", "text": unwrap(kit[k])})
cons = dict(md_sections("profile/consulting-profile.md")) if (root / "profile/consulting-profile.md").exists() else {}
for k, v in cons.items():
    if k.startswith("Short bio"):
        bios.append({"title": "Third-person bio", "note": "proposals, LinkedIn Services, email intros", "src": "profile/consulting-profile.md", "text": unwrap(v)})
intake = []
for k, v in (md_sections("profile/agency-intake-answers.md", "**") if (root / "profile/agency-intake-answers.md").exists() else []):
    intake.append({"title": k, "src": "profile/agency-intake-answers.md", "text": unwrap(v)})
mr = root / "profile/primary-resume.md"
if not mr.exists() and (root / "profile/master-resume.md").exists():  # copies from before 0.9.2
    mr = root / "profile/master-resume.md"
resume = {"md": re.sub(r"<!--.*?-->", "", mr.read_text(encoding="utf-8"), flags=re.S).strip(),
          "updated": datetime.date.fromtimestamp(mr.stat().st_mtime).isoformat()}


# Search profile (Overview header): what the sweep and LinkedIn intake are filtering on right now
_li = [l for l in (root / "companies/linkedin-searches.txt").read_text(encoding="utf-8").splitlines() if l.startswith("http")] if (root / "companies/linkedin-searches.txt").exists() else []
_boards = json.loads((root / "companies/ats-boards.json").read_text()) if (root / "companies/ats-boards.json").exists() else {}
search = {
    "roles": _f.get("profile roles", []),
    "levels": "; ".join(_f.get("profile levels", [])),
    "industries": _f.get("profile industries", []),
    "where": _f.get("profile where", []),
    "pay": (f"${_set['pay floor']:,} floor on posted pay" if _set["pay floor"] else "No pay floor set") + (" · " + "; ".join(_f.get("profile pay target", [])) if _f.get("profile pay target") else ""),
    "fresh": f"Posted in the last {_set['max age days']} days",
    "backlog": f"2 per company per {_set['backlog window days']} days (extras backlogged)",
    "skip": _f.get("skip companies", []) + _f.get("skip linkedin companies", []),
    "payFloor": _set["pay floor"], "payTarget": _f.get("profile pay target", []),
    "maxAge": _set["max age days"], "backlogDays": _set["backlog window days"],
    "skipBoards": _f.get("skip companies", []), "skipLinkedin": _f.get("skip linkedin companies", []),
    "avoid": _f.get("profile avoid", []),
    "keepCount": len(_f.get("keep titles", [])), "dropCount": len(_f.get("drop titles", [])),
    "linkedin": len(_li), "boards": sum(len(v) for v in _boards.get("industries", {}).values()) + len(_boards.get("workday", [])),
    "files": ["companies/sweep-filters.txt", "companies/linkedin-searches.txt", "profile/targets.md"],
}

# A [profile …] line that is really a list ("Healthcare, nonprofit, government") shows as one long tag, and its ×
# removes everything at once. Warn on every rebuild so the agent splits it (one item per line). One comma is fine
# ("Columbus, OH area"); two or more commas, or a semicolon, means a list.
for _sec in ("profile roles", "profile industries", "profile where", "profile pay target", "profile avoid"):
    for _line in _f.get(_sec, []):
        if ";" in _line or _line.count(",") >= 2:
            print(f"WARNING Search criteria: [{_sec}] line looks like a list: {_line!r}. Put one item per line in "
                  "companies/sweep-filters.txt so each gets its own tag, then rebuild.", file=sys.stderr)

def ckey_(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())
import importlib.util as _iu
_spec = _iu.spec_from_file_location("holds", root / "scripts" / "holds.py"); _holds = _iu.module_from_spec(_spec); _spec.loader.exec_module(_holds)
holds = _holds.queue(list(csv.DictReader(open(root / "pipeline.csv", encoding="utf-8"))))
_now = [c for c in holds if c["eligible"] == "now"]
if _now:
    ondeck.append({"id": "holdsnow:" + "-".join(sorted(h["id"] for c in _now for h in c["held"])), "rows": [h["id"] for c in _now for h in c["held"]],
                   "date": None, "when": "Eligible now", "kind": "Prep", "count": sum(len(c["held"]) for c in _now),
                   "title": f"Held roles you can pursue now at {len(_now)} companies",
                   "detail": ", ".join(c["company"] for c in _now) + " · see the Holds page"})
for c in holds:
    if c["eligible"] not in ("now", "queue") and dd(c["eligible"]) <= T + datetime.timedelta(days=14):
        ondeck.append({"id": f"holdopen:{ckey_(c['company'])}:{c['eligible']}", "rows": [h["id"] for h in c["held"]],
                       "date": c["eligible"], "when": "", "kind": "Prep", "count": len(c["held"]),
                       "title": f"{c['company']}: hold opens ({len(c['held'])} role{'s' if len(c['held']) != 1 else ''})",
                       "detail": "Pick the best " + ("two" if len(c["held"]) > 1 else "one") + ": " + ", ".join(h["id"] for h in c["held"])})
# Items skipped from the dashboard and already applied (scripts/apply_dismissals.py keeps this file)
_dis = json.loads((root / "plan/dismissed.json").read_text()) if (root / "plan/dismissed.json").exists() else {}
ondeck[:] = [o for o in ondeck if o.get("id") not in _dis]
KORDER = {"Interview": 0, "Outreach": 1, "Apply": 2, "Sprint": 2, "Follow-up": 3, "Prep": 4, "Reminder": 5}
ondeck.sort(key=lambda x: (x.get("date") is None, x.get("date") or "9999", KORDER.get(x.get("kind"), 9)))
# Version: this copy's VERSION, and the newest VERSION on GitHub (the same source "update agentCV" uses). The page also
# rechecks GitHub when it opens, if the host allows it. A failed check just leaves "latest" empty.
def _versions():
    import urllib.request
    cur = (root / "VERSION").read_text(encoding="utf-8").strip() if (root / "VERSION").exists() else ""
    try: repo = json.loads((root / "scripts/manifest.json").read_text()).get("repo", "")
    except Exception: repo = ""
    latest = ""
    if repo and "--offline" not in sys.argv:
        try:
            with urllib.request.urlopen(f"https://raw.githubusercontent.com/{repo}/main/VERSION", timeout=5) as r:
                latest = r.read().decode().strip()[:20]
        except Exception: pass
    return {"current": cur, "latest": latest, "repo": repo, "checked": today if latest else ""}
# Updates: findings from the newest "start the day" run (reports/day-<date>.json, written by the agent at the end of the run)
_runs = sorted((root / "reports").glob("day-????-??-??.json"))
updates = json.loads(_runs[-1].read_text(encoding="utf-8")) if _runs else None
if updates: updates.pop("_note", None)
# Cards marked "Do later" on an earlier run come back once, at the end of the next run's list (plan/updates-later.json)
_lp = root / "plan" / "updates-later.json"
if updates and _lp.exists():
    _later = json.loads(_lp.read_text(encoding="utf-8"))
    _sp = root / "plan" / "updates-shown.json"
    _shown = json.loads(_sp.read_text()) if _sp.exists() else {}
    _carry = [dict(v["item"], tone="act") for v in _later.values() if v.get("status") == "queued" and v.get("run", "") < updates["date"]
              and not any(d > v.get("run", "") and d < updates["date"] and v["item"].get("title") in ts for d, ts in _shown.items())]
    _have = {i.get("title") for i in updates.get("items", [])}
    _carry = [c for c in _carry if c.get("title") not in _have]
    if _carry:
        updates["items"] = [i for i in updates.get("items", []) if i.get("tone") != "info"] + _carry + [i for i in updates.get("items", []) if i.get("tone") == "info"]
        _shown[updates["date"]] = sorted(set(_shown.get(updates["date"], [])) | {c.get("title") for c in _carry})
        _sp.write_text(json.dumps(_shown, indent=1, sort_keys=True) + "\n")
# Step pages (Prepare, Apply, Follow-ups): kits, roles to build, follow-ups (scripts/apply_data.py)
import apply_data
work = apply_data.build(T)
# Calendar buttons (scripts/calendar_links.py): "See on calendar" for reminders the agent made, else "Add reminder to calendar"
try:
    import calendar_links as _cl
    for o in ondeck:
        o["cal"] = _cl.cal(o.get("rows"), o.get("date"), o.get("title", ""), T)
    for f in work.get("followups", []):
        f["cal"] = _cl.cal([f["id"]], f.get("due"), f"{f['company']} {f['id']}: follow up", T)
    for it in (updates or {}).get("items", []):
        if it.get("tone") != "info":
            it["cal"] = _cl.cal(it.get("rows"), it.get("due"), it.get("title", ""), T)
except Exception as e:  # a calendar problem never stops the dashboard
    print(f"calendar buttons skipped ({type(e).__name__}: {e})")
data = {"version": _versions(), "title": desk_title(), "subtitle": cfg.get("desk_subtitle", ""), "today": today, "work": work, "updates": updates, "search": search, "holds": holds, "hot": hot, "agfresh": agfresh, "roles": roles, "agencies": agencies, "ondeck": ondeck, "outreach": outreach, "flow": flow, "bios": bios, "intake": intake, "resume": resume}
(root / "dashboard").mkdir(exist_ok=True)
(root / "dashboard/data.js").write_text("window.DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"dashboard: {len(roles)} roles, {len(outreach)} outreach, {len(agencies)} agencies, {len(ondeck)} on deck, {today}")
