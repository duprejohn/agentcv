# agentCV

*Your CV's agent: a job search agency with one client (you), run on Claude. Built and tested with Claude Opus 5.5.
Shared as a free resource, no catch.*

## Quick start
1. **Install Claude.** Get the [Claude desktop app](https://claude.com/download) (needs a paid plan on your personal account), and sign in.
   Use plain Claude (simplest, any computer) or its **Code** tab, Claude Code (full power, customizable); see the
   [full setup guide](#full-setup-guide) to choose.
2. **[Download agentCV 0.9.8 (zip)](https://github.com/duprejohn/agentcv/releases/download/v0.9.8/agentcv-0.9.8.zip)** and
   unzip it. Start a new chat (or a Code tab session) and give Claude the `agentcv` folder.
3. **Paste this prompt into Claude:**

> You're my job search agency, and I'm your only client. Read AGENTS.md in this folder: it's your operating manual. This is our first session, so start setup at Phase 1. Read my LinkedIn PDF and resume in profile/materials/, then interview me a few questions at a time. Coach me to a strong primary resume, help me update LinkedIn to match it, and then ask me what jobs and industries I want to target. Don't send, submit or post anything without my explicit OK.

That's it. Claude takes it from there. *Tip:* save your LinkedIn profile as a PDF (**More → Save to PDF**) into the
folder's `profile/materials/` first. Need more detail? See the [full setup guide](#full-setup-guide).

This folder turns Claude into your own recruiter and account team. It
sources roles, screens them honestly, tailors ATS-safe resumes and cover letters, preps you for interviews, and keeps
every lead on a pipeline and dashboard. You make every decision and press every Submit button.

It started as John DuPre's personal setup during his own 2026 job search and grew into a system over a few months of
real use. This is that system with the personal data taken out, shared so other job seekers can skip the trial and error.

> Coded with Claude, and built for it; also runs on OpenAI Codex (experimental). Not affiliated with or endorsed by Anthropic or OpenAI.

## How it works
- **`AGENTS.md` is the operating manual.** Your AI agent reads it at the start of every session (`CLAUDE.md` points Claude
  to it). It defines the roles the agent plays (intake recruiter, sourcer, account manager, resume writer, interview coach, negotiator) and the house rules.
- **The house rules keep it honest:**
  - Nothing goes out without your explicit approval.
  - Every resume claim comes from your profile. Claude rewords and reorders, and never invents.
  - Claude rates your fit honestly, even when it's awkward.
  - You always enter passwords, codes, uploads and the final Submit yourself.
- **Tailored resumes you can stand behind.** Each application gets its own resume and cover letter, plus a changelog of
  every change from your primary resume, a read-aloud list, and **resume checks**. The checks read your PDF and Word file
  back the way an applicant-tracking system would, then look at numbers, repetition, spelling, consistency and age
  signals. They're recommendations only, and they work on any computer with nothing to install.
- **A daily rhythm** (`plan/daily-format.md`): a 3-hour morning block of Brief → Apply (up to 12) → Follow-ups → one
  rotating front (agencies, contract work, LinkedIn, networking, weekly review) → Triage → Close. Say
  "start the day" and "done for today", and Claude keeps the cards and the log. "Start the day" first checks your
  inbox for replies, reads your LinkedIn searches, sweeps the job boards, refreshes your holds and puts new hard dates
  on your calendar, then hands you the card.
- **Interviews through offers.** Prep sheets and debriefs for every round, references tracked from first ask to
  thank-you, an offer checklist (terms, reply-by date, start date, what to negotiate, limits on outside work) and an
  outline for a gracious withdrawal when a process isn't right.
- **Change direction any time.** Say "we're changing direction" (say, to stack contract work after a part-time role
  comes through). Claude asks three questions, archives unsent work without touching live interviews, and points the
  daily search at the new target.
- **A pipeline** (`pipeline.csv`) is the single source of truth, from `sourced` through `offer`.
- **A dashboard doubles as your project tracker.** Claude refreshes it after every change. In Claude it's a private
  page only you can see, opened right inside the Claude app (with other agents, open `dashboard/index.html` in a
  browser). It shows where everything stands at a glance:
  - **Overview:** your search criteria (edit them right on the page; Claude applies the changes), stage counts with
    your callback rate, a field report (found → applied → screened → active), active conversations that move along
    checkpoints (screen → hiring manager → panel → offer), an "On deck" agenda built fresh from every lead's status
    (with a Skip button), and agency progress.
  - **Prepare, Apply, Follow-ups:** the three daily steps. Review each tailored kit (its changes, read-aloud list and
    resume checks) and approve it, apply in batches, then work through follow-ups as they come due.
  - **Calendar buttons:** every dated item has **Add reminder to calendar** (a prefilled Google Calendar event) or
    **See on calendar** once the reminder exists.
  - **Roles and Holds:** every opportunity as a searchable card, with fit score, pay, location, next step and due
    date (contract work in its own section), and a Holds page showing when each role held under the two-per-company
    rule becomes eligible.
  - **Network:** agencies and outreach, by stage.
  - **Resume and Bio:** your primary resume and every bio, rendered with copy buttons for forms.
- **Scripts** do the repetitive work (Python 3, standard library only; the PDF reader and word list they need are bundled in `scripts/vendor/`):

| Script | What it does |
|---|---|
| `scripts/tailor.py <spec.json>` | Builds a tailored resume (.md, .docx, .pdf) from your primary resume and a small JSON spec: headline, summary, skills, bullet order, truthful keyword swaps. Also writes a changelog (Before / After / Reasoning) so you can review every change before you send it |
| `scripts/build_docx.py <file.md>` | ATS-friendly Word file: single column, real bullets, no tables or text boxes |
| `scripts/make_pdf.py <file.md>` | Matching PDF on Mac, Windows or Linux |
| `scripts/doc_pdf.py <file.md>` | Readable PDF of a prep sheet or study guide (tables, lists, quotes) on Mac, Windows or Linux |
| `scripts/resume_checks.py <kit folder>` | Checks each tailored resume the way an applicant-tracking system and a recruiter would: parse round-trip of the PDF and Word file, bullets with numbers, repeated words, spelling, consistency (including bullets that end on a lonely 1–2 word line) and age signals. Recommendations only; tailor.py runs it for you |
| `scripts/pdf_text.py <file.pdf>` | Reads the text back out of any PDF, on any computer (bundled pypdf) |
| `scripts/workday_resume.py <spec.json>` | A Workday-friendly variant (one block per position, no tagline) plus a paste sheet for fixing autofill by hand |
| `scripts/sweep.py` | Scans public Greenhouse, Lever, Ashby and Workday job boards (`companies/ats-boards.json`) for new matching roles, using the plain-text filters in `companies/sweep-filters.txt` (title words, locations, real workplace type, posting age, pay floor, reposts) |
| `scripts/linkedin_jobs.py` | Reads your saved LinkedIn searches cheaply (one short line per job) and filters out anything seen before, already in the pipeline, or off target |
| `scripts/inbox_check.py` | Matches application emails (subjects and snippets only) to your pipeline and proposes status updates for you to approve |
| `scripts/holds.py` | Works out when each role held under the two-per-company rule becomes eligible again |
| `scripts/apply_filter_edits.py`, `scripts/apply_dismissals.py` | Apply the changes you queue on the dashboard (filter edits, skipped On deck items) |
| `scripts/do_not_submit.py` | A recruiter-ready list of roles you've already applied to, so agencies don't double-submit you |
| `scripts/build_dashboard.py` | Refreshes the dashboard data |

## Full setup guide

### 1. Set up Claude
There are two ways to run agentCV, both in the Claude desktop app. You don't need to know how to code either way: you
talk to it in plain language.
- **Claude (simplest):** runs in Claude's own workspace, so it works the same on a Mac or Windows with nothing else to
  install. It searches job boards with Claude's browser (slower, uses more of your plan), and you check for updates
  yourself. Tested with a sample user through setup, searches, tailored applications, PDFs and the dashboard; checking
  your email for replies isn't tested there yet.
- **Claude Code (full power):** the app's **Code** tab. Runs everything on your computer (fast searches, one-click
  updates), and you can reshape agentCV however you like. Needs Python 3.9+. Built and tested end to end here on a
  Mac; Windows should work but hasn't been tested yet.

1. **Get a paid Claude plan on your personal account:** Pro or Max. Don't use a work or school account (Team or
   Enterprise): your job search is private, and your employer may be able to see or keep what's in it.
2. **Install the Claude desktop app** for Mac or Windows from [claude.com/download](https://claude.com/download), and
   sign in. Keep it updated, especially on Windows.

The app's layout changes from time to time. If a step doesn't match what you see, Anthropic's
[help center](https://support.claude.com) has the current guides.

### 2. Get your copy of agentCV
1. **[Download agentCV 0.9.8 (zip)](https://github.com/duprejohn/agentcv/releases/download/v0.9.8/agentcv-0.9.8.zip)**: the
   current release. Unzip it; you get an `agentcv` folder.
2. Put the `agentcv` folder somewhere private, like your Documents folder. (Updates come through Claude later, so you
   only download once.)
3. **Add your LinkedIn profile:** on your LinkedIn profile page, click **More → Save to PDF**. Put that PDF, and any
   current resume, in `agentcv/profile/materials/`.

### 3. Point Claude at the folder
1. **Claude:** start a new chat and give Claude access to your `agentcv` folder, and only that folder.
   **Claude Code:** open the **Code** tab, start a new session and choose your `agentcv` folder. (The wording may vary.)
2. Claude asks before it runs a command or changes a file. Read each request: it should only touch this folder.
   Don't point it at your whole home folder or anything with financial documents.
3. Claude reads `AGENTS.md`, the agency's operating manual, from the folder.
4. **Optional connectors** (in Claude's settings): **Gmail** lets Claude check for replies to your applications
   (it reads subjects and snippets only and never sends email for you), and **Google Calendar** lets it put interviews and
   deadlines on your calendar (it never invites anyone). Everything else works without them.

### 4. Paste the starter prompt
Copy this into Claude and send it (it's also in [`STARTER-PROMPT.md`](STARTER-PROMPT.md)):

> You're my job search agency, and I'm your only client. Read AGENTS.md in this folder: it's your operating manual. This is our first session, so start setup at Phase 1. Read my LinkedIn PDF and resume in profile/materials/, then interview me a few questions at a time. Coach me to a strong primary resume, help me update LinkedIn to match it, and then ask me what jobs and industries I want to target. Don't send, submit or post anything without my explicit OK.

Setup runs in four phases over one to three sessions:
1. **Intake:** Claude reads your LinkedIn and resume, then asks about the gaps (numbers, scope, team size).
2. **Primary resume:** Claude coaches you bullet by bullet to an ATS-safe resume, using only facts you confirm.
3. **LinkedIn:** Claude writes matching LinkedIn copy (headline, About, experience, skills) for you to paste in.
4. **Targets:** Claude asks what roles, industries, pay and location you want, then builds your job board list and
   runs the first search.

### 5. Every day after that
Open the same folder in Claude and say **"start the day."** Say **"done for today"** at the end. Keep the app open
while Claude is working with your files. Claude will ask before it runs anything new; approve what you're comfortable with.

**Prefer the terminal?** Claude Code also runs in a terminal: open one in the `agentcv` folder, run `claude`, and
paste the same starter prompt.

**Using OpenAI Codex instead (experimental).** agentCV also runs in [Codex](https://openai.com/codex), OpenAI's coding
agent, which reads `AGENTS.md` on its own. Sign in with your personal ChatGPT account, not a work or school workspace. Open the `agentcv` folder in Codex and paste the same starter prompt. Allow it
to run the Python scripts in `scripts/` and, for job sweeps and updates, to reach the internet. Codex support is new and
less tested than Claude; please report what works and what doesn't in GitHub Issues.

## Requirements
- **Claude** with access to a local folder: the Claude desktop app (tested with a sample user), or Claude Code in the
  app's Code tab or a terminal (tested end to end). A paid plan on your personal account. Tailoring
  and sourcing use a lot of messages, so a higher plan helps if you apply often.
- **Model:** built and tested with **Claude Opus 5.5**; use it for everything. Pick it in the app's model menu.
- **Python 3.9+** (Claude Code and Codex only; plain Claude has its own). It comes with macOS and most Linux distributions. On Windows, install it from python.org or the
  Microsoft Store, and use `py` wherever the docs say `python3`.
- **For PDFs:**
  - **macOS:** nothing extra; it uses the built-in text system.
  - **Windows:** nothing extra; it uses Microsoft Edge in headless mode, which ships with Windows 10 and 11.
  - **Linux:** install Chromium or Chrome (`sudo apt install chromium`), or LibreOffice (`sudo apt install libreoffice`).
    Also install `fonts-liberation`, an Arial-compatible font, so page counts match.
  - **Anywhere:** if no renderer is found, open the .docx in Word or Google Docs and save as PDF.
  - **Reading PDFs back** (the resume checks) needs nothing on any system: a PDF reader is bundled.

## Make it yours
- **`companies/sweep-filters.txt`** is your search in plain words: target titles to keep and drop, OK locations, where
  hybrid or on-site is fine, companies to skip, the pay floor and how fresh a posting must be. Edit it by hand, ask
  Claude, or use the dashboard's Search criteria panel.
- **`companies/linkedin-searches.txt`** lists the LinkedIn searches Claude reads each morning.
- **`profile/config.json`** holds a dashboard title override, how many recent employers to show in full on a resume,
  your work-block start time and time zone (for calendar reminders), and the resume-check thresholds.
- **Want a different resume look?** Ask Claude. It reads `reference/resume-design.md` (what helps readers, what breaks
  applicant-tracking systems, with sources and our parse tests) and walks you through the tradeoffs before building it.
- **`companies/ats-boards.json`** starts empty. After asking what you're looking for, Claude finds the public job boards
  for your target employers and adds them, so the sweep only scans companies you care about.
- **Standing rules:** when you tell Claude "always do X" or "never say Y", it saves the rule in `profile/house-rules.md`, so every
  future session follows it.

## Getting updates
agentCV improves over time. The dashboard shows your version and the newest one, with a **Check for updates** button.
To get the latest version, tell Claude **"update agentCV."** Claude will:
1. Check this repo for a newer version and explain what changed (see [`CHANGELOG.md`](CHANGELOG.md)).
2. Show you exactly which files would change, and wait for your OK.
3. Replace only the project's own files: scripts, dashboard pages, templates and this manual. Your profile, resumes,
   pipeline, plans, logs and house rules are never touched. Everything it replaces is backed up to `backups/`.
4. If you've edited one of the project's files yourself, keep your version and help you merge in the new one.

Your own rules ("always…", "never…") live in `profile/house-rules.md`, so updates never overwrite them.

**For maintainers:** bump `VERSION`, add a `CHANGELOG.md` entry (with "Steps for existing users" if data changes), run
`python3 scripts/update.py manifest`, then push and publish a GitHub release tagged `v<version>` with the changelog
entry as its notes. Attach `agentcv-<version>.zip` (`git archive --format=zip --prefix=agentcv/ -o agentcv-<version>.zip HEAD`),
then update both README download links (Quick start and Full setup guide) to the new tag and file name.

## Privacy
Your copy will hold your work history, salary targets and notes on every employer. **Keep it private.** Don't push your
filled-in copy to a public repository. If you use git, make the repo private. The `.gitignore` already skips generated
resumes, PDFs and dashboard data, but your profile and pipeline files are still tracked.

## Folder map
```
AGENTS.md               operating manual (your agent reads this first)
CLAUDE.md               points Claude to AGENTS.md
STARTER-PROMPT.md       paste this into your first session
profile/                who you are: profile, targets, primary resume, form answers, config
pipeline.csv            every opportunity and its stage
roles/ companies/       research on openings and employers; job board list; agency playbook
applications/           1-upcoming/<platform>/  →  2-submitted/<date>/  →  3-archive/
interviews/             prep sheets, debriefs, answer bank
outreach/               drafted messages, recruiter templates
plan/                   daily format, daily cards, apply queue, apply plans
dashboard/              open index.html in a browser
scripts/                the tools above (scripts/vendor/: bundled PDF reader and word list)
reference/              research your agent reads on request, e.g. resume design
log.md  backlog.md  board-checks.md  outreach.csv  agencies.csv  rtr.csv
```

## Acknowledgments
- The inbox status check, editable sweep filters, tighter sweep with a backlog, LinkedIn search intake and
  eligible-again dates for holds (0.9.5) were inspired by [Mariia Bubley](https://www.linkedin.com/in/mariia-bubley-02b681b6/)'s write-up of her own job-search agent setup.
- The read-aloud check, stories behind the top bullets and dated references (0.9.7) were inspired by
  [Rachel Neill](https://www.linkedin.com/in/rachel-neill-227aa526/)'s essay "Resumes are polished fiction."

## License
MIT. See [LICENSE](LICENSE). Use it, change it, share it. If it helps you land something, pass it on.
