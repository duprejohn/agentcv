# Resume design: research notes for the agent

Read this when the user asks for a different look: a "designed" resume, two columns, a sidebar, icons, a photo, other
fonts, a creative or one-page layout. It explains why agentCV's resume looks the way it does, which changes are safe, and
which put parsing at risk. The user decides. Explain the tradeoff, then build what they choose.

## The short version
- **People skim first.** Recruiters spend about 7 seconds on a first pass, looking at titles, employers, dates and
  education. Clear headings, white space and consistent bold help; clutter, columns and long sentences hurt.
- **Columns are the main parsing risk.** Many systems read straight across the page, so a sidebar's text gets spliced
  into the experience bullets beside it. Some systems handle columns and some don't, and the same file can pass at one
  employer and fail at the next.
- **Fonts barely matter to parsers. How the PDF stores its text matters a lot.** Failures come from:
  - ligatures ("fi" stored as one character, so "efficiency" reads back as "ef ciency");
  - icon fonts, which read back as stray characters and can break email and phone detection;
  - text drawn as images;
  - PDFs with no character map, which read back as gibberish.
- **Color, rules, bold and spacing are invisible to parsers.** Use them freely for people.

## What agentCV does by default
Single column; standard headings (Summary, Experience, Skills, Education); contact line in the page body as plain text
separated by `|`; dates on the title line; plain `-` or `•` bullets; no tables, text boxes, photo, icons or skill bars;
a .docx plus a PDF; and 2 pages.

**A "Highlights" row was tried and dropped** (2026-12-08): three big numbers in a row under the Summary, borrowed
from the "Key achievements" box some builders put in a sidebar. It parsed fine in a single column, but on a 2-page
resume it looked crammed and pushed content off page 1. If a user wants one, put the top numbers in the Summary or the
first bullets instead, and make sure every number comes from the primary resume.

## When the user asks for another approach
| Request | Helps people? | Parsing risk | What to do |
|---|---|---|---|
| Two columns or a sidebar (skills, achievements, contact) | Some: a quick-scan rail | **High.** In our test, 14 of 21 bullets survived a read-across parse, compared with 21 of 21 for single column | Recommend a single column, with the strongest numbers in the Summary and first bullets. If they still want it, build it as a second "for people" PDF (email, networking, interviews) and keep the single-column file for uploads |
| Photo or initials circle | No in the US (invites bias); expected in some countries | Neutral to harmful | Leave it out for US roles. Ask about the target country |
| Icons in the contact line | Slightly | Medium: icon fonts read back as junk | Plain text with `\|` separators |
| Skill bars, dots, star ratings | No: readers can't tell what they mean | High: they aren't text | Say it in words ("Spanish (fluent)") |
| Accent color on names, employers and headings | Yes | None | Fine |
| Header band behind the name | Yes | None, if the text stays real text (not an image) | Fine |
| A different font | Matters for looks | None, if the PDF embeds it and ligatures are off | Pick a screen-friendly sans (Calibri, Source Sans 3, Lato, Inter) or a readable serif (Georgia). Avoid Times New Roman (designed for newsprint) and decorative faces |
| One page | Good under about 10 years of experience | None | Cut by relevance, never by squeezing font size below 10pt |
| Canva, Figma or LaTeX export | Can look great | Medium to high: these exports often break the text layer | Run the parse check (`scripts/resume_checks.py`) on the exported PDF before using it |
| Tables for layout | Sometimes | High in older systems | Avoid |
| Header or footer for contact info | No difference | Medium: some systems skip them | Keep contact info in the page body |

## How to test a new layout
- Read the PDF back with the bundled pypdf (`scripts/pdf_text.py`). `scripts/resume_checks.py <kit> --write` does this
  and reports how many bullets came through intact.
- For any column layout, also rebuild the lines straight across the full page width. That's how line-by-line parsers
  read it. A bullet that comes back spliced with sidebar text has failed.
- Search the text for ligature characters (ﬁ ﬂ ﬀ ﬃ ﬄ) and private-use characters (U+E000–U+F8FF, usually icons).
  Neither should appear.

Our test (2026-12-08) used the same 2-page resume in three layouts:

| Layout | Bullets intact (stored order) | Bullets intact (read-across) |
|---|---|---|
| Single column | 21/21 | 21/21 |
| Sidebar on the left | 21/21 | 14/21 |
| Sidebar on the right | 21/21 | 14/21 |
| Sidebar with ligatures on | 12/21 | n/a |

## Sources
Most are vendors or career blogs; there's no independent benchmark of ATS parsers. Treat them as consistent anecdote,
and trust a parse test on the actual file more.
- TheLadders eye-tracking study (2018), https://www.bu.edu/com/files/2018/10/TheLadders-EyeTracking-StudyC2.pdf ;
  summary: https://www.hrdive.com/news/eye-tracking-study-shows-recruiters-look-at-resumes-for-7-seconds/541582/
- ATS parsing research by engine: https://atsverification.com/research/
- The same resume through 5 ATS platforms: https://perpportal.com/ats-parsing-test-5-platforms/
- One- vs two-column resumes: https://jobloo.co/blog/one-column-vs-two-column-resume/
- Parsing errors in Workday, Greenhouse and Lever: https://www.usestandout.today/blog/resume-parsing-errors-workday-greenhouse-lever/
- Common ATS parsing failures: https://atsverification.com/blog/10-most-common-ats-parsing-failures/
- ATS-friendly fonts: https://atsverification.com/blog/best-fonts-for-ats-resumes/
- LaTeX vs Word parsing: https://www.jobshinobi.com/blog/latex-vs-word-resume-for-ats-parsing
- Jobscan, best resume fonts: https://www.jobscan.co/blog/best-fonts-resume-ats-recruiter/
- Monster, best resume font: https://monster.com/career-advice/article/best-font-for-resume
- SHRM, choosing a resume font: https://www.shrm.org/mena/topics-tools/news/career-advice-qa/choose-right-font-resume
