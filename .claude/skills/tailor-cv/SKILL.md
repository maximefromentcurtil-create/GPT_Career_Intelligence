---
name: tailor-cv
description: "Tailor the user's CV for a job already captured and screened in this project. Use when the user asks for a tailored CV or resume, \"tailor the CV for X\", \"make me a resume for this one\", \"adapt the CV\", or a French \"adapte le CV\" / \"fais le CV pour\". Handles both markets: EN renders through shared/cv-render/ with style.css, FR through the same script with the local fr.css template. Runs entirely in the main session, including the iteration with the user."
model: opus
effort: high
---

# Tailor CV

The CV goes to a real employer under the user's name, so the standard is not
"good enough to send", it is "true in every clause, and the best true version of
their record for this posting". Tailoring means choosing, ordering and phrasing
what is already true. It never means adding.

The two files in `references/` are the market fork: exactly one of them applies
to any given CV, chosen in Step 3. They are different content conventions and
different templates, not one document translated. Both render locally through
`shared/cv-render/build.py`: `cv-en.md` produces markdown for `style.css`,
`cv-fr.md` produces a strictly structured French source for `fr.css`. The
machinery is shared; only the conventions and the template differ.

CVs default to one page in both markets, unless the user
explicitly asks for another length, which the brief records. Select the
strongest relevant roles and evidence to fit; never shrink typography or
invent continuity to fill omitted dates.

The frontmatter pins `model: opus` and `effort: high`, for the same reason the
cover letter does: the work is judgement heavy and every clause goes to a real
employer under the user's name.

## What this skill must not do

Not "happens not to do". Must not. The main session has `Edit`, a shell and
everything else, so these are prohibitions held by rule rather than by tool
grant, which is why they are written as prohibitions.

- **It must not move `stage`.** `screened` to `tailored` is owned by the `prepare-application`
  skill, which fires it only once both the CV and the letter are on disk. A CV
  alone is not a tailored application. `tailored` to `submitted` is the user's
  confirmation and nothing else.
- **It must not edit `posting.md` frontmatter at all**, including `score`,
  `open`, `last_checked` and `market`. Those have owners too. If `market` is
  wrong, say so and let the user or `prepare-application` fix it.
- **It must not touch the tracker, and must not run `sync_tracker.py`.** Nothing
  here changes frontmatter, so nothing here needs a sync. The session can run
  that script, which is precisely why this line is here.
- **It must not fetch, and must not create a job folder.** `posting-capture`
  owns URL to folder for both input paths. If there is no folder, stop and say
  so: the fix is a capture, not an improvised folder here.
- **It must not write any file in the job folder except `cv.md`** and the PDF.
  In particular it does not write `tailoring-brief.md`: `prepare-application` owns that, and a
  CV run that finds a fact worth recording there says so instead of writing it.
- **It must not use an outside design tool.** Both markets render from local
  templates (`style.css`, `fr.css`). Do not copy a master design into another
  tool or hand off for a manual export. Approved PDFs
  already on disk are left alone.
- **It must not send anything, and must not open an application form.**

## Step 1: identify the job

If `prepare-application` invoked this skill, it has already resolved the job and run the
gates. Take the slug it passes, skip to Step 3, and do not re-run Step 2.

Standalone, when the user asks for a CV directly:

- If the user named a company, role or slug, match it against the folders in
  `data/jobs/`.
- If they said "last" or named nothing, take the most recently modified folder.
- Confirm in one line: "Tailored CV for <Role> at <Company>, correct?"

If no folder matches, stop. Say the posting needs capturing first, and offer to
spawn `posting-capture` on the URL.

## Step 2: run the gates

Standalone only. Read `posting.md` frontmatter and check the folder. All three
gates, reported together rather than one at a time:

| Gate | Requirement | If it fails |
|---|---|---|
| Screened | `stage` is `screened` or `tailored`, and `match-analysis.md` exists | Stop. Offer to run `job-screener` on the slug |
| Score | `score` is 70 or above | Stop. Below the gate the CV should not be tailored. The user can override, explicitly |
| Still open | `open: yes`, and `last_checked` is recent | Offer to run `posting-checker` first. `open: unknown` is not a blocker, `open: no` is |

If a gate fails, say which one and what would clear it. Do not work around it.

Note the asymmetry with `cover-letter`: there is no "tailored CV exists" gate
here, because this skill is what produces it.

## Step 3: pick the route

Read `market` from the frontmatter:

- `EN` selects `references/cv-en.md`. The CV is written in English and rendered
  by `shared/cv-render/build.py`.
- `FR` selects `references/cv-fr.md`. The CV is written in French and rendered
  by `shared/cv-render/build.py` with `fr.css`.

If `market` is blank, infer it from `country` and the language of the posting,
then say which way you went and why, and flag that the frontmatter should be
fixed by whoever owns it. Getting this wrong wastes the whole run: the two
routes share no rendering machinery at all.

## Step 4: write the CV

### Read these before writing

| File | What you take from it |
|---|---|
| `data/jobs/<slug>/tailoring-brief.md` | **read this first.** Which evidence leads, the claim constraints, and the honesty limits that bind every claim |
| `data/jobs/<slug>/posting.md` | the role, the company, the location, the employer's actual stated requirements, in their own words |
| `data/jobs/<slug>/match-analysis.md` | the requirement-by-requirement mapping, the strength of each piece of evidence, and the gaps |
| the master CV for this market | `data/context/resume/resume.md` for EN. For FR there is no master document: `cv-fr.md` gives the source contract and `shared/cv-render/fr-example.md` the input structure, and the content comes from `profile.md` |
| `data/context/profile.md` | the work history: dates, scope, tools and accomplishments per role, in more depth than the master carries. **The authority on what is true** |
| `data/context/application-data.md` | the contact line, work authorisation, availability |
| the conventions file from Step 3 | structure, section names, length target, render command |
| `references/examples/cv-en-example.md` | EN only. The worked exemplar, for a fictional candidate. Read it before writing |

Read them from disk. The posting may already be somewhere in the conversation,
which makes it tempting to write from memory of a scroll-back rather than from
the file. That is the failure this table exists to prevent.

If `tailoring-brief.md` is missing and `prepare-application` did not call this skill, say so
and offer to work from `match-analysis.md` alone. That is a real downgrade, not
a formality: the brief is where the user's answers to the analysis's open
questions live, and where the honesty limits are written down. Read
`data/context/preferences.md` as binding application narrative policy.

If `match-analysis.md` or `posting.md` is missing, stop. Do not tailor a CV from
the posting alone.

### What tailoring is, and what it is not

The master CV is the full, honest record. The tailored CV is a **selection and
an ordering** of that record made for one reader.

Permitted, and the whole point:

- **Reorder.** Put the sections, the roles and the bullets that answer this
  posting first. A reader gives the top third of page one most of their
  attention, and what sits there is the only real decision in a CV.
- **Regroup and rename sections.** The exemplar lifts the control work out of
  the general projects section into its own "CONTROL AND ROBOTICS PROJECTS"
  heading directly under Education. That is legitimate, and for a posting built
  around that work it is what makes the CV land. The master's section names are a default, not a contract.
- **Rewrite bullets** to use the employer's own vocabulary where the underlying
  fact is unchanged. "Test protocols" becomes "definition des criteres de test"
  if that is the posting's phrase and it describes the same work.
- **Promote detail out of `profile.md`** that the master omits. The master is a two-page compromise; the profile is the full record.
  This is often the single highest-value edit available: a required competency
  can sit on a university course that the master's module line simply omits.
- **Emphasise with bold**, sparingly, on the terms the posting asks for.
- **Drop bullets** that do not serve this posting.

Not permitted, ever:

- Inventing a responsibility, a tool, a metric, a standard or a scope.
- Changing a job title, an employer name or a date.
- Rounding a number up, or moving a metric from one project to another.
- Claiming a level of mastery the sources do not support. "Used on one project"
  is not "proficient in", and "proficient in" is not "expert".
- Writing around an honesty limit from the brief by choosing a vaguer verb. If
  the limit says the motor-driver design was somebody else's, the fix is to
  claim subsystem leadership, not to write "worked on the motor driver".

### Banned phrasing

A CV goes wrong differently from a letter. It has no argument to inflate and no
transitions to fake, so the machine-writing tells that reach it are the ones
that live inside a single bullet: a verb chosen to sound bigger than the work,
an adverb doing a fact's job, and a participle clause telling the reader what to
conclude. Those three, plus the shape below, are the whole list.

The lists below share their reasoning with the Voice guidance in `shared/writing/cover-letter-rules.md`
section, cut down to what can occur in a bullet. Where the two overlap the
wording is the same on purpose.

#### Banned shapes

- **The "X rather than Y" formula**, in any form. Banned outright, and it applies to the CV exactly as it does to the
  letter. The shape: "at system level rather than a single point-to-point hop",
  "an ordering rather than an invention". It defines a thing by what it is not,
  and it reads as machine written. State the positive claim and stop. A plain
  comparative verb is not the banned shape; the appositive contrast is.
  It is one member of a family, and the whole family is banned: "not X, but Y",
  "it is not X, it is Y", and any bullet or summary sentence that establishes a
  claim by first denying its opposite.
- **Participial tails.** A present participle clause bolted onto the end of a
  bullet to add significance the bullet did not earn: "..., enabling faster
  integration", "..., demonstrating strong ownership", "..., contributing to
  accelerating development". This is the single most common machine tell in a
  CV, and it is subtle here because the tail is often *nearly* a result. The
  test is whether the clause states an outcome that happened or an interpretation
  the reader is being handed. **A real result is not a tail**: "cutting
  integration time from three days to one" is a fact and stays, as its own
  clause or its own sentence. "Enabling faster integration" is the same
  sentence with the fact removed, and it goes.

#### Banned words

A closed list, checked by name in Step 5.

- **Inflated verbs**: "spearheaded", "orchestrated", "pioneered", "drove",
  "utilised", "leveraged", "championed", "delivered" where it means finished.
  Use the verb for the thing the user did: built, ran, tested, wrote, led, measured,
  debugged, trained, specified. A plain verb next to a real number reads as
  competence; an inflated verb next to the same number reads as padding.
- **Magic adverbs in the summary**: "deeply", "fundamentally", "remarkably",
  "uniquely", "particularly", where the adverb is asked to carry the weight a
  fact should carry. The summary is the only written part of the CV and the only
  place these get in. "Deeply experienced in control" says less than the tuned
  balancing robot said on its own.
- **Corporate abstraction**: "synergy", "ecosystem" and "landscape" used for a
  field, "passionate about", "proven track record", "results-driven",
  "detail-oriented", "team player". A named framework is not this: ROS 2 is a
  real product with a real name and stays.
- Straight quotes and plain arrows only. No curly quotes, no unicode arrows.
  The renderer does not need them and they are a machine's fingerprint.

#### Not banned, and do not correct toward these

Each of these has been mistaken for a fault, and deleting it makes the CV worse.

- **A real sequence of stages, even in threes or fives.** "Modelling,
  identification, controller design, tuning, field test" and "from circuit
  design through integration, test and field demonstration" name actual steps in
  actual work, and they are the most technically credible lines on the page. The
  tell is three abstractions in a row, not five named stages.
- **Bold on the posting's own terms**, sparingly, per the conventions file, and
  the bold in the header and employer blocks, which is layout that `style.css`
  and `fr.css` select on.
- **A bullet that opens the same way as the one above it**, when that is the
  clearest phrasing. Varying the verb to avoid repetition is how a bullet ends
  up with an inflated one.

Select whole roles by relevance to the posting and the page budget. A tailored
CV may omit less relevant roles; it is not a complete employment-history form.
Do not alter the dates or attribution of retained entries. Follow the market
reference for structure and the French experience-block budget.

### Honesty, the part that matters most

**Nothing on the CV may be unsupported by `profile.md`, the master CV, or
something the user has said in this conversation.** Not softened,
not extrapolated, not rounded up. If a detail is ambiguous, leave it out. An
omission costs nothing. An invention that surfaces in a technical interview
costs the application, and a CV is the document an interviewer reads line by
line with the candidate in the room.

Three specific locks, all checked explicitly in Step 5. They are the same three
the `cover-letter` skill holds, because they are facts about the user rather than
facts about a document:

1. **Company attribution lock.** For every bullet naming an employer or a
   project, confirm the metric and the action belong to *that* employer or
   project, in *that* date range. Never combine achievements from two places
   into one bullet. This is the easiest error to make and the hardest for a
   reader to forgive.
2. **Tense lock.** A role is present tense only if its end date is literally
   "Present", or the source says it is ongoing. Every other role is past tense.
3. **Scope lock.** Do not inflate seniority, headcount, budget or duration
   beyond what the source states. Do not stretch a project's dates. On a CV this
   most often goes wrong on team size and on who led what.

The brief's `## Honesty limits` section outranks all of this: it is the list of
claims already established as off limits for this specific application, usually
because the user answered a question about them. Treat each one as a hard ban on a
form of words, not as a caution.

### Output

Write `data/jobs/<slug>/cv.md` in the exact structure the conventions
file specifies, following it literally.

One filename, both markets, no company slug in it. `cv.md` is the render input
in both markets. Metadata may sit in HTML comments, never as visible CV text.

No YAML frontmatter on `cv.md`. The job folder's frontmatter lives in
`posting.md` and this skill may not touch it.

## Step 5: the mandatory check

Go through the CV line by line before showing it to the user. Do not skip this
because the draft reads well, and do not skip it on a redraft: reordering
bullets is the most common edit and the one that silently breaks point 7.

1. Every punctuation mark checked for em dashes. Replace any with a hyphen, a
   comma, a colon, or a new sentence. This applies to the French CV too. Check
   the quotes and arrows in the same pass, per the banned words list.
2. Every entry in **Banned words** looked up by name, one at a time, and every
   entry in **Banned shapes** read for. The words are a lookup and the shapes
   are a reading, so they are two different passes over the page and not one
   impression of it. Read the bullets for participial tails last and hardest:
   it is the tell this document actually produces, and a redraft introduces it,
   because a tail is what a bullet turns into when it is polished rather than
   rewritten. Then check the **Not banned** list in the other direction, that
   nothing true was cut to dodge the first two.
3. Every honesty limit in `tailoring-brief.md` checked against the actual words
   on the page, one at a time. Quote the limit, quote the line, say it clears.
4. Every metric, employer name and date checked against the source, per the
   attribution lock.
5. Every verb tense checked against that role's end date, per the tense lock.
6. Every skill in the skills section traced to a project or a course that
   appears elsewhere on the CV or in the profile. A skills list is the easiest
   place to overclaim and the first thing an interviewer picks from.
7. Every leading item, meaning the summary and the first bullet of each of the
   top three entries, traced forward to a requirement the posting actually
   stated. Item 4 asks whether a claim is true, this one asks whether it earns
   its position. A CV can be entirely true and still lead with the wrong three
   things.
8. Length checked against the conventions file and brief. Both markets default
   to one A4 page unless the user explicitly requests another length. FR has a
   four-experience target. Over is a cut, not a rounding error: cut wording and
   less relevant evidence, never the typography. Check the page count on the
   rendered PDF, not by eye on the markdown.
9. The header block checked against the conventions file. For EN this is the
   layout failure the pipeline actually produces, see `cv-en.md`.

## Step 6: produce the PDF

**Show the Markdown first.** Before the first render, give the user a link to
`cv.md`, what it leads with and the honesty limits it respects (Step 7, points
1 and 3). Tell the user they can edit the file themselves. Wait for their go:
the wait comes only before the first render, and a revision they asked for is
rendered
once it passes Step 5. Copy the version you showed to
`<review-dir>/cv.first-draft.md` the first time, and to
`<review-dir>/cv.written.md` after every write. Re-read `cv.md` from disk
before rendering, as in Step 8.

Render to the review directory, `<review-dir>`, which is `tmp/review/<slug>/`
under the project root (ignored by git, never job data, and kept on disk
between sessions until the lessons step of Step 8 has run), never straight
to the canonical path, so an approved PDF stays in place until the user approves
its replacement. The conventions file holds the exact commands:

- **EN**: `shared/cv-render/build.py` with `style.css`, then
  `verify_application_pdf.py --kind cv-en --pages <N>`, as in `cv-en.md`, where
  `<N>` is the brief's page target: 1 unless the user asked for another length.
- **FR**: `shared/cv-render/build.py` with `fr.css`, then
  `verify_application_pdf.py --kind cv-fr --pages 1 --render-dir <review-dir>/pages`,
  as in `cv-fr.md`. There is no design-tool step: no design copy, no manual
  export.

Then, in both markets, run the ATS check on the candidate PDF:

```text
python shared/tools/ats_check.py <review-dir>/<Name>-CV.pdf --job-dir data/jobs/<slug>
```

It prints an ATS index: how many parse checks pass on the extracted text
(name and contact at the top, the experience, education and skills sections,
headings read as words, no ligatures, one date style), and how many of the
brief's `## ATS terms` the PDF contains. **It is a report, never a gate**, and
no step waits on its numbers. There is no universal ATS score; this is the
project's estimate. If the brief has no `## ATS terms`, the keyword half
reports that and the parse half still runs; say so, since `prepare-application` owns
the brief.

Install the candidate as `<Name>-CV.pdf` in the job folder only after
the user approves it.

`style.css` for EN and `fr.css` for FR, never `letter.css`. The latter is the
cover letter layout.

If the render fails, **say so plainly and stop at the markdown**: the content is
written and reviewable, only the PDF is blocked. Never report success without a
PDF on disk.

## Step 7: present

Show the user:

1. **What it leads with**: the summary in full, and the top three entries in
   order with one clause each on why they are in that order.
2. **What changed from the master**: what moved, what was promoted out of the
   profile, what was cut. Three or four lines, not a diff.
3. **The honesty limits**, each with the line that respects it. This is short
   and it is the part the user should actually read.
4. **Open items**: anything from the brief's `## Answered questions` that is
   still a question, and anything the posting asked for that the CV cannot
   answer. These are questions only the user can answer, so put them to the user
   as questions.
5. **Length**: pages for EN, blocks used against the budget for FR.
6. **The ATS index** from Step 6: the index line, any parse WARN, and the
   missing terms, each with what the report said about it. A missing term
   that `profile.md` mentions is a question for the user ("the posting asks for
   X and the profile has it from Y; add it?"), asked only when it is true of
   a role or project on this CV. A term the profile does not mention, or that
   the brief's limits name, is listed and not proposed. An INFO line about a
   section named for the posting is the price of that choice, not a fault.
7. **The file paths**, `cv.md` and the PDF.

Do not paste the whole CV back as text. Unlike the letter, it is long, it is
structural, and the PDF is the thing the user will actually look at.

## Step 8: iterate

Ask what to change: which experience leads, how much space each entry gets,
whether a section should be regrouped, the summary's angle, the skills ordering.
The iteration loop is where a CV gets good, so use what the main session has:
the sources are read, the draft is in context, and the user's actual words arrive
unrelayed.

Re-read `cv.md` from disk before every redraft and every render, even when the
change asked for is in chat. If it differs from `<review-dir>/cv.written.md`,
the user edited it: say in one line what changed, keep their text, build the
next change on top of it, and refresh `cv.written.md` so the same edit is not
reported again. Never redraft from the version in context. If their
edit breaks a Step 5 rule, put that to them as a question rather than reverting
their words. The review directory stays on disk between sessions; if
`cv.written.md` is absent all the same, take the file on disk as the baseline
and say that you cannot tell what changed since your last draft. Then redraft
in place, then **re-run the Step 5 check against the
new text**, then re-render and re-run the ATS check. The check is per draft,
not per session.

Never raise the keyword count by any means but a true clause. A term goes in
only where it names something the profile shows was done in that role or
project, at the scope the profile states. A keyword line, white text, or a
term repeated to lift its count is out, whatever the index says.

If the user supplies a fact the profile files do not carry, the CV may use it, and
afterwards it belongs in `profile.md`. Offer that, do not do
it silently: those files are the source of truth for every future application,
and an accurate profile is worth more than any one CV. If the fact is a
constraint on what may be claimed rather than a new achievement, it belongs in
the brief's `## Honesty limits` as well, and `prepare-application` owns that file, so say so
rather than editing it here.

Stop when the user is happy. The stage transition and the application itself are
not this skill's to make.

Once the user approves, compare the first draft with the approved CV:
`git diff --no-index --word-diff <review-dir>/cv.first-draft.md data/jobs/<slug>/cv.md`.
From their changes, propose at most three lessons that would hold for another
CV, each one sentence with a before and after quote. A change to this
posting's emphasis is not a lesson. Add the ones the user keeps under
`## Lessons from the user's edits` in `references/cv-en.md` or `cv-fr.md`, and
nothing without their yes. There is no paragraph stock for the CV. Approval in
a later session changes nothing, since the first draft is still in
`tmp/review/<slug>/`. If `cv.first-draft.md` is missing, skip this and say
there is no first draft to learn from; never use a mid-iteration version as
the baseline. Once the lessons are settled or declined, delete the CV's files
from the review directory.
