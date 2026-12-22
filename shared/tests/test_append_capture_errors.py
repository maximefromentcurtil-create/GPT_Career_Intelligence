"""Regression checks for the capture-error batch writer."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "shared" / "tools" / "append_capture_errors.py"
REFERENCE_LOG = ROOT / "data" / "logs" / "error_log.md"


def row(identity="example-job", lane="webfetch", **changes):
    item = {
        "date": "2026-09-19",
        "slug_or_url": identity,
        "host": "example.com",
        "ats": "other",
        "lane": lane,
        "class": "empty-shell",
        "detail": "Only a page shell was returned",
        "outcome": "thin",
    }
    item.update(changes)
    return item


class AppendCaptureErrorsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.log = self.base / "error_log.md"
        self.original = REFERENCE_LOG.read_bytes()
        self.log.write_bytes(self.original)

    def run_batch(self, rows):
        source = self.base / "batch.json"
        source.write_text(json.dumps(rows), encoding="utf-8")
        process = subprocess.run(
            [sys.executable, str(SCRIPT), str(source), "--log", str(self.log)],
            capture_output=True,
            text=True,
            check=False,
        )
        return process.returncode, json.loads(process.stdout)

    def test_new_repeat_and_two_lanes(self):
        first = [row("https://example.com/jobs/1")]
        self.assertEqual(self.run_batch(first), (0, {"appended": 1, "skipped": 0, "rejected": 0}))
        self.assertEqual(self.run_batch(first), (0, {"appended": 0, "skipped": 1, "rejected": 0}))
        browser = [row("https://example.com/jobs/1", "browser")]
        self.assertEqual(self.run_batch(browser), (0, {"appended": 1, "skipped": 0, "rejected": 0}))
        result = self.log.read_bytes()
        self.assertTrue(result.startswith(self.original))
        self.assertEqual(result.count(b"https://example.com/jobs/1"), 2)

    def test_repeated_key_within_batch_is_skipped(self):
        code, result = self.run_batch([row("same"), row("same"), row("other")])
        self.assertEqual(code, 0)
        self.assertEqual(result, {"appended": 2, "skipped": 1, "rejected": 0})

    def test_invalid_batch_is_atomic(self):
        for invalid in (
            row("bad-class", **{"class": "invented"}),
            row("bad-outcome", outcome="invented"),
            row("bad-detail", detail="break | table"),
            {key: value for key, value in row("missing").items() if key != "ats"},
        ):
            with self.subTest(invalid=invalid):
                code, result = self.run_batch([row("valid-before-error"), invalid])
                self.assertNotEqual(code, 0)
                self.assertEqual(result["appended"], 0)
                self.assertEqual(result["rejected"], 1)
                self.assertEqual(self.log.read_bytes(), self.original)

    def test_missing_log_is_not_created(self):
        self.log.unlink()
        code, result = self.run_batch([row()])
        self.assertNotEqual(code, 0)
        self.assertEqual(result["appended"], 0)
        self.assertFalse(self.log.exists())

    def test_competing_processes_do_not_lose_rows(self):
        batches = []
        for index in range(2):
            path = self.base / f"batch-{index}.json"
            path.write_text(json.dumps([row(f"parallel-{index}")]), encoding="utf-8")
            batches.append(path)
        commands = [
            [sys.executable, str(SCRIPT), str(path), "--log", str(self.log)]
            for path in batches
        ]
        processes = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for command in commands]
        results = [process.communicate(timeout=30) for process in processes]
        self.assertTrue(all(process.returncode == 0 for process in processes), results)
        result = self.log.read_bytes()
        self.assertTrue(result.startswith(self.original))
        self.assertEqual(result.count(b"parallel-0"), 1)
        self.assertEqual(result.count(b"parallel-1"), 1)

    def test_competing_processes_deduplicate_same_key(self):
        batches = []
        for index in range(2):
            path = self.base / f"same-{index}.json"
            path.write_text(json.dumps([row("same-parallel")]), encoding="utf-8")
            batches.append(path)
        processes = [
            subprocess.Popen(
                [sys.executable, str(SCRIPT), str(path), "--log", str(self.log)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for path in batches
        ]
        results = [json.loads(process.communicate(timeout=30)[0]) for process in processes]
        self.assertTrue(all(process.returncode == 0 for process in processes), results)
        self.assertEqual(sum(result["appended"] for result in results), 1)
        self.assertEqual(sum(result["skipped"] for result in results), 1)
        self.assertEqual(self.log.read_bytes().count(b"same-parallel"), 1)


if __name__ == "__main__":
    unittest.main()
