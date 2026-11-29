#!/usr/bin/env python3
"""Apply filter edits the user queued from the dashboard's Search criteria panel.
The page turns a plain-English request into one structured edit (with Claude, in-page) and, once the user confirms, saves it
to the artifact's `filter-edits` collection: {id, group, section, op, value, old, key, summary, at}.
The agent reads that collection with ArtifactData `list`, saves it as JSON, and runs:
  python3 scripts/apply_filter_edits.py <filter-edits.json> [--dry-run]
Only companies/sweep-filters.txt is ever changed, and only the sections in ALLOWED. Ops:
  add      append `value` as a line in `section` (skipped if already there, case-insensitive)
  remove   delete lines in `section` equal to `value` (case-insensitive)
  replace  change line `old` to `value` in `section`
  set      in [settings], set `key: value` (key must already exist)
Applied edit ids go to plan/filter-edits-applied.json so they're never applied twice; the agent then deletes them from
the collection. Prints one line per edit. Idea credited to Mariia Bubley (https://www.linkedin.com/in/mariia-bubley-02b681b6/)."""
import datetime, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "companies" / "sweep-filters.txt"
DONE = ROOT / "plan" / "filter-edits-applied.json"
ALLOWED = {"profile roles", "profile levels", "profile industries", "profile where", "profile pay target", "profile avoid",
           "keep titles", "drop titles", "locations ok", "drop locations", "always keep locations", "hybrid or on-site ok in",
           "skip companies", "skip linkedin companies", "settings", "workday terms", "count every application"}
SETTING_KEYS = {"max age days", "pay floor", "backlog window days"}

def edits(raw):
    if isinstance(raw, dict): raw = raw.get("docs") or raw.get("documents") or raw.get("items") or []
    out = []
    for d in raw:
        b = d.get("data", d) if isinstance(d, dict) else {}
        if isinstance(b, dict) and b.get("id") and b.get("op"): out.append(b)
    return sorted(out, key=lambda e: e.get("at", ""))

def bounds(lines, sec):
    """(start, end) line indexes of a section's body; None if missing."""
    hdr = f"[{sec}]"
    for i, l in enumerate(lines):
        if l.strip().lower() == hdr:
            j = i + 1
            while j < len(lines) and not (lines[j].strip().startswith("[") and lines[j].strip().endswith("]")): j += 1
            while j > i + 1 and not lines[j - 1].strip(): j -= 1  # keep the blank line before the next header
            return i + 1, j
    return None

def apply(lines, e):
    sec = (e.get("section") or "").strip().lower(); op = e.get("op"); val = (e.get("value") or "").strip()
    if sec not in ALLOWED: return f"refused: section [{sec}] isn't editable from the dashboard"
    if "\n" in val or len(val) > 200: return "refused: value must be one short line"
    b = bounds(lines, sec)
    if not b:
        if op != "add": return f"skipped: section [{sec}] not found"
        lines += ["", f"[{sec}]", val]; return f"added [{sec}] section with '{val}'"
    s, t = b
    body = [l.strip().lower() for l in lines[s:t]]
    if op == "set":
        key = (e.get("key") or "").strip().lower()
        if sec != "settings" or key not in SETTING_KEYS or not re.fullmatch(r"\d[\d,]*", val): return "refused: set needs a known setting and a number"
        for i in range(s, t):
            if lines[i].strip().lower().startswith(key + ":"): lines[i] = f"{key}: {val.replace(',', '')}"; return f"set {key} to {val}"
        return f"skipped: setting '{key}' not found"
    if op == "add":
        if val.lower() in body: return f"skipped: '{val}' already in [{sec}]"
        lines.insert(t, val); return f"added '{val}' to [{sec}]"
    if op == "remove":
        keep = [l for l in lines[s:t] if l.strip().lower() != val.lower()]
        if len(keep) == t - s: return f"skipped: '{val}' not in [{sec}]"
        lines[s:t] = keep; return f"removed '{val}' from [{sec}]"
    if op == "replace":
        old = (e.get("old") or "").strip().lower()
        for i in range(s, t):
            if lines[i].strip().lower() == old: lines[i] = val; return f"changed '{e.get('old')}' to '{val}' in [{sec}]"
        return f"skipped: '{e.get('old')}' not in [{sec}]"
    return f"refused: unknown op '{op}'"

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    done = json.loads(DONE.read_text()) if DONE.exists() else {}
    lines = FILE.read_text(encoding="utf-8").splitlines()
    for e in edits(json.loads(pathlib.Path(sys.argv[1]).read_text())):
        if e["id"] in done: print(f"{e['id']}: already applied"); continue
        msg = apply(lines, e)
        print(f"{e['id']}: {msg} ({e.get('summary', '')})")
        if not msg.startswith(("refused", "skipped")) or "already in" in msg:
            done[e["id"]] = {"summary": e.get("summary", ""), "result": msg, "applied": datetime.date.today().isoformat()}
    if "--dry-run" in sys.argv: print("dry run: nothing written"); return
    FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    DONE.write_text(json.dumps(done, indent=1, sort_keys=True) + "\n")

if __name__ == "__main__":
    main()
