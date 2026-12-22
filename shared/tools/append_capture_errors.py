"""Append a validated batch of capture failures to the existing Markdown log.

Usage:
    python shared/tools/append_capture_errors.py batch.json

The input is a UTF-8 JSON array. Each item has date, slug_or_url, host, ats,
lane, class, detail, and outcome. No capture or screening agent writes the log.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import date
import json
import os
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[2]
FIELDS = ("date", "slug_or_url", "host", "ats", "lane", "class", "detail", "outcome")
HEADER = "| Date | Slug or URL | Host | ATS | Lane | Class | Detail | Outcome |"


@contextmanager
def exclusive_lock(stream):
    """Lock one byte of the existing file across cooperating script processes."""
    stream.seek(0)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def table_values(lines: list[str], heading: str) -> set[str]:
    try:
        start = lines.index(heading) + 1
    except ValueError as exc:
        raise ValueError(f"log is missing {heading}") from exc
    values = set()
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if line.startswith("| `"):
            values.add(line.split("|", 2)[1].strip().strip("`"))
    if not values:
        raise ValueError(f"log has no values under {heading}")
    return values


def log_contract(data: bytes) -> tuple[set[str], set[str], set[tuple[str, str]]]:
    lines = data.decode("utf-8").splitlines()
    classes = table_values(lines, "## Failure classes")
    outcomes = table_values(lines, "## Outcomes")
    try:
        start = lines.index(HEADER)
    except ValueError as exc:
        raise ValueError("log is missing its eight-column header") from exc
    if start + 1 >= len(lines) or not re.fullmatch(r"\|(?:\s*:?-+:?\s*\|){8}", lines[start + 1]):
        raise ValueError("log is missing its eight-column separator")
    keys = set()
    for line in lines[start + 2 :]:
        if not line.strip():
            continue
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if not line.startswith("|") or not line.endswith("|") or len(cells) != 8:
            raise ValueError("log contains a malformed data row")
        keys.add((cells[1], cells[4]))
    return classes, outcomes, keys


def validate_batch(source: Path, classes: set[str], outcomes: set[str]) -> list[dict[str, str]]:
    try:
        batch = json.loads(source.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON batch: {exc}") from exc
    if not isinstance(batch, list):
        raise ValueError("batch must be a JSON array")
    valid = []
    for index, row in enumerate(batch, 1):
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError(f"row {index}: expected exactly {', '.join(FIELDS)}")
        if any(not isinstance(row[field], str) or not row[field].strip() for field in FIELDS):
            raise ValueError(f"row {index}: every field must be a nonempty string")
        if any(row[field] != row[field].strip() or any(ord(ch) < 32 for ch in row[field]) or "|" in row[field] for field in FIELDS):
            raise ValueError(f"row {index}: fields must not contain outer whitespace, controls, or pipes")
        try:
            if date.fromisoformat(row["date"]).isoformat() != row["date"]:
                raise ValueError
        except ValueError as exc:
            raise ValueError(f"row {index}: date must be YYYY-MM-DD") from exc
        if row["lane"] not in {"webfetch", "browser"}:
            raise ValueError(f"row {index}: invalid lane")
        if row["class"] not in classes or row["outcome"] not in outcomes:
            raise ValueError(f"row {index}: class or outcome is absent from the log vocabulary")
        valid.append(row)
    return valid


def append_batch(source: Path, log: Path) -> dict[str, int]:
    # r+b cannot create the log. Validation and dedup happen while the lock is held.
    with log.open("r+b") as stream:
        with exclusive_lock(stream):
            stream.seek(0)
            original = stream.read()
            classes, outcomes, keys = log_contract(original)
            batch = validate_batch(source, classes, outcomes)
            newline = b"\r\n" if b"\r\n" in original else b"\n"
            rows = []
            skipped = 0
            for row in batch:
                key = (row["slug_or_url"], row["lane"])
                if key in keys:
                    skipped += 1
                    continue
                keys.add(key)
                rows.append("| " + " | ".join(row[field] for field in FIELDS) + " |")
            if rows:
                prefix = b"" if original.endswith(b"\n") else newline
                payload = prefix + newline.join(row.encode("utf-8") for row in rows) + newline
                stream.seek(0, os.SEEK_END)
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            return {"appended": len(rows), "skipped": skipped, "rejected": 0}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path, help="UTF-8 JSON array of capture-error rows")
    parser.add_argument("--log", type=Path, default=ROOT / "data" / "logs" / "error_log.md", help="existing log (tests only)")
    args = parser.parse_args()
    try:
        result = append_batch(args.batch, args.log)
    except (OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({"appended": 0, "skipped": 0, "rejected": 1, "error": str(exc)}), file=sys.stdout)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
