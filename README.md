# Claude Jobs

A job search, run as a repository, with Claude Code.

It covers the whole pipeline: finding openings, screening them against your
actual work history, tailoring a CV and cover letter to each one, sending or
handing off the application, and tracking what has been sent where. It ships
with your data folder empty: you fill in who you are and what you want, and the
pipeline does the rest with you in the loop.

**This file orients a human reader.** `.claude/CLAUDE.md` is the operating
manual that Claude reads and follows, and it is the authority on every rule,
vocabulary and prohibition mentioned here. When the two disagree, `CLAUDE.md`
is right.

## Before you start: keep your copy private

Your copy of this repository will hold your CV, your work history, your contact
details, your right-to-work status and every application you send. **Make it a
private repository.** On GitHub, press "Use this template", choose
"Private", and clone that. Do not open pull requests from your copy against
this one.

## What this actually is

Nothing is hosted, scheduled or running on its own (an optional local
dashboard shows statistics in a browser). The work happens when you open
Claude Code in this folder and ask for it. The repository has three parts:

```
claude-jobs/       open this folder in Claude Code
├─ .claude/        1. the pipeline: CLAUDE.md, agents, skills, settings
├─ data/           2. your data: context, one folder per job posting, the
│                     tracker, the host route table, run records, logs
└─ shared/         3. what the pipeline calls: Python tools, the PDF renderer,
                      the dashboard, the writing rules, the tests
```

1. **The pipeline.** Markdown files that tell Claude Code how to do each step:
   the operating manual in `.claude/CLAUDE.md`, agent prompts in
   `.claude/agents/`, skills in `.claude/skills/`. The instruction files are
   the product; the job folders are the output.
2. **The data.** Everything the pipeline works on and produces. It ships as
   templates and empty folders.
3. **The shared machinery.** The only executable code, all deliberately
   deterministic, all doing work an agent should not do by hand: the tracker
   sync and validator, the queue and outcome reports, a posting fetcher, the
   PDF renderer, the dashboard, and the tests. The cover-letter writing rules
   live here too.

## Setup

1. **Install the requirements** (below), then `pip install -r requirements.txt`.
2. **Open the folder in Claude Code**, at its root.
3. **Fill in `data/context/`.** Each file opens with a `> TEMPLATE:` line, and
   the pipeline refuses to sweep, screen or prepare until the four main ones
   are filled in and that line is deleted:
   - `profile.md`: your full work history, longer than any CV. This is the
     file every screen, CV and letter cites, so it is worth the time. The
     fastest route is to paste your CV and ask Claude to draft it, then check
     every line.
   - `resume/resume.md`: your master CV, in the shape shown.
   - `preferences.md`: your search. Target field and roles, seniority band,
     countries, the right-to-work conditions you cannot meet, sectors,
     keywords and the boards to sweep. The screening rubric and the triage
     rules read their thresholds from here. Claude can interview you to fill it.
   - `application-data.md`: the exact answers forms receive, including the
     `File name` used for your PDFs (`Alex-Martin` gives
     `Alex-Martin-CV.pdf`).
   - `target-companies.md` (optional): employers whose own careers pages a
     sweep should visit.
4. **Replace the examples when you have your own.** `shared/writing/examples/`
   and `.claude/skills/tailor-cv/references/examples/` hold a CV and two
   letters for a fictional candidate, used for voice and layout only.
   `shared/cv-render/assets/portrait.png` is a placeholder for the French CV:
   replace it with your photo, or delete it to render without one.
5. **Run the checks**, which should pass on a fresh copy:

   ```
   python -m unittest discover -s shared/tests
   python shared/tools/check_workflow_contracts.py
   python shared/tools/sync_tracker.py --check
   ```

   `--check` warns about each template still unfilled. That is expected until
   step 3 is done.

## The mental model

Every posting moves through one state machine, and its folder records where it
is:

```
  a link pasted in chat ──┐
                          ├─► CAPTURE ─► SCREEN ─► RECHECK ─► TAILOR ─► SUBMIT ─► FOLLOW UP
  a discovery sweep ──────┘   one folder  score     still      CV and    you       tracker
                              per URL     out of    open?      letter    confirm   sync
                                          100
```

Two rules explain most of the design:

**The folder is the truth.** `data/jobs/<slug>/posting.md` is where a job's
state lives, in a frontmatter block at the top of the file. Everything else is
derived from it.

**The spreadsheet is a projection.** `data/Applications Tracker.xlsx` is
regenerated from the folders by a script. Nobody edits it by hand except three
columns you own (Contact, Next Action, Notes) and the Contacts sheet. Editing
any other cell loses the edit on the next sync.

There is no third place. A standalone list of jobs, in any format, drifts out of
sync with both of these within days, so the project bans creating one.

## Using it

Everything below is typed into Claude Code, in this directory. Replace `python`
with your interpreter's path (or `py` on Windows) if `python` is not on PATH.

| To do this | Say or run |
|---|---|
| See what is waiting to be applied to, best first | `python shared/tools/pipeline_report.py queue` |
| See what happened to the applications sent | `python shared/tools/pipeline_report.py outcomes` |
| See what a session cost in tokens | `python shared/tools/session_tokens.py` (`--last 5` for recent sessions) |
| Find new openings across many boards | `/sweep` |
| Capture one posting you found yourself | paste the link and ask to capture it |
| Score the new leads | ask to run the screener over them |
| Apply to one job, start to finish | `/apply <job-slug>` |
| Prepare and approve an application without submitting | `/prepare-application <job-slug>` |
| Submit an already prepared application | `/submit-application <job-slug>` |
| Tailor just the CV | `/tailor-cv <job-slug>` |
| Write just the cover letter | `/cover-letter <job-slug>` |
| See who replied, and mark who went quiet | `/follow-up` |
| Rebuild the tracker after any change | see the two commands below |
| View job search statistics | `python shared/dashboard/server.py`, then open `http://127.0.0.1:8765/` |

```
python shared/tools/sync_tracker.py --check   report drift, write nothing
python shared/tools/sync_tracker.py           write the projection
```

`/apply` is the usual start-to-finish entry point, a wrapper around two
resumable phases. `/prepare-application` runs the gates, re-checks the
posting, writes the brief, and produces approved documents without contacting
the employer. `/submit-application` routes an approved package and stops for
your confirmation before recording a submission. The document skills are for
returning to one document on its own.

CVs and letters come in two markets: `EN`, and `FR` for jobs in France or in a
French-speaking team, each with its own conventions and template. If you only
apply in English, every posting is captured as `EN` unless it is in a
French-speaking market, and the French files simply go unused.

**You see the Markdown before any PDF.** The CV and the letter are shown as
`cv.md` and `cover-letter.md`, with a link, and nothing is rendered until you
say so. You can edit either file yourself in the meantime: Claude re-reads it
from disk before every render and every revision, keeps your wording, says in
one line what it saw you change, and puts any rule your text breaks to you as a
question instead of rewriting it. When you approve a document, Claude compares
its first draft with the version you approved and proposes at most three
general lessons from your edits. The ones you keep are written into the
conventions the next CV or letter is written from, so the same correction is
not needed twice.

**A copy of the posting is kept at submission.** `/submit-application` prints
the live posting to `posting.pdf` in the job folder, with its URL and the date
in the footer, as proof of the terms you applied to if the employer later edits
the posting. Some sites print as an empty page or a bot check; the tool then
refuses the copy, and Claude asks you to save the page as a PDF from your own
browser instead.

Run `--check` before and after any pipeline work. It validates every folder's
frontmatter and prints what disagrees with the spreadsheet. It also prints
warnings that never block: a closing date within a week, a submission with no
follow-up date, a follow-up date that has passed in silence. Those are the
week's to-do list.

**Four things only you can do.** Confirm that an application was actually
sent, which is the one state transition never inferred from a file existing.
Keep the Contacts sheet. Connect Claude in Chrome, without which the browser
lanes cannot run. And decide, at the checkpoint in the middle of a sweep, which
candidates are worth capturing.

## Where things live

| Path | What it holds | Who writes it |
|---|---|---|
| `data/context/profile.md`, `preferences.md`, `resume/` | Your background and what you are looking for. The most important input in the project | you, with Claude's help |
| `data/context/application-data.md` | Standard form answers: contact details, right to work, EEO | you |
| `data/jobs/<slug>/` | One folder per posting still being worked on: the posting, the tailored CV, the letter, the match analysis, the PDFs, and from submission a dated PDF of the posting | the capture, screening and tailoring steps |
| `data/archive/<slug>/` | The same folders once dropped, closed or submitted | moved there by the tracker sync |
| `data/companies/<key>/company.md` | What holds for every application at one employer (motivation, standing answers, approved letter sentences), so a second application there starts from it instead of re-asking | preparing an application, with your agreement |
| `data/Applications Tracker.xlsx` | The one cross-job view | `sync_tracker.py`, never by hand |
| `data/capture-routes.md` | Which job boards and applicant tracking systems can be read and how, dated. Ships with rows for common public boards | the main session, after each sweep |
| `data/sweeps/` | One summary per discovery run: what it covered, what it missed, and what you declined | the main session |
| `data/logs/sweeper_log.md` | How discovery runs perform: counts, tokens, failure classes. Never a job list | the main session |
| `data/logs/error_log.md` | Why individual captures failed. Never a job's status | `append_capture_errors.py`, run by the main session |
| `shared/tools/` | Tracker sync, the queue and outcome reports, the posting fetcher, the token counter, workflow and PDF validators, the posting snapshot | edited by hand |
| `shared/cv-render/` | Markdown to PDF, for CVs in both markets and for cover letters | edited by hand |
| `shared/writing/` | The cover-letter rules, conventions (including the lessons you kept from your own edits), templates and example letters | edited by hand |
| `shared/dashboard/` | A read-only local view of the job folders; refresh the page to see current figures | nobody writes job data through it |
| `shared/IMPROVEMENTS.md` | Agreed changes not yet built | whoever agrees one |
| `.claude/CLAUDE.md` | The operating manual | edited by hand |
| `.claude/agents/` | The subagent prompts, one file per agent | edited by hand |
| `.claude/skills/` | Multi-step procedures the main session follows | edited by hand |

## Why it is built this way

Seven decisions explain most of what looks unusual.

**Work is split across narrow agents, and none of them can call another.** A
sweeper finds URLs and cannot write files. A capture agent writes one folder and
cannot search. A screener scores and cannot reach the network. The main session
passes work between them. This is not tidiness: an agent's tool grant is the
only enforcement available, and it cannot be scoped narrowly (a shell is all or
nothing, and so is the ability to spawn other agents), so capability is
separated by giving different agents different tools.

**One step, one owner.** Only the checker may mark a posting closed. Only
`append_capture_errors.py` writes the error log. Only you mark a job
submitted. Most failures in a pipeline like this are a step writing something
that was not its to write.

**Two lanes for jobs that need a browser.** Ordinary fetching cannot run
JavaScript, so client-rendered boards return an empty page. Those hosts get a
second agent that drives a real Chrome window. Sweeping, capture and freshness
checking each have a browser fallback with the same narrow write contract. Each
pair is two files sharing one contract file, so the rules cannot drift while the
capability stays separated.

**Honesty over completeness.** A posting that could not be read is captured
anyway, marked `open: unknown`, with a `CAPTURE INCOMPLETE` line at the top of
the body. A posting read with a field missing gets `CAPTURE PARTIAL`. Inventing
a plausible requirements list is the worst outcome available, because the
screener scores against that text and cannot check it. A stub can be scored
but never counts as screened: before anything is tailored from it, the browser
lane re-reads the page and the screener runs again on the real text.

**Host knowledge is written down, with a date.** Which boards can be read, how,
and through which applicant tracking system, lives in `data/capture-routes.md`.
Every row carries the date it was last verified, because these are other
people's servers and they change without warning.

**Logs record process, not jobs.** `sweeper_log.md` and `error_log.md` hold
counts, hosts and failure classes, never job titles or URLs. That is what keeps
them from becoming the parallel job list the project bans.

**Tokens are spent where they change an application.** Every turn of a session
re-reads the whole session, and every subagent starts by reading `CLAUDE.md`.
So `CLAUDE.md` holds rules only; scripts do what needs no judgement (the queue
and outcome reports, verbatim posting fetches, board listings, token counts);
the screener, the checker and capture take up to five items per run; a
preparation never shares a session with a sweep; and the letter gets a fresh
review twice, not after every revision.

## Making it yours

- **Your search lives in `preferences.md`.** Change a threshold, a sector or a
  right-to-work condition there, never in an agent prompt.
- **The rubric weights** (role 30, skills 25, seniority 15, location 15, sector
  10, compensation 5, gate 70) are in `CLAUDE.md` and
  `.claude/agents/job-screener.md`. Change them in both, and know that scores
  from before and after the change are no longer comparable.
- **House style.** The writing rules ban em dashes and a list of
  machine-writing shapes. They are in `CLAUDE.md`, `shared/writing/` and
  `.claude/skills/tailor-cv/SKILL.md`.
- **Other job-search plugins.** `.claude/settings.json` denies a few known
  plugins that would create a parallel set of job folders. Deny any other you
  install the same way.
- After changing a skill, an agent or a tool, run the two test commands in
  Setup step 5.

## When something goes wrong

- **Start with `sync_tracker.py --check`.** It catches bad frontmatter, invalid
  vocabulary values, unfilled templates, and a spreadsheet that has drifted
  from the folders.
- **A folder whose body is a stub** cannot be tailored from. The screener
  scores it but leaves it at `lead`, and `/prepare-application` re-reads it
  through Chrome and screens it again before going on.
- **A board that suddenly returns nothing** is usually a route that has gone
  stale. Check its row in the route table and the date on it.
- **A sweep that dies partway** is normally a rate limit. Sweeps are large:
  nine discovery lanes and sixty captures can run to around 1.5M tokens.
  Size the sweep to your plan.
- **The posting copy was refused at submission.** The page printed as an
  empty shell, a bot check or a page without the job title. Save the posting
  from your own browser with "Save as PDF" and give Claude the file; it
  installs it as `posting.pdf`. A posting already gone does not block the
  submission, and the report says no copy was kept.
- **Never open the tracker with a file tool.** It is a binary archive holding
  live formulas and dropdowns, and a partial write destroys them. Read job
  status from the folders instead. If it is ever damaged, restore it from git.

## Requirements

- **Claude Code**, opened at the repository root.
- **Python 3.10 or later**, with `pip install -r requirements.txt`
  (`openpyxl` for the tracker sync, `pypdf` for checking the PDFs and the
  posting copy).
- **pandoc** and **Chrome, Chromium or Edge**, for PDF rendering. `build.py`
  locates both itself on Windows, macOS and Linux. See
  `shared/cv-render/README.md`.
- **Gmail connected to Claude**, optional, for the email application route and
  for `/follow-up`, which reads replies.
- **Claude in Chrome**, optional. Without it the browser lanes exist but cannot
  run, and the hosts that need them are reported as unswept rather than
  silently skipped.
- **poppler** (`pdftoppm`), optional, for page images when reviewing a PDF.

## Reading order

For a newcomer who wants to understand the machine rather than use it:

1. `.claude/CLAUDE.md`, which is the operating manual and the map.
2. `.claude/skills/sweep/SKILL.md`, the longest procedure, which shows how the
   main session orchestrates agents that cannot talk to each other.
3. `.claude/agents/references/capture-contract.md` and `sweeper-contract.md`,
   the shared rules behind the four discovery and capture agents.
4. `shared/writing/cover-letter-rules.md`, which shows how a letter is argued,
   drafted, checked and approved.

## Licence

MIT. See `LICENSE`.
