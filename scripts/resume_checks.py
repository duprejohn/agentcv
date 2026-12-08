#!/usr/bin/env python3
"""Resume checks: what an applicant-tracking system (ATS) and a skimming recruiter will notice, before anything is sent.

Usage: python3 scripts/resume_checks.py <kit folder or resume.md> [--write]
  Prints the "## Resume checks" section. --write also puts it at the end of the kit's changelog.md (replacing an old one).
scripts/tailor.py runs it for every kit, so it lands in changelog.md next to "Say it out loud" and the stories.

Six checks; all are recommendations, none block a kit, and the script never edits a resume:
  1. Parse round-trip: the text read back out of resume.pdf and resume.docx still holds every bullet, heading, contact
     field and date (bundled pypdf; no OS tools).
  2. Numbers: share of bullets with a real number (a year doesn't count). Bullets without one become questions for the
     user; never invent a number.
  3. Repetition: overused verbs and bullets that open with the same verb.
  4. Spelling, pass 1: every word against the bundled SCOWL word list plus profile/spelling-allowlist.txt.
     Pass 2 (real-word errors such as "manger" or "lead" for "led", grammar, tense) is the agent's job: see the
     "Agent review" block this writes, and CLAUDE.md / AGENTS.md.
  5. Bullet consistency: tense, length, end punctuation, stray spaced hyphens.
  6. Age and bias signals: "20 years of experience", old roles shown with dates, graduation years, street address.
Settings (all optional) in profile/config.json under "resume_checks": age_signal_years (15), quantified_target (0.6),
long_bullet_chars (230), repeat_at (4).
"""
import datetime, html, pathlib, re, sys, zipfile, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "vendor"))  # bundled pypdf and word list
ALLOWLIST = ROOT / "profile" / "spelling-allowlist.txt"
DEFAULTS = {"age_signal_years": 15, "quantified_target": 0.6, "long_bullet_chars": 230, "repeat_at": 4, "short_last_line_words": 2}
MONTH = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}"
CORE = {"summary", "experience", "skills", "education"}
AGENT_PENDING = "_Not run yet. After building the kit, your agent reads resume.md and lists real-word errors here._"

# Common work words the general dictionary lacks. Users add their own (names, tools) to profile/spelling-allowlist.txt.
BUILTIN = """roadmap roadmaps onboarding offboarding workflow workflows analytics dashboard dashboards stakeholder stakeholders
scalable scalability telehealth telemedicine ehr ehrs emr saas paas api apis ux ui kpi kpis okr okrs crm erp cms seo sem
backlog backlogs agile scrum kanban jira confluence figma salesforce hubspot zendesk netsuite quickbooks tableau looker
excel powerpoint sharepoint slack asana ai ml llm llms chatbot chatbots genai github gitlab sql python javascript
ecommerce e-commerce omnichannel multichannel cross-functional upskill upskilled upskilling reskilling stakeholder
monetization monetize monetized subscription onboarded deprioritized prioritization reprioritized operationalize
operationalized go-to-market b2b b2c d2c dtc fintech healthtech edtech medtech payer payers provider providers hipaa
gdpr sox wcag ada vendor vendors rfp rfps rfi sow sows sla slas mvp mvps a/b ab usability wireframe wireframes
wireframing prototyping prototype prototypes persona personas microservices devops qa uat sprint sprints retro
retros standups standup jtbd nps csat churn upsell cross-sell playbook playbooks runbook runbooks reconciliations
changelog changelogs tradeoff tradeoffs lifecycle lifecycles enablement pre copyedit copyedited payables receivables accruals ap ar gl p&l fp&a ebitda opex capex headcount kpi linkedin youtube tiktok instagram
""".split()


def config():
    try:
        import agency_config
        user = agency_config.load().get("resume_checks", {}) or {}
    except Exception:
        user = {}
    return {**DEFAULTS, **{k: v for k, v in user.items() if k in DEFAULTS}}


# ---------- reading the resume ----------
def parse_md(text):
    """{sections, roles, header, bullets} from a resume.md in the primary-resume format."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    header, sections, roles, cur, role, employer = [], collections.OrderedDict(), [], None, None, ""
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip().lower(); sections[cur] = []; role = None; continue
        if cur is None:
            if line.strip(): header.append(line.strip())
            continue
        if line.strip(): sections[cur].append(line.strip())
        if cur == "experience" and line.startswith("### "):
            employer = line[4:].split("|")[0].strip()
        elif cur == "experience" and line.startswith("#### "):
            parts = [p.strip() for p in line[5:].split("|")]
            role = {"title": parts[0], "employer": employer, "dates": parts[-1] if len(parts) > 1 else "", "bullets": []}
            roles.append(role)
        elif line.startswith("- ") and role is not None and cur == "experience":
            role["bullets"].append(line[2:].strip())
    return {"header": header, "sections": sections, "roles": roles, "bullets": [b for r in roles for b in r["bullets"]]}


def norm(s):
    s = s.replace("**", "").replace("–", "-").replace("—", "-").replace("’", "'")
    return re.sub(r"[^a-z0-9]", "", s.lower())


def docx_paragraphs(path):
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    return [p for p in (html.unescape("".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", m)))
                        for m in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S)) if p.strip()]


# ---------- 1. parse round-trip ----------
def check_parse(r, folder, notes):
    out, bul = [], r["bullets"]
    pdf, docx = folder / "resume.pdf", folder / "resume.docx"
    score = []
    if pdf.exists():
        try:
            from pdf_text import pdf_text
            flat = norm(pdf_text(pdf))
            n = sum(1 for b in bul if norm(b) in flat)
            out.append(f"- PDF: {n}/{len(bul)} bullets read back intact.")
            if n < len(bul):
                out += [f"  - Missing or split: {b[:90]}…" for b in bul if norm(b) not in flat][:5]
            score.append((n, len(bul)))
        except Exception as e:  # a damaged or encrypted PDF shouldn't stop the changelog
            out.append(f"- PDF: couldn't read resume.pdf ({type(e).__name__}).")
    if docx.exists():
        paras = {norm(p) for p in docx_paragraphs(docx)}
        n = sum(1 for b in bul if norm(b) in paras)
        out.append(f"- DOCX: {n}/{len(bul)} bullets are exactly one paragraph each (what Workday-style autofill needs).")
        score.append((n, len(bul)))
    if not score:
        out.append("- No resume.pdf or resume.docx in this folder yet, so the round-trip was skipped.")
    head = r["header"]
    for line in head[2:]:
        if line.startswith("**"):
            out.append(f"- At risk: the headline line under your contact info (`{line.strip('*')}`) sits outside any section; "
                       "many systems drop it or read it as a job title. Make sure its keywords also appear in the Summary.")
    extra = [s.title() for s in r["sections"] if s not in CORE]
    if extra:
        out.append(f"- Sections beyond Summary, Experience, Skills and Education: {', '.join(extra)}. Most systems read them as "
                   "plain text, so keep anything that must count (keywords, dates) in the core sections too.")
    contact = " ".join(head[:2])
    missing = [k for k, rx in (("email", r"[\w.+-]+@[\w-]+\.[\w.]+"), ("phone", r"\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}"),
                               ("LinkedIn", r"linkedin\.com/in/"), ("city and state", r"[A-Z][a-z]+.*?, [A-Z]{2}\b"))
               if not re.search(rx, contact)]
    out.append("- Contact line: " + ("email, phone, LinkedIn and city/state all found." if not missing else "missing " + ", ".join(missing) + "."))
    bad = [f"{x['title']} ({x['dates'] or 'no dates'})" for x in r["roles"]
           if not re.fullmatch(MONTH + r" – (" + MONTH + r"|Present)", x["dates"])]
    out.append("- Dates: " + ("every role uses `Mon YYYY – Mon YYYY`." if not bad else "not in `Mon YYYY – Mon YYYY`: " + "; ".join(bad) + "."))
    ok = sum(a for a, _ in score); tot = sum(b for _, b in score)
    notes["parse"] = f"{min(a for a, _ in score)}/{score[0][1]} bullets parse" if score else "parse not checked"
    if score:
        notes["parse_ok"] = ok == tot
    return out


# ---------- 2. numbers ----------
def has_number(b):
    return any(not re.fullmatch(r"(19|20)\d\d", n) for n in re.findall(r"\d[\d,.]*", b))


def check_numbers(r, cfg, notes):
    bul = r["bullets"]
    if not bul:
        notes["numbers"] = "no bullets"; return ["- No experience bullets found."]
    with_n = sum(map(has_number, bul)); pct = round(100 * with_n / len(bul))
    target = round(100 * cfg["quantified_target"])
    out = [f"- {with_n} of {len(bul)} bullets have a number ({pct}%; aim for {target}%+, most of them in your two latest roles)."]
    asks = [(x, b) for x in r["roles"][:2] for b in x["bullets"] if not has_number(b)]
    if asks:
        out.append("- In your two latest roles, these have no number. If a true one exists (team size, users, %, time, money, "
                   "volume), tell your agent and it goes into your profile first. Never guess one:")
        out += [f"  - [ ] {x['title']}: {b[:110]}{'…' if len(b) > 110 else ''}" for x, b in asks]
    notes["numbers"] = f"{pct}% with numbers"
    notes["numbers_ok"] = pct >= target
    return out


# ---------- 3. repetition ----------
IRREGULAR = {"led", "built", "ran", "grew", "set", "drove", "made", "won", "wrote", "took", "brought", "began", "cut", "kept", "sold"}


def check_repetition(r, cfg, notes):
    summary = " ".join(r["sections"].get("summary", []))
    leading = [b for b in r["bullets"] if not re.match(r"Managed \d+ ", b)]  # people-leadership lines are expected to repeat
    # a verb is lowercase mid-sentence or the first word of a bullet; capitalized words elsewhere are names ("General Electric")
    words = [w for s in leading + [summary] for i, w in enumerate(re.findall(r"[A-Za-z]+", s)) if i == 0 or w.islower()]
    verbs = collections.Counter(w.lower() for w in words if w.lower() in IRREGULAR or (w.lower().endswith("ed") and len(w) > 4))
    over = [(w, c) for w, c in verbs.most_common() if c >= cfg["repeat_at"]]
    starts = collections.Counter(b.split()[0].lower() for b in leading if b.split())
    same = [(w, c) for w, c in starts.most_common() if c >= 3]
    out = ["- Overused verbs: " + (", ".join(f"**{w}** ×{c}" for w, c in over) if over else "none.")]
    out.append("- Bullets opening with the same verb: " + (", ".join(f"**{w.title()}** ×{c}" for w, c in same) if same else "none over 2."))
    if over or same:
        out.append("  - Vary a few with verbs you'd actually say out loud (no \"spearheaded\" or \"orchestrated\"), and keep each "
                   "verb true: \"managed\" should mean people or budgets you managed.")
    notes["repeat"] = f"{len(over)} overused word{'s' if len(over) != 1 else ''}"
    notes["repeat_ok"] = not over
    return out


# ---------- 4. spelling, pass 1 ----------
def load_words():
    from words_en import WORDS
    known = set(WORDS.split())
    return known, {w.lower() for w in known}


def allowlist():
    if not ALLOWLIST.exists():
        ALLOWLIST.parent.mkdir(parents=True, exist_ok=True)
        ALLOWLIST.write_text("# Words the spell check should accept: names, employers, products, tools. One per line.\n"
                             "# Your agent adds a word here only after you confirm it's spelled right.\n", encoding="utf-8")
    return {l.strip().lower() for l in ALLOWLIST.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}


def stem_known(w, words):
    """Plurals and verb forms of known words (integrations, onboarded) count as known."""
    for suf, add in (("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e"), ("ers", ""), ("er", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3 and (w[: -len(suf)] + add) in words:
            return True
    return False


def check_spelling(text, notes):
    known, lower = load_words()
    allow = allowlist() | set(BUILTIN)
    text = re.sub(r"\S+@\S+|https?://\S+|\b[\w-]+\.(com|org|io|net|edu|gov|ai|dev)\S*", " ", text)
    typos, names = collections.Counter(), collections.Counter()
    for tok in re.findall(r"[A-Za-z][A-Za-z'’]*", text):
        tok = tok.replace("’", "'")
        w = re.sub(r"'s$|'$", "", tok)
        if len(w) < 3 or w.isupper() or re.search(r"[a-z][A-Z]", w):  # acronyms and CamelCase brands (NextGen)
            continue
        if w in known or w.lower() in lower or w.lower() in allow or stem_known(w.lower(), lower | allow):
            continue
        (names if w[0].isupper() else typos)[w] += 1
    out = ["- Possible typos: " + (", ".join(f"**{w}**" + (f" ×{c}" if c > 1 else "") for w, c in typos.items()) if typos else "none.")]
    if names:
        out.append("- Names the dictionary doesn't know (fine if they're spelled right; confirm, then your agent adds them to "
                   "profile/spelling-allowlist.txt): " + ", ".join(w + (f" ×{c}" if c > 1 else "") for w, c in names.items()))
    notes["spell"] = f"{len(typos)} possible typo{'s' if len(typos) != 1 else ''}"
    notes["spell_ok"] = not typos
    return out


# ---------- 5. consistency ----------
def check_consistency(r, cfg, notes, folder=None):
    bul, out = r["bullets"], []
    ends = sum(b.endswith(".") for b in bul)
    if 0 < ends < len(bul):
        out.append(f"- End punctuation is mixed: {ends} bullets end with a period, {len(bul) - ends} don't. Pick one.")
    long_b = [b for b in bul if len(b) > cfg["long_bullet_chars"]]
    if long_b:
        out.append(f"- {len(long_b)} bullet{'s run' if len(long_b) > 1 else ' runs'} past about 2 printed lines; consider splitting:")
        out += [f"  - ({len(b)} characters) {b[:80]}…" for b in long_b]
    present = [b for x in r["roles"] if "Present" not in x["dates"] for b in x["bullets"]
               if re.match(r"^[A-Z][a-z]+(ing|es|s)\b", b) and not re.match(r"^(Led|Was|Has)\b", b)]
    proj = [l[2:] for l in r["sections"].get("projects", []) if l.startswith("- ") and re.match(r"^[A-Z][a-z]+ing\b", l[2:])]
    for b in present + proj:
        out.append(f"- Tense: \"{b.split()[0]}…\" reads as present tense next to past-tense bullets: {b[:70]}…")
    dash = sum(len(re.findall(r"\w - \w", l)) for s in r["sections"].values() for l in s)
    if dash:
        out.append(f"- {dash} spaced hyphen{'s' if dash > 1 else ''} used as a dash; use a comma, colon or en dash.")
    pdf = folder / "resume.pdf" if folder else None
    short = short_last_lines(bul, pdf, cfg["short_last_line_words"]) if pdf and pdf.exists() else None
    if short:
        out.append(f"- {len(short)} bullet{'s end' if len(short) > 1 else ' ends'} with a short last line in resume.pdf; trimming or "
                   "adding a few words (your words, not new facts) evens them out:")
        out += [f"  - \"{last}\": {b[:70]}…" for b, last in short]
    n = sum(1 for l in out if l.startswith("- "))
    notes["consist"] = f"{n} consistency note{'s' if n != 1 else ''}"
    notes["consist_ok"] = not out
    return out or ["- Tense, end punctuation, length and line endings are consistent."]


def short_last_lines(bullets, pdf, most):
    """Bullets whose last printed line holds only `most` words or fewer ("care).", "research."): visually annoying, and
    usually fixed by trimming or adding a few words. Read from the PDF's own line breaks; the .docx wraps on the reader's machine."""
    try:
        from pdf_text import pdf_text
        lines = [l.strip() for l in pdf_text(pdf).replace("\xa0", " ").splitlines() if l.strip()]
    except Exception:
        return None
    nl = [norm(l) for l in lines]
    out = []
    for b in bullets:
        nb = norm(b)
        for i, n in enumerate(nl):
            if len(n) > 15 and nb.startswith(n):
                acc, j = n, i
                while len(acc) < len(nb) and j + 1 < len(nl):
                    j += 1; acc += nl[j]
                if j > i and acc.startswith(nb) and len(lines[j].split()) <= most:
                    out.append((b, lines[j]))
                break
    return out


# ---------- 6. age and bias signals ----------
def check_age(r, raw, cfg, notes):
    yrs, out, flags = cfg["age_signal_years"], [], 0
    cutoff = datetime.date.today().year - yrs
    for n in re.findall(r"\b(\d{2})\+? years\b", raw):
        if int(n) > yrs:
            flags += 1
            out.append(f"- \"{n} years\" of experience: past {yrs} reads as age more than skill. Use a true, scoped number "
                       "(years in your field or in this kind of role) or drop the number.")
    old = [x for x in r["roles"] if (m := re.search(r"\d{4}", x["dates"])) and int(m.group()) < cutoff]
    early = [l for l in r["sections"].get("early career", []) if re.search(r"\b(19|20)\d\d\b", l)]
    if old or early:
        flags += 1
        out.append(f"- Roles that started before {cutoff} are shown with dates: "
                   + "; ".join([f"{x['title']}, {x['employer']} ({x['dates']})" for x in old] + [l[:60] for l in early])
                   + ". Option: keep them, but without years, in a short \"Early career\" line. Your call.")
    edu = re.findall(r"\b(19|20)\d\d\b", " ".join(r["sections"].get("education", [])))
    if edu:
        flags += 1; out.append("- Education shows graduation years; most people past early career leave them off.")
    if re.search(r"\b\d+ [A-Z][a-z]+ (St|Street|Ave|Avenue|Rd|Road|Blvd|Lane|Ln|Dr|Drive)\b", " ".join(r["header"][:2])):
        flags += 1; out.append("- The contact line has a street address; city and state are enough.")
    if re.search(r"\b(date of birth|born in|marital status|nationality)\b", raw, re.I):
        flags += 1; out.append("- Personal details (birth date, marital status, nationality) don't belong on a US resume.")
    notes["age"] = f"{flags} age flag{'s' if flags != 1 else ''}"
    notes["age_ok"] = not flags
    return out or ["- None found."]


def section(target):
    target = pathlib.Path(target)
    folder, md = (target, target / "resume.md") if target.is_dir() else (target.parent, target)
    if not md.exists():
        return [], {}
    raw = md.read_text(encoding="utf-8")
    r, cfg, notes = parse_md(raw), config(), {}
    body = []
    for title, lines in (("1. Parse round-trip", check_parse(r, folder, notes)),
                         ("2. Numbers", check_numbers(r, cfg, notes)),
                         ("3. Repetition", check_repetition(r, cfg, notes)),
                         ("4. Spelling", check_spelling(re.sub(r"<!--.*?-->", "", raw, flags=re.S), notes)),
                         ("5. Bullet consistency", check_consistency(r, cfg, notes, folder)),
                         ("6. Age and bias signals", check_age(r, raw, cfg, notes))):
        body += ["", f"### {title}"] + lines
    keys = ("parse", "numbers", "repeat", "spell", "consist", "age")
    summary = " · ".join(notes[k] for k in keys if k in notes)
    nflag = sum(1 for k in keys if notes.get(k + "_ok") is False)
    lines = ["", "## Resume checks",
             f"**Checks:** {summary} · **{nflag} to look at**",
             "Recommendations only: nothing here blocks the kit, and nothing was changed. Fixes go through spec.json and this changelog."]
    lines += body + ["", "### Agent review", AGENT_PENDING]
    return lines, notes


def write(folder, lines):
    log = folder / "changelog.md"
    if not log.exists():
        return False
    txt = log.read_text(encoding="utf-8")
    txt = re.sub(r"\n## Resume checks\n.*?(?=\n## (?!#)|\Z)", "", txt, flags=re.S).rstrip("\n")
    log.write_text(txt + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    t = pathlib.Path(sys.argv[1]).resolve()
    lines, notes = section(t)
    if not lines:
        sys.exit(f"No resume.md at {t}")
    print("\n".join(lines))
    if "--write" in sys.argv:
        folder = t if t.is_dir() else t.parent
        print("\n(wrote the section into changelog.md)" if write(folder, lines) else "\n(no changelog.md here; printed only)")
