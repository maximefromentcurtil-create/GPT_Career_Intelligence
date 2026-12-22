from __future__ import annotations

import importlib.util
import pathlib
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


def load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


contracts = load_module(
    "check_workflow_contracts", ROOT / "shared" / "tools" / "check_workflow_contracts.py"
)


class WorkflowContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        (self.root / "present.md").write_text("keep this; old text", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, required, obsolete):
        errors: list[str] = []
        contracts.check_workflow_strings(errors, self.root, required, obsolete)
        return errors

    def test_missing_file_is_a_fail_line_not_a_crash(self):
        errors = self.check({"absent.md": ("x",)}, {"absent2.md": ("y",)})
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(all("missing file" in e for e in errors), errors)

    def test_required_and_obsolete_strings(self):
        errors = self.check({"present.md": ("keep this", "not here")}, {"present.md": ("old text",)})
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("not here", errors[0])
        self.assertIn("old text", errors[1])


if __name__ == "__main__":
    unittest.main()
