# Career Intelligence

This project helps its user find a job: discovering openings, screening them
against their profile, tailoring CVs and cover letters, and tracking
applications.

This file is the operating manual: the authority on every rule, vocabulary and
prohibition in the project, and the map of where things live. Keep the map
current when files move.

**It holds rules, not their history.** `README.md` is the guide for human
readers: what the project is, how to set it up and how to use it. Do not
restate or move a rule there, and do not read it as instructions; when the two
disagree, this file is right. Runtime policy and learning notes live in docs; the root AGENTS.md routes to this manual only when needed.

**It documents how the project works, not what state it is in.** No counts,
snapshots or backlogs here: the folders, `sync_tracker.py --check` and
`pipeline_report.py` answer those.

**It holds no facts about the user.** Who they are, what they want and what
they cannot accept live in `data/context/`. A rule here that needs one of those
facts names the file and section that holds it.

## First run

Before writing personal data, confirm the repository is private in GitHub or local-only and never push that data to the public template. See `docs/RUNTIME.md`.


The files in `data/context/` ship as templates. A file whose first lines still
carry the `> TEMPLATE:` marker has not been filled in. While `profile.md`,
`preferences.md`, `application-data.md` or `resume/resume.md` carries it,
`sweep`, `job-screener`, `prepare-application` and `submit-application` stop
and ask the user to fill it first. Offer to draft `profile.md` and
`resume/resume.md` from a CV the user pastes, and `preferences.md` from a short
interview; the user approves each file and removes the marker.
`sync_tracker.py --check` warns while a marker remains.

## Project map

Three parts, and every file belongs to exactly one. Codex is opened at
the repository root, and every path here, in the skills and in the agents is
relative to it.

| Part | Where | Holds |
|---|---|---|
| Agent pipeline | `.agents/`, `.codex/`, `docs/` | This file, the subagents, the skills, the settings |
| Data | `data/` | The user's context, the job folders, the tracker, the route table, run records, logs |
| Shared machinery | `shared/` | Tools, renderer, dashboard, writing rules, backlog |

### Data: `data/`

| Path | What it is |
|---|---|
| `data/jobs/<slug>/` | Postings still being worked: `lead`, `screened`, `tailored`. One folder per posting, artifacts named as in "Artifact names" |
| `data/archive/<slug>/` | Every folder at `dropped`, `closed` or `submitted`. Moved whole by the write-mode `sync_tracker.py`, never by hand or by an agent. Dedup reads it |
| `data/companies/<company_key>/company.md` | Employer context shared by every posting at one company. Written only by `prepare-application`, with the user's agreement. Holds no job state |
| `data/Applications Tracker.xlsx` | The one cross-job view. Generated, never hand-maintained |
| `data/context/profile.md`, `preferences.md`, `resume/resume.md` | Source of truth on the user. `profile.md` is the work history every screen, CV and letter cites; `resume.md` is the master CV; `preferences.md` holds the search: target field, seniority, locations, right to work, sectors, keywords, sources |
| `data/context/application-data.md` | Standard form answers: contact, file name, right to work, EEO |
| `data/context/target-companies.md` | Optional list of employers whose own careers pages the sweep visits. Not a job list |
| `data/capture-routes.md` | Which hosts can be read and how, dated, and which ATS each uses. The main session updates it at Step 7b of `sweep` |
| `data/sweeps/` | One run summary per sweep, including the candidates declined at the checkpoint |
| `data/logs/error_log.md` | Why captures fail. Written only by `shared/tools/append_capture_errors.py` |
| `data/logs/sweeper_log.md` | How discovery runs perform: counts, tokens, failure classes. Written only by the main session. Never a job list |

### Shared machinery: `shared/`

| Path | What it is |
|---|---|
| `shared/tools/sync_tracker.py` | Validates the job folders, projects them into the tracker, and in write mode archives `dropped`, `closed` and `submitted` folders. Its docstring is the reference for column ownership and openpyxl rules |
| `shared/tools/pipeline_report.py` | `queue`: what is waiting, best first, with age and freshness. `outcomes`: replies by score, delay, market, route and employer. Read only, prints, stores nothing |
| `shared/tools/fetch_posting.py` | Fetches posting text verbatim without a model (ATS public APIs, plain HTTP, headless Chrome) into `tmp/fetch/`, and lists Ashby, Greenhouse and Lever boards. Decides nothing about a posting |
| `shared/tools/session_tokens.py` | Legacy upstream transcript reader; new runs report only measured usage or unmeasured |
| `shared/tools/company_index.py` | Lists the postings at one `company_key` with stage, status, score and documents. Read only |
| `shared/tools/append_capture_errors.py` | Validates and appends one batch of capture failures to the error log |
| `shared/tools/verify_application_pdf.py` | Page count, text extraction and marker check for CVs and letters |
| `shared/tools/check_letter_style.py` | Exact checks on a letter or a `motivation.md`: word or character count, em dashes, empty phrases |
| `shared/tools/ats_check.py` | ATS index for a rendered CV against the brief's `## ATS terms`. A report, never a gate |
| `shared/tools/snapshot_posting.py` | Prints the live posting to `posting.pdf` at submission; `--from-pdf` installs the user's own browser print |
| `shared/tools/check_workflow_contracts.py` | Static check of skill inventories, phase ownership, artifact names and stale paths |
| `shared/cv-render/` | PDF renderer and styles for CVs and letters in both markets |
| `shared/writing/` | Cover-letter rules, market conventions (each ending with the lessons the user kept), templates, voice examples, the review checklist, and the paragraph stock in `examples/paragraphs-en.md` and `-fr.md` |
| `shared/dashboard/` | Read-only local web view of the job folders |
| `shared/tests/` | Regression tests for the tools, renderer, dashboard and contract checker |
| `shared/IMPROVEMENTS.md` | Agreed changes not yet built. A backlog, deliberately not in this file |

### Agent pipeline

| Path | What it is |
|---|---|
| `docs/roles/` | The nine subagents listed under "Subagents" |
| `docs/roles/references/sweeper-contract.md`, `capture-contract.md` | The shared bodies of the two sweeper agents and the two capture agents, read at start. Not skills |
| `.agents/skills/` | The ten local skills listed under "Skills" |
| `.codex/agents/` | Optional native Codex TOML role configurations |
| `docs/RUNTIME.md` | Capability checks, safety boundaries, fallback rules |

### Artifact names

One name per artifact, in every job folder, both markets. `<Name>` is the
`File name` value in `data/context/application-data.md` (for example
`Alex-Martin`), so every PDF a recruiter receives carries the user's name.

| Artifact | Name |
|---|---|
| The screen | `match-analysis.md` |
| The application's decisions | `tailoring-brief.md` |
| CV source | `cv.md` (`style.css` for EN, `fr.css` for FR) |
| CV output | `<Name>-CV.pdf` |
| Letter source | `cover-letter.md` |
| Letter output | `<Name>-Cover-Letter.pdf` |
| Form motivation text | `motivation.md` (plain text for a character-limited field, no PDF) |
| Send log | `applied.md` (its `Sent:` field, not its existence, records a send) |
| Posting copy at submission | `posting.pdf` (printed by `snapshot_posting.py`) |

Which documents a route takes is settled before any is written: the brief's
`Documents:` line, set in `prepare-application` Step 1.

The document skills keep working copies in `tmp/review/<slug>/`
(`<source>.first-draft.md`, the first version shown to the user, and
`<source>.written.md`, the last version the session wrote). `tmp/` is ignored
by git: these are never job data, but they stay on disk between sessions until
the lessons step has run. `tmp/fetch/` is the fetch cache of
`fetch_posting.py`, deleted after the capture or check that read it.

## Writing conventions

Never use em dashes in any document, resume, cover letter or email created for
this project, including this file. Use commas, parentheses, colons or separate
sentences.

## Profile data is the source of truth

Every screen, CV and letter is only as good as `data/context/profile.md`,
`resume/resume.md` and `preferences.md`. Keep them current when the user shares
new information, with their agreement. There is no separate job-history file.

## CV and letter rendering

Everything renders through `shared/cv-render/build.py`. `market` in
`posting.md` selects the content and stylesheet:

- **`market: FR`** (jobs in France or joining a French-speaking team): write
  the CV in French as `cv.md` and render with `fr.css`. One A4 page, four
  experiences in antichronological order, each with its `Skills:` line.
  Reference: `.agents/skills/tailor-cv/references/cv-fr.md`.
- **`market: EN`**: tailor `data/context/resume/resume.md` into `cv.md` and
  render with `style.css`. One page by default. Reference:
  `.agents/skills/tailor-cv/references/cv-en.md`.
- **Letters, both markets**: `letter.css`.

```
python shared/cv-render/build.py <input.md> shared/cv-render/<style>.css <output.pdf>
```

Do not regenerate an approved CV from scratch: approved PDFs on disk stay as
they are.

## Skills

**Do not run another job-search pipeline in this workspace.** Prevent duplicate folders; use these skills and the single tracker.

Ten local skills in `.agents/skills/`, each the authority on its own steps:

| Skill | Owns |
|---|---|
| `sweep` | A discovery sweep, run by the main session: the queue first, targets and lanes from `data/capture-routes.md`, sweepers, cross-target dedup, the checkpoint, the script fetch, captures, the error batch, the run summary, the sweeper log, route updates. For one pasted link, spawn `posting-capture` directly |
| `prepare-application` | Gates, freshness, the documents the route takes, the company file, the brief (opening with `## The role`), CV and letter approval, `screened` to `tailored`, sync. Only writer of `data/companies/`. Never contacts the employer |
| `submit-application` | Freshness recheck, `posting.pdf`, routing, the user's confirmation, `tailored` to `submitted`, dates, sync. Also records an outside submission. Never rewrites documents |
| `apply` | Wrapper only: `screened` goes to preparation, `tailored` to submission |
| `tailor-cv` | `cv.md` and its PDF for one posting, either market, with the ATS index as a report. Never moves `stage` or edits frontmatter |
| `cover-letter` | `cover-letter.md` and its PDF, or `motivation.md`, under `shared/writing/cover-letter-rules.md`. Never moves `stage` or touches the tracker |
| `apply-by-form` | Greenhouse, Lever or Workday through an authorised browser: scan, one summary, one approval, attended parent follows the `form-filler` role, stop before submit. Needs an attended browser |
| `apply-by-email` | A Gmail draft with both PDFs attached. It drafts; the user sends |
| `career-research` | Employer and public professional-contact research; proposes leads or outreach, no sending or parallel job list |
| `follow-up` | Reads Gmail for replies, proposes a status or a follow-up message, writes `status` and `next_date` after the user confirms, syncs. Never sends or drafts mail |

Rules shared by the two document skills:

- They run in the main session, never in a subagent. Use the current model and careful reasoning; do not assume any particular model is available.
- The Markdown is shown before the first render, and the session waits.
- The user may edit `cv.md` or `cover-letter.md` themselves. Re-read the file
  from disk before every render and redraft, keep their text, and turn any
  check that flags their words into a question.
- At approval, compare the first draft with the approved version and propose at
  most three general lessons; the ones the user keeps go into the conventions
  file.
- Frontmatter and the tracker are not theirs to touch.

## Sessions and cost

These batching and context rules keep usage down without changing what is written:

- **Read the queue before a sweep.** `pipeline_report.py queue` shows what is
  already waiting; a passing posting that waits closes.
- **Never prepare an application in a session that ran a sweep or a screening
  batch.** Preparation starts in a new session.
- **The approved brief is the hand-off.** Offer a new session after the brief
  and after the CV; it is the user's choice.
- **Fetch with the script before spending an agent.** `fetch_posting.py`
  reads the page verbatim; capture agents and checkers read its file.
- **Batch where the contract allows**: up to five URLs per capture agent per
  host, up to five slugs per screener or checker.
- **Do not spawn an agent for what a script answers**: the queue, outcomes,
  a company's postings, a board listing, token usage.

## Where job data lives

Exactly two places hold job data, and no third may be created.

1. **`data/jobs/<slug>/` (and `data/archive/<slug>/`) is the source of
   truth.** `stage` in `posting.md` frontmatter is the authoritative record of
   where a job sits. A folder is in `jobs/` or in `archive/`, never both;
   location follows `stage`, the write-mode sync moves it, and no skill or
   agent moves a folder itself. To bring one back, move it to `jobs/` and
   change its `stage` in the same step.
2. **`data/Applications Tracker.xlsx` is a projection**, regenerated by
   `sync_tracker.py`.

Do not create standalone spreadsheets, markdown tables or exports that list
jobs across postings. Leads from a search become job folders. Reports that
list jobs (`pipeline_report.py`, `company_index.py`) print and are never
saved.

What is allowed, and why it is not a third place:

- A sweep's run summary may list, verbatim, the candidates the user declined
  at the checkpoint. Nothing reads it to decide what to do with a job.
- `company.md` holds what is true of an employer: motivation, standing
  answers, approved letter sentences, employer facts, company limits. Never a
  stage, status, score, `applied_on` or list of postings (`sync_tracker.py
  --check` blocks on those). A slug appears only as the source of an answer.
- `sweeper_log.md` holds counts, hosts, tokens and failure classes: no job
  titles, slugs or URLs.
- `error_log.md` carries a URL only to identify a failure. Never read it to
  learn where a job stands: the answer is in the folder.

### The tracker workbook

Three sheets: **Applications** (one row per job at any stage), **Dashboard**
(live counts, no manual input), **Contacts** (hand-maintained; the sync does
not touch it).

- The user owns Contact, Next Action and Notes on Applications; the sync
  preserves them. Every other column is overwritten on each sync.
- A Dashboard metric that means "an application" counts the Status column,
  never Company.
- A blank Status is a recorded state: the job is not `submitted`.

**To change anything folder-owned: edit the frontmatter, then sync.**

```
python shared/tools/sync_tracker.py --check   report drift, write nothing
python shared/tools/sync_tracker.py           write the projection
```

- Run `--check` before and after pipeline work, and read its warnings every
  time: they are the weekly to-do (a passed follow-up date, a missing
  `next_date`, a closing date within seven days, a blank score).
- After the user confirms a submission: `stage: submitted`, `status` and
  `applied_on` together, then sync. Never add a row by hand.
- After a reply: `status` and `next_date`, then sync, through `follow-up`.
- A submission always carries a `next_date`.
- A stated closing date within seven days or past: run `posting-checker`.
- For a status summary, read the folders or run `pipeline_report.py queue`.
  Never read the workbook with a file tool.
- Contact with a recruiter goes in the Contacts sheet, by the user.
- If Python must touch the workbook: `openpyxl.load_workbook(path)` with the
  default `data_only=False`, and no `delete_rows`.

## The application pipeline

```
  link in chat ───────────────┐
                              ├─► CAPTURE ─► SCREEN ─► PREPARE ─► SUBMIT ─► FOLLOW-UP
  sweep ─► DISCOVER ──────────┘   (posting-  (gate 70)  (still     (user     (Gmail,
           (sweepers or the        capture)              open?)    confirms)  status)
            board script,
            write nothing)
```

Discovery returns URLs and writes nothing. Capture turns each URL into one
folder, under one contract, `docs/roles/references/capture-contract.md`,
whether the URL was swept or pasted. **Never capture a URL by hand in the main
session**: the empty-fetch protocol, the `market` rule and the `apply_method`
rule live only in that contract. Running `fetch_posting.py` is not capturing.
No agent can spawn another, so the main session mediates every hand-off.

### The `posting.md` frontmatter contract

Flat `key: value` lines, then a prose body. **Never write an inline `#`
comment in the frontmatter.**

- **Identity**: `company`, `company_key`, `role`, `location`, `country`, `url`,
  `apply_method`, `apply_target`
- **Provenance**: `source`, `captured`, `last_checked`, `open`
- **Pipeline**: `stage`, `score`, `market`
- **Optional**: `type`, `salary`, `priority` (a missing key reads as blank)
- **Post-submission**: `applied_on`, `status`, `next_date`

Vocabularies:

- `stage`: `lead` | `screened` | `dropped` | `tailored` | `submitted` | `closed`
- `status`: only once `stage: submitted`, in the tracker's exact vocabulary:
  Applied, Phone Screen, Interview, Take-Home, Final Round, Offer, Rejected,
  Withdrawn, Ghosted
- `market`: `FR` or `EN`. Never blank on a new capture; an unread page with an
  unknown location gets `EN`, said in the body to be a default.
- `open`: `yes` | `no` | `unknown` | blank. `unknown` is a first-class answer.
  Capture writes `yes` or `unknown`, never `no`. Only a posting checker writes
  `no`, and only `open: no` may move a posting to `stage: closed`.
- `last_checked`: the date somebody confirmed the posting's state. Blank on a
  stub. A posting checker sets it on every check.
- `company_key`: lowercase ASCII words joined by hyphens, the company part of
  the slug, and the folder name under `data/companies/`. Divisions of a group
  share the group's key, unless a division recruits as a company of its own.
  Capture reuses an existing key before deriving one.
- `apply_method`: greenhouse, lever, workday, smartrecruiters, teamtailor,
  recruitee, ashby, personio, workable, ukg, brassring, gestmax,
  successfactors, email, other, unknown. `other` is the employer's own form,
  identified as such; `unknown` is the honest blank. Never blank on a new
  capture. The value comes from the route table's `ATS` column first; the page
  overrides it only when it visibly hands off to another system.
- `applied_on`: required once `stage: submitted`, never before. `applied_on`,
  `status` and `stage: submitted` are written together or not at all.
- `priority`: `High`, `Medium` or `Low`, set only by the user. The queue report
  shows it beside the slug.

### Stage transitions, one owner each

| From | To | Who moves it |
|---|---|---|
| (new) | `lead` | `posting-capture` or `posting-capture-browser` |
| (new) | `dropped`, blank `score` | the same two, on the triage gate |
| `lead` | `screened` or `dropped` | `job-screener`, on a body that was read |
| `lead` | `lead`, with a `score` | `job-screener`, on a stub scoring 70 or above. It awaits recapture and is never `screened` |
| `lead` (scored stub) | `lead`, blank `score`, real body | a capture agent with `replaces: <slug>`, dispatched by `prepare-application` or the `sweep` retry pass. Then `job-screener` again |
| `screened` | `closed` | a posting checker, on positive closure evidence |
| `screened` | `tailored` | `prepare-application`, once every document passes its checks and the user approves each. Score 70 or above only |
| `tailored` | `submitted` | `submit-application`, only after the user confirms. Never inferred |
| `screened` or `tailored` | `submitted` | `submit-application`, recording an outside submission the user says they sent |
| `submitted` | `submitted`, new `status` | `follow-up`, after the user confirms |

A PDF, a draft email or an `applied.md` is never proof of submission. A body
marked `CAPTURE INCOMPLETE` never reaches `screened` or later; the validator
refuses it. "Unscored" means `stage: lead` with a blank `score`.

### The capture triage gate

Three rules on stated facts, applied by both capture lanes from
`capture-contract.md`. A triaged folder is `stage: dropped`, blank `score`,
with a four-line `match-analysis.md` quoting the sentence that fired. Each rule
takes its threshold from `data/context/preferences.md`.

- **T1**: a stated minimum of experience at or above the `T1 years` value in
  `## Seniority` (5 when the value is blank). A range starting below it, or a
  preference, is not T1.
- **T2**: a stated eligibility condition that `## Right to work` lists as one
  the user cannot meet: a citizenship, a residency, a work-authorisation
  status, or a clearance that must already be held. A condition the section
  does not list is not T2, and neither is a posting that only says it does not
  sponsor visas, unless the section says so.
- **T3**: a role outside the field named in `## Target field`. A neighbouring
  discipline within that field is not T3.

Unsure is never a rejection, and a stub is never triaged. When the gate fires
on a link the user pasted, relay the rule and the quoted sentence.
`preferences.md` is the single source for these facts: the sweeper's hard
exclusions, this gate and the screener's dealbreaker check all read it. Change
a fact there, never in a contract.

### Screening rubric

Scores are out of 100 with fixed weights. The gate is **70**. Any dealbreaker
in `preferences.md` forces `dropped`. Each row is judged against the
`preferences.md` section named beside it.

| Dimension | Weight | Judged against |
|---|---|---|
| Role and function match | 30 | `## Target Roles`, `## Target field` |
| Technical skill overlap with actual evidence | 25 | `profile.md` |
| Seniority fit | 15 | `## Seniority` |
| Location and right to work | 15 | `## Location`, `## Right to work` |
| Sector | 10 | `## Sectors` |
| Compensation signal | 5 | `## Compensation` |

### Application routes

`submit-application` routes on `apply_method`:

| `apply_method` | Route |
|---|---|
| `greenhouse`, `lever`, `workday` | `apply-by-form`, when an authorised browser is available; otherwise hand off |
| `email` | `apply-by-email` |
| everything else, including `other` and `unknown` | prepare and hand off: both PDFs, a filled answer sheet (`.agents/skills/apply/references/answer-sheet.md`), the link and a checklist |

## Subagents

Portable role instructions in `docs/roles/<name>.md`; optional native role configs in `.codex/agents/`. See RUNTIME.md for serial fallback.

| Agent | Effort suggestion | Owns |
|---|---|---|
| `job-sweeper` | `medium` | Discovery on one target via `web fetch`. Returns candidate URLs and a run record. No file writes. Parallel if supported |
| `job-sweeper-browser` | `medium` | The same contract through an authorised browser, for `route=chrome` hosts. Serial, attended |
| `posting-capture` | `medium` | (new) to `lead`, or `dropped` on the triage gate. Up to five URLs from one host per run, from the script's text file or `web fetch` |
| `posting-capture-browser` | `medium` | The same contract through Chrome: `route=chrome` hosts the script could not read, `retry=chrome` lines, stubs with `replaces`. Serial, attended |
| `job-screener` | `high` | `lead` to `screened` or `dropped`, one to five slugs per run; a stub keeps `lead` with its score. Refuses any folder not at `lead` |
| `posting-checker` | `low` | `open`, `last_checked`, and `screened` to `closed`. One to five slugs, from the script's text file or `web fetch` |
| `posting-checker-browser` | `low` | The same decision through an attended browser, for `route=chrome` and `retry=browser` |
| `form-filler` | `medium` | Types one page of a form from a pre-approved mapping. Browser tools only, no decisions, no submit |
| `letter-reviewer` | `medium` | Reads one drafted letter against `shared/writing/letter-review.md` and returns quoted findings. Never writes or checks facts |

Rules for every agent:

- An agent that touches a job writes `posting.md` frontmatter (and, for
  capture and screening, the files their contracts name) and nothing else. The
  tracker follows through `sync_tracker.py`, which the main session runs.
- **No agent may move a posting to `submitted`.**
- **No worker may touch `data/Applications Tracker.xlsx`.** The main session runs the sync script and checks changes. Roles are instructions, not per-tool sandbox guarantees. Never run workers with broader access than the parent; if independent permissions cannot be established, run roles serially and use the smallest necessary tools.
- The sweepers must remain read-only.
- Browser capability lives in separate agent files, never behind a mode flag.
  Browser agents run serially, on an attended browser, only where the route
  table, a `retry` line or `replaces` sends them, and never log in, submit or
  leave the page they were sent to.
- Capture and checking stay separate agents: capture creates folders only; the checker updates allowed existing fields only. Capture's dedup step and its
  slug rule (requisition id in the slug) are what stop it overwriting a
  folder: treat both as load-bearing.
- CV and letter writing are not on this list and never will be.
- Capture agents report failures in their return line; the main session
  passes each batch to `append_capture_errors.py`.
- There is no `tracker-audit` agent: that job is `sync_tracker.py --check`.

### What the agents can and cannot reach

- `web fetch` means using an authorised page retrieval tool. It may return
  summaries and may not execute JavaScript, so client-rendered boards return nothing, and what it returns
  may be paraphrase. `shared/tools/fetch_posting.py`, run by the main session,
  reads the same pages verbatim and is tried first.
- `data/capture-routes.md` is the single record of host behaviour. Read it
  instead of rediscovering a host, trust a row only as far as its date, and
  update it after every sweep.
- Workday pages are shells; `posting-capture.md` holds the `/wday/cxs/` JSON
  route. `url:` stays the human page.
- A page nobody could read is still captured: `open: unknown`, blank
  `last_checked`, a `CAPTURE INCOMPLETE` marker, and never a requirements list
  rebuilt from a snippet. A page read with a field missing or partly
  summarised gets `CAPTURE PARTIAL`.
- A capture a browser might rescue returns `retry=chrome`; `sweep` runs those
  as one serial pass with `replaces: <slug>`. A host that defeats every lane
  becomes `route=blocked` and gets no capture agent.
- A fresh, fully read lead has `open: yes`, yet the checker still runs before
  tailoring: its job is staleness.
- The browser lanes need an authorised browser available for the session. Without
  it, a host only they can read is reported as unswept or uncaptured.

## Tooling notes

- No separately billed model API or SDK is needed for interactive use. The scripts in `shared/tools/` are
  sanctioned: deterministic work an agent should not do by hand. Do not delete
  them. Anything needing judgement belongs in a subagent or a skill.
- `sync_tracker.py` prints **problems**, which block the sync, and
  **warnings**, which never block.
- Python 3.10 or later, called as `python` (use the full path to the
  interpreter, or `py` on Windows, if `python` is not on PATH), with the
  packages in `requirements.txt` (`openpyxl`, `pypdf`). `build.py` finds
  `pandoc` and a headless Chromium itself; `snapshot_posting.py` and
  `fetch_posting.py` use the same Chromium.
- After changing a skill, an agent or a tool, run
  `python -m unittest discover -s shared/tests` and
  `python shared/tools/check_workflow_contracts.py`.
