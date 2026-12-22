# Capture error log

One row per capture attempt that did not come back clean: the page would not
fetch, or it fetched but the information could not be extracted from it.

Written only by `shared/tools/append_capture_errors.py`, which the main session
runs once per capture batch with rows assembled from the capture agents' return
lines. A capture agent names the class and never writes this file. It is a log,
not a to-do list or a job list. It records **why an attempt failed**, never what the posting is. The
posting itself lives in `data/jobs/<slug>/` (or `data/archive/<slug>/`) or, when the capture was
abandoned, nowhere at all, which is exactly what a row here is for.

## What this file is for

A single failure is noise. The pattern across failures is the signal, and that
is the thing this file exists to expose: which hosts never render, which ATS
needs a route the way Workday needed its JSON endpoint, and how much of the
pipeline is arriving as stubs. Read the Class column down the page before
reading any individual row.

## Failure classes

Use exactly one of these per row. A fixed vocabulary is what makes the column
countable, so do not invent a new class to be more descriptive. Put the detail
in the Detail column instead.

| Class | Means |
|---|---|
| `empty-shell` | Fetched fine, but the page is a client-rendered container with no job content in the HTML |
| `bot-wall` | A login wall, cookie wall, Cloudflare interstitial, or 403 stood in the way |
| `not-found` | 404 or 410. The link is dead |
| `server-error` | 5xx, a timeout, or the fetch otherwise did not complete |
| `redirect` | Redirected across hosts and the destination was not the posting |
| `wrong-page` | Loaded real content, but it was a search results page, a job list, or a different requisition |
| `cxs-failed` | A Workday posting whose `/wday/cxs/` JSON route also did not return a `jobDescription` |
| `partial` | The body was readable but incomplete: no requirements text, no location, or an `apply_method` that could not be identified |
| `no-hints` | The fetch failed and the caller supplied no company, role or location, so nothing could be written at all |

`partial` is the one people forget to log. A capture that produced a folder is
still a failure worth a row if the body is too thin for `job-screener` to score
against, and those are the folders that quietly become bad applications later.

A `partial` row now has a twin on disk: the capture contract makes the agent
open the body with a `CAPTURE PARTIAL` line naming the missing field, the way a
stub opens with `CAPTURE INCOMPLETE`. The row and the marker are written
together or the outcome is invisible to whoever tailors from the folder. If you
find a row here with no marker in the folder, the marker is the one that was
missed, and nothing downstream saw it.

Three boundaries that have been got wrong in practice: a client-rendered widget
with no content is `empty-shell`, not `bot-wall`; HTTP 429 is `server-error`;
and a hints-only capture is outcome `thin` with a fetch class, never `partial`.

## Outcomes

| Outcome | Means |
|---|---|
| `thin` | A folder was created, `open: unknown`, body carries the `CAPTURE INCOMPLETE` marker |
| `none` | No folder was created. The URL is recorded here and nowhere else |
| `partial` | A folder was created with a real body that is missing a specific field, named in Detail |

An outcome of `none` is the only case where this file is the sole record of a
posting's existence. Those rows are worth re-trying by hand.

## Log

The Lane column says which capture agent made the attempt, `webfetch` or
`browser`. The same URL can legitimately appear once per lane: that pair is what a
`retry=chrome` produces, and reading the two rows together is how the route table
learns whether the browser helped.

Newest at the bottom. One line per attempt, appended, never rewritten.

| Date | Slug or URL | Host | ATS | Lane | Class | Detail | Outcome |
|---|---|---|---|---|---|---|---|
