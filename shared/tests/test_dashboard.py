"""Verify the dashboard uses the tracker-visible folder scope."""

import importlib.util
import tempfile
import unittest
from pathlib import Path


MODULE = Path(__file__).resolve().parents[1] / "dashboard" / "data.py"
spec = importlib.util.spec_from_file_location("dashboard_data", MODULE)
data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(data)


class DashboardDataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def posting(self, area, slug, stage, status="", company="Example"):
        folder = self.root / "data" / area / slug
        folder.mkdir(parents=True)
        (folder / "posting.md").write_text(
            f'---\ncompany: "{company}"\nstage: {stage}\nstatus: {status}\n'
            'captured: 2026-09-24\n---\nBody\n', encoding="utf-8"
        )

    def test_matches_tracker_scope_and_preserves_unicode(self):
        self.posting("jobs", "lead", "lead", company="Étoile")
        self.posting("jobs", "screened", "screened")
        self.posting("jobs", "tailored", "tailored")
        self.posting("jobs", "pending-archive", "submitted", "Applied")
        self.posting("jobs", "closed", "closed")
        self.posting("archive", "sent", "submitted", "Interview")
        self.posting("archive", "dropped", "dropped")
        jobs = data.load_jobs(self.root)
        self.assertEqual({j["slug"] for j in jobs}, {"lead", "screened", "tailored", "pending-archive", "sent"})
        self.assertEqual(next(j for j in jobs if j["slug"] == "lead")["company"], "Étoile")

    def test_duplicate_slug_fails_instead_of_double_counting(self):
        self.posting("jobs", "duplicate", "screened")
        self.posting("archive", "duplicate", "submitted", "Applied")
        with self.assertRaisesRegex(ValueError, "Duplicate job slug"):
            data.load_jobs(self.root)

    def test_duplicate_detected_even_if_jobs_copy_is_closed(self):
        self.posting("jobs", "duplicate", "closed")
        self.posting("archive", "duplicate", "submitted", "Applied")
        with self.assertRaisesRegex(ValueError, "Duplicate job slug"):
            data.load_jobs(self.root)

    def test_submitted_without_status_fails(self):
        self.posting("archive", "missing-status", "submitted")
        with self.assertRaisesRegex(ValueError, "no status"):
            data.load_jobs(self.root)


if __name__ == "__main__":
    unittest.main()
