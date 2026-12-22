---
name: submit-application
description: Submit or hand off one prepared job application, or record one the user already sent by another route. Use when the user asks to submit, send, apply with an already prepared package, continue a tailored application, or finish an application, and when they say they have already applied (a referral or cooptation platform, a recruiter, a form they filled themselves). Requires stage tailored and approved documents, except for an outside submission. Owns employer routing, confirmation, tailored-to-submitted, submission dates, follow-up date, and tracker sync. Never rewrites application documents.
model: sonnet
effort: medium
---

# Submit application

Take an approved package from `tailored` to the employer. This skill owns
`tailored -> submitted`. It never tailors or rewrites `cv.md`,
`cover-letter.md`, their PDFs, or `tailoring-brief.md`.

## 1. Resolve and gate

Resolve the job folder and confirm it. Require all of the following:

- `stage: tailored`; `screened` returns to `prepare-application`. If the user
  says the application has already gone out, this is not a submission to make:
  go to "Record an outside submission" below.
- `open` is not `no` and stage is neither `closed` nor `submitted`.
- `tailoring-brief.md`, `cv.md` and `<Name>-CV.pdf` exist, and so does
  every document the brief's `Documents:` line names: `cover-letter.md` with
  `<Name>-Cover-Letter.pdf`, `motivation.md`, or both. A brief written
  before that line existed means the letter pair.

Do not infer approval from file existence. If the folder does not record or the
conversation does not contain document approval, return to preparation.

## 2. Recheck freshness

Run a fresh check even if preparation happened today. Use the same routing as
`prepare-application`: known `chrome` hosts use `posting-checker-browser`; a web
checker result of URL-safety block, bot/login wall, or client shell retries once
through the browser. `open: no` stops. `unknown` proceeds with a visible warning.

### Keep a copy of the posting

Once the posting is confirmed open, keep a dated copy of the terms the user is
applying to, in case the employer edits the posting during the process:

```text
python shared/tools/snapshot_posting.py data/jobs/<slug>
```

Read the exit code; the tool prints the reason:

- **Exit 0** wrote `posting.pdf`, whose footer carries the URL and the date.
  Chrome prints that date in US month/day/year order, so record the ISO date
  the tool prints in the final report, and in `applied.md` when it exists.
- **Exit 1**: the page did not print as a usable copy (a shell, a wall, no
  role title, a timeout). Ask the user to open the posting in their own browser,
  print it with "Save as PDF", and give you the file, then run the same
  command with `--from-pdf <file>`. On a `chrome` host, go straight to that.
- **Exit 2**: a usage problem the message names (no frontmatter, no URL, no
  Chrome, a file that is not a PDF). Fix it or report it; do not ask the user
  for a print because of it.
- **Exit 3**: a `posting.pdf` already exists. Show its date to the user and
  replace it (`--replace`) only if they agree.

A posting that is gone or unreadable does not block the submission: say in the
final report that no copy was kept, and why. Do this before the sync, which
moves the folder to the archive.

## 3. Choose the employer route

Read `apply_method`; do not infer a different route.

| Method | Route |
|---|---|
| `greenhouse`, `lever`, `workday` | `apply-by-form` |
| `email` | `apply-by-email` |
| identified unsupported ATS or `other` | handoff using `apply/references/answer-sheet.md` |
| `unknown` or blank | identify and correct the route before continuing |

Use `<Name>-CV.pdf` for every route. Preparation guarantees that this
single, visually approved CV also passes the machine-readability checks. A
motivation field takes `motivation.md` exactly as approved; a letter field
takes the approved letter.

A referral or cooptation link recorded in the brief's `Documents:` line
replaces the posting's own form for this application. It is a handoff: the user
opens their personal link themselves, and the answer sheet lists the CV and the text
to paste.

Browser/form and email skills stop before the final external action. Preserve
their approval gates. Never treat a filled form, a PDF, a Gmail draft, or an
`applied.md` file as proof of submission.

## 4. Confirm and record

Ask the user plainly whether the application went through. Only an explicit yes,
or sent-mail evidence they asked this workflow to use, permits the transition.

Write these together:

```text
stage: submitted
status: Applied
applied_on: YYYY-MM-DD
next_date: YYYY-MM-DD
```

`next_date` is two weeks after `applied_on` unless the user gives another date.
For email, also set the `Sent:` field in `applied.md`; its existence alone is
not submission evidence.

Then run `sync_tracker.py --check`, run `sync_tracker.py`, and report the job,
application date, follow-up date, route, submitted documents, and whether
`posting.pdf` was kept. Never edit the
workbook directly. That sync moves the folder to
`data/archive/<slug>/`, where it keeps its tracker row and where
`follow-up` reads it from; say so in the report, so the folder's new path is
not a surprise. Anything you still need to write in the folder goes in before
the sync, not after.

## Record an outside submission

The user sometimes applies by a route this workflow never ran: a cooptation
platform, a recruiter, a form they filled themselves, sometimes from
`screened` with no approved package in the folder. The submission is real and the tracker must
show it; what this path adds is an honest record of what went out.

1. **Confirm.** The user says plainly that it went out, and when. A receipt in
   Gmail (read only) fixes the date when they have not given one; quote its
   sender, date and message id. Never infer the send from a draft, a PDF or a
   finished preparation.
2. **Write nothing after the fact.** Do not render, approve or install a CV,
   letter or form text now to make the folder look complete. Drafts already in
   the folder stay as they are.
3. **Write `applied.md`**, the send log:
   - `Route:` what they used, and that it replaces the posting's form if it does.
   - `Sent: yes, YYYY-MM-DD`, with the evidence: their words in this
     conversation and the receipt, if any.
   - What went out: the CV file, the letter, the form text verbatim. Say which
     ones are copies of what was sent and which are only the last proposed
     version, and write "not recorded" for what nobody knows.
   - When the stage was `screened`, say that `tailored` was skipped and which
     documents were never approved.
4. **Keep a copy of the posting** as in Step 2, and say in `applied.md` that
   it was taken after the send, on that day's date.
5. **Record and sync** exactly as in Step 4: `stage: submitted`,
   `status: Applied`, `applied_on`, `next_date`, then `--check` and the write
   sync. `sync_tracker.py` warns about a submitted folder with no
   `<Name>-CV.pdf` unless `applied.md` carries the `Sent:` line, which is
   what keeps an outside submission from passing unrecorded.
