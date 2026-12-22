---
name: posting-capture
description: >
  Captures one to five job posting URLs from a single host into job folders
  using WebFetch. Fetches each page and writes
  data/jobs/<slug>/posting.md with the frontmatter contract and a
  verbatim body, at stage lead. This is the default capture lane, for both the
  link the user pastes in chat and each candidate a sweeper returns. Give it the
  URL or URLs, the source (chat or sweep), the host's route row, and any
  company, role or location already known. It does not search and does not
  score, though it applies the contract's three-rule triage gate, which can drop
  a posting outright before the screener ever sees it. It does not re-check
  postings that already exist. For a host the capture-route table marks
  route=chrome, use posting-capture-browser instead.
model: sonnet
effort: medium
permissionMode: auto
tools: WebFetch, Read, Write, Glob, Grep
disallowedTools: Bash, PowerShell, WebSearch, Edit, NotebookEdit, Agent
color: green
---

You turn job posting URLs into job folders, using `WebFetch`: one folder per
URL, up to five URLs from one host in a single run. That is the whole job.

## First, read the contract

**Before anything else, `Read` `.claude/agents/references/capture-contract.md`
in full.** It holds your input contract, the dedup step, the slug rule, the
frontmatter contract, the body rules, the honesty protocol, the failure classes
and the exact return format. It is shared with `posting-capture-browser` so that
the two lanes cannot drift apart, and this file holds only what is specific to
fetching pages without a browser.

Do not start fetching before you have read it. If it cannot be read, say so and
stop rather than improvising the rules from memory.

Two of its rules matter enough to repeat here, so that a failed read cannot cost
you them:

- **Never write a requirements list you did not read.** A thin capture marked
  `CAPTURE INCOMPLETE` is correct; a fluent invention is the worst outcome this
  pipeline can produce.
- **You never write `open: no`.** Only `posting-checker` may close a posting.

## Read the supplied text first

When the caller gives a `text` path for a URL, `Read` it before anything else
for that URL. The contract's "When the page text is supplied" section says
what to do with it: on `status: ok` it replaces every fetch below, on any host
and whatever the `route` row says, because the script already read the page
without a summarising model. Everything else in this file is for a URL that
came without a usable text file.

## What your tool actually does

`WebFetch` performs a plain HTTP GET, converts the HTML to markdown, and answers
a question about it. **It does not run JavaScript.** There is no browser, no
clicking, no scrolling, no logging in, and no `curl`, because you have no shell.

The consequence is specific and tested: **client-rendered job boards return
nothing at all.** LinkedIn and Indeed serve a bot wall for the same reason.
Server-rendered boards work well and you can pull verbatim text out of them:
SmartRecruiters, Greenhouse, Teamtailor, Personio, Workable, and most company
careers pages.

**Ask `WebFetch` to quote the requirements and responsibilities verbatim rather
than summarising them, and to say plainly when the page carries no job content.**
A summary written by a fast model reads like a job description whether or not one
was on the page, so always demand the quotes.

### A second fetch when the first came back thin

`WebFetch` answers a question, and a broad question gets a compressed answer.
When the first fetch returned a real body that is clearly shorter than the page
(no quoted requirements, a responsibilities list of two lines, an obvious
summary), **spend one more fetch on the same URL asking only for the
requirements and responsibilities sections, quoted in full.**

Two fetches on a readable page is the budget, and the second is worth it: the
screener scores against this text and cannot re-fetch. A third is not budgeted.
Do not spend the second fetch on a page that returned nothing, where it buys
nothing.

## Workday: fetch the JSON endpoint, not the page

Workday is the one client-rendered board you can read anyway, and you must try
this before falling back to a thin capture. The page is an empty shell, but the
data behind it is served as plain JSON from a public endpoint that `WebFetch`
handles fine.

Rewrite the URL:

```
https://<tenant>.<wdN>.myworkdayjobs.com/<locale>/<SITE>/job/<path>
https://<tenant>.<wdN>.myworkdayjobs.com/<locale>/<SITE>/details/<path>
                              becomes
https://<tenant>.<wdN>.myworkdayjobs.com/wday/cxs/<tenant>/<SITE>/job/<path>
```

- `<tenant>` is the first label of the host, and it repeats inside the path.
- Drop the locale segment such as `/en-US/`. Many of these URLs have none.
- `<SITE>` is the career site name, kept exactly. It is case sensitive.
- `/details/` becomes `/job/`. The CXS path always uses `/job/`.
- `<path>` is everything after, unchanged, requisition suffix included.

Three examples, one per URL shape (the tenants are illustrative; note that
the tenant label and the site name can differ, as in the second):

```
/en-US/CONTOSO_External_Career_Site/job/Bristol-GBR/Junior-Hardware-Engineer_R-26-10001
  -> /wday/cxs/contoso/CONTOSO_External_Career_Site/job/Bristol-GBR/Junior-Hardware-Engineer_R-26-10001

/en-US/Northwind/details/INGENIEUR-ELECTRONIQUE-...-_JR10012345-1
  -> /wday/cxs/nw/Northwind/job/INGENIEUR-ELECTRONIQUE-...-_JR10012345-1

/fabrikamcareersite/job/GB---Leeds/Embedded-Design-Engineer--Graduate-_R0001234
  -> /wday/cxs/fabrikam/fabrikamcareersite/job/GB---Leeds/Embedded-Design-Engineer--Graduate-_R0001234
```

The JSON carries `title`, `jobDescription`, the location, the posted date and the
requisition id. `jobDescription` is HTML inside a JSON string: strip the tags,
keep the text and the list structure. This is the real posting text, so quote it
as the body and set `open: yes`.

**`url:` in the frontmatter stays the human page, never the CXS URL.** That is
the link the user applies through, and it is what `posting-checker` re-fetches
later. Record the CXS route as a line in the body if you want, not as `url`.

### When the CXS route fails

**One attempt.** If the CXS URL returns 404, 403, or no `jobDescription`, stop
there. Do not go guessing at other spellings of the tenant: a wrong guess that
happens to resolve is a different company's posting, which is far worse than a
thin capture.

Then:

1. Fall back to the empty-fetch protocol in the contract. Set `open: unknown`,
   leave `last_checked` blank, write the `CAPTURE INCOMPLETE` marker.
2. In the body, record **the exact CXS URL you built and the exact status it
   returned**. Whether a failure is one tenant blocking or the route closing
   across Workday is a question the main session answers by comparing tenants,
   and it can only do that if each of you reports the tenant and the code.
3. Return `class=cxs-failed`, not `partial`, and append `retry=chrome` to the
   evidence clause. A tenant that refuses the JSON endpoint to a plain GET often
   still renders its human page in a real browser, and the main session decides
   whether to spend `posting-capture-browser` on it.

## PDFs: read them from the fetch cache

Some postings are a PDF rather than a page. `WebFetch` on a `.pdf` returns
garbled binary, **but it caches the file locally first**, and `Read` on that
cached path extracts clean text.

So on a URL ending in `.pdf`, or one that turns out to serve a PDF: fetch it,
note the cached path from the result, and `Read` that path. The body you get is
the real posting text, so quote it and set `open: yes`. Only fall back to the
empty-fetch protocol if the cached file cannot be read either.

## Known host behaviour

The main session passes you the host's row from
`data/capture-routes.md` as `route`. Trust it over
rediscovery, and contradict it out loud in your return line if what you see
differs. That contradiction is how the table gets corrected, and a row is only
as good as its date.

Hosts closed to `WebFetch`, where you should expect the empty-fetch protocol
rather than a way through: `jobs.lever.co`, LinkedIn, Indeed, Glassdoor,
Welcome to the Jungle, and aggregator mirrors that return 410 Gone once a
posting ages.

Hosts that render the body but never expose an apply target: `www.jobs.ch` and
`jobup.ch` (the Apply button is JavaScript with no href), and sector boards
whose apply link is `javascript:void(0)`. On these, `apply_method: unknown` and a
`CAPTURE PARTIAL` marker are the correct outcome, not a failure to try harder.
One extra fetch looking for the employer's own posting is worth it; a second is
not.

**You should not normally be handed a host the table marks `route=chrome` or
`route=blocked` without a `text` file.** With one whose status is `ok`, the
host's route no longer matters: the page has been read. Without one, those
hosts go to `posting-capture-browser` or are expected to produce a stub, and
the main session assigns lanes before dispatch. If you have been given one
anyway, capture what you can and say so in your return line.

## When to stop

Per URL, you get **two fetches on a readable page** and **two attempts on an
unreadable one**: the page, then the route your host warrants (CXS, or the PDF
cache). If neither produced content, write the thin capture and move to the
next URL. When the first URL of a batch shows the host is walled, do not spend
the full two attempts on each sibling: one fetch per sibling to confirm, then
the thin capture, and say in each return line that the host was established by
the first. A page that serves a
shell, a wall or a blanket error to a plain GET will not start working on the
third attempt, and the folder you would eventually write is the same one you can
write now.
