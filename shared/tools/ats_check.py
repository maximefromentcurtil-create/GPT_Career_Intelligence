"""ATS index for one rendered CV: how well a parser reads it, and which of the
posting's terms it finds.

Report only. It never fails a CV and writes nothing: the numbers are shown to
the user beside the PDF, and what to do about them is their decision. There is no
universal ATS score; each vendor parses differently, and this is the project's
own estimate of the two things that decide whether a CV is found.

Parse: checks on the text pypdf extracts from the PDF, the closest stand-in for
what an ATS upload sees. The name and contact details at the top, the three
section families a parser files entries under (experience, education, skills),
headings that extract as words rather than spaced letters, no ligature glyphs
that break a keyword search, and one date style. A heading this script does
not recognise is reported as information, never counted against the CV: a
section named for the posting's subject is a deliberate choice, and the cost
is only that a parser may not file its entries as experience.

Keywords: the terms listed under `## ATS terms` in the job's
tailoring-brief.md, written by prepare-application from the posting's own
words. One term per bullet; " | " separates spellings that count as the same
term. Matching ignores case and accents, treats hyphens and spaces alike, and
accepts a plural "s". For each term found it names the CV sections it sits in;
for each term missing it says whether data/context/profile.md mentions it and
whether the brief's Claim constraints or Honesty limits name it. A missing
term is a question for the user, never an instruction to add it.

Usage, from the project root:
    python shared/tools/ats_check.py <cv.pdf> --job-dir data/jobs/<slug>

--job-dir supplies tailoring-brief.md and cv.md (whose `## ` headings are the
CV's own section names); it defaults to the PDF's folder. --profile overrides
the profile path. --name gives the name the CV must open with; without it the
name is read from the First Name and Last Name lines of
data/context/application-data.md, and when neither gives one, the check only
asks that line 1 look like a name. Exit 0 whenever a report was produced, 2 on
a usage error.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_application_pdf import read_pdf, single_character_ratio  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "data" / "context" / "profile.md"
APPLICATION_DATA = ROOT / "data" / "context" / "application-data.md"

# Section families a parser files entries under, both languages, accent-folded
# and lowercase. A heading belongs to the first family whose word it contains.
SECTION_WORDS = (
    ("experience", ("experience", "experiences", "employment", "work history",
                    "career", "parcours professionnel")),
    ("education", ("education", "formation", "formations", "diplomes",
                   "etudes", "academic", "qualifications")),
    ("skills", ("skills", "competences", "competencies")),
    ("projects", ("projects", "projets")),
    ("summary", ("summary", "profile", "profil", "resume")),
    ("other", ("interests", "interets", "languages", "langues", "certifications",
               "awards", "publications", "activities", "activites")),
)
REQUIRED = ("experience", "education", "skills")

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE = re.compile(r"\+?\d[\d ().-]{7,}\d")
LINKEDIN = re.compile(r"linkedin\.com/in/", re.IGNORECASE)
LIGATURE = re.compile("[\ufb00-\ufb06]")

MONTHS = ("january|february|march|april|may|june|july|august|september|october|"
          "november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|"
          "janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|"
          "novembre|decembre")
MONTH_NAME_DATE = re.compile(r"\b(" + MONTHS + r")\.?\s+(19|20)\d\d\b")
NUMERIC_DATE = re.compile(r"\b(0?[1-9]|1[0-2])[/.](19|20)\d\d\b")

TOP_LINES = 6


def fold(text: str) -> str:
    """Lowercase, no accents, ligatures expanded, whitespace collapsed."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.casefold().split())


def letters(text: str) -> int:
    return len(re.findall(r"[^\W\d_]", text))


def is_spaced(line: str) -> bool:
    """A heading that extracted as single letters: 'S K I L L S'."""
    tokens = line.split()
    return len(tokens) >= 4 and all(len(t) == 1 for t in tokens)


def family(heading: str) -> str | None:
    folded = fold(heading.replace(" ", "") if is_spaced(heading) else heading)
    for name, words in SECTION_WORDS:
        if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", folded)
               for w in words):
            return name
    return None


@dataclass
class Heading:
    line: int
    text: str
    family: str | None
    spaced: bool


@dataclass
class Check:
    name: str
    passed: bool
    detail: str


@dataclass
class TermResult:
    term: str
    variants: list[str]
    count: int = 0
    matched: str = ""
    sections: list[str] = field(default_factory=list)
    profile_count: int = 0
    in_limits: list[str] = field(default_factory=list)


def find_headings(lines: list[str], source_headings: set[str]) -> list[Heading]:
    """Uppercase short lines that are a known section word or one of cv.md's
    own `## ` headings. Other uppercase lines (an employer, a tool name, the
    tail of a wrapped sentence) are content, not headings."""
    found = []
    for n, line in enumerate(lines):
        if n == 0 or letters(line) < 4:
            continue
        if any(c.islower() for c in line) or len(line.split()) > 12:
            continue
        spaced = is_spaced(line)
        fam = family(line)
        if fam or spaced or fold(line) in source_headings:
            found.append(Heading(n, line, fam, spaced))
    return found


def candidate_name(path: Path = APPLICATION_DATA) -> str:
    """The user's name from application-data.md, or an empty string if unfilled."""
    if not path.is_file():
        return ""
    parts = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*[-*]\s*(first|last)\s+name\s*:\s*(.+?)\s*$", line, re.I)
        if m and not re.search(r"[<>\[\]]", m.group(2)):
            parts[m.group(1).lower()] = m.group(2)
    return " ".join(parts[k] for k in ("first", "last") if k in parts)


def looks_like_name(line: str) -> bool:
    words = line.split()
    return 2 <= len(words) <= 5 and all(re.fullmatch(r"[^\W\d_][^\W\d_'.-]*", w) for w in words)


def parse_checks(text: str, lines: list[str], headings: list[Heading],
                 name: str = "") -> list[Check]:
    checks = []
    replacement = text.count("\ufffd")
    ratio = single_character_ratio(text)
    ok = len(text.strip()) >= 100 and not replacement and ratio <= 0.35
    checks.append(Check("text", ok, "{} characters, {} replacement characters, "
                        "single-letter ratio {:.2f}".format(len(text), replacement, ratio)))

    top = "\n".join(lines[:3])
    first = lines[0] if lines else "(no text)"
    if name:
        checks.append(Check("name", fold(name) in fold(top), "on line 1: " + first))
    else:
        checks.append(Check("name", bool(lines) and looks_like_name(first),
                            "on line 1: {} (no name configured, so only its shape "
                            "was checked)".format(first)))

    head = "\n".join(lines[:TOP_LINES])
    for name, pattern in (("email", EMAIL), ("phone", PHONE), ("linkedin", LINKEDIN)):
        at_top = pattern.search(head)
        anywhere = pattern.search(text)
        if at_top:
            checks.append(Check(name, True, at_top.group(0)))
        elif anywhere:
            checks.append(Check(name, False, "found ({}) but not in the first {} lines, "
                                "where a parser looks for it".format(anywhere.group(0), TOP_LINES)))
        else:
            checks.append(Check(name, False, "not found"))

    families = {h.family for h in headings if h.family and not h.spaced}
    for fam in REQUIRED:
        named = [h.text for h in headings if h.family == fam and not h.spaced]
        checks.append(Check("section " + fam, fam in families,
                            "; ".join(named) if named else "no heading a parser files as " + fam))

    spaced = [h.text for h in headings if h.spaced]
    checks.append(Check("headings as words", not spaced,
                        "extracted as spaced letters: " + "; ".join(spaced) if spaced
                        else "{} headings read as words".format(len(headings))))

    ligatures = sorted(set(LIGATURE.findall(text)))
    checks.append(Check("no ligatures", not ligatures,
                        "ligature glyphs {} break a keyword search".format(" ".join(ligatures))
                        if ligatures else "none"))

    folded = fold(text)
    by_name = len(MONTH_NAME_DATE.findall(folded))
    numeric = len(NUMERIC_DATE.findall(folded))
    checks.append(Check("one date style", not (by_name and numeric),
                        "{} month-name dates, {} numeric month dates".format(by_name, numeric)))
    return checks


def sections(lines: list[str], headings: list[Heading]) -> list[tuple[str, str]]:
    """(section name, folded text) in page order, each with its heading line,
    which a parser reads like any other text. The lines before the first
    heading are the top of the page: name, contact and, on the EN template,
    the summary."""
    bounds = [(0, "top of page")] + [(h.line, h.text) for h in headings]
    out = []
    for i, (start, name) in enumerate(bounds):
        end = bounds[i + 1][0] if i + 1 < len(bounds) else len(lines)
        out.append((name, fold(" ".join(lines[start:end]))))
    return out


def term_pattern(variant: str) -> re.Pattern:
    """Case and accent folded, hyphen or space between words, optional plural.
    A term of one or two characters (C, R, Qt) must stand alone: not inside
    C++, C# or C/N0."""
    words = [w for w in re.split(r"[\s-]+", fold(variant)) if w]
    core = r"[\s-]+".join(map(re.escape, words))
    plural = r"(?:e?s)?" if words and words[-1][-1].isalpha() and len(core) > 2 else ""
    after = r"(?![a-z0-9+#/])" if len(core) <= 2 else r"(?![a-z0-9])"
    return re.compile(r"(?<![a-z0-9])" + core + plural + after)


def read_terms(brief: str) -> list[tuple[str, list[str]]] | None:
    """Bullets under `## ATS terms`, or None when the section is absent."""
    match = re.search(r"^## ATS terms[ \t]*\n(.*?)(?=^## |\Z)", brief, re.M | re.S)
    if not match:
        return None
    terms = []
    for line in match.group(1).splitlines():
        if not line.startswith("- "):
            continue
        variants = [v.strip().strip("`\"") for v in line[2:].split(" | ")]
        variants = [v for v in variants if v]
        if variants:
            terms.append((variants[0], variants))
    return terms


def brief_section(brief: str, title: str) -> str:
    match = re.search(r"^## " + re.escape(title) + r"[ \t]*\n(.*?)(?=^## |\Z)",
                      brief, re.M | re.S)
    return fold(match.group(1)) if match else ""


def keyword_results(terms, cv_sections, profile_text: str, brief: str) -> list[TermResult]:
    profile = fold(profile_text)
    limits = {title: brief_section(brief, title)
              for title in ("Claim constraints", "Honesty limits")}
    results = []
    for term, variants in terms:
        r = TermResult(term, variants)
        patterns = [(v, term_pattern(v)) for v in variants]
        for name, body in cv_sections:
            hits = 0
            for variant, pattern in patterns:
                n = len(pattern.findall(body))
                if n and not r.matched:
                    r.matched = variant
                hits += n
            if hits:
                r.count += hits
                r.sections.append(name)
        if not r.count:
            r.profile_count = sum(len(p.findall(profile)) for _, p in patterns)
            r.in_limits = [t for t, body in limits.items()
                           if any(p.search(body) for _, p in patterns)]
        results.append(r)
    return results


def skills_only(r: TermResult, headings: list[Heading]) -> bool:
    skills = {h.text for h in headings if h.family == "skills"}
    return bool(r.sections) and all(s in skills for s in r.sections)


def report(pdf: Path, job_dir: Path, profile_path: Path, name: str = "") -> list[str]:
    _, text = read_pdf(pdf)
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    cv_md = job_dir / "cv.md"
    source = set()
    if cv_md.is_file():
        source = {fold(m) for m in re.findall(r"^## (.+)$", cv_md.read_text(encoding="utf-8"), re.M)}
    headings = find_headings(lines, source)
    checks = parse_checks(text, lines, headings, name)
    passed = sum(c.passed for c in checks)

    brief_path = job_dir / "tailoring-brief.md"
    brief = brief_path.read_text(encoding="utf-8") if brief_path.is_file() else ""
    terms = read_terms(brief) if brief else None
    results = []
    if terms:
        profile = profile_path.read_text(encoding="utf-8") if profile_path.is_file() else ""
        results = keyword_results(terms, sections(lines, headings), profile, brief)
    found = sum(1 for r in results if r.count)

    out = ["ATS check (report only, not a gate): {}".format(pdf)]
    keywords = ("keywords {}/{} ({:.0f}%)".format(found, len(results), 100 * found / len(results))
                if results else "keywords not checked")
    out.append("ATS index: parse {}/{}, {}".format(passed, len(checks), keywords))

    out.append("")
    out.append("Parse")
    for c in checks:
        out.append("  {} {}: {}".format("PASS" if c.passed else "WARN", c.name, c.detail))
    for h in headings:
        if not h.family and not h.spaced:
            out.append('  INFO heading "{}" is not a standard section name: a parser '
                       "may not file its entries as experience or projects".format(h.text))

    out.append("")
    out.append("Keywords")
    if not brief:
        out.append("  no tailoring-brief.md in {}".format(job_dir))
    elif terms is None:
        out.append("  the brief has no ## ATS terms section (prepare-application writes it)")
    elif not terms:
        out.append("  the brief's ## ATS terms section lists no terms")
    for r in results:
        if r.count:
            via = "" if r.matched == r.term else ' as "{}"'.format(r.matched)
            line = "  FOUND {}{} x{} in {}".format(r.term, via, r.count, "; ".join(r.sections))
            if skills_only(r, headings):
                line += " (skills list only: no role or project shows it)"
            out.append(line)
    for r in results:
        if r.count:
            continue
        if r.in_limits:
            advice = "named in the brief's {}: check that limit before any change".format(
                " and ".join(r.in_limits))
        elif r.profile_count:
            advice = "profile.md mentions it {} time{}: a question for the user, if it is " \
                     "true of a role on this CV".format(r.profile_count,
                                                        "" if r.profile_count == 1 else "s")
        else:
            advice = "not in profile.md: leave it out unless the user has evidence"
        out.append("  MISSING {}: {}".format(r.term, advice))
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--job-dir", type=Path)
    parser.add_argument("--profile", type=Path, default=PROFILE)
    parser.add_argument("--name", default=None,
                        help="the name the CV opens with (default: application-data.md)")
    args = parser.parse_args(argv)
    name = candidate_name() if args.name is None else args.name

    if not args.pdf.is_file():
        print("error: no PDF at {}".format(args.pdf), file=sys.stderr)
        return 2
    job_dir = args.job_dir or args.pdf.parent
    if not job_dir.is_dir():
        print("error: no job folder at {}".format(job_dir), file=sys.stderr)
        return 2
    try:
        lines = report(args.pdf, job_dir, args.profile, name)
    except Exception as exc:  # an unreadable PDF is a usage error, not a report
        print("error: {}: {}".format(args.pdf, exc), file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
