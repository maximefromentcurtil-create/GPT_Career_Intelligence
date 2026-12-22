from __future__ import annotations

import contextlib
import importlib.util
import io
import pathlib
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
    sys.modules[name] = module
    assert spec.loader
    spec.loader.exec_module(module)
    return module


ats = load_module("ats_check", TOOLS / "ats_check.py")

# A fictional candidate. Every name, number and address is invented.
EN_TEXT = """ALEX MARTIN
Bristol, United Kingdom | +44 7700 900123 | alex.martin@example.com | linkedin.com/in/alex-martin-example
Controls engineer with state-space design in Simulink and closed-loop control in C and C++.
EDUCATION
NORTHBRIDGE UNIVERSITY, Bristol, UK
MEng Mechatronic Engineering (2021 - 2025)
MOTION CONTROL AND ROBOTICS
SELF-BALANCING ROBOT, Bristol, UK
Sole developer (September 2024 - May 2025)
Tuned an LQR controller in Simulink and ran it on an STM32 at 500 Hz.
STM32 AT 500 HZ.
EXPERIENCE
FENWICK ROBOTICS, Bristol, UK
Controls intern (June 2024 - September 2024)
Ran PID tuning sessions.
TECHNICAL SKILLS
Tools: MATLAB, ROS 2, Kalman filters
"""

FR_TEXT = """Alex MARTIN
Automatique et essais
Bristol, Royaume-Uni | https://www.linkedin.com/in/alex-martin-example/ | +44 7700 900123 | alex.martin@example.com
PROFIL
Ingénieur mécatronicien, automatique et systèmes embarqués.
EXPÉRIENCE PROFESSIONNELLE
Stage ingénieur automaticien
FENWICK ROBOTICS | Bristol | 2024
FORMATION
MEng Mechatronic Engineering
COMPÉTENCES
Outils : Python, KiCAD
"""

SPACED_TEXT = """E X P É R I E N C E
Some role text that is long enough to count as extracted text for the check.
S K I L L S
I N T É R Ê T S
"""


def lines_of(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def checks_for(text, source=frozenset(), name=""):
    lines = lines_of(text)
    headings = ats.find_headings(lines, set(source))
    return {c.name: c for c in ats.parse_checks(text, lines, headings, name)}, headings


class HeadingTests(unittest.TestCase):
    def test_en_headings_and_custom_section(self):
        _, headings = checks_for(EN_TEXT, {"motion control and robotics"})
        found = {h.text: h.family for h in headings}
        self.assertEqual(found, {
            "EDUCATION": "education",
            "MOTION CONTROL AND ROBOTICS": None,
            "EXPERIENCE": "experience",
            "TECHNICAL SKILLS": "skills",
        })

    def test_uppercase_content_lines_are_not_headings(self):
        _, headings = checks_for(EN_TEXT)
        texts = {h.text for h in headings}
        self.assertNotIn("STM32 AT 500 HZ.", texts)
        self.assertNotIn("MOTION CONTROL AND ROBOTICS", texts)

    def test_fr_headings(self):
        _, headings = checks_for(FR_TEXT)
        self.assertEqual([h.family for h in headings],
                         ["summary", "experience", "education", "skills"])

    def test_spaced_letters_are_flagged(self):
        checks, headings = checks_for(SPACED_TEXT)
        self.assertTrue(all(h.spaced for h in headings))
        self.assertFalse(checks["headings as words"].passed)
        self.assertFalse(checks["section skills"].passed)


class ParseCheckTests(unittest.TestCase):
    def test_clean_en_cv_passes_everything(self):
        checks, _ = checks_for(EN_TEXT)
        failed = [name for name, c in checks.items() if not c.passed]
        self.assertEqual(failed, [])

    def test_clean_fr_cv_passes_everything(self):
        checks, _ = checks_for(FR_TEXT)
        failed = [name for name, c in checks.items() if not c.passed]
        self.assertEqual(failed, [])

    def test_contact_below_the_top_is_a_warning(self):
        text = EN_TEXT.replace(" | alex.martin@example.com", "") + "alex.martin@example.com\n"
        checks, _ = checks_for(text)
        self.assertFalse(checks["email"].passed)
        self.assertIn("not in the first", checks["email"].detail)

    def test_ligature_is_a_warning(self):
        checks, _ = checks_for(EN_TEXT + "Kalman ﬁlters\n")
        self.assertFalse(checks["no ligatures"].passed)

    def test_mixed_date_styles_are_a_warning(self):
        checks, _ = checks_for(EN_TEXT + "Intern (09/2021 - 12/2021)\n")
        self.assertFalse(checks["one date style"].passed)


class NameCheckTests(unittest.TestCase):
    def test_configured_name_must_open_the_cv(self):
        checks, _ = checks_for(EN_TEXT, name="Alex Martin")
        self.assertTrue(checks["name"].passed)
        checks, _ = checks_for(EN_TEXT, name="Sam Other")
        self.assertFalse(checks["name"].passed)

    def test_without_a_name_line_one_must_look_like_one(self):
        checks, _ = checks_for(EN_TEXT)
        self.assertTrue(checks["name"].passed)
        self.assertIn("no name configured", checks["name"].detail)
        body = EN_TEXT.split("\n", 1)[1]
        checks, _ = checks_for(body)
        self.assertFalse(checks["name"].passed)

    def test_candidate_name_reads_application_data(self):
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "application-data.md"
            path.write_text("## Personal Information\n- First Name: Alex\n- Last Name: Martin\n",
                            encoding="utf-8")
            self.assertEqual(ats.candidate_name(path), "Alex Martin")
            path.write_text("- First Name: <your first name>\n- Last Name: <your last name>\n",
                            encoding="utf-8")
            self.assertEqual(ats.candidate_name(path), "")
            self.assertEqual(ats.candidate_name(pathlib.Path(temp) / "absent.md"), "")


class TermTests(unittest.TestCase):
    def match(self, variant, text):
        return bool(ats.term_pattern(variant).search(ats.fold(text)))

    def test_case_accents_hyphens_and_plurals(self):
        self.assertTrue(self.match("électronique", "ELECTRONIQUE numérique"))
        self.assertTrue(self.match("closed loop", "closed-loop control"))
        self.assertTrue(self.match("Kalman filter", "Kalman filters"))
        self.assertTrue(self.match("FPGA", "two FPGAs"))
        self.assertTrue(self.match("AOCS", "AOCS/GNC"))

    def test_word_boundaries(self):
        self.assertFalse(self.match("RF", "interfaces"))
        self.assertFalse(self.match("Simulink", "Simulinker"))

    def test_short_terms_stand_alone(self):
        self.assertTrue(self.match("C", "in C and C++"))
        self.assertFalse(self.match("C", "C++ only"))
        self.assertFalse(self.match("C", "C/N0 of 40 dB-Hz"))
        self.assertFalse(self.match("C", "C# tools"))

    def test_read_terms(self):
        brief = ("# Brief\n\n## ATS terms\nFrom the posting.\n- GNC | guidance, navigation and control\n"
                 "- `MATLAB`\n\n## Honesty limits\n1. Never write Linux.\n")
        self.assertEqual(ats.read_terms(brief), [
            ("GNC", ["GNC", "guidance, navigation and control"]),
            ("MATLAB", ["MATLAB"]),
        ])
        self.assertIsNone(ats.read_terms("# Brief\n\n## Honesty limits\n"))

    def test_keyword_results(self):
        lines = lines_of(EN_TEXT)
        headings = ats.find_headings(lines, set())
        brief = ("## ATS terms\n- MATLAB\n- Kalman filter\n- Linux\n- Jira\n- CMake\n"
                 "## Claim constraints\n- No Linux claim.\n")
        results = {r.term: r for r in ats.keyword_results(
            ats.read_terms(brief), ats.sections(lines, headings),
            "Used CMake on two projects. CMake again.", brief)}
        self.assertEqual(results["MATLAB"].sections, ["TECHNICAL SKILLS"])
        self.assertTrue(ats.skills_only(results["MATLAB"], headings))
        self.assertEqual(results["Kalman filter"].count, 1)
        self.assertEqual(results["Linux"].in_limits, ["Claim constraints"])
        self.assertEqual(results["CMake"].profile_count, 2)
        self.assertEqual(results["Jira"].profile_count, 0)


class MainTests(unittest.TestCase):
    def run_main(self, job_dir, text, extra=("--name", "Alex Martin")):
        pdf = job_dir / "Alex-Martin-CV.pdf"
        pdf.write_bytes(b"%PDF-1.4\nmock")
        profile = job_dir / "profile.md"
        profile.write_text("Kalman filter work.", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(ats, "read_pdf", return_value=(1, text)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ats.main([str(pdf), "--job-dir", str(job_dir), "--profile", str(profile),
                             *extra])
        return code, out.getvalue(), err.getvalue()

    def test_report_without_brief_is_still_exit_zero(self):
        with tempfile.TemporaryDirectory() as temp:
            code, out, _ = self.run_main(pathlib.Path(temp), EN_TEXT)
        self.assertEqual(code, 0)
        self.assertIn("ATS index: parse 11/11, keywords not checked", out)
        self.assertIn("no tailoring-brief.md", out)

    def test_wrong_name_costs_one_parse_point(self):
        with tempfile.TemporaryDirectory() as temp:
            code, out, _ = self.run_main(pathlib.Path(temp), EN_TEXT, ("--name", "Sam Other"))
        self.assertEqual(code, 0)
        self.assertIn("ATS index: parse 10/11", out)

    def test_full_report(self):
        with tempfile.TemporaryDirectory() as temp:
            job = pathlib.Path(temp)
            (job / "cv.md").write_text(
                "# ALEX MARTIN\n\n## EDUCATION\n\n## MOTION CONTROL AND ROBOTICS\n",
                encoding="utf-8")
            (job / "tailoring-brief.md").write_text(
                "## ATS terms\n- Simulink\n- Kalman filter\n- Jira\n", encoding="utf-8")
            code, out, _ = self.run_main(job, EN_TEXT.replace("Kalman filters", "Git"))
        self.assertEqual(code, 0)
        self.assertIn("keywords 1/3 (33%)", out)
        self.assertIn('INFO heading "MOTION CONTROL AND ROBOTICS"', out)
        self.assertIn("MISSING Kalman filter: profile.md mentions it 1 time:", out)
        self.assertIn("MISSING Jira: not in profile.md", out)

    def test_missing_brief_section_is_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            job = pathlib.Path(temp)
            (job / "tailoring-brief.md").write_text("# Brief\n", encoding="utf-8")
            _, out, _ = self.run_main(job, EN_TEXT)
        self.assertIn("no ## ATS terms section", out)

    def test_missing_pdf_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as temp:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = ats.main([str(pathlib.Path(temp) / "none.pdf")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
