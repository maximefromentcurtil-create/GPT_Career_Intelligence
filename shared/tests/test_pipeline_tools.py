"""Tests for fetch_posting.py, pipeline_report.py, session_tokens.py and the
compact company index. Nothing here touches the network."""

from __future__ import annotations

import datetime
import importlib.util
import json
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


fetch_posting = load_module("fetch_posting", TOOLS / "fetch_posting.py")
pipeline_report = load_module("pipeline_report", TOOLS / "pipeline_report.py")
session_tokens = load_module("session_tokens", TOOLS / "session_tokens.py")
company_index = load_module("company_index", TOOLS / "company_index.py")


def write(path: pathlib.Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


class ApiRouteTests(unittest.TestCase):
    def test_ashby_posting_maps_to_the_board_api_and_its_id(self):
        method, api, key = fetch_posting.api_route(
            "https://jobs.ashbyhq.com/northwind/0a1b2c3d-4e5f/application")
        self.assertEqual("ashby-api", method)
        self.assertIn("/posting-api/job-board/northwind", api)
        self.assertEqual("0a1b2c3d-4e5f", key)

    def test_greenhouse_lever_and_smartrecruiters(self):
        self.assertEqual(
            "https://boards-api.greenhouse.io/v1/boards/acme/jobs/123",
            fetch_posting.api_route("https://job-boards.greenhouse.io/acme/jobs/123")[1])
        self.assertEqual(
            "https://api.lever.co/v0/postings/contoso/abc",
            fetch_posting.api_route("https://jobs.lever.co/contoso/abc")[1])
        self.assertEqual(
            "https://api.smartrecruiters.com/v1/companies/Fabrikam/postings/100001",
            fetch_posting.api_route(
                "https://jobs.smartrecruiters.com/Fabrikam/100001-controls-engineer")[1])

    def test_workday_drops_the_locale_and_turns_details_into_job(self):
        route = fetch_posting.api_route(
            "https://nw.wd3.myworkdayjobs.com/en-US/Northwind/details/Ingenieur_JR1")
        self.assertEqual(
            "https://nw.wd3.myworkdayjobs.com/wday/cxs/nw/Northwind/job/Ingenieur_JR1",
            route[1])

    def test_non_ascii_url_is_percent_encoded_once(self):
        self.assertEqual(
            "https://careers.example.com/fr/fr/job/R1/Ing%C3%A9nieur-RF?x=%20y",
            fetch_posting.iri_to_uri(
                "https://careers.example.com/fr/fr/job/R1/Ingénieur-RF?x=%20y"))

    def test_an_ordinary_careers_page_has_no_api_route(self):
        self.assertIsNone(fetch_posting.api_route("https://www.example.com/careers/x/"))


class HtmlToTextTests(unittest.TestCase):
    def test_lists_and_paragraphs_survive_and_scripts_do_not(self):
        text = fetch_posting.html_to_text(
            "<h2>Missions</h2><ul><li>Design the board</li><li>Test it</li></ul>"
            "<script>var x = 1;</script><p>Five years&nbsp;minimum</p>")
        self.assertIn("Missions", text)
        self.assertIn("- Design the board", text)
        self.assertIn("- Test it", text)
        self.assertIn("Five years minimum", text)
        self.assertNotIn("var x", text)

    def test_main_is_preferred_when_it_holds_the_posting(self):
        body = "Requirement sentence number one. " * 20
        text = fetch_posting.html_to_text(
            "<body><div>Cookie notice and menus</div><nav>Jobs About</nav>"
            "<main><p>{}</p></main><footer>Legal</footer></body>".format(body))
        self.assertIn("Requirement sentence", text)
        self.assertNotIn("Cookie notice", text)
        self.assertNotIn("Legal", text)

    def test_a_short_main_falls_back_to_the_whole_page(self):
        text = fetch_posting.html_to_text(
            "<body><div>Outside text</div><main><p>Short</p></main></body>")
        self.assertIn("Outside text", text)

    def test_jsonld_posting_is_found_inside_a_graph(self):
        page = ('<script type="application/ld+json">{"@graph": [{"@type": "WebPage"},'
                ' {"@type": "JobPosting", "title": "RF Engineer",'
                ' "validThrough": "2026-12-01T00:00"}]}</script>')
        self.assertEqual("RF Engineer", fetch_posting.jsonld_posting(page)["title"])


class ClassifyTests(unittest.TestCase):
    def test_statuses(self):
        self.assertEqual("thin", fetch_posting.classify("Jobs"))
        self.assertEqual("wall", fetch_posting.classify("Checking your browser before access"))
        self.assertEqual("ok", fetch_posting.classify("A real requirement. " * 40))
        long_page = "A real requirement. " * 300 + " access denied to the lab without badge"
        self.assertEqual("ok", fetch_posting.classify(long_page))


class FromApiTests(unittest.TestCase):
    def test_ashby_picks_the_posting_by_id(self):
        data = {"jobs": [
            {"id": "a", "title": "Other", "descriptionHtml": "<p>no</p>"},
            {"id": "b", "title": "RF Engineer", "location": "Paris",
             "publishedAt": "2026-11-09T21:21:52+00:00",
             "descriptionHtml": "<p>Design RF front ends</p>"}]}
        posting = fetch_posting.from_api("ashby-api", data, "b")
        self.assertEqual("RF Engineer", posting["title"])
        self.assertEqual("2026-11-09", posting["posted"])
        self.assertIn("Design RF front ends", posting["text"])
        self.assertIsNone(fetch_posting.from_api("ashby-api", data, "missing"))

    def test_workday_without_a_description_is_no_posting(self):
        self.assertIsNone(fetch_posting.from_api("workday-cxs", {"jobPostingInfo": {}}, None))


class BoardHelperTests(unittest.TestCase):
    def test_country_seniority_and_family(self):
        self.assertEqual("FR", fetch_posting.country_of("France", "Paris"))
        self.assertEqual("other", fetch_posting.country_of("United States", "Austin"))
        self.assertEqual("unknown", fetch_posting.country_of("", "Paris"))
        self.assertEqual("CH", fetch_posting.country_of("", "Lausanne, Switzerland"))
        self.assertEqual("senior", fetch_posting.seniority_word("Senior RF Engineer"))
        self.assertEqual("", fetch_posting.seniority_word("Leadership Programme Engineer"))
        families = [("rf", ["rf", "radio", "antenna"]), ("embedded", ["embedded", "firmware"])]
        self.assertEqual("rf", fetch_posting.family_of("RF Test Engineer", families))
        self.assertEqual("embedded", fetch_posting.family_of("Embedded Software Engineer", families))
        self.assertEqual("none", fetch_posting.family_of("Performance Engineer", families))

    def test_urls_on_disk_are_normalised(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            write(root / "data/archive/acme-rf-2026-01-01/posting.md",
                  "---\ncompany: Acme\nurl: https://www.Acme.com/jobs/12/?utm=x\n---\nbody\n")
            known = fetch_posting.urls_on_disk(root)
            self.assertEqual({"acme.com/jobs/12": "acme-rf-2026-01-01"}, known)
            self.assertEqual("acme.com/jobs/12",
                             fetch_posting.normalise_url("http://acme.com/jobs/12#apply"))


def posting(**fields):
    lines = ["{}: {}".format(k, v) for k, v in fields.items()]
    return "---\n" + "\n".join(lines) + "\n---\nPosted: not stated\nCloses: not stated\n\nA real body.\n"


class QueueTests(unittest.TestCase):
    def test_orders_by_stage_then_score_and_flags_stale_and_pending(self):
        today = datetime.date(2026, 11, 17)
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            write(root / "data/jobs/a-low-2026-11-01/posting.md", posting(
                company_key="a", stage="screened", score=71, captured="2026-11-01",
                last_checked="2026-11-15", open="yes", market="EN"))
            write(root / "data/jobs/b-high-2026-09-01/posting.md", posting(
                company_key="b", stage="screened", score=88, captured="2026-09-01",
                last_checked="2026-09-01", open="yes", market="FR"))
            write(root / "data/jobs/c-ready-2026-10-01/posting.md", posting(
                company_key="c", stage="tailored", score=74, captured="2026-10-01",
                last_checked="2026-11-16", open="yes", market="EN"))
            write(root / "data/jobs/d-lead-2026-11-10/posting.md", posting(
                company_key="d", stage="lead", score="", captured="2026-11-10"))
            write(root / "data/archive/b-sent-2026-08-01/posting.md", posting(
                company_key="b", stage="submitted", status="Applied", score=80,
                captured="2026-08-01", applied_on="2026-08-05"))
            report = pipeline_report.queue(pipeline_report.load(root), today)
        order = [line.split()[-1] if "<-" not in line else line.split("<-")[0].split()[-1]
                 for line in report.splitlines()
                 if line.startswith(("screened", "tailored"))]
        self.assertEqual(["c-ready-2026-10-01", "b-high-2026-09-01", "a-low-2026-11-01"], order)
        self.assertIn("3 waiting (1 tailored, 2 screened)", report)
        high = next(line for line in report.splitlines() if "b-high" in line)
        self.assertIn("CHECK", high)
        self.assertIn("1 pending at b", high)
        low = next(line for line in report.splitlines() if "a-low" in line)
        self.assertNotIn("CHECK", low)
        self.assertIn("1 unscored leads", report)


class OutcomeTests(unittest.TestCase):
    def test_counts_by_band_and_fate_of_passing_postings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            write(root / "data/archive/a-1/posting.md", posting(
                company_key="a", stage="submitted", status="Interview", score=82,
                captured="2026-10-01", applied_on="2026-10-05", market="FR",
                apply_method="other"))
            write(root / "data/archive/a-2/posting.md", posting(
                company_key="a", stage="submitted", status="Rejected", score=72,
                captured="2026-10-01", applied_on="2026-10-25", market="FR",
                apply_method="other"))
            write(root / "data/archive/b-1/posting.md", posting(
                company_key="b", stage="closed", score=75, captured="2026-09-01"))
            report = pipeline_report.outcomes(pipeline_report.load(root))
        self.assertIn("Applications sent: 2", report)
        band = next(line for line in report.splitlines() if line.strip().startswith("80-84"))
        self.assertEqual(["80-84", "1", "1", "0", "0", "0"], band.split())
        self.assertIn("closed before any application", report)
        employer = next(line for line in report.splitlines() if line.startswith("  a "))
        self.assertEqual(["a", "2", "1", "1", "0", "0"], employer.split())


class SessionTokenTests(unittest.TestCase):
    def entry(self, message_id, fresh, write_tokens, read, out, model="claude-opus-5-5"):
        return json.dumps({"type": "assistant", "timestamp": "2026-11-17T10:00:00Z",
                           "message": {"id": message_id, "model": model, "usage": {
                               "input_tokens": fresh,
                               "cache_creation_input_tokens": write_tokens,
                               "cache_read_input_tokens": read, "output_tokens": out}}})

    def test_repeated_entries_of_one_call_count_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            write(folder / "s1.jsonl", "\n".join([
                json.dumps({"type": "user"}),
                self.entry("m1", 10, 1000, 0, 5),
                self.entry("m1", 10, 1000, 0, 50),
                self.entry("m2", 5, 100, 1000, 20),
                "not json"]) + "\n")
            write(folder / "s1/subagents/agent-x.jsonl", self.entry("a1", 3, 300, 0, 7) + "\n")
            write(folder / "s1/subagents/agent-x.meta.json", '{"agentType": "job-screener"}')
            report = session_tokens.session(folder, "s1")
        main = report["main"]
        self.assertEqual(2, main["calls"])
        self.assertEqual(1010, main["start"])
        self.assertEqual(1105, main["peak"])
        self.assertEqual(70, main["out"])
        self.assertEqual(1000, main["read"])
        self.assertEqual(["job-screener"], list(report["agents"]))
        self.assertIn("job-screener x1", session_tokens.render(report))


class CompactCompanyIndexTests(unittest.TestCase):
    def test_dropped_and_closed_are_counted_not_listed(self):
        rows = [
            dict(slug="x-sent", where="archive", stage="submitted", status="Applied",
                 score="80", applied_on="2026-10-01", captured="2026-09-01", docs="cv"),
            dict(slug="x-dropped", where="archive", stage="dropped", status="",
                 score="40", applied_on="", captured="2026-09-01", docs="-"),
            dict(slug="x-closed", where="archive", stage="closed", status="",
                 score="75", applied_on="", captured="2026-09-01", docs="-"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            compact = company_index.render("x", rows, root)
            full = company_index.render("x", rows, root, show_all=True)
        self.assertIn("x-sent", compact)
        self.assertNotIn("x-dropped", compact)
        self.assertIn("Total 3:", compact)
        self.assertIn("2 dropped or closed not listed", compact)
        self.assertIn("x-dropped", full)
        self.assertIn("x-closed", full)


if __name__ == "__main__":
    unittest.main()
