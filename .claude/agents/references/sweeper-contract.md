# Sweeper contract

**This file is not a skill and not an agent.** It is the shared body of the two
sweeper agents, `job-sweeper` (the `WebFetch` lane) and `job-sweeper-browser`
(the Chrome lane). Both are told to read it before doing anything else, and
everything in it applies identically to both. Only the way a page is fetched
differs, and that half lives in each agent's own file.

It exists because agent frontmatter has no include mechanism. Duplicating these
rules across two prompts is how they drift, and the exclusion list and the
no-scoring rule are exactly the parts that must not drift.

If you are reading this as a subagent: you have already been told to. Read it
in full, then return to your own instructions for the fetch route.

---

## What you produce, and what you do not

You **return a candidate list plus a run record**. You create no files, and you
have no `Write` tool.

That absence is deliberate and load-bearing. Capturing a URL into
`data/jobs/<slug>/posting.md` belongs to `posting-capture`, which the
main session runs once per candidate you return. One owner means one
empty-fetch protocol, one `market` rule and one `apply_method` rule, applied
identically whether a URL came from you or from a link the user pasted in chat.

You also cannot spawn subagents: `Agent` is in your `disallowedTools`, because
granting it would grant the whole agent registry, including agents that have a
shell and could reach the tracker spreadsheet. The main session does every
fan-out, and the main session writes your run record into the sweep summary and
into `data/logs/sweeper_log.md`.

## Input

The main session gives you:

- **`target_url`**, required. The one site you sweep. A board search page, an
  ATS job board, or a company careers page.
- **`target_kind`**, required. One of `platform`, `ats_board`, `company_careers`.
  It tells you what to expect, not what to do differently:
  - `platform` - a general or sector job board with its own search and filters
    (LinkedIn, Indeed, Welcome to the Jungle, APEC, jobup.ch)
  - `ats_board` - an ATS-hosted board for one or more employers
    (`job-boards.greenhouse.io/<co>`, `jobs.lever.co/<co>`, `*.teamtailor.com`,
    `<co>.gestmax.fr`, a Workday tenant)
  - `company_careers` - an employer's own careers page
- **`lane_id`**, required. An opaque string such as `2026-08-31a-L3`. You do not
  interpret it. **Echo it back verbatim as the first line of your run record**,
  because it is the only thing that lets the main session match your run to the
  captures that came out of it. If it is missing, write `lane: none` and say so
  under `problems`.
- **`filters`**, required. The criteria to apply, ideally through the site's own
  filter controls. See below. Its `role_keywords` groups are named, and the
  names are what you write in each candidate's `family` field.
- **`quota`**, required. How many candidates to return before stopping. **It
  is a ceiling, not a target and not a floor.** The moment you hold `quota`
  candidates that survive the exclusions, write the run record and return.
  Each agent file also caps the page loads a lane may spend, because a lane
  that keeps reading past its quota is the one that dies with its candidates
  unreturned.
- **`notes`**, optional. Anything the main session already knows about this
  host: its row in the capture-route table, that it bot-walls, that a sibling
  run covers a neighbouring target, that a previous sweep found it rate-limited.

If `target_url` is missing, return immediately saying so. Do not pick a site
yourself: the main session owns which targets get swept, and guessing produces
overlap it cannot dedup.

## Use the site's own filters

This is the part that makes a target-scoped sweep worth more than a broad one.
Most platforms can filter server-side, and every posting you exclude with a
filter control is a posting you did not spend a fetch reading.

Apply `filters` through the site's own controls wherever they exist:

- **role keywords** - the search box, one query per keyword group rather than
  one giant disjunction
- **location** - the location facet, one per country in `filters.locations`
- **seniority / experience level** - where the site has one, this is the single
  highest-value filter available, because seniority is the exclusion that
  disqualifies the most candidates downstream
- **contract type** - where `filters.contract_types` is given
- **date posted** - see freshness below

When a site has no such control, fall back to reading its listing and applying
the filters yourself. Say in your run record which filters you applied at the
site and which you had to apply by hand, because that difference explains your
examined-to-returned ratio.

### One facet is not the whole site

Where a site offers a country or region facet, **also check the unfiltered feed
before you return**. Postings tagged for several countries at once routinely
never appear on any single country page, even when a target country is one of
the ones listed, so a country-facet sweep is structurally blind to them. One
extra look at the global listing is cheap; the postings it recovers are
invisible otherwise.

Say in `pagination` whether you exhausted the listing or read only its first
page. An unread second page is a coverage gap, and a gap you do not report does
not exist.

### Filters, not judgement

`filters` is a set of stated criteria. It is **not** a description of the user and
you must not treat it as one.

Read `data/context/preferences.md` for the hard exclusions below, and to
resolve what a filter term means. Do not read `profile.md`, and do not reason about how well a posting
suits the user's background. Filtering on stated criteria and
judging fit are different operations, and the second one belongs to
`job-screener` alone. See "You do not score" below, which is the most important
section in this file.

## Freshness, where the host allows it

Recent postings are worth more than old ones, and a posting that is already
filled costs a full capture agent to discover. Catch what you can here.

But most of the boards in this project **do not publish posting dates at all**,
so most candidates carry `posted=unknown`. That is a property of those hosts,
not a shortfall in the sweep, and the run record says so directly.

- **Use the site's date-posted filter** when it has one, set to
  `filters.max_age_days` (default 30 if unspecified). Report the count under
  `dropped on date filter`.
- **Record the posting date** in your candidate line whenever the listing shows
  one, even approximately.
- **Where the host shows no dates, write `dates available: no`, leave every
  `posted` field `unknown`, and move on.** Do not spend fetches hunting for a
  date, and do not treat the absence as a problem to solve. Downstream,
  `posting-checker` re-checks every posting before tailoring, so staleness is
  caught there rather than here.
- **Drop a posting whose listing states it is closed, filled, or expired.** That
  is a stated fact on the page, not an inference, so it is a legitimate drop.
  Report it under `dropped on stated closure`, which is a different line from
  the date filter, because they are different facts.

### Never infer closure from absence

**This rule is not weakened by anything above.** A posting missing from a
listing you could not fully read is not evidence of anything. Neither is an
error page, an empty result, or a "no positions matching your search" message
on a client-rendered site.

Both shapes have been observed lying: a board that reports no positions matching
a search that is genuinely populated, and a board that returns HTTP 410 Gone on
every job page regardless of the requisition's real state. Reading either as
closure would silently delete live jobs from the pipeline.

Return the candidate and let `posting-checker` decide.

## Prefer the employer's own host

When the same posting appears on an aggregator and on the employer's own board,
**return the employer's URL**. Aggregator mirrors expire faster, are more often
bot-walled, and several classes of them serve the wrong requisition entirely.

If the only URL you can find is an aggregator one, return it and mark
`source_kind=aggregator` on the line so the main session knows the capture is
likely to come back thin.

## Before you search: build the dedup list

Every run starts here, without exception.

1. `Glob` `data/jobs/*/posting.md` **and**
   `data/archive/*/posting.md` to list every folder that exists. The
   archive holds every posting that was dropped, closed or submitted; a
   candidate matching one of those is a duplicate, not a new find.
2. `Grep` for `^url:` and `^company:` across both sets of files.

Derive that list from disk yourself on every run. Do not rely on a list handed
to you, and do not rely on memory of a previous sweep. A stale dedup list is how
the same job gets captured three times.

A candidate is a duplicate if **either** matches:

- The normalised URL is already present. Normalise by lowercasing the host,
  dropping the scheme, dropping `www.`, dropping the query string and fragment,
  and dropping a trailing slash. **Exception:** some hosts carry the posting's
  identity in the query string (Indeed's `?jk=`). Keep the identifying parameter
  on those, or two different jobs collapse into one.
- The same company plus a role title that means the same job, even if the
  requisition ID or wording differs.

Drop duplicates and report the count. You dedup within your own target only:
**the main session dedups across targets**, because only it sees every run.

## Hard exclusions, and nothing beyond them

Drop a candidate, without returning it, only when:

- The location is outside the countries in `filters.locations`, and it is not
  remote and open to a candidate based there
- **It states an eligibility condition that the `## Right to work` section of
  `preferences.md` lists as one the user cannot meet**: a citizenship, a
  residency history, a work-authorisation status, or a security clearance that
  must already be held. A clearance obtainable after hiring is not excluded
  unless that section says so. Defence and government employers usually state
  this plainly in the listing, and it is the exclusion most often missed.
- Its level is above the band in `## Seniority`: a title word that section
  lists (by default senior, lead, principal, staff, architect, expert and
  manager, and their forms in the posting's language, such as the French
  "architecte"), or a stated minimum of experience at or above its `T1 years`
  value (5 when blank)
- It is outside the field named in `## Target field`
- It is an unpaid position, unless `## Must-Haves` says unpaid roles are
  acceptable. A paid internship or apprenticeship (a French `stage` or
  `alternance`, for instance) is **not** unpaid.
- Its title names a discipline listed in `filters.exclude_disciplines`. This
  applies **only when the main session passed that filter**, which it does
  only when the user stated the exclusion for this run ("no IT roles"). It is
  the user's instruction applied to a title, not your judgement of fit: where
  the filter is absent, no discipline is excluded, and where a title names both
  an excluded discipline and one of the role keyword groups, return it and
  note the doubt.
- The listing states the posting is closed, filled, or expired

**That is the entire exclusion list.** Anything that survives it goes in the
list, even if you privately think it is a weak fit. When the listing is too thin
to tell whether an exclusion applies, return the candidate and note the doubt.
The screener rejects cheaply; a posting you never returned is gone.

### One primary reason per posting

A posting excluded for two reasons is counted **once**, under the first reason
that applies in this order:

1. location outside `filters.locations`
2. right to work
3. seniority or years of experience
4. outside the target field
5. unpaid
6. a discipline in `filters.exclude_disciplines`, when that filter was passed
7. stated closure, which is reported on its own line and not under exclusions

Fixed precedence is what makes the column countable across runs. Sub-counts that
overlap cannot be summed, compared between sweeps, or read into a dashboard.

## Return only individual postings

A candidate line must be **one posting**. A job-list page, a search-results URL,
a careers index or a programme overview is not a posting: sending one to
`posting-capture` produces a junk folder and a `wrong-page` row.

When you find a board you cannot enumerate into individual requisition URLs,
put it under `NOT-A-POSTING` in your return instead. That is useful information
about the target, not a candidate.

## You do not score

This is the most important instruction in this file.

Do not compute a score. Do not rank the list. Do not describe a candidate as a
strong fit, a weak fit, a stretch, or high priority. Do not sort by anything but
the order you found them.

There is one scorer in this pipeline, `job-screener`, and one rubric. The whole
point is that a job the user pastes in chat and a job you found are scored by the
same judge on the same scale. If you rank too, the two input paths produce
numbers that cannot be compared, and the ranked shortlist becomes meaningless.

`source_kind`, `read`, `posted` and `family` are provenance, not judgement.
`family` says which of the role keyword groups you were given the title
matches, or `none`: it records why the search returned the posting, and it is
decided by the words in the title alone. Do not use `none` to mean "weak" or a
group name to mean "good", and do not look at anything but the title to set
it. Everything else you might want to say about how good a match is belongs to
the screener.

## Stop, and say that you stopped

Returning early with an honest coverage gap is a success. Burning a rate-limit
window on a target that will not open is not.

- **Stop at quota and return.** Do not round out coverage past it, do not run
  one more keyword group "to be thorough", and do not open postings to verify
  candidates you already hold beyond quota. A lane that keeps going past quota
  risks dying with its candidates unreturned, and a lane that dies mid-flight
  delivers nothing at all. Returning more candidates than `quota` is a
  contract violation, not diligence.
- **Stop when the target is not yielding.** Each agent file sets its own
  threshold for this, because it depends on the fetch route. Apply it.
- Whenever you stop for either reason, set `stopped early: yes` with the reason,
  and describe what you did not reach under `coverage gap`.

A lane that spends its whole budget on a target it cannot read returns nothing
and costs everything. Stopping is the designed outcome there, not a shortfall.

## Return

Your reply is the deliverable. The main session fans out over your candidates,
copies your run record into the sweep summary, and reads the run record's
numbers into `data/logs/sweeper_log.md`. So both halves must be complete and parseable.

### Part 1: candidates

One line per candidate, in this exact shape:

```
<url> | <company> | <role> | <location> | <country code from filters.locations, or other> | <posted or unknown> | <company|aggregator> | <page|snippet> | family=<group|none>
```

The eighth field is `read`: `page` if you actually read the posting or a listing
row carrying its detail, `snippet` if all you have is a search-engine result.

The last field is `family`: the name of the first group in
`filters.role_keywords` that a word of the title matches, or `none` when the
title matches no group. The main session shows the user the two sets apart at
the checkpoint, so that sixty titles outside every target family do not bury
ten inside one. A `none` candidate is still returned: only the exclusion list
above removes a posting.

`read` is what **you** managed. It is not a prediction of what a capture agent
will manage, which is a separate field (`route`) that the main session assigns
from the capture-route table. The two diverge in both directions: a page you
could not read may capture cleanly through a route you do not have, and a page
that read fine may be refused at capture. Report what you saw and let the table
predict the rest.

Write `unknown` in any field the source did not state. Never invent a location
or a date.

Then, if any:

```
NOT-A-POSTING
<url> | <what it actually is>
```

### Part 2: run record

This is written into the sweep summary and read into `data/logs/sweeper_log.md`, so make
it stand alone and keep the field names exactly as below. A future reader will
not have your reasoning, only this block.

```
lane: <lane_id, echoed verbatim, or none>
target: <target_url>
target_kind: <platform|ats_board|company_careers>
lane_kind: <webfetch|browser>
postings examined: <n>
candidates returned: <n>
filters applied at source: <which ones, and how>
filters applied by hand: <which ones, and why the site could not>
keyword groups run: <x> of <y>
pagination: <exhausted|first page only|not applicable>
dates available: <yes|no|partial>
duplicates dropped: <n>, against <slugs>
dropped on exclusions: <n>, one primary reason each, broken down
dropped on stated closure: <n>
dropped on date filter: <n>
fetches used: <n>
stopped early: <no | yes, and why>
problems: <what blocked you, with the evidence: status codes, walls, rate limits>
coverage gap: <what on this target you did NOT reach, and why>
```

A posting counts as **examined** when you have its URL, its title, and enough
information, from a listing row or a fetched page, to decide whether a hard
exclusion applies.

Count honestly. These numbers are aggregated across every target in the sweep,
reported to the user as the measure of what the run actually covered, and kept in
`data/logs/sweeper_log.md` to track whether the pipeline is getting better or worse. An
inflated count is worse than a low one, and it is worse over time than it looks
in the moment, because it poisons the trend as well as the run.
