"""Read the same job-folder records that feed data/Applications Tracker.xlsx.

This module never opens the workbook or writes a cross-job snapshot.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
JOBS = ROOT / "data" / "jobs"
ARCHIVE = ROOT / "data" / "archive"
ACTIVE_STAGES = {"lead", "screened", "tailored"}
TRACKED_ARCHIVE_STAGES = {"submitted"}
PUBLIC_FIELDS = (
    "company", "role", "location", "country", "url", "source", "captured",
    "last_checked", "open", "stage", "score", "market", "type", "priority",
    "applied_on", "status", "next_date", "apply_method",
)


def read_frontmatter(path: Path) -> dict[str, str]:
    """Parse the project's flat key: value frontmatter, including quoted values."""
    content = path.read_text(encoding="utf-8-sig")
    lines = content.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError(f"{path}: missing frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError(f"{path}: unterminated frontmatter") from exc
    fields: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, value = line.partition(":")
        if not separator:
            raise ValueError(f"{path}: invalid frontmatter line: {line}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1].replace('\\"', '"')
        fields[key.strip()] = value
    return fields


def load_jobs(root: Path = ROOT) -> list[dict[str, str]]:
    """Return tracker-visible jobs, including submissions moved to archive/."""
    records: dict[str, dict[str, str]] = {}
    seen_slugs: set[str] = set()
    locations = (
        (root / "data" / "jobs", ACTIVE_STAGES | TRACKED_ARCHIVE_STAGES),
        (root / "data" / "archive", TRACKED_ARCHIVE_STAGES),
    )
    for directory, included_stages in locations:
        if not directory.is_dir():
            continue
        for folder in sorted(path for path in directory.iterdir() if path.is_dir()):
            posting = folder / "posting.md"
            if not posting.exists():
                continue
            if folder.name in seen_slugs:
                raise ValueError(f"Duplicate job slug in jobs and archive: {folder.name}")
            seen_slugs.add(folder.name)
            fields = read_frontmatter(posting)
            stage = fields.get("stage", "")
            if stage not in included_stages:
                continue
            if stage == "submitted" and not fields.get("status"):
                raise ValueError(f"{posting}: submitted job has no status")
            record = {field: fields.get(field, "") for field in PUBLIC_FIELDS}
            record["slug"] = folder.name
            records[folder.name] = record
    return list(records.values())


def snapshot(root: Path = ROOT) -> dict:
    return {
        "as_of": date.today().isoformat(),
        "jobs": load_jobs(root),
        "definitions": {
            "scope": "Active job folders plus archived submitted applications, matching tracker rows.",
            "sent": "Submitted records with a status, matching the tracker Applications Sent count.",
            "in_process": "Current status is Phone Screen, Interview, Take-Home, Final Round or Offer.",
            "date_filter": "Captured date determines which records are included in a date filter.",
        },
    }
