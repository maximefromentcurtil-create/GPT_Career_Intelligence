from __future__ import annotations

import contextlib
import datetime
import importlib.util
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "shared" / "tools"
sys.path.insert(0, str(TOOLS))


def load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


snap = load_module("snapshot_posting", TOOLS / "snapshot_posting.py")
build = load_module("cv_build_for_snapshot", ROOT / "shared" / "cv-render" / "build.py")

ROLE = "Ingénieur systèmes embarqués"
LONG_TEXT = (
    "Au sein de l'équipe validation, vous participez aux essais d'intégration "
    "des équipements de bord, rédigez les procédures de test et analysez les "
    "résultats avec les équipes de conception. Vous suivez les anomalies "
    "jusqu'à leur clôture et contribuez aux revues de qualification. "
    "Formation bac+5 en électronique ou informatique industrielle. Une "
    "première expérience en laboratoire d'essais est appréciée. Poste basé "
    "sur site, contrat à durée indéterminée, démarrage dès que possible. "
    "Nous offrons un environnement technique exigeant, des projets de long "
    "terme et un accompagnement par des experts du domaine."
)


def chrome_available() -> bool:
    """Probe an actual browser binary by printing a tiny local page."""
    try:
        chrome = build.find_chrome()
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "probe.pdf"
            result = subprocess.run(
                [chrome, "--headless", "--disable-gpu", "--no-sandbox",
                 f"--print-to-pdf={out}", "data:text/html,<h1>Probe</h1>"],
                capture_output=True, timeout=30, check=False,
            )
            return result.returncode == 0 and out.is_file() and out.read_bytes()[:5] == b"%PDF-"
    except (SystemExit, OSError, subprocess.TimeoutExpired):
        return False


CHROME_AVAILABLE = chrome_available()
if os.environ.get("CI_REQUIRE_BROWSER") == "1" and not CHROME_AVAILABLE:
    raise RuntimeError("CI_REQUIRE_BROWSER=1 but Chromium cannot render a probe PDF")

requires_chrome = unittest.skipUnless(CHROME_AVAILABLE, "requires working local Chromium")


def print_with_chrome(url: str, out: pathlib.Path) -> None:
    subprocess.run(
        [build.find_chrome(), "--headless", "--disable-gpu", "--no-sandbox",
         f"--print-to-pdf={out}", url],
        capture_output=True, timeout=120, check=False,
    )
    assert out.read_bytes()[:5] == b"%PDF-"


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = snap.main(argv)
    return code, out.getvalue()


class ProblemsTests(unittest.TestCase):
    def test_problems_clean_page(self):
        self.assertEqual(snap.snapshot_problems(LONG_TEXT + " " + ROLE, ROLE), [])

    def test_problems_short_text(self):
        problems = snap.snapshot_problems("Loading...", "Ingénieur")
        self.assertTrue(any("too little text" in p for p in problems), problems)

    def test_problems_role_missing(self):
        problems = snap.snapshot_problems(LONG_TEXT, ROLE)
        self.assertTrue(any("role" in p for p in problems), problems)

    def test_problems_bot_wall_phrase(self):
        problems = snap.snapshot_problems(LONG_TEXT + " Verify you are human", "")
        self.assertTrue(any("bot" in p for p in problems), problems)

    def test_recaptcha_notice_is_not_a_wall(self):
        text = LONG_TEXT + " " + ROLE + " This site is protected by reCAPTCHA and the Google Privacy Policy."
        self.assertEqual(snap.snapshot_problems(text, ROLE), [])

    def test_robot_checkbox_is_a_wall(self):
        problems = snap.snapshot_problems(LONG_TEXT + " I'm not a robot", "")
        self.assertTrue(any("bot" in p for p in problems), problems)

    def test_role_match_ignores_case_accents_and_spacing(self):
        text = LONG_TEXT + " INGÉNIEUR   Systèmes\nembarqués"
        self.assertEqual(snap.snapshot_problems(text, "Ingenieur systemes embarques"), [])


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.job = base / "job"
        self.job.mkdir()
        (self.job / "posting.md").write_text(
            "---\ncompany: Exemple\nrole: " + ROLE + "\nurl: https://example.invalid/job\n---\nBody\n",
            encoding="utf-8",
        )
        self.page = base / "page.html"
        self.page.write_text(
            "<!doctype html><html><head><meta charset='utf-8'></head><body><h1>"
            + ROLE + "</h1><p>" + LONG_TEXT + "</p></body></html>",
            encoding="utf-8",
        )
        self.shell = base / "shell.html"
        self.shell.write_text(
            "<!doctype html><html><body><p>Loading...</p></body></html>", encoding="utf-8"
        )
        self.target = self.job / "posting.pdf"

    def tearDown(self):
        self.tmp.cleanup()

    @requires_chrome
    def test_cli_writes_posting_pdf_from_local_html(self):
        code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 0, out)
        self.assertEqual(self.target.read_bytes()[:5], b"%PDF-")

    @requires_chrome
    def test_cli_shell_page_writes_nothing(self):
        code, out = run([str(self.job), "--url", self.shell.as_uri()])
        self.assertEqual(code, 1, out)
        self.assertFalse(self.target.exists())
        self.assertEqual(sorted(p.name for p in self.job.iterdir()), ["posting.md"])

    @requires_chrome
    def test_cli_refuses_existing_snapshot(self):
        self.target.write_bytes(b"%PDF-old")
        code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 3, out)
        self.assertEqual(self.target.read_bytes(), b"%PDF-old")
        code, out = run([str(self.job), "--url", self.page.as_uri(), "--replace"])
        self.assertEqual(code, 0, out)
        self.assertNotEqual(self.target.read_bytes(), b"%PDF-old")

    @requires_chrome
    def test_cli_from_pdf_installs_despite_problems(self):
        # The user's own "Save as PDF" of a page the checks would refuse.
        made = pathlib.Path(self.tmp.name) / "saved.pdf"
        print_with_chrome(self.shell.as_uri(), made)
        code, out = run([str(self.job), "--from-pdf", str(made)])
        self.assertEqual(code, 0, out)
        self.assertIn("warning:", out)
        self.assertEqual(self.target.read_bytes(), made.read_bytes())

    @requires_chrome
    def test_cli_refusal_prints_on_a_cp1252_console(self):
        # A refused page's text is echoed; a Windows console must not crash on it.
        self.shell.write_text(
            "<!doctype html><html><head><meta charset='utf-8'></head><body>"
            "<p>To ﬁnd out more ✉ \U0001F680</p></body></html>",
            encoding="utf-8",
        )
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        result = subprocess.run(
            [sys.executable, str(TOOLS / "snapshot_posting.py"), str(self.job),
             "--url", self.shell.as_uri()],
            capture_output=True, env=env, timeout=180,
        )
        stderr = result.stderr.decode("cp1252", errors="replace")
        self.assertNotIn("Traceback", stderr)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"refused:", result.stdout)

    @requires_chrome
    def test_cli_header_and_footer_do_not_satisfy_the_checks(self):
        # A shell whose URL and <title> carry the role, with a long cookie
        # banner: the printed header and footer must not count as the page.
        folder = pathlib.Path(self.tmp.name) / "Ingenieur-Systemes-Embarques_R12345"
        folder.mkdir()
        banner = ("We use cookies to make interactions with our websites easy. "
                  "By using this website you agree to our use of cookies. ") * 4
        page = folder / "index.html"
        page.write_text(
            "<!doctype html><html><head><meta charset='utf-8'><title>" + ROLE
            + " | Exemple</title></head><body><div id='root'></div><p>" + banner
            + "</p></body></html>",
            encoding="utf-8",
        )
        code, out = run([str(self.job), "--url", page.as_uri()])
        self.assertEqual(code, 1, out)
        self.assertFalse(self.target.exists())

    @requires_chrome
    def test_cli_existing_snapshot_exits_3_for_from_pdf_too(self):
        self.target.write_bytes(b"%PDF-old")
        made = pathlib.Path(self.tmp.name) / "saved.pdf"
        print_with_chrome(self.page.as_uri(), made)
        code, out = run([str(self.job), "--from-pdf", str(made)])
        self.assertEqual(code, 3, out)

    def test_cli_from_pdf_not_a_pdf_exits_2(self):
        fake = pathlib.Path(self.tmp.name) / "fake.pdf"
        fake.write_text("not a pdf", encoding="utf-8")
        code, out = run([str(self.job), "--from-pdf", str(fake)])
        self.assertEqual(code, 2, out)
        self.assertFalse(self.target.exists())

    def test_cli_no_frontmatter_exits_2(self):
        (self.job / "posting.md").write_text("No frontmatter here\n", encoding="utf-8")
        code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 2, out)

    def test_cli_chrome_timeout_exits_1(self):
        def hang(*args, **kwargs):
            raise subprocess.TimeoutExpired(cmd="chrome", timeout=120)
        with mock.patch.object(snap.subprocess, "run", side_effect=hang):
            code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 1, out)
        self.assertIn("timed out", out)
        self.assertEqual(sorted(p.name for p in self.job.iterdir()), ["posting.md"])

    @requires_chrome
    def test_cli_reports_the_iso_date(self):
        # The footer date is en-US; the ISO date is what the report records.
        code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 0, out)
        self.assertIn(datetime.date.today().isoformat(), out)

    @requires_chrome
    def test_chrome_never_writes_into_the_job_folder(self):
        outputs = []
        real = snap._print_page

        def spy(chrome, url, out, header_footer):
            outputs.append(pathlib.Path(out).resolve())
            return real(chrome, url, out, header_footer)

        with mock.patch.object(snap, "_print_page", side_effect=spy):
            code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 0, out)
        self.assertTrue(outputs)
        for path in outputs:
            self.assertNotEqual(path.parent, self.job.resolve())

    @requires_chrome
    def test_cli_from_pdf_onto_itself_is_a_no_op(self):
        print_with_chrome(self.page.as_uri(), self.target)
        before = self.target.read_bytes()
        code, out = run([str(self.job), "--from-pdf", str(self.target), "--replace"])
        self.assertEqual(code, 0, out)
        self.assertEqual(self.target.read_bytes(), before)

    def test_cli_no_pdf_reports_chrome_stderr(self):
        def fail(command, **kwargs):
            return subprocess.CompletedProcess(command, 1, stdout=b"", stderr=b"boom: net::ERR_NAME_NOT_RESOLVED")
        with mock.patch.object(snap.subprocess, "run", side_effect=fail):
            code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 1, out)
        self.assertIn("ERR_NAME_NOT_RESOLVED", out)

    def test_cli_missing_posting_md_exits_2(self):
        (self.job / "posting.md").unlink()
        code, out = run([str(self.job), "--url", self.page.as_uri()])
        self.assertEqual(code, 2, out)


if __name__ == "__main__":
    unittest.main()
