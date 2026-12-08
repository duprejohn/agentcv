#!/usr/bin/env python3
"""Data for the dashboard's step pages: Prepare (prepare.html), Apply (apply.html) and Follow-ups (followups.html).
Called by build_dashboard.py as DATA.work; run alone to print a summary.

- kits: every shortlisted role with a kit in applications/1-upcoming/<platform>/ (on-hold excluded). Each carries what
  the Apply card needs (link, salary, portal, files, gaps from apply-kit.md), a review packet from changelog.md (resume
  changes with reasons, the "Say it out loud" list, stories behind the top bullets) and its review status from
  plan/kit-reviews.json ("approved" | "changes" with a note | missing = not reviewed yet). Kits appear on Prepare until
  approved and on Apply until sent; review is recommended, never required.
- build: shortlisted roles with no kit (holds excluded), with gaps pulled from the screening notes in pipeline.csv.
  Roles found in the last BACKLOG_DAYS days are "recent"; older ones show in a collapsed backlog.
- pushes: times the user pushed each kit to a later Apply batch (plan/apply-pushes.json).
- done: the last 8 application dates in applications/2-submitted/, each role's current stage.
- followups: applied roles with a next_action_due, for the Follow-ups page.
Sorting happens on the page: priority = days left on the SLA minus 2 per fit point above 3."""
import csv, datetime, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLAT = {"ashby": "Ashby", "greenhouse": "Greenhouse", "lever": "Lever", "paylocity": "Paylocity", "linkedin": "LinkedIn Easy Apply",
        "wheel-of-pain": "Account portal", "rippling": "Rippling", "silkroad": "SilkRoad", "recruiter": "Via recruiter"}
SLA_DAYS = 5
BACKLOG_DAYS = 14
GAPWORDS = re.compile(r"\b(gap|gaps|never|lacks?|stretch|below|new domain|not product|must be confirmed|verify|check pay|cap)\b", re.I)

def _bold(t): return re.sub(r"\*\*", "", t or "").strip()

def _changes(txt):
    items, cuts = [], {}
    for line in txt.splitlines():
        if not line.startswith("| **"): continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(cells) < 3: continue
        m = re.match(r"\*\*(.+?)\*\*", cells[0])
        if not m: continue
        label, after, why = m.group(1), cells[1], cells[2]
        if label.endswith("bullet cut for length"):
            role = label.replace(": bullet cut for length", "")
            if role in cuts: items[cuts[role]]["n"] += 1; continue
            cuts[role] = len(items); items.append({"what": role, "n": 1, "why": why, "cut": True}); continue
        if label in ("Tagline", "Headline"): items.append({"what": label, "now": _bold(re.sub(r"<br>.*", "", after)), "why": why})
        elif label == "Summary": items.append({"what": "Summary rewritten", "why": why})
        elif label.endswith("bullet order"): items.append({"what": label.replace(": bullet order", "") + ": bullets reordered", "why": why})
        else: items.append({"what": label, "why": why})
    for it in items:
        if it.pop("cut", False): n = it.pop("n"); it["what"] += f": {n} bullet{'s' if n > 1 else ''} cut for length"
    num = lambda pat: int(m.group(1)) if (m := re.search(pat, txt)) else 0
    return {"items": items, "flagged": num(r"\*\*(\d+) flagged\*\*"), "nostory": num(r"\*\*(\d+) bullets? without a story\*\*"),
            "missing": txt.count("NEEDS A REASON")}

def _section(txt, title):
    m = re.search(r"## " + re.escape(title) + r"\n(.*?)(\n## |\Z)", txt, re.S)
    return m.group(1) if m else ""

def _review(txt):
    say = []
    for line in _section(txt, "Say it out loud").splitlines():
        x = re.match(r"- \[ \] (.+)", line)
        if x:
            k, _, v = x.group(1).partition(": ")
            say.append({"k": k, "v": v or x.group(1), "flag": "resume-speak" in line.lower() or "⚠" in line})
    stories, role = [], None
    lines = _section(txt, "Stories behind the top bullets").splitlines()
    for i, line in enumerate(lines):
        h = re.fullmatch(r"\*\*(.+?)\*\*", line.strip())
        if h: role = h.group(1); continue
        if line.startswith("- ") and role:
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            st = re.search(r"Story: \*(.+?)\*", nxt)
            stories.append({"role": role, "bullet": line[2:], "story": re.sub(r"\s*\(.*?\)\s*$", "", st.group(1)) if st else ""})
    return {"say": say, "stories": stories}

def _checks(txt):
    """The "## Resume checks" section of changelog.md (scripts/resume_checks.py), for the Prepare page. None if absent."""
    sec = _section(txt, "Resume checks")
    if not sec.strip(): return None
    m = re.search(r"\*\*Checks:\*\*\s*(.+)", sec)
    summary = re.sub(r"\s*·\s*\*\*\d+ to look at\*\*", "", m.group(1)) if m else ""
    look = re.search(r"\*\*(\d+) to look at\*\*", sec)
    groups, cur = [], None
    for line in sec.splitlines():
        if line.startswith("### "):
            cur = {"title": line[4:].strip(), "items": []}; groups.append(cur); continue
        if cur is None or not line.strip(): continue
        sub = line.startswith("  ")
        text = re.sub(r"^\s*-\s*(\[ \]\s*)?", "", line).replace("**", "").replace("`", "").strip("_ ")
        if text: cur["items"].append({"t": text, "sub": sub})
    return {"summary": summary, "look": int(look.group(1)) if look else 0, "groups": groups}

def _gaps_from_notes(notes):
    sents = re.split(r"(?<=\.)\s+", notes or "")
    exp = [re.sub(r"^\s*Gaps?:\s*", "", x) for x in sents if re.match(r"\s*Gaps?:", x)]
    if exp: return " ".join(exp)
    return " ".join(x for x in sents if GAPWORDS.search(x) and "check-in" not in x)

def _days(a, b):
    try: return (b - datetime.date.fromisoformat(a[:10])).days
    except ValueError: return 0

def build(today=None):
    today = today or datetime.date.today()
    pipe = {r["id"].zfill(3): r for r in csv.DictReader(open(ROOT / "pipeline.csv", encoding="utf-8")) if r.get("id")}
    load = lambda f: json.loads((ROOT / f).read_text()) if (ROOT / f).exists() else {}
    pushes, reviews = load("plan/apply-pushes.json"), load("plan/kit-reviews.json")
    kits = []
    up = ROOT / "applications/1-upcoming"
    for pdir in sorted(p for p in up.iterdir() if p.is_dir() and p.name != "on-hold") if up.exists() else []:
        for d in sorted(pdir.glob("[0-9][0-9][0-9]-*")):
            pid = d.name[:3]; p = pipe.get(pid)
            if not d.is_dir() or not p or p["stage"] != "shortlisted": continue
            kit = (d / "apply-kit.md").read_text(encoding="utf-8") if (d / "apply-kit.md").exists() else ""
            log = (d / "changelog.md").read_text(encoding="utf-8") if (d / "changelog.md").exists() else ""
            m = re.search(r"\*\*Apply:\*\*\s*(\S+)", kit); link = m.group(1) if m else p["link"]
            if not link.startswith("http"): link = p["link"]
            sal = re.search(r"Salary \(if asked\):\*\*\s*(.+)", kit)
            port = re.search(r"\*\*Apply:\*\*[^\n]*?\(([^)]*)\)", kit)
            gaps = re.search(r"\*\*Gaps:\*\*\s*(.+)", kit)
            files = [f for f in ("resume.pdf", "cover-letter.pdf", "resume-workday.docx", "experience-paragraphs.txt", "experience-paste.txt") if (d / f).exists()]
            rv = reviews.get(pid) or {}
            kits.append({"id": pid, "company": p["company"], "role": p["role"], "fit": int(p["fit"] or 0),
                         "platform": PLAT.get(pdir.name, pdir.name.replace("-", " ").title()),
                         "portal": _bold(port.group(1)) if port else PLAT.get(pdir.name, ""), "pay": p["comp_range"], "location": p["location"],
                         "link": link, "salary": _bold(sal.group(1)) if sal else "", "gaps": _bold(gaps.group(1)) if gaps else _gaps_from_notes(p["notes"]),
                         "files": files, "kit": str(d.relative_to(ROOT)), "found": p["date_found"][:10],
                         "age": max(0, _days(p["date_found"], today)), "pushes": int(pushes.get(pid, 0)),
                         "changes": _changes(log) if log else None, "checks": _checks(log) if log else None, "review": _review(log) if log else {"say": [], "stories": []},
                         "reviewed": rv.get("status", ""), "review_note": rv.get("note", "")})
    have = {k["id"] for k in kits}
    on_hold = {d.name[:3] for d in (up / "on-hold").glob("[0-9][0-9][0-9]-*")} if (up / "on-hold").exists() else set()
    tobuild = []
    for pid, p in pipe.items():
        if p["stage"] != "shortlisted" or pid in have or pid in on_hold or p.get("track") == "contract": continue
        if p["next_action"].startswith("Hold"): continue
        age = max(0, _days(p["date_found"], today))
        tobuild.append({"id": pid, "company": p["company"], "role": p["role"], "fit": int(p["fit"] or 0), "pay": p["comp_range"],
                        "location": p["location"], "link": p["link"], "found": p["date_found"][:10], "age": age,
                        "recent": age <= BACKLOG_DAYS, "note": p["next_action"], "screen": p["notes"], "gaps": _gaps_from_notes(p["notes"])})
    done = []
    sub = ROOT / "applications/2-submitted"
    for dd in (sorted((p for p in sub.iterdir() if p.is_dir()), reverse=True)[:8] if sub.exists() else []):
        items = [{"id": k.name[:3], "company": pipe[k.name[:3]]["company"], "role": pipe[k.name[:3]]["role"], "stage": pipe[k.name[:3]]["stage"]}
                 for k in sorted(dd.iterdir()) if k.is_dir() and k.name[:3] in pipe]
        if items: done.append({"date": dd.name, "items": items})
    fu = []
    for pid, p in pipe.items():
        if p["stage"] not in ("applied", "recruiter-screen", "interviewing", "final") or not p["next_action_due"]: continue
        fu.append({"id": pid, "company": p["company"], "role": p["role"], "stage": p["stage"], "applied": p["date_applied"][:10],
                   "last": (p["last_contact"] or p["date_applied"])[:10], "due": p["next_action_due"][:10], "next": p["next_action"],
                   "silent": _days(p["last_contact"] or p["date_applied"], today) if (p["last_contact"] or p["date_applied"]) else None,
                   "fit": int(p["fit"] or 0), "link": p["link"]})
    fu.sort(key=lambda x: (x["due"], x["id"]))
    return {"sla_days": SLA_DAYS, "backlog_days": BACKLOG_DAYS, "kits": kits, "build": tobuild, "done": done, "followups": fu}

if __name__ == "__main__":
    w = build()
    print(f'{len(w["kits"])} kits ({sum(1 for k in w["kits"] if k["reviewed"] == "approved")} approved); '
          f'{len(w["build"])} to build ({sum(1 for b in w["build"] if b["recent"])} recent); {len(w["followups"])} follow-ups; {len(w["done"])} done dates')
