from __future__ import annotations

import importlib.util
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[2]


def load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


build = load_module("cv_build", ROOT / "shared" / "cv-render" / "build.py")
verify_pdf = load_module(
    "verify_application_pdf", ROOT / "shared" / "tools" / "verify_application_pdf.py"
)


class BuildTests(unittest.TestCase):
    def fake_success(self, command, **kwargs):
        if "-t" in command:
            return subprocess.CompletedProcess(command, 0, stdout="<h1>Alex</h1>", stderr="")
        output = next(
            part.split("=", 1)[1]
            for part in command
            if part.startswith("--print-to-pdf=")
        )
        pathlib.Path(output).write_bytes(b"%PDF-1.4\nmock")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    def test_relative_paths_with_spaces_are_resolved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            folder = root / "path with spaces"
            folder.mkdir()
            (folder / "input.md").write_text("# Alex", encoding="utf-8")
            (folder / "style.css").write_text("body {}", encoding="utf-8")
            old_cwd = pathlib.Path.cwd()
            os.chdir(root)
            try:
                with mock.patch.object(build.subprocess, "run", side_effect=self.fake_success):
                    out = build.render(
                        "path with spaces/input.md",
                        "path with spaces/style.css",
                        "path with spaces/output.pdf",
                        pandoc="pandoc",
                        chrome="chrome",
                    )
            finally:
                os.chdir(old_cwd)
            self.assertTrue(out.is_absolute())
            self.assertEqual(out.read_bytes(), b"%PDF-1.4\nmock")

    def test_failed_render_does_not_accept_stale_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            md = root / "input.md"
            css = root / "style.css"
            out = root / "output.pdf"
            md.write_text("# Alex", encoding="utf-8")
            css.write_text("body {}", encoding="utf-8")
            out.write_bytes(b"%PDF-old")

            def fake_run(command, **kwargs):
                if "-t" in command:
                    return subprocess.CompletedProcess(
                        command, 0, stdout="<h1>Alex</h1>", stderr=""
                    )
                return subprocess.CompletedProcess(
                    command, 0, stdout="", stderr="no output"
                )

            with mock.patch.object(build.subprocess, "run", side_effect=fake_run):
                with self.assertRaises(SystemExit):
                    build.render(md, css, out, pandoc="pandoc", chrome="chrome")
            self.assertEqual(out.read_bytes(), b"%PDF-old")


class FrenchBuildTests(unittest.TestCase):
    def setUp(self):
        self.template = load_module('fr_template', ROOT / 'shared/cv-render/fr_template.py')
        self.source = (ROOT / 'shared/cv-render/fr-example.md').read_text(encoding='utf-8')

    def test_unknown_section_is_not_silently_dropped(self):
        with self.assertRaisesRegex(ValueError, 'sections in order'):
            self.template.build(self.source + '\n## Extra evidence\nImportant detail\n', '')

    def test_extra_experience_line_is_not_silently_dropped(self):
        source = self.source.replace('Skills: Python', 'Extra evidence\nSkills: Python')
        with self.assertRaisesRegex(ValueError, 'Each experience needs'):
            self.template.build(source, '')

    def test_overflow_and_missing_text_are_rejected(self):
        from pypdf import PdfWriter
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / 'candidate.pdf'
            writer = PdfWriter()
            writer.add_blank_page(width=595, height=842)
            writer.write(path)
            with self.assertRaisesRegex(ValueError, 'source units missing'):
                self.template.validate_pdf(path, ['Alex MARTIN'])
            writer.add_blank_page(width=595, height=842)
            writer.write(path)
            with self.assertRaisesRegex(ValueError, r'must fit 1 page\(s\)'):
                self.template.validate_pdf(path, ['Alex MARTIN'])
            with self.assertRaisesRegex(ValueError, 'source units missing'):
                self.template.validate_pdf(path, ['Alex MARTIN'], pages=2)

    def test_multi_page_marks_body_and_single_page_does_not(self):
        single, _ = self.template.build(self.source, '')
        double, _ = self.template.build(self.source, '', pages=2)
        self.assertIn('<body class="single">', single)
        self.assertIn('<body class="single multi">', double)

    def test_french_invalid_pdf_preserves_existing_output_without_pandoc(self):
        from pypdf.errors import PdfReadError
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            md, css, out = root/'cv.md', root/'fr.css', root/'cv.pdf'
            md.write_text(self.source, encoding='utf-8')
            css.write_text('body {}', encoding='utf-8')
            out.write_bytes(b'previous approved artifact')
            def fake_run(command, **kwargs):
                target = next(x.split('=', 1)[1] for x in command if x.startswith('--print-to-pdf='))
                pathlib.Path(target).write_bytes(b'%PDF-invalid')
                return subprocess.CompletedProcess(command, 0, stdout='', stderr='')
            with mock.patch.object(build, 'find_pandoc', side_effect=AssertionError('FR must not need pandoc')):
                with mock.patch.object(build.subprocess, 'run', side_effect=fake_run):
                    with self.assertRaises(PdfReadError):
                        build.render(md, css, out, chrome='chrome')
            self.assertEqual(out.read_bytes(), b'previous approved artifact')
            self.assertEqual(list(root.glob('*.rendering.pdf')), [])


class VerifyPdfTests(unittest.TestCase):
    def test_clean_text_passes(self):
        with mock.patch.object(
            verify_pdf,
            "read_pdf",
            return_value=(1, "Alex Martin Fenwick controls engineer " * 12),
        ):
            failures, text_failures, pages, _ = verify_pdf.validate(
                pathlib.Path(__file__), 1, ["Alex Martin", "Fenwick"]
            )
        self.assertEqual((failures, text_failures, pages), ([], [], 1))

    def test_spaced_text_fails_machine_readability(self):
        broken = "A l b e r t  C a u p i n  A l s t o m " * 20
        with mock.patch.object(verify_pdf, "read_pdf", return_value=(1, broken)):
            failures, text_failures, _, _ = verify_pdf.validate(
                pathlib.Path(__file__), 1, ["Alex Martin"]
            )
        self.assertTrue(failures)
        self.assertTrue(text_failures)
        self.assertTrue(any("single-character" in item for item in text_failures))

    def test_wrong_page_count_fails(self):
        text = "Alex Martin " + "controls verification " * 20
        with mock.patch.object(verify_pdf, "read_pdf", return_value=(2, text)):
            failures, _, pages, _ = verify_pdf.validate(pathlib.Path(__file__), 1, [])
        self.assertEqual(pages, 2)
        self.assertTrue(any("page count" in item for item in failures))


class CssTests(unittest.TestCase):
    def test_cv_css_prevents_list_splitting(self):
        css = (ROOT / "shared" / "cv-render" / "style.css").read_text(encoding="utf-8")
        self.assertIn("break-inside: avoid", css)


if __name__ == "__main__":
    unittest.main()
