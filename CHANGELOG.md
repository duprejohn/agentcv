# Changelog
Each release lists what changed and any steps for existing users. To update your copy, tell Claude
"update agentCV" (it runs `python3 scripts/update.py` and walks you through it).

**Format (maintainers):** newest first, headed `## <version> (<YYYY-MM-DD>)`, with "What's new" and, when needed,
"Steps for existing users" (data changes Claude should make, like adding a column to pipeline.csv).
Before publishing: bump `VERSION`, add the entry here, run `python3 scripts/update.py manifest`, then push.

## 0.9.6 (2026-12-02)
### What's new
- **Two ways to run it with Claude.** Plain **Claude** (the desktop app) is the simplest: it works the same on a Mac
  or Windows with nothing else to install. **Claude Code** (the app's Code tab) runs everything on your computer and
  lets you reshape agentCV however you like. The setup guide, website and starter prompt now cover both.
- **Your dashboard opens inside Claude** as a private page only you can see. Your agent publishes it the first time,
  saves its link as `dashboard_url` in `profile/config.json`, and updates that same page after every change.
- **Job searches work even when scripts can't reach the internet.** Some Claude workspaces have no internet for
  scripts. Your agent now checks the same job boards with its browser instead of asking you to open a terminal.
- **Tidier search criteria.** Each target (a role, an industry, a place) is its own tag with its own ×, long tags
  wrap instead of running into the next column, and the pay floor no longer shows twice. A removal you queued for a
  tag that's since gone shows as "Already gone."
- **Replies are outlines, not drafts.** For emails, LinkedIn messages, follow-ups and thank-you notes, your agent now
  gives you an outline (who, goal, key points, what to avoid, the ask) and you write the message in your own words.
  Recruiter templates are outlines too. Ask for a full draft of a specific message if you really want one.
- **The inbox check catches more.** "The position has been filled" counts as not moving forward, and calendar bookings
  (Calendly and similar) count as interview steps.

### Steps for existing users
1. **Split list-like search criteria.** If a `[profile …]` section in `companies/sweep-filters.txt` holds a
   comma-separated list on one line, put each item on its own line (the dashboard rebuild now warns about these).
   Show the user the result before saving.
2. **In Claude:** publish the dashboard as a private page (see AGENTS.md, Dashboard), add `"dashboard_url"` with its
   link to `profile/config.json`, and open it inside Claude.

## 0.9.5 (2026-11-30)
### What's new
- **"Start the day."** One command now runs the morning intake before your card: inbox check, LinkedIn searches, board
  sweep, anything you queued on the dashboard, and hold dates. Then you get today's card with a short "New since
  yesterday" section, and opens your dashboard. "Start my morning" still works.
- **Inbox status check** ("check my inbox"), inspired by [Mariia Bubley](https://www.linkedin.com/in/mariia-bubley-02b681b6/)'s
  job-search agent setup. If your email is connected, your agent reads subject lines and snippets only (never full
  emails), and `scripts/inbox_check.py` matches them to your pipeline. You get a list of proposed updates (who's not
  moving forward, who wants an interview) and approve it before anything changes.
- **Editable sweep filters** in `companies/sweep-filters.txt`: your search in plain words (titles to keep and drop,
  OK locations, where hybrid or on-site is fine, companies to skip, pay floor, posting age). Also inspired by Mariia Bubley.
- **A tighter sweep.** It now checks the real workplace type (Ashby and Lever report hybrid and on-site), posting age,
  the posted pay floor, and reposts (same company and title). Roles at companies where you already have two
  applications go to a Backlog list instead of disappearing. Also inspired by Mariia Bubley.
- **LinkedIn searches instead of alert emails.** Your agent opens your saved searches (`companies/linkedin-searches.txt`)
  in its browser and reads one short line per job. That costs about a tenth of the tokens of a single alert email.
  `scripts/linkedin_jobs.py` then drops anything seen before, already in your pipeline, or off target. Also inspired by
  Mariia Bubley.
- **Eligible-again dates for holds.** `scripts/holds.py` works out when each role held under the two-per-company rule
  can go out. Rejections free a slot, except at employers whose own limit counts every application, and queued roles
  count too. The Roles page shows each company's two slots. Also inspired by Mariia Bubley.
- **A dashboard that updates itself from every lead's status:**
  - The title reads "Your-first-name's agentCV Dashboard" (for example "Jordan's agentCV Dashboard").
  - A Search criteria panel shows what you're looking for. Add or remove values right on the page: Claude turns your
    words into one change, you confirm it, and your agent applies it at "start the day" (or when you say "apply my edits").
  - Active conversations move along checkpoints (screen → hiring manager → panel → offer), closest to an offer first.
  - On deck is rebuilt every time from your pipeline, sprint plans, holds and agencies, and each item has a Skip button.
  - The funnel is now a shorter "Field report".
  - The top line shows your agentCV version and the newest one on GitHub, with a **Check for updates** button that
    copies "update agentCV" for you to paste to your agent.
- **Use your personal account.** The setup guide now says to run agentCV on a personal Claude (Pro or Max) or ChatGPT
  account, not a work or school one: your search is private, and an employer may be able to see or keep what's in it.
- **Callback rate on the dashboard.** The Overview's Pipeline row now ends with your callback rate: roles that reached a
  recruiter screen or interview, out of everything you applied to (for example "8% · 6 of 77").
- **Kinder language.** The dashboard and your agent now say "not moving forward" instead of "rejected," and "ended after
  screen" instead of "rejected after screen." Those bands are gray now, not red. Your pipeline.csv still uses the stage
  value `rejected`, so nothing in your data changes.

### Steps for existing users
1. **Add a `checkpoints` column** at the end of pipeline.csv (empty for every row), without losing data. Then, for each
   role past "applied", fill it in from the notes, e.g. `screen:2026-11-10;hm:2026-11-20|Waiting on panel invite`.
2. **Create `companies/sweep-filters.txt`** from the template in this release (download it from the repo's
   `companies/` folder). Fill it from `profile/config.json` "search" and `profile/targets.md`: title words, exclusions,
   locations, `[workday terms]`, and the pay floor (`pay_floor_k` × 1000). Show the user the result before saving.
   Until this file exists, the sweep keeps using config.json.
3. **Optional:** create `companies/linkedin-searches.txt` with 2–6 LinkedIn search URLs (see the template), if your agent
   can use a browser where the user is signed in to LinkedIn.
4. **On deck:** dated items, sprints and interviews in `plan/next-actions.json` no longer show (they're built from your
   pipeline now). Keep only undated reminders there.
5. **Publishing the dashboard in Claude:** republish with the capabilities listed in AGENTS.md ("Dashboard") so Skip and
   Search criteria edits work. If `desk_title` in profile/config.json is "Search Desk", clear it to get the new title.
6. Rebuild the dashboard (`python3 scripts/build_dashboard.py`).

## 0.9.3 (2026-11-25)
### What's new
- **One operating manual for any agent: `AGENTS.md`.** The manual moved from CLAUDE.md to AGENTS.md, the file OpenAI
  Codex and other agents read on their own. `CLAUDE.md` is now a short pointer, so Claude (Cowork and Claude Code) works
  exactly as before. The manual says "the agent" instead of "Claude"; the safety rules are unchanged.
- **Experimental: runs on OpenAI Codex.** See "Using OpenAI Codex instead" in the README. Claude stays the recommended,
  tested setup; please report how Codex goes in GitHub Issues.
- The starter prompt now says "Read AGENTS.md". The old prompt still works through the pointer.
- README fix: standing rules go in `profile/house-rules.md` (it said CLAUDE.md).

### Steps for existing users
- **Run the update twice.** Your current updater doesn't know about AGENTS.md yet, so the first pass installs the new
  updater and the short CLAUDE.md; the second pass (`python3 scripts/update.py apply`) adds AGENTS.md. Then confirm
  AGENTS.md exists and read it before doing anything else.

## 0.9.2 (2026-11-24)
### What's new
- **`profile/master-resume.md` is now `profile/primary-resume.md`.** The docs already called it your primary resume;
  now the file name matches. Scripts and the dashboard look for the new name and still find the old one, so nothing
  breaks if you haven't renamed yet.
- **agent.cv is now agentCV.** Apps kept turning "agent.cv" into a link to a website that isn't ours. The repo is
  now github.com/duprejohn/agentcv (old links redirect), downloads are `agentcv-<version>.zip`, and they unzip to an
  `agentcv` folder. Your existing `agent.cv` folder keeps working; rename it only if you want to.
- Release downloads are versioned: `agentcv-<version>.zip` on each GitHub release.

### Steps for existing users
- Ask Claude to rename `profile/master-resume.md` (and any `.docx`/`.pdf` built from it) to `primary-resume.*`, and to
  update any of your own notes that mention the old path.

## 0.9.1 (2026-11-24)
### What's new
- **Interview coaching, rebuilt from a real multi-round loop.** Prep sheets now have a set shape: what the
  interviewer is testing, a 60-second opener, the top 2 answers written out, questions to ask, a watch list and the
  numbers. Onsites and panels get one sheet per interviewer.
- **Debriefs after every round** capture what each interviewer said they need, flag new stories to confirm, and carry
  themes into the next round's sheets.
- **Live case interviews:** a time plan for the session, a structure to say out loud, and how to handle being
  redirected. If a case felt messy, the thank-you can restate the approach in three lines.
- **Founder and leadership calls:** check what the company actually ships (and what competitors are launching) before
  the call. If they aren't sure they need the role full time, consider offering a short contract engagement.
- **Thank-you notes:** one per interviewer, or one team note for the recruiter to forward when you don't have emails.
- **Audio briefing:** on request, Claude writes a NotebookLM prompt that turns your prep sheets into a ~15-minute
  podcast to listen to on a walk.
- **New script: `scripts/doc_pdf.py`** makes readable PDFs of prep sheets and study guides (tables, lists, quotes) on
  Mac, Windows and Linux.
- **Fact corrections:** when you correct a claim, Claude fixes it in the profile, the primary resume, every unsent kit
  and open prep sheets, and lists what already went out with the old wording.
- **Workday:** autofill often fails outright; plan to enter each job by hand from `experience-paste.txt`.
- **"Primary resume":** the docs, dashboard and scripts now call `profile/master-resume.md` your primary resume. The
  file name is unchanged, so nothing to move.
- Answer bank: added "Aren't you overqualified?" and a question to ask every interviewer.

### Known issues
- **Workday parsing is only partly understood.** How Workday splits titles, merges roles and reads headlines varies
  by employer, and `workday_resume.py` hasn't produced a clean autofill in real tests. More testing is needed before
  the rules are reliable. Until then, enter each job by hand and review every field.

### Steps for existing users
- Optional: the answer bank is your own file, so the updater doesn't touch it. To get the two new entries, ask Claude
  to add "Aren't you overqualified?" and "What do you want more of from the people in this role?" to
  `interviews/answer-bank.md`.

## 0.9.0 (2026-11-09)
### What's new
- First public preview (0.9: working and tested on a real search, still being refined): the operating manual (CLAUDE.md), four-phase setup (LinkedIn intake, master resume coaching,
  LinkedIn update, targets), daily format, pipeline and dashboard, agency playbook and templates.
- Scripts: tailored resumes with a Before / After / Reasoning changelog, ATS-safe .docx, PDFs on Mac, Windows and Linux,
  Workday-friendly resumes, job board sweep, do-not-submit list, dashboard.
- Updates: `scripts/update.py` and the "update agent.cv" routine. Your own rules live in `profile/house-rules.md`.

### Steps for existing users
- None (first release).
