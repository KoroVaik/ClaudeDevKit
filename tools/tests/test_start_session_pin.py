"""plugins/pc-kit/scripts/start-session.ps1 pins the session it starts, so Claude does not close it while it waits, and
lists it for the watcher, which brings it back when Claude closes it all the same."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "pc-kit" / "scripts" / "start-session.ps1"
POWERSHELL = shutil.which("powershell.exe")


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "Windows PowerShell script")
class StartSessionPinTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.home, True)
        shutil.copy(SCRIPT, self.home)
        shutil.copy(SCRIPT.with_name("state-lib.ps1"), self.home)
        # The hard-ban gate has its own tests; here it always lets the start go on.
        (self.home / "resume-lib.ps1").write_text(
            "$LeadPermissionMode = 'bypassPermissions'\nfunction Get-LeadPermissionMode($p) { @{ Start = $true } }\n", encoding="ascii")
        (self.home / "prompt.txt").write_text("hi", encoding="utf-8")
        self.pins = self.home / ".claude" / "jobs" / "pins.json"
        self.pins.parent.mkdir(parents=True)
        self.started = self.home / ".claude" / "pc-kit" / "started"

    def start(self, said="backgrounded \u00b7 29ca2aad \u00b7 deadbeef", code=0):
        (self.home / "said.txt").write_text(said + "\n", encoding="utf-8")
        (self.home / "claude.cmd").write_text(f'@type "%USERPROFILE%\\said.txt"\r\n@exit /b {code}\r\n', encoding="ascii")
        return self.run_script("-Path", str(self.home), "-PromptFile", str(self.home / "prompt.txt"))

    def run_script(self, *words):
        env = {**os.environ, "USERPROFILE": str(self.home), "HOME": str(self.home),
               "PATH": str(self.home) + os.pathsep + os.environ["PATH"]}
        run = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.home / "start-session.ps1"),
                              "-Name", "Ідеї", *words],
                             capture_output=True, env=env, timeout=60)
        return run.returncode, run.stdout.decode("utf-8", "replace")

    def test_started_session_is_pinned_and_other_pins_stay(self):  # Bug: a session started for the owner was closed after 8 h
        self.pins.write_text('["11111111","22222222"]', encoding="utf-8")
        code, out = self.start()
        self.assertEqual((0, ["11111111", "22222222", "29ca2aad"]), (code, json.loads(self.pins.read_bytes())))
        self.assertNotIn("NOT-PINNED", out)

    def test_started_session_is_listed_for_the_watcher(self):  # Bug: «Ідеї» was in no list, so nothing brought it back
        self.start()
        self.assertEqual({"29ca2aad": "Ідеї"}, {f.name: f.read_text(encoding="utf-8") for f in self.started.iterdir()})

    def test_running_session_is_put_on_the_lists_and_taken_off(self):  # Rule
        code, _ = self.run_script("-KeepId", "29ca2aad")
        self.assertEqual((0, "Ідеї", ["29ca2aad"]), (code, (self.started / "29ca2aad").read_text(encoding="utf-8"),
                                                       json.loads(self.pins.read_bytes())))
        code, _ = self.run_script("-DropId", "29ca2aad")
        self.assertEqual((0, []), (code, list(self.started.iterdir())))

    # protects: Contract
    def test_queued_session_starts_later_through_the_same_script(self):
        shutil.copy(SCRIPT.with_name("pc_memory.py"), self.home)
        free = self.home / "free.txt"
        with mock.patch.dict(os.environ, {"PC_MEMORY_DIR": str(self.home / "memory"), "PC_MEMORY_TEST_FREE": str(free),
                                          "PC_MEMORY_SESSIONS_DIR": str(self.home / "none"), "PC_MEMORY_SESSIONS_PY": str(self.home / "no.py"),
                                          "PC_MEMORY_MIN_FREE_MB": "1500"}):
            free.write_text("1600")
            code, out = self.start()
            self.assertEqual((0, True, False), (code, "QUEUED Ідеї" in out, self.started.exists()), out)
            free.write_text("9000")
            env = {**os.environ, "USERPROFILE": str(self.home), "HOME": str(self.home),
                   "PATH": str(self.home) + os.pathsep + os.environ["PATH"]}
            subprocess.run([sys.executable, "-X", "utf8", str(self.home / "pc_memory.py"), "serve"], env=env, timeout=120, check=True)
            log = (self.home / "memory" / "memory.log").read_text(encoding="utf-8")
            self.assertEqual({"29ca2aad": "Ідеї"}, {f.name: f.read_text(encoding="utf-8") for f in self.started.iterdir()}, log)

    def test_first_pin_makes_the_list(self):  # Edge
        self.start("\x1b[2mbackgrounded\x1b[0m \u00b7 \x1b[36m29ca2aad\x1b[0m \u00b7 Ideas")
        self.assertEqual(["29ca2aad"], json.loads(self.pins.read_bytes()))

    def test_unreadable_list_is_left_alone_and_said(self):  # Rule
        for broken in ("", '["11111111"'):
            self.pins.write_text(broken, encoding="utf-8")
            code, out = self.start()
            self.assertEqual((0, broken), (code, self.pins.read_text(encoding="utf-8")))
            self.assertIn("NOT-PINNED", out)

    def test_output_without_an_id_is_said(self):  # Edge
        code, out = self.start("backgrounded \u00b7 Ideas deadbeef")
        self.assertEqual((0, False), (code, self.pins.exists()))
        self.assertIn("NOT-PINNED", out)

    def test_failed_start_pins_nothing(self):  # Rule
        code, _ = self.start("no login", 1)
        self.assertEqual((1, False, False), (code, self.pins.exists(), self.started.exists()))


if __name__ == "__main__":
    unittest.main()
