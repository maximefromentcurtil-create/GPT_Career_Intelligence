# The hand-off pack

For every ATS this project cannot drive: SmartRecruiters, iCIMS, Ashby,
Teamtailor, Personio, Workable, UKG, BrassRing, Gestmax, SuccessFactors,
LinkedIn Easy Apply, and any employer's own form. Also the fallback whenever
`apply-by-form` is unavailable, meaning any session with no attended browser
connected.

**This is the most used route in the project, not the consolation prize.** Write
it that way. The goal is that the user opens one browser tab, pastes downward
through this document, attaches two files, and is done in a few minutes without
having to decide anything.

## What the pack is

Produced in the chat, not written to a file. It is a checklist for one sitting,
not a record: the job folder already holds the record, and `WORKFLOW.md` forbids a
third place where job data lives.

Four parts, in this order.

### 1. The link and the route

The `url` from `posting.md`, said as a link, plus one line naming the ATS and
anything odd about it. If the submission freshness check came back `open: unknown`,
say so here: it means nobody has confirmed the posting is live and the first
thing the user will find out is whether it still exists.

### 2. The two files

Absolute paths, both of them, so they can be pasted into a file picker:

```
data/jobs/<slug>/<Name>-CV.pdf
data/jobs/<slug>/<Name>-Cover-Letter.pdf
```

Some forms ask for a single combined document; if this one
does, say that the CV goes first and offer to note it for next time.

When the brief's `Documents:` line names a form motivation text, list
`data/jobs/<slug>/motivation.md` instead of, or beside, the letter, and paste
its approved text in full under the files with its character count and the
field's limit. On a referral or cooptation route, the URL in the checklist is
"your personal link in the <sender> email of <date>", never the link itself,
which is personal.

### 3. The answer sheet

Every field the form is likely to ask, with the user's answer already filled in,
in an order they can read straight down. Take every value from
`data/context/application-data.md` and never regenerate or improvise one. The
sheet has these rows, each filled from the section named:

| Field | Taken from |
|---|---|
| First name, Last name | `## Personal Information` |
| Email, Phone | `## Personal Information` |
| City, Country | `## Personal Information` |
| LinkedIn, Portfolio or GitHub | `## Online Profiles` |
| How did you hear about us | `## Standard Answers` |
| Worked here before | `## Standard Answers` |
| Citizenship | `## Standard Answers` |
| Right to work | see below, it depends on the country |
| Available from | `## Standard Answers` |
| Gender, Race or ethnicity, Veteran status, Disability | `## EEO / Voluntary Disclosures` |

A row whose value `application-data.md` does not hold is left blank and asked,
never guessed.

**Right to work is the field to get right, and it is country-dependent.** Read
`country` from the frontmatter, find that country's line in
`## Standard Answers` (right to work, and whether sponsorship is needed), and
give one answer, not a paragraph:

- Where the user holds the right to work outright (as a citizen, a permanent
  resident or a long-term visa holder), say so plainly, with no sponsorship
  needed: it is a genuine advantage on those postings and forms bury it.
- Where the right is time-limited, answer "do you have the right to work" and
  "will you require sponsorship" each honestly, from the recorded line. A form
  that offers only one box gets the sponsorship answer, since that is the one
  the employer is actually asking about.
- Where `application-data.md` has no line for the country, ask the user before
  filling anything. If the posting requires a status that `preferences.md`
  `## Right to work` says the user cannot meet, this application should not
  have reached here at all: that is a triage-gate exclusion, so stop and say so.

**Never invent an answer to a field this table does not cover.** Custom
questions ("why this company", "describe a project", salary expectations) go to
the user as questions. If they answer one, offer to append it to
`application-data.md` under `## Custom Answers`, which is what that section is
for, so the next application does not ask them again.

Salary expectations in particular: unless `## Custom Answers` or
`preferences.md` `## Compensation` holds an answer the user approved for this
kind of form, ask. Inventing a number commits the user to it.

### 4. The checklist

Numbered, in the order the form presents things, ending with the two steps that
are not the form:

```
1. Open <url>
2. Attach the CV PDF
3. Attach the cover letter PDF
4. Paste the answer sheet fields
5. Answer the custom questions above
6. Review and submit
7. Tell me it went through, and I will record it
```

Step 7 is the point of the whole document. Nothing gets recorded, and no stage
moves, until the user comes back and says it went in. See Step 7 of `SKILL.md`.

## What not to do

- **Do not open the form and start filling it.** That is `apply-by-form`, it
  needs a browser this route does not have, and half-filling a form the user then
  has to check is worse than not touching it.
- **Do not write the pack into the job folder.** It is scaffolding for one
  sitting.
- **Do not mark anything applied.** Producing a hand-off pack is not an
  application, and the folder stays at `stage: tailored` until the user confirms.
