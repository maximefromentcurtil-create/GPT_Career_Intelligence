"""Keep a dated PDF copy of a job posting, as printed at submission.

The copy is proof of the terms the user applied to, in case the employer edits
the posting during the recruitment process. It is taken once, by
submit-application, and written as posting.pdf in the job folder.

Headless Chrome prints the live page. The installed print keeps Chrome's
header and footer on purpose: every page carries the URL and the print date,
and that date is the evidence. Before anything is written, the text of a
second print, without header and footer, is checked. A page with too little text (a client-rendered shell), a bot or login
wall, or no trace of the role title is refused and nothing is written. No user
agent is changed and nothing is done to get past a bot check: a blocked page
falls back to the user's own browser, whose "Save as PDF" file is installed with
--from-pdf.

Usage, from the project root:
    python shared/tools/snapshot_posting.py data/jobs/<slug>
    python shared/tools/snapshot_posting.py data/jobs/<slug> --from-pdf <file.pdf>

--url overrides the posting's url field. An existing posting.pdf is never
replaced without --replace. Exit codes, nothing written except on 0:
    0  posting.pdf written
    1  the page did not print as a usable copy (shell, wall, no role title,
       no PDF, timeout): fall back to the user's own browser print
    2  usage error: no posting.md or no frontmatter, no url, no Chrome, or a
       --from-pdf file that is missing or not a PDF
    3  posting.pdf already exists and --replace was not given
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_tracker import read_frontmatter  # noqa: E402
from verify_application_pdf import read_pdf  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MIN_CHARACTERS = 400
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


def _load_build():
    spec = importlib.util.spec_from_file_location(
        "cv_build", ROOT / "shared" / "cv-render" / "build.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def _normalise(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.casefold().split())


def snapshot_problems(text: str, role: str) -> list[str]:
    """Return why a printed page is not a usable copy; empty means usable."""
    problems = []
    page = _normalise(text)
    if len(page) < MIN_CHARACTERS:
        problems.append(
            f"too little text ({len(page)} characters): likely a client-rendered "
            "shell or a login or bot wall"
        )
    for phrase in WALL_PHRASES:
        if _normalise(phrase) in page:
            problems.append(f'bot or login wall text: "{phrase}"')
    words = [w for w in _normalise(role).split() if len(w) >= 4]
    if words and sum(w in page for w in words) * 2 < len(words):
        problems.append("role title not found on the page")
    return problems


def _print_page(chrome: str, url: str, out: Path, header_footer: bool) -> bool:
    """Print url to out; return whether out is a PDF, saying why when not."""
    command = [
        chrome,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--virtual-time-budget=10000",
        f"--print-to-pdf={out}",
        url,
    ]
    if not header_footer:
        command.insert(-2, "--no-pdf-header-footer")
    try:
        result = subprocess.run(command, capture_output=True, timeout=120, check=False)
    except subprocess.TimeoutExpired:
        print(f"refused: Chrome timed out printing {url}")
        return False
    if out.is_file() and out.read_bytes()[:5] == b"%PDF-":
        return True
    stderr = (result.stderr or b"").decode("utf-8", errors="replace").strip()
    print(f"refused: Chrome produced no PDF for {url}")
    if stderr:
        print("Chrome said: " + " | ".join(stderr.splitlines()[-3:]))
    return False


def _install(source: Path, target: Path) -> None:
    """Copy source over target through a sibling temp file and an atomic rename."""
    staging = target.with_name(f".{target.name}.installing")
    shutil.copyfile(source, staging)
    os.replace(staging, target)


def _today() -> str:
    return datetime.date.today().isoformat()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("job_dir", type=Path)
    parser.add_argument("--url")
    parser.add_argument("--from-pdf", type=Path)
    parser.add_argument("--replace", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    posting = args.job_dir / "posting.md"
    if not posting.is_file():
        print(f"error: no posting.md in {args.job_dir}", file=sys.stderr)
        return 2
    try:
        fields, _, _ = read_frontmatter(posting)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    role = fields.get("role", "")
    target = args.job_dir / "posting.pdf"
    if target.exists() and not args.replace:
        print(f"refused: {target} already exists; pass --replace with the user's agreement")
        return 3

    if args.from_pdf:
        if not args.from_pdf.is_file():
            print(f"error: {args.from_pdf} not found", file=sys.stderr)
            return 2
        try:
            _, text = read_pdf(args.from_pdf)
        except Exception as exc:
            print(f"error: {args.from_pdf} is not a readable PDF ({exc})", file=sys.stderr)
            return 2
        for problem in snapshot_problems(text, role):
            print(f"warning: {problem}")
        if args.from_pdf.resolve() == target.resolve():
            print(f"{target} is already in place; nothing copied ({_today()})")
            return 0
        _install(args.from_pdf, target)
        print(f"wrote {target} from {args.from_pdf} on {_today()}")
        return 0

    url = args.url or fields.get("url", "")
    if not url:
        print("error: posting.md has no url and none was given", file=sys.stderr)
        return 2
    try:
        chrome = _load_build().find_chrome()
    except SystemExit as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    # The checks read a print without Chrome's header and footer: those carry
    # the URL and the page title, which often name the role on a shell page.
    # The installed copy keeps them, since its footer date is the evidence.
    # Chrome writes only into a scratch directory, so a killed run leaves
    # nothing in the job folder.
    with tempfile.TemporaryDirectory() as scratch:
        check_copy = Path(scratch) / "check.pdf"
        if not _print_page(chrome, url, check_copy, header_footer=False):
            return 1
        _, text = read_pdf(check_copy)
        problems = snapshot_problems(text, role)
        if problems:
            for problem in problems:
                print(f"refused: {problem}")
            print("extracted text starts: " + " ".join(text.split())[:300])
            return 1
        evidence = Path(scratch) / "posting.pdf"
        if not _print_page(chrome, url, evidence, header_footer=True):
            return 1
        _install(evidence, target)
    print(
        f"wrote {target} from {url} on {_today()} "
        "(the footer shows this date in US month/day/year order)"
    )
    return 0


if __name__ == "__main__":
    # A Windows console is cp1252; page text carries ligatures and emoji.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())
