"""Two read-only reports generated from the job folders: the queue and the outcomes.

Both print to the terminal and write nothing. They are generated on demand,
like company_index.py, so that no list of jobs is ever stored outside the
folders.

    queue     what is waiting to be applied to, best first: every `tailored`
              and `screened` posting in data/jobs/, with its score, its age
              since capture, when its state was last checked, a stated closing
              date, and how many applications at the same employer are still
              unanswered. Also counts the unscored leads and the scored stubs.
              Read it before a sweep: a passing posting that waits closes.

    outcomes  what happened to the applications sent, from data/archive/:
              replies by score band, by delay between capture and
              application, by market, by route and by employer, and what
              became of every posting that passed the gate.

Usage, from the project root:
    python shared/tools/pipeline_report.py queue
    python shared/tools/pipeline_report.py outcomes
"""

from __future__ import annotations

import datetime as dt
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_tracker import (ROOT, is_stub, parse_loose_date, read_frontmatter,  # noqa: E402
                          stated_closing_date)

GATE = 70
STALE_DAYS = 14
POSITIVE = {"Phone Screen", "Interview", "Take-Home", "Final Round", "Offer"}
SILENT = {"Applied", "Ghosted"}


def load(root=ROOT):
    """Every posting with frontmatter, as dicts with slug, where, fields, body."""
    rows = []
    for where in ("jobs", "archive"):
        tree = root / "data" / where
        if not tree.is_dir():
            continue
        for folder in sorted(p for p in tree.iterdir() if p.is_dir()):
            posting = folder / "posting.md"
            if not posting.exists():
                continue
            try:
                fields, _, body = read_frontmatter(posting)
            except ValueError:
                continue
            rows.append(dict(slug=folder.name, where=where, f=fields, body=body))
    return rows


def _score(fields):
    try:
        return int(fields.get("score", ""))
    except ValueError:
        return None


def _days(later, earlier):
    if not later or not earlier:
        return None
    return (later - earlier).days


def _show(value, width):
    return ("-" if value is None else str(value)).rjust(width)


# ------------------------------------------------------------------ queue

def queue(rows, today=None):
    """Return the queue report as text."""
    today = today or dt.date.today()
    pending = Counter()
    for r in rows:
        f = r["f"]
        waiting_reply = f.get("stage") == "submitted" and f.get("status") == "Applied"
        if waiting_reply or f.get("stage") == "tailored":
            pending[f.get("company_key", "")] += 1

    waiting, unscored, stubs = [], 0, 0
    for r in rows:
        f = r["f"]
        if r["where"] != "jobs":
            continue
        stage, score = f.get("stage"), _score(f)
        if stage == "lead":
            if score is None:
                unscored += 1
            elif is_stub(r["body"]):
                stubs += 1
            continue
        if stage not in ("screened", "tailored"):
            continue
        captured = parse_loose_date(f.get("captured", ""))
        checked = parse_loose_date(f.get("last_checked", ""))
        closes = stated_closing_date(r["body"])
        flags = []
        checked_ago = _days(today, checked)
        if checked_ago is None or checked_ago > STALE_DAYS:
            flags.append("CHECK")
        if closes is not None:
            left = (closes - today).days
            flags.append("CLOSED?" if left < 0 else "CLOSES in {}d".format(left)
                         if left <= 14 else "")
        key = f.get("company_key", "")
        others = pending[key] - (1 if stage == "tailored" else 0)
        if others > 0:
            flags.append("{} pending at {}".format(others, key))
        waiting.append(dict(
            stage=stage, score=score, age=_days(today, captured),
            checked=checked_ago, open=f.get("open", ""), market=f.get("market", ""),
            priority=f.get("priority", ""), flags=", ".join(x for x in flags if x),
            slug=r["slug"]))

    waiting.sort(key=lambda w: (w["stage"] != "tailored", -(w["score"] or 0),
                                -(w["age"] or 0)))
    lines = ["Queue on {}: {} waiting ({} tailored, {} screened)".format(
        today.isoformat(), len(waiting),
        sum(w["stage"] == "tailored" for w in waiting),
        sum(w["stage"] == "screened" for w in waiting))]
    if waiting:
        ages = [w["age"] for w in waiting if w["age"] is not None]
        if ages:
            lines.append("Age since capture: median {} days, oldest {} days".format(
                int(statistics.median(ages)), max(ages)))
        lines.append("")
        lines.append("stage     score  age  checked  open     mkt  slug")
        for w in waiting:
            lines.append("{:9} {} {} {}  {:8} {:4} {}{}{}".format(
                w["stage"], _show(w["score"], 5), _show(w["age"], 4),
                _show(w["checked"], 7), w["open"] or "-", w["market"] or "-",
                w["slug"],
                "  [{}]".format(w["priority"]) if w["priority"] else "",
                "  <- " + w["flags"] if w["flags"] else ""))
        lines.append("")
        lines.append("age and checked are in days. CHECK: state not confirmed in the "
                     "last {} days, run posting-checker before preparing.".format(STALE_DAYS))
    lines.append("Not in the queue: {} unscored leads, {} scored stubs awaiting "
                 "recapture.".format(unscored, stubs))
    return "\n".join(lines)


# ------------------------------------------------------------------ outcomes

def _band(score):
    if score is None:
        return "unscored"
    if score < GATE:
        return "below 70"
    if score >= 85:
        return "85+"
    low = score // 5 * 5
    return "{}-{}".format(low, low + 4)


def _lag_band(days):
    if days is None:
        return "unknown"
    if days <= 3:
        return "0-3 days"
    if days <= 7:
        return "4-7 days"
    if days <= 14:
        return "8-14 days"
    return "15+ days"


def _table(title, groups, order=None):
    lines = [title, "  {:22} {:>4} {:>9} {:>9} {:>7} {:>6}".format(
        "", "sent", "positive", "rejected", "silent", "other")]
    keys = order or sorted(groups, key=lambda k: -len(groups[k]))
    for key in keys:
        statuses = groups.get(key)
        if not statuses:
            continue
        positive = sum(s in POSITIVE for s in statuses)
        rejected = sum(s == "Rejected" for s in statuses)
        silent = sum(s in SILENT for s in statuses)
        lines.append("  {:22} {:>4} {:>9} {:>9} {:>7} {:>6}".format(
            key[:22], len(statuses), positive, rejected, silent,
            len(statuses) - positive - rejected - silent))
    return lines


def outcomes(rows):
    """Return the outcomes report as text."""
    sent = [r for r in rows if r["f"].get("stage") == "submitted"]
    by_band, by_lag = defaultdict(list), defaultdict(list)
    by_market, by_route, by_company = defaultdict(list), defaultdict(list), defaultdict(list)
    lags = []
    for r in sent:
        f = r["f"]
        status = f.get("status", "")
        lag = _days(parse_loose_date(f.get("applied_on", "")),
                    parse_loose_date(f.get("captured", "")))
        if lag is not None:
            lags.append(lag)
        by_band[_band(_score(f))].append(status)
        by_lag[_lag_band(lag)].append(status)
        by_market[f.get("market", "") or "blank"].append(status)
        by_route[f.get("apply_method", "") or "blank"].append(status)
        by_company[f.get("company_key", "") or "blank"].append(status)

    lines = ["Applications sent: {}".format(len(sent))]
    counts = Counter(r["f"].get("status", "") or "blank" for r in sent)
    lines.append("  " + ", ".join("{} {}".format(n, s) for s, n in counts.most_common()))
    if lags:
        lines.append("  Capture to application: median {} days, longest {} days".format(
            int(statistics.median(lags)), max(lags)))
    lines.append("")
    lines += _table("By score", by_band, ["85+", "80-84", "75-79", "70-74", "below 70", "unscored"])
    lines.append("")
    lines += _table("By delay between capture and application", by_lag,
                    ["0-3 days", "4-7 days", "8-14 days", "15+ days", "unknown"])
    lines.append("")
    lines += _table("By market", by_market)
    lines.append("")
    lines += _table("By route (apply_method)", by_route)
    lines.append("")
    lines += _table("By employer, two or more sent",
                    {k: v for k, v in by_company.items() if len(v) >= 2})

    passing = [r for r in rows if (_score(r["f"]) or 0) >= GATE
               and not is_stub(r["body"])]
    fate = Counter()
    for r in passing:
        stage = r["f"].get("stage")
        fate["sent" if stage == "submitted" else
             "closed before any application" if stage == "closed" else
             "waiting" if stage in ("screened", "tailored") else
             "dropped after scoring" if stage == "dropped" else stage] += 1
    lines.append("")
    lines.append("Postings that scored {} or more on a real body: {}".format(GATE, len(passing)))
    for name, n in fate.most_common():
        lines.append("  {:30} {:>4}".format(name, n))
    lines.append("")
    lines.append("Small numbers: read a row of fewer than ten as an observation, "
                 "not a rate.")
    return "\n".join(lines)


def main(argv):
    if len(argv) != 2 or argv[1] not in ("queue", "outcomes"):
        print(__doc__.strip())
        return 2
    rows = load()
    print(queue(rows) if argv[1] == "queue" else outcomes(rows))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main(sys.argv))
