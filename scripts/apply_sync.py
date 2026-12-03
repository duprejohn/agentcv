#!/usr/bin/env python3
"""Apply the user's clicks from the dashboard's Prepare and Apply pages to the records.

The pages write one doc per role to two collections:
  `prepare-log`: {id, kind: "prepare", status: "approved" | "changes" | "notapplying", note, kit, at, day}
  `apply-log`:   {id, kind: "apply", status: "applied" | "notapplying" | "", push: <pending pushes>, kit, at, day}
The agent reads both with ArtifactData `list`, saves each as JSON, and runs:
  python3 scripts/apply_sync.py <prepare-log.json> <apply-log.json> [--dry-run]   (either file alone is fine)

- approved: plan/kit-reviews.json[id] = approved (the kit leaves Prepare; Apply shows "Reviewed").
- changes: plan/kit-reviews.json[id] = changes + the user's note; printed under REBUILD REQUESTED. After rebuilding the kit,
  delete its entry from plan/kit-reviews.json so it shows as not reviewed again.

- applied: pipeline stage shortlisted -> applied, date_applied and last_contact = the click's day, next_action
  "Follow up if no response (kit: ...)" due 14 days later; kit folder moves to applications/2-submitted/<day>/.
- notapplying: stage -> passed, next_action "Passed (<day>): Do not apply on the dashboard (<page>)"; kit moves to
  applications/3-archive/.
- push: added to plan/apply-pushes.json, which build_dashboard.py reads, so the role stays in its later batch.
- After a move, old kit paths are rewritten in plan/, outreach/, roles/ and companies/ .md files.
- An application sent without an approved review is logged as "sent without review" (allowed; just tracked).
- Adds one line to log.md and reruns scripts/do_not_submit.py when anything was applied.
Prints the doc ids it handled per collection: rebuild and republish the dashboard first, then delete exactly those.
Accepts the ArtifactData list output ({"docs":[{"id":..,"data":{..}}]}) or a plain list."""
import csv, datetime, json, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

def docs(raw):
    if isinstance(raw, dict): raw = raw.get("docs") or raw.get("documents") or raw.get("items") or []
    out = []
    for d in raw:
        body = d.get("data", d) if isinstance(d, dict) else {}
        if isinstance(body, dict) and body.get("id"): out.append(body)
    return out

def rewrite_paths(old, new, dry):
    for sub in ("plan", "outreach", "roles", "companies"):
        for f in (ROOT / sub).rglob("*.md"):
            t = f.read_text(encoding="utf-8")
            if old in t and not dry: f.write_text(t.replace(old, new), encoding="utf-8")

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; dry = "--dry-run" in sys.argv
    if not args: sys.exit(__doc__)
    items = []
    for a in args:
        for it in docs(json.loads(pathlib.Path(a).read_text())):
            it.setdefault("kind", "apply"); items.append(it)
    items.sort(key=lambda it: it["kind"] != "prepare")  # reviews first, so an approval and a send in one sync count as reviewed
    rpath = ROOT / "plan/kit-reviews.json"
    reviews = json.loads(rpath.read_text()) if rpath.exists() else {}
    approved_n, rebuild, unreviewed = [], [], []
    handled_by = {"prepare": [], "apply": []}
    pfile = ROOT / "pipeline.csv"
    rows = list(csv.DictReader(open(pfile, encoding="utf-8"))); fields = list(rows[0].keys())
    byid = {r["id"].zfill(3): r for r in rows}
    ppath = ROOT / "plan/apply-pushes.json"
    pushes = json.loads(ppath.read_text()) if ppath.exists() else {}
    handled, applied, passed, pushed, skipped = [], [], [], [], []
    for it in items:
        rid = str(it["id"]).zfill(3); r = byid.get(rid)
        if not r: handled_by[it["kind"]].append(it["id"])
        if not r: skipped.append(f"{rid}: not in pipeline.csv"); handled.append(it["id"]); continue
        day = (it.get("day") or it.get("at") or datetime.date.today().isoformat())[:10]
        st = it.get("status") or ""
        handled_by[it["kind"]].append(it["id"])
        if it["kind"] == "prepare" and st in ("approved", "changes"):
            reviews[rid] = {"status": st, "at": day, **({"note": it.get("note", "")} if st == "changes" else {})}
            (approved_n if st == "approved" else rebuild).append(f"{r['company']} {rid}" + (f": {it.get('note', '')}" if st == "changes" else ""))
            handled.append(it["id"]); continue
        if st in ("applied", "notapplying"):
            if r["stage"] != "shortlisted":
                skipped.append(f"{rid} {r['company']}: stage is {r['stage']}, left as is"); handled.append(it["id"]); continue
            kit = ROOT / it["kit"] if it.get("kit") else None
            newkit = None
            if kit and kit.exists():
                dest = (ROOT / "applications/2-submitted" / day) if st == "applied" else (ROOT / "applications/3-archive")
                newkit = dest / kit.name
                if not dry:
                    dest.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(kit), str(newkit))
                rewrite_paths(str(kit.relative_to(ROOT)), str(newkit.relative_to(ROOT)), dry)
            if st == "applied":
                r["stage"] = "applied"; r["date_applied"] = day; r["last_contact"] = day
                kref = f" (kit: {newkit.relative_to(ROOT)})" if newkit else ""
                r["next_action"] = f"Follow up if no response{kref}"
                r["next_action_due"] = (datetime.date.fromisoformat(day) + datetime.timedelta(days=14)).isoformat()
                applied.append(f"{r['company']} {rid}")
                if (reviews.get(rid) or {}).get("status") != "approved": unreviewed.append(f"{r['company']} {rid}")
            else:
                r["stage"] = "passed"; r["next_action"] = f"Passed ({day}): Do not apply on the dashboard ({it['kind']} page)"; r["next_action_due"] = ""
                passed.append(f"{r['company']} {rid}")
            pushes.pop(rid, None)
        n = int(it.get("push") or 0)
        if n and r["stage"] == "shortlisted":
            pushes[rid] = int(pushes.get(rid, 0)) + n; pushed.append(f"{r['company']} {rid} (+{n})")
        handled.append(it["id"])
    # drop pushes for roles no longer waiting
    pushes = {k: v for k, v in pushes.items() if byid.get(k, {}).get("stage") == "shortlisted"}
    if not dry:
        with open(pfile, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
        ppath.write_text(json.dumps(pushes, indent=1, sort_keys=True) + "\n")
        rpath.write_text(json.dumps(reviews, indent=1, sort_keys=True) + "\n")
        if applied or passed or pushed or approved_n or rebuild:
            today = datetime.date.today().isoformat()
            parts = []
            if approved_n: parts.append("kit approved " + ", ".join(approved_n))
            if rebuild: parts.append("changes requested " + "; ".join(rebuild))
            if applied: parts.append("APPLIED " + ", ".join(applied) + " (kits to 2-submitted)" + (f"; sent without review: {', '.join(unreviewed)}" if unreviewed else ""))
            if passed: parts.append("do not apply " + ", ".join(passed) + " (kits to 3-archive)")
            if pushed: parts.append("pushed to a later batch " + ", ".join(pushed))
            line = f"- {today}: Prepare/Apply sync (your clicks): " + "; ".join(parts) + ".\n"
            lp = ROOT / "log.md"; t = lp.read_text(encoding="utf-8"); head = f"## {today}\n"
            t = t.replace(head, head + line, 1) if head in t else t.replace("# Activity log\n\n", f"# Activity log\n\n{head}{line}\n", 1)
            lp.write_text(t, encoding="utf-8")
        if applied and (ROOT / "scripts/do_not_submit.py").exists():
            subprocess.run([sys.executable, str(ROOT / "scripts/do_not_submit.py")], cwd=ROOT, check=False, capture_output=True)
    print(("DRY RUN: " if dry else "") + f"approved {len(approved_n)}, changes {len(rebuild)}, applied {len(applied)} ({len(unreviewed)} without review), do not apply {len(passed)}, pushed {len(pushed)}")
    for x in approved_n: print("  approved:", x)
    for x in rebuild: print("  REBUILD REQUESTED:", x)
    for x in applied: print("  applied:", x)
    for x in passed: print("  do not apply:", x)
    for x in pushed: print("  pushed:", x)
    for x in skipped: print("  skipped:", x)
    print("HANDLED prepare-log ids:", json.dumps(handled_by["prepare"]))
    print("HANDLED apply-log ids:", json.dumps(handled_by["apply"]))

if __name__ == "__main__":
    main()
