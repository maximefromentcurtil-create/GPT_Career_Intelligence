from __future__ import annotations

import importlib.util
import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "shared" / "tools"
sys.path.insert(0, str(TOOLS))


def load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


sync_tracker = load_module("sync_tracker", TOOLS / "sync_tracker.py")
company_index = load_module("company_index", TOOLS / "company_index.py")


def job(**fields):
    base = dict(company="Contoso", company_key="contoso", stage="lead", market="FR")
    base.update(fields)
    return dict(fields=base, raw="", body="A readable body.\n")


def write(path: pathlib.Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


class CompanyKeyValidationTests(unittest.TestCase):
    def test_bad_key_is_a_problem(self):
        problems, _ = sync_tracker.validate({"s": job(company_key="Contoso SA")})
        self.assertTrue(any("company_key" in p for p in problems))

    def test_blank_key_is_only_a_warning(self):
        problems, warnings = sync_tracker.validate({"s": job(company_key="")})
        self.assertFalse(any("company_key" in p for p in problems))
        self.assertTrue(any("no company_key" in w for w in warnings))

    def test_hyphenated_key_passes(self):
        problems, warnings = sync_tracker.validate({"s": job(company_key="northwind-robotics")})
        self.assertEqual([], [p for p in problems if "company_key" in p])
        self.assertEqual([], [w for w in warnings if "company_key" in w])


class SubmittedWithoutPackageTests(unittest.TestCase):
    """A submitted folder must hold the CV PDF, or an applied.md whose Sent:
    line records what went out by another route."""

    def submitted(self, root: pathlib.Path, files: dict):
        for name, text in files.items():
            write(root / name, text)
        posting = root / "posting.md"
        write(posting, "---\n---\n")
        record = job(stage="submitted", status="Applied", applied_on="2026-10-11",
                     next_date="2026-10-25")
        record["path"] = posting
        return sync_tracker.validate({"s": record})

    def flagged(self, warnings):
        return [w for w in warnings if "no <Name>-CV.pdf" in w]

    def test_no_cv_and_no_send_log_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            problems, warnings = self.submitted(pathlib.Path(tmp), {})
        self.assertEqual([], [p for p in problems if "CV" in p])
        self.assertEqual(1, len(self.flagged(warnings)))

    def test_send_log_without_sent_line_still_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, warnings = self.submitted(pathlib.Path(tmp), {
                "applied.md": "# Log\n- Status: Draft created\n"})
        self.assertEqual(1, len(self.flagged(warnings)))

    def test_sent_line_records_an_outside_submission(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, warnings = self.submitted(pathlib.Path(tmp), {
                "applied.md": "# Log\nSent: yes, 2026-10-11, platform receipt\n"})
        self.assertEqual([], self.flagged(warnings))

    def test_cv_pdf_is_enough(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, warnings = self.submitted(pathlib.Path(tmp), {
                "Alex-Martin-CV.pdf": "%PDF"})
        self.assertEqual([], self.flagged(warnings))

    def test_ats_derivative_is_not_a_cv(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, warnings = self.submitted(pathlib.Path(tmp), {
                "Alex-Martin-CV-ATS.pdf": "%PDF"})
        self.assertEqual(1, len(self.flagged(warnings)))

    def test_folder_without_path_is_not_checked(self):
        problems, warnings = sync_tracker.validate({"s": job(
            stage="submitted", status="Applied", applied_on="2026-10-11",
            next_date="2026-10-25")})
        self.assertEqual([], self.flagged(warnings))


class TemplateMarkerTests(unittest.TestCase):
    """The data/context files ship as templates; --check says so until they
    are filled in."""

    def test_unfilled_and_missing_files_warn(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = pathlib.Path(tmp)
            write(context / "profile.md", "# Work History Profile\n\n> TEMPLATE: fill me\n")
            write(context / "preferences.md", "# Job Preferences\n\nFilled in.\n")
            write(context / "application-data.md", "> TEMPLATE: fill me\n# Application Data\n")
            warnings = sync_tracker.template_warnings(context)
        self.assertEqual(3, len(warnings), warnings)
        self.assertTrue(any("profile.md: still a template" in w for w in warnings))
        self.assertTrue(any("application-data.md: still a template" in w for w in warnings))
        self.assertTrue(any("resume/resume.md: missing" in w for w in warnings))

    def test_filled_files_are_silent(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = pathlib.Path(tmp)
            for name in sync_tracker.CONTEXT_FILES:
                write(context / name, "# Filled\n\nReal content.\n")
            self.assertEqual([], sync_tracker.template_warnings(context))


class CompanyFileGuardTests(unittest.TestCase):
    def check(self, key: str, text: str):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            write(root / key / "company.md", text)
            return sync_tracker.validate_companies(root)

    def test_clean_file_passes(self):
        text = ("---\ncompany_key: contoso\nnames: Contoso\nmarket: FR\n---\n"
                "# Contoso\n\n## Standing answers\n- Q: convention?\n  A: yes\n")
        self.assertEqual([], self.check("contoso", text))

    def test_job_state_in_body_is_a_problem(self):
        text = ("---\ncompany_key: contoso\nnames: Contoso\n---\n"
                "# Contoso\n- stage: screened\n")
        problems = self.check("contoso", text)
        self.assertTrue(any("job state" in p for p in problems))

    def test_extra_frontmatter_key_is_a_problem(self):
        text = "---\ncompany_key: contoso\nstatus: Applied\n---\n# Contoso\n"
        problems = self.check("contoso", text)
        self.assertTrue(any("not allowed" in p for p in problems))

    def test_key_must_match_folder(self):
        text = "---\ncompany_key: fabrikam\nnames: Contoso\n---\n# Contoso\n"
        problems = self.check("contoso", text)
        self.assertTrue(any("does not match" in p for p in problems))


class CompanyIndexTests(unittest.TestCase):
    def test_lists_across_jobs_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            write(root / "data/jobs/contoso-a-2026-10-01/posting.md",
                  "---\ncompany: Contoso\ncompany_key: contoso\nstage: screened\n"
                  "score: 80\ncaptured: 2026-10-01\n---\nbody\n")
            write(root / "data/jobs/contoso-a-2026-10-01/tailoring-brief.md", "brief")
            write(root / "data/archive/contoso-b-2026-09-01/posting.md",
                  "---\ncompany: Contoso\ncompany_key: contoso\nstage: submitted\n"
                  "status: Applied\napplied_on: 2026-09-20\ncaptured: 2026-09-01\n---\nbody\n")
            write(root / "data/archive/fabrikam-c-2026-09-01/posting.md",
                  "---\ncompany: Fabrikam\ncompany_key: fabrikam\nstage: dropped\n---\nbody\n")
            rows = company_index.index("contoso", root)
            self.assertEqual(["contoso-b-2026-09-01", "contoso-a-2026-10-01"],
                             [r["slug"] for r in rows])
            self.assertEqual("brief", rows[1]["docs"])
            out = company_index.render("contoso", rows, root)
            self.assertIn("Total 2: 1 submitted, 1 screened", out)
            self.assertIn("none yet", out)


if __name__ == "__main__":
    unittest.main()
