"""Project the job folders into 'data/Applications Tracker.xlsx'.

The folders under data/jobs/ are the source of truth. This script
regenerates the Applications sheet from their frontmatter, so the two can never
drift. It never deletes rows and never loads with data_only=True, both of which
would destroy the Dashboard formulas, the dropdowns, or the conditional
formatting.

It also keeps jobs/ to the postings still being worked towards an application.
A write-mode sync moves every folder at stage dropped, closed or submitted
whole into data/archive/. Submitted folders keep their row and are
read from archive/ from then on; dropped and closed ones leave the sheet.
--check moves nothing and lists what it would move.

Column ownership:
  A-G, J-L  folder-owned, overwritten on every sync
  H, I, M   tracker-owned (Contact, Next Action, Notes), preserved verbatim
  N, O      the job slug (join key) and stage, hidden. The Dashboard counts
            stage from O, and counts applications from F, never from A.

Two tiers of validation:
  problems  block the sync. Bad vocabulary, impossible stage pairings, a stub
            that reached screened. Fix the frontmatter, then re-run.
  warnings  printed, never block. A submission with no follow-up date, a
            submission with no CV PDF and no Sent: line in applied.md, a
            screened folder with no score, a closing date that has passed or
            is within seven days, a follow-up date that has passed with no
            reply. They are the things somebody should look at this week.

The --check diff is keyed by slug, not by row: a folder whose fields changed
is reported once, by name, and a re-sort of the sheet is reported as one line
counting the rows that moved. Row-by-row output turned one closed posting into
a 735-line report.

Usage, from the project root:
    python shared/tools/sync_tracker.py --check   report drift only
    python shared/tools/sync_tracker.py           write the projection
    python shared/tools/sync_tracker.py --seed     one-time: pull Type,
        Salary Range and Priority out of the existing tracker and into the
        folders, so the folders become complete enough to be the source.
"""

import copy as _copy
import datetime as dt
import re
import sys
from pathlib import Path

import openpyxl

# This file lives at <root>/shared/tools/, so the project root is two levels
# up. Getting this wrong makes JOBS point at a directory that does not exist and
# the script dies before it validates anything, which leaves every frontmatter
# rule in the capture contract silently unenforced.
ROOT = Path(__file__).resolve().parents[2]
JOBS = ROOT / "data" / "jobs"
ARCHIVE = ROOT / "data" / "archive"
COMPANIES = ROOT / "data" / "companies"
TRACKER = ROOT / "data" / "Applications Tracker.xlsx"
CONTEXT = ROOT / "data" / "context"

# The data/context files ship as templates whose first lines carry this
# marker. While one does, the pipeline has nothing true to screen or write
# from, so --check says so every time (see "First run" in CLAUDE.md).
TEMPLATE_MARKER = "> TEMPLATE:"
CONTEXT_FILES = ("profile.md", "preferences.md", "application-data.md",
                 "resume/resume.md")


def template_warnings(context=None):
    """One warning per data/context file that is still an unfilled template."""
    context = CONTEXT if context is None else Path(context)
    warnings = []
    for name in CONTEXT_FILES:
        path = context / name
        if not path.exists():
            warnings.append("data/context/{}: missing. Copy it from the template "
                            "and fill it in".format(name))
            continue
        head = path.read_text(encoding="utf-8").splitlines()[:5]
        if any(line.startswith(TEMPLATE_MARKER) for line in head):
            warnings.append("data/context/{}: still a template. Fill it in and "
                            "delete the {!r} line".format(name, TEMPLATE_MARKER))
    return warnings


def has_cv_pdf(folder):
    """True when the folder holds a rendered CV, named <Name>-CV.pdf."""
    return any(Path(folder).glob("*-CV.pdf"))

# jobs/ holds only postings still being worked towards an application. A folder
# that reaches one of these stages has left that pipeline, and the write-mode
# sync moves it whole into archive/. Doing it here rather than in each skill is
# what makes it automatic: every stage transition already ends in a sync.
ARCHIVE_STAGES = ("dropped", "closed", "submitted")
# Archived folders that keep their tracker row. A submitted application is out
# of the working pipeline but is still being followed up, so it stays on the
# sheet and is read from archive/. Archived dropped and closed folders do not.
TRACKED_IN_ARCHIVE = ("submitted",)

HEADER_ROW = 2
FIRST_ROW = 3
MAX_ROW = 200  # the dropdowns and conditional formats are defined to row 200

COL = dict(company=1, role=2, location=3, type=4, applied_on=5, status=6,
           source=7, contact=8, next_action=9, next_date=10, salary=11,
           priority=12, notes=13, slug=14, stage=15)

# The Applications sheet holds the whole pipeline, not only submitted jobs, so
# any Dashboard metric that means "applications" must count column F (Status),
# which is blank until a job is actually submitted. Counting column A would
# count leads as applications. These are rewritten on every sync so they cannot
# silently rot back.
DASHBOARD_FORMULAS = {
    "B4": "Applications Sent",
    "C4": '=COUNTA(Applications!F3:F200)',
    "C9": ('=IFERROR(TEXT((COUNTIF(Applications!F3:F200,"Phone Screen")'
           '+COUNTIF(Applications!F3:F200,"Interview")'
           '+COUNTIF(Applications!F3:F200,"Take-Home")'
           '+COUNTIF(Applications!F3:F200,"Final Round")'
           '+COUNTIF(Applications!F3:F200,"Offer"))'
           '/COUNTA(Applications!F3:F200),"0%"),"-")'),
    "B11": "Pipeline (not yet sent)",
    "B12": "Leads",
    "C12": '=COUNTIF(Applications!O3:O200,"lead")',
    "B13": "Screened",
    "C13": '=COUNTIF(Applications!O3:O200,"screened")',
    "B14": "Tailored, not sent",
    "C14": '=COUNTIF(Applications!O3:O200,"tailored")',
    "B15": "Dropped or closed",
    "C15": ('=COUNTIF(Applications!O3:O200,"dropped")'
            '+COUNTIF(Applications!O3:O200,"closed")'),
}

FOLDER_OWNED = ["company", "role", "location", "type", "applied_on", "status",
                "source", "next_date", "salary", "priority"]
TRACKER_OWNED = ["contact", "next_action", "notes"]

# Ordering: what needs attention first.
STAGE_RANK = {"submitted": 0, "tailored": 1, "screened": 2, "lead": 3,
              "dropped": 4, "closed": 5}

# Display labels for the Source column, and also the apply_method vocabulary:
# VALID_APPLY_METHOD is derived from these keys. A new apply_method must be
# added here, or the validator rejects folders that follow the contract.
SOURCE_LABEL = {
    "greenhouse": "Greenhouse", "lever": "Lever", "workday": "Workday",
    "smartrecruiters": "SmartRecruiters", "teamtailor": "Teamtailor",
    "recruitee": "Recruitee", "ashby": "Ashby",
    "personio": "Personio", "workable": "Workable", "ukg": "UKG",
    "brassring": "BrassRing", "gestmax": "Gestmax",
    "successfactors": "SuccessFactors", "email": "Direct email",
    "other": "Company site", "unknown": "Unknown",
}

VALID_STAGE = set(STAGE_RANK)
VALID_STATUS = {"", "Applied", "Phone Screen", "Interview", "Take-Home",
                "Final Round", "Offer", "Rejected", "Withdrawn", "Ghosted"}
VALID_TYPE = {"", "Full-time", "Contract", "Part-time", "Internship", "Freelance"}
VALID_PRIORITY = {"", "High", "Medium", "Low"}
# posting-checker is allowed to answer "unknown". A login wall or a bot check is
# not evidence that a posting closed, and forcing a yes/no there produces silent
# false closures that drop live jobs out of the pipeline.
VALID_OPEN = {"", "yes", "no", "unknown"}
VALID_MARKET = {"", "FR", "EN"}
# apply_method decides which application route a job takes downstream, so
# "unknown" is a real value: the apply control existed and could not be
# identified. "other" means the employer's own form, identified as such. Blank
# is tolerated only because folders predating that distinction still carry it.
VALID_APPLY_METHOD = set(SOURCE_LABEL) | {""}
# UK rather than GB, matching the rest of the project. A country is a code, not
# a city, a region, or the word "other".
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
# company_key names the employer's context folder, data/companies/<key>/, and
# is the company part of the slug: lowercase ASCII words joined by hyphens.
COMPANY_KEY_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# A company file holds employer context, never job state. These are the only
# frontmatter keys it may carry, and any of the job-state keys anywhere in it
# would make it a second place recording where a posting stands.
COMPANY_FILE_KEYS = {"company_key", "names", "market"}
COMPANY_FILE_FORBIDDEN = re.compile(
    r"^\s*[-*]?\s*(stage|status|score|applied_on|next_date|open)\s*:", re.M)

# A stub is a posting.md whose body was never read: the capture contract puts
# this marker on the first line of the body. The screener may score one but
# must leave it at lead, and nothing downstream may tailor from it.
STUB_MARKER = "CAPTURE INCOMPLETE"
# Days ahead at which a stated closing date becomes a warning.
DEADLINE_HORIZON_DAYS = 7

SCORED_STAGES = ("screened", "tailored", "submitted")


# ---------------------------------------------------------------- frontmatter

def read_frontmatter(path):
    """Return (fields, raw_frontmatter_text, body). Flat key: value only."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("{} has no frontmatter, run backfill first".format(path))
    end = text.index("\n---", 4)
    raw = text[4:end]
    body = text[end + len("\n---\n"):]
    fields = {}
    for line in raw.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1].replace('\\"', '"')
        fields[key.strip()] = value
    return fields, raw, body


def write_frontmatter(path, fields, raw, body):
    """Rewrite the frontmatter in place, keeping key order and blank lines."""
    seen = set()
    out = []
    for line in raw.split("\n"):
        key = line.partition(":")[0].strip()
        if key and not line.lstrip().startswith("#") and key in fields:
            seen.add(key)
            out.append("{}: {}".format(key, quote(fields[key])).rstrip())
        else:
            out.append(line)
    for key, value in fields.items():
        if key not in seen:
            out.append("{}: {}".format(key, quote(value)).rstrip())
    # newline="\n": without it Python on Windows writes CRLF, and every folder
    # this script touches comes back with mixed line endings.
    path.write_text("---\n" + "\n".join(out) + "\n---\n" + body, encoding="utf-8",
                    newline="\n")


def quote(value):
    value = "" if value is None else str(value)
    if value == "":
        return ""
    if value[0] in "&*!|>%@`{[\"'" or ": " in value or value.endswith(":"):
        return '"' + value.replace('"', '\\"') + '"'
    return value


def is_stub(body):
    return STUB_MARKER in body[:600]


def load_jobs():
    """Every folder in jobs/, plus the archived folders that keep a row.

    Returns (jobs, collisions). A collision is a slug present in both jobs/
    and archive/, which breaks the one-place rule and blocks the sync.
    """
    jobs = {}
    folders = JOBS.iterdir() if JOBS.is_dir() else ()
    for folder in sorted(p for p in folders if p.is_dir()):
        posting = folder / "posting.md"
        if not posting.exists():
            print("WARN: {} has no posting.md, skipping".format(folder.name))
            continue
        fields, raw, body = read_frontmatter(posting)
        jobs[folder.name] = dict(fields=fields, raw=raw, body=body, path=posting,
                                 archived=False)
    collisions = []
    if ARCHIVE.is_dir():
        for folder in sorted(p for p in ARCHIVE.iterdir() if p.is_dir()):
            if folder.name in jobs:
                collisions.append(folder.name)
                continue
            posting = folder / "posting.md"
            if not posting.exists():
                continue
            fields, raw, body = read_frontmatter(posting)
            if fields.get("stage") not in TRACKED_IN_ARCHIVE:
                continue
            jobs[folder.name] = dict(fields=fields, raw=raw, body=body,
                                     path=posting, archived=True)
    return jobs, collisions


def pending_archive(jobs):
    """Slugs still in jobs/ whose stage means they belong in archive/."""
    return [slug for slug, job in jobs.items()
            if not job["archived"] and job["fields"].get("stage") in ARCHIVE_STAGES]


def archive_folders(slugs, jobs):
    """Move each folder whole from jobs/ to archive/. Returns the slugs moved.

    A move that fails (a file held open by a cloud-sync client, a viewer or a render)
    leaves the folder where it was, and the next sync tries again.
    """
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    moved = []
    for slug in slugs:
        src, dst = JOBS / slug, ARCHIVE / slug
        try:
            src.rename(dst)
        except OSError as e:
            print("WARN: could not archive {} ({}); left in jobs/, the next sync "
                  "retries".format(slug, e))
            continue
        jobs[slug]["path"] = dst / "posting.md"
        jobs[slug]["archived"] = True
        moved.append(slug)
    return moved


# ---------------------------------------------------------------- dates

MONTHS = {
    # English
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
    # French, accents stripped
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12,
}


def _strip_accents(s):
    return (s.replace("\u00e9", "e").replace("\u00e8", "e").replace("\u00fb", "u")
             .replace("\u00e0", "a").replace("\u00ea", "e"))


def parse_loose_date(text):
    """Best effort on the free-text dates a posting states. None if unsure.

    Handles 2026-08-31, 31/08/2026, 31.08.2026, 31 August 2026, 31 Aug 2026,
    August 31, 2026, and the French month names. Anything else is None rather
    than a guess: a wrong deadline warning is worse than none.
    """
    if not text:
        return None
    s = _strip_accents(text.strip().lower())
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return _mkdate(m.group(1), m.group(2), m.group(3))
    m = re.search(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b", s)
    if m:
        return _mkdate(m.group(3), m.group(2), m.group(1))
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)\.?,?\s+(\d{4})\b", s)
    if m and m.group(2) in MONTHS:
        return _mkdate(m.group(3), MONTHS[m.group(2)], m.group(1))
    m = re.search(r"\b([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", s)
    if m and m.group(1) in MONTHS:
        return _mkdate(m.group(3), MONTHS[m.group(1)], m.group(2))
    return None


def _mkdate(y, m, d):
    try:
        return dt.date(int(y), int(m), int(d))
    except ValueError:
        return None


def stated_closing_date(body):
    """The `Closes:` line the capture contract asks for, parsed, or None."""
    m = re.search(r"^Closes:\s*(.+)$", body, re.M)
    if not m:
        return None
    value = m.group(1).strip()
    if "not stated" in value.lower():
        return None
    return parse_loose_date(value)


# ---------------------------------------------------------------- validation

def validate(jobs, today=None):
    """Return (problems, warnings). Problems block the sync; warnings do not."""
    today = today or dt.date.today()
    problems = []
    warnings = []
    for slug, job in jobs.items():
        f = job["fields"]
        stage = f.get("stage", "")
        if stage not in VALID_STAGE:
            problems.append("{}: bad stage {!r}".format(slug, stage))
        if f.get("status", "") not in VALID_STATUS:
            problems.append("{}: bad status {!r}".format(slug, f.get("status")))
        if f.get("type", "") not in VALID_TYPE:
            problems.append("{}: bad type {!r}".format(slug, f.get("type")))
        if f.get("priority", "") not in VALID_PRIORITY:
            problems.append("{}: bad priority {!r}".format(slug, f.get("priority")))
        if f.get("open", "") not in VALID_OPEN:
            problems.append("{}: bad open {!r}".format(slug, f.get("open")))
        if f.get("market", "") not in VALID_MARKET:
            problems.append("{}: bad market {!r}".format(slug, f.get("market")))
        if f.get("apply_method", "") not in VALID_APPLY_METHOD:
            problems.append("{}: bad apply_method {!r}".format(
                slug, f.get("apply_method")))
        key = f.get("company_key", "")
        if key and not COMPANY_KEY_RE.match(key):
            problems.append("{}: company_key {!r} is not lowercase-hyphenated "
                            "ASCII".format(slug, key))
        country = f.get("country", "")
        if country and not COUNTRY_RE.match(country):
            problems.append("{}: country {!r} is not a two-letter code".format(
                slug, country))
        if f.get("open") == "no" and stage not in ("closed", "submitted"):
            problems.append("{}: open is no but stage is {!r}".format(slug, stage))
        if stage == "submitted" and not f.get("status"):
            problems.append("{}: stage submitted but no status".format(slug))
        if f.get("status") and stage != "submitted":
            problems.append("{}: has status but stage is {!r}".format(slug, stage))
        # A submitted job without a send date is the shape a folder takes when
        # something inferred the submission instead of the user confirming it.
        # The tracker would show Status "Applied" against a blank Date Applied,
        # and the Dashboard would count it as an application sent.
        applied = f.get("applied_on", "")
        if stage == "submitted" and not applied:
            problems.append("{}: stage submitted but no applied_on".format(slug))
        if applied and stage != "submitted":
            problems.append("{}: has applied_on but stage is {!r}".format(
                slug, stage))
        # as_date returns None on anything it cannot parse, and project() would
        # write that blank into the cell without a word.
        for key in ("applied_on", "next_date"):
            value = f.get(key, "")
            if value and as_date(value) is None:
                problems.append("{}: {} {!r} is not a yyyy-mm-dd date".format(
                    slug, key, value))
        score = f.get("score", "")
        if score and not score.isdigit():
            problems.append("{}: score {!r} is not a number".format(slug, score))

        # A stub is a body nobody read. The screener may score it but leaves it
        # at lead; anything past that was tailored, or is about to be tailored,
        # against a title and a company name.
        stub = is_stub(job["body"])
        if stub and stage in SCORED_STAGES:
            problems.append("{}: body is a CAPTURE INCOMPLETE stub but stage is "
                            "{!r}; only lead or dropped is allowed. Recapture it "
                            "through apply Step 2b, or set stage: lead".format(
                                slug, stage))

        # ---- warnings, the things to look at this week
        # A warning, not a problem: a capture written by hand, or by an older
        # version of the pipeline that predates the field, must still sync.
        if not f.get("company_key"):
            warnings.append("{}: no company_key, so its company context and "
                            "siblings cannot be found. Add it after company:"
                            .format(slug))
        if stage in SCORED_STAGES and not score:
            warnings.append("{}: stage {} with a blank score. It was never "
                            "screened on the rubric".format(slug, stage))
        if stage == "submitted" and not f.get("next_date"):
            warnings.append("{}: submitted with no next_date, so nothing will "
                            "ever chase it. Set the follow-up date".format(slug))
        # A submission with no CV PDF did not go through a package this
        # pipeline prepared: the user applied by another route, or the stage was
        # inferred. A warning, not a problem, because an outside submission they
        # confirmed is real; its applied.md must then carry a Sent: line saying
        # what went out (submit-application, "Record an outside submission").
        path = job.get("path")
        if stage == "submitted" and path is not None:
            folder = Path(path).parent
            applied_md = folder / "applied.md"
            sent = (applied_md.exists() and re.search(
                r"(?m)^Sent:", applied_md.read_text(encoding="utf-8")))
            if not has_cv_pdf(folder) and not sent:
                warnings.append("{}: submitted with no <Name>-CV.pdf and "
                                "no Sent: line in applied.md, so nothing records "
                                "what was sent. Record it (submit-application, "
                                "outside submission)".format(slug))
        if stub and f.get("last_checked"):
            warnings.append("{}: stub carries last_checked {}, but nobody read "
                            "the page. Clear it".format(
                                slug, f.get("last_checked")))
        nd = as_date(f.get("next_date", ""))
        if (stage == "submitted" and nd and nd.date() < today
                and f.get("status") == "Applied"):
            warnings.append("{}: follow-up date {} has passed with status still "
                            "Applied. Possibly ghosted; run follow-up".format(
                                slug, f.get("next_date")))
        if stage in ("lead", "screened", "tailored"):
            closes = stated_closing_date(job["body"])
            if closes is not None:
                days = (closes - today).days
                if days < 0:
                    warnings.append("{}: stated closing date {} has passed "
                                    "({} days ago). Run posting-checker".format(
                                        slug, closes.isoformat(), -days))
                elif days <= DEADLINE_HORIZON_DAYS:
                    warnings.append("{}: closes {} , in {} day(s)".format(
                        slug, closes.isoformat(), days))
    return problems, warnings


def validate_companies(root=None):
    """Problems in data/companies/<key>/company.md. Each must name its own
    folder, carry only the context keys, and record no job state."""
    root = root or COMPANIES
    problems = []
    if not root.is_dir():
        return problems
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        path = folder / "company.md"
        label = "companies/{}".format(folder.name)
        if not path.exists():
            problems.append("{}: folder has no company.md".format(label))
            continue
        try:
            fields, _, body = read_frontmatter(path)
        except ValueError:
            problems.append("{}: company.md has no frontmatter".format(label))
            continue
        if fields.get("company_key") != folder.name:
            problems.append("{}: company_key {!r} does not match the folder "
                            "name".format(label, fields.get("company_key")))
        extra = sorted(set(fields) - COMPANY_FILE_KEYS)
        if extra:
            problems.append("{}: frontmatter key(s) {} not allowed; a company "
                            "file holds context only".format(label, ", ".join(extra)))
        m = COMPANY_FILE_FORBIDDEN.search(body)
        if m:
            problems.append("{}: body records {!r}, which is job state. It "
                            "belongs in the posting folder; company_index.py "
                            "lists it".format(label, m.group(1)))
    return problems


# ------------------------------------------------------------------ ordering

def sort_key(item):
    slug, job = item
    f = job["fields"]
    score = int(f["score"]) if f.get("score", "").isdigit() else -1
    return (STAGE_RANK.get(f.get("stage", "lead"), 9), -score,
            f.get("captured", ""), slug)


def as_date(value):
    if not value:
        return None
    try:
        return dt.datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None


def project(slug, job):
    f = job["fields"]
    # Blank cells must be None, not "". COUNTA counts an empty string as a
    # value, which would silently inflate the Dashboard counts.
    blank = lambda v: v or None
    return {
        "company": blank(f.get("company", "")),
        "role": blank(f.get("role", "")),
        "location": blank(f.get("location", "")),
        "type": blank(f.get("type", "")),
        "applied_on": as_date(f.get("applied_on", "")),
        "status": blank(f.get("status", "")),
        "source": SOURCE_LABEL.get(f.get("apply_method", ""), "Company site"),
        "next_date": as_date(f.get("next_date", "")),
        "salary": blank(f.get("salary", "")),
        "priority": blank(f.get("priority", "")),
        "slug": slug,
        "stage": f.get("stage", ""),
    }


# ---------------------------------------------------------------- tracker I/O

def read_existing(ws):
    """Existing rows keyed by slug, in sheet order, so tracker-owned columns
    survive a rewrite and so the diff can be keyed by slug."""
    kept, unkeyed, order = {}, [], []
    for r in range(FIRST_ROW, ws.max_row + 1):
        if not any(ws.cell(r, c).value for c in range(1, COL["stage"] + 1)):
            continue
        slug = ws.cell(r, COL["slug"]).value
        row = {k: ws.cell(r, COL[k]).value
               for k in FOLDER_OWNED + TRACKER_OWNED + ["stage"]}
        if slug:
            kept[slug] = row
            order.append(slug)
        else:
            unkeyed.append(row)
    return kept, unkeyed, order


def match_unkeyed(unkeyed, jobs):
    """First sync only: attach legacy rows to a slug via Notes, url, or company."""
    matched = {}
    leftover = []
    for row in unkeyed:
        notes = row.get("notes") or ""
        slug = None
        # Notes typed before 2026-10-03 cite the folder as .proficiently/jobs/<slug>.
        m = re.search(r"(?:Folder:\s*|(?:\.proficiently|data)/jobs/)([a-z0-9-]+)", notes)
        if m and m.group(1) in jobs:
            slug = m.group(1)
        if slug is None:
            for cand, job in jobs.items():
                url = job["fields"].get("url", "")
                if url and url in notes:
                    slug = cand
                    break
        if slug is None:
            for cand, job in jobs.items():
                if (job["fields"].get("company") == row.get("company")
                        and job["fields"].get("role") == row.get("role")):
                    slug = cand
                    break
        if slug and slug not in matched:
            matched[slug] = row
        else:
            leftover.append(row)
    return matched, leftover


def _same(a, b):
    """Cell equality that treats a datetime cell and a datetime value alike."""
    if isinstance(a, dt.datetime) and isinstance(b, dt.datetime):
        return a.date() == b.date()
    return a == b


def sync(check_only=False):
    jobs, collisions = load_jobs()
    problems, warnings = validate(jobs)
    warnings = template_warnings() + warnings
    problems += validate_companies()
    for slug in collisions:
        problems.append("{}: folder exists in both jobs/ and archive/. Keep one "
                        "and delete or merge the other by hand".format(slug))
    if warnings:
        print("Warnings ({}), nothing blocked:".format(len(warnings)))
        for w in warnings:
            print("   ", w)
        print()
    if problems:
        print("Frontmatter problems, nothing written:")
        for p in problems:
            print("   ", p)
        return 1

    # ---- archive the folders that have left the pipeline. --check only says
    # what it would move, and projects the sheet as if it had.
    pending = pending_archive(jobs)
    archived = pending if check_only else archive_folders(pending, jobs)
    archive_lines = []
    for slug in archived:
        stage = jobs[slug]["fields"].get("stage")
        kept_row = stage in TRACKED_IN_ARCHIVE
        archive_lines.append("{}: {} to archive/ (stage {}, {})".format(
            slug, "would move" if check_only else "moved", stage,
            "tracker row kept" if kept_row else "tracker row removed"))
        if not kept_row:
            del jobs[slug]

    wb = openpyxl.load_workbook(TRACKER)  # data_only=False: keeps the formulas
    ws = wb["Applications"]

    kept, unkeyed, old_order = read_existing(ws)
    if unkeyed:
        matched, leftover = match_unkeyed(unkeyed, jobs)
        for slug, row in matched.items():
            kept.setdefault(slug, row)
        for row in leftover:
            print("UNMATCHED legacy row, its Contact/Next Action/Notes will be "
                  "dropped: {} / {}".format(row.get("company"), row.get("role")))

    ordered = sorted(jobs.items(), key=sort_key)
    if FIRST_ROW + len(ordered) - 1 > MAX_ROW:
        print("Too many jobs for the styled range (max {})".format(MAX_ROW - FIRST_ROW + 1))
        return 1

    # ---- the diff, keyed by slug
    diffs = []
    new_order = [slug for slug, _ in ordered]
    for slug, job in ordered:
        values = project(slug, job)
        old = kept.get(slug)
        if old is None:
            diffs.append("{}: new row ({} / {}, stage {})".format(
                slug, values["company"], values["role"], values["stage"]))
            continue
        changed = []
        for key in FOLDER_OWNED + ["stage"]:
            if not _same(old.get(key), values[key]):
                changed.append("{} {!r} -> {!r}".format(
                    key, _show(old.get(key)), _show(values[key])))
        if changed:
            diffs.append("{}: {}".format(slug, "; ".join(changed)))
    diffs = archive_lines + diffs
    for slug in old_order:
        if slug not in jobs and slug not in archived:
            diffs.append("{}: row removed (no folder on disk)".format(slug))
    moved = sum(1 for i, slug in enumerate(new_order)
                if i < len(old_order) and old_order[i] != slug)
    if moved and not any(":" in d and "new row" in d for d in diffs):
        diffs.append("{} row(s) change position (re-sort only)".format(moved))
    elif moved:
        diffs.append("{} row(s) change position".format(moved))

    dashboard_changes = []
    db = wb["Dashboard"]
    for coord, value in DASHBOARD_FORMULAS.items():
        if db[coord].value != value:
            dashboard_changes.append("Dashboard {}: {!r} -> {!r}".format(
                coord, db[coord].value, value))

    if check_only:
        if diffs or dashboard_changes:
            print("Tracker is out of sync with the folders, {} difference(s):".format(
                len(diffs) + len(dashboard_changes)))
            for d in diffs + dashboard_changes:
                print("   ", d)
            return 1
        print("Tracker matches the folders. {} job(s).".format(len(ordered)))
        return 0

    # ---- the write
    cells_changed = 0
    last_written = FIRST_ROW - 1
    for i, (slug, job) in enumerate(ordered):
        r = FIRST_ROW + i
        last_written = r
        values = project(slug, job)
        preserved = kept.get(slug, {})
        for key in FOLDER_OWNED + ["slug", "stage"]:
            cell = ws.cell(r, COL[key])
            new = values[key]
            if not _same(cell.value, new):
                cells_changed += 1
                cell.value = new
                if key in ("applied_on", "next_date") and new is not None:
                    cell.number_format = "yyyy-mm-dd"
        for key in TRACKER_OWNED:
            cell = ws.cell(r, COL[key])
            new = preserved.get(key)
            if cell.value != new:
                cells_changed += 1
                cell.value = new

    for r in range(last_written + 1, ws.max_row + 1):
        for c in range(1, COL["stage"] + 1):
            cell = ws.cell(r, c)
            if cell.value is not None:
                cells_changed += 1
                cell.value = None

    for coord, value in DASHBOARD_FORMULAS.items():
        cell = db[coord]
        if cell.value != value:
            cells_changed += 1
            cell.value = value
            if coord.startswith("B"):
                cell.font = _copy.copy(db["B4"].font)
                cell.alignment = _copy.copy(db["B4"].alignment)
            else:
                cell.font = _copy.copy(db["C4"].font)
                cell.alignment = _copy.copy(db["C4"].alignment)

    ws.column_dimensions["N"].hidden = True
    ws.column_dimensions["O"].hidden = True
    wb.save(TRACKER)
    for d in diffs + dashboard_changes:
        print("   ", d)
    print("Wrote {} job(s), {} folder(s) changed, {} cell(s) written.".format(
        len(ordered), len(diffs), cells_changed))
    return 0


def _show(v):
    if isinstance(v, dt.datetime):
        return v.date().isoformat()
    return v


# ------------------------------------------------------------------ one-time

def seed():
    """Pull Type, Salary Range and Priority from the tracker into the folders."""
    jobs, _ = load_jobs()
    wb = openpyxl.load_workbook(TRACKER)
    ws = wb["Applications"]

    from_tracker = {}
    for r in range(FIRST_ROW, ws.max_row + 1):
        row = {k: ws.cell(r, COL[k]).value for k in
               ("company", "role", "type", "salary", "priority", "notes")}
        if not row["company"]:
            continue
        notes = row["notes"] or ""
        slug = None
        # Notes typed before 2026-10-03 cite the folder as .proficiently/jobs/<slug>.
        m = re.search(r"(?:Folder:\s*|(?:\.proficiently|data)/jobs/)([a-z0-9-]+)", notes)
        if m and m.group(1) in jobs:
            slug = m.group(1)
        if slug is None:
            for cand, job in jobs.items():
                url = job["fields"].get("url", "")
                if url and url in notes:
                    slug = cand
                    break
        if slug:
            from_tracker[slug] = row
        else:
            print("seed: no folder matched tracker row {} ({})".format(r, row["company"]))

    for slug, job in sorted(jobs.items()):
        f = job["fields"]
        src = from_tracker.get(slug, {})
        role_and_body = (f.get("role", "") + " " + job["body"][:400]).lower()
        default_type = ("Internship"
                        if re.search(r"\bintern(ship)?\b|\btrainee\b", role_and_body)
                        else "Full-time")
        f.setdefault("type", "")
        f.setdefault("salary", "")
        f.setdefault("priority", "")
        f["type"] = src.get("type") or f["type"] or default_type
        f["salary"] = src.get("salary") or f["salary"] or ""
        f["priority"] = src.get("priority") or f["priority"] or ""
        write_frontmatter(job["path"], f, job["raw"], job["body"])
        print("seeded {}: type={} salary={!r} priority={}".format(
            slug, f["type"], f["salary"], f["priority"] or "-"))
    return 0


def main():
    if "--seed" in sys.argv:
        return seed()
    return sync(check_only="--check" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
