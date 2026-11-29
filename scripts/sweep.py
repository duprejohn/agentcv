#!/usr/bin/env python3
"""Scan every verified job board in companies/ats-boards.json (Greenhouse, Lever, Ashby public APIs + Workday) and print
roles that match your targets and aren't already in pipeline.csv.
Usage: python3 scripts/sweep.py [--all]   (--all also shows roles already in the pipeline)
Filters and settings live in companies/sweep-filters.txt (a plain list you can edit; see the comments in it). Without
that file, the older "search" patterns in profile/config.json are used. No AI: everything here is deterministic.
Checks, in order: title keep/drop words, skipped companies, location, real workplace type (Ashby/Lever report it: hybrid
or on-site roles must be in a place listed under [hybrid or on-site ok in], if that list has anything), posting age,
posted pay floor, already in the pipeline (by link, or by company + title so reposts don't resurface). Roles at
companies with 2+ applications in the backlog window are listed under "Backlog" (not hidden) so you can come back to
them when a slot frees up.
Tighter filters and the backlog are credited to Mariia Bubley (https://www.linkedin.com/in/mariia-bubley-02b681b6/).
Screen the output by hand: fit-score honestly, then add fit 3+ rows to pipeline.csv. Boards that block scripts go in
board-checks.md and get checked by hand."""
import collections, concurrent.futures as cf, csv, datetime, json, pathlib, re, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "companies/ats-boards.json").read_text(encoding="utf-8"))
TODAY = datetime.date.today()

sys.path.insert(0, str(ROOT / "scripts"))
import agency_config as ac
_search = ac.load()["search"]          # older settings in profile/config.json (fallback)
_f = ac.filters()                      # companies/sweep-filters.txt
SETTINGS = ac.settings(_f)
FILTERS = ac.FILTERS
TITLE = ac.pattern(_f.get("keep titles")) or (re.compile(_search["title"], re.I) if _search["title"].strip() else None)
EXCL = ac.pattern(_f.get("drop titles")) or re.compile(_search["exclude"] or r"(?!x)x", re.I)
LOC = (re.compile("|".join(f"(?:{p})" for p in [ac.pattern(_f["locations ok"]).pattern, "^$"]), re.I)
       if _f.get("locations ok") else re.compile(_search["location"] or ".", re.I))
DROPLOC, KEEPLOC = ac.pattern(_f.get("drop locations")), ac.pattern(_f.get("always keep locations"))
LOCAL = ac.pattern(_f.get("hybrid or on-site ok in"))   # None = hybrid/on-site anywhere is fine
SKIP = {l.lower() for l in _f.get("skip companies", [])}
WORKDAY_TERMS = _f.get("workday terms") or _search.get("workday_terms") or []
if TITLE is None:
    sys.exit("No job-title filter yet. Add target title words under [keep titles] in companies/sweep-filters.txt "
             "(your agent does this after the targets interview).")

def loc_ok(loc):
    loc = loc or ""
    if not LOC.search(loc): return False
    if DROPLOC and DROPLOC.search(loc) and not (KEEPLOC and KEEPLOC.search(loc)): return False
    return True

def get(url, data=None):
    try:
        req = urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except Exception:
        return None

def pay_max(text):
    """'$214K – $246K' -> 246000; '$155,000' -> 155000; None if no dollar figures."""
    nums = []
    for m in re.finditer(r"\$\s?([\d,.]+)\s?([kK])?", text or ""):
        try: v = float(m.group(1).replace(",", ""))
        except ValueError: continue
        nums.append(v * 1000 if m.group(2) else v)
    nums = [n for n in nums if n >= 20000]
    return int(max(nums)) if nums else None

def iso_date(s):
    try: return datetime.date.fromisoformat((s or "")[:10])
    except ValueError: return None

def job(slug, title, loc, url, pay="", wt="", posted=None, paymax=None):
    return {"slug": slug, "title": title, "loc": loc or "", "url": url, "pay": pay, "wt": (wt or "").lower(),
            "posted": posted, "paymax": paymax if paymax is not None else pay_max(pay)}

def scan(b):
    ats, s = b["ats"], b["slug"]
    if ats == "greenhouse":
        d = get(f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs") or {}
        return [job(s, j["title"], j["location"]["name"], j["absolute_url"],
                    posted=iso_date(j.get("first_published") or j.get("updated_at"))) for j in d.get("jobs", [])]
    if ats == "lever":
        d = get(f"https://api.lever.co/v0/postings/{s}?mode=json")
        if not isinstance(d, list): return []
        out = []
        for j in d:
            sr = j.get("salaryRange") or {}
            pay = f"${sr['min']:,}–${sr['max']:,}" if sr.get("min") and sr.get("max") else ""
            posted = datetime.date.fromtimestamp(j["createdAt"] / 1000) if j.get("createdAt") else None
            out.append(job(s, j["text"], j.get("categories", {}).get("location", ""), j["hostedUrl"], pay, j.get("workplaceType", ""), posted))
        return out
    d = get(f"https://api.ashbyhq.com/posting-api/job-board/{s}?includeCompensation=true") or {}
    return [job(s, j["title"], (j.get("location") or "") + (" (remote)" if j.get("isRemote") else ""), j["jobUrl"],
                ((j.get("compensation") or {}).get("compensationTierSummary") or "").split("•")[0].strip(),
                j.get("workplaceType", ""), iso_date(j.get("publishedAt"))) for j in d.get("jobs", [])]

def workday(w):
    out = []
    for text in WORKDAY_TERMS:
        d = get(f"https://{w['tenant']}.{w['wd']}.myworkdayjobs.com/wday/cxs/{w['tenant']}/{w['site']}/jobs",
                json.dumps({"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": text}).encode()) or {}
        for j in d.get("jobPostings", []):
            p = (j.get("postedOn") or "").lower(); days = 0 if "today" in p else 1 if "yesterday" in p else None
            m = re.search(r"(\d+)\+?\s*days", p)
            if m: days = int(m.group(1)) + (1 if "+" in p else 0)
            out.append(job(w["tenant"], j["title"], j.get("locationsText", ""),
                           f"https://{w['tenant']}.{w['wd']}.myworkdayjobs.com/{w['site']}{j['externalPath']}",
                           posted=TODAY - datetime.timedelta(days=days) if days is not None else None))
    return out

# --- pipeline lookups: links, company+title, and recent applications per company ---
def ckey(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())
def tkey(s): return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())).strip()
def link_slug(link):
    m = re.search(r"(?:ashbyhq\.com|greenhouse\.io|lever\.co)/(?:v1/boards/)?([\w-]+)", link or "")
    return ckey(m.group(1)) if m else ""
rows = list(csv.DictReader(open(ROOT / "pipeline.csv", encoding="utf-8")))
pipe_links = (ROOT / "pipeline.csv").read_text(encoding="utf-8").lower()
pipe_ct = set()
recent = collections.Counter()
APPLIED = {"applied", "recruiter-screen", "interviewing", "final", "offer"}
window = TODAY - datetime.timedelta(days=SETTINGS["backlog window days"])
for r in rows:
    keys = {k for k in (ckey(re.sub(r"\(.*?\)", "", r["company"])), link_slug(r["link"])) if k}
    for k in keys: pipe_ct.add((k, tkey(r["role"])))
    d = iso_date(r.get("date_applied"))
    if r["stage"] in APPLIED and d and d >= window:
        for k in keys: recent[k] += 1

boards = [(ind, b) for ind, bs in cfg["industries"].items() for b in bs]
results = []
with cf.ThreadPoolExecutor(32) as ex:
    for (ind, b), jobs in zip(boards, ex.map(lambda x: scan(x[1]), boards)):
        results += [dict(j, ind=ind) for j in jobs]
    for w, jobs in zip(cfg.get("workday", []), ex.map(workday, cfg.get("workday", []))):
        results += [dict(j, ind="workday: " + w["company"]) for j in jobs]

dropped = collections.Counter()
seen, shown, backlog = set(), [], []
oldest = TODAY - datetime.timedelta(days=SETTINGS["max age days"])
for j in sorted(results, key=lambda x: (x["ind"], x["slug"], x["title"])):
    key = (j["slug"], j["title"].lower())
    if key in seen: continue
    seen.add(key)
    if not TITLE.search(j["title"]) or EXCL.search(j["title"]): continue  # title filters (not counted: most jobs)
    if j["slug"].lower() in SKIP: dropped["skipped company"] += 1; continue
    if not loc_ok(j["loc"]): dropped["location"] += 1; continue
    # Real workplace type: Ashby/Lever report it; otherwise read "hybrid"/"on-site" from the location text.
    if j["wt"]: off_site = j["wt"] in {"hybrid", "onsite", "on-site"}
    else: off_site = bool(re.search(r"\bhybrid\b|\bon-?site\b|\bin[- ]office\b", j["loc"], re.I)) and not re.search(r"remote", j["loc"], re.I)
    if off_site and LOCAL and not LOCAL.search(j["loc"]): dropped["hybrid/on-site outside your area"] += 1; continue
    if j["posted"] and j["posted"] < oldest: dropped[f"older than {SETTINGS['max age days']} days"] += 1; continue
    if SETTINGS["pay floor"] and j["paymax"] and j["paymax"] < SETTINGS["pay floor"]: dropped[f"pay under ${SETTINGS['pay floor']:,}"] += 1; continue
    if "--all" not in sys.argv:
        if j["url"].lower() in pipe_links: dropped["already in pipeline (link)"] += 1; continue
        if (ckey(j["slug"]), tkey(j["title"])) in pipe_ct: dropped["already in pipeline (repost)"] += 1; continue
    wt = f" [{j['wt']}]" if j["wt"] else ""
    age = f" · posted {j['posted'].isoformat()}" if j["posted"] else ""
    line = f"{j['ind']} | {j['slug']} | {j['title']} | {j['loc']}{wt} | {j['pay']} | {j['url']}{age}"
    (backlog if recent[ckey(j["slug"])] >= 2 else shown).append(line)

for l in shown: print(l)
if backlog:
    print(f"\n## Backlog: companies with 2+ applications in the last {SETTINGS['backlog window days']} days (revisit when a slot frees up)")
    for l in backlog: print(l)
print(f"\n{len(boards)} boards scanned, {len(results)} jobs, {len(shown)} candidate roles shown, {len(backlog)} in backlog"
      + (f" (filters: {FILTERS.relative_to(ROOT)})" if FILTERS.exists() else " (filters: profile/config.json)"), file=sys.stderr)
if dropped:
    print("Filtered out: " + ", ".join(f"{v} {k}" for k, v in dropped.most_common()), file=sys.stderr)
