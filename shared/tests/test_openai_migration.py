import json
import pathlib
import sys
import tempfile
import unittest
try:
    import tomllib
except ImportError:
    tomllib = None

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared/tools"))
import check_public_template as privacy
import usage_report

class MigrationTests(unittest.TestCase):
    def test_inventory(self):
        names = {p.parent.name for p in (ROOT / ".agents/skills").glob("*/SKILL.md")}
        self.assertEqual(names, {"apply", "apply-by-email", "apply-by-form",
            "cover-letter", "follow-up", "prepare-application", "submit-application",
            "sweep", "tailor-cv", "career-research"})
        roles = {p.stem for p in (ROOT / "docs/roles").glob("*.md")}
        configs = {p.stem for p in (ROOT / ".codex/agents").glob("*.toml")}
        self.assertEqual(roles, configs)
        self.assertEqual(len(roles), 9)
        self.assertFalse((ROOT / ".claude").exists())

    @unittest.skipUnless(tomllib, "TOML parse requires Python 3.11+")
    def test_valid_native_agent_configs(self):
        for path in (ROOT / ".codex/agents").glob("*.toml"):
            conf = tomllib.loads(path.read_text())
            self.assertEqual(conf["name"], path.stem)
            self.assertTrue(conf["description"])
            self.assertIn(f"docs/roles/{path.stem}.md", conf["developer_instructions"])
            self.assertNotIn("model", conf)
            self.assertNotIn("permissionMode", conf)

    def test_public_guard_flags_unexpected_and_modified(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "data").mkdir()
            (root / "data/profile.md").write_text("template")
            manifest = {"data/profile.md":sha256(b"template").hexdigest()}
            self.assertEqual(privacy.check(root, manifest), [])
            (root / "data/profile.md").write_text("candidate")
            (root / "data/secret.md").write_text("private")
            self.assertEqual(len(privacy.check(root, manifest)), 2)

    def test_public_release_assets(self):
        manifest = json.loads((ROOT / "docs/public-template-assets.json").read_text())
        # Test fixture copy deliberately excludes real candidate data.
        if (ROOT / "data/context/profile.md").read_text().find("> TEMPLATE:") >= 0:
            self.assertEqual(privacy.check(ROOT, manifest), [])

    def test_measured_usage_dedup_and_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "usage.jsonl"
            path.write_text('\n'.join(json.dumps(x) for x in [
                {"call_id":"a","input_tokens":10,"output_tokens":2},
                {"call_id":"a","input_tokens":10,"output_tokens":4},
                {"call_id":"b","input_tokens":20,"output_tokens":3}]))
            self.assertEqual(usage_report.report(path)["main_session_tokens"], 37)
            path.write_text(path.read_text()+'\n{"call_id":"missing"}\n')
            self.assertEqual(usage_report.report(path)["main_session_tokens"], "unmeasured")

if __name__ == "__main__":
    unittest.main()
