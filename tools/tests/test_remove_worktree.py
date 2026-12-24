"""Removing a closed task's worktree (plugins/dev-kit/scripts/remove_worktree.py). Every repository is a temporary one."""
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "scripts"))
import remove_worktree  # noqa: E402

WINDOWS = os.name == "nt"
HOLDER = "import sys; print('ready', flush=True); sys.stdin.read()"


def delete(folder):
    def writable(function, path, _):  # git's object files are read-only
        os.chmod(path, stat.S_IWRITE)
        function(path)

    shutil.rmtree(folder, onexc=writable)


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class RemoveWorktreeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp()))
        self.addCleanup(delete, self.tmp)
        self.main = self.tmp / "repo"
        self.base = self.main / ".claude" / "worktrees"
        self.main.mkdir()
        self.git("init", "-q")
        (self.main / "sub").mkdir()
        (self.main / "sub" / "a.txt").write_text("a", encoding="utf-8")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "first")
        for name, value in (("WAIT_SECONDS", 20), ("RETRY_SECONDS", 0.05)):
            self.patch(name, value)

    def patch(self, name, value):
        patcher = mock.patch.object(remove_worktree, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.main, check=True, capture_output=True, text=True).stdout

    def worktree(self, name="task"):
        path = self.base / name
        self.git("worktree", "add", "-q", "--detach", str(path))
        return path

    def run_cmd(self, *args):
        out = io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", out):
            code = remove_worktree.main([str(arg) for arg in args])
        return code, out.getvalue()

    def sweep(self, *args):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            remove_worktree.sweep(str(self.main), *args)
        return out.getvalue()

    def hold(self, folder):
        """A process whose current folder is `folder`; returns the function that ends it."""
        child = subprocess.Popen([sys.executable, "-I", "-c", HOLDER], cwd=folder, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE)
        child.stdout.readline()

        def end():
            if child.poll() is None:
                child.communicate()

        self.addCleanup(end)
        return end

    # protects: Flow
    def test_a_clean_worktree_is_removed(self):
        path = self.worktree()
        code, out = self.run_cmd("remove", path)
        self.assertEqual(0, code, out)
        self.assertFalse(path.exists())
        self.assertNotIn("task", self.git("worktree", "list"))
        self.assertIn("swept: 0", out)

    # protects: Bug - an ending session left an empty folder that git could no longer remove
    @unittest.skipUnless(WINDOWS, "only Windows keeps a folder that is a process's current folder")
    def test_a_folder_held_for_a_moment_is_removed(self):
        path = self.worktree()
        end = self.hold(path)
        retried = threading.Event()
        real = remove_worktree.remove_empty

        def first_try_fails(folder):
            done = real(folder)
            if not retried.is_set():
                self.assertFalse(done)  # git and the first rmdir really met the holder
                retried.set()
                end()
            return done

        with mock.patch.object(remove_worktree, "remove_empty", first_try_fails):
            code, out = self.run_cmd("remove", path)
        self.assertEqual(0, code, out)
        self.assertTrue(retried.is_set())
        self.assertFalse(path.exists())

    # protects: Bug - 111 such folders had piled up
    @unittest.skipUnless(WINDOWS, "only Windows keeps a folder that is a process's current folder")
    def test_a_folder_still_held_is_swept_later(self):
        self.patch("WAIT_SECONDS", 0.2)
        path = self.worktree()
        end = self.hold(path)
        code, out = self.run_cmd("remove", path)
        self.assertEqual(0, code, out)
        self.assertIn("held: ", out)
        self.assertEqual([], list(path.iterdir()))
        end()
        self.assertIn("swept: 0", self.sweep())  # younger than an hour
        old = time.time() - 2 * remove_worktree.SWEEP_AGE_SECONDS
        os.utime(path, (old, old))
        self.assertIn("would sweep: task", self.sweep(True))
        self.assertTrue(path.exists())
        self.assertIn("swept: 1", self.sweep())
        self.assertFalse(path.exists())

    # protects: Rule
    def test_changed_files_are_kept_without_force(self):
        path = self.worktree()
        (path / "sub" / "a.txt").write_text("changed", encoding="utf-8")
        (path / "new.txt").write_text("new", encoding="utf-8")
        code, out = self.run_cmd("remove", path)
        self.assertEqual(128, code)
        self.assertIn("--force", out)
        self.assertEqual("changed", (path / "sub" / "a.txt").read_text(encoding="utf-8"))
        self.assertTrue((path / "new.txt").exists())
        self.assertEqual(0, self.run_cmd("remove", path, "--force")[0])
        self.assertFalse(path.exists())

    # protects: Rule
    def test_an_unregistered_folder_with_a_file_is_left_and_named(self):
        self.patch("SWEEP_AGE_SECONDS", 0)
        left = self.base / "left"
        (left / "deep").mkdir(parents=True)
        (left / "deep" / "work.txt").write_text("work", encoding="utf-8")
        (self.base / "empty" / "deep").mkdir(parents=True)
        registered = self.worktree()
        out = self.sweep()
        self.assertIn("left: left (1 files)", out)
        self.assertIn("swept: 1", out)
        self.assertFalse((self.base / "empty").exists())
        self.assertTrue((registered / "sub" / "a.txt").exists())
        self.assertEqual(2, self.run_cmd("remove", left)[0])
        self.assertTrue((left / "deep" / "work.txt").exists())

    # protects: Edge - a removal through a junction may delete the target's files
    def test_a_link_inside_is_refused(self):
        path, target = self.worktree(), self.tmp / "target"
        target.mkdir()
        (target / "data.txt").write_text("data", encoding="utf-8")
        link = path / "sub" / "link"
        if WINDOWS:
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
        else:
            link.symlink_to(target, target_is_directory=True)
        code, out = self.run_cmd("remove", path, "--force")
        self.assertEqual(2, code)
        self.assertIn(str(link), out)
        self.assertTrue((target / "data.txt").exists())
        self.assertTrue((path / "sub" / "a.txt").exists())

    # protects: Rule
    def test_a_path_that_is_no_task_worktree_is_refused(self):
        path = self.worktree()
        nested = self.worktree("task/nested")
        outside = self.tmp / "outside"
        outside.mkdir()
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.main)
        cases = [(self.main, "main checkout"), (outside, "neither a registered"), (self.base, "neither a registered"),
                 (path / "sub", "inside the worktree"), (path, "holds another worktree")]
        for folder, reason in cases:
            with self.subTest(folder=folder.name):
                code, out = self.run_cmd("remove", folder, "--force")
                self.assertEqual(2, code)
                self.assertIn(reason, out)
        os.chdir(nested / "sub")
        code, out = self.run_cmd("remove", nested)
        os.chdir(before)
        self.assertEqual(2, code)
        self.assertIn("current folder", out)
        for folder in (self.main, path, nested):
            self.assertTrue((folder / "sub" / "a.txt").exists())
        self.assertTrue(outside.exists())


if __name__ == "__main__":
    unittest.main()
