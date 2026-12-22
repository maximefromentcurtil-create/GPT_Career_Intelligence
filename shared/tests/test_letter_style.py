from __future__ import annotations

import contextlib
import importlib.util
import io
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


style = load_module("check_letter_style", TOOLS / "check_letter_style.py")

FR_CLOSE = ("Je vous prie d'agréer, Madame, Monsieur, l'expression de mes "
            "salutations distinguées.")


def letter(body, sal="Dear Hiring Team,", close="Yours sincerely,") -> str:
    return ("# Alex Martin\n\nLyon, France | alex.martin@example.com\n\n"
            "6 October 2026\n\n**Hiring Team, Example Ltd**\n\n"
            f"{sal}\n\n{body}\n\n{close}\n\n**Alex Martin**\n")


def make_job(root: pathlib.Path, slug: str, market: str, text: str) -> pathlib.Path:
    folder = root / slug
    folder.mkdir(parents=True)
    (folder / "posting.md").write_text(
        "---\ncompany: Example\ncompany_key: example\nrole: Engineer\n"
        f"stage: screened\nmarket: {market}\n---\nA readable body.\n",
        encoding="utf-8", newline="\n")
    (folder / "cover-letter.md").write_text(text, encoding="utf-8", newline="\n")
    return folder


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = style.main(argv)
    return code, out.getvalue(), err.getvalue()


class ParsingTests(unittest.TestCase):
    def test_body_is_between_salutation_and_closing_en(self):
        self.assertEqual(style.body_paragraphs(letter("One.\n\nTwo.")), ["One.", "Two."])

    def test_body_is_between_salutation_and_closing_fr(self):
        text = letter("Un.\n\nDeux.", sal="Madame, Monsieur,", close=FR_CLOSE)
        self.assertEqual(style.body_paragraphs(text), ["Un.", "Deux."])

    def test_unknown_salutation_raises(self):
        with self.assertRaises(style.LetterParseError):
            style.body_paragraphs(letter("Body.", sal="Hello team,"))

    def test_missing_closing_raises(self):
        with self.assertRaises(style.LetterParseError):
            style.body_paragraphs(letter("Body.", close="Thanks for reading"))

    def test_recipient_line_is_not_the_salutation(self):
        text = letter("Un.", sal="Madame Claire Martin\n\nMadame,", close=FR_CLOSE)
        self.assertEqual(style.body_paragraphs(text), ["Un."])

    def test_word_count_ignores_markdown(self):
        self.assertEqual(style.body_word_count(style.body_paragraphs(letter("**Bold** word here."))), 3)

    def test_word_count_skips_bare_punctuation(self):
        self.assertEqual(style.body_word_count(["Il a dit : oui ?"]), 4)

    def test_curly_apostrophe_and_nbsp_normalised(self):
        self.assertEqual(style.normalise("m\u2019a\u00a0donné\u202f:"), "m'a donné :")


class CheckTests(unittest.TestCase):
    def test_banned_en_fails(self):
        f = style.check_banned(["I am passionate about radar."], "EN")
        self.assertEqual([(x.check, x.level, x.paragraph) for x in f], [("banned_phrase", "FAIL", 1)])

    def test_banned_fr_across_nbsp(self):
        f = style.check_banned([style.normalise("Fort\u00a0de mon expérience, je postule.")], "FR")
        self.assertTrue(any("fort de" in x.text for x in f))

    def test_banned_fr_is_not_applied_to_en(self):
        self.assertEqual(style.check_banned(["Fort de mon expérience."], "EN"), [])

    def test_word_boundary(self):
        self.assertEqual(style.check_banned(["A notable result."], "EN"), [])

    def test_contextual_words_are_not_the_scripts_job(self):
        self.assertEqual(style.check_banned(["A robust controller, particularly stable."], "EN"), [])

    def test_em_dash_fails_and_spaced_en_dash_warns(self):
        f = style.check_dashes(["A \u2014 B.", "C \u2013 D.", "From 2019\u20132021."])
        self.assertEqual([(x.check, x.paragraph) for x in f], [("em_dash", 1), ("en_dash", 2)])
        self.assertEqual([x.level for x in f], ["FAIL", "WARN"])

    def test_length_limit(self):
        self.assertEqual(style.check_length([" ".join(["w"] * 470)]), [])
        self.assertEqual([x.check for x in style.check_length([" ".join(["w"] * 471)])], ["length"])

    def test_check_letter_returns_findings_and_count(self):
        findings, words = style.check_letter(letter("I am passionate about radar."), "EN")
        self.assertEqual(words, 5)
        self.assertEqual([x.check for x in findings], ["banned_phrase"])


class CliTests(unittest.TestCase):
    def test_cli_reads_market_from_posting(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = letter("Je vous écris.\n\nMerci.", sal="Madame, Monsieur,", close=FR_CLOSE)
            job = make_job(pathlib.Path(tmp), "job-fr", "FR", text)
            code, out, _ = run([str(job / "cover-letter.md")])
        self.assertEqual(code, 0)
        self.assertIn("body words:", out)

    def test_cli_job_dir_supplies_market(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            text = letter("Je vous écris.", sal="Madame, Monsieur,", close=FR_CLOSE)
            job = make_job(root, "job-fr", "FR", text)
            review = root / "review"
            review.mkdir()
            (review / "cover-letter.md").write_text(text, encoding="utf-8")
            code, out, err = run([str(review / "cover-letter.md"), "--job-dir", str(job)])
        self.assertEqual(code, 0, err)
        self.assertIn("body words: 3", out)

    def test_cli_without_posting_requires_market(self):
        with tempfile.TemporaryDirectory() as tmp:
            loose = pathlib.Path(tmp) / "cover-letter.md"
            loose.write_text(letter("Body."), encoding="utf-8")
            code, _, err = run([str(loose)])
        self.assertEqual(code, 2)
        self.assertIn("--market", err)

    def test_cli_market_flag_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            loose = pathlib.Path(tmp) / "cover-letter.md"
            loose.write_text(letter("Body."), encoding="utf-8")
            code, out, _ = run([str(loose), "--market", "EN"])
        self.assertEqual(code, 0)
        self.assertIn("body words: 1 (target about 350, limit 470)", out)

    def test_cli_exit_1_on_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = make_job(pathlib.Path(tmp), "job-en", "EN", letter("I am passionate about radar."))
            code, out, _ = run([str(job / "cover-letter.md")])
        self.assertEqual(code, 1)
        self.assertIn("FAIL banned_phrase p1:", out)

    def test_cli_parse_error_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = make_job(pathlib.Path(tmp), "job-en", "EN", letter("Body.", sal="Hello team,"))
            code, _, err = run([str(job / "cover-letter.md")])
        self.assertEqual(code, 2)
        self.assertIn("salutation", err)


class FormTextTests(unittest.TestCase):
    def test_character_count_includes_spaces_and_line_breaks(self):
        self.assertEqual(style.form_text_characters("Ab cd.\n\nEf.\n"), 11)

    def test_windows_line_endings_count_once(self):
        self.assertEqual(style.form_text_characters("Ab.\r\n\r\nCd."), 8)

    def test_no_salutation_needed_and_banned_phrases_checked(self):
        findings, chars = style.check_form_text(
            "Je suis passionné par le radar.\n\nDeux.", "FR", 2000)
        self.assertEqual([f.check for f in findings], ["banned_phrase"])
        self.assertEqual(chars, 38)

    def test_over_the_limit_fails(self):
        findings, _ = style.check_form_text("x" * 21, "EN", 20)
        self.assertEqual([(f.check, f.level) for f in findings], [("length", "FAIL")])

    def test_empty_text_is_a_parse_error(self):
        with self.assertRaises(style.LetterParseError):
            style.check_form_text("  \n\n ", "EN", 2000)

    def test_cli_form_text_reports_characters(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = make_job(pathlib.Path(tmp), "job-fr", "FR", letter("Un."))
            (job / "motivation.md").write_text("Un texte court.\n", encoding="utf-8")
            code, out, _ = run([str(job / "motivation.md"), "--form-text", "2000"])
        self.assertEqual(code, 0)
        self.assertIn("characters: 15 (limit 2000)", out)


if __name__ == "__main__":
    unittest.main()
