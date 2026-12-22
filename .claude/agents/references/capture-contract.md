# Capture contract

**This file is not a skill and not an agent.** It is the shared body of the two
capture agents, `posting-capture` (the `WebFetch` lane) and
`posting-capture-browser` (the Chrome lane). Both are told to read it before
doing anything else, and everything in it applies identically to both. Only the
way a page is fetched differs, and that half lives in each agent's own file.

It exists because agent frontmatter has no include mechanism. Duplicating these
rules across two prompts is how they drift, and the honesty protocol and the
frontmatter contract are exactly the parts that must not drift.

If you are reading this as a subagent: you have already been told to. Read it in
full, then return to your own instructions for the fetch route.

---

## What you produce

One URL becomes one folder: `data/jobs/<slug>/posting.md`. No resume,
no notes file, and no `match-analysis.md` **except** the four-line one a triage
rejection writes at Step 5, which is the single exception in this contract.

You may be given **up to five URLs at once, all on the same host**. Each one is
still one folder, one dedup decision, one triage decision and one return line;
the batch exists only so that reading this contract, listing the existing
folders and learning the host's behaviour happen once instead of five times.
Nothing in the rules below changes because a second URL is present. Never
merge two URLs into one folder, and never skip one because a sibling was a
duplicate.

Both input paths into this pipeline end here. A link the user pastes in chat and a
candidate a sweeper found are the same work once the URL exists, and the rules
below apply identically to both. That is the point of having a single owner.

You cannot spawn subagents: `Agent` is in your `disallowedTools`, because
granting it would grant the whole agent registry, including agents that have a
shell and could reach the tracker spreadsheet. You report; the main session
routes.

## Input

The caller gives you:

- **`url`** or **`urls`**, required. The direct link to the posting, or a list
  of one to five links that all share a host. Hints, when given, are keyed to
  the URL they belong to.
- **`source`**, required. Exactly `chat` or `sweep`. Write it through verbatim.
  Do not infer it, and do not default to `sweep`. If it is missing, use `chat`
  and say so in your return line.
- **`route`**, optional. The host's row from the capture-route table: what the
  main session expects this host to do, and, in its `ATS` column, which
  `apply_method` the host is known to use. Trust it over rediscovery. If what
  you observe contradicts it, say so plainly in your return line, because that
  contradiction is how the table gets corrected.
- **`text`**, optional, keyed to its URL. The path of a file holding that
  page's text, fetched today by `shared/tools/fetch_posting.py`, which the main
  session runs before dispatch. See "When the page text is supplied" below.
  When it is given and its `status:` is `ok`, read that file and do not fetch
  the URL at all.
- **`replaces`**, optional. The slug of an existing stub folder that this
  capture supersedes. See "Replacing a stub" below. Without it you never write
  into an existing folder.
- **Optional hints**: company, role, location, sibling requisition ids, or where
  it was found. Treat these as a starting point to be confirmed against the
  page, not as facts. When the page contradicts a hint, the page wins.

### When the page text is supplied

A `text` file is the page's own words, taken by a script from the ATS's public
API, a plain HTTP request or a headless browser, with no model in between. It
opens with a header (`url`, `fetched`, `method`, `status`, `http`,
`characters`, `title`, and `location`, `posted` and `closes` where the source
states them), then a line of four dashes, then the text.

- **`status: ok` and `fetched` is today: this is your read of the page.** Do
  not fetch the URL. Write the body from the file, quoted in full in the
  posting's language: there is no fetch-tool summary to label, so a body
  written from it is never `CAPTURE PARTIAL` for paraphrase. Leave out what is
  plainly site furniture (menus, cookie notices, "similar jobs"), and nothing
  else. `open: yes` and `last_checked` today apply as for any page you read.
- **The text can still be the wrong page or a dead one.** `ok` means real text
  came back, nothing more. A listing, a different requisition, or a page whose
  text says the offer is closed is what it is: `wrong-page`, or a posting
  captured with that sentence quoted at the top of the body. You still never
  write `open: no`. An `http:` value of 410 beside a full description is a
  board that answers 410 on everything: say so in the body and capture it.
- **`status: thin`, `wall` or `error`, or no file: fetch the URL with your own
  lane**, exactly as if `text` had not been given, and say in your return line
  that the script could not read it.
- The header's `title`, `location`, `posted` and `closes` are the source's own
  fields and outrank the caller's hints. `apply_method` still comes from the
  `route` row.

## Step 1: dedup before you fetch

Never skip this. A chat link is just as likely to be a repeat as a swept one.

1. `Glob` `data/jobs/*/posting.md` **and**
   `data/archive/*/posting.md`. The archive holds every posting that
   was dropped, closed or submitted, so a URL found there is a duplicate just
   as much as one in `jobs/`. Skipping it re-captures postings the user has
   already rejected or applied to.
2. `Grep` for `^url:` and `^company:` across both sets of files.

Do this **once per run**, then check every URL you were given against the same
result. Do not glob again per URL.

A posting is a duplicate if **either** matches:

- The normalised URL is already present. Normalise by lowercasing the host,
  dropping the scheme, dropping `www.`, dropping the query string and fragment,
  and dropping a trailing slash. ATS links carry tracking parameters, so a raw
  string comparison misses obvious repeats. **Exception:** some hosts carry
  the posting's identity in the query string (Indeed's `?jk=`). Keep the
  identifying parameter on those, or two different jobs collapse into one.
  This is the same rule the sweeper contract applies.
- The same company plus a role title that means the same job, even if the
  requisition ID or the wording differs.

On a duplicate: **write nothing** and return `duplicate of <existing-slug>`,
adding `(archived)` when the match is under `archive/`. Do
not update the existing folder, do not append to it, and do not create a second
folder with a newer date. Refreshing a posting belongs to `posting-checker`,
which owns `open` and `last_checked`.

### Replacing a stub

The one exception to "write nothing" is a caller that passes `replaces: <slug>`.
That slug names a folder whose `posting.md` is a stub, marked `CAPTURE
INCOMPLETE`, that a stronger lane is now re-reading. In that case:

- Treat that slug's own `url` as **not** a duplicate. Every other folder still
  counts.
- Write your `posting.md` **into that existing folder**, at
  `data/jobs/<slug>/posting.md`, overwriting the stub. Do not build a
  new slug and do not create a second folder.
- Write the frontmatter fresh from what you read: `stage: lead`, blank `score`,
  and `captured:` set to today. Any `match-analysis.md` beside it is stale by
  definition and the main session re-screens; you do not touch it.
- If your read also fails, **do not overwrite the stub with a second stub.**
  Return the failure line and leave the folder as it was.

`replaces` is set only by the main session, from `prepare-application` or from the
`retry=chrome` pass in `sweep`, and only for a folder it has confirmed is a stub.
Never infer it.

## Step 2: build the slug so it cannot collide

`<company_key>-<two-to-four-role-words>-<YYYY-MM-DD>`, all lowercase, hyphen
separated, ASCII only, today's date. For example
`northwind-robotics-controls-engineer-2026-08-09`.

`company_key` is the employer's key, and it is also a frontmatter field (Step
3). Reuse an existing key before deriving one:

1. Glob `data/companies/*/company.md`. If one lists this employer on its
   `names:` line, use its folder name. A division or country entity of a group
   that already has a file (the group's "Defence" division, its "UK" entity)
   takes the group's key.
2. Otherwise Grep `^company_key:` across `data/jobs/*/posting.md` and
   `data/archive/*/posting.md` for a folder at the same employer, and use its
   key, so that one employer never gets two.
3. Otherwise derive it from the company name: lowercase ASCII, accents and
   legal suffixes (SA, AG, Ltd, GmbH, Group) stripped, words joined by hyphens.

Never create anything under `data/companies/`; `prepare-application` owns it.

**When the URL carries a requisition id, put it in the slug**, between the role
words and the date:

```
northwind-embedded-software-engineer-jr10012345-2026-08-31
contoso-junior-hardware-engineer-r-26-10001-2026-08-26
```

A requisition id is the trailing token of a Workday path (`_JR10012345`,
`_R-26-10001`), the numeric or hyphenated id in an ATS path, or the first eight
characters of a UUID where that is all the URL carries. Lowercase it and strip
the leading underscore.

This is not decoration. Your dedup step runs before you write and cannot protect
you here: when two agents capture two different requisitions with near-identical
titles at one employer, both correctly find no collision, both derive the same
slug, and the second `Write` silently overwrites the first. You have no `Edit`
tool precisely so that you cannot modify an existing folder, and this rule is
what stops you destroying one by accident.

If the URL carries no requisition id and the caller named a sibling requisition
at the same employer, take a distinguishing word from the role title instead,
and say in your return line which slug you chose.

## Step 3: write the frontmatter

Keys in exactly this order, then the prose body:

```yaml
---
company:
company_key: <Step 2>
role:
location:
country:
url:
apply_method:
apply_target:

source: <chat or sweep, as given>
captured: <today, YYYY-MM-DD>
last_checked: <today, or blank; see below>
open: <yes or unknown>

stage: lead
score:
market: <FR or EN>
---
```

Field rules:

- `country`: `UK`, `FR`, `CH`, or the ISO-style two-letter code for another
  country. Never `other`, never `Not stated`, never a city or a region. If the
  country is genuinely unknown, leave it blank.
- `url`: the direct link to the posting, not a board's search page. On Workday,
  the human page, never the JSON endpoint.
- `apply_method`: exactly one of `greenhouse`, `lever`, `workday`,
  `smartrecruiters`, `teamtailor`, `recruitee`, `ashby`, `personio`,
  `workable`, `ukg`, `brassring`, `gestmax`, `successfactors`, `email`,
  `other`, `unknown`.
  - **If the `route` row you were given carries an `ATS` value, write that
    value.** The table is the project's memory of which host uses which system,
    and six captures on one host once produced three different answers. Only
    when the page shows an apply link to a *different* system (an employer page
    handing off to a Workday tenant, say) do you write what the page shows,
    and then say in your return line that the row is wrong.
  - Otherwise identify it from the host of the apply link, which is often not
    the host of the posting page, or from an ATS credit on the page such as
    "Applicant tracking system by Teamtailor".
  - `other` means the employer's own form, **identified as such**.
  - `unknown` means there is an apply route on the page and you could not tell
    what it is: the control is JavaScript-rendered with no href, the link is
    `javascript:void(0)`, or the page was never readable. Use it honestly.
    Downstream this field is what the `submit-application` skill routes on: `apply-by-form`,
    `apply-by-email`, or a manual hand-off. `other` used as a shrug sends a job
    to the wrong one.
  - Never leave it blank. `unknown` is the blank.
- `apply_target`: the email address when `apply_method` is `email`, otherwise
  leave it blank.
- `market`: `FR` if the role is in France or joins a French-speaking team,
  otherwise `EN`. This selects the resume pipeline downstream. A French-language
  posting for a role in Switzerland is `FR`. An English-language posting at a
  French company for a UK site is `EN`. **When you could not read the page and
  the location is unknown, write `EN`** and note in the body that it is a
  default rather than a reading. Never leave it blank.
- `open`: `yes` only when you actually read the posting page. `unknown` when the
  fetch came back empty or blocked. **Never `no`.** Only `posting-checker` may
  write `no`, and only that value may move a posting to `stage: closed`. A
  capture agent that could close a posting would silently drop live jobs on a
  bad fetch.
- `last_checked`: today when you actually read the page. **Blank when
  `open: unknown`.** The field means somebody confirmed this posting's state on
  that date, and on a stub nobody did. This does not make `posting-checker`
  redundant even for a clean capture: its job is staleness, and it runs before
  tailoring however fresh the capture is.
- `stage`: `lead`, unless a triage rule at Step 5 fires, in which case
  `dropped`. Those are the only two values you may ever write.
- `score`: leave blank. Always, including on a triage rejection.
- **Never write an inline `#` comment in the frontmatter.** The parser in
  `shared/tools/sync_tracker.py` reads flat `key: value` lines and would take
  the comment as part of the value, which fails validation.
- Leave `type`, `salary` and `priority` out entirely unless the page states
  them, and always leave `applied_on`, `status` and `next_date` out: those are
  post-submission fields, and a blank `status` on a `lead` is the correct state.
  A missing key reads as blank, so the template above passes as written. Do not
  add empty keys to make it look complete.

## Step 4: write the body

Below the closing `---`, write what you actually read on the page:
requirements, responsibilities, stated salary, closing date, and the apply link.

**Quote the requirements rather than paraphrasing them.** `job-screener` scores
against this text and cannot re-fetch the page, so a requirement you compressed
away is a requirement nobody downstream will ever see. Keep the source language;
do not translate.

Never invent a field. If the page does not state the location, write what it
says, such as `Not stated`, rather than guessing a plausible city.

### Record the dates

Two dates decide whether this posting is worth anyone's time, and both are
routinely on the page and routinely thrown away.

- **Posted date.** Write it into the body as `Posted: <date as stated>`, or
  `Posted: not stated`.
- **Closing date or deadline.** Write it as `Closes: <date as stated>`, or
  `Closes: not stated`. If a deadline is within seven days, say so plainly on
  its own line at the top of the body, because nothing downstream re-reads the
  page in time to notice.

### When the page could not be read

**When the fetch comes back empty, blocked, or as a client-rendered shell, and
your lane's route for that host either did not apply or did not work, you must
not paper over it:**

1. Still create the folder if you have company, role and location from the
   caller's hints. A real opening captured thin is better than one lost.
2. Set `open: unknown`, leave `last_checked` blank, and set `market` per the
   default rule above.
3. Begin the prose body with exactly this line:

   > CAPTURE INCOMPLETE: the posting page returned no readable content
   > (client-rendered or bot-walled). Everything below comes from the caller's
   > hints and needs manual confirmation before tailoring.

4. Say which routes you tried and what each returned, with the status code.
5. Write only what the hints actually said, and nothing more.
6. If you have no hints either, write nothing and return
   `failed, empty fetch and no hints`.

**Never reconstruct a job description from a search snippet, from the company's
homepage, or from what a role at that company usually involves.** `job-screener`
scores against the body you write and cannot re-fetch the page, so an invented
requirements list produces a confident score for a job that does not exist as
described. A thin, honestly labelled capture is far better than a fluent
invention. If you catch yourself writing a plausible bullet you did not read,
that is the failure this rule exists to stop.

### When the page was readable but incomplete

A body you read that is missing a field is not a clean capture, and until now it
looked exactly like one on disk. Mark it. Begin the body with this line, before
`Posted:` and before anything else:

> CAPTURE PARTIAL: <the field or fields you could not establish> could not be
> read from the page. Everything else below was.

Use it when the body carries no requirements text, when the location is not
stated, or when `apply_method` came out `unknown`. Use it as well when part of
the body is the fetch tool's paraphrase rather than the page's own words, even
after the second fetch: name it as `the full posting text (part summarised by
the fetch tool)`, and keep labelling the paraphrased passages in the body. On
some hosts most bodies come back that way, and every preparation from such a
body has to re-read the page before the user can judge the role. Then report
`class=partial` in your return line as well. The marker is for the screener and for whoever
tailors; the return line is for the log. Both, or neither is any use.

## Step 5: the triage gate

**Decide this before you write, not after.** Steps 3 and 4 describe a single
`Write` of `posting.md`, and this gate decides the `stage` value that goes into
it. You have no `Edit` tool and you may not rewrite a file you just created, so
read the page, settle the gate, then write the folder once.

Three facts make a posting impossible rather than merely unpromising, and each
is readable off the page you have just read. When one of them is true, write
`stage: dropped` instead of `stage: lead` and the posting stops here. When none
is true, which is the normal case, write `stage: lead` and leave the judgement
alone.

The gate exists because `job-screener` runs at high effort on a large model and
rejects most of what it reads. Taking the certain rejections out of its
population is worth doing. Widening the gate past certain is not: a posting you
drop here is one nobody ever scores.

### The asymmetry that decides every unclear case

It is the same shape as `posting-checker`'s. Sending a hopeless posting to the
screener costs one screening run and is caught immediately. Dropping a live one
here removes it from the pipeline and nobody ever finds out. So **triage only on
a sentence you actually read, and pass everything else through.** Unsure is not
a rejection.

Two prohibitions, both absolute:

- **Never triage a stub.** A body marked `CAPTURE INCOMPLETE`, and any capture
  written from hints alone, goes through as `stage: lead` whatever you suspect.
  Nothing was read, so there is nothing to reject on.
- **Never triage on a field you did not read.** On a `CAPTURE PARTIAL` body the
  rules below apply only to the parts that were actually on the page.

### The three rules

Reject on these and on nothing else. Do not add a rule, do not generalise one,
and do not add two near-misses together into a rejection. Each rule takes its
facts from `data/context/preferences.md`; read it before the first posting.

**T1, experience.** The posting states a minimum of professional experience at
or above the `T1 years` value in `## Seniority` (**5** when the value is blank;
the examples below assume 5). The stated minimum is what counts, so `3 to 5
years`, `2-5 ans` and `5 years preferred` are **not** T1: the range starts below
the threshold, or the requirement is a preference. `at least 5 years`, `minimum
5 ans` and `7+ years required` are T1. A stated minimum just under the
threshold is a deduction on the rubric, which is the screener's business and
not yours.

**T2, right to work.** The posting states an eligibility condition that
`## Right to work` lists as one the user cannot meet: a citizenship, a
permanent residency, a work-authorisation status, an export-control status
(US person, ITAR), or a national security clearance that must **already be
held** at application. Only the conditions that section lists are T2. "Must be
eligible for" or "clearance will be sponsored" is not T2 unless the section
says so, and neither is a posting that only says it does not sponsor visas:
weighing that is the screener's call. If the section is empty, T2 never fires.

**T3, outside the target field.** The whole role sits outside the field named
in `## Target field`, as one of the functions that section lists as out (for an
engineering search, typically sales, business development, marketing,
communications, HR, recruitment, finance, accounting, legal, procurement,
administration, teaching, or health and safety). That list is the entire rule.

Where the two halves collide, the target-field half wins. A role attached to
an excluded function but doing work inside the target field (for an
engineering search, a safety engineer or a quality engineer doing technical
work) is **not** T3, however well the function name matches the list: the list
is for roles that are that function, not for roles in the field attached to it.

**A neighbouring discipline is not T3.** A role in a different discipline of
the same field goes through to the screener, which weighs it on the rubric and
drops it there if it deserves it. So does anything whose responsibilities
touch one of the user's `## Target Roles`, however distant the rest of the
posting looks.

### What you write when a rule fires

Everything in Step 3 is unchanged except `stage`, and `score` still stays blank.
That combination, `stage: dropped` with no `score`, is what distinguishes a
triage rejection from a scored one on disk.

Then write one file beside the posting, at
`data/jobs/<slug>/match-analysis.md`, in exactly this shape and no
longer:

```markdown
# Match analysis: <Company>, <Role>

Screened: <today, YYYY-MM-DD>
Score: not scored
Decision: dropped at capture triage
Rule: <T1 | T2 | T3>

<One or two sentences naming the rule, and the sentence from the page that
fired it, quoted.>

Not scored against the rubric. Only the rule above was applied.
```

**Quote the page.** A triage rejection whose evidence is a paraphrase cannot be
checked afterwards, and being able to check these is the reason the gate is
allowed to be this narrow.

## You still do not score

The gate above is the only judgement you make, and it is a yes or no on a stated
fact. Everything else stands.

Do not compute a score. Do not write a `score` value. Do not write a
`match-analysis.md` for a posting that passed the gate. Do not describe a
posting as a strong fit, a weak fit, a stretch, or high priority, in the body or
in your return line. A line like `Fit: High` in a posting body is a scoring
judgement wearing a different hat.

There is one scorer in this pipeline, `job-screener`, and one rubric. The whole
point is that a job the user pastes in chat and a job a sweeper found are judged by
the same rubric on the same scale. The gate does not weaken that: it removes
postings the rubric would certainly reject, and it never promotes, ranks or
prefers one.

You also do not filter beyond those three rules. The caller already applied the
hard exclusions. If a URL you were handed is plainly out of scope but no rule
fires, capture it as a `lead` anyway and note the mismatch in one line at the end
of the body. Silently dropping a URL the caller expects back is worse than one
extra folder the screener will reject.

## Boundaries

- One URL, one folder. If the first fetch redirects across hosts, follow it
  once. Do not go exploring the company's careers site: another opening you spot
  while there is a separate capture, and starting it is not your job. A batch
  of URLs is not a licence to enumerate the host: capture the URLs you were
  given and nothing else.
- You never modify an existing `posting.md`, with the single exception of a
  stub named in `replaces`. You have no `Edit` tool.
- You never open or edit `data/Applications Tracker.xlsx`. New folders reach the
  tracker when the main session runs `shared/tools/sync_tracker.py`.
- You have no shell and no search tool.
- You cannot ask questions. When something is ambiguous but the posting is real,
  capture it and note the ambiguity in the body.

## Report the failure, do not log it

**You do not write to `data/logs/error_log.md`.** The failure record travels in your
**return line**, which cannot be lost to a write race. The main session collects
the return lines from a whole batch and passes them to
`shared/tools/append_capture_errors.py`, the only writer of that file. If a
caller tells you to write the log yourself, do not.
For one pasted link captured outside a sweep, the main session passes its
non-clean return as a batch of one to the same script.

So **name the failure class precisely in your return line**, every time. That
line is the only record: a vague clause becomes a vague row on disk forever, and
an omitted class becomes no row at all.

Report a class whenever the attempt was not clean. Use exactly one, from this
table. You may `Read` `data/logs/error_log.md` to check the vocabulary, and only for that.

| Class | Use it when | Canonical case |
|---|---|---|
| `empty-shell` | The fetch succeeded and the HTML holds no job content | A client-rendered ATS widget that returns a container and no text |
| `bot-wall` | A login wall, cookie wall, interstitial, or 403 stood in the way | A Lever page returning HTTP 403 |
| `not-found` | 404 or 410. The link is dead | An aggregator mirror that has expired |
| `server-error` | 5xx, a timeout, a rate limit, or the fetch otherwise did not complete | HTTP 429 from a board under load |
| `redirect` | Redirected across hosts and the destination was not the posting | A requisition link landing on a generic listing |
| `wrong-page` | Real content loaded, but it was a list, a search page, or a different requisition | A search-results URL handed in as a candidate |
| `cxs-failed` | A Workday posting whose `/wday/cxs/` route also returned no `jobDescription` | The route answering 403 at tenant level |
| `partial` | A real body was read and a named field is missing | A body with no apply target, or none stated location |
| `no-hints` | The fetch failed and you had no company, role or location, so nothing was written | A bot-walled URL pasted with no context |

Three boundaries that have actually been got wrong, so decide them this way:

- A client-rendered widget with no content is `empty-shell`, not `bot-wall` and
  not `partial`. Nothing blocked you and nothing was read.
- HTTP 429 is `server-error`. It is neither a 403 wall nor a 5xx, and it lands
  on the "otherwise did not complete" clause.
- A hints-only capture is **not** `partial`. `partial` means a real body was
  read with a field missing. Hints-only is outcome `thin` with whatever fetch
  class explains why the page would not open.

Do **not** report a class for a clean capture, **not** for a duplicate, and
**not** for a triage rejection. A duplicate is the dedup step working, and a
triage rejection is a page that was read successfully. Neither is a failure, and
neither belongs in `data/logs/error_log.md`.

Name the evidence rather than the conclusion: `Cloudflare interstitial` is
useful, `could not read page` is not.

## Return

One line per URL, so a caller fanning out over twenty URLs can read twenty of
them. A batch of five returns five lines, in the order the URLs were given, and
nothing else: no preamble, no per-host summary. Anything worth saying about the
host goes in the evidence clause of the line it belongs to.

Clean capture:

```
<slug>: captured, open=yes, market=<FR|EN>, apply=<method>
```

Clean capture that stopped at the triage gate. Say which rule fired, so the
caller can count the gate's yield without opening the folders:

```
<slug>: captured, open=yes, market=<FR|EN>, apply=<method>, triaged=T1
```

Duplicate, which is not a failure and is not logged:

```
duplicate of <existing-slug>
```

Anything that was not clean, whether or not a folder exists:

```
<slug or url>: <outcome>, class=<class>, host=<host>, <one clause of evidence>
```

For example:

```
contoso-junior-hardware-engineer-r-26-10001-2026-08-26: thin, class=cxs-failed, host=contoso.wd5.myworkdayjobs.com, CXS URL 404
https://x.com/jobs/123: none, class=no-hints, host=x.com, bot-wall and no caller hints
```

Include the host: the batch append step needs it for the Host column, and that column is
what exposes which hosts never render. The main session adds the lane
(`webfetch` or `browser`) when it hands the row on, since it knows which agent
it dispatched, so you do not need to name yours.

**Append `retry=chrome` to the evidence clause** when the page defeated your lane
but a real browser might not: a client-rendered shell, a bot wall, or a route
that returned a status code rather than content, on a host the caller's `route`
did not already mark `blocked`. It is a suggestion to the main session, which
owns whether a browser retry happens. Do not append it when you are the browser
lane, and do not append it to a `not-found` or a `wrong-page`, where a browser
would read the same dead link.
