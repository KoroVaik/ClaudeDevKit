"""plugins/pc-kit/scripts/trust_folder.py: marks only a folder inside ~/MyRepositories as trusted, in a throwaway home."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "pc-kit" / "scripts" / "trust_folder.py"


class TrustFolderTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.home, True)
        self.root = self.home / "MyRepositories"
        self.repo = self.root / "Ideas"
        (self.repo / ".git").mkdir(parents=True)
        self.config = self.home / ".claude.json"
        self.before = {"numStartups": 7, "note": "ідея", "projects": {"C:/other": {"hasTrustDialogAccepted": False, "x": 1}}}
        self.config.write_text(json.dumps(self.before, indent=2, ensure_ascii=False), encoding="utf-8")

    def run_script(self, path, words="створи папку Ideas"):
        env = {**os.environ, "USERPROFILE": str(self.home), "HOME": str(self.home)}
        run = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT), "--path", str(path), "--words", words],
                             capture_output=True, env=env, timeout=60)
        return run.returncode, run.stdout.decode("utf-8")

    def data(self):
        return json.loads(self.config.read_text(encoding="utf-8"))

    def test_only_the_named_folder_is_marked_and_the_rest_is_kept(self):  # Flow
        code, out = self.run_script(self.repo)
        self.assertEqual(0, code, out)
        self.before["projects"][self.repo.as_posix()] = {"hasTrustDialogAccepted": True}
        self.assertEqual(self.before, self.data())
        self.assertIn("TRUST-FOLDER", (self.home / ".claude/pc-kit/logs/servers.log").read_text(encoding="utf-8"))
        self.assertIn("ALREADY-TRUSTED", self.run_script(self.repo)[1])
        self.assertEqual([], [p.name for p in self.home.iterdir() if ".lock" in p.name or ".tmp" in p.name])

    def test_everything_outside_the_bounds_is_refused(self):  # Rule
        outside = self.home / "Elsewhere"
        (outside / ".git").mkdir(parents=True)
        inner = self.repo / "sub"
        inner.mkdir()
        worktree = self.root / "wt"
        worktree.mkdir()
        (worktree / ".git").write_text("gitdir: C:/x", encoding="utf-8")
        sibling = self.home / "MyRepositories-other"
        sibling.mkdir()
        cases = [self.root, self.home, outside, sibling, self.root / ".." / "Elsewhere", self.repo / "..", inner, worktree,
                 self.root / "missing", "Ideas"]
        if os.name == "nt":
            for name, target in (("to-outside", outside), ("to-inside", self.repo)):
                subprocess.run(["cmd", "/c", "mklink", "/J", str(self.root / name), str(target)], check=True, capture_output=True)
                cases.append(self.root / name)
        for path in cases:
            code, out = self.run_script(path)
            self.assertEqual(3, code, f"{path}: {out}")
        self.assertEqual(3, self.run_script(self.repo, " ")[0], "no words of the owner")
        self.assertEqual(self.before, self.data())

    def test_save_waits_for_a_session_that_holds_the_lock(self):  # Edge
        lock = self.home / ".claude.json.lock"
        lock.mkdir()

        def other_session():
            time.sleep(1)
            self.config.write_text(json.dumps({**self.before, "numStartups": 8}), encoding="utf-8")
            lock.rmdir()
        thread = threading.Thread(target=other_session)
        thread.start()
        code, out = self.run_script(self.repo)
        thread.join()
        self.assertEqual(0, code, out)
        self.assertEqual(8, self.data()["numStartups"], "the other session's change is kept")

    def test_broken_config_is_left_as_it_is(self):  # Edge
        self.config.write_text("{broken", encoding="utf-8")
        self.assertEqual(3, self.run_script(self.repo)[0])
        self.assertEqual("{broken", self.config.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
