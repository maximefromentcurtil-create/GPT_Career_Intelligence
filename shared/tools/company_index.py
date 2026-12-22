"""List every posting at one employer, across data/jobs/ and data/archive/.

The company file, data/companies/<key>/company.md, holds employer context and
deliberately no job state, so that it never becomes a second place recording
where a posting stands. This is the other half: the list of a company's
postings is generated from the folders every time it is needed, never stored.

Read only. It writes nothing, and it reads every archived folder, not only the
submitted ones the tracker keeps.

By default only the postings that matter to a new application are listed:
the ones sent, tailored, screened or still leads. Dropped and closed ones are
counted on the Total line, since at a large employer they are most of the
output (a large employer: about a hundred lines nobody reads). --all lists them too.

Usage, from the project root:
    python shared/tools/company_index.py <company_key>
    python shared/tools/company_index.py <company_key> --all
    python shared/tools/company_index.py --list    keys with counts
"""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_tracker import ROOT, STAGE_RANK, read_frontmatter  # noqa: E402

DOCS = (("brief", "tailoring-brief.md"), ("cv", "cv.md"),
        ("letter", "cover-letter.md"))
# Stages left off the default listing and only counted.
QUIET_STAGES = ("dropped", "closed")


def postings(root=ROOT):
    """Yield (slug, where, fields, folder) for every posting with frontmatter."""
    for where in ("jobs", "archive"):
        tree = root / "data" / where
        if not tree.is_dir():
            continue
        for folder in sorted(p for p in tree.iterdir() if p.is_dir()):
            posting = folder / "posting.md"
            if not posting.exists():
                continue
            try:
                fields, _, _ = read_frontmatter(posting)
            except ValueError:
                continue
            yield folder.name, where, fields, folder


def index(key, root=ROOT):
    """Rows for one company, most advanced stage first, then newest."""
    rows = []
    for slug, where, f, folder in postings(root):
        if f.get("company_key") != key:
            continue
        docs = ",".join(name for name, file in DOCS if (folder / file).exists())
        rows.append(dict(slug=slug, where=where, stage=f.get("stage", ""),
                         status=f.get("status", ""), score=f.get("score", ""),
                         applied_on=f.get("applied_on", ""),
                         captured=f.get("captured", ""), docs=docs or "-"))
    rows.sort(key=lambda r: r["captured"], reverse=True)
    rows.sort(key=lambda r: STAGE_RANK.get(r["stage"], 9))
    return rows


def render(key, rows, root=ROOT, show_all=False):
    lines = []
    company = root / "data" / "companies" / key / "company.md"
    lines.append("company_key: {}  context file: {}".format(
        key, "data/companies/{}/company.md".format(key) if company.exists()
        else "none yet"))
    if not rows:
        lines.append("No postings carry this company_key.")
        return "\n".join(lines)
    hidden = 0
    for r in rows:
        if not show_all and r["stage"] in QUIET_STAGES:
            hidden += 1
            continue
        lines.append("{stage:9} {status:12} score={score:3} applied={applied_on:10} "
                     "docs={docs:17} {where}/{slug}".format(**r))
    counts = Counter(r["stage"] for r in rows)
    lines.append("Total {}: {}".format(len(rows), ", ".join(
        "{} {}".format(counts[s], s) for s in sorted(counts, key=lambda s: STAGE_RANK.get(s, 9)))))
    if hidden:
        lines.append("{} dropped or closed not listed; --all lists them.".format(hidden))
    return "\n".join(lines)


def main(argv):
    show_all = "--all" in argv
    argv = [a for a in argv if a != "--all"]
    if len(argv) != 2:
        print(__doc__.strip())
        return 2
    if argv[1] == "--list":
        counts = Counter(f.get("company_key", "") or "<blank>"
                         for _, _, f, _ in postings())
        for key, n in sorted(counts.items()):
            print("{:28} {}".format(key, n))
        return 0
    key = argv[1]
    print(render(key, index(key), show_all=show_all))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
