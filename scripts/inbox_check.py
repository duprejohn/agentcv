#!/usr/bin/env python3
"""Inbox status check: match application emails to pipeline.csv and propose status updates.
Inspired by Mariia Bubley's job-search agent setup (https://www.linkedin.com/in/mariia-bubley-02b681b6/).

How it's used ("check my inbox"):
  1. The agent searches the user's email (Gmail or another connected inbox) since the last check (date in plan/inbox-state.json), using subject/snippet views only
     (no full bodies), and writes one line per email to a TSV: date<TAB>sender<TAB>subject<TAB>snippet.
  2. python3 scripts/inbox_check.py <emails.tsv> [--since YYYY-MM-DD]
     Matches each email to an open pipeline row (company name in sender/subject/snippet, then role words to pick the
     right row), classifies it (rejection / interview / recruiter reply / confirmation / other) with plain keyword rules,
     and writes reports/inbox-<today>.md: a proposal table. It never edits pipeline.csv.
  3. The user approves; the agent applies the updates, logs them, and the check date is saved with --save-state.
No AI in this script: matching and classification are deterministic and editable below."""
import csv, datetime, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = ROOT / "plan" / "inbox-state.json"
OPEN = {"applied", "recruiter-screen", "interviewing", "final", "offer", "shortlisted", "sourced"}

# Keyword rules (edit freely). First match wins, in this order.
RULES = [
    ("rejection", r"not (to )?mov(e|ing) forward|move forward with other|moving forward with other|other candidates|decided (not )?to (move|pursue|proceed)|different direction|no longer (considering|being considered)|position has been filled|(have|has) filled (this|the) (position|role)|role has been filled|will not be (moving|proceeding)|not selected|unfortunately, (it'?s|we)|not a match|elected to move forward"),
    ("interview", r"interview|schedul|availability|next step|phone screen|chat with|meet with|calendar invite|invitation:|new event:|calendly|booked a time|has scheduled"),
    ("confirmation", r"thank(s| you) for (your )?(applying|application|submitting|your interest)|application (received|submitted)|we('ve| have) received your application|received your application"),
    ("recruiter", r"recruit|opportunit|your background|your profile|role at|position at"),
]

def norm(s): return re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower())

def company_keys(name):
    """'Code for America (nonprofit)' -> ['code for america']; 'Spring Health (Alma)' -> ['spring health', 'alma']."""
    parts = re.split(r"[()/]", name)
    keys = []
    for p in parts:
        k = norm(p).strip()
        k = re.sub(r"\b(top priority|nonprofit|contract|inc|llc|the)\b", "", k).strip()
        if len(k) >= 3: keys.append(re.sub(r"\s+", " ", k))
    # also the distinctive first word ("Sword Health" -> "sword") so short sender names still match
    GENERIC = {"health", "care", "the", "new", "city", "office", "group", "open", "global", "first", "united", "american", "national"}
    for k in list(keys):
        first = k.split()[0]
        if len(first) >= 4 and first not in GENERIC and first not in keys: keys.append(first)
        # the name run together, as in email domains ("Maven Clinic" -> "mavenclinic", matching @mavenclinic.com)
        if " " in k and k.replace(" ", "") not in keys: keys.append(k.replace(" ", ""))
    return keys

def classify(text):
    t = text.lower()
    for label, pat in RULES:
        if re.search(pat, t): return label
    return "other"

def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    tsv = pathlib.Path(args[0])
    since = args[args.index("--since") + 1] if "--since" in args else None
    rows = list(csv.DictReader(open(ROOT / "pipeline.csv", encoding="utf-8")))
    live = rows  # match against every row; closed rows show as "already recorded"
    emails = []
    for line in tsv.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"): continue
        f = (line.split("\t") + ["", "", "", ""])[:4]
        if since and f[0] < since: continue
        emails.append({"date": f[0], "sender": f[1], "subject": f[2], "snippet": f[3]})
    out, unmatched = [], []
    for e in emails:
        hay = norm(" ".join([e["sender"], e["subject"], e["snippet"]]))
        cands = [r for r in live if any(re.search(r"\b" + re.escape(k) + r"\b", hay) for k in company_keys(r["company"]))]
        kind = classify(e["subject"] + " " + e["snippet"])
        if not cands:
            unmatched.append((e, kind)); continue
        # pick the row whose role words best match the email
        def score(r):
            words = [w for w in norm(r["role"]).split() if len(w) > 3 and w not in {"senior", "product", "manager", "director", "staff", "lead", "principal"}]
            hit = sum(1 for w in words if re.search(r"\b" + w + r"\b", hay))
            return (hit, r["stage"] in OPEN)
        cands.sort(key=score, reverse=True)
        best = cands[0]; sure = len(cands) == 1 or score(cands[0]) > score(cands[1])
        prop = {"rejection": "rejected", "interview": "recruiter-screen (confirm)", "confirmation": "no change", "recruiter": "check", "other": "check"}[kind]
        if best["stage"] in {"rejected", "passed", "withdrawn", "declined"}: prop = "already recorded"
        if kind == "interview" and best["stage"] in {"recruiter-screen", "interviewing", "final"}: prop = "no change (already in process)"
        out.append((e, kind, best, sure, prop))
    today = datetime.date.today().isoformat()
    lines = [f"# Inbox check · {today}", f"Emails reviewed: {len(emails)}{' since ' + since if since else ''}. Matched: {len(out)}. Unmatched: {len(unmatched)}.",
             "Proposals only: nothing in pipeline.csv changes until you approve.", "",
             "| Date | id | Company · role | Now | Email says | Proposed | Subject |", "|---|---|---|---|---|---|---|"]
    order = {"rejection": 0, "interview": 1, "recruiter": 2, "other": 3, "confirmation": 4}
    for e, kind, r, sure, prop in sorted(out, key=lambda x: (order[x[1]], x[0]["date"])):
        flag = "" if sure else " (role uncertain)"
        lines.append(f"| {e['date']} | {r['id']} | {r['company']} · {r['role'][:50]}{flag} | {r['stage']} | {kind} | {prop} | {e['subject'][:70]} |")
    if unmatched:
        lines += ["", "## Not matched to an open pipeline row", "| Date | Sender | Subject | Email says |", "|---|---|---|---|"]
        lines += [f"| {e['date']} | {e['sender']} | {e['subject'][:70]} | {k} |" for e, k in unmatched]
    rep = ROOT / "reports" / f"inbox-{today}.md"
    rep.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {rep.relative_to(ROOT)}: {len(out)} matched, {len(unmatched)} unmatched")
    if "--save-state" in args:
        STATE.write_text(json.dumps({"last_check": today}, indent=1) + "\n")
        print(f"saved last_check={today} to {STATE.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
