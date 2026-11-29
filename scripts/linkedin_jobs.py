#!/usr/bin/env python3
"""LinkedIn jobs: read LinkedIn search results cheaply, then dedupe and filter them.
Idea credited to Mariia Bubley (https://www.linkedin.com/in/mariia-bubley-02b681b6/): deterministic filtering first,
AI judgment only on what survives.

Usage:
  python3 scripts/linkedin_jobs.py --js
    Prints the browser snippet. The agent runs it on each linkedin.com/jobs/search-results/ page from
    companies/linkedin-searches.txt (in a browser it controls, e.g. Claude's built-in browser) and gets one short line
    per job: id<TAB>title<TAB>company<TAB>location<TAB>posted. About 2.5K tokens for 25 jobs, versus ~25K for one
    alert email. LinkedIn changes its page code from time to time, so the snippet may need upkeep.
  python3 scripts/linkedin_jobs.py <jobs.tsv> [--mark]
    jobs.tsv: the snippet's lines (several searches can be pasted into one file; duplicates are fine).
    Prints new candidates (never seen before, not in pipeline.csv, passing companies/sweep-filters.txt), then a Backlog
    section for companies with 2+ recent applications. --mark records every input job ID in plan/linkedin-seen.json so
    it never comes back. No AI, no network."""
import collections, csv, datetime, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEEN = ROOT / "plan" / "linkedin-seen.json"
TODAY = datetime.date.today()
sys.path.insert(0, str(ROOT / "scripts"))
import agency_config as ac

EXTRACTOR = r"""// LinkedIn job search -> one line per job: id \t title \t company \t location \t posted
(async () => {
  // scroll the results list so lazy cards load
  for (let i = 0; i < 6; i++) {
    const list = [...document.querySelectorAll('div[componentkey^="job-card-component-ref-"]')].pop();
    if (list) list.scrollIntoView(); await new Promise(r => setTimeout(r, 700));
  }
  const seen = new Set(), out = [];
  for (const c of document.querySelectorAll('div[componentkey^="job-card-component-ref-"]')) {
    const id = c.getAttribute("componentkey").replace("job-card-component-ref-", "");
    if (seen.has(id)) continue; seen.add(id);
    let L = c.innerText.split("\n").map(s => s.trim()).filter(Boolean)
      .filter(s => !/^Selected,|\(Verified job\)$|^Promoted|benefits?$|^Easy Apply$|^Viewed$|^Actively reviewing|^\d+ (connection|company alum)/i.test(s));
    L = L.filter((s, i) => s !== L[i - 1]);
    const posted = (L.find(s => /ago$/.test(s)) || "").replace(/^(Re)?[Pp]osted /, "");
    const rest = L.filter(s => !/ago$/.test(s));
    out.push([id, rest[0] || "", rest[1] || "", rest[2] || "", posted].join("\t"));
  }
  return out.join("\n");
})()
"""

def ckey(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())
def tkey(s): return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())).strip()

F = ac.filters()
TITLE, EXCL = ac.pattern(F.get("keep titles")), ac.pattern(F.get("drop titles"))
LOCAL = ac.pattern(F.get("hybrid or on-site ok in"))   # None = remote only from LinkedIn (no local area set)
SKIP = {ckey(l) for l in F.get("skip companies", [])} | {ckey(l) for l in F.get("skip linkedin companies", [])}
SETTINGS = ac.settings(F)

def main():
    args = sys.argv[1:]
    if "--js" in args: print(EXTRACTOR.strip()); return
    if not args or args[0].startswith("-"): sys.exit(__doc__)
    jobs, ids = [], set()
    for line in pathlib.Path(args[0]).read_text(encoding="utf-8").splitlines():
        f = (line.split("\t") + [""] * 5)[:5]
        if not f[0].strip().isdigit() or f[0] in ids: continue
        ids.add(f[0]); jobs.append(dict(zip(["id", "title", "company", "loc", "posted"], [x.strip() for x in f])))
    seen = json.loads(SEEN.read_text()) if SEEN.exists() else {}
    rows = list(csv.DictReader(open(ROOT / "pipeline.csv", encoding="utf-8")))
    pipe_text = (ROOT / "pipeline.csv").read_text(encoding="utf-8")
    pipe_ct, recent = set(), collections.Counter()
    window = TODAY - datetime.timedelta(days=SETTINGS["backlog window days"])
    for r in rows:
        k = ckey(re.sub(r"\(.*?\)", "", r["company"]))
        pipe_ct.add((k, tkey(r["role"])))
        try: d = datetime.date.fromisoformat(r.get("date_applied") or "")
        except ValueError: d = None
        if r["stage"] in {"applied", "recruiter-screen", "interviewing", "final", "offer"} and d and d >= window: recent[k] += 1
    dropped, new, backlog = collections.Counter(), [], []
    for j in jobs:
        if j["id"] in seen: dropped["seen before"] += 1; continue
        if j["id"] in pipe_text or (ckey(j["company"]), tkey(j["title"])) in pipe_ct: dropped["already in pipeline"] += 1; continue
        if ckey(j["company"]) in SKIP: dropped["skipped company"] += 1; continue
        if (TITLE and not TITLE.search(j["title"])) or (EXCL and EXCL.search(j["title"])): dropped["title"] += 1; continue
        local = bool(LOCAL and LOCAL.search(j["loc"]))
        if not local and not re.search(r"\(remote\)|\bremote\b", j["loc"], re.I): dropped["not remote, outside your area"] += 1; continue
        if re.search(r"\((hybrid|on-site)\)", j["loc"], re.I) and not local: dropped["hybrid/on-site outside your area"] += 1; continue
        line = f"{j['id']} | {j['title']} | {j['company']} | {j['loc']} | {j['posted']} | https://www.linkedin.com/jobs/view/{j['id']}/"
        (backlog if recent[ckey(j["company"])] >= 2 else new).append(line)
    for l in new: print(l)
    if backlog:
        print(f"\n## Backlog: companies with 2+ applications in the last {SETTINGS['backlog window days']} days")
        for l in backlog: print(l)
    print(f"\n{len(jobs)} LinkedIn jobs in, {len(new)} new candidates, {len(backlog)} in backlog. "
          + ("Filtered out: " + ", ".join(f"{v} {k}" for k, v in dropped.most_common()) if dropped else ""), file=sys.stderr)
    if "--mark" in args:
        for j in jobs: seen.setdefault(j["id"], {"first_seen": TODAY.isoformat(), "title": j["title"], "company": j["company"]})
        SEEN.write_text(json.dumps(seen, indent=0, sort_keys=True) + "\n")
        print(f"marked {len(jobs)} job IDs as seen ({len(seen)} total) in {SEEN.relative_to(ROOT)}", file=sys.stderr)

if __name__ == "__main__":
    main()
