---
name: apply-by-email
description: Send a prepared job application as a Gmail draft with the CV and cover letter attached as PDFs. Called by submit-application when apply_method is email, and usable directly when the user says "apply by email", "email my application", "send my CV to", "candidature par email", "envoyer ma candidature", or points at a posting whose entry point is an email address rather than a form. It drafts, attaches and hands off; it never sends, and it never records a submission the user has not confirmed.
---

# Apply by email

For postings whose apply route is an email address, and for spontaneous
applications. The tell is `apply_method: email` in `posting.md`.

Use `apply-by-form` instead when the posting points at Greenhouse, Lever or
Workday, and the hand-off pack in
`.claude/skills/apply/references/answer-sheet.md` for every other ATS. `submit-application`
picks between them; this skill does not decide the route.

## What this skill must not do

- **It must not send.** It creates a draft. The user reviews it in Gmail and
  presses send themselves. There is no version of this where a session sends an
  application email.
- **It must not write the CV or the cover letter.** `tailor-cv` and
  `cover-letter` own those, and `prepare-application` runs them before routing here. If a
  document is missing, stop and say which one; do not improvise it.
- **It must not render or redesign a document.** By the time this skill runs,
  the PDFs are on disk. See below.
- **It must not set `stage: submitted`, `status` or `applied_on`**, and must not
  run the tracker sync, until the user confirms the send. A draft is not a
  submission.

## Required tools

- **Gmail MCP** (`mcp__claude_ai_Gmail__*`), to create the draft.
- A shell, to base64 the attachments.

No browser and no design tool is needed: the CV PDF is produced by `tailor-cv`
and sits in the job folder, and the Gmail MCP takes attachments directly.

## Step 1: load the job folder

Identify the job:

- If `submit-application` invoked this skill, take the slug it passes.
- If the user named a company or slug, match it against `data/jobs/`.
- If they said "last" or named nothing, take the most recently modified folder,
  and confirm: "Applying to <Role> at <Company>, correct?"

Read from the folder:

| File | What you take from it |
|---|---|
| `posting.md` | `apply_target`, the recipient address. Also `company`, `role`, `market` and the body, where the posting states a reference or a required subject line |
| `cover-letter.md` | the subject line (the `Objet :` or `Re:` line) and the body, from the salutation to the sign-off |
| `<Name>-CV.pdf` | the CV attachment |
| `<Name>-Cover-Letter.pdf` | the letter attachment |

**If any of the four is missing, stop and name it.** The fix is upstream:
`tailor-cv` for a missing CV or CV PDF, `cover-letter` for a missing letter, and
the user for a missing recipient address. Do not generate a document here and do
not send an application without the CV attached.

If `apply_target` is blank but the posting body carries an address, use it and
say so, and offer to fix the frontmatter. If there is no address anywhere, stop:
this is not an email application.

## Step 2: compose the email

The email body **is** the cover letter, not a summary of it and not a new note
introducing it. The letter was written for this employer and checked line by
line; anything written fresh here has been through none of that.

- **Subject**: from the letter's `Objet :` or `Re:` line, which already carries
  the exact role title and the requisition reference. Keep the reference: it is
  how a recruiter routes the application.
- **Body**: the letter from the salutation to the sign-off, as plain text. Drop
  the markdown header block, meaning the name, contact line, date and recipient
  block: those are letterhead for the PDF and they read as noise in an email
  where the sender is already visible.
- **Language** follows `market`. A French posting gets a French email, and the
  letter is already in French.
- Attach the letter PDF as well as pasting it. Some recipients file the
  attachment and never read the body; some read the body and never open
  anything. Both cost nothing.

## Step 3: attach and draft

Base64 the two PDFs from the project root:

```
python -c "import base64,sys; print(base64.b64encode(open(sys.argv[1],'rb').read()).decode())" "data/jobs/<slug>/<Name>-CV.pdf"
```

Then call `create_draft`:

```
to:          [apply_target]
subject:     [subject line from the letter]
body:        [letter body, salutation to sign-off]
attachments: [
  {filename: "<Name>-CV.pdf",           mimeType: "application/pdf", content: "<base64>"},
  {filename: "<Name>-Cover-Letter.pdf", mimeType: "application/pdf", content: "<base64>"}
]
```

The combined attachment size cannot exceed 25MB, which these are nowhere near.

Save the returned draft `id`.

**Verify before saying it worked.** Read the draft back with `get_draft` and
check that both attachments are on it. A draft created without its attachments
looks like success from here and arrives at the employer as a bare email.

## Step 4: hand off

Tell the user:

```
Draft created in Gmail:
  To:      [recipient]
  Subject: [subject]
  Attached: <Name>-CV.pdf, <Name>-Cover-Letter.pdf

Open Gmail Drafts, read it, and send it when you are happy.
Tell me once it has gone out and I will record it.
```

Then stop. The user reads it in Gmail, not here, and presses send.

## Step 5: log the draft, then stop

The application has **not** been sent at this point. Record only that a draft
exists.

Create `data/jobs/<slug>/applied.md`:

```markdown
# Application Log

- Method: Email
- Recipient: [email address]
- Attachments: <Name>-CV.pdf, <Name>-Cover-Letter.pdf
- Gmail draft ID: [id]
- Draft created: YYYY-MM-DD
- Sent: (blank until the user confirms)
- Status: Draft created, pending review and send by the user

This file is NOT evidence that the application was submitted. It is written when the
draft is created. Only the `Sent:` date above, filled in after the user confirms,
records an actual submission.
```

Leave `stage: tailored` in `posting.md`. **Do not** set `stage: submitted`,
`status` or `applied_on`, and do not run the tracker sync. Nothing has been
submitted yet, and a folder that claims otherwise is the exact drift the project
contract exists to prevent.

## After the user confirms the send

**This is not a step in the run above. Do not perform it while creating the
draft.** There is nothing to record until the user says, in their own words, that
they sent the email. Per the stage-transition table in `CLAUDE.md`, `tailored` to
`submitted` is "the user confirms. Never inferred." A created draft, an exported
PDF and an `applied.md` file are all things that exist before sending, so none
of them is confirmation.

When they do confirm, three things in order:

1. **Update `applied.md`**: fill in `Sent: YYYY-MM-DD` with the date it was sent,
   and replace the Status line with `Status: Sent`.
2. **Update `posting.md` frontmatter**: `stage: submitted`, `status: Applied`,
   `applied_on:` to the same date, and `next_date:` to the follow-up date,
   conventionally two weeks out.
3. **Re-sync the tracker**, from the project root:

   ```
   python shared/tools/sync_tracker.py
   ```

Frontmatter first, sync second. `data/Applications Tracker.xlsx` is a projection of
the job folders, so the sync has to read the new state to write the right row. The
same sync moves the folder to `data/archive/<slug>/`, so update
`applied.md` before it, not after.

**Never add a row to the tracker spreadsheet by hand**, and never tell the user
to. The workbook is generated output: a hand-typed row is overwritten on the
next sync, and opening the binary file to edit it destroys the Dashboard
formulas. Editing the frontmatter and re-running the sync is the only supported
path.

If `submit-application` is driving, hand this back to it rather than doing it
here. It owns confirmation, submission fields and the tracker sync.

## Spontaneous applications

A `candidature spontanée` reaches this skill with no posting behind it, so there
is no `match-analysis.md`, no score, and often no named recipient beyond a
generic address. `prepare-application/SKILL.md` covers how the folder gets built and how the
brief is written without a screen.

Two things change here:

- **The subject line has no role title to carry.** Say what the user is applying for
  in the employer's own vocabulary, from the brief, and keep it concrete:
  "Candidature spontanée, ingénieur automatisme et robotique" beats
  "Candidature spontanée".
- **The letter carries more weight**, because there is no posting to answer.
  Do not compensate by adding to the email body. The letter is still the email.

