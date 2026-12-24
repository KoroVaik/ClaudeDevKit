"""tools/release-number.py: a branch's taken plugin version gets the next free number, a free one stays."""
import importlib.util
import json
import shutil
import subprocess
import sys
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


class UncommittedMergeTest(unittest.TestCase):
    """The real script in a real repository where main is merged into the branch and the merge is not committed."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")
        self.write("dev-kit", "0.1.1", [("0.1.1", "old")])
        self.write("pc-kit", "0.2.1", [("0.2.1", "old")])
        self.commit()
        self.git("branch", "work")

    def git(self, *args, ok=(0,)):
        done = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True)
        self.assertIn(done.returncode, ok, done.stdout + done.stderr)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def write(self, name, version, marks):
        """marks: (version, reason) pairs, written as text so that one number may stand twice."""
        folder = self.root / "plugins" / name
        (folder / ".claude-plugin").mkdir(parents=True, exist_ok=True)
        (folder / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": name, "version": version}, indent=2) + "\n", encoding="utf-8")
        lines = ",\n".join(f'  "{number}": ' + json.dumps({**MARK, "reason": reason}) for number, reason in marks)
        (folder / "releases.json").write_text("{\n" + lines + "\n}\n", encoding="utf-8")

    def merge_main(self, branch_version, main_version, resolved):
        """The branch bumped dev-kit only; main bumped both plugins. Leaves the resolved merge uncommitted."""
        self.write("dev-kit", main_version, [("0.1.1", "old"), (main_version, "main")])
        self.write("pc-kit", "0.2.2", [("0.2.1", "old"), ("0.2.2", "main")])
        self.commit()
        self.git("checkout", "-q", "work")
        self.write("dev-kit", branch_version, [("0.1.1", "old"), (branch_version, "branch")])
        self.commit()
        self.git("merge", "--no-commit", "--no-ff", "main", ok=(0, 1))
        self.git("rev-parse", "--verify", "MERGE_HEAD")
        self.write("dev-kit", *resolved)
        self.git("add", "-A")

    def run_script(self):
        done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT), "--root", str(self.root)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.splitlines()

    def state(self, name):
        folder = self.root / "plugins" / name
        version = json.loads((folder / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        marks = json.loads((folder / "releases.json").read_text(encoding="utf-8"))
        return version, {number: mark["reason"] for number, mark in marks.items()}

    # protects: Rule - a plugin only main bumped keeps main's number while the merge is uncommitted
    def test_plugin_only_main_bumped_stays(self):
        self.merge_main("0.1.3", "0.1.2", ("0.1.3", [("0.1.1", "old"), ("0.1.2", "main"), ("0.1.3", "branch")]))
        self.assertEqual(self.run_script(), [])
        self.assertEqual(self.state("pc-kit"), ("0.2.2", {"0.2.1": "old", "0.2.2": "main"}))

    # protects: Rule - a real clash is found in the uncommitted merge, and main's mark keeps its number
    def test_same_number_on_both_sides_is_renumbered(self):
        self.merge_main("0.1.2", "0.1.2", ("0.1.2", [("0.1.1", "old"), ("0.1.2", "main"), ("0.1.2", "branch")]))
        self.assertEqual(self.run_script(), ["dev-kit: 0.1.2 -> 0.1.3"])
        self.assertEqual(self.state("dev-kit"), ("0.1.3", {"0.1.1": "old", "0.1.2": "main", "0.1.3": "branch"}))

    # protects: Edge - the conflict was resolved to main's higher number; the branch's own mark moves, not main's
    def test_main_ahead_moves_the_branch_mark(self):
        self.merge_main("0.1.2", "0.1.3", ("0.1.3", [("0.1.1", "old"), ("0.1.2", "branch"), ("0.1.3", "main")]))
        self.assertEqual(self.run_script(), ["dev-kit: 0.1.3 -> 0.1.4"])
        self.assertEqual(self.state("dev-kit"), ("0.1.4", {"0.1.1": "old", "0.1.4": "branch", "0.1.3": "main"}))


if __name__ == "__main__":
    unittest.main()
