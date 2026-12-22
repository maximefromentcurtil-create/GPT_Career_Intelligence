"""Exact checks on one cover letter or lettre de motivation, EN or FR.

The shared letter rules split review into two kinds of check. This script does
the exact ones: the body word count against the 470-word limit, em dashes, and
the literal English and French lists of always-empty phrases, which live here
and nowhere else. Everything that needs reading (summary closers, the swap
test, contextual words) is the letter review's job, in
shared/writing/letter-review.md.

The body is every paragraph strictly between the salutation and the closing
formula. A letter where either cannot be found is a parse error, never a
count of zero.

Read only. It writes nothing.

Usage, from the project root:
    python shared/tools/check_letter_style.py <letter.md>
    python shared/tools/check_letter_style.py <letter.md> --job-dir data/jobs/<slug>
    python shared/tools/check_letter_style.py <letter.md> --market FR

The market comes from --market, else from posting.md in --job-dir, else from
posting.md beside the letter. Exit 0 means no FAIL, 1 at least one FAIL, and 2
a usage or parse error.

A form motivation text (motivation.md: a letter body for an application field
with a character limit, no salutation or closing) is checked with
--form-text <limit>. The whole file is the body, the banned phrases and dashes
are checked as for a letter, and the length check becomes the character count
of the stripped file, spaces and line breaks included, against that limit:
    python shared/tools/check_letter_style.py <motivation.md> --form-text 2000
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_tracker import read_frontmatter  # noqa: E402

LIMIT = 470
TARGET = 350

SALUTATION = re.compile(r"^(Dear |Madame|Monsieur|Bonjour)")
CLOSING = re.compile(r"^(Yours |Kind regards|Best regards|Sincerely|Je vous prie|"
                     r"Veuillez|Cordialement|Bien cordialement|Dans l'attente)")

BANNED = {
    "EN": (
        "aligns perfectly with", "aligns seamlessly with", "in line with",
        "rare opportunity", "few roles", "excited about the opportunity",
        "living and breathing", "passionate about", "proven track record",
        "leverage", "leveraging", "synergy", "spearheaded", "delve", "delving",
        "streamline", "harness", "it is worth noting", "importantly", "notably",
        "interestingly", "in conclusion", "to sum up", "in summary",
        "to be honest", "if i am honest", "i will admit", "testament",
        "tapestry", "pivotal", "showcase", "showcasing", "fostering",
        "underscore", "meticulous", "vibrant",
    ),
    "FR": (
        "passionné", "passionnée", "vif intérêt", "je me permets", "fort de",
        "forte de", "parfaitement en adéquation", "en parfaite adéquation",
        "valeur ajoutée", "synergie", "levier", "incontournable",
        "opportunité unique", "rare opportunité", "en conclusion",
        "pour conclure", "en résumé", "il convient de noter",
        "il est important de souligner", "témoigne de", "holistique",
    ),
}

PATTERNS = {
    market: [(phrase, re.compile(
        r"\b" + r"\s+".join(map(re.escape, phrase.split())) + r"\b", re.IGNORECASE))
        for phrase in phrases]
    for market, phrases in BANNED.items()
}

EM_DASH = re.compile("\u2014")
SPACED_EN_DASH = re.compile(r"\s\u2013\s")
WORD = re.compile(r"\w")


class LetterParseError(ValueError):
    pass


@dataclass(frozen=True)
class Finding:
    check: str
    level: str
    paragraph: int | None
    text: str


def normalise(text):
    """Straight apostrophes, plain spaces, and no Markdown emphasis or code."""
    for curly in ("\u2019", "\u2018"):
        text = text.replace(curly, "'")
    for space in ("\u00a0", "\u202f"):
        text = text.replace(space, " ")
    return text.replace("**", "").replace("*", "").replace("`", "")


def body_paragraphs(text):
    """Normalised paragraphs strictly between the salutation and the closing."""
    paragraphs = [re.sub(r"\s*\n\s*", " ", p.strip())
                  for p in re.split(r"\n\s*\n", normalise(text)) if p.strip()]
    start = next((i for i, p in enumerate(paragraphs)
                  if SALUTATION.match(p) and p.endswith(",")), None)
    if start is None:
        raise LetterParseError("no salutation found")
    end = next((i for i in range(start + 1, len(paragraphs))
                if CLOSING.match(paragraphs[i])), None)
    if end is None:
        raise LetterParseError("no closing formula found")
    return paragraphs[start + 1:end]


def body_word_count(paragraphs):
    """Whitespace-separated tokens holding a letter or digit, so a French
    spaced colon or question mark is not a word."""
    return sum(1 for p in paragraphs for token in p.split() if WORD.search(token))


def excerpt(paragraph, start, end, width=25):
    left = paragraph[max(0, start - width):start]
    right = paragraph[end:end + width]
    return '"{}{}{}"'.format(left, paragraph[start:end], right).strip()


def check_banned(paragraphs, market):
    findings = []
    for n, paragraph in enumerate(paragraphs, 1):
        for phrase, pattern in PATTERNS[market]:
            for _ in pattern.finditer(paragraph):
                findings.append(Finding("banned_phrase", "FAIL", n, phrase))
    return findings


def check_dashes(paragraphs):
    findings = []
    for n, paragraph in enumerate(paragraphs, 1):
        for m in EM_DASH.finditer(paragraph):
            findings.append(Finding("em_dash", "FAIL", n,
                                    excerpt(paragraph, m.start(), m.end())))
        for m in SPACED_EN_DASH.finditer(paragraph):
            findings.append(Finding("en_dash", "WARN", n,
                                    excerpt(paragraph, m.start(), m.end())))
    return findings


def check_length(paragraphs):
    words = body_word_count(paragraphs)
    if words > LIMIT:
        return [Finding("length", "FAIL", None,
                        "{} body words, limit {}".format(words, LIMIT))]
    return []


def check_letter(text, market):
    paragraphs = body_paragraphs(text)
    findings = (check_banned(paragraphs, market) + check_dashes(paragraphs)
                + check_length(paragraphs))
    return findings, body_word_count(paragraphs)


def form_text_characters(text):
    """What a form field counts: every character of the stripped text, spaces
    and line breaks included, with Windows line endings counted once."""
    return len(text.replace("\r\n", "\n").strip())


def check_form_text(text, market, limit):
    """A form motivation text has no salutation or closing: every paragraph is
    body. Returns the findings and the character count."""
    paragraphs = [re.sub(r"\s*\n\s*", " ", p.strip())
                  for p in re.split(r"\n\s*\n", normalise(text)) if p.strip()]
    if not paragraphs:
        raise LetterParseError("the form text is empty")
    findings = check_banned(paragraphs, market) + check_dashes(paragraphs)
    chars = form_text_characters(text)
    if chars > limit:
        findings.append(Finding("length", "FAIL", None,
                                "{} characters, limit {}".format(chars, limit)))
    return findings, chars


def market_from(folder):
    posting = folder / "posting.md"
    if not posting.exists():
        return None
    fields, _, _ = read_frontmatter(posting)
    return fields.get("market")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("letter", type=Path)
    parser.add_argument("--market", choices=sorted(BANNED))
    parser.add_argument("--job-dir", type=Path)
    parser.add_argument("--form-text", type=int, metavar="LIMIT",
                        help="check a form motivation text against a character limit")
    args = parser.parse_args(argv)

    try:
        text = args.letter.read_text(encoding="utf-8")
        market = args.market or market_from(args.job_dir or args.letter.parent)
        if market not in BANNED:
            raise LetterParseError(
                "cannot tell the market: no posting.md with market EN or FR in {}; "
                "pass --market EN|FR or --job-dir <job folder>".format(
                    args.job_dir or args.letter.parent))
        if args.form_text is not None:
            findings, chars = check_form_text(text, market, args.form_text)
        else:
            findings, words = check_letter(text, market)
    except (OSError, ValueError) as exc:
        print("error: {}: {}".format(args.letter, exc), file=sys.stderr)
        return 2

    for f in findings:
        where = "" if f.paragraph is None else " p{}".format(f.paragraph)
        print("{} {}{}: {}".format(f.level, f.check, where, f.text))
    if args.form_text is not None:
        print("characters: {} (limit {})".format(chars, args.form_text))
    else:
        print("body words: {} (target about {}, limit {})".format(words, TARGET, LIMIT))
    return 1 if any(f.level == "FAIL" for f in findings) else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
