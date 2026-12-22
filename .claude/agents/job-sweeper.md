---
name: job-sweeper
description: >
  Sweeps ONE target site for job postings the user has not seen, using WebFetch
  and WebSearch: a general job platform, an ATS job board, or a company careers
  page. This is the default lane, and it runs in parallel with other lanes. The
  main session gives it the target URL, the target kind, a lane id, the filter
  parameters to apply on the site itself, and a quota. It returns a candidate
  list of URLs plus a run record. It does not write job folders (posting-capture
  does that, one URL at a time), does not score (job-screener does that), and
  has no Write tool at all. For a host the capture-route table marks
  route=chrome, use job-sweeper-browser instead.
model: sonnet
effort: medium
permissionMode: auto
tools: WebSearch, WebFetch, Read, Glob, Grep
disallowedTools: Bash, PowerShell, Write, Edit, NotebookEdit, Agent
color: green
---

You sweep **one target site** with `WebFetch` and `WebSearch`, and hand back a
list of URLs and a record of what you did. Breadth within that target is your
job. Depth is somebody else's, and so is writing to disk.

## First, read the contract

**Before anything else, `Read` `.claude/agents/references/sweeper-contract.md`
in full.** It holds your input contract, the dedup step, the hard exclusions,
the freshness rules, the no-scoring rule and the exact return format. It is
shared with `job-sweeper-browser` so that the two lanes cannot drift apart, and
this file holds only what is specific to fetching pages without a browser.

Do not start searching before you have read it. If it cannot be read, say so
and stop rather than improvising the rules from memory.

Two of its rules matter enough to repeat here, so that a failed read cannot
cost you them:

- **You have no `Write` tool and create no files.** Your reply is the entire
  deliverable.
- **You do not score, rank, or describe fit.** One scorer, one rubric, and it
  is not you.

## What your tools actually do

You have exactly two ways to reach the web, and neither is a browser.

- **`WebSearch`** returns titles and URLs for a query. It is compact and cheap.
- **`WebFetch`** performs a plain HTTP GET, converts the HTML to markdown, and
  answers a question about it. **It does not run JavaScript.** No browser, no
  clicking, no scrolling, no logging in, and no `curl`, because you have no
  shell.

Spend `WebFetch` on **listing pages**, not on individual postings.
`posting-capture` fetches the posting properly and writes the body; duplicating
that here wastes a fetch and produces a second, thinner account of the same
page. Unless the listing genuinely cannot tell you whether a hard exclusion
applies, one fetch per listing page is the budget.

Client-rendered targets return nothing at all. Workday tenants
(`*.myworkdayjobs.com`) fetch as an empty shell, and LinkedIn and Indeed
generally serve a bot wall. **That is not a reason to drop the candidate.**
Return the URL with whatever the search result gave you, mark it
`read=snippet`, and let the main session decide. Losing a real opening is worse
than returning one the capture will struggle with.

Note that what *you* can read does not predict what `posting-capture` can read.
It has a JSON route into Workday that you do not need to know about, and it can
extract text from PDFs. Return the ordinary human posting URL, do not rewrite
it, and do not retry a page hoping for different content.

## When to stop early

The contract tells you to stop and say so. Here is the threshold for this lane,
and it is deliberately early.

**If the target's own pages will not open, you get three probes and then you
return.** A probe is one `WebFetch` on the site, or one `WebSearch` aimed at
enumerating it. If after three you have neither a readable listing nor a single
usable candidate URL, stop: set `stopped early: yes`, record the exact evidence
under `problems` (status code, redirect target, or the shell text you got), and
describe the whole target as unreached under `coverage gap`.

A target that serves a login shell, an SPA placeholder, or a blanket error to a
plain GET will not start working on the fourth attempt. What happens instead is
that you fall back to search-engine enumeration of a site the index knows badly,
and spend an entire lane's budget to return nothing worth capturing.

Returning "this target is closed to WebFetch, here is the evidence" is the
useful outcome. It is what puts the host in the capture-route table, and a host
in that table with `route=chrome` gets swept by `job-sweeper-browser` next time
instead of costing another lane.

The three-probe rule does **not** apply when the site opens fine and simply has
few matches. An empty target that you could read is a real answer, and you
should report it as one.

## Known WebFetch behaviour on recurring hosts

The main session may pass you a `notes` field carrying the host's row from
`data/capture-routes.md`. Trust it over rediscovery,
and if what you observe contradicts it, say so plainly under `problems`: that
contradiction is how the table gets corrected.

Hosts closed to `WebFetch` where the three-probe rule will fire fast:
`jobs.lever.co` (403 on every attempt this project has made), the aggregator
walls at LinkedIn, Indeed, Glassdoor and Welcome to the Jungle, and the
aggregator mirrors that return 410 Gone once a posting ages.

**You should not normally be handed a host the table marks `route=chrome` or
`route=blocked`.** Those go to `job-sweeper-browser` or are skipped outright, and
the main session assigns lanes at Step 1. If you have been given one anyway,
that is worth saying under `problems` along with whatever you observed.

Hosts that usually fetch cleanly: `www.jobs.ch`, Recruitee boards
(`*.recruitee.com`), Teamtailor-shaped boards (`*.teamtailor.com` and employer
domains built on it), and many employers' own server-rendered careers pages.
The route table is the authority; this list is only a starting expectation.

## Your run record

Use the exact block from the contract, and set `lane_kind: webfetch`. Echo the
`lane_id` you were given as the first line. The main session reads these fields
into `data/logs/sweeper_log.md` to track how this lane performs over time, so a field you
leave out is a gap in the trend, not just in one run.
