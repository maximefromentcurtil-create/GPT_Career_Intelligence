---
name: prepare-application
description: Prepare one captured and screened job application without submitting it. Use when the user asks to tailor, prepare, draft, or get an application ready. Owns the gates, freshness check, the documents the route takes, company context file, tailoring brief, CV, cover letter or form motivation text, approval, screened-to-tailored transition, and tracker sync. Stops before any employer form or email draft.
---

# Prepare application

Prepare a complete, approved application package and stop before contact with
the employer. This skill owns `screened -> tailored`. It never submits, opens an
application form, drafts an email, or writes submission fields.

## Boundaries

- Work only in an existing `data/jobs/<slug>/` folder.
- Never score a posting. `job-screener` owns `score` and `match-analysis.md`.
- Never write `open` or `last_checked`; a posting checker owns them.
- Never infer approval from a rendered PDF. The user approves each document.
- Never overwrite an approved canonical PDF while testing a replacement. Render
  a candidate first, validate it, show it, then replace the canonical
  file only after approval.
- Never touch `data/Applications Tracker.xlsx` directly.
- This skill is the only writer of `data/companies/<key>/company.md`, and
  writes it only with the user's agreement. It never records a stage, status,
  score or date there: `company_index.py` lists those from the folders.

## Sessions

A preparation is sixty to a hundred and fifty turns, and every turn re-reads
everything already in the session. A long preparation can end with a few
hundred thousand tokens of context and re-read tens of millions of tokens in
all, most of it earlier work it no longer needed. Three rules keep
that down, and none of them changes what is written:

- **Never start here in a session that ran a sweep or a screening batch.** If
  this one did, say so and ask the user to open a new session with the slug.
  Nothing is lost: the gates, the posting and the analysis are on disk.
- **The brief is the hand-off.** Once the user has approved it, everything the
  CV and the letter need is in the job folder, the company file and
  `tmp/review/<slug>/`. Tell the user so in one line, and that starting a new
  session with "continue <slug>" (or `/clear`, then the same) carries on from
  the CV at a fraction of the cost. Offer the same once more when the CV is
  approved, before the letter. It is the user's choice each time: if they say to carry
  on here, carry on, and do not ask again in that phase.
- **A resumed run reads the folder, not the conversation.** Step 1 already
  reports existing artifacts as a resumed run; trust the brief over memory of
  an earlier session, and do not re-ask a question it records as answered.

The tool to quote when the user asks what a phase cost is
`python shared/tools/session_tokens.py`.

## 1. Resolve and report the gates

Resolve a named company, role, slug, or URL against the existing job folders.
When nothing was named, run
`python shared/tools/pipeline_report.py queue` and propose
the posting at the top of it, or the one the user picks from it. The report
orders what is waiting by score and shows its age: the postings that passed
the gate and then closed before anyone applied were all waiting in that list.
Read the whole folder and report existing artifacts as a resumed run.

Then load the employer's context from the posting's `company_key`:

```text
python shared/tools/company_index.py <company_key>
```

The index lists the postings sent, tailored, screened or still leads at this
employer and only counts the dropped and closed ones; `--all` lists those
too, and is rarely needed.

Read `data/companies/<company_key>/company.md` if the index names one. Report
the other packages at this employer (submitted, tailored, in preparation) with
the gates, so the user sees what has already gone to this recruiter.

**Say when an application here is still unanswered.** If the index shows one
or more at `submitted` with status `Applied`, or another at `tailored`, name
them and ask one question before going further: send this one as well, hold
it until those are answered, or prepare it now and decide at submission.
Recommend holding when two or more are already pending, and at a small
employer when one is. This is a caution, not a rule: an employer that
receives several applications at once from one person can reject them
together. Where the evidence allows, the better posting of two goes first.
The user decides, and their answer for the employer is a standing answer
worth offering to the company file. Open a
sibling folder's brief or letter only when the company file does not answer
something it should; anything worth taking from it goes into the company file
in Step 3, so the next package does not open it again. A posting with a blank
`company_key` gets one from the capture contract's Step 2 rule, written after
`company:`, before anything else.

All gates are reported together:

- `profile.md`, `preferences.md`, `application-data.md` and `resume/resume.md`
  in `data/context/` no longer carry the `> TEMPLATE:` marker (see "First run"
  in `CLAUDE.md`).
- `stage` is `screened` or `tailored`; a scored `lead` is allowed only when its
  body starts with `CAPTURE INCOMPLETE` and must go through stub recapture.
- `match-analysis.md` exists and `score` is at least 70 unless the user explicitly
  overrides the score gate.
- `stage` is not `closed` or `submitted`, and `open` is not `no`.
- The posting body is readable rather than a stub.

### Documents the route takes

Before writing anything, establish what the submission route accepts, because
it decides which documents get written: a full letter drafted and approved for
a route that only takes a CV and a short message goes unused, and the message
then gets written in a hurry, outside the folder. Read, in order:

1. the company file's `Employer facts`, which may record the route's format
   for every posting at this employer;
2. the posting's `apply_method`, its `data/capture-routes.md` row and the
   posting text;
3. what the user says. A referral, a recruiter or a cooptation link is a route
   the folder cannot know about, and it replaces the posting's own form for
   this application.

The route takes one or more of: a letter PDF upload, a letter pasted into a
text field, or a motivation field with a character limit. Record the answer as
the brief's `Documents:` line. A limited field gets `motivation.md`
(section 7 of `shared/writing/cover-letter-rules.md`); write a full letter as
well only if the route also takes one or the user asks for it. When the route is
not known, put the question in Step 3's batch rather than assume a letter, and
offer to record a format that holds for the whole employer in the company
file's `Employer facts`.

## Several packages at one employer

When two or more postings at one `company_key` are prepared in the same round,
in parallel sessions or one after another, settle the employer level once,
before any per-posting work. Otherwise parallel sessions each ask the same
company-level questions, the user answers in one, and the others have to be
told to read its transcript.

- **The main session goes first.** It asks the company-level questions once
  (the first-hand reason for the employer, how a referral or a recruiter is
  mentioned, standing answers) together with the route's document format,
  writes the answers to the company file with the user's agreement, and commits
  that file. Only then does it start the per-posting sessions, which read the
  company file and ask only posting-level questions: the work, a moment from
  the main experience, the posting's own facts.
- **Per-posting sessions stay in their job folder.** In separate worktrees,
  none runs the write-mode sync or touches the workbook, so the branches merge
  without a conflict on the binary file; the main session merges them and syncs
  once. A fact about the user that a per-posting session cannot write to
  `profile.md` goes into its brief under `## For profile.md`, and the main
  session applies it after the merge, with the user's agreement.
- **One recruiter reads them side by side.** Give each letter or form text its
  own main experience where the evidence allows. Review pass 3 of the shared
  letter rules already receives the sibling letters from `company_index.py`;
  pass a sibling's `motivation.md` the same way.

## 2. Check freshness

Fetch the live page once, with the script, and keep the file: the freshness
check, the stub recapture and the full-text reading below all read it.

```text
python shared/tools/fetch_posting.py --out tmp/fetch/<slug> <url>
```

- **`status=ok`**: dispatch `posting-checker` with the slug and `text: <file>`,
  on any host, `chrome` hosts included. It decides from the page's own text
  and fetches nothing.
- **Any other status**: read `data/capture-routes.md`. A host marked `chrome`
  goes to `posting-checker-browser`; other hosts go to `posting-checker`
  without a text file.
- If the web checker returns `unknown` because of URL safety, a bot or login
  wall, or a client-rendered shell, retry once with `posting-checker-browser`.
- `open: no` stops. `open: unknown` after the available lanes proceeds only with
  a visible warning carried into the final handoff.

The script decides nothing: whether the posting is open is still the
checker's answer, and only it writes `open` and `last_checked`.

If the posting is a scored stub, recapture it: with `status=ok`, run
`posting-capture` with the URL, `text: <file>` and `replaces: <slug>`;
otherwise `posting-capture-browser` with `replaces: <slug>`. Then re-run
`job-screener`, sync, and re-run the gates. Never tailor from a stub.

Delete `tmp/fetch/<slug>/` when the brief is approved.

### Read the full posting text

The user decides what they want from a role, and the letter quotes the employer,
from the posting's own words. When the body is `CAPTURE PARTIAL` because the
fetch tool summarised it, or carries passages labelled as paraphrase, read the
live page in full before writing the brief: the file `fetch_posting.py` wrote
above when its status is `ok`, and only otherwise the built-in browser's
`get_page_text`, or Claude in Chrome on a `chrome` host. This is reading, not
capture. Do not rewrite `posting.md`; copy the passages the capture lacks,
verbatim and dated, into the brief's `## Posting text not in the capture`
section, without waiting for the user to ask for a fuller description.

## 3. Write the tailoring brief

This skill alone writes `tailoring-brief.md`:

```markdown
# Tailoring brief: <Company>, <Role>

Written: YYYY-MM-DD
Market: FR | EN
CV route: fr.css | style.css
CV page target: 1 by default; record another count only when the user explicitly requests it
Documents: CV PDF + letter PDF | CV PDF + motivation.md (<limit> characters) | <other combination>, via <route>

## The role
From posting.md and, when present, `## Posting text not in the capture`. Quotes are verbatim; the rest is a summary.
- Missions: <three to five, quoting the posting's key phrases>
- Profile sought: <the requirements that decide the application>
- Context: <team or programme, site, contract, start date, as stated>
- Day to day: <two lines, labelled general knowledge of the trade, not the posting>

## Letter argument
- Why this work: <confirmed motivation, with source>
- Why this employer, if known: <confirmed reason, or unknown>
- Main experience and what it demonstrates: <experience and employer need>
- Complementary experience and what it demonstrates: <experience and need>
- Claims or interpretations still awaiting confirmation: <excluded until resolved>

### In the user's words
Asked YYYY-MM-DD, in FR | EN. Verbatim.
- The work: "<answer>"
- A moment from <main experience>: "<answer>"
- First-hand about <Company>: "<answer>" | from company.md | nothing

### Thread
Written from the answers above. Paragraphs in the order of the argument.
- Thesis: <one sentence, in the letter's language, that a recruiter should keep after one reading>
- Opening: <the post and the work the user wants, leading to the thesis>
- <Main experience>: <what it proves for the thesis> | enters by: <its link to the thesis or the opening>
- <Complementary experience>: <what it adds that the main one does not> | enters by: <its link to the paragraph before>
- Close: <practical close>

## Posting text not in the capture
Read YYYY-MM-DD from <page>. Verbatim. Omit the section when the capture is complete.
- "<passage>"

## Leading evidence
1. <achievement and requirement row>

## Claim constraints
- <requirement not fully evidenced and the wording that must not be claimed>

## Honesty limits
1. Never write <unsupported claim>; write <true version>.

## Answered questions
- Q: <question from the analysis>
  A, the user, YYYY-MM-DD: <answer>

## Deliberately not used
- <evidence omitted and why>

## ATS terms
From posting.md, YYYY-MM-DD. One term per line; " | " separates spellings that count as one term.
- <term as the posting spells it> | <other spelling or expansion>
```

The brief holds decisions and what only the user could say. It does not repeat
the gate report, the freshness result or passages already in `posting.md`,
and a fact about the user goes to `profile.md` with their agreement, not into a
section here (the one exception is `## For profile.md` in a per-posting
session that cannot write the profile). Every document step and every letter
review reads this file, so a line that decides nothing is paid for each time.

`ATS terms` feeds `shared/tools/ats_check.py`, which reports after every CV
render how many of them the PDF contains. List 8 to 15 terms, taken from the
posting's requirements and missions in its own spelling: tools, languages,
standards, methods, domain nouns and qualifications, the words a recruiter
types into an ATS search. Leave out soft skills and the role title. List them
whether or not the user has the evidence: the report checks each missing term
against `profile.md` and against this brief's `Claim constraints` and
`Honesty limits`, so the list describes the posting, never the CV. Put an
acronym and its expansion on one line (`GNC | guidance, navigation and control`).
When the brief and `profile.md` are in different languages, add the
equivalent in the profile's language after each term, because the lookup reads
`profile.md`.

`Claim constraints` is internal. It prevents unsupported language; it never
instructs a CV or letter to volunteer a weakness. Read
`data/context/preferences.md` as a binding narrative policy.

Start from the company file. Its confirmed motivation, standing answers and
company limits pre-fill the brief's `Letter argument`, `Answered questions` and
`Honesty limits`, cited as `A, company.md (<original source>)`. Do not ask the user
again what it already answers; do say which answers came from it, so the user
can correct one that no longer holds.

Put every unresolved factual question to the user in one batch before drafting.
Ask the three questions in `shared/writing/cover-letter-rules.md`, section 3,
`the user's words`, in the same batch and in the letter's language, and record
the answers verbatim under `### In the user's words`.

Open that batch with the role, before the questions: the posting's missions
and profile, quoted in full from the posting and the section above, then a
short account of what that work involves day to day, labelled as general
knowledge of the trade rather than the posting. The work question cannot be
answered from a summary: without the full reading, the sentence about the work
ends up taken from the profile or the posting instead of from the user. Write
the same reading, condensed,
as the brief's `## The role`; when resuming an older brief, add the section if
it is absent, and add `## ATS terms` the same way. File each answer,
including a first-hand answer about the employer, by its scope:

- **This posting only**: the brief.
- **Every posting at this employer** (motivation, convention or gratification,
  site and relocation, how the employer is addressed): offer to add it to the
  company file. Create `data/companies/<key>/company.md` from the template
  below the first time, and write it only after the user agrees.
- **The user, at any employer** (status of a project, an attribution,
  availability): offer to add it to `profile.md`; update the profile only after
  the user agrees. These never go in a company file.

The screening analysis supplies candidate evidence and questions, not mandatory
letter coverage. The approved brief decides the letter argument; it need not
include every requirement or every highly ranked experience. If motivation is
missing, ask a focused question before drafting. Do not infer a preference from
having performed an activity or invent an employer-specific reason.

Review the `Letter argument` section when resuming an older brief and add it if
absent, with its `### Thread`. Personal-context reviews and reusable
introductions remain inactive until the user approves their adoption. An approved
introduction is optional reference material, never a mandatory opening.

### The thread

Write `### Thread` once the answers are in, from them and the bullets above it.
It is the plan of the letter, or of `motivation.md` when the route takes that
instead, and it is what keeps the letter from reading as one block per
experience.

- **Thesis.** One sentence a recruiter could repeat after one reading: the work
  the user wants, and what their experience shows they can already do of it. Build it
  from `In the user's words` and the confirmed motivation. Never an invented arc
  or a vocation story ("ever since I was a child", « j'ai toujours rêvé »).
- **One line per body paragraph**: what it proves for the thesis, and how it
  enters, the link its first sentence makes with the thesis or the paragraph
  before. An experience that proves nothing the thesis needs leaves the plan;
  the CV carries it. Order the paragraphs by the argument, not by date.

The user approves the thread with the brief, so a weak argument is caught in five
lines rather than in a finished letter.

A letter planned slot by slot reads as one block per project with nothing
between them: each slot of `Letter argument` becomes a paragraph, and the ban on closing a paragraph with its lesson removes
the only sentences that tie it back to the post, with nothing in their place.
The link belongs at the start of the paragraph, as a transition, not at its
end, as a moral.

Show the brief and get approval before writing either document. Once it is
approved, make the one-line offer under "Sessions" before starting the CV.

### The company file

```markdown
---
company_key: <key, equal to the folder name>
names: <every company: value that maps here, separated by ";">
market: FR | EN
---
# <Company>

## Motivation
- <confirmed reason, with source>, or "No company-specific reason confirmed."

## Standing answers
- Q: <question that holds for every posting here>
  A, the user, YYYY-MM-DD (<slug or conversation where answered>): <answer>

## Letter material
Optional reference, never a fixed opening: each letter is still written for
its posting.
- Recipient block: <as approved>
- "<approved sentence>" (approved YYYY-MM-DD in <slug>)

## Employer facts
- <sites, divisions, entity names>. Apply route: see the `data/capture-routes.md`
  row for <host>; never restate it here.

## Company limits
1. Never write <employer-specific unsupported claim>; write <true version>.
```

It holds context only. No stage, status, score, `applied_on` or list of
postings: `sync_tracker.py --check` rejects job-state lines in it. A slug appears
only as the source of an answer. Divisions and country entities of one group
share the group's file, with a subsection where they differ.

## 4. Produce and approve the CV

`<review-dir>` below, and in both document skills, is `tmp/review/<slug>/`
under the project root. `tmp/` is ignored by git, so nothing in it is job
data, but it stays on disk between sessions: the first draft of each document
is still there when approval comes days later, which is what lets the lessons
step learn from the user's edits.

Invoke `tailor-cv` with the slug and say the gates and brief are complete. Read
the market-specific reference. The CV must use only evidence from `profile.md`
or a fact the user confirmed in this conversation.

For EN, render with `style.css` and validate the candidate with:

```text
python shared/tools/verify_application_pdf.py <pdf> --kind cv-en --pages 1 --expect "<name as printed on the CV>"
```

Use a different page count only for the user's explicit request, recorded in the
brief. Do not change the page target simply to make an overlong draft pass.

For FR, follow `references/cv-fr.md` and render locally with `fr.css`:

```text
python shared/cv-render/build.py <job>/cv.md shared/cv-render/fr.css <review-dir>/<Name>-CV.pdf
python shared/tools/verify_application_pdf.py <review-dir>/<Name>-CV.pdf --kind cv-fr --pages 1 --expect "<name as printed on the CV>" --render-dir <review-dir>/pages
```

One page, and the renderer recovers every source field with pypdf before it will
replace its output.

In both markets, run the ATS check on the candidate once it verifies, and
show the report with the CV, as `tailor-cv` Step 7 says. It is a report and
never blocks the CV:

```text
python shared/tools/ats_check.py <review-dir>/<Name>-CV.pdf --job-dir <job>
```

Show `cv.md` and wait before any render, as `tailor-cv`
Step 6 says, in both markets. Render to a review path first, inspect the page images for
clipping, overlap and accents, and install the canonical PDF only after the user
approves. **There is no design-tool step**: do not copy a design into another
tool or hand off for a manual export. If a render fails, fix `cv.md` and
rebuild. Do not generate a second CV or substitute a text-only derivative.

Do not continue until the user approves the CV.

## 5. Produce and approve the letter or form text

Produce what the brief's `Documents:` line names: the letter, the form
motivation text, or both. For a form text, invoke `cover-letter` asking for
`motivation.md` under section 7 of the shared letter rules, with the limit from
the brief. It is approved like a letter, and when a letter is also wanted it is
cut from the approved letter rather than written separately.

Invoke `cover-letter` with the slug and say the gates and brief are complete.
Follow `shared/writing/cover-letter-rules.md` and its market resources.
The approved `Letter argument` controls evidence selection. Show the Markdown
and wait before any render, as section 5 of the shared rules says. Render with
`letter.css`, require one page, verify the PDF and inspect its page image, show
the full letter, and iterate until the user approves it. Preserve any previously
approved letter source and PDF while reviewing a candidate; install both
replacements only after approval.

Once the letter is approved, offer to record its company-level sentences in the
company file's `Letter material`: the recipient block and any sentence that
would be true in every letter to this employer (a convention or availability
line, the motivation sentence). Offer the motivation sentence only if it
passes the swap test in section 4 of the shared letter rules. Never the
evidence paragraphs, which belong to the posting.

## 6. Move to tailored

Only after the CV and every document the brief's `Documents:` line names exist
under their canonical names, their checks pass, and the user has approved each
of them, set `stage: tailored`. Do not write `status`, `applied_on`, or
`next_date`.

Run:

```text
python shared/tools/sync_tracker.py --check
python shared/tools/sync_tracker.py
```

Report the package, any `open: unknown` warning, and that nothing has been
submitted.
