"""Validate application PDFs and optionally render pages for visual review.

Usage:
  python verify_application_pdf.py PDF --kind cv-en|cv-fr|letter --pages N
      [--expect TEXT ...] [--render-dir DIR]
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys


POPPLER_CANDIDATES = [
    pathlib.Path(r"C:\Program Files\poppler-0.68.0\bin\pdftoppm.exe"),
]


def normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def single_character_ratio(text: str) -> float:
    tokens = re.findall(r"[^\W\d_]+", text, flags=re.UNICODE)
    if not tokens:
        return 1.0
    return sum(len(token) == 1 for token in tokens) / len(tokens)


def read_pdf(path: pathlib.Path):
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise SystemExit(
            "pypdf is required by verify_application_pdf.py. "
            "Use the machine Python that already carries the project dependencies."
        ) from exc
    reader = PdfReader(path)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return len(reader.pages), text


def find_pdftoppm() -> str | None:
    found = shutil.which("pdftoppm")
    if found:
        return found
    for candidate in POPPLER_CANDIDATES:
        if candidate.is_file():
            return str(candidate)
    return None


def render_pages(pdf: pathlib.Path, render_dir: pathlib.Path) -> list[pathlib.Path]:
    tool = find_pdftoppm()
    if not tool:
        raise SystemExit("pdftoppm is required for --render-dir but was not found.")
    render_dir.mkdir(parents=True, exist_ok=True)
    prefix = render_dir / "page"
    subprocess.run(
        [tool, "-png", "-r", "160", str(pdf), str(prefix)],
        check=True,
        capture_output=True,
        text=True,
    )
    return sorted(render_dir.glob("page-*.png"))


def validate(path: pathlib.Path, expected_pages: int, markers: list[str]):
    failures: list[str] = []
    text_failures: list[str] = []
    if not path.is_file():
        return [f"missing PDF: {path}"], ["missing PDF"], 0, ""

    pages, text = read_pdf(path)
    if pages != expected_pages:
        failures.append(f"page count is {pages}, expected {expected_pages}")
    if len(text.strip()) < 100:
        text_failures.append("extracted text is empty or implausibly short")
    replacement_count = text.count("\ufffd")
    if replacement_count:
        text_failures.append(f"extracted text contains {replacement_count} replacement characters")
    ratio = single_character_ratio(text)
    if ratio > 0.35:
        text_failures.append(f"single-character token ratio is {ratio:.2f}, above 0.35")

    normalized = normalize(text)
    for marker in markers:
        if normalize(marker) not in normalized:
            text_failures.append(f'missing expected text marker: "{marker}"')

    failures.extend(text_failures)
    return failures, text_failures, pages, text


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=pathlib.Path)
    parser.add_argument("--kind", required=True, choices=("cv-en", "cv-fr", "letter"))
    parser.add_argument("--pages", required=True, type=int)
    parser.add_argument("--expect", action="append", default=[])
    parser.add_argument("--render-dir", type=pathlib.Path)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    pdf = args.pdf.resolve(strict=False)
    failures, text_failures, pages, text = validate(pdf, args.pages, args.expect)

    print(f"PDF={pdf}")
    print(f"PAGES={pages}")
    print(f"TEXT_CHARS={len(text)}")
    print(f"SINGLE_CHAR_RATIO={single_character_ratio(text):.3f}")
    if args.render_dir:
        rendered = render_pages(pdf, args.render_dir.resolve(strict=False))
        print(f"RENDERED_PAGES={len(rendered)}")
        for page in rendered:
            print(f"RENDERED={page}")

    if failures:
        for failure in failures:
            print(f"FAIL={failure}")
        return 2

    print("PASS=1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
