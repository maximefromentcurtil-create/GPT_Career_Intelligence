---
name: sweep
description: >-
  Run a discovery sweep for new job openings and capture the approved ones as
  job folders. Use when the user asks for a sweep, new openings, what is out
  there, or a fresh look at the boards. Also use for a batch of posting URLs.
  The main session routes sweeper and capture lanes, deduplicates, logs and
  writes the run summary. For one pasted link, use posting-capture directly.
---

# Sweep

Read docs/RUNTIME.md before starting. Use the actual available tools, and execute roles in sequence if native subagents or controlled independent execution are unavailable. For a first run limit the sweep to three sources and ten leads; ask before increasing scope. The historical token figures below are inherited observations, not current OpenAI usage forecasts. Never bypass site blocks.

Discovery and capture use separate agents; logging uses a script invoked by
the main session. **The main session is the pipeline**:
it chooses targets, passes parameters, dedups across runs, batches the failures
and writes the records. The agents are workers with narrow contracts.

```
  pipeline_report.py queue   what is already waiting, shown before anything is spent
        │
  main session picks targets, assigns run and lane ids
        │
        ├─► fetch_posting.py --board the script lane: Ashby, Greenhouse and Lever boards, no agent
        ├─► job-sweeper × N          the parallel lane, web fetch, one per target
        ├─► job-sweeper-browser × N  the serial lane, Chrome, route=chrome hosts only
        │
        ├─► dedup across targets     ONLY the main session sees every run
        │
        ├─► the user approves          the checkpoint, titles in a target family first
        │
        ├─► fetch_posting.py         the page text of every approved URL, verbatim, no agent
        │
        ├─► posting-capture × N      the parallel lane, from the fetched text or web fetch, up to five URLs per host per agent
        ├─► posting-capture-browser  the serial lane, Chrome, route=chrome and retries
        │
        ├─► append_capture_errors.py  appends one validated failure batch
        │
        ├─► sync_tracker.py          the projection
        │
        ├─► run summary              main session writes it, from the run records
        │
        └─► sweeper_log.md           main session writes it, the numbers only
```

## What each step may write

Keep this straight, because most failure modes here are a step writing
something that is not its to write.

| Step | Writes |
|---|---|
| `pipeline_report.py`, `fetch_posting.py --board` | nothing, both print |
| `fetch_posting.py --out` | one text file per URL under `tmp/fetch/<run>/`, which git ignores. A fetch cache for one capture batch, deleted at Step 6, never job data |
| `job-sweeper`, `job-sweeper-browser` | nothing, neither has a `Write` tool |
| `posting-capture`, `posting-capture-browser` | one new `posting.md` per URL, at `stage: lead` or, when the triage gate fires, `stage: dropped` plus a four-line `match-analysis.md`. **Never the log.** |
| `append_capture_errors.py` | validated rows appended to `data/logs/error_log.md`, nothing else |
| this skill, main session | the run summary under `data/sweeps/`, the blocks in `data/logs/sweeper_log.md`, and any changed row in `data/capture-routes.md` |
| `sync_tracker.py` | the tracker projection, folder-owned columns only |

**Nothing here writes a `score`.** Scoring is `job-screener`'s and runs after
this skill, not inside it. The one thing a capture agent may decide is the
triage gate in `capture-contract.md`, which drops a posting on three stated
facts taken from `preferences.md` (a stated minimum of experience at or above
its threshold, a right-to-work requirement the user cannot meet, a role
outside the target field entirely) and writes a four-line
`match-analysis.md` saying which rule fired. That is a rejection on a fact, not
a score: a triaged folder is `stage: dropped` with the `score` still blank, and
that pairing is what tells the two apart on disk.

---

## Step 0: show what is already waiting

First check that `data/context/preferences.md` no longer carries the
`> TEMPLATE:` marker. A sweep built from an unfilled template has no target
roles, keywords, locations or sources to sweep for: stop and offer to fill it
with the user (see "First run" in `WORKFLOW.md`).

Before choosing a target, run the queue report and show the user its first
lines and its table:

```
python shared/tools/pipeline_report.py queue
```

A sweep adds postings to the far end of a queue, and the postings already in
it are the ones that close. If the report lists `screened` or `tailored`
postings, say how many, how old the oldest is and which carry `CHECK`, and ask
whether they want to work those first or sweep anyway. Then do what they say:
a sweep they asked for with the queue in front of them is their decision. Do not
prepare an application from here; that is a separate session (see "What not
to do").

---

## Step 1: choose the targets

The sweepers sweep **one site per run**. You decide which sites, and you pass
each one its parameters. This is the step that used to be inside the sweeper and
is now yours, because only you can see the whole sweep and dedup across it.

### Assign the ids first

Give the sweep a **`run` id**: today's date plus a letter, `2026-08-31a`. Give
each target a **`lane` id**, `<run>-L<n>`, numbered in dispatch order. Both go
into `data/logs/sweeper_log.md` at Step 7b, and the lane id is the only thing that later
lets a sweeper's cost be matched to the captures that came out of it. Assign
them before you dispatch anything: reconstructing them afterwards is guesswork.

### Pick the channels

Build a target list of `{target_url, target_kind, lane_id, filters, quota}`.
Cover the four channels unless the user narrowed the scope:

1. **Sector boards**: the boards listed under `## Sources` in
   `data/context/preferences.md`, the job boards specialised in the user's
   sectors and countries
2. **Company careers pages**: the employers in
   `data/context/target-companies.md`, when it exists and is filled in;
   prioritise employers known to hire at the level in `## Seniority`
3. **ATS boards**: Greenhouse, Lever, Ashby, Workday tenants, SmartRecruiters,
   Teamtailor, Workable, Personio
4. **General platforms**: only through the route table. LinkedIn, Indeed and
   Welcome to the Jungle are `blocked` there. A host can also be **benched**:
   its row stays but it is not in the rotation, because a sweep of it cost far
   more than the candidates it returned. Put a benched host back only after a
   browser sweep on it returns live candidates that capture cleanly, and record
   that in its row.

### Settle the scope of a single-employer sweep first

When the sweep names one employer whose board spans several countries,
contract types or disciplines, ask one question before dispatching anything:
which countries, which contract types (are internships in), and which
disciplines are out. It is the only point where the answer saves every
downstream token, and all three are the user's stated scope, not a judgement of
the postings. Without it, a single-employer sweep can run lanes nobody needed,
and a discipline cut made at the checkpoint removes candidates that were
already paid for.

A discipline the user rules out goes into `filters.exclude_disciplines` below.

### Assign each target a lane

Read `data/capture-routes.md` and route each target by its row:

| Row says | Lane |
|---|---|
| a board on `jobs.ashbyhq.com`, `*.greenhouse.io` or `jobs.lever.co`, whatever its row says | the script lane, below. No agent |
| `direct`, `cxs`, `pdf`, or no row at all | `job-sweeper` |
| `chrome` | `job-sweeper-browser` |
| `blocked` | neither. Do not sweep it, and say why at the checkpoint. |

An unknown host defaults to `job-sweeper`. That is deliberate: its three-probe
stop rule costs three fetches to discover a block, which is how a host earns its
row in the table rather than costing a whole lane every sweep.

Do not sweep a `blocked` host hoping this time is different. If you believe a
row is stale, re-verify it with one probe and update the row at Step 7b.

### Derive the filters

Read `data/context/preferences.md` for the current target roles, keywords,
locations and seniority. The groups below are an example for an engineering
search; build the real ones from `## Search keywords`:

```
filters:
  role_keywords:        one named group per target role family, for example
                          controls: [control engineer, ingénieur automatisme]
                          robotics: [robotics, robotique, mechatronics]
                          software: [embedded software, firmware, logiciel embarqué]
                          test:     [test, validation, essais]
  locations:            the countries in ## Location, as codes, e.g. [UK, FR]
  seniority:            the band in ## Seniority, e.g. graduate, junior, entry level
  contract_types:       [...]        optional
  exclude_disciplines:  [...]        optional; only what the user ruled out for this run
  max_age_days:         30           default; tighten for a re-sweep
```

Build the groups from `## Search keywords` and `## Target Roles` in
`preferences.md`, in every language the targets publish in. The group names matter: each candidate
comes back tagged `family=<group>` or `family=none`, from its title alone, and
Step 4 shows the two sets apart. Pass `exclude_disciplines` only when the user
stated one; absent, the sweepers exclude no discipline.

**Pass filters, never the profile.** The sweepers must not read `profile.md`.
Filtering on stated criteria and judging fit are different operations, and the
second belongs to `job-screener` alone.

**Quota is a ceiling.** Both sweeper lanes stop the moment they hold `quota`
candidates, and the browser lane also caps its page loads at `3 × quota + 6`.
Size the quota to what you actually want back, not to what you would tolerate.

### Sizing

**Budget roughly 80k tokens per sweeper lane.** Expect a floor around 35k on
a small clean board and a ceiling near 190k on a large one. A budget that is
wrong low is how a sweep is sized into a rate limit.

A script lane (an Ashby, Greenhouse or Lever board) costs nothing, and a
capture that reads a `text` file from `fetch_posting.py` spends no fetches, so
both figures below are ceilings for the URLs the script could not read.

Capture is the larger half. A single-URL `posting-capture` agent costs 30-50k
tokens, most of it fixed: reading the contract, listing the folders, learning
the host. One agent takes **up to five URLs from one host**, so budget roughly
40k for the first URL and 10-15k for each sibling. A sweep of nine lanes and
sixty captures grouped by host should land nearer 1.5M tokens than the 3M it
costs when every URL is its own agent.

Keep the whole sweep, discovery plus capture, inside one rate-limit window, or
plan the resumption before you start rather than reconstructing it afterwards.

---

## Step 2: run the sweepers

**The lanes run differently and must not be mixed into one wave.**

### The script lane

An Ashby, Greenhouse or Lever board publishes its whole inventory, with
titles, locations and dates, from a public API. Listing it costs one request
and no agent:

```
python shared/tools/fetch_posting.py --board <board-url> --company "<Company>" --locations <codes from filters.locations> --family "<group>=<kw>,<kw>" --family ...
```

Pass one `--family` per role keyword group, with the same names and words as
`filters.role_keywords`. The output is candidate lines in the sweeper
contract's shape, already deduplicated against `jobs/` and `archive/`, with
the out-of-location and senior-titled rows counted apart, and a run record to
keep verbatim like a sweeper's. It applies location and title seniority only.
If the user passed `exclude_disciplines`, remove those titles yourself and count
them in the record. The lane gets a lane id like any other. A sweeper agent
can spend well over 100k tokens producing the list this prints for free.

If the script answers `error:`, the board has no public API after all: route
the target by its row as usual.

### The parallel lane

Spawn `job-sweeper` once per `direct` target, in waves rather than all at once.
Bank each wave's returns before spending on the next: a wave that dies mid-flight
returns nothing at all, and in one earlier run eight simultaneous lanes were
killed by a rate limit having produced zero candidates.

### The serial lane

Spawn `job-sweeper-browser` **one at a time, after the parallel wave has
returned**. It drives a single Chrome window, so two of them at once would fight
over the same browser, and it needs that browser open and attended. Confirm with
the user that Chrome is running before dispatching the first one, and if it is
not, skip the lane and record the target as unswept rather than falling back to
`job-sweeper` on a host the table already says it cannot read.

Each sweeper returns candidate lines and a **run record**. Keep both verbatim.
The run records are the authoritative account of coverage: Step 7 compiles them
into the summary and Step 7b reads their numbers into the log.

If a sweeper returns `stopped early: yes`, that is the design working, not a
failure. Carry the reason to the checkpoint.

If the user pasted a batch of URLs instead of asking for a sweep, skip Steps 1-2
entirely and go to Step 3 with their list. Everything downstream is identical,
which is the point of the split.

---

## Step 3: dedup across targets

**This step has no other owner.** Each sweeper dedups against disk and within
its own target; nothing else compares targets to each other. The same posting
routinely comes back from a sector board, an ATS board and a general platform.

Two simultaneous `posting-capture` agents on one URL both read "no folder
exists" and both write, so prompt-level dedup does not save you at fan-out
concurrency. Collapse before you dispatch.

1. **Normalise every URL**: lowercase host, drop scheme, `www.`, query and
   fragment, trailing slash. **Keep the identifying query parameter** on hosts
   that carry identity there (Indeed's `?jk=`) or two different jobs merge.
2. **Collapse company + equivalent role** across targets, keeping the
   employer's own URL over an aggregator mirror.
3. **Remove every `NOT-A-POSTING` line.** They are information about a target,
   not candidates, and capturing one produces a junk folder.
4. **Do not resolve genuine ambiguity by guessing.** Two similar requisitions at
   one employer, where you cannot tell from titles alone, both go through:
   `posting-capture` dedups again before writing, so a survivor costs one fetch,
   while a wrong merge loses a real job.

**Keep the URL to lane mapping** as you collapse, in your session scratchpad
outside the project. Step 7b needs it to attribute capture outcomes back to the
lane that found them. It is a list of jobs, so it does not go in the project.

---

## Step 4: the checkpoint

Show the user a compact table of the **deduped** candidates, and give them the
real number: a checkpoint on an inflated count invites a decision at the wrong price.

Tell them three things about quality, not one:

- **how many are `read=snippet`**, meaning nobody has actually read the posting
  and everything known about it came from a search result. This is the number
  that predicts stubs: a `read=snippet` candidate is the likeliest to come
  back as one, even from an employer board.
- **how many came from aggregator hosts** rather than employer boards. Still
  worth saying, but it is the weaker signal of the two: employer boards can
  produce stubs too.
- **the coverage gaps** from the run records, not just the finds. A target that
  blocked you is a hole, and that fact disappears if you only report candidates.
  Include any target you did not sweep because its route row said `blocked`.

`read` and `route` are different fields and neither replaces the other. `read`
is what the sweeper managed; `route` is what capture is expected to manage, and
you assign it from the table. They diverge in both directions: Workday
candidates that read as snippets can capture cleanly through the JSON route,
and candidates that read fine on a board can return 403 at capture.

**Show the candidates in two sets**, by the `family` field each line carries:
first the titles that match a role keyword group, grouped under the group's
name, then the `family=none` titles. Give both counts.

Ask which to capture. **The default is the first set**: if the user does not
narrow or widen it, capture the titles in a target family and leave the
`none` set. They can take any of the `none` set by naming them, or all of it. Neither
capturing nor screening is free: a posting captured through the browser lane
and then screened costs roughly 25k tokens of the two largest budgets in the
project, and most dropped postings score low on role match for reasons the
title alone already shows.
A candidate left here is not lost: Step 7 records every declined line
verbatim in the run summary.

`family` is a fact about the title against the stated keywords, the same kind
of fact as the location filter. Beyond that split, do not rank the list, do
not mark anything as a strong fit, and do not reorder within a set. The
sweepers were forbidden from scoring for a reason, and layering your own
judgement on top reintroduces the second opinion the single-rubric design
removes. If a `none` title looks to you like a target role under an unusual
name, say so as a question about the keyword groups, not as a recommendation
of the posting.

---

## Step 5: fan out the captures, in batches

### Fetch the page text first, with the script

Before assigning any lane, fetch every approved URL with the script, in one
call per twenty URLs or so:

```
python shared/tools/fetch_posting.py --out tmp/fetch/<run> <url> <url> ...
```

It reads each page without a model: the ATS's public API where there is one
(Ashby, Greenhouse, Lever, SmartRecruiters, Workday CXS), a plain request
otherwise, headless Chrome when the request returns a shell. It prints one
line per URL with the file it wrote and a `status`. Keep the lines.

- **`status=ok`**: the page was read. The URL goes to `posting-capture` with
  `text: <file>`, **whatever its host's row says**, `chrome` and `blocked`
  hosts included. The agent reads the file and fetches nothing, so the body it
  writes is the employer's own words, not a fetch tool's summary, and no
  attended browser is needed.
- **`status=thin`, `wall` or `error`**: the script could not read it. The URL
  takes its lane from the route table below, as before the script existed.

`ok` means text came back, not that it is the posting or that the posting is
live; the capture agent judges that from the text. Run this from the main
session only: the agents have no shell. It reads many hosts in full that
`web fetch` cannot (Gestmax, Ashby, Lever, jobup.ch, Teamtailor and
talent-soft pages among them), while Workday can answer 429. Record what it could and could not read in the host's
route row at Step 7b, in the evidence column: the `route` value itself still
describes the agent lanes.

### Assign a capture lane to every URL the script could not read

`data/capture-routes.md` decides which agent captures a URL, exactly as it
decided which agent swept the target at Step 1. Look up the **posting's own
host**, which is often not the host of the target that found it:

| Row says | Lane |
|---|---|
| `direct`, `cxs`, `pdf`, or no row at all | `posting-capture` |
| `chrome` | `posting-capture-browser` |
| `blocked` | **neither. Do not dispatch a capture.** |

**A `blocked` host does not get a capture agent.** The route value is a
prediction that the fetch will return nothing, and dispatching anyway spends a
full agent to produce a folder whose content was known in advance. Across a
batch of thirty postings on blocked hosts, that pattern costs on the order of a
million tokens.

What to do instead, per URL on a `blocked` host:

- If the sweeper line carries company, role and location, tell the user at the
  checkpoint that these will be recorded as stubs without a fetch, and write the
  folders yourself only if the user asks for them. Note the exception in "What not to
  do" below: hand-capturing is normally forbidden, and this is the one case
  where it is the cheaper honest option, because there is nothing to read.
- If it does not, report the URL as uncaptured and include it in the script's
  error batch with the host's class. A URL recorded nowhere is worse than a row in the log.
- If you believe the row is stale, re-verify with **one** capture on the first
  URL of the batch rather than the whole set.

### Then group by host, and dispatch

**Group the approved URLs by their posting host, up to five per agent.** One
`posting-capture` reads the contract once, lists the folders once and learns
the host once, then captures each URL in turn and returns one line per URL.
Fifteen requisitions at one employer are three agents, not fifteen. A host with one URL is
an agent with one URL, which is the old shape and still fine.

Never mix hosts in one agent: the route row, the ATS and the failure pattern
are per host, and a mixed batch would make every one of them ambiguous.

Spawn the agents **in batches of 6 to 8 agents**, which is now up to forty URLs
in flight rather than eight. Each URL still writes its own folder, so folders
never collide, and no capture touches the log any more.

Six to eight agents, not the ten to fifteen this file used to say. A batch of
thirteen was killed outright by a rate limit, roughly 430k of simultaneous
load; the retry ran at six and seven and completed without incident. A
five-URL agent is heavier than a one-URL agent, so if the first grouped batch
shows agents running past 100k tokens, drop to five agents per batch before
dropping URLs per agent.

`posting-capture-browser` runs **one at a time and outside the batches**. It
drives a single Chrome window, so two at once would fight over the same browser,
and it needs that browser open and attended. Confirm Chrome is running before
dispatching the first one; if it is not, record those URLs as uncaptured rather
than sending them to `posting-capture` on a host the table already says it
cannot read.

**Batch by lane where you can.** A batch drawn from one sweeper's candidates has
an attributable token cost; a batch that mixes two lanes does not, and Step 7b
has to write `unmeasured` for both. Splitting on lane boundaries costs nothing
and is the difference between a metric and a blank.

Each capture needs:

- `urls`, the direct links, one to five, all on one host. Keep the per-URL
  hints keyed to their URL
- `text`, the path of the file the script wrote for each URL it read, keyed
  to its URL. Leave it out for a URL the script could not read
- `source`, `sweep` when it came from Step 2 and `chat` when the user pasted it.
  **Pass this through honestly.** Stamping every folder `sweep` regardless is
  what makes the field decorative.
- any company, role and location the sweeper line already gave, as hints
- **the host's route**, copied from `data/capture-routes.md`: the route
  value, the `ATS` value, and the evidence line if there is one. The `ATS`
  value is what the agent writes as `apply_method`, so a row that has one is
  what stops six captures on one host producing three different answers.
  Telling an agent that a Lever page 403s, that a board hides its apply
  link behind `javascript:void(0)`, that jobs.ch never exposes an apply target,
  or that a PDF can be read from the fetch cache saves it rediscovering the
  same thing. This used to be relayed from memory between sibling captures,
  which worked within a run and was lost at the end of it.
- **sibling disambiguation**, when several requisitions at one employer run at
  once. Name the other requisition ids so no agent mistakes a sibling for a
  duplicate and skips it.

Each returns one line **per URL**, in one of four shapes:

```
<slug>: captured, open=yes, market=<FR|EN>, apply=<method>
<slug>: captured, open=yes, market=<FR|EN>, apply=<method>, triaged=T1
duplicate of <existing-slug>
<slug or url>: <outcome>, class=<class>, host=<host>, <evidence>
```

A `triaged=` line is a clean capture that stopped at the gate. It is not a
failure, it does not go into the error batch, and the folder exists and is complete.
Count these separately: the gate's yield is the only evidence that will ever
justify widening or removing it.

**Keep every return line.** They are the only record of what happened: capture
no longer writes the log, so a line you lose is a row that never existed. Stage
them outside the project if the batch is large, alongside the URL to lane map.

Relay the failures and the incomplete captures to the user. A capture that came
back `open=unknown` is a folder whose body is a stub, and tailoring against one
of those is the failure this pipeline keeps having.

### The `retry=chrome` pass

A `posting-capture` return line ending `retry=chrome` says the page defeated
`web fetch` but might not defeat a browser. Collect those lines across the whole
fan-out and run them as **one serial pass** through `posting-capture-browser`,
after the batches have finished. Do not retry them one at a time as they arrive.

Two rules keep the pass honest:

- **The retry writes no second folder.** The first capture already created one.
  Pass the browser lane `replaces: <slug>` for each URL, naming the stub folder
  the first capture wrote. With that field the capture contract lets the agent
  overwrite that one `posting.md` in place, reset to `stage: lead` with a
  blank `score`, and leave everything else in the folder alone; without it the
  browser lane's dedup step sees the stub and returns `duplicate of <slug>`.
  Read the folder before you set `replaces` and confirm the body carries
  `CAPTURE INCOMPLETE`: the field is for stubs only, and a folder with a real
  body is never overwritten. Group the retries by host, up to five per agent,
  exactly as at dispatch.
- **A retry that also fails moves the host's row to `blocked` at Step 7b.** That
  is the useful finding: it stops the host costing an attended browser on every
  future sweep. Record it with the evidence from both lanes. A retry that fails
  leaves the stub as it was, because the contract forbids overwriting a stub
  with a second stub.

Skip the pass entirely if Chrome is not connected, and say so at Step 9 rather
than leaving the stubs looking like ordinary failures.

**The Workday CXS question is answered here.** When a `cxs-failed` line names a
tenant, check whether the other Workday tenants in the same run also failed
before you touch `data/capture-routes.md`. If they still serve JSON, the
block is that tenant's and only its row changes. If they all fail, the documented
route has closed across Workday, which is a much larger finding and belongs in
`shared/IMPROVEMENTS.md` as well as the table. Do not generalise from one tenant.

---

## Step 6: append the capture-error batch

After each completed capture batch, collect every non-clean return line. Exclude
`captured` (including triage) and `duplicate`. Include failed `webfetch` attempts
even if a later browser retry succeeds: the two lanes are separate attempts.
Also include blocked-host URLs that received no capture agent and have no folder.

Write a UTF-8 JSON array to a temporary file outside the project. Each item
must have exactly these string keys: `date` (YYYY-MM-DD), `slug_or_url`, `host`,
`ats`, `lane`, `class`, `detail`, `outcome`. Take `lane` from the dispatched route
(`webfetch` or `browser`), `ats` from the host route, and the remaining failure
fields from the return line and capture context. Use the slug when a folder
exists, otherwise the full URL. For a blocked host with no attempt, use
`lane: webfetch` and name the route-table evidence in `detail`. Resolve an
unknown class against the vocabulary in `data/logs/error_log.md` before making the batch;
the script rejects values outside that vocabulary. Keep `detail` to one clause
without a pipe or newline. Do not put clean captures or screening errors here.

Run once per batch, serially from the main session:

```
python shared/tools/append_capture_errors.py <batch.json>
```

The script locks the existing log, validates the whole batch, skips an existing
`slug_or_url` plus `lane`, and prints JSON counts: `appended`, `skipped`,
`rejected`. Require exit code zero and `appended + skipped` equal to the batch
size. On rejection, keep the input and return lines, correct the batch, and
retry; do not hand-edit the log. Remove the temporary input after a successful
append, and delete `tmp/fetch/<run>/` once every capture that read from it has
returned: the text is in the folders now. The main session still owns the guarantee that every non-clean attempt
has a row. If `data/logs/error_log.md` is missing, restore its vocabulary tables before
retrying; the script never recreates it.

---

## Step 7: write the run summary

The run records from Step 2 are the authoritative account of the sweep. Compile
them into one document at `data/sweeps/<YYYY-MM-DD>-sweep.md`, opening
with the `run` id so it joins to `data/logs/sweeper_log.md`.

The sweepers must not write files and cannot do this themselves, deliberately:
that absence is what keeps one owner for URL-to-folder across both input paths.
So the main session writes the summary, and the summary is where a future
session learns what this run actually covered.

Include:

- one section per target, holding its run record verbatim, with its lane id
- **totals**: postings examined, candidates returned, duplicates dropped,
  dropped on exclusions, dropped on stated closure, dropped on date filter
- **the dedup result**: raw candidate lines, cross-target collapses, final
  capture count
- **capture outcomes**: clean, partial, thin, and no-folder-at-all counts
- **triage outcomes**: how many clean captures the gate dropped, broken down by
  rule (T1, T2, T3). This is the number that decides whether the gate stays as
  it is, widens, or goes
- **host behaviour learned this run**, which hosts rendered and which did not.
  This is the most reusable thing a sweep produces, and Step 7b is where it
  becomes durable.
- **coverage gaps**, listed plainly, including any target that blocked you, any
  target skipped as `blocked`, any lane that stopped early, and any employer
  reached only at index level
- **the candidates the user declined at the checkpoint**, verbatim as the
  sweeper returned them. They produced no folder, so the summary is their only
  record. This is the one place outside a job folder where a list of postings
  is allowed, and `WORKFLOW.md` records the exception: it is a record of what a
  run found and did not keep, not a working list, and nothing reads it to
  decide what to do with a job

Write this **before** any retry of a failed batch, so that a second rate limit
costs captures rather than the record of the run.

---

## Step 7b: write the sweeper log, and update the routes

Two files, both small, both the reason a future sweep is cheaper than this one.

### `data/logs/sweeper_log.md`

Append one run block, one lane block per sweeper, and one capture block per
lane, in the exact schema that file defines. It holds counts, hosts, tokens and
failure classes. **It never holds job titles, slugs or URLs**: that is what keeps
it on the right side of the project's ban on parallel job lists, and it is the
same line `data/logs/error_log.md` walks.

Three things go wrong here if you are not deliberate:

- **Missing token figures are `unmeasured`, never `0` and never omitted.** An
  agent killed by a rate limit reports no usage at all. Writing zero understates exactly the runs that went worst. Count
  them under `agents_unmeasured`.
- **Usage must be measured, not estimated.** Use host-provided usage if exposed. If you have an explicit usage export, run `python shared/tools/usage_report.py <export.jsonl>`. Otherwise record `unmeasured` for `main_session_tokens` and missing lane figures.
- **A script lane costs no tokens.** Its lane block has `agent:
  fetch_posting.py`, `lane_kind: script` and `tokens: 0`, which is a
  measurement there and not a missing figure.
- **A lane whose candidates the user declined still gets a capture block**, with
  `dispatched: 0`. It cost tokens and produced nothing, which is a measurement
  and not an absence.

### `data/capture-routes.md`

Update every row a sweeper or a capture agent contradicted, and add a row for
every host that was new this run. Each row carries the date and the evidence.

This is the step that makes the table worth consulting at Step 1 and Step 5. A
host you learned about and did not write down is rediscovered at full price next
sweep, and a row you left undated will one day be believed after it stopped
being true: `*.myworkdayjobs.com` was verified clean on 25 of 25 and was
returning 403 five days later.

---

## Step 8: sync the tracker

From the project root:

```
python shared/tools/sync_tracker.py --check
python shared/tools/sync_tracker.py
```

Run `--check` first and read the drift report. If it flags a validation error in
a folder you just created, fix the frontmatter in that `posting.md` and re-run,
rather than editing the workbook. Never open the workbook with a file tool.

The write-mode sync also moves every folder at `dropped`, `closed` or
`submitted` from `jobs/` into `data/archive/`, so the folders the
triage gate dropped in this run are under `archive/` once it has run. `--check`
lists those moves without making them. A move that fails on a locked file is
printed as a warning and retried by the next sync.

---

## Step 9: hand off to screening, out loud

New folders are at `stage: lead` with a blank `score`. They are not screened,
and nothing downstream may treat them as screened.

Close by telling the user:

- how many new leads exist now
- **how many the triage gate dropped, and on which rule.** Say it plainly rather
  than reporting only the survivors: the user approved a list at Step 4 and is
  getting back a shorter one, and a gate whose rejections are never shown is a gate
  nobody can find a fault in. Name the folders, since each one holds the quoted
  sentence that fired the rule. They are under `data/archive/` by
  now, moved there by Step 8
- how many leads on disk are still unscored in total, not just from this run
- how many are stubs (`open: unknown`) and therefore not yet safe to tailor
  from. The screener will score them but leave them at `lead`, and `prepare-application`
  re-reads them through the browser lane before anything is tailored
- **how many carry no posting date**, because most boards in this project
  publish none. The sweepers no longer chase a date the host does not show:
  freshness is confirmed by `posting-checker`, which runs on every posting
  before tailoring. Say so rather than presenting `posted=unknown` as a defect
  in the sweep, and do not skip the checker on a folder captured this morning.

Then offer to run `job-screener` over them. Do not run it silently as part of
the sweep: screening is a gate with its own owner, and folding it in here would
hide a rejection inside a discovery run. But make the offer every time. An
unscreened lead is worth nothing until it is scored, and a sweep that ends
without the offer only grows the unscored pile.

If the user says yes, dispatch `job-screener` with **up to five slugs per
agent**, in waves of six to eight agents like the captures. The screener
reads the profile once per run and scores each posting on its own, so five
slugs cost about a third of five single runs: measured over 192 single runs,
a screening took about 53k tokens of fresh input, of which only the posting
and the analysis are per posting. Two rules for the grouping:

- **Stubs go in their own agents, dispatched separately with the available model.** A stub is
  scored on a title, a company and a location, and a score of 70 or above only
  leaves it at `lead` for recapture, after which the real body is screened on
  the pinned model. The largest model at high effort adds nothing to that.
- **Keep one employer's postings together** where the counts allow, so a
  batch that dies loses one employer's worth and the retry is easy to name.

Keep every return line. A slug missing from an agent's reply was not scored:
check its folder for a `score` before dispatching it again, since the
screener finishes one posting before it opens the next.

Then run `sync_tracker.py --check` and `sync_tracker.py` once the screening
is done. That sync is what moves the folders the screener dropped out of
`jobs/` and into the archive.

**Stop there.** Report what passed and suggest the next step, but do not
start `prepare-application` in this session: see "What not to do".

---

## What not to do

- **Do not prepare an application in the session that ran a sweep or a
  screening batch.** Every turn of a session re-reads everything already in
  it, so a preparation started here pays for the whole sweep on each of its
  sixty to a hundred and fifty turns, and can reach half a million tokens of
  context and tens of millions of cache reads. Everything a
  preparation needs is on disk: tell the user which postings passed and that
  `prepare-application` on one of them belongs in a new session.
- **Do not capture a URL by hand in the main session.** That is the habit this
  split removes. Running `fetch_posting.py` is not that: it fetches text and
  decides nothing, and the capture agent still writes the folder under the
  contract. The empty-fetch protocol, the `market` rule and the
  `apply_method` rule live in `docs/roles/references/capture-contract.md`,
  which only the capture agents read, so a hand-written folder gets none of them
  and looks identical on disk. The single exception is a `blocked` host at Step
  5, where there is nothing to fetch and the user has asked for the stub anyway:
  write it to the contract's shape, marker included.
- **Do not write the candidate list into the project.** It lives in the
  sweepers' replies, then in the folders, then in the run summary. A standalone
  list of jobs is the parallel-file problem the project bans. Staging return
  lines and the URL to lane map in a session scratchpad outside the project
  during a long fan-out is fine and is not that. The declined-candidates
  section of the run summary is the one sanctioned exception, above.
- **Do not put job identity into `data/logs/sweeper_log.md`.** Counts, hosts, classes and
  tokens only. The moment it lists postings it becomes the third source of job
  data the project forbids.
- **Do not let a capture agent write `data/logs/error_log.md`.** The batch script is its only writer.
- **Do not run either browser agent inside a parallel wave**, and do not use one
  on a host the `web fetch` lane can read. They are the expensive lanes, they need
  an attended browser, and they carry the user's live sessions.
  `posting-capture-browser` also holds a `Write` tool at the same time, which is
  the widest grant in the project, so it runs only where the route table or a
  `retry=chrome` line says it must.
- **Do not move anything past `lead`.** Not to `screened`, not to `tailored`,
  and certainly not to `submitted`, which is the user's confirmation alone. A
  capture agent's own triage rejection is the one `stage` a sweep may write
  besides `lead`, and it is the agent that decides it, on the page it just read.
  Do not apply the triage rules yourself over a return line: you did not read the
  posting, and a rejection with no quoted sentence behind it is the thing the
  gate is built to avoid.
