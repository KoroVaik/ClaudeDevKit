"""tools/release-number.py: a branch's taken plugin version gets the next free number, a free one stays."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "release-number.py"
spec = importlib.util.spec_from_file_location("release_number", SCRIPT)
release_number = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release_number)

MARK = {"kind": "routine", "date": "2026-12-10", "reason": "x"}


class RenumberTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.base = {}
        self.fork = {}

    def run_renumber(self):
        return release_number.renumber(self.root, self.base.get, self.fork.get)

    def plugin(self, name, branch_version, branch_marks, base_version, base_marks, fork_version="0.0.1"):
        self.fork[f"plugins/{name}/.claude-plugin/plugin.json"] = json.dumps({"name": name, "version": fork_version})
        folder = self.root / "plugins" / name
        (folder / ".claude-plugin").mkdir(parents=True)
        (folder / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": name, "version": branch_version}, indent=2), encoding="utf-8")
        (folder / "releases.json").write_text(json.dumps(branch_marks, indent=2), encoding="utf-8")
        self.base[f"plugins/{name}/.claude-plugin/plugin.json"] = json.dumps({"name": name, "version": base_version})
        self.base[f"plugins/{name}/releases.json"] = json.dumps(base_marks)

    def state(self, name):
        folder = self.root / "plugins" / name
        version = json.loads((folder / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        return version, list(json.loads((folder / "releases.json").read_text(encoding="utf-8")))

    # protects: Rule - two branches bumped to the same number; the later merge takes the next free one
    def test_taken_number_is_renumbered_in_both_files(self):
        self.plugin("dev-kit", "0.1.219", {"0.1.218": MARK, "0.1.219": MARK},
                    "0.1.219", {"0.1.218": MARK, "0.1.219": MARK})
        changes = self.run_renumber()
        self.assertEqual(changes, [("dev-kit", "0.1.219", "0.1.220")])
        self.assertEqual(self.state("dev-kit"), ("0.1.220", ["0.1.218", "0.1.220"]))

    # protects: Rule - a free number above main's stays as the Manager set it
    def test_free_number_stays(self):
        self.plugin("pc-kit", "0.2.6", {"0.2.5": MARK, "0.2.6": MARK}, "0.2.5", {"0.2.5": MARK})
        self.assertEqual(self.run_renumber(), [])
        self.assertEqual(self.state("pc-kit"), ("0.2.6", ["0.2.5", "0.2.6"]))

    # protects: Edge - a plugin the branch did not bump is left alone though main moved on
    def test_unbumped_plugin_stays(self):
        self.plugin("rules-kit", "0.3.1", {"0.3.1": MARK}, "0.3.2", {"0.3.1": MARK, "0.3.2": MARK}, fork_version="0.3.1")
        self.assertEqual(self.run_renumber(), [])
        self.assertEqual(self.state("rules-kit"), ("0.3.1", ["0.3.1"]))

    # protects: Edge - main already moved past the branch's number
    def test_number_below_main_is_renumbered_above_main(self):
        self.plugin("web-kit", "1.0.3", {"1.0.3": MARK}, "1.0.5", {"1.0.4": MARK, "1.0.5": MARK})
        self.assertEqual(self.run_renumber(), [("web-kit", "1.0.3", "1.0.6")])
        self.assertEqual(self.state("web-kit"), ("1.0.6", ["1.0.6"]))


if __name__ == "__main__":
    unittest.main()
