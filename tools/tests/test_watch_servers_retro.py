"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1) tells a live project lead when a retro is due: every
-RetroDueSec s one `rules-kit due --run-signals` call, each `due | ...` line becomes a lead event line, and after the
lead took a critical, report or question line the watcher stamps it with `due --project <root> --mark <reason>`.
Runs a copy of the pult and dev-kit scripts in a temp folder with a fake `claude` on PATH, a fake one-shot sender, a
fake sessions.py and a stub rules-kit retro.py (it prints due.txt and logs its calls), so no real session is touched.
The "lead" is this test process (its pid is alive)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from watch_servers_harness import (  # noqa: E402
    FAKE_SESSIONS, FAKE_WAKE, LEAD, LEAD_SID, OLD_TIME, PLUGINS, POWERSHELL, STUB_RESTART, dev_kit_state)

STUB_RETRO = r'''import json, os, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
d = Path(os.environ["TEST_DIR"])
argv = sys.argv[1:]
with open(d / "retro-calls.txt", "a", encoding="utf-8") as f:
    f.write(json.dumps(argv) + "\n")
if (d / "retro-sleep").exists():
    import time
    time.sleep(30)
if (d / "retro-fail").exists():
    print("boom")
    sys.exit(2)
if argv[:2] == ["due", "--run-signals"]:
    f = d / "due.txt"
    if f.exists():
        print(f.read_text(encoding="utf-8").strip())
'''


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the Pult watcher runs on Windows PowerShell")
class WatchServersRetroTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([POWERSHELL, "-NoProfile", "-Command",
                              f"(Get-Process -Id {os.getpid()}).StartTime.ToUniversalTime().ToString('o', "
                              "[Globalization.CultureInfo]::InvariantCulture)"],
                             check=True, capture_output=True, text=True, timeout=60)
        cls.started = out.stdout.strip()

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.plugins = self.tmp / "plugins"
        for plugin in ("pc-kit", "dev-kit"):
            shutil.copytree(PLUGINS / plugin / "scripts", self.plugins / plugin / "scripts",
                            ignore=shutil.ignore_patterns("__pycache__"))
        self.scripts = self.plugins / "pc-kit" / "scripts"
        (self.scripts / "restart-leads.ps1").write_text(STUB_RESTART, encoding="ascii")
        retro = self.plugins / "rules-kit" / "scripts"
        retro.mkdir(parents=True)
        (retro / "retro.py").write_text(STUB_RETRO, encoding="utf-8")
        for name, version in (("pc-kit", "1.0.0"),("dev-kit", "0.1.78")):
            f = self.plugins / name / ".claude-plugin" / "plugin.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"name": name, "version": version}), encoding="ascii")
            os.utime(f, (OLD_TIME, OLD_TIME))
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.state = self.tmp / "devkit-state"
        self.state.mkdir()
        with mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.state)}):
            dev_kit_state.project_state_dir(str(self.project))
        self.projects = self.tmp / "projects" / "p1"
        self.projects.mkdir(parents=True)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        (self.bin / "claude.cmd").write_text('@type "%~dp0agents.json"\r\n', encoding="ascii")
        (self.bin / "fake_sessions.py").write_text(FAKE_SESSIONS, encoding="utf-8")
        (self.bin / "fake_wake.py").write_text(FAKE_WAKE, encoding="utf-8")
        (self.bin / "wake.cmd").write_text(f'@"{sys.executable}" "%~dp0fake_wake.py" %*\r\n', encoding="ascii")
        self.pult = self.tmp / "pult"
        (self.pult / "logs").mkdir(parents=True)
        self.lead_transcript = self.projects / f"{LEAD_SID}.jsonl"
        self.lead_transcript.write_text(
            json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}}) + "\n", encoding="utf-8")
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "transcripts": {LEAD: str(self.lead_transcript)}}), encoding="utf-8")
        (self.bin / "agents.json").write_text(json.dumps(
            [{"pid": os.getpid(), "kind": "background", "name": LEAD, "sessionId": LEAD_SID, "id": LEAD_SID[:8],
              "state": "idle", "status": "idle"}]), encoding="utf-8")
        (self.pult / "lead-versions.json").write_text(json.dumps(
            {LEAD: {"pid": os.getpid(), "started": self.started, "version": "0.1.78", "ext": {}}}), encoding="utf-8")
        self.wake_state({})
        self.config_file = self.tmp / "servers.psd1"
        self.config_file.write_text("@{ Servers = @( @{ Session = '%s'; Lead = $true; Path = '%s' } ) }\n"
                                    % (LEAD, self.project), encoding="utf-8-sig")

    def wake_state(self, extra):
        (self.pult / "wake-state.json").write_text(json.dumps(dict(ServiceNote=True, **extra)), encoding="utf-8")

    def due(self, *lines):
        (self.bin / "due.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def line(self, reason, detail, root=None, folder="Proj"):
        return f"due | {folder} | {root or self.project} | {reason} | {detail}"

    def run_watch(self, rounds, *extra):
        env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ.get("PATH", ""),
                   RECORDS_DIR=str(self.tmp / "records"), RECORDS_CLAUDE_DIR=str(self.tmp / "claude"),  # never the real store
                   DEV_KIT_PROJECTS_DIR=str(self.projects.parent), DEV_KIT_STATE_DIR=str(self.state),
                   DEV_KIT_JOBS_DIR=str(self.tmp / "jobs"), DEV_KIT_USAGE_LOG=str(self.tmp / "usage"),
                   TEST_DIR=str(self.bin), TEST_CALLS_FILE=str(self.tmp / "restart-calls.txt"),
                   TEST_REAL_SESSIONS=str(self.plugins / "dev-kit" / "scripts" / "sessions.py"))
        subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(self.scripts / "watch-servers.ps1"),
                        "-Rounds", str(rounds), "-IntervalSec", "0", "-ConfigFile", str(self.config_file),
                        "-StateDir", str(self.pult), "-DevKitStateDir", str(self.state),
                        "-DaemonLog", str(self.tmp / "daemon.log"), "-DevKitDir", str(self.plugins / "dev-kit"),
                        "-RulesKitDir", str(self.plugins / "rules-kit"),
                        "-SessionsPy", str(self.bin / "fake_sessions.py"), "-WakeExe", str(self.bin / "wake.cmd"),
                        "-WakeCooldownSec", "0", *extra],
                       env=env, check=True, capture_output=True, timeout=300)
        log = (self.pult / "logs" / "servers.log").read_text(encoding="utf-8-sig")
        return [line.split(" ", 1)[1] for line in log.splitlines() if " " in line]

    def wakes(self):
        f = self.bin / "wakes.jsonl"
        return [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []

    def retro_lines(self):
        """The event lines of every message sent to the lead."""
        out = []
        for w in self.wakes():
            text = re.search(r"\nBEGIN-\S+\n(.*)\nEND-\S+\n", w["stdin"], re.S).group(1)
            out.extend(line for line in text.split("\n") if line.startswith("retro due:"))
        return out

    def retro_calls(self):
        f = self.bin / "retro-calls.txt"
        return [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []

    # protects: Flow
    def test_due_lines_reach_the_live_lead_and_critical_ones_are_marked_after_delivery(self):
        self.due(self.line("critical", "3 critical records"), self.line("report", "3 days passed"),
                 self.line("retro", "12 new records"), self.line("news", "2 line(s)"),
                 self.line("question", "fix failed twice", root=self.tmp / "other-project"))
        log = self.run_watch(2)
        self.assertEqual(["retro due: critical - 3 critical records", "retro due: report - 3 days passed",
                          "retro due: retro - 12 new records", "retro due: news - 2 line(s)"], self.retro_lines(), log)  # the other project has no live lead
        self.assertEqual([["due", "--run-signals"],
                          ["due", "--project", str(self.project), "--mark", "critical"],
                          ["due", "--project", str(self.project), "--mark", "report"]], self.retro_calls())
        self.assertIn(f"RETRO-DUE {LEAD} critical (Proj)", log)
        self.assertFalse([line for line in log if line.startswith("WARN")], log)

    # protects: Rule
    def test_the_same_line_is_not_sent_twice_on_one_day_even_after_a_watcher_restart(self):
        self.due(self.line("retro", "12 new records"))
        self.run_watch(2)
        (self.bin / "wakes.jsonl").unlink()
        self.run_watch(2)  # a new watcher run: the due script prints the line again
        self.assertEqual([], self.wakes())
        state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["RetroDue"]
        self.assertEqual(1, len(state))
        self.assertRegex(next(iter(state)), r"^retrodue\|Proj\|retro\|\d{4}-\d\d-\d\d$")

    # protects: Rule
    def test_a_line_of_an_earlier_day_is_sent_again_and_old_keys_are_dropped(self):
        self.wake_state({"RetroDue": {"retrodue|Proj|retro|2000-01-01": 946684800.0}})
        self.due(self.line("retro", "12 new records"))
        self.run_watch(2)
        self.assertEqual(["retro due: retro - 12 new records"], self.retro_lines())
        state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["RetroDue"]
        self.assertEqual(1, len(state), state)
        self.assertNotIn("retrodue|Proj|retro|2000-01-01", state)

    # protects: Rule
    def test_the_check_runs_once_per_interval(self):
        self.due(self.line("retro", "x"))
        self.run_watch(3)
        self.assertEqual(1, len([c for c in self.retro_calls() if c[1] == "--run-signals"]))

    # protects: Edge
    def test_no_live_lead_means_no_call(self):
        (self.bin / "agents.json").write_text(json.dumps(  # the lead's process is gone
            [{"pid": 999999, "kind": "background", "name": LEAD, "sessionId": LEAD_SID, "id": LEAD_SID[:8],
              "state": "idle", "status": "idle"}]), encoding="utf-8")
        self.due(self.line("critical", "x"))
        self.run_watch(2)
        self.assertEqual([], self.retro_calls())
        self.assertEqual([], self.wakes())

    # protects: Bug
    def test_failing_due_script_warns_once_and_sends_nothing(self):
        (self.bin / "retro-fail").write_text("1", encoding="ascii")
        self.due(self.line("critical", "never"))
        log = self.run_watch(3, "-RetroDueSec", "0")
        self.assertEqual(["WARN retro due failed (exit 2): boom"], [line.strip() for line in log if "retro due failed" in line], log)
        self.assertEqual([], self.wakes())

    # protects: Bug
    def test_hanging_due_script_is_stopped_at_the_time_limit(self):
        (self.bin / "retro-sleep").write_text("1", encoding="ascii")
        self.due(self.line("critical", "never"))
        log = self.run_watch(1, "-RetroDueWaitSec", "3")
        self.assertEqual(["WARN retro due failed (timed out after 3 s):"], [line.strip() for line in log if "retro due failed" in line], log)
        self.assertEqual([], self.wakes())


if __name__ == "__main__":
    unittest.main()
