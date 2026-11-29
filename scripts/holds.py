#!/usr/bin/env python3
"""Eligible-again dates for roles held under the 2-per-company rule (see AGENTS.md, "Max 2 roles per company").
Idea credited to Mariia Bubley (https://www.linkedin.com/in/mariia-bubley-02b681b6/): "reminds me when it makes sense
to reapply."

A held role is a pipeline row in sourced/shortlisted whose next_action mentions "2-per-company".
Active applications = rows at the same company in applied / recruiter-screen / interviewing / final / offer, applied
within the window ([settings] backlog window days in companies/sweep-filters.txt; default 60). Rejections and
withdrawals free a slot, EXCEPT at employers listed under [count every application] (their own hard limits count every
application, whatever the outcome).
A slot opens when active applications drop below 2: with N active (sorted oldest first), that's the date the
(N-1)th oldest ages out of the window.

Usage: python3 scripts/holds.py [--apply]
  Prints each held role with its eligible date. --apply writes "Hold: 2-per-company; eligible <date>" into next_action
  and the date into next_action_due (so the dashboard's On deck and the morning card show it). No AI, no network."""
import csv, datetime, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = datetime.date.today()
ACTIVE = {"applied", "recruiter-screen", "interviewing", "final", "offer"}
sys.path.insert(0, str(ROOT / "scripts"))
import agency_config as ac
_F = ac.filters()
WINDOW = ac.settings(_F)["backlog window days"]
COUNT_ALL = {re.sub(r"[^a-z0-9]", "", l.lower()) for l in _F.get("count every application", [])}  # employer limits that count every application

def ckey(s): return re.sub(r"[^a-z0-9]", "", re.sub(r"\(.*?\)", "", (s or "")).lower())
def d(s):
    try: return datetime.date.fromisoformat((s or "")[:10])
    except ValueError: return None

HOLD = r"2-per-company|limits 2 applications|2 per 60 days|rejected a 3rd|\beligible\b"

def queue(rows, today=None):
    """Per-company view for the dashboard: the two slots (applied / counted / queued), when each frees, and the held
    roles waiting behind them. Returned sorted: eligible now first, then by date, then queue-full."""
    today = today or TODAY
    win = today - datetime.timedelta(days=WINDOW)
    held = [r for r in rows if r["stage"] in {"sourced", "shortlisted"} and re.search(HOLD, r["next_action"], re.I)]
    held_ids = {r["id"] for r in held}
    cos = {}
    for h in held:
        k = ckey(h["company"])
        c = cos.setdefault(k, {"company": re.sub(r"\s*\(.*?\)", "", h["company"]).strip(), "held": [], "slots": []})
        c["held"].append({"id": h["id"], "role": h["role"]})
    for k, c in cos.items():
        apps = []
        for r in rows:
            if ckey(r["company"]) != k or r["id"] in held_ids: continue
            ad = d(r["date_applied"])
            if r["stage"] in ACTIVE and ad and ad > win:
                c["slots"].append({"id": r["id"], "role": r["role"], "kind": "applied", "stage": r["stage"], "frees": (ad + datetime.timedelta(days=WINDOW)).isoformat()}); apps.append(ad)
            elif k in COUNT_ALL and r["stage"] in {"rejected", "withdrawn", "declined"} and ad and ad > win:
                c["slots"].append({"id": r["id"], "role": r["role"], "kind": "counted", "stage": r["stage"], "frees": (ad + datetime.timedelta(days=WINDOW)).isoformat()}); apps.append(ad)
            elif r["stage"] == "shortlisted":
                c["slots"].append({"id": r["id"], "role": r["role"], "kind": "queued", "stage": r["stage"], "frees": ""})
        apps.sort()
        queued = sum(1 for s in c["slots"] if s["kind"] == "queued")
        if len(apps) >= 2: e = apps[len(apps) - 2] + datetime.timedelta(days=WINDOW); c["eligible"] = "now" if e <= today else e.isoformat()
        elif len(apps) + queued >= 2: c["eligible"] = "queue"
        else: c["eligible"] = "now"
        c["slots"].sort(key=lambda s: ({"applied": 0, "counted": 0, "queued": 1}[s["kind"]], s["frees"]))
    order = lambda c: (0, "") if c["eligible"] == "now" else (2, "") if c["eligible"] == "queue" else (1, c["eligible"])
    return sorted(cos.values(), key=order)

def main():
    rows = list(csv.DictReader(open(ROOT / "pipeline.csv", encoding="utf-8")))
    fields = list(rows[0].keys())
    held = [r for r in rows if r["stage"] in {"sourced", "shortlisted"} and re.search(HOLD, r["next_action"], re.I)]
    out = []
    for h in held:
        k = ckey(h["company"])
        apps, queued = [], 0
        for r in rows:
            if ckey(r["company"]) != k or r is h: continue
            if r["stage"] == "shortlisted": queued += 1
            ad = d(r["date_applied"])
            if not ad: continue
            counts = r["stage"] in ACTIVE or (k in COUNT_ALL and r["stage"] in ACTIVE | {"rejected", "withdrawn", "declined"})
            if counts and ad > TODAY - datetime.timedelta(days=WINDOW): apps.append(ad)
        apps.sort()
        if len(apps) >= 2: eligible = apps[len(apps) - 2] + datetime.timedelta(days=WINDOW)
        elif len(apps) + queued >= 2: eligible = None  # slots taken by queued roles: opens when one is sent or dropped
        else: eligible = TODAY
        out.append((eligible, h, len(apps), queued))
    out.sort(key=lambda x: (x[0] is None, x[0] or TODAY))
    print(f"{'Eligible':<11} {'id':<4} {'company · role':<64} applied/queued")
    for e, h, n, q in out:
        when = "QUEUE FULL" if e is None else "NOW" if e <= TODAY else e.isoformat()
        print(f"{when:<11} {h['id']:<4} {(h['company'] + ' · ' + h['role'])[:64]:<64} {n}/{q}")
    if "--apply" in sys.argv:
        ids = {h["id"]: e for e, h, n, q in out}
        for r in rows:
            if r["id"] in ids:
                e = ids[r["id"]]
                tag = "eligible when a queued role is sent or dropped" if e is None else "eligible now" if e <= TODAY else f"eligible {e.isoformat()}"
                base = re.sub(r";?\s*eligible (now|when a queued role is sent or dropped|\d{4}-\d{2}-\d{2})", "", r["next_action"]).rstrip("; ")
                r["next_action"] = f"{base}; {tag}"
                if e is not None: r["next_action_due"] = max(e, TODAY).isoformat()
        with open(ROOT / "pipeline.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
        print(f"\nupdated {len(ids)} held rows in pipeline.csv")

if __name__ == "__main__":
    main()
