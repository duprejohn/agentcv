#!/usr/bin/env python3
"""Apply On deck items the user skipped on the dashboard.
The dashboard's Skip button writes one document per item to the artifact's `dismissed` collection (db capability):
{id, title, rows, followup, at}. The agent reads that collection with ArtifactData `list`, saves the result as JSON,
and runs:  python3 scripts/apply_dismissals.py <dismissed.json>
- Follow-up items: each listed pipeline row still in `applied` gets next_action "No follow-up (skipped on dashboard
  <date>)" and an empty due date, so it stops resurfacing.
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

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    skipped = items(json.loads(pathlib.Path(sys.argv[1]).read_text()))
    dpath = ROOT / "plan" / "dismissed.json"
    dismissed = json.loads(dpath.read_text()) if dpath.exists() else {}
    rows = list(csv.DictReader(open(ROOT / "pipeline.csv", encoding="utf-8"))); fields = list(rows[0].keys())
    byid = {r["id"]: r for r in rows}
    changed = []
    for it in skipped:
        day = (it.get("at") or TODAY)[:10]
        dismissed.setdefault(it["id"], {"title": it.get("title", ""), "skipped": day})
        if it.get("followup"):
            for rid in it.get("rows") or []:
                r = byid.get(str(rid))
                if r and r["stage"] == "applied" and not r["next_action"].startswith("No follow-up"):
                    r["next_action"] = f"No follow-up (skipped on dashboard {day})"; r["next_action_due"] = ""
                    changed.append(f"{r['id']} {r['company']}")
    with open(ROOT / "pipeline.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    dpath.write_text(json.dumps(dismissed, indent=1, sort_keys=True) + "\n")
    print(f"{len(skipped)} skipped items; follow-ups cleared on {len(changed)} rows" + (": " + ", ".join(changed) if changed else ""))

if __name__ == "__main__":
    main()
