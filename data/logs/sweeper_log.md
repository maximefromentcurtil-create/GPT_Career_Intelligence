# Sweeper log

Metrics for discovery runs. One block per sweep, one per sweeper lane, and one
per capture batch, so the cost and yield of the pipeline can be tracked over
time instead of re-derived from each run summary by hand.

Written **only by the main session**, at Step 7b of the `sweep` skill. No
subagent writes it: the main session is the only thing that sees every lane's
usage, and one writer is what keeps the numbers reconcilable.

## What this file is, and is not

This is a **metrics file**. It holds counts, host names, token totals and
failure classes.

**It must never hold a list of jobs.** No job titles, no slugs, no posting URLs,
no companies as candidates. `WORKFLOW.md` bans parallel files that list jobs across
postings, and that ban is not softened here. What makes this file legal is the
same thing that makes `error_log.md` legal: it records how a *process* behaved,
never what a *posting* is, and nothing reads it to decide what to do with a job.
Host names appear as infrastructure, the way `error_log.md` carries a host.

If you ever find yourself reading this file to answer "what did we find", that is
the drift this rule exists to prevent. Findings are in
`data/sweeps/<date>-sweep.md`; postings are in
`data/jobs/<slug>/`.

The prose in a run block is two lines: what worked, what blocked. Narrative
belongs in the sweep summary.

## The ID system

Three ids, so a sweeper lane can be matched to the captures that came out of it.

- **`run`**: the sweep date plus a letter, `2026-08-31a`. A second sweep the
  same day is `2026-08-31b`. The matching sweep summary carries the same id.
- **`lane`**: `<run>-L<n>`, numbered in dispatch order, `2026-08-31a-L3`. The
  main session assigns it at Step 1 and passes it to the sweeper, which echoes
  it back in its run record.
- **`capture`**: a capture block carries the `lane` id of the sweeper whose
  candidates it captured. The main session holds the URL to lane mapping in its
  staging scratchpad during the fan-out. That mapping stays outside the project,
  because it is a list of jobs.

A lane whose candidates the user declined at the checkpoint still gets a capture
block, with `dispatched: 0`. A declined lane is a real and useful measurement:
it cost tokens and returned nothing to disk.

## Blocks and fields

Flat `key: value` lines inside a fence, the same shape as `posting.md`
frontmatter. **Never write an inline `#` comment on a value line**: it is read as
part of the value. Prose goes outside the fence.

### Run block

```
run: <id>
date: <YYYY-MM-DD>
scope: <one short phrase, what was asked for>
lanes: <n>
lanes_browser: <n>
targets_blocked: <n>
postings_examined: <n>
candidates_returned: <n>
candidates_after_dedup: <n>
candidates_approved: <n>
folders_created: <n>
sweeper_tokens: <n>
capture_tokens: <n>
agent_tokens_total: <n>
agents_measured: <n>
agents_unmeasured: <n>
main_session_tokens: <n or unmeasured>
rate_limited: <yes|no>
```

### Lane block

```
lane: <id>
run: <id>
agent: <job-sweeper|job-sweeper-browser|fetch_posting.py>
target: <host>
target_kind: <platform|ats_board|company_careers>
lane_kind: <webfetch|browser|script>
provider: <claude>
model: <exact model id or unmeasured>
postings_examined: <n>
candidates_returned: <n>
duplicates_dropped: <n>
dropped_on_exclusions: <n>
dropped_on_stated_closure: <n>
dropped_on_date_filter: <n>
dates_available: <yes|no|partial|unknown>
keyword_groups_run: <x of y, or unknown>
pagination: <exhausted|first page only|not applicable|unknown>
filters_at_source: <n>
fetches_used: <n>
stopped_early: <yes|no>
tokens: <n or unmeasured>
blocked: <yes|no>
block_class: <error_log.md class, or blank>
```

### Capture block

```
capture: <lane id>
run: <id>
provider: <claude>
model: <exact model id or unmeasured>
dispatched: <n>
clean: <n>
partial: <n>
thin: <n>
no_folder: <n>
tokens: <n or unmeasured>
agents_measured: <n>
agents_unmeasured: <n>
```

## Vocabularies and rules

- **`block_class`** uses `error_log.md`'s failure classes exactly:
  `empty-shell`, `bot-wall`, `not-found`, `server-error`, `redirect`,
  `wrong-page`, `cxs-failed`, `partial`, `no-hints`. Do not invent a class here.
  One vocabulary, two files.
- **`provider` and `model` describe execution, not job identity**: `claude`
  and the exact model id the lane ran on.
- **`unmeasured` is a real value and must be used.** An agent killed by a rate
  limit reports no usage at all: the error replaces the usage block, and its
  spend is permanently unknown. Writing `0` there, or quietly omitting them, understates
  exactly the runs that went worst. Count them in `agents_unmeasured` and leave
  `tokens: unmeasured`.
- **`main_session_tokens` is read from the transcript**:
  `shared/tools/session_tokens.py` prints the main session's fresh, write, read
  and out figures, and the field is their sum. If the transcript cannot be read,
  write `unmeasured` rather than a number you do not trust.
- **A lane listed by `fetch_posting.py --board` is a lane.** Its block has
  `agent: fetch_posting.py`, `lane_kind: script` and `tokens: 0`: no model
  ran, so zero is a measurement there and not a missing figure.
- **Token totals are per-agent totals**, not split into read and write. Agent
  returns expose one figure. If a future return exposes the split, add
  `tokens_in` and `tokens_out` beside `tokens` rather than replacing it, so the
  earlier rows stay comparable.
- **`postings_examined` is the discovery number.** There is no "jobs screened"
  field and there must not be: screening is `job-screener`, which runs after the
  sweep, deliberately outside it. A field a discovery run can never fill is a
  column of nulls in the first dashboard that reads this.
- **Capture tokens are only attributable when a batch holds one lane.** Where
  practical, batch by lane. Where a batch mixes lanes, put `unmeasured` on each
  lane's capture block and carry the real figure in the run block's
  `capture_tokens`.

---

# Runs
