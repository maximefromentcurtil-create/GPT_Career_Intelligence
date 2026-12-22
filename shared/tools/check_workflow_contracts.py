"""Check application-workflow ownership, skill inventories and the repo layout."""

from __future__ import annotations

import pathlib
import re
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]

# Strings the skills, the agents and shared/ must carry, or must no longer
# carry. Each one is a rule some instruction depends on.
CLAUDE_REQUIRED: dict[str, tuple[str, ...]] = {
    ".claude/skills/tailor-cv/SKILL.md": (
        "There is no design-tool step",
        "Re-read `cv.md` from disk",
        "cannot tell what changed",
        "refresh `cv.written.md`",
        "only before the first render",
    ),
    ".claude/skills/tailor-cv/references/cv-en.md": ("<review-dir>/<Name>-CV.pdf",),
    "shared/writing/cover-letter-rules.md": (
        "Re-read the source from disk",
        ".first-draft.md",
        "## The role",
        "cannot tell what changed",
        "any check of section 4",
        "refresh `cover-letter.written.md`",
        "only before the first render",
    ),
    ".claude/skills/prepare-application/SKILL.md": ("## The role",),
    ".claude/skills/submit-application/SKILL.md": ("snapshot_posting.py", "--from-pdf", "Exit 3", "ISO date"),
    ".claude/CLAUDE.md": ("posting.pdf", "snapshot_posting.py", "> TEMPLATE:"),
}
for _lessons_file in (
    "shared/writing/cover-letter-rules.md",
    "shared/writing/en-conventions.md",
    "shared/writing/fr-conventions.md",
    ".claude/skills/tailor-cv/SKILL.md",
    ".claude/skills/tailor-cv/references/cv-en.md",
    ".claude/skills/tailor-cv/references/cv-fr.md",
):
    CLAUDE_REQUIRED[_lessons_file] = CLAUDE_REQUIRED.get(_lessons_file, ()) + (
        "Lessons from the user's edits",
    )
CLAUDE_OBSOLETE: dict[str, tuple[str, ...]] = {
    ".claude/skills/tailor-cv/SKILL.md": (
        "copy the master",
        "approved transaction flow",
        "documented manual export",
        "re-export",
        "what it leads with (Step 7, points 1 and 3)",
    ),
    ".claude/skills/prepare-application/SKILL.md": (
        "or export a candidate",
        "and the section below it",
    ),
    ".claude/CLAUDE.md": ("deterministic openpyxl and text transforms", "two-page target"),
}
# CVs are one page by default in both markets.
for _one_page_file in (
    ".claude/skills/tailor-cv/SKILL.md",
    ".claude/skills/tailor-cv/references/cv-en.md",
    ".claude/skills/prepare-application/SKILL.md",
):
    CLAUDE_OBSOLETE[_one_page_file] = CLAUDE_OBSOLETE.get(_one_page_file, ()) + (
        "--kind cv-en --pages 2",
        "Keep every role",
        "EN targets two pages",
    )


def fail(errors: list[str], message: str):
    errors.append(message)


def read(errors: list[str], relative: str) -> str:
    """The text of a file under ROOT, or a FAIL line and "" when it is absent."""
    path = ROOT / relative
    if not path.is_file():
        fail(errors, f"missing workflow file: {relative}")
        return ""
    return path.read_text(encoding="utf-8")


def check_claude_contracts(
    errors: list[str],
    root: pathlib.Path,
    required: dict[str, tuple[str, ...]],
    obsolete: dict[str, tuple[str, ...]],
):
    for relative, strings in required.items():
        path = root / relative
        if not path.is_file():
            fail(errors, f"Claude-side contract names a missing file: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        for s in strings:
            if s not in text:
                fail(errors, f"Claude-side contract missing {s!r} in {relative}")
    for relative, strings in obsolete.items():
        path = root / relative
        if not path.is_file():
            fail(errors, f"obsolete-text check names a missing file: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        for s in strings:
            if s in text:
                fail(errors, f"obsolete text {s!r} remains in {relative}")


def route_rows(path: pathlib.Path) -> dict[str, tuple[str, str]]:
    """Map host pattern to (route, ATS) from a capture-routes.md host table.

    Only the host table is read, identified by its "Host pattern" header. The
    "what a route means" table above it also has a Route column, and parsing
    both would compare route names as though they were hostnames.
    """
    rows: dict[str, tuple[str, str]] = {}
    in_table = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("| Host pattern |"):
            in_table = True
            continue
        if in_table:
            if not line.startswith("|"):
                break
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 3 or set(cells[0]) <= {"-", ":"}:
                continue
            rows[cells[0]] = (cells[1], cells[2])
    return rows


def check_cover_letter_contract(errors: list[str], root: pathlib.Path = ROOT):
    """Check the shared letter resources and their links, not literary quality."""
    shared = root / 'shared/writing'
    required = (
        'cover-letter-rules.md', 'en-conventions.md', 'fr-conventions.md',
        'templates/letter-en.md', 'templates/letter-fr.md',
        'examples/letter-en-example.md', 'examples/letter-fr-example.md',
        'letter-review.md',
    )
    paths = [shared / name for name in required]
    wrapper = root / '.claude/skills/cover-letter/SKILL.md'
    missing = [path for path in paths + [wrapper] if not path.is_file()]
    for path in missing:
        fail(errors, f'missing shared letter resource: {path}')
    if missing:
        return

    if '../../../shared/writing/cover-letter-rules.md' not in wrapper.read_text(encoding='utf-8'):
        fail(errors, f'cover-letter wrapper does not load shared rules: {wrapper}')
    reference_dir = wrapper.parent / 'references'
    if reference_dir.exists() and any(p.is_file() for p in reference_dir.rglob('*')):
        fail(errors, f'duplicated cover-letter resources remain: {reference_dir}')

    for path in paths + [wrapper]:
        text = path.read_text(encoding='utf-8')
        for target in re.findall(r'\[[^\]\n]+\]\(([^)\s]+)\)', text):
            if '://' not in target and not target.startswith('#'):
                resolved = (path.parent / target.split('#')[0]).resolve()
                if not resolved.is_file():
                    fail(errors, f'broken letter resource link in {path}: {target}')

    rules = paths[0].read_text(encoding='utf-8')
    for token in ('**470 words**', '**350 body words**',
                  'After every revision, re-run passes 1 and 2',
                  'The fresh reader runs twice at most',
                  'preserve\nboth approved source and PDF'):
        if token not in rules:
            fail(errors, f'shared letter contract missing {token!r}')

    for market in ('en', 'fr'):
        conventions = (shared / f'{market}-conventions.md').read_text(encoding='utf-8')
        for target in ('cover-letter-rules.md', f'templates/letter-{market}.md',
                       f'examples/letter-{market}-example.md'):
            if f']({target})' not in conventions:
                fail(errors, f'{market} conventions do not link {target}')
        template = (shared / f'templates/letter-{market}.md').read_text(encoding='utf-8')
        blocks = re.sub(r'<!--.*?-->', '', template, flags=re.S).strip().split('\n\n')
        salutation = 'Dear ' if market == 'en' else 'Madame, Monsieur,'
        if len(blocks) < 7 or not blocks[0].startswith('# ') or not blocks[5].startswith(salutation):
            fail(errors, f'{market} template breaks positional header contract')

    prep = (root / '.claude/skills/prepare-application/SKILL.md').read_text(encoding='utf-8')
    if '## Letter argument' not in prep or 'shared/writing/cover-letter-rules.md' not in prep:
        fail(errors, 'preparation missing shared letter handoff')


def check_skills(errors: list[str], skills_root: pathlib.Path):
    for skill in skills_root.glob("*/SKILL.md"):
        text = skill.read_text(encoding="utf-8")
        match = re.match(r"---\s*\n.*?^name:\s*([^\n]+)", text, re.S | re.M)
        if not match:
            fail(errors, f"missing skill name frontmatter: {skill}")
        elif match.group(1).strip().strip('"') != skill.parent.name:
            fail(errors, f"skill name does not match folder: {skill}")


def main() -> int:
    errors: list[str] = []
    skills_root = ROOT / ".claude" / "skills"
    check_cover_letter_contract(errors)
    check_skills(errors, skills_root)

    for relative, expected in (
        (".claude/skills/prepare-application/SKILL.md", "This skill owns `screened -> tailored`"),
        (".claude/skills/submit-application/SKILL.md", "This skill owns\n`tailored -> submitted`"),
    ):
        if expected not in read(errors, relative):
            fail(errors, f"missing ownership statement in {relative}")

    for relative in (
        ".claude/agents/posting-checker-browser.md",
        "shared/tools/append_capture_errors.py",
        "shared/tools/verify_application_pdf.py",
    ):
        if not (ROOT / relative).is_file():
            fail(errors, f"missing workflow file: {relative}")

    if (ROOT / ".claude/agents/error-logger.md").exists():
        fail(errors, "obsolete error-logger agent remains: .claude/agents/error-logger.md")
    for relative in (
        ".claude/CLAUDE.md", "data/logs/error_log.md",
        ".claude/skills/sweep/SKILL.md",
        ".claude/agents/references/capture-contract.md",
    ):
        body = read(errors, relative)
        if body and ("append_capture_errors.py" not in body or "`error-logger`" in body):
            fail(errors, f"capture error writer contract is stale: {relative}")

    active_files = list((ROOT / 'shared/writing').glob('*.md'))
    active_files.extend(skills_root.glob("*/SKILL.md"))
    active_files.extend(skills_root.glob("*/references/*conventions.md"))
    banned = ("honest gap paragraph", "gap paragraph stays", "letter names a gap")
    for path in active_files:
        lowered = path.read_text(encoding="utf-8").lower()
        for phrase in banned:
            if phrase in lowered:
                fail(errors, f'proactive-gap instruction "{phrase}" remains in {path}')

    relative = ".claude/skills/tailor-cv/references/cv-fr.md"
    text = read(errors, relative)
    # The French CV renders from the local fr.css template. An editing
    # contract for an outside design tool reappearing here is a regression.
    for obsolete in (
        "`read-design`",
        "`edit-design`",
        "`export-design`",
        "start-editing-transaction",
        "commit-editing-transaction",
    ):
        if obsolete in text:
            fail(errors, f"obsolete design-tool operation {obsolete} remains in {relative}")
    for token in ('fr.css', 'fr_template.py', 'one A4 page'):
        if text and token not in text:
            fail(errors, f'French local rendering contract missing {token!r} in {relative}')

    phase_contracts = {
        ".claude/skills/prepare-application/SKILL.md": (
            "It never submits, opens an",
            "posting-checker-browser",
            "stage: tailored",
        ),
        ".claude/skills/submit-application/SKILL.md": (
            "`stage: tailored`",
            "`screened` returns to `prepare-application`",
            "stage: submitted",
            "stage is neither `closed` nor `submitted`",
        ),
    }
    for relative, required_strings in phase_contracts.items():
        text = read(errors, relative)
        for required in required_strings:
            if text and required not in text:
                fail(errors, f"phase contract missing {required!r} in {relative}")

    if "retry=browser" not in read(errors, ".claude/agents/posting-checker.md"):
        fail(errors, "web freshness retry signal missing from .claude/agents/posting-checker.md")
    text = read(errors, ".claude/agents/posting-checker-browser.md")
    for required in ("open: unknown", "stage: closed", "Never guess no"):
        if text and required not in text:
            fail(errors, f"browser freshness boundary missing {required!r} in posting-checker-browser.md")

    manual = read(errors, ".claude/CLAUDE.md")
    for item in ("prepare-application", "submit-application",
                 "<Name>-CV.pdf", "<Name>-Cover-Letter.pdf"):
        if manual and item not in manual:
            fail(errors, f"CLAUDE.md does not mention {item}")

    secondary_tokens = (
        "-CV-" + "ATS.pdf",
        "build_fr_" + "ats.py",
        "fr-" + "ats.css",
        "ATS_SAFE_" + "REQUIRED",
    )
    single_cv_files = [ROOT / ".claude" / "CLAUDE.md", ROOT / "shared/IMPROVEMENTS.md",
                       ROOT / "shared/cv-render/README.md"]
    single_cv_files.extend(skills_root.rglob("*.md"))
    for path in single_cv_files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for token in secondary_tokens:
            if token in text:
                fail(errors, f"secondary CV generation reference {token!r} remains in {path}")

    # One route table. A copy reappearing under the skills tree is the
    # regression to catch: two copies drift within weeks.
    shared_routes = ROOT / "data" / "capture-routes.md"
    if not shared_routes.is_file():
        fail(errors, "shared capture-route table is missing: data/capture-routes.md")
    elif not route_rows(shared_routes):
        fail(errors, "shared capture-route table has no host rows")
    for copy in skills_root.rglob("capture-routes.md"):
        fail(errors, f"per-skill capture-route copy reappeared: {copy.relative_to(ROOT).as_posix()}")

    for name in ("prepare-application", "tailor-cv"):
        path = skills_root / name / "SKILL.md"
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("cv route:") and "canva" in line.lower():
                fail(errors, f"an outside design tool is offered as a live CV route in {path}")

    banned_rule_headings = (
        "Banned shapes",
        "Banned words",
        "Not banned, and do not correct toward these",
    )
    for path in (ROOT / 'shared/writing/cover-letter-rules.md', skills_root / 'tailor-cv/SKILL.md'):
        # Match headings, not incidental mentions in review prose.
        headings = {
            line.lstrip("#").strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("#")
        }
        for heading in banned_rule_headings:
            if not any(found.startswith(heading) for found in headings):
                fail(errors, f"machine-writing rules missing the {heading!r} heading in {path}")

    check_claude_contracts(errors, ROOT, CLAUDE_REQUIRED, CLAUDE_OBSOLETE)

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("Workflow contracts and skill inventories hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
