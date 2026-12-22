---
name: apply-by-form
description: Fill a prepared job application on Greenhouse, Lever or Workday through Claude in Chrome. Called by submit-application when apply_method is greenhouse, lever or workday, and usable directly when the user points at one of those forms. It scans the form, proposes every answer in one summary, takes one approval, delegates the typing to the form-filler agent, and stops for the user before anything is submitted. Needs an attended browser; without one, use the submit-application handoff instead.
---

# Apply by form

The ATS route. It drives a real form in the user's own browser, in their own
logged-in sessions, which is the widest thing this project does. Everything
here is shaped by that.

`references/ats-patterns.md` holds the per-ATS mechanics. Read it at the start of
a run, and read the provenance note at its top before trusting a line of it:
much of that file is inherited rather than observed.

## Before anything: is this route even available

**Claude in Chrome must be connected.** If it is not, this skill cannot run, and
the honest move is the hand-off pack in
`.claude/skills/apply/references/answer-sheet.md`, not an attempt.

Check first, say which route you are taking, and say why. Until this skill has
driven a form on a given ATS from this repository, treat that run as a test:
expect the patterns file to be wrong somewhere, and fix its dates when it is.

## What this skill must not do

- **It must not submit.** The user presses the final button, or tells you to
  press it, after they have reviewed the filled form. There is no version of
  this where a session decides an application is ready to send.
- **It must not sign in or create an account.** Workday requires an account
  before its wizard starts. The user authenticates themselves, in their own
  browser. Neither this skill nor `form-filler` touches a credential.
- **It must not invent an answer.** Every value comes from
  `data/context/application-data.md`, from the job folder, or from the user in
  this conversation. A field with no source is a question for the user.
- **It must not accept a legal agreement on the user's behalf.** See below.
- **It must not move `stage`, and must not touch the tracker.** `submit-application` owns
  both, after the user confirms the send.
- **It must not navigate away from the application** to browse the company, look
  up the salary, or check anything else. One tab, one job.

### Legal agreements are never a default

Arbitration agreements, terms of service, background-check consents, data
retention and privacy consents: **each one gets an explicit yes from the user
before it is ticked.** Name the agreement, say what it is, and wait.

The plugin this file inherits from listed these under "reasonable defaults" and
ticked them with a note afterwards. That is wrong for a real person signing a
real thing, and it is the one place this skill deliberately diverges from its
source. A privacy policy checkbox on a Greenhouse form is routine and the user
will say yes in a second; an arbitration clause is a waiver of their right to
sue, and they should know they agreed to it.

## Step 1: scout

Navigate to the application form, using the URL pattern for this ATS from
`references/ats-patterns.md`:

- **Lever**: append `/apply` to the posting URL.
- **Greenhouse**: extract `boardToken` and `jobToken` from the iframe with the
  JavaScript snippet in the patterns file, then navigate to the direct
  `job-boards.greenhouse.io/embed/job_app` URL. Do this before reading the page:
  the cross-origin iframe is invisible to `read_page` and every workaround that
  is not this one is worse.
- **Workday**: append `/applyManually`. If a sign-in screen appears, stop and
  ask the user to sign in, then resume.

Then read the whole form. On Workday that means **scrolling the page**, because
`read_page` returns only the viewport, and it means using `find` for the radio
buttons, which `read_page` does not return at all.

**Do not call `get_page_text` on a large or dynamic application page.** It can
blow out the context window, and it is the one piece of the plugin's browser
guidance worth keeping verbatim.

## Step 2: propose every answer, once

Scan **all** the fields first, then propose **all** the answers in one summary,
then take **one** approval. Do not fill anything before that approval, and do
not ask about fields one at a time: the entire value of this route over the
hand-off is that the user reads one screen instead of typing forty.

Build the mapping from:

| Source | What it answers |
|---|---|
| `data/context/application-data.md` | name, contact, profiles, citizenship, right to work, availability, EEO. The source of truth, never regenerated |
| `data/jobs/<slug>/posting.md` | the requisition reference where the form asks for one |
| `data/jobs/<slug>/cv.md` and `cover-letter.md` | anything the form asks for as free text that the documents already answer, in the words already approved |
| The user, in this conversation | everything else |

### Field matching

| Form field | Answer |
|---|---|
| First name / Last name | `## Personal Information` |
| Email, Phone | `## Personal Information` |
| Location, city | `## Personal Information` |
| Country | `## Personal Information`. **Workday pre-fills United States of America and it must be changed every time** unless that is the user's country |
| LinkedIn | `## Online Profiles` |
| Website, portfolio, GitHub | `## Online Profiles` |
| How did you hear about us | `## Standard Answers` |
| Previously worked here | `## Standard Answers` |
| Right to work | country-dependent, see below |
| Sponsorship required | country-dependent, see below |
| Available from | `## Standard Answers` |
| Gender, race, veteran status, disability | `## EEO / Voluntary Disclosures` |
| Resume, CV, cover letter uploads | manual, see Step 4 |
| Desired salary | **ask**, unless `## Custom Answers` holds an approved answer for this kind of form. Inventing one commits the user to it |
| Pronouns (Lever) | no cached answer unless `application-data.md` holds one. Leave blank unless required, then ask |

A field whose section is empty or missing is a question for the user, never a
guess.

**Right to work.** Read `country` from the frontmatter and find that country's
line in `## Standard Answers`:

- Where the user holds the right to work outright (as a citizen, a permanent
  resident or a long-term visa holder), answer yes, no sponsorship. State it
  plainly; it is a real advantage and forms bury it.
- Where the right is time-limited, answer "right to work" and "requires
  sponsorship" each from the recorded line. Where a form offers one box only,
  answer the sponsorship question, since that is what the employer is actually
  asking.
- Where there is no line for the country, ask before filling. A posting that
  requires a status `preferences.md` `## Right to work` says the user cannot
  meet should never have reached this skill, since that is a triage-gate
  exclusion. If one has, stop and say so.

Anything the table does not cover, and any company-specific question ("why us",
"describe a project", a technical screening question), goes to the user as a
question inside the same summary. If they answer one, offer to append it to
`application-data.md` under `## Custom Answers`, which is what that section is
for.

### The approval summary

Show the user, in one message: every field with its proposed value, the
questions you could not answer, the legal agreements awaiting an explicit yes,
and the two PDF paths they will attach. Then wait.

## Step 3: fill

Spawn `form-filler` with the ATS type, the approved `{label, value, ref}`
mapping, the tab id and the two file paths.

It types and nothing else. It never presses a control that submits or advances
the form, it holds no file tools, and it returns JSON: `fields_filled`,
`fields_failed`, `needs_manual_upload`, `fields_unmapped`, `is_review_page`,
`stopped_early`, `notes`.

Read what comes back rather than assuming it worked:

- `fields_failed` entries get one retry from the main session, by hand, then go
  to the user as manual items.
- `fields_unmapped` means the page asked something the scan missed. Answer it
  the way Step 2 does, with the user, and re-run the fill for those fields only.
- `stopped_early: true` says the agent hit a login screen, the wrong page, or a
  point where only an advance control could continue. Handle it here.

**Workday runs one page at a time.** Six wizard pages, one `form-filler` call
each, and the main session presses "Save and Continue" between them, only after
looking at what the fill returned. Clicking it with required fields empty
produces an "Errors Found" list, which is a legitimate way to discover what a
page really requires, but it is an advance control and so it is never the
agent's to press.

## Step 4: uploads stay manual

The browser tools upload images only, so the CV and cover letter PDFs cannot be
attached programmatically. This is a hard limit, not a gap to work around.

Give the user both paths and ask them to attach the files while they review:

```
data/jobs/<slug>/<Name>-CV.pdf
data/jobs/<slug>/<Name>-Cover-Letter.pdf
```

## Step 5: review, then stop

Read the completed form back and show the user:

1. Every field and the value now in it, as filled rather than as proposed.
2. Anything still empty, and whether the form requires it.
3. The uploads, confirmed present or still outstanding.
4. Every legal agreement, and whether the user has said yes to it.

Then stop. **The user submits, or tells you to.** Nothing about this step is a
formality: it is the last moment anything can be corrected.

## Step 6: hand back

Whatever happens, control returns to `submit-application`, which owns the confirmation and
the recording. Report in one line: submitted, or not submitted and why.

Do not set `stage: submitted`. Do not write `applied.md`. Do not run
`sync_tracker.py`. A filled form is not a sent application, and even a sent one
is recorded only after the user says it went through.

## When a run teaches you something

The patterns file is inherited and undated by observation. The first real run on
each ATS will contradict it somewhere: a selector moved, a field appeared, a
tenant behaves differently. **Fix `references/ats-patterns.md` and date that
section to the day it was observed**, replacing "inherited from the plugin" with
"confirmed on this project". That is how the file stops decaying, and it is the
same discipline `data/capture-routes.md` already runs under.
