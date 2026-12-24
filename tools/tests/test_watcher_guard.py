"""The Watcher's own safety (docs/features/start-leads-at-logon-and-heal-them.md): the tree stop of a timed-out run (pc-kit proc-lib.ps1,
Select-ProcessTreeIds) takes only true descendants, so a reused parent pid never takes the Watcher along, and the
guard (ensure-watcher.ps1 -DryRun) decides start, ok and stale right. Fake process lists only: no real process is
stopped or started."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT / "tools" / "tests"), str(ROOT / "plugins" / "dev-kit" / "scripts")]
import compact_pause  # noqa: E402
import watch_servers_harness  # noqa: E402

SCRIPTS = ROOT / "plugins" / "pc-kit" / "scripts"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")


def ps(script, *args):
    out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script, *args],
                         check=True, capture_output=True, text=True, timeout=120)
    return out.stdout.strip()


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the pc-kit scripts run on Windows PowerShell")
class TreeSelectTest(unittest.TestCase):
    def select(self, procs, root, keep=()):
        rows = "; ".join(
            f"[pscustomobject]@{{ ProcessId = {p}; ParentProcessId = {par}; CreationDate = $t0.AddSeconds({t}); "
            f"CommandLine = '{cmd}' }}" for p, par, t, cmd in procs)
        keep_text = ",".join(str(k) for k in keep) or ""
        script = (f". '{SCRIPTS / 'proc-lib.ps1'}'; $t0 = Get-Date '2026-12-11T19:00:00'; $all = @({rows}); "
                  f"(Select-ProcessTreeIds $all {root} @({keep_text})) -join ','")
        text = ps(script)
        return [int(x) for x in text.split(",") if x]

    # protects: Bug
    def test_a_process_older_than_the_root_is_not_its_child(self):
        # 500 is the watcher a dead old watcher (pid 100 then) started; 100 is now a timed-out run's pid.
        procs = [(100, 1, 10, "claude.exe"), (500, 100, 5, "powershell.exe -File watch-servers.ps1"),
                 (300, 100, 20, "node.exe"), (400, 300, 25, "cmd.exe"), (600, 500, 30, "python.exe")]
        self.assertEqual([100, 300, 400], self.select(procs, 100))

    # protects: Rule
    def test_kept_ids_and_long_lived_servers_are_not_stopped(self):
        procs = [(100, 1, 10, "claude.exe"), (200, 100, 20, "powershell.exe"),
                 (300, 100, 20, "claude.exe remote-control --x"), (310, 300, 21, "node.exe"), (400, 100, 22, "node.exe")]
        self.assertEqual([100, 400], self.select(procs, 100, keep=(200,)))

    # protects: Edge
    def test_a_root_missing_from_the_list_is_stopped_alone(self):
        procs = [(300, 100, 20, "node.exe")]
        self.assertEqual([100], self.select(procs, 100))


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the pc-kit scripts run on Windows PowerShell")
class EnsureWatcherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.state = self.tmp / "pc-kit"
        self.state.mkdir()
        self.procs = self.tmp / "procs.json"

    def run_guard(self, procs, state_age_min=None):
        self.procs.write_text(json.dumps(procs), encoding="utf-8")
        if state_age_min is not None:
            f = self.state / "wake-state.json"
            f.write_text("{}", encoding="ascii")
            t = time.time() - state_age_min * 60
            os.utime(f, (t, t))
        out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                              str(SCRIPTS / "ensure-watcher.ps1"), "-DryRun", "-StateDir", str(self.state),
                              "-ProcessFile", str(self.procs)], check=True, capture_output=True, text=True, timeout=120)
        return out.stdout.strip()

    @staticmethod
    def watcher(pid, extra=""):
        return {"ProcessId": pid, "Name": "powershell.exe",
                "CommandLine": f'powershell.exe -NoProfile -File "C:\\p\\watch-servers.ps1"{extra}'}

    # protects: Flow
    def test_no_watcher_is_started(self):
        self.assertEqual("start", self.run_guard([{"ProcessId": 7, "Name": "claude.exe", "CommandLine": "claude"}], 1))

    # protects: Rule
    def test_a_test_run_does_not_count_as_the_watcher(self):
        self.assertEqual("start", self.run_guard([self.watcher(8, " -Rounds 6"), self.watcher(9, " -Once")], 1))

    # protects: Flow
    def test_a_running_watcher_with_fresh_state_is_left(self):
        self.assertEqual("ok 42", self.run_guard([self.watcher(42)], 1))

    # protects: Rule
    def test_a_silent_watcher_is_reported_once_per_stale_period(self):
        out = self.run_guard([self.watcher(42)], 30)
        self.assertRegex(out, r"^stale 42 \d{4}-\d\d-\d\dT")
        since = out.split(" ", 2)[2]
        (self.state / "guard-state.json").write_text(json.dumps({"pid": 42, "since": since}), encoding="ascii")
        self.assertEqual(f"stale-logged 42 {since}", self.run_guard([self.watcher(42)]))


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the pc-kit scripts run on Windows PowerShell")
class QuietWatcherTest(watch_servers_harness.WatchServersWakeHarness):
    # protects: Bug - a round with nothing to save left no sign of life, so a live Watcher counted as dead and a
    # paused session's next message ran in its old chat (2026-12-24)
    def test_a_quiet_round_is_a_sign_of_life_and_a_dead_watcher_is_not(self):
        self.agents()
        self.run_watch(2)  # the first rounds save what they learn
        claude = self.tmp / "claude-home"
        claude.mkdir()
        state = self.pult.rename(claude / "pc-kit")
        self.pult = state
        old = time.time() - 1200

        def age():
            for file in state.iterdir():
                if file.is_file():
                    os.utime(file, (old, old))

        def ready():
            with mock.patch.dict(os.environ, {"AUTOSTART_CLAUDE_DIR": str(claude)}):
                return compact_pause.watcher_ready()

        age()
        self.assertFalse(ready())
        self.run_watch(1)
        fresh = [f.name for f in state.iterdir() if f.is_file() and f.stat().st_mtime > old + 600]
        self.assertEqual(["heartbeat"], fresh)
        self.assertTrue(ready())
        age()
        self.assertFalse(ready())


if __name__ == "__main__":
    unittest.main()
