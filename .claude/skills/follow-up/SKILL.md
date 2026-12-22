---
name: follow-up
description: "Check the user's Gmail for replies to the applications this project has submitted, propose the status change each reply implies, draft a follow-up message for an application left unanswered, and after the user's confirmation write status and next_date into the job folder and sync the tracker. Use when the user asks to check for replies, \"any news\", \"did anyone answer\", \"update the tracker\", \"who ghosted me\", \"relance\", or after the tracker sync warns that a follow-up date has passed. It reads mail; it never sends, never moves a posting to submitted, and never edits the workbook directly."
model: sonnet
effort: medium
---

# Follow-up

The last stage of the pipeline, and the one with no agent: nothing chased a
submission before this skill existed, both early submissions had a blank
`next_date`, and the "flag as ghosted" rule in `CLAUDE.md` had nothing to fire
on. This skill closes that loop. It runs in the main session, because the Gmail
MCP tools are session tools and because every status change needs the user's
word.

```
/follow-up
  1. List the submitted folders and their follow-up dates
  2. Search Gmail for each employer's reply            read only
  3. Propose one status per folder, in one table       the user confirms
     and, for a first silence, a follow-up message     text in chat, the user sends it
  4. Write status and next_date, then sync             frontmatter, then sync_tracker.py
```

It is pinned to `sonnet`: reading mail, matching a reply to a vocabulary of
nine statuses and editing two frontmatter fields needs no larger model, and
the session's own model would otherwise be used for every turn.

## What this skill must not do

- **It must not send, reply, forward, draft, label, archive or delete anything
  in Gmail.** It reads. The follow-up message of Step 3 is text in this
  conversation, which the user copies and sends themselves by whatever channel
  reaches the employer; `apply-by-email` is the only skill that creates a
  Gmail draft, for applications.
- **It must not move a posting to `submitted`.** That transition is the user's
  confirmation in `submit-application`, and a thread in Gmail that looks like a
  submission is not it.
- **It must not change `status` without the user saying yes to that exact
  value.** A reply is evidence; the status is the user's call. Present the evidence,
  propose the value, wait.
- **It must not create a job folder or a contact list.** A reply from an
  employer with no folder is reported, not filed. Recruiter contact details go
  in the Contacts sheet of the tracker, which the user keeps by hand.
- **It must not hand-edit `data/Applications Tracker.xlsx`.** Frontmatter, then
  `sync_tracker.py`.

## Step 1: what is out there

Read every `posting.md` at `stage: submitted`. They live in
`data/archive/<slug>/`, not in `jobs/`: the tracker sync moves a folder
there as soon as it is submitted, so glob `data/archive/*/posting.md`
and keep the submitted ones. A submitted folder still in `jobs/` is one whose
move failed on a locked file; read it there, and the next sync moves it. For
each, note `company`,
`role`, `applied_on`, `status`, `next_date`, `apply_target` (the address the
application went to, when it went by email) and, from `applied.md` if present,
the recipient and the `Sent:` date.

Also run:

```
python shared/tools/sync_tracker.py --check
```

Its warnings name every submitted folder whose `next_date` has passed with the
status still `Applied`. Those are the ones to look at first.

## Step 2: look for replies

For each submitted folder, search Gmail with `search_threads`, read only. Two
searches per folder are usually enough:

1. `from:<employer domain> after:<applied_on>`, where the domain is taken from
   `apply_target` when there is one, otherwise from the employer's own site in
   `url`.
2. `"<role>" OR "<company>" after:<applied_on>` for ATS mail, which comes from
   `no-reply@` addresses on the ATS's own domain (`myworkdayjobs.com`,
   `greenhouse.io`, `lever.co`, `teamtailor.com`, `smartrecruiters.com`,
   `gestmax.fr`) rather than the employer's.

Open a matching thread with `get_thread` and read enough to classify it. Do not
paste whole threads into the conversation; quote the one or two sentences that
carry the decision.

Classify each reply into the tracker's vocabulary, and only that vocabulary:

| What the mail says | Proposed `status` |
|---|---|
| Acknowledgement only, "we have received your application" | `Applied`, unchanged |
| Invitation to a call or screening conversation | `Phone Screen` |
| Invitation to an interview, on site or video, with a date | `Interview` |
| A test, assignment or exercise to complete | `Take-Home` |
| Final-stage or panel interview | `Final Round` |
| An offer | `Offer` |
| A rejection, however phrased | `Rejected` |
| Nothing at all, and `next_date` has passed | `Ghosted` |

`Withdrawn` is never proposed by this skill: it is the user's decision, made
elsewhere.

**A silence is only `Ghosted` when the follow-up date has passed.** Before that
it is nothing, and the folder keeps `Applied`. When a reply exists but is
ambiguous, say so and propose nothing.

## Step 3: propose, once

Show the user one table: folder, current status, what was found (one line, with
the date of the mail), proposed status, proposed `next_date`. Then wait.

The proposed `next_date`:

- `Phone Screen`, `Interview`, `Take-Home`, `Final Round`: the date the mail
  names, if it names one, otherwise a week out.
- `Applied` with nothing found and the date not yet passed: unchanged.
- `Ghosted`: two weeks out again, once. A second silence is reported at the
  next run and the folder stays `Ghosted`; there is no third chase.
- `Rejected`, `Offer`: blank.

Anything the mail asks for that needs a reply (a date to pick, a form to fill,
a test to sit) goes in the same table as a plain question to the user. This skill
does not answer it.

### A first silence gets a follow-up message before it gets `Ghosted`

Many applications get no answer at all, and renaming one `Ghosted` does
nothing to change that. For a folder whose `next_date`
has passed with nothing found, and whose `applied.md` has no `Followed up:`
line, offer both options in the table: a follow-up message, or `Ghosted`.

If the user wants the message, write it in the conversation, for them to send:

- In the posting's language (`market: FR` in French, otherwise English), four
  to six sentences, no em dashes, under the voice rules of
  `shared/writing/cover-letter-rules.md` section 3: plain facts, no praise of
  the employer, nothing a competitor's name could replace.
- It names the role and its reference, says when and how the application was
  sent (`applied_on`, the route in `applied.md` or `apply_method`), restates in
  one sentence the experience the letter led with (read the first body
  paragraph of `cover-letter.md` or `motivation.md`; do not add a claim that
  is not in the approved documents), and asks one question: whether the
  position is still open and what the next step is.
- Say where it can go. An email application has its recipient in
  `apply_target` or `applied.md`. An application through an ATS form usually
  has no address: say so, and name what the folder does hold (a recruiter's
  name in the posting body, the careers contact on the posting page). Do not
  search for a person's address or guess one.

When the user confirms they sent it, Step 4 keeps `status: Applied`, sets
`next_date` ten days out, and records the send. The next silence on that
folder is `Ghosted`: one follow-up per application, no second chase.

## Step 4: record

For each folder the user confirmed, and only those:

1. Edit `posting.md` frontmatter, in the folder where Step 1 found it
   (normally under `archive/`): `status` and `next_date`. Nothing else. Do not
   move the folder back to `jobs/`.
   `stage` stays `submitted` whatever the status; `Rejected` and `Ghosted` are
   statuses of a submitted application, not stages.
2. If the user confirmed they sent a follow-up message, append one line to the
   folder's `applied.md`: `Followed up: <YYYY-MM-DD>, <channel>`. Where the
   folder has no `applied.md`, create it with that line under a
   `# Send log` heading and nothing else: no `Sent:` line, which only
   `submit-application` and `apply-by-email` write. That line is what stops a
   second follow-up being offered.
3. If a recruiter or hiring manager wrote by name, tell the user the name and the
   address so they can add them to the Contacts sheet. Do not add them yourself.
4. Sync:

```
python shared/tools/sync_tracker.py --check
python shared/tools/sync_tracker.py
```

Then tell the user what is now true: which folders changed, to what, and which
follow-up dates are next.

## Replies with no folder

A reply about a job this project never recorded (an application the user sent
outside the pipeline, or one from before the pipeline existed)
gets reported in the Step 3 table under "no folder", with the employer and the
role from the mail. If the user wants it tracked, the route is a
`candidature-spontanee`-shaped folder built through `apply`, then a
confirmation that it was sent, then `follow-up` again. Do not build the folder
here.
