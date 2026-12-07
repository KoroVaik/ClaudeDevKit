import importlib.util
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins" / "dev-kit" / "hooks" / "push-approval.py"
SPEC = importlib.util.spec_from_file_location("push_approval", SCRIPT)
pa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pa)

PROFILE = "# dev-kit profile\n\n## project-lead\n\n| Setting | Value |\n|---|---|\n| main deploys | yes |\n"


def run(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class ParseTests(unittest.TestCase):
    def test_targets_that_update_main(self):
        for command, current in [("git push origin main", "x"), ("git push origin HEAD:main", "x"),
                                 ("git push", "main"), ("git push -u origin", "main"), ("git push --all", "x"),
                                 ("git push --mirror backup", "x"), ("git push --force other +feat:main", "x"),
                                 ("git push origin HEAD", "main"), ("git push origin refs/heads/main", "x")]:
            (folder, args), = pa.pushes(command)
            self.assertTrue(pa.updates_main(args, current), command)

    def test_targets_that_do_not(self):
        for command in ["git push origin feat", "git push", "git push origin main-fix", "git push origin HEAD"]:
            (folder, args), = pa.pushes(command)
            self.assertFalse(pa.updates_main(args, "feat"), command)

    def test_git_dash_c_and_chains(self):
        found = pa.pushes('cd x && git -C "C:/a b" push origin main; echo')
        self.assertEqual(found, [("C:/a b", ["origin", "main"])])
        self.assertEqual(pa.pushes("git log --grep push"), [])
        self.assertEqual(pa.pushes(r"git -C C:\Users\a push origin main"), [("C:/Users/a", ["origin", "main"])])
        self.assertEqual(pa.pushes('cd "C:/x y" && git push'), [("C:/x y", [])])
        self.assertEqual(pa.pushes(r"Set-Location C:\r; git push origin main")[0][0], "C:/r")

    def test_upstream_and_wildcards(self):
        self.assertTrue(pa.updates_main([], "feat", "origin/main"))
        self.assertTrue(pa.updates_main(["origin", "refs/heads/*:refs/heads/*"], "feat"))


class ScratchRepoTests(unittest.TestCase):
    """The backlog entry's cheapest test, on a real scratch repo with a bare remote."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.remote, self.repo, self.tree = base / "remote.git", base / "repo", base / "tree"
        run(base, "init", "-q", "--bare", str(self.remote))
        run(base, "init", "-q", "-b", "main", str(self.repo))
        (self.repo / ".claude").mkdir()
        (self.repo / ".claude" / "dev-kit.md").write_text(PROFILE, encoding="utf-8")
        run(self.repo, "add", ".")
        run(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init")
        run(self.repo, "remote", "add", "origin", str(self.remote))
        run(self.repo, "worktree", "add", "-q", "-b", "feat", str(self.tree))

    def tearDown(self):
        self.tmp.cleanup()

    def approve(self):
        self.assertEqual(pa.approve(["--words", "так", "--repo", str(self.repo)]), 0)

    def test_without_file_stopped(self):
        self.assertIn("no owner's approval", pa.check("git push origin main", str(self.repo)))

    def test_fresh_file_passes_once(self):
        self.approve()
        self.assertIsNone(pa.check("git push origin main", str(self.repo)))
        self.assertIsNotNone(pa.check("git push origin main", str(self.repo)))

    def test_from_worktree_stopped(self):
        self.approve()
        self.assertIn("worktree", pa.check("git push origin HEAD:main", str(self.tree)))
        self.assertIsNone(pa.check("git push origin feat", str(self.tree)))

    def test_old_file_stopped(self):
        self.approve()
        path = self.repo / ".git" / pa.FILE
        old = time.time() - 700
        os.utime(path, (old, old))
        self.assertIn("10 minutes", pa.check("git push", str(self.repo)))

    def test_other_commit_stopped(self):
        self.approve()
        run(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "more")
        self.assertIn("approved commit", pa.check("git push", str(self.repo)))

    def test_project_without_the_row_untouched(self):
        (self.repo / ".claude" / "dev-kit.md").write_text("# dev-kit profile\n", encoding="utf-8")
        self.assertIsNone(pa.check("git push origin main", str(self.repo)))

    def test_cd_into_repo_stopped(self):
        self.assertIsNotNone(pa.check('cd "%s" && git push origin main' % self.repo, self.tmp.name))

    def test_hook_process_denies(self):
        call = {"tool_input": {"command": "git push origin main"}, "cwd": str(self.repo)}
        out = subprocess.run(["python", str(SCRIPT)], input=json.dumps(call).encode(), capture_output=True)
        decision = json.loads(out.stdout.decode("utf-8"))["hookSpecificOutput"]["permissionDecision"]
        self.assertEqual(decision, "deny")


if __name__ == "__main__":
    unittest.main()
