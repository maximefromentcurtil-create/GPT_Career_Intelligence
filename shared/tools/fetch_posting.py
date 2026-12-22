"""Fetch the text of job postings verbatim, and list an ATS board, without a model.

web fetch passes every page through a summarising model, so a capture written
from it is part paraphrase, and a client-rendered page reads as nothing at
all. This script reads the same pages deterministically: the public JSON API
where the ATS has one (Ashby, Greenhouse, Lever, SmartRecruiters, Workday
CXS), a plain HTTP GET otherwise, and headless Chrome when the GET returns a
shell. The text is the page's own words, written to one file per URL that a
capture agent then reads instead of fetching.

It decides nothing about a posting. Market, apply method, the triage gate,
the slug and dedup stay with the capture contract; whether a posting is
closed stays with posting-checker. No user agent is disguised and nothing is
done to get past a bot check: a walled page is reported as `wall`.

Usage, from the project root:
    python shared/tools/fetch_posting.py --out <dir> <url> [<url> ...]
    python shared/tools/fetch_posting.py --board <board-url> [--company "<name>"]
        [--locations UK,FR,CH] [--family "<name>=<kw>,<kw>"] ...

Fetch mode writes <dir>/<nn>-<host>.txt per URL and prints one line per URL:
    <url> | <file> | method=<m> status=<ok|thin|wall|error> http=<code> chars=<n>
`ok` means real text came back, not that the posting is live: a 410 page that
still renders, or a page saying the offer is closed, is `ok` with its code in
`http`, and the text says the rest.
Each file opens with a header (url, fetched, method, status, http, characters,
title, and posted/closes/location when the source states them), a line of
four dashes, then the text. <dir> belongs under tmp/, which git ignores: the
files are a fetch cache for one capture batch, never job data.

Board mode lists every posting on an Ashby, Greenhouse or Lever board from
its public API, in the sweeper contract's candidate-line shape, split into new
candidates, out of location, excluded by title seniority, and already on
disk. --family tags each title with the first keyword group it matches; it is
a statement about the title against the stated filters, never a score.

Exit codes: 0 every URL fetched `ok` (or the board listed), 1 at least one URL
was not `ok`, 2 usage error or the board could not be read.
"""

from __future__ import annotations

import argparse
import datetime
import html
import importlib.util
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
USER_AGENT = "Mozilla/5.0 (compatible; posting-fetch/1.0)"
MIN_CHARACTERS = 400
WALL_MAX_CHARACTERS = 3000
WALL_PHRASES = (
    "verify you are human",
    "i'm not a robot",
    "are you a robot",
    "checking your browser",
    "access denied",
    "enable javascript",
    "vérifiez que vous êtes humain",
    "accès refusé",
)
# The sweeper contract's seniority exclusion, as title words.
SENIORITY_WORDS = (
    "senior", "sr", "lead", "principal", "staff", "architect", "architecte",
    "expert", "manager", "head", "director", "directeur", "directrice", "vp",
    "chief",
)
COUNTRY_CODES = {
    "france": "FR", "fr": "FR", "fra": "FR",
    "switzerland": "CH", "suisse": "CH", "schweiz": "CH", "ch": "CH", "che": "CH",
    "united kingdom": "UK", "uk": "UK", "gb": "UK", "gbr": "UK",
    "great britain": "UK", "england": "UK", "scotland": "UK", "wales": "UK",
}


# ------------------------------------------------------------------ http

def iri_to_uri(url: str) -> str:
    """Percent-encode non-ASCII characters (an accented path on a French careers site, say),
    leaving the escapes and reserved characters already there alone."""
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.encode("idna").decode("ascii") if not parts.netloc.isascii() else parts.netloc
    safe = "/:@!$&'()*+,;=%-._~"
    return urllib.parse.urlunsplit((
        parts.scheme, host, urllib.parse.quote(parts.path, safe=safe),
        urllib.parse.quote(parts.query, safe=safe + "?"), parts.fragment))


def http_get(url: str, accept: str = "*/*", timeout: int = 30):
    """Return (status, text). Status 0 means the request did not complete."""
    url = iri_to_uri(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": accept,
                      "Accept-Language": "en,fr;q=0.8"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            charset = response.headers.get_content_charset()
            status = response.status
    except urllib.error.HTTPError as exc:
        return exc.code, ""
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, str(exc)
    if not charset:
        match = re.search(rb'charset=["\']?([A-Za-z0-9_-]+)', raw[:2048])
        charset = match.group(1).decode("ascii") if match else "utf-8"
    try:
        return status, raw.decode(charset, errors="replace")
    except LookupError:
        return status, raw.decode("utf-8", errors="replace")


def get_json(url: str):
    """Return (status, parsed JSON or None)."""
    status, text = http_get(url, accept="application/json")
    if status != 200:
        return status, None
    try:
        return status, json.loads(text)
    except ValueError:
        return status, None


def _find_chrome():
    spec = importlib.util.spec_from_file_location(
        "cv_build", ROOT / "shared" / "cv-render" / "build.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module.find_chrome()


def chrome_dom(url: str, timeout: int = 90) -> str:
    """The rendered DOM of url from headless Chrome, or '' when it failed."""
    try:
        chrome = _find_chrome()
    except SystemExit:
        return ""
    command = [chrome, "--headless", "--disable-gpu", "--no-sandbox",
               "--virtual-time-budget=10000", "--dump-dom", url]
    try:
        result = subprocess.run(command, capture_output=True, timeout=timeout,
                                check=False)
    except (subprocess.TimeoutExpired, OSError):
        return ""
    return result.stdout.decode("utf-8", errors="replace")


# ------------------------------------------------------------------ html

class _Text(HTMLParser):
    # Navigation and footers are site furniture, never posting text.
    SKIP = {"script", "style", "noscript", "svg", "template", "head", "iframe",
            "nav", "footer"}
    BLOCK = {"p", "div", "section", "article", "header", "main", "ul", "ol",
             "table", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "dd", "dt",
             "blockquote", "pre", "form", "aside", "figure"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.main_parts: list[str] = []
        self.skip = 0
        self.main = 0

    def _add(self, piece):
        self.parts.append(piece)
        if self.main:
            self.main_parts.append(piece)

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif self.skip:
            return
        elif tag == "main":
            self.main += 1
        elif tag == "li":
            self._add("\n- ")
        elif tag in ("br", "hr"):
            self._add("\n")
        elif tag in ("td", "th"):
            self._add(" ")
        elif tag in self.BLOCK:
            self._add("\n\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif self.skip:
            return
        elif tag == "main":
            self.main = max(0, self.main - 1)
        elif tag in self.BLOCK or tag == "li":
            self._add("\n")

    def handle_data(self, data):
        if not self.skip:
            self._add(re.sub(r"\s+", " ", data))


def _tidy(parts: list[str]) -> str:
    lines = [re.sub(r"[ \t\u00a0]+", " ", line).strip()
             for line in "".join(parts).split("\n")]
    out: list[str] = []
    for line in lines:
        if line in ("", "-"):
            if out and out[-1] != "":
                out.append("")
        else:
            out.append(line)
    return "\n".join(out).strip()


def html_to_text(markup: str) -> str:
    """Visible text of an HTML fragment or page, lists and paragraphs kept.

    When the page has a <main> element holding a real amount of text, only
    that is returned: the rest is menus, cookie notices and related links.
    """
    parser = _Text()
    parser.feed(markup or "")
    main = _tidy(parser.main_parts)
    return main if len(main) >= MIN_CHARACTERS else _tidy(parser.parts)


def page_title(markup: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", markup or "", re.S | re.I)
    return " ".join(html.unescape(match.group(1)).split()) if match else ""


def jsonld_posting(markup: str) -> dict:
    """The first schema.org JobPosting embedded in the page, or {}."""
    pattern = r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>'
    for block in re.findall(pattern, markup or "", re.S | re.I):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
            elif isinstance(node, dict):
                kind = node.get("@type")
                if kind == "JobPosting" or (isinstance(kind, list) and "JobPosting" in kind):
                    return node
                stack.extend(node.get("@graph", []) if isinstance(node.get("@graph"), list) else [])
    return {}


# ------------------------------------------------------------------ routes

def api_route(url: str):
    """Return (method, api_url, key) for a posting on a known ATS, or None.

    key is what identifies the posting inside the API answer (Ashby returns
    the whole board), and is None when the API URL is the posting itself.
    """
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.")
    segments = [s for s in parts.path.split("/") if s]
    if host == "jobs.ashbyhq.com" and len(segments) >= 2:
        return ("ashby-api",
                "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true"
                .format(segments[0]), segments[1])
    if host.endswith("greenhouse.io") and "jobs" in segments:
        index = segments.index("jobs")
        if index >= 1 and len(segments) > index + 1:
            return ("greenhouse-api",
                    "https://boards-api.greenhouse.io/v1/boards/{}/jobs/{}".format(
                        segments[index - 1], segments[index + 1]), None)
    if host in ("jobs.lever.co", "jobs.eu.lever.co") and len(segments) >= 2:
        api_host = "api.eu.lever.co" if ".eu." in host else "api.lever.co"
        return ("lever-api", "https://{}/v0/postings/{}/{}".format(
            api_host, segments[0], segments[1]), None)
    if host == "jobs.smartrecruiters.com" and len(segments) >= 2:
        return ("smartrecruiters-api",
                "https://api.smartrecruiters.com/v1/companies/{}/postings/{}".format(
                    segments[0], segments[1].split("-")[0]), None)
    if host.endswith(".myworkdayjobs.com"):
        tenant = host.split(".")[0]
        if segments and re.fullmatch(r"[a-z]{2}-[A-Z]{2}", segments[0]):
            segments = segments[1:]
        if len(segments) >= 3 and segments[1] in ("job", "details"):
            return ("workday-cxs", "https://{}/wday/cxs/{}/{}/job/{}".format(
                parts.netloc, tenant, segments[0], "/".join(segments[2:])), None)
    return None


def _date(value) -> str:
    if isinstance(value, (int, float)):
        return datetime.datetime.fromtimestamp(
            value / 1000, datetime.timezone.utc).date().isoformat()
    return str(value)[:10] if value else ""


def from_api(method: str, data, key) -> dict | None:
    """Normalise one ATS API answer to {title, location, posted, text}."""
    if method == "ashby-api":
        job = next((j for j in data.get("jobs", []) if j.get("id") == key), None)
        if not job:
            return None
        places = [job.get("location", "")] + [
            s.get("location", "") for s in job.get("secondaryLocations", [])]
        extra = "Employment type: {}\nDepartment: {}\nTeam: {}\nApply: {}".format(
            job.get("employmentType", ""), job.get("department", ""),
            job.get("team", ""), job.get("applyUrl", ""))
        return dict(title=job.get("title", ""), location="; ".join(p for p in places if p),
                    posted=_date(job.get("publishedAt")),
                    text=html_to_text(job.get("descriptionHtml", "")) + "\n\n" + extra)
    if method == "greenhouse-api":
        return dict(title=data.get("title", ""),
                    location=(data.get("location") or {}).get("name", ""),
                    posted=_date(data.get("first_published") or data.get("updated_at")),
                    text=html_to_text(html.unescape(data.get("content", ""))))
    if method == "lever-api":
        categories = data.get("categories") or {}
        chunks = [html_to_text(data.get("description", ""))]
        for item in data.get("lists", []):
            chunks.append(item.get("text", "") + "\n" + html_to_text(
                "<ul>{}</ul>".format(item.get("content", ""))))
        chunks.append(html_to_text(data.get("additional", "")))
        chunks.append("Commitment: {}\nTeam: {}\nApply: {}".format(
            categories.get("commitment", ""), categories.get("team", ""),
            data.get("applyUrl", "")))
        return dict(title=data.get("text", ""), location=categories.get("location", ""),
                    posted=_date(data.get("createdAt")),
                    text="\n\n".join(c for c in chunks if c.strip()))
    if method == "smartrecruiters-api":
        place = data.get("location") or {}
        sections = (data.get("jobAd") or {}).get("sections") or {}
        chunks = []
        for name in ("companyDescription", "jobDescription", "qualifications",
                     "additionalInformation"):
            section = sections.get(name) or {}
            if section.get("text"):
                chunks.append(section.get("title", name) + "\n" + html_to_text(section["text"]))
        chunks.append("Apply: {}".format(data.get("applyUrl", "")))
        return dict(title=data.get("name", ""),
                    location=", ".join(p for p in (place.get("city"), place.get("country")) if p),
                    posted=_date(data.get("releasedDate")),
                    text="\n\n".join(chunks))
    if method == "workday-cxs":
        info = data.get("jobPostingInfo") or {}
        if not info.get("jobDescription"):
            return None
        extra = "Requisition: {}\nTime type: {}".format(
            info.get("jobReqId", ""), info.get("timeType", ""))
        return dict(title=info.get("title", ""), location=info.get("location", ""),
                    posted=str(info.get("startDate") or info.get("postedOn") or ""),
                    text=html_to_text(info["jobDescription"]) + "\n\n" + extra)
    return None


def classify(text: str) -> str:
    """ok, thin or wall, from the text alone."""
    flat = " ".join(text.casefold().split())
    if len(flat) < WALL_MAX_CHARACTERS and any(p in flat for p in WALL_PHRASES):
        return "wall"
    if len(flat) < MIN_CHARACTERS:
        return "thin"
    return "ok"


def fetch(url: str, use_chrome: bool = True, cache: dict | None = None) -> dict:
    """Fetch one posting. Returns the header fields plus `text`."""
    cache = cache if cache is not None else {}
    result = dict(url=url, method="http", status="error", http="", title="",
                  location="", posted="", closes="", text="")
    route = api_route(url)
    if route:
        method, api_url, key = route
        if api_url not in cache:
            cache[api_url] = get_json(api_url)
        status, data = cache[api_url]
        posting = from_api(method, data, key) if data is not None else None
        if posting and classify(posting["text"]) == "ok":
            result.update(posting, method=method, http=str(status), status="ok")
            return result
        result["http"] = "{} from {}".format(status, method)

    status, markup = http_get(url, accept="text/html,application/xhtml+xml")
    text = html_to_text(markup) if status == 200 else ""
    method = "http"
    # A 404 is a dead link and a browser would read the same one. Any other
    # failure (403, 410, 429, a shell) may still render in a real browser.
    if status != 404 and (status != 200 or classify(text) != "ok") and use_chrome:
        rendered = chrome_dom(url)
        rendered_text = html_to_text(rendered)
        if len(rendered_text) > len(text):
            markup, text, method = rendered, rendered_text, "chrome"
    posting = jsonld_posting(markup)
    described = html_to_text(html.unescape(str(posting.get("description", ""))))
    if len(described) > len(text):
        text, method = described, method + "+jsonld"
    result.update(
        method=method, text=text,
        http=(result["http"] + "; " if result["http"] else "") + str(status or "no response"),
        title=str(posting.get("title") or page_title(markup)),
        posted=_date(posting.get("datePosted")), closes=_date(posting.get("validThrough")),
        status=classify(text) if text else "error")
    return result


def write_result(result: dict, out_dir: Path, index: int) -> Path:
    host = urllib.parse.urlsplit(result["url"]).netloc.lower().removeprefix("www.")
    path = out_dir / "{:02d}-{}.txt".format(index, re.sub(r"[^a-z0-9.-]", "-", host))
    header = [
        "url: " + result["url"],
        "fetched: " + datetime.date.today().isoformat(),
        "method: " + result["method"],
        "status: " + result["status"],
        "http: " + result["http"],
        "characters: {}".format(len(result["text"])),
        "title: " + result["title"],
    ]
    for key in ("location", "posted", "closes"):
        if result[key]:
            header.append("{}: {}".format(key, result[key]))
    path.write_text("\n".join(header) + "\n----\n" + result["text"] + "\n",
                    encoding="utf-8", newline="\n")
    return path


# ------------------------------------------------------------------ board

def normalise_url(url: str) -> str:
    parts = urllib.parse.urlsplit(url.strip().strip('"'))
    return parts.netloc.lower().removeprefix("www.") + parts.path.rstrip("/")


def urls_on_disk(root: Path = ROOT) -> dict:
    """Map normalised url to slug for every posting in jobs/ and archive/."""
    known = {}
    for where in ("jobs", "archive"):
        tree = root / "data" / where
        if not tree.is_dir():
            continue
        for posting in tree.glob("*/posting.md"):
            head = posting.read_text(encoding="utf-8", errors="replace")[:1500]
            match = re.search(r"^url:\s*(\S+)", head, re.M)
            if match:
                known[normalise_url(match.group(1))] = posting.parent.name
    return known


def country_of(country_hint: str, location: str) -> str:
    """UK, FR, CH, other, or unknown, from a stated country and a location."""
    for hint in (country_hint, location):
        for token in re.split(r"[,;/()|-]", hint or ""):
            if token.strip().casefold() in COUNTRY_CODES:
                return COUNTRY_CODES[token.strip().casefold()]
    return "other" if (country_hint or "").strip() else "unknown"


def seniority_word(title: str) -> str:
    words = re.findall(r"[a-zà-ÿ]+", title.casefold())
    return next((w for w in SENIORITY_WORDS if w in words), "")


def family_of(title: str, families: list[tuple[str, list[str]]]) -> str:
    flat = " " + " ".join(re.findall(r"[a-z0-9à-ÿ+#]+", title.casefold())) + " "
    for name, keywords in families:
        if any(" " + k + " " in flat or (len(k) > 4 and k in flat) for k in keywords):
            return name
    return "none"


def board_rows(url: str):
    """Return (ats, [row]) for a board URL, or (None, reason)."""
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.")
    segments = [s for s in parts.path.split("/") if s]
    if not segments:
        return None, "no board name in the URL"
    if host in ("jobs.ashbyhq.com", "api.ashbyhq.com"):
        api = "https://api.ashbyhq.com/posting-api/job-board/{}".format(segments[-1])
        status, data = get_json(api)
        if data is None:
            return None, "{} from {}".format(status, api)
        rows = []
        for job in data.get("jobs", []):
            if job.get("isListed") is False:
                continue
            address = (job.get("address") or {}).get("postalAddress") or {}
            rows.append(dict(url=job.get("jobUrl", ""), title=job.get("title", ""),
                             location=job.get("location", ""),
                             country=country_of(address.get("addressCountry", ""),
                                                job.get("location", "")),
                             posted=_date(job.get("publishedAt"))))
        return "ashby", rows
    if host.endswith("greenhouse.io"):
        api = "https://boards-api.greenhouse.io/v1/boards/{}/jobs".format(segments[0])
        status, data = get_json(api)
        if data is None:
            return None, "{} from {}".format(status, api)
        return "greenhouse", [
            dict(url=job.get("absolute_url", ""), title=job.get("title", ""),
                 location=(job.get("location") or {}).get("name", ""),
                 country=country_of("", (job.get("location") or {}).get("name", "")),
                 posted=_date(job.get("first_published") or job.get("updated_at")))
            for job in data.get("jobs", [])]
    if host in ("jobs.lever.co", "jobs.eu.lever.co"):
        api_host = "api.eu.lever.co" if ".eu." in host else "api.lever.co"
        api = "https://{}/v0/postings/{}?mode=json".format(api_host, segments[0])
        status, data = get_json(api)
        if not isinstance(data, list):
            return None, "{} from {}".format(status, api)
        return "lever", [
            dict(url=job.get("hostedUrl", ""), title=job.get("text", ""),
                 location=(job.get("categories") or {}).get("location", ""),
                 country=country_of(job.get("country", ""),
                                    (job.get("categories") or {}).get("location", "")),
                 posted=_date(job.get("createdAt")))
            for job in data]
    return None, "no public board API known for {}".format(host)


def list_board(url, company, locations, families, known):
    """Return (text report, ok)."""
    ats, rows = board_rows(url)
    if ats is None:
        return "error: " + rows, False
    buckets = {"new": [], "location": [], "seniority": [], "known": []}
    for row in rows:
        line = "{} | {} | {} | {} | {} | {} | company | page | family={}".format(
            row["url"], company, row["title"], row["location"] or "unknown",
            row["country"], row["posted"] or "unknown",
            family_of(row["title"], families))
        slug = known.get(normalise_url(row["url"]))
        word = seniority_word(row["title"])
        if slug:
            buckets["known"].append(slug)
        elif locations and row["country"] not in ("unknown",) + tuple(locations):
            buckets["location"].append(line)
        elif word:
            buckets["seniority"].append(line + " | excluded={}".format(word))
        else:
            buckets["new"].append(line)
    out = ["CANDIDATES ({})".format(len(buckets["new"]))] + buckets["new"]
    out += ["", "EXCLUDED BY TITLE SENIORITY ({})".format(len(buckets["seniority"]))]
    out += buckets["seniority"]
    out += ["", "OUT OF LOCATION ({}), not listed".format(len(buckets["location"]))]
    out += ["", "ALREADY ON DISK ({}), not listed".format(len(buckets["known"]))]
    out += ["", "run record",
            "target: " + url, "target_kind: ats_board", "lane_kind: script",
            "postings examined: {}".format(len(rows)),
            "candidates returned: {}".format(len(buckets["new"])),
            "filters applied by hand: location by country, seniority by title word",
            "pagination: exhausted", "dates available: yes",
            "duplicates dropped: {}".format(len(buckets["known"])),
            "dropped on exclusions: {} location, {} seniority".format(
                len(buckets["location"]), len(buckets["seniority"])),
            "fetches used: 1 ({} API)".format(ats)]
    return "\n".join(out), True


# ------------------------------------------------------------------ main

def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("urls", nargs="*")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--board")
    parser.add_argument("--company", default="unknown")
    parser.add_argument("--locations", default="")
    parser.add_argument("--family", action="append", default=[])
    parser.add_argument("--no-chrome", action="store_true")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.board:
        families = []
        for spec in args.family:
            name, _, words = spec.partition("=")
            families.append((name.strip(), [w.strip().casefold() for w in words.split(",") if w.strip()]))
        locations = [c.strip().upper() for c in args.locations.split(",") if c.strip()]
        report, ok = list_board(args.board, args.company, locations, families, urls_on_disk())
        print(report)
        return 0 if ok else 2
    if not args.urls or not args.out:
        print(__doc__.strip())
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    cache: dict = {}
    worst = 0
    for index, url in enumerate(args.urls, 1):
        result = fetch(url, use_chrome=not args.no_chrome, cache=cache)
        path = write_result(result, args.out, index)
        print("{} | {} | method={} status={} http={} chars={}".format(
            url, path.as_posix(), result["method"], result["status"],
            result["http"], len(result["text"])))
        if result["status"] != "ok":
            worst = 1
    return worst


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())
