"""plugins/pc-kit/scripts/start-session.ps1 -TrustFolder: a refused folder starts no session; without it nothing is trusted."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "plugins" / "pc-kit" / "scripts"
POWERSHELL = shutil.which("powershell.exe")


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "Windows PowerShell script")
class StartSessionTrustTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.home, True)
        self.scripts = self.home / "scripts"
        self.scripts.mkdir()
        for name in ("start-session.ps1", "trust_folder.py"):
            shutil.copy(SCRIPTS / name, self.scripts)
        # The hard-ban gate has its own tests; here it always lets the start go on.
        (self.scripts / "resume-lib.ps1").write_text(
            "$LeadPermissionMode = 'bypassPermissions'\nfunction Get-LeadPermissionMode($p) { @{ Start = $true } }\n", encoding="ascii")
        (self.home / "bin").mkdir()
        (self.home / "bin" / "claude.cmd").write_text(
            "@echo off\r\necho %cd%>>\"%USERPROFILE%\\started.txt\"\r\necho backgrounded 1\r\n", encoding="ascii")
        (self.home / "prompt.txt").write_text("hi", encoding="utf-8")
        (self.home / ".claude.json").write_text('{"projects": {}}', encoding="utf-8")

    def start(self, folder, *extra, tail=""):
        folder.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "USERPROFILE": str(self.home), "HOME": str(self.home),
               "PATH": str(self.home / "bin") + os.pathsep + os.environ["PATH"]}
        run = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.scripts / "start-session.ps1"),
                              "-Name", "M: x", "-Path", str(folder) + tail, "-PromptFile", str(self.home / "prompt.txt"), *extra],
                             capture_output=True, env=env, timeout=60)
        trusted = list(json.loads((self.home / ".claude.json").read_text(encoding="utf-8"))["projects"])
        return run.returncode, trusted, (self.home / "started.txt").exists()

    def test_named_folder_is_trusted_and_started(self):  # Flow
        folder = self.home / "MyRepositories" / "My ideas"
        self.assertEqual((0, [folder.as_posix()], True), self.start(folder, "-TrustFolder", "папка My ideas"))

    def test_trailing_slash_after_a_space_is_no_obstacle(self):  # Edge
        folder = self.home / "MyRepositories" / "My ideas"
        self.assertEqual((0, [folder.as_posix()], True), self.start(folder, "-TrustFolder", "папка", tail="\\"))

    def test_session_starts_in_the_literal_folder(self):  # Edge
        (self.home / "MyRepositories" / "x1").mkdir(parents=True)  # what the wildcard x[1] would match
        self.start(self.home / "MyRepositories" / "x[1]", "-TrustFolder", "папка")
        self.assertTrue((self.home / "started.txt").read_text().strip().endswith("x[1]"))

    def test_refused_folder_starts_nothing(self):  # Rule
        self.assertEqual((3, [], False), self.start(self.home / "Elsewhere", "-TrustFolder", "папка"))

    def test_nothing_is_trusted_without_the_switch(self):  # Rule
        self.assertEqual((0, [], True), self.start(self.home / "MyRepositories" / "Ideas"))


if __name__ == "__main__":
    unittest.main()
