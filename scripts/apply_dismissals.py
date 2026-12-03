#!/usr/bin/env python3
"""Apply On deck items the user skipped on the dashboard.
The dashboard's Skip button writes one document per item to the artifact's `dismissed` collection (db capability):
{id, title, rows, followup, at}. The agent reads that collection with ArtifactData `list`, saves the result as JSON,
and runs:  python3 scripts/apply_dismissals.py <dismissed.json>
- Follow-up items (On deck Skip, or Dismiss on the Follow-ups page: ids fu_<role>_<due>): each listed pipeline row
  still in applied / recruiter-screen / interviewing / final gets next_action "No follow-up (dismissed on dashboard
  <date>)" and an empty due date, so it stops resurfacing. The stage stays as is.
- Every skipped item id goes into plan/dismissed.json, which build_dashboard.py uses to keep it off On deck.
Prints what changed. Accepts the ArtifactData list output ({"docs":[{"id":..,"data":{..}}]}) or a plain list."""
import csv, datetime, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = datetime.date.today().isoformat()

def items(raw):
    if isinstance(raw, dict):
        raw = raw.get("docs") or raw.get("documents") or raw.get("items") or []
    out = []
    for d in raw:
        body = d.get("data", d) if isinstance(d, dict) else {}
        if isinstance(body, dict) and body.get("id"): out.append(body)
    return out

def _was_shown(v):
    """True once a later run has shown this carried card (build_dashboard.py records them in plan/updates-shown.json)."""
    f = ROOT / "plan" / "updates-shown.json"
    shown = json.loads(f.read_text()) if f.exists() else {}
    return any(day > v.get("run", "") and v["item"].get("title") in titles for day, titles in shown.items())

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    skipped = items(json.loads(pathlib.Path(sys.argv[1]).read_text()))
    dpath = ROOT / "plan" / "dismissed.json"
    dismissed = json.loads(dpath.read_text()) if dpath.exists() else {}
    rows = list(csv.DictReader(open(ROOT / "pipeline.csv", encoding="utf-8"))); fields = list(rows[0].keys())
    byid = {r["id"].zfill(3): r for r in rows}
    changed = []
    for it in skipped:
        day = (it.get("at") or TODAY)[:10]
        dismissed.setdefault(it["id"], {"title": it.get("title", ""), "skipped": day})
        if it.get("followup"):
            for rid in it.get("rows") or []:
                r = byid.get(str(rid).zfill(3))
                if r and r["stage"] in ("applied", "recruiter-screen", "interviewing", "final") and not r["next_action"].startswith("No follow-up"):
                    r["next_action"] = f"No follow-up (dismissed on dashboard {day})"; r["next_action_due"] = ""
                    changed.append(f"{r['id']} {r['company']}")
    # Updates cards marked "Do later": queue each once in plan/updates-later.json; build_dashboard.py shows queued cards
    # in the next run's Updates (tagged with their original date). Once a newer run has shown them, mark them shown.
    lpath = ROOT / "plan" / "updates-later.json"
    later = json.loads(lpath.read_text()) if lpath.exists() else {}
    queued = 0
    for it in skipped:
        if it.get("later") and it.get("item") and it["id"] not in later:
            later[it["id"]] = {"run": it.get("run", ""), "item": it["item"], "status": "queued"}; queued += 1
    for v in later.values():
        if v["status"] == "queued" and _was_shown(v):
            v["status"] = "shown"
    lpath.write_text(json.dumps(later, indent=1, sort_keys=True) + "\n")
    if queued: print(f"{queued} Updates card(s) saved for the next run")
    with open(ROOT / "pipeline.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    dpath.write_text(json.dumps(dismissed, indent=1, sort_keys=True) + "\n")
    print(f"{len(skipped)} skipped items; follow-ups cleared on {len(changed)} rows" + (": " + ", ".join(changed) if changed else ""))

if __name__ == "__main__":
    main()
