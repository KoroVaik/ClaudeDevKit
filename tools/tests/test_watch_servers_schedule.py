"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, Invoke-Schedule) wakes the session a project's `## schedule`
section names, checks its code word in the transcript, and tells the project's Lead when the session is not running or the
word is missing (docs/features/scheduled-wakes.md). Runs a copy of the pc-kit and dev-kit scripts in a temp folder with a
fake `claude` on PATH and a fake one-shot sender, so no real session is touched. The "lead" is this test process (its pid
is alive); the scheduled session is a second list entry with the same pid."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from watch_servers_harness import (  # noqa: E402
    FAKE_SESSIONS, FAKE_WAKE, LEAD, LEAD_SID, OLD_TIME, PLUGINS, POWERSHELL, STUB_RESTART, dev_kit_state)

SCHED = "Scheduled: Jobs"
SCHED_SID = "44444444-aaaa-bbbb-cccc-000000000004"
WAKE_TEXT = "Update the list now"


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the Watcher runs on Windows PowerShell")
class WatchServersScheduleTest(unittest.TestCase):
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
        for name, version in (("pc-kit", "1.0.0"), ("dev-kit", "0.1.78")):
            f = self.plugins / name / ".claude-plugin" / "plugin.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"name": name, "version": version}), encoding="ascii")
            os.utime(f, (OLD_TIME, OLD_TIME))
        self.project = self.tmp / "project"
        (self.project / ".claude").mkdir(parents=True)
        self.today = datetime.now().strftime("%Y-%m-%d")
        # Slot 00:00: the newest slot is always today's, so a wake is due from the first round.
        self.profile(0)
        self.state = self.tmp / "devkit-state"
        self.state.mkdir()
        with mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.state)}):
            self.registry = dev_kit_state.project_state_dir(str(self.project))
        self.projects = self.tmp / "projects" / "p1"
        self.projects.mkdir(parents=True)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        (self.bin / "claude.cmd").write_text('@if "%1"=="respawn" (echo %*>>"%~dp0respawn.txt") else type "%~dp0agents.json"\r\n',
                                            encoding="ascii")
        (self.bin / "fake_sessions.py").write_text(FAKE_SESSIONS, encoding="utf-8")
        (self.bin / "fake_wake.py").write_text(FAKE_WAKE, encoding="utf-8")
        (self.bin / "wake.cmd").write_text(f'@"{sys.executable}" "%~dp0fake_wake.py" %*\r\n', encoding="ascii")
        self.pult = self.tmp / "pult"
        (self.pult / "logs").mkdir(parents=True)
        self.lead_transcript = self.projects / f"{LEAD_SID}.jsonl"
        self.lead_transcript.write_text(
            json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}}) + "\n", encoding="utf-8")
        self.sched_transcript = self.projects / f"{SCHED_SID}.jsonl"
        self.sched_transcript.write_text("", encoding="utf-8")
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "transcripts": {LEAD: str(self.lead_transcript)}}), encoding="utf-8")
        (self.pult / "lead-versions.json").write_text(json.dumps(
            {LEAD: {"pid": os.getpid(), "started": self.started, "version": "0.1.78", "ext": {}}}), encoding="utf-8")
        (self.pult / "wake-state.json").write_text(json.dumps({"ServiceNote": True}), encoding="utf-8")
        self.config_file = self.tmp / "servers.psd1"
        self.config_file.write_text("@{ Servers = @( @{ Session = '%s'; Lead = $true; Path = '%s' } ) }\n"
                                    % (LEAD, self.project), encoding="utf-8-sig")
        self.agents(lead_live=True, sched="idle")

    def profile(self, check_min):
        (self.project / ".claude" / "dev-kit.md").write_text(
            f"## schedule\n\n- {SCHED} | daily 00:00 | word done-{{date}} | check after {check_min} min | {WAKE_TEXT}\n",
            encoding="utf-8")

    def agents(self, lead_live, sched):
        """The session list: the lead (live or its process gone) and the scheduled session (idle, busy or None = stopped)."""
        rows = [{"pid": os.getpid() if lead_live else 999999, "kind": "background", "name": LEAD, "sessionId": LEAD_SID,
                 "id": LEAD_SID[:8], "state": "idle", "status": "idle"}]
        if sched:
            rows.append({"pid": os.getpid(), "kind": "background", "name": SCHED, "sessionId": SCHED_SID,
                         "id": SCHED_SID[:8], "state": sched, "status": sched, "startedAt": 1})
        else:
            rows.append({"kind": "background", "name": SCHED, "sessionId": SCHED_SID, "id": SCHED_SID[:8],
                         "state": "stopped", "status": "stopped", "startedAt": 1})
        (self.bin / "agents.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    def answer(self, text, hours=1):
        """The scheduled session writes `text` (assistant text, `hours` after now)."""
        when = (datetime.now(timezone.utc) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        entry = {"type": "assistant", "timestamp": when, "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}
        with open(self.sched_transcript, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def run_watch(self, rounds, *extra, own_console=False):
        """own_console: a hidden console of its own (code page IBM437, as the real watcher has), not this test's."""
        env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ.get("PATH", ""),
                   RECORDS_DIR=str(self.tmp / "records"), RECORDS_CLAUDE_DIR=str(self.tmp / "claude"),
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
                        "-SessionsPy", str(self.bin / "fake_sessions.py"), *extra, "-WakeExe", str(self.bin / "wake.cmd"),
                        "-WakeCooldownSec", "0", "-ScheduleSec", "0"],
                       env=env, check=True, capture_output=True, timeout=300, **(self.hidden_console() if own_console else {}))
        log = (self.pult / "logs" / "servers.log").read_text(encoding="utf-8-sig")
        return [line.split(" ", 1)[1] for line in log.splitlines() if " " in line]

    @staticmethod
    def hidden_console():
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        return {"creationflags": subprocess.CREATE_NEW_CONSOLE, "startupinfo": si}

    def sent(self):
        """(target, text) of every message the fake sender got."""
        out = []
        f = self.bin / "wakes.jsonl"
        for line in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []):
            stdin = json.loads(line)["stdin"]
            to = re.search(r"no quotes or brackets added: (.+)", stdin).group(1)
            out.append((to, re.search(r"\nBEGIN-\S+\n(.*)\nEND-\S+\n", stdin, re.S).group(1)))
        return out

    def to_session(self):
        return [t for to, t in self.sent() if to == SCHED]

    def to_lead(self):
        return [line for to, t in self.sent() if to == LEAD for line in t.split("\n") if line.startswith("schedule")]

    # protects: Flow
    def test_idle_session_gets_the_wake_once(self):
        log = self.run_watch(3)
        self.assertEqual([f"Scheduled wake {self.today}T00:00: {WAKE_TEXT}"], self.to_session(), log)
        self.assertIn(f"SCHEDULE-WAKE {SCHED} ({self.today}T00:00)", " ".join(log))

    # protects: Flow
    def test_a_script_line_wakes_the_session_only_with_something_to_say_and_tells_the_lead_of_a_failure(self):
        # Lead's decision, 2026-12-30: the hourly check of a lead cost a turn each time and nearly always found nothing.
        said = self.project / "said.txt"
        (self.project / "look.py").write_text(
            "import pathlib, sys\np = pathlib.Path('said.txt')\nt = p.read_text(encoding='utf-8') if p.exists() else ''\n"
            "sys.exit(3) if t == 'fail' else print(t)\n", encoding="utf-8")
        profile = self.project / ".claude" / "dev-kit.md"

        def line(minutes):  # another period and command: a new line, due at once
            profile.write_text(f"## schedule\n\n- {SCHED} | every 60 min | run python look.py {minutes} | Push this:\n",
                               encoding="utf-8")

        line(1)
        self.run_watch(2)
        self.assertEqual([], self.sent())
        line(2)
        said.write_text("Лист від Google", encoding="utf-8")
        self.run_watch(3)
        (text,) = self.to_session()
        self.assertTrue(text.endswith(": Push this: Лист від Google"), text)
        line(3)
        said.write_text("fail", encoding="utf-8")
        self.run_watch(3)
        (told,) = self.to_lead()
        self.assertRegex(told, rf"^schedule: скрипт для {SCHED} не спрацював \(\S+\): exit 3$")
        self.assertEqual(1, len(self.to_session()))

    # protects: Rule
    def test_full_stop_and_hold_keep_the_wake_until_they_end(self):
        # 2026-12-21: the scheduled wake was the one Watcher start the pause file did not stop.
        stop = self.state / "autostart-stop.json"
        for block in (stop, self.pult / "hold"):
            block.write_text(json.dumps({"since": 1, "until": None, "keep": [SCHED]}), encoding="utf-8")
            self.run_watch(2)
            self.assertEqual([], self.sent())
            block.unlink()
        self.run_watch(2)
        self.assertEqual(1, len(self.to_session()))

    # protects: Rule
    def test_busy_session_keeps_the_slot_and_is_woken_when_idle(self):
        self.agents(lead_live=True, sched="busy")
        self.run_watch(2)
        self.assertEqual([], self.to_session())
        self.agents(lead_live=True, sched="idle")  # a new watcher run: the slot is still due
        self.run_watch(2)
        self.assertEqual(1, len(self.to_session()))

    # protects: Flow
    def test_slot_of_a_paused_session_wakes_it_and_is_sent_after_the_move(self):
        self.profile(600)  # the check of the code word is far off
        marker = Path(self.registry) / f"handoff-{SCHED_SID}.json"
        marker.write_text(json.dumps({"file": "pause-1.md", "saved": 1, "go": False, "paused": True, "paused_at": 1,
                                      "session": SCHED_SID}), encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual([], self.to_session(), log)
        self.assertIn(f"MOVE-WOKEN {SCHED} pause-1.md (schedule)", log)
        self.assertTrue(json.loads(marker.read_text(encoding="utf-8"))["go"])
        marker.unlink()  # moved
        self.run_watch(2)
        self.assertEqual([f"Scheduled wake {self.today}T00:00: {WAKE_TEXT}"], self.to_session())

    # protects: Rule
    def test_stopped_session_is_reported_to_the_lead_once_and_woken_when_it_runs(self):
        self.profile(600)  # the session starts well before the check delay ends: no miss
        self.agents(lead_live=True, sched=None)
        self.run_watch(3)
        self.assertEqual([], self.to_session())
        self.assertEqual([f"schedule: {SCHED} не запущена ({self.today}T00:00)"], self.to_lead())
        self.agents(lead_live=True, sched="idle")
        self.run_watch(2)
        self.assertEqual(1, len(self.to_session()))
        self.assertEqual(1, len(self.to_lead()))

    # protects: Bug
    def test_listed_session_without_pid_is_respawned_once_then_reported(self):
        # 2026-12-11: the session was listed (respawned, shown working) with no pid and got no wake; now the watcher
        # respawns it once per slot (the wake goes once it is live), and only then tells the lead it is not running.
        rows = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        rows[1].pop("pid")
        rows[1]["state"] = rows[1]["status"] = "working"
        (self.bin / "agents.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        log = self.run_watch(3)
        # Later tries are the heal's own (HEAL-TASK), as for any session Claude closed.
        self.assertEqual([f"SCHEDULE-RESPAWN {SCHED} ({self.today}T00:00) {SCHED_SID[:8]} status=working"],
                         [l for l in log if l.startswith("SCHEDULE-RESPAWN")], log)
        self.assertEqual("respawn " + SCHED_SID[:8], (self.bin / "respawn.txt").read_text(encoding="ascii").splitlines()[0].strip())
        self.assertEqual([], self.to_session())
        self.assertEqual(f"schedule: {SCHED} не запущена ({self.today}T00:00)", self.to_lead()[0])
        self.agents(lead_live=True, sched="idle")  # the respawn took
        log = self.run_watch(2)
        self.assertEqual(1, len(self.to_session()))
        self.assertEqual(1, len([l for l in log if l.startswith("SCHEDULE-RESPAWN")]), log)  # once per slot

    # protects: Bug
    def test_session_with_a_cyrillic_name_is_woken(self):
        # 2026-12-12: «Scheduled: Вакансії» was live with a pid, but the hidden console read the list as IBM437: «no entry».
        global SCHED
        old, SCHED = SCHED, "Scheduled: Вакансії"
        self.addCleanup(lambda: globals().__setitem__("SCHED", old))
        self.profile(0)
        self.agents(lead_live=True, sched="idle")
        log = self.run_watch(2, own_console=True)
        self.assertEqual([f"Scheduled wake {self.today}T00:00: {WAKE_TEXT}"], self.to_session(), log)

    # protects: Flow
    def test_missing_word_reaches_the_lead_and_the_word_does_not(self):
        self.answer("I did something else")
        self.run_watch(4)
        self.assertEqual([f"schedule missed: {SCHED} {self.today} - немає слова done-{self.today}"], self.to_lead())

    # protects: Rule
    def test_word_in_the_transcript_means_no_lead_line(self):
        self.answer(f"done-{self.today}")
        self.run_watch(4)
        self.assertEqual(1, len(self.to_session()))
        self.assertEqual([], self.to_lead())

    # protects: Rule
    def test_lead_line_waits_until_the_lead_is_live(self):
        self.agents(lead_live=False, sched="idle")
        self.run_watch(4)
        self.assertEqual(1, len(self.to_session()))  # the wake needs no lead
        self.assertEqual([], self.to_lead())
        self.agents(lead_live=True, sched="idle")
        self.run_watch(2)  # the lead is back: the held line is queued
        self.assertEqual([f"schedule missed: {SCHED} {self.today} - немає слова done-{self.today}"], self.to_lead())
        self.assertEqual(1, len(self.to_session()))

    def idle_after_slot(self, slot):
        """The scheduled session idle for 51 min, grown past its move baseline, its slot `slot` (local) woken and checked."""
        (self.project / ".claude" / "dev-kit.md").write_text(
            f"## schedule\n\n- {SCHED} | daily {slot:%H:%M} | word done-{{date}} | check after 5 min | {WAKE_TEXT}\n",
            encoding="utf-8")
        key = f"{str(self.project).lower()}|{SCHED}|{slot:%Y-%m-%dT%H:%M}"
        done = slot.timestamp() + 60
        (self.pult / "wake-state.json").write_text(json.dumps({"ServiceNote": True, "MoveBase": {SCHED_SID: -1e6},
            "Schedule": {key: {"Woke": done, "Checked": done, "Told": False, "Out": [], "Created": done}}}), encoding="utf-8")
        (self.bin / "size.txt").write_text(f"{SCHED_SID} | 200000 | 1000000 | m\n", encoding="utf-8")
        when = datetime.now(timezone.utc) - timedelta(minutes=51)
        self.sched_transcript.write_text(json.dumps({"type": "assistant", "timestamp": when.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                                     "message": {"role": "assistant", "content": "x"}}) + "\n", encoding="utf-8")
        os.utime(self.sched_transcript, (when.timestamp(), when.timestamp()))

    # protects: Flow
    def test_idle_scheduled_session_gets_the_idle_move_after_its_slot(self):
        # Owner, 2026-12-13 (Job): «Scheduled: Вакансії» grew idle to about 260k tokens; nothing sent it the idle move.
        self.idle_after_slot((datetime.now() - timedelta(hours=2)).replace(second=0, microsecond=0))
        log = self.run_watch(3)
        moves = [t for t in self.to_session() if "MOVE idle:" in t]
        self.assertEqual(1, len(moves), log)
        self.assertIn(f"handoff save --session {SCHED_SID} --file <its file name> --pause", moves[0])
        self.assertTrue(any(line.startswith(f"MOVE-ASKED {SCHED} ") for line in log), log)

    # protects: Rule
    def test_no_idle_move_shortly_before_the_next_slot(self):
        # The slot is 10 min away: a move now could still run at the wake.
        slot = (datetime.now() + timedelta(minutes=10) - timedelta(days=1)).replace(second=0, microsecond=0)
        self.idle_after_slot(slot)
        log = self.run_watch(3)
        self.assertEqual([], [t for t in self.to_session() if "MOVE idle:" in t], log)
        self.assertFalse([line for line in log if line.startswith("MOVE-ASKED ")], log)

    # protects: Rule
    def test_old_records_are_dropped(self):
        key = f"{str(self.project).lower()}|{SCHED}|2000-01-01T00:00"
        (self.pult / "wake-state.json").write_text(json.dumps({"ServiceNote": True, "Schedule": {
            key: {"Woke": 946684800.0, "Checked": 946684800.0, "Told": False, "Out": [], "Created": 946684800.0}}}), encoding="utf-8")
        self.run_watch(2)
        state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["Schedule"]
        self.assertNotIn(key, state)

    # protects: Bug
    def test_session_the_heal_just_brought_back_is_not_respawned_again_by_its_slot(self):
        # Both steps look at the session list read at the start of the round.
        self.agents(lead_live=True, sched=None)
        Path(self.registry).mkdir(parents=True, exist_ok=True)  # its registry id is not the job's, as after a /clear
        (Path(self.registry) / "sessions.json").write_text(json.dumps([{"id": "77777777-aaaa-bbbb-cccc-000000000007", "job": SCHED_SID[:8],
                                                                  "name": SCHED, "status": "active"}]), encoding="utf-8")
        (self.tmp / "free.txt").write_text("9000")
        (self.tmp / "daemon.log").write_text(f"2026-12-24T02:00:00Z [bg] bg retire {SCHED_SID[:8]}: idle [low memory]\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"PC_MEMORY_TEST_FREE": str(self.tmp / "free.txt")}):
            log = self.run_watch(1, "-MinFreeMB", "100")
        self.assertEqual(1, len([l for l in log if l.startswith("HEAL-TASK ")]), log)
        self.assertEqual(1, len((self.bin / "respawn.txt").read_text(encoding="ascii").split("respawn")) - 1, log)
        self.assertEqual([], self.to_lead())

    # protects: Bug
    def test_scheduled_session_closed_by_claude_comes_back_between_slots(self):
        # «Scheduled: Вакансії», 2026-12-24: closed on low memory, it stayed closed until its next slot.
        slot = f"{self.today}T00:00"
        self.profile(100000)
        (self.pult / "wake-state.json").write_text(json.dumps({"ServiceNote": True, "Schedule": {
            f"{str(self.project).lower()}|{SCHED}|{slot}": {"Woke": datetime.now().timestamp(), "Checked": 0,
                                                              "Created": datetime.now().timestamp(), "Out": []}}}), encoding="utf-8")
        self.agents(lead_live=True, sched=None)
        spawned, retired = (f"2026-12-24T0{n}:00:00Z [bg] bg {what} {SCHED_SID[:8]}" for n, what in
                            ((1, "spawned"), (2, "retire")))
        (self.tmp / "daemon.log").write_text(f"{spawned} (fleet)\n", encoding="utf-8")
        self.run_watch(4)
        self.assertFalse((self.bin / "respawn.txt").exists(), "stopped on purpose: no retire line")
        (self.tmp / "daemon.log").write_text(f"{spawned} (fleet)\n{retired}: idle-prompt, idle 13m [low memory, pinned]\n",
                                             encoding="utf-8")
        log = self.run_watch(3)  # the fake stays down: a fourth round is the next try
        self.assertEqual(1, len([l for l in log if l.startswith(f"HEAL-TASK {SCHED} ")]), log)
        self.assertFalse([l for l in log if l.startswith("SCHEDULE-RESPAWN")], log)

    # protects: Rule
    def test_kept_scheduled_session_comes_back_during_a_full_stop_and_is_not_woken(self):
        self.agents(lead_live=True, sched=None)
        (self.tmp / "daemon.log").write_text(
            f"2026-12-24T02:00:00Z [bg] bg retire {SCHED_SID[:8]}: idle 13m [low memory, pinned]\n", encoding="utf-8")
        for keep, heals in (([], 0), ([SCHED], 1)):
            with self.subTest(keep=keep):
                (self.state / "autostart-stop.json").write_text(json.dumps({"since": 1, "until": None, "keep": keep}),
                                                                encoding="utf-8")
                log = self.run_watch(3)
                self.assertEqual(heals, len([l for l in log if l.startswith(f"HEAL-TASK {SCHED} ")]), log)
                self.assertFalse([l for l in log if l.startswith("SCHEDULE-")], log)


if __name__ == "__main__":
    unittest.main()
