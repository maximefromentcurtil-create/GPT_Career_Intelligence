# Capture routes

Which hosts can be read, and how. One row per host pattern.

This table is what turns host knowledge from something rediscovered every sweep
into something the pipeline keeps. **It assigns agents, it does not merely
advise them.** It is read twice in a run: at Step 1, to decide whether a target
goes to `job-sweeper` or `job-sweeper-browser`, and at Step 5, to decide whether
a posting goes to `posting-capture`, to `posting-capture-browser`, or to no
capture agent at all. The row is then also passed into the agent as `route`, so
it knows what to expect before it fetches.

The host that matters at Step 5 is the **posting's own host**, which is often
not the host of the target that found it.

**One table.** The main session that runs a sweep owns this file for that run
and updates it at Step 7b of the `sweep` skill, from the sweepers' `problems`
lines and the capture return lines. No subagent writes it. A second copy
anywhere else drifts from this one within weeks.

The rows below ship with the project: they describe public job boards and
applicant tracking systems, not anyone's search. Add a row for every employer
careers site the user sweeps, and re-verify a shipped row before trusting it
(see "Every row carries a date").

## The ATS column

Each row also names the **applicant tracking system** the host uses, in the
`apply_method` vocabulary, or `unknown` where the apply control cannot be read
on that host. A capture agent given the row writes that value as
`apply_method` rather than working it out from the page, because working it
out from the page gives different answers on different postings of one host.
The page only overrides the column when it visibly hands off to a different
system, and the agent says so in its return line, which is how the column gets
corrected. Blank means nobody has recorded it and the agent decides from the
page as before.

## What a route means

A "plain fetch" below is the non-browser lane: `web fetch`, or the plain HTTP of
`shared/tools/fetch_posting.py`. Both run no JavaScript, although
`fetch_posting.py` can also print a page through headless Chrome.

| Route | Means | Sweeps with | Captures with |
|---|---|---|---|
| `direct` | A plain fetch reads the page. Nothing special needed. | `job-sweeper` | `posting-capture` |
| `cxs` | Workday. The human page is an empty shell, but `/wday/cxs/<tenant>/<SITE>/job/<path>` serves the same requisition as JSON. The `posting-capture` agent holds the rewrite rule. | `job-sweeper` | `posting-capture` |
| `pdf` | The posting is a PDF. See below. | `job-sweeper` | `posting-capture` |
| `chrome` | A plain fetch cannot read it, but a real browser is expected to. | `job-sweeper-browser` | `posting-capture-browser` |
| `blocked` | No known route. Both lanes have failed on it with evidence. | nothing | **nothing.** No capture agent is dispatched |

`chrome` and `blocked` are different answers and the difference matters. `chrome`
says use the other lane; `blocked` says spend no agent on this host at all,
because the folder that would come back is a stub whose content is already known
from the sweeper's line. A host moves from `chrome` to `blocked` only when the
browser lane has also failed on it, with evidence recorded here.

**The `pdf` route.** `web fetch` saves the file before returning garbled binary,
and `Read` on the cached path extracts clean text. The browser opens a PDF in a
viewer it cannot read as text, so here the browser is the weaker lane and a
`pdf` posting must not be sent to `posting-capture-browser`.

## Every row carries a date

**A row without `last verified` is not usable.** This table describes other
people's infrastructure, and it goes stale silently. The pattern to expect: a
Workday route that captures cleanly on every posting one week can return HTTP
403 on every requisition of one tenant a few days later. Nothing in the
pipeline notices if the route lives in a prompt with no date on it. A
confidently wrong row is worse than a missing one: it makes captures fail closed
while everything reports success.

When a row's evidence is older than about two months, treat it as a hypothesis
and re-verify on the first posting of the batch rather than the last.

## The table

| Host pattern | Route | ATS | Last verified | Evidence |
|---|---|---|---|---|
| `*.myworkdayjobs.com` | `cxs` | `workday` | 2026-11-17 | Clean on most tenants across all three URL shapes. **A 403 is per requisition, not per tenant**: a withdrawn or filled requisition can answer 403 on the CXS endpoint instead of 404, while the tenant stays open for live ones. Before concluding anything about a host, probe a second, current requisition; then send the browser at the human page to tell a pulled requisition from a block (Workday's not-found text is "The page you are looking for doesn't exist."). A 403 alone is never closure. `fetch_posting.py` has seen CXS answer 429 while headless Chrome rendered the human page in full. Some tenants render their board fully in Chrome, where `?q=` drives the search. |
| any `.pdf` URL | `pdf` | | 2026-08-26 | Garbled binary from `web fetch`, clean text from `Read` on the cached file. The ATS is whatever the PDF says, usually `email`. |
| `*.teamtailor.com`, and employer domains whose footer says "Applicant tracking system by Teamtailor" | `direct` | `teamtailor` | 2026-11-25 | Render fine on plain fetch, often with no posting dates. Expired requisitions return 410 or a "position filled" page. `fetch_posting.py` reads live postings in full on plain HTTP, with posted date and salary where stated. |
| `*.recruitee.com` | `direct` | `recruitee` | 2026-08-27 | Detail pages that exist render; expired ones 404. |
| `jobs.ashbyhq.com` | `chrome` | `ashby` | 2026-11-17 | A plain fetch gets a "Jobs" header and nothing else. In the browser lane postings read in full with no wall; it is client-rendered, so wait about 3 seconds after navigating, since `get_page_text` can return "No text content found" straight after loading. The apply href is `<posting url>/application`. The page shows no dates. An employer can reuse one description across requisitions, so identical text between two postings is not a read error. **Prefer the API row below**: `fetch_posting.py` reads full descriptions from it, and `--board` lists a whole board in one request. |
| `api.ashbyhq.com/posting-api/job-board/<org>` | `direct` | `ashby` | 2026-11-17 | Public JSON with full descriptions, publication dates, teams and URLs, no authentication. No source-side filters. Discovery and text only: the human posting URL stays `jobs.ashbyhq.com`. |
| `jobs.lever.co/*` | `blocked` | `lever` | 2026-08-31 | HTTP 403 to `web fetch` on every attempt. The public API (`api.lever.co/v0/postings/<co>`) is what `fetch_posting.py` reads, for both board listing and posting text. |
| `*.gestmax.fr` | `direct` | `gestmax` | 2026-11-17 | Renders on plain fetch. Discovery is a listing walk at `/search/index/page/N`, about 20 per page, newest requisition ids first; facets and site search expose no hrefs to a plain fetch. The listing shows a posting date on most rows; detail pages show no dates or contract type but carry a "Niveau d'expérience" field. Apply link `/apply/<req>/1/<slug>`. **`web fetch`'s summariser is the weak point**: it paraphrases most bodies and refuses some defence-related pages outright, so such a body is `CAPTURE PARTIAL` and a refusal is `retry=chrome`, not a block. `fetch_posting.py` reads the same pages verbatim on plain HTTP. A closed offer states "il n'est plus possible de postuler". |
| `*.talent-soft.com` | `direct` | `unknown` | 2026-11-17 | Talentsoft boards, server-rendered: offer pages (reference, contract, location, missions, profile) read on plain fetch. The apply control is usually JavaScript with no href, or only a spontaneous-application link, so `apply_method` stays `unknown` and captures are `CAPTURE PARTIAL`. Talentsoft is not in the `apply_method` vocabulary. A redirect to `accueil.aspx` means the offer was removed (Chrome shows a page titled "Erreur" saying the offer no longer exists): send it to the checker, not to a recapture. |
| SuccessFactors career sites (`/job/<City>-<Title>/<id>/`, apply at `/talentcommunity/apply/<id>/`) | `direct` | `successfactors` | 2026-10-07 | Mixed. Some are server-rendered and read on plain fetch, paginated with `startrow` offsets; the first fetch can return rows without URLs. Others are fully client-rendered and answer "There are currently no open position matching your search" to a plain fetch for postings that are genuinely open: **never read that message as closure**, and give that host a `chrome` row. The on-page requisition number can differ from the URL id. Some pages still state a closing date that has passed. |
| Phenom careers sites (pages carrying `window.phApp`) | `chrome` | `other` | 2026-11-25 | HTTP 410 Gone on every job page to a plain fetch regardless of requisition, a session-gated bot block, **not** closure. In Chrome, listing and detail render with real posted dates, and search and country facets can be driven; facets silently lose state after a sort change. After the first load in a tab, `innerText` can come back empty: the description is reliably in `window.phApp.ddo.jobDetail.data.job.description`, read in slices because `javascript_tool` output is cut at about 700 to 1000 characters. `fetch_posting.py`'s headless Chrome renders these pages in full, so the browser lane is often not needed. The job data's `applyUrl` may point at a Workday tenant while the visible Apply control has no href. |
| `www.jobs.ch`, `www.jobup.ch` | `direct` | `unknown` | 2026-09-09 | Renders at listing and detail level. **The Apply button is JavaScript with no href**, so `apply_method: unknown` and a `partial` outcome are the norm. Browser retries recover some stubs; retry there only for a stub that is otherwise worth having. |
| `careers.werecruit.io` | `direct` | `unknown` | 2026-11-25 | WeRecruit-hosted boards (`/fr/<company>/offres/<slug>-<hex id>`). Read in full on plain HTTP. The apply form is WeRecruit's, which is not in the `apply_method` vocabulary, so `unknown` and `CAPTURE PARTIAL`. Some pages show only an update date. |
| `apec.fr` | `chrome` | `unknown` | 2026-09-04 | A plain fetch gets a login shell on every GET, search and detail alike. No JSON route. In the browser lane a detail page rendered with no login wall. **Benched from the sweep rotation**: a sweep of it cost far more than the candidates it returned. Put it back only after a browser sweep returns live candidates that capture cleanly. |
| `welcometothejungle.com` | `chrome` | `unknown` | 2026-11-09 | Plain fetch: 403, or an empty shell with navigation and footer and no job body. In the browser the site renders normally behind a cookie layer with no bot wall, but no live body has been read here yet; re-verify on a live posting. |
| `www.jobteaser.com` | `chrome` | `unknown` | 2026-11-09 | Plain fetch returns 410, 403 or an empty shell. In the browser a posting read in full with no login wall, including posted date and experience line. "Postuler" is a JavaScript button with no href, so captures come back `partial` on the apply route. |
| `glassdoor.com` | `blocked` | `unknown` | 2026-08-26 | 403 on every attempt. |
| `linkedin.com`, `indeed.com` | `blocked` | `unknown` | 2026-08-26 | Bot wall. LinkedIn has served an unrelated posting under a valid-looking URL. Find the employer's own posting instead. |
| `apply.hollo.io` | `blocked` | `other` | 2026-08-26 | Client-rendered ATS widget, no content in the HTML. |
| `engagement-jeunes.com`, `jobintree.com`, `jobs-stages.letudiant.fr`, `*.jooble.org` | `blocked` | `unknown` | 2026-08-27 | Aggregator mirrors: HTTP 410, 403 or an empty shell, and they expire faster than the postings they mirror. Find the employer's own URL instead. |

## Hosts not in this table

Sweep them with `job-sweeper` and capture them with `posting-capture`, the
default lanes. An unknown host is assumed `direct` until a run proves otherwise,
and proving otherwise is what the three-probe stop rule in the `job-sweeper`
agent is for: it costs three fetches to add a row here instead of a whole lane's
budget.

A capture that fails on an unknown host returns `retry=chrome`, which is how a
host earns a `chrome` row rather than a `blocked` one. Only a browser lane that
also failed justifies `blocked`.

Add the row at Step 7b, with the date and the evidence. A host you learned about
and did not write down will be rediscovered at full price next sweep.
