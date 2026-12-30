"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1) does not hang on a heal or a lead restart: a HEAL
(start-servers.ps1 -Only), a HEAL-TASK (`claude respawn`) or a restart-leads.ps1 run still going after its bound
(-HealWaitSec, -LeadRestartWaitSec) is stopped with its child processes and logged, and the loop goes on. It also
removes a hold file that a crashed restart-leads.ps1 left (HOLD-STALE), and only that one.
Runs a copy of the pult scripts in a temp folder with a fake `claude` and a stub start-servers.ps1 or restart-leads.ps1,
so no real watcher, lead or Pult process is touched."""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import unittest
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

from test_watch_servers_restart import LEAD, PLUGINS, POWERSHELL, WatcherEnv, lead_said, owner_said, plugin_json

# `claude agents` prints agents.json; `claude respawn <id>` records its pid and sleeps respawn_sleep seconds.
FAKE_CLAUDE = '''import json, os, pathlib, sys, time
d = pathlib.Path(__file__).parent
if sys.argv[1:2] == ["respawn"]:
    (d / "respawn_pid").write_text(str(os.getpid()))
    s = d / "respawn_sleep"
    time.sleep(float(s.read_text()) if s.exists() else 0)
    print("respawned " + sys.argv[2])
    raise SystemExit
print((d / "agents.json").read_text())
'''

# Stands in for start-servers.ps1 -Only: records its arguments and pid, then sleeps $env:TEST_HEAL_SLEEP seconds in a
# child process (a hung `claude --bg`) and says the lead was resumed.
STUB_START = '''param([string[]]$Only, [string]$ConfigFile, [string]$StateDir, [string]$Handoff)
Add-Content -LiteralPath $env:TEST_STARTS_FILE -Value "Only=$($Only -join ',') pid=$PID"
if ($Handoff) { Add-Content -LiteralPath $env:TEST_STARTS_FILE -Value "handoff=$Handoff"; Write-Output "Started lead: $($Only -join ',')"; exit }
$s = [int]$env:TEST_HEAL_SLEEP
if ($s -gt 0) {
    $c = Start-Process -FilePath powershell.exe -ArgumentList '-NoProfile', '-Command', "Start-Sleep $s" -NoNewWindow -PassThru
    Add-Content -LiteralPath $env:TEST_STARTS_FILE -Value "child=$($c.Id)"
    $c.WaitForExit()
}
Write-Output "Resumed lead: $($Only -join ',')"
'''

TASK = "C: Task"
TASK_SID = "22222222-aaaa-bbbb-cccc-000000000002"


class AppApi(BaseHTTPRequestHandler):
    """Stands in for the Claude app's sessions API: every session has the status `status`."""
    status = "active"

    def do_GET(self):
        body = json.dumps({"response_shape": {"status": AppApi.status}}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def pid_alive(pid):
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, timeout=60)
    return str(pid) in out.stdout


def dead_pid():
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


class WatchServersHealTest(WatcherEnv, unittest.TestCase):
    def setUp(self):
        super().setUp()
        (self.scripts / "start-servers.ps1").write_text(STUB_START, encoding="ascii")
        (self.bin / "fake_claude.py").write_text(FAKE_CLAUDE, encoding="ascii")
        (self.bin / "agents.json").write_text("[]", encoding="utf-8")  # the lead is down
        self.heal_sleep = 0
        self.app_api = "http://127.0.0.1:9"
        self.free_file = None

    def env(self):
        fake = {"PC_MEMORY_TEST_FREE": str(self.free_file)} if self.free_file else {}
        return dict(super().env(), **fake, TEST_HEAL_SLEEP=str(self.heal_sleep), DEV_KIT_SESSIONS_API=self.app_api,
                    DEV_KIT_CREDENTIALS_FILE=str(self.tmp / "creds.json"))  # never the real login or API

    def run_rounds(self, rounds, heal_wait=3):
        t = time.monotonic()
        log = self.run_watch(rounds, "-HealWaitSec", str(heal_wait))
        return log, time.monotonic() - t

    def stub_lines(self):
        return self.starts()

    def hold(self):
        return self.tmp / "pult" / "hold"

    def write_hold(self, text):
        self.hold().parent.mkdir(parents=True, exist_ok=True)
        self.hold().write_text(text, encoding="utf-8")

    def test_hung_heal_is_stopped_logged_and_the_loop_goes_on(self):
        self.heal_sleep = 120
        log, took = self.run_rounds(4)
        timeouts = [l for l in log if " HEAL-TIMEOUT " in l]
        self.assertEqual(2, len(timeouts), log)  # rounds 2 and 4: the loop went on after the first one
        self.assertIn(LEAD, timeouts[0])
        self.assertLess(took, 100)
        self.assertEqual(2, len([l for l in log if " HEAL " in l]), log)
        self.assertFalse([l for l in log if "HEAL-FAILED" in l], log)
        lines = self.stub_lines()
        pids = [int(l.split("pid=")[1]) for l in lines if l.startswith("Only=")]
        children = [int(l.split("=")[1]) for l in lines if l.startswith("child=")]
        self.assertEqual(2, len(pids), lines)
        for pid in pids + children:  # the run and its child are stopped
            self.assertFalse(pid_alive(pid), pid)

    def test_heal_that_ends_in_time_passes_the_lead_name_and_is_not_a_failure(self):
        log, _ = self.run_rounds(2, heal_wait=60)
        self.assertEqual(1, len([l for l in log if " HEAL " in l]), log)
        self.assertFalse([l for l in log if "HEAL-TIMEOUT" in l or "HEAL-FAILED" in l], log)
        self.assertTrue(self.stub_lines()[0].startswith(f"Only={LEAD} pid="), self.stub_lines())

    # protects: Bug
    def test_heal_of_a_lead_with_a_handoff_marker_starts_it_fresh_with_the_handoff(self):
        # A cut move leaves the job emptied by its /clear: a resume would bring the lead back with no context.
        def handoff(*words):
            return subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                                   str(self.project), "handoff", *words],
                                  env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state), RECORDS_DIR=str(self.tmp / "records")),
                                  check=True, capture_output=True, text=True, timeout=60).stdout.strip()
        handoff("save", "--file", "handoff-1.md")
        log, _ = self.run_rounds(2, heal_wait=60)
        heals = [l for l in log if f" HEAL {LEAD} " in l]
        self.assertEqual(1, len(heals), log)
        self.assertTrue(heals[0].endswith(" handoff handoff-1.md"), heals)
        self.assertIn("handoff=handoff-1.md", self.stub_lines())
        self.assertEqual("none", handoff("status"), "the marker is cleared once the fresh lead started")

    # protects: Rule
    def test_heal_of_a_paused_lead_is_a_plain_resume_that_keeps_the_pause(self):
        # A start with the handoff would be a paid turn with nothing to do (a PC restart during the pause).
        words = [sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project", str(self.project), "handoff"]
        env = dict(os.environ, DEV_KIT_STATE_DIR=str(self.state), RECORDS_DIR=str(self.tmp / "records"))
        subprocess.run([*words, "save", "--file", "handoff-1.md"], env=env, check=True, capture_output=True, timeout=60)
        marker = next(self.state.rglob("handoff.json"))
        text = json.dumps({"file": "handoff-1.md", "saved": 1, "go": False, "paused": True, "paused_at": time.time() - 9000, "session": "x"})
        marker.write_text(text, encoding="utf-8")
        log, _ = self.run_rounds(2, heal_wait=60)
        self.assertEqual(1, len([l for l in log if l.endswith(f" HEAL {LEAD} (down for 2 rounds, try 1 of 3)")]), log)
        self.assertEqual([], [l for l in self.stub_lines() if l.startswith("handoff=")])
        self.assertEqual(text, marker.read_text(encoding="utf-8"))

    def task_closed(self):
        """An active task session of a project that the session list shows closed (no pid)."""
        folder = self.state / "proj-1"
        folder.mkdir(exist_ok=True)
        (folder / "sessions.json").write_text(json.dumps([{"id": TASK_SID, "name": TASK, "status": "active"}]),
                                              encoding="utf-8")
        (self.bin / "agents.json").write_text(json.dumps([
            {"pid": os.getpid(), "kind": "background", "name": LEAD, "sessionId": "11111111-aaaa-bbbb-cccc-000000000001",
             "id": "11111111", "state": "blocked", "status": "idle"},
            {"kind": "background", "name": TASK, "sessionId": TASK_SID, "id": "22222222", "state": "closed"}]),
            encoding="utf-8")

    def test_hung_task_respawn_is_stopped_and_logged(self):
        self.task_closed()
        (self.bin / "respawn_sleep").write_text("120")
        log, took = self.run_rounds(2)
        self.assertEqual(1, len([l for l in log if " HEAL-TASK " in l]), log)
        timeouts = [l for l in log if "HEAL-TASK-TIMEOUT" in l]
        self.assertEqual(1, len(timeouts), log)
        self.assertIn("22222222", timeouts[0])
        self.assertLess(took, 60)
        self.assertFalse(pid_alive(int((self.bin / "respawn_pid").read_text())))

    # protects: Bug
    def test_moved_task_listed_live_under_its_other_id_is_not_respawned(self):
        # A closed entry under the registry id and a live one under the job's other id: the session runs.
        self.task_closed()
        other = "33333333-aaaa-bbbb-cccc-000000000003"
        job = self.tmp / "jobs" / "33333333"
        job.mkdir(parents=True)
        (job / "state.json").write_text(json.dumps({"sessionId": other, "resumeSessionId": TASK_SID}), encoding="utf-8")
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        listed.append({"pid": os.getpid(), "kind": "background", "name": TASK, "sessionId": other, "id": "33333333",
                       "state": "blocked", "status": "idle"})
        (self.bin / "agents.json").write_text(json.dumps(listed), encoding="utf-8")
        log, _ = self.run_rounds(2)
        self.assertFalse([l for l in log if " HEAL-TASK " in l], log)

    # protects: Bug
    def test_closed_task_whose_session_id_moved_on_is_respawned_by_its_job(self):
        # Zhratva, 2026-12-07: the registry id was one the job no longer named; the closed Manager was never healed.
        self.task_closed()
        folder = self.state / "proj-1"
        (folder / "sessions.json").write_text(json.dumps([{"id": "44444444-aaaa-bbbb-cccc-000000000004", "name": TASK,
                                                           "status": "active", "job": "22222222"}]), encoding="utf-8")
        log, _ = self.run_rounds(2)
        heals = [l for l in log if " HEAL-TASK " in l]
        self.assertEqual(1, len(heals), log)
        self.assertIn("22222222", heals[0])

    def test_task_respawn_in_time_is_not_a_failure(self):
        self.task_closed()
        log, _ = self.run_rounds(2)
        self.assertEqual(1, len([l for l in log if " HEAL-TASK " in l]), log)
        self.assertFalse([l for l in log if "HEAL-TASK-TIMEOUT" in l or "HEAL-TASK-FAILED" in l], log)

    # protects: Bug
    def test_live_task_session_is_pinned_so_claude_does_not_retire_it(self):
        # Discuss: session of Job, 2026-12-15: an unpinned task session waiting on the owner was retired after 8 h.
        self.task_closed()
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        listed[1].update(pid=os.getpid(), state="blocked")
        (self.bin / "agents.json").write_text(json.dumps(listed), encoding="utf-8")
        pins = self.tmp / "pins.json"
        pins.write_text('["11111111"]', encoding="utf-8")
        self.run_watch(1, "-PinFile", str(pins))
        self.assertEqual(["11111111", "22222222"], json.loads(pins.read_text(encoding="utf-8")))

    # protects: Bug
    def test_task_retired_during_a_hold_is_told_and_healed_after_it(self):
        # Discuss: session of Job, 2026-12-15: retired during a stop-servers hold, never brought back, nobody told.
        self.task_closed()
        (self.tmp / "daemon.log").write_text("2026-12-15T13:35:01Z [bg] bg retire 22222222: settled, idle 8h\n",
                                             encoding="utf-8")
        self.write_hold("stop-servers.ps1 2000-01-01T00:00:00")
        log = self.run_watch(1, "-RetiredTellMin", "0")
        self.assertFalse([l for l in log if " HEAL-TASK " in l], log)
        self.assertEqual(1, len([l for l in log if " RETIRED-IDLE " in l and "22222222" in l]), log)
        self.hold().unlink()
        log, _ = self.run_rounds(2)
        self.assertEqual(1, len([l for l in log if " HEAL-TASK " in l]), log)

    def started_closed(self, reason="idle-prompt, idle 13m [low memory, pinned]", state="done", name="Ідеї"):
        """A session PC Service started for the owner (in no registry) that the session list shows closed."""
        folder = self.tmp / "pult" / "started"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "29ca2aad").write_text(name, encoding="utf-8")
        self.agents("idle")  # the live lead
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        listed.append({"kind": "background", "name": "(2) Ideas", "sessionId": "29ca2aad-aaaa-bbbb-cccc-000000000009",
                       "id": "29ca2aad", "state": state})
        (self.bin / "agents.json").write_text(json.dumps(listed), encoding="utf-8")
        lines = "2026-12-24T12:51:08Z [bg] bg spawned 29ca2aad (fleet)\n"
        if reason:
            lines += f"2026-12-24T13:40:50Z [bg] bg retire 29ca2aad: {reason}\n"
        (self.tmp / "daemon.log").write_text(lines, encoding="utf-8")

    def watch_started(self, rounds, *extra, free=0):
        """The lines about the started session that this run of the watcher logged."""
        (self.tmp / "pult" / "logs" / "servers.log").unlink(missing_ok=True)
        return [l for l in self.run_watch(rounds, "-MinFreeMB", str(free), *extra) if "29ca2aad" in l]

    # protects: Bug
    def test_started_session_closed_by_claude_is_brought_back(self):
        # «Ідеї», 2026-12-24: closed on low memory, in no registry, so nothing brought it back.
        for reason, state in (("idle-prompt, idle 13m [low memory, pinned]", "done"), ("settled, idle 8h", "stopped")):
            with self.subTest(reason=reason):
                self.started_closed(reason, state)
                said = self.watch_started(2)
                self.assertEqual(1, len([l for l in said if " HEAL-TASK Ідеї 29ca2aad " in l]), said)

    # protects: Rule
    def test_started_session_stopped_on_purpose_removed_or_unlisted_stays_closed(self):
        self.started_closed(reason=None, state="stopped")
        self.assertEqual([], [l for l in self.watch_started(3) if "HEAL-TASK" in l])
        self.agents("idle")  # `claude rm`: gone from the list
        self.assertEqual([], [l for l in self.watch_started(3) if "HEAL-TASK" in l])
        self.started_closed()
        shutil.rmtree(self.tmp / "pult" / "started")  # the owner's own session: on no list
        self.assertEqual([], [l for l in self.watch_started(3) if "HEAL-TASK" in l])

    # protects: Rule
    def test_started_session_comes_back_during_a_full_stop_but_not_during_a_hold(self):
        # Owner, 2026-12-29: the sessions he talks with must be reachable, also in the token-saving stop.
        self.started_closed()
        self.stop_all()
        self.assertEqual(1, len([l for l in self.watch_started(2) if "HEAL-TASK" in l]))
        (self.state / "autostart-stop.json").unlink()
        self.write_hold("stop-servers.ps1 2000-01-01T00:00:00")
        self.assertEqual([], [l for l in self.watch_started(3) if "HEAL-TASK" in l])

    # protects: Rule
    def test_pinned_task_stopped_on_purpose_stays_closed(self):
        self.task_closed()
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        listed[1]["state"] = "stopped"
        (self.bin / "agents.json").write_text(json.dumps(listed), encoding="utf-8")
        (self.tmp / "daemon.log").write_text("2026-12-24T01:37:42Z [bg] bg retire 22222222: idle-prompt, idle 8h\n"
                                             "2026-12-24T02:25:19Z [bg] bg spawned 22222222 (fleet)\n"
                                             "2026-12-24T03:00:00Z [bg] bg settled 22222222 (killed)\n", encoding="utf-8")
        pins = self.tmp / "pins.json"
        pins.write_text('["22222222"]', encoding="utf-8")
        log = self.run_watch(3, "-PinFile", str(pins))
        self.assertFalse([l for l in log if "HEAL-TASK" in l], log)

    # protects: Rule
    def test_one_session_per_round_the_one_the_owner_talks_in_first(self):
        # Several respawns at once push the PC under Claude's memory floor, and it closes them all again.
        self.task_closed()
        folder = self.state / "proj-1"
        (folder / "sessions.json").write_text(json.dumps([
            {"id": TASK_SID, "name": "M: Task", "status": "active"},
            {"id": "33333333-aaaa-bbbb-cccc-000000000003", "name": "Discuss: X", "status": "active"}]), encoding="utf-8")
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        listed.append({"kind": "background", "name": "Discuss: X", "sessionId": "33333333-aaaa-bbbb-cccc-000000000003",
                       "id": "33333333", "state": "done"})
        (self.bin / "agents.json").write_text(json.dumps(listed), encoding="utf-8")
        heals = [l for l in self.run_watch(2) if " HEAL-TASK " in l]
        self.assertEqual(["Discuss: X"], [l.split(" HEAL-TASK ")[1].split(" 3333")[0] for l in heals], heals)
        heals = [l for l in self.run_watch(3) if " HEAL-TASK " in l][1:]
        self.assertEqual(["33333333", "22222222"], [l.split(" (closed")[0][-8:] for l in heals], heals)

    # protects: Rule
    def test_all_sessions_the_memory_holds_come_back_in_the_first_round_after_a_low_memory_close(self):
        # Owner, 2026-12-30: «якось все чересчур повільно»: 8 GB were free and ten sessions came back one a minute.
        ids = {"44444444": "M: Four", "33333333": "Discuss: Three", "22222222": "M: Two"}
        (self.state / "proj-1").mkdir(exist_ok=True)
        (self.state / "proj-1" / "sessions.json").write_text(json.dumps([
            {"id": f"{sid}-aaaa-bbbb-cccc-000000000000", "name": name, "status": "active"} for sid, name in ids.items()]),
            encoding="utf-8")
        (self.bin / "agents.json").write_text(json.dumps([
            {"kind": "background", "name": LEAD, "id": "11111111", "sessionId": "11111111-aaaa-bbbb-cccc-000000000001",
             "state": "done", "startedAt": 1},
            *({"kind": "background", "name": name, "sessionId": f"{sid}-aaaa-bbbb-cccc-000000000000", "id": sid,
               "state": "done"} for sid, name in ids.items())]), encoding="utf-8")
        (self.tmp / "daemon.log").write_text("".join(
            f"2026-12-30T21:38:54Z [bg] bg retire {sid}: settled, idle 5m [low memory, pinned]\n"
            for sid in ("11111111", *ids)), encoding="utf-8")
        (self.tmp / "free.txt").write_text("1400")  # 400 MB each: the lead and two sessions, 100 MB are kept free
        self.free_file = self.tmp / "free.txt"
        log = self.run_watch(1, "-MinFreeMB", "100")
        self.assertEqual(1, len([l for l in log if f" HEAL {LEAD} " in l]), log)
        back = [l.split(" HEAL-TASK ")[1].split(" (")[0] for l in log if " HEAL-TASK " in l]
        self.assertEqual(["Discuss: Three 33333333", "M: Four 44444444"], back, log)
        self.assertEqual(1, len([l for l in log if " HEAL-WAIT M: Two 22222222 (" in l]), log)

    # protects: Rule
    def test_session_down_since_a_pc_reboot_comes_back_in_the_first_round_and_one_just_ended_after_a_second_look(self):
        # Owner, 2026-12-30: 15 GB were free after the reboot, and eight sessions waited, one a minute.
        self.started_closed(reason=None)  # its last line: spawned, days ago
        self.assertEqual([], [l for l in self.watch_started(1) if " HEAL-TASK " in l], "it may be stopping: the log tells it 2 s late")
        with open(self.tmp / "daemon.log", "a", encoding="utf-8") as log:
            log.write("[2026-12-30T20:59:06.466Z] [bg] bg adopt: adopted=5 respawned=0 dead=0\n")
        self.assertEqual([], [l for l in self.watch_started(1) if " HEAL-TASK " in l], "a restarted daemon took it over alive")
        with open(self.tmp / "daemon.log", "a", encoding="utf-8") as log:
            log.write("[2026-12-30T21:59:06.466Z] [bg] bg adopt: adopted=0 respawned=0 dead=13\n")
        self.assertEqual(1, len([l for l in self.watch_started(1) if " HEAL-TASK " in l]))

        def ended_now():
            now = datetime.now(timezone.utc)
            (self.tmp / "daemon.log").write_text(f"[{now:%Y-%m-%dT%H:%M:%S}.000Z] [bg] bg settled 29ca2aad (killed)\n", encoding="utf-8")
        ended_now()
        self.assertEqual([], [l for l in self.watch_started(1) if " HEAL-TASK " in l], "it may be moving")
        ended_now()
        self.assertEqual([], [l for l in self.watch_started(2) if " HEAL-TASK " in l], "two quick rounds do not cut the 20 s")
        ended_now()
        begun = time.monotonic()
        said = self.run_watch(3, "-GoPollSec", "1", interval=100)
        self.assertEqual(1, len([l for l in said if " HEAL-TASK " in l]), said)
        self.assertLess(time.monotonic() - begun, 90)

    # protects: Rule
    def test_full_start_holds_closed_sessions_back_for_a_short_time_only(self):
        self.started_closed()
        self.task_closed()  # its list replaces the one above: both sessions are put in it
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        listed[1].update(pid=os.getpid(), state="blocked")
        listed.append({"kind": "background", "name": "(2) Ideas", "sessionId": "29ca2aad-aaaa-bbbb-cccc-000000000009",
                       "id": "29ca2aad", "state": "done"})
        (self.bin / "agents.json").write_text(json.dumps(listed), encoding="utf-8")
        (self.tmp / "daemon.log").write_text("2026-12-24T13:40:50Z [bg] bg retire 29ca2aad: idle [low memory]\n", encoding="utf-8")
        start = subprocess.Popen([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.scripts / "start-servers.ps1")],
                                 env=dict(self.env(), TEST_HEAL_SLEEP="150"), stdout=subprocess.DEVNULL)
        self.addCleanup(lambda: subprocess.run(["taskkill", "/T", "/F", "/PID", str(start.pid)], capture_output=True))
        pins = self.tmp / "pins.json"
        pins.write_text("[]", encoding="utf-8")
        self.assertEqual([], [l for l in self.watch_started(2, "-PinFile", str(pins)) if " HEAL-TASK " in l])
        self.assertEqual(["22222222"], json.loads(pins.read_text(encoding="utf-8")), "the live one is still looked at")
        log = self.run_watch(3, "-StartHoldSec", "1")
        self.assertIsNone(start.poll())
        self.assertEqual(1, len([l for l in log if " START-LONG " in l]), log)
        self.assertEqual(1, len([l for l in log if " HEAL-TASK Ідеї 29ca2aad " in l]), log)

    # protects: Rule
    def test_next_round_comes_early_when_memory_got_free(self):
        self.started_closed()
        self.free_file = self.tmp / "free.txt"
        self.free_file.write_text("100")
        log = self.tmp / "pult" / "logs" / "servers.log"

        def free_later():
            end = time.monotonic() + 60
            while time.monotonic() < end and not (log.exists() and "HEAL-WAIT" in log.read_text(encoding="utf-8-sig")):
                time.sleep(0.2)
            self.free_file.write_text("2000")
        threading.Thread(target=free_later, daemon=True).start()
        begun = time.monotonic()
        said = self.run_watch(2, "-MinFreeMB", "300", "-GoPollSec", "1", interval=100)
        self.assertEqual(1, len([l for l in said if " HEAL-TASK " in l]), said)
        self.assertLess(time.monotonic() - begun, 90, said)

    # protects: Rule
    def test_lead_and_task_wait_for_free_memory(self):
        self.task_closed()
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        (self.bin / "agents.json").write_text(json.dumps(listed[1:]), encoding="utf-8")  # the lead is down too
        log = self.run_watch(4, "-MinFreeMB", "99999999", "-RetiredTellMin", "0")
        self.assertEqual(1, len([l for l in log if f" HEAL-WAIT {LEAD} (" in l]), log)
        self.assertFalse([l for l in log if "HEAL-WAIT-LONG" in l], log)  # the push of pc_memory.py names it
        self.assertEqual(1, len([l for l in log if f" HEAL-WAIT {TASK} 22222222 (" in l]), log)
        self.assertFalse([l for l in log if " HEAL " in l or " HEAL-TASK " in l or "GIVEUP" in l], log)

    # protects: Rule
    def test_plain_memory_check_and_its_message_stay_when_the_memory_script_is_broken(self):
        (self.scripts / "pc_memory.py").write_text("raise SystemExit(1)", encoding="utf-8")
        (self.bin / "agents.json").write_text("[]", encoding="utf-8")
        log = self.run_watch(4, "-MinFreeMB", "99999999", "-RetiredTellMin", "0")
        for word in ("HEAL-WAIT", "HEAL-WAIT-LONG"):
            self.assertEqual(1, len([l for l in log if f" {word} {LEAD} (" in l]), log)
        self.assertFalse([l for l in log if " HEAL " in l], log)

    # protects: Rule
    def test_task_waiting_after_a_pc_reboot_is_told_once(self):
        self.task_closed()  # no retire line
        log = self.run_watch(4, "-MinFreeMB", "99999999", "-RetiredTellMin", "0")
        told = [l for l in log if f" RETIRED-IDLE {TASK} 22222222 (" in l]
        self.assertEqual(1, len(told), log)
        self.assertIn("it comes back by itself once memory allows", told[0])

    # protects: Rule
    def test_lead_closed_again_on_low_memory_is_not_given_up(self):
        (self.bin / "agents.json").write_text(json.dumps([
            {"kind": "background", "name": LEAD, "id": "11111111", "sessionId": "11111111-aaaa-bbbb-cccc-000000000001",
             "state": "done", "startedAt": 1}]), encoding="utf-8")
        for reason, waits, gave_up in (("idle 13m [low memory, pinned]", 1, 0), ("settled, idle 8h", 0, 1)):
            with self.subTest(reason=reason):
                (self.tmp / "pult" / "logs" / "servers.log").unlink(missing_ok=True)
                (self.tmp / "daemon.log").write_text(f"2026-12-24T13:40:50Z [bg] bg retire 11111111: {reason}\n",
                                                     encoding="utf-8")
                log = self.run_watch(6, "-MaxHeals", "1")
                self.assertEqual(1, len([l for l in log if f" HEAL {LEAD} " in l]), log)
                self.assertEqual(waits, len([l for l in log if f" HEAL-WAIT {LEAD} (" in l and "tries in the last hour" in l]), log)
                self.assertEqual(gave_up, len([l for l in log if f" GIVEUP {LEAD} " in l]), log)

    # protects: Rule
    def test_started_session_waits_for_free_memory_and_comes_back_then(self):
        self.started_closed()
        said = self.watch_started(5, free=99999999)
        self.assertEqual(1, len([l for l in said if " HEAL-WAIT Ідеї 29ca2aad (" in l and "memory free" in l and "most used by" in l]), said)
        self.assertEqual([], [l for l in said if " HEAL-TASK " in l or "GIVEUP" in l])
        said = self.watch_started(2)
        self.assertEqual(1, len([l for l in said if " HEAL-TASK " in l]), said)

    # protects: Rule
    def test_started_session_closed_again_on_low_memory_is_not_looped_nor_given_up(self):
        self.started_closed()
        said = self.watch_started(7, "-MaxHeals", "1")
        self.assertEqual(1, len([l for l in said if " HEAL-TASK " in l]), said)
        self.assertEqual(1, len([l for l in said if " HEAL-WAIT " in l and "tries in the last hour" in l]), said)
        self.assertEqual([], [l for l in said if "GIVEUP" in l], said)

    # protects: Rule
    def test_started_session_a_registry_ended_is_the_leads_business(self):
        self.started_closed()
        folder = self.state / "proj-1"
        folder.mkdir()
        (folder / "sessions.json").write_text(json.dumps([{"id": "29ca2aad-aaaa-bbbb-cccc-000000000009", "name": "M: X",
                                                           "status": "ended"}]), encoding="utf-8")
        self.assertEqual([], [l for l in self.watch_started(3) if "HEAL-TASK" in l])

    # protects: Rule
    def test_started_session_archived_in_the_app_stays_closed(self):
        self.started_closed()
        job = self.tmp / "jobs" / "29ca2aad"
        job.mkdir(parents=True)
        (job / "state.json").write_text(json.dumps({"bridgeSessionId": "cse_x"}), encoding="utf-8")
        (self.tmp / "creds.json").write_text(json.dumps({"claudeAiOauth": {"accessToken": "tok"}}), encoding="utf-8")
        server = HTTPServer(("127.0.0.1", 0), AppApi)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.app_api = f"http://127.0.0.1:{server.server_port}"
        AppApi.status = "archived"
        said = self.watch_started(3, "-RetiredTellMin", "0")
        self.assertEqual([], [l for l in said if " HEAL-TASK " in l or "RETIRED-IDLE" in l], said)
        self.assertEqual(1, len([l for l in said if "archived in the Claude app" in l]), said)
        AppApi.status = "active"
        said = self.watch_started(2)
        self.assertEqual(1, len([l for l in said if " HEAL-TASK " in l]), said)

    # protects: Rule
    def test_live_started_session_is_pinned(self):
        self.started_closed()
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        listed[-1].update(pid=os.getpid(), state="blocked")
        (self.bin / "agents.json").write_text(json.dumps(listed), encoding="utf-8")
        pins = self.tmp / "pins.json"
        self.watch_started(1, "-PinFile", str(pins))
        self.assertEqual(["29ca2aad"], json.loads(pins.read_text(encoding="utf-8")))

    def stop_all(self, **stop):
        (self.state / "autostart-stop.json").write_text(json.dumps({"since": 1, "until": None, "keep": [], **stop}),
                                                        encoding="utf-8")

    # protects: Rule
    def test_full_stop_brings_nothing_back_but_the_kept_session(self):
        # Owner, 2026-12-21: during his full stop no session is revived, save the ones he keeps reachable.
        self.task_closed()
        listed = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        (self.bin / "agents.json").write_text(json.dumps(listed[1:]), encoding="utf-8")  # the lead is down too
        self.stop_all()
        log, _ = self.run_rounds(3)
        self.assertFalse([l for l in log if " HEAL" in l], log)
        self.assertEqual(1, len([l for l in log if " STOP-ALL on (until the owner)" in l]), log)
        self.stop_all(keep=[TASK])
        log, _ = self.run_rounds(2)
        self.assertEqual(1, len([l for l in log if " HEAL-TASK " in l]), log)
        self.assertFalse([l for l in log if " HEAL " in l], log)

    # protects: Rule
    def test_full_stop_brings_back_a_talk_with_the_owner(self):
        self.task_closed()
        for path in (self.bin / "agents.json", *self.state.glob("*/sessions.json")):
            path.write_text(path.read_text(encoding="utf-8").replace(json.dumps(TASK)[1:-1], "Discuss: x").replace(TASK, "Discuss: x"),
                            encoding="utf-8")
        self.stop_all()
        log, _ = self.run_rounds(2)
        self.assertEqual(1, len([l for l in log if " HEAL-TASK Discuss: x " in l]), log)

    # protects: Rule
    def test_full_stop_whose_time_passed_ends_and_the_lead_comes_back(self):
        self.stop_all(until=2)
        log, _ = self.run_rounds(2)
        self.assertEqual(1, len([l for l in log if " HEAL " in l]), log)
        self.assertFalse((self.state / "autostart-stop.json").exists(), log)

    def test_hold_of_a_crashed_restart_leads_run_is_removed(self):
        text = f"restart-leads.ps1 {datetime.now():%Y-%m-%dT%H:%M:%S} pid {dead_pid()}"
        self.write_hold(text)
        log, _ = self.run_rounds(1)
        self.assertFalse(self.hold().exists(), log)
        self.assertEqual(1, len([l for l in log if f"HOLD-STALE ({text})" in l]), log)
        self.assertFalse([l for l in log if "HOLD on" in l], log)

    def test_hold_whose_pid_is_now_another_process_is_removed(self):
        self.write_hold(f"restart-leads.ps1 2000-01-01T00:00:00 pid {os.getpid()}")
        log, _ = self.run_rounds(1)
        self.assertFalse(self.hold().exists(), log)
        self.assertTrue([l for l in log if "HOLD-STALE" in l], log)

    def test_hold_of_a_running_restart_leads_run_stays(self):
        self.write_hold(f"restart-leads.ps1 {datetime.now():%Y-%m-%dT%H:%M:%S} pid {os.getpid()}")
        log, _ = self.run_rounds(2)
        self.assertTrue(self.hold().exists())
        self.assertTrue([l for l in log if "HOLD on" in l], log)
        self.assertFalse([l for l in log if "HOLD-STALE" in l or " HEAL " in l], log)

    def test_hold_of_stop_servers_and_one_with_no_pid_stay(self):
        for text in ("stop-servers.ps1 2000-01-01T00:00:00", "restart-leads.ps1 2000-01-01T00:00:00"):
            with self.subTest(text=text):
                self.write_hold(text)
                log, _ = self.run_rounds(1)
                self.assertTrue(self.hold().exists())
                self.assertFalse([l for l in log if "HOLD-STALE" in l], log)

    def test_once_leaves_a_stale_hold(self):
        self.write_hold(f"restart-leads.ps1 2000-01-01T00:00:00 pid {dead_pid()}")
        subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(self.scripts / "watch-servers.ps1"), "-Once", "-ConfigFile", str(self.config),
                        "-StateDir", str(self.tmp / "pult"), "-DevKitStateDir", str(self.state),
                        "-DaemonLog", str(self.tmp / "daemon.log"), "-DevKitDir", str(self.plugins / "dev-kit")],
                       env=self.env(), check=True, capture_output=True, timeout=240)
        self.assertTrue(self.hold().exists())

    def test_restart_leads_names_its_pid_in_the_hold(self):
        shutil.copy(PLUGINS / "pc-kit" / "scripts" / "restart-leads.ps1", self.scripts / "restart-leads.ps1")
        (self.scripts / "start-servers.ps1").write_text("param()\n", encoding="ascii")  # leaves the hold in place
        subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(self.scripts / "restart-leads.ps1"), "-Name", LEAD, "-ConfigFile", str(self.config),
                        "-StateDir", str(self.tmp / "pult")],
                       env=self.env(), capture_output=True, timeout=240)
        text = self.hold().read_text(encoding="utf-8-sig").strip()
        self.assertRegex(text, r"^restart-leads\.ps1 \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d pid \d+$")


# Stands in for restart-leads.ps1: writes the hold with its pid as the real one does, records its pid, then sleeps
# $env:TEST_RESTART_SLEEP seconds in a child process (a hung `claude stop` or start) and says the lead was resumed.
STUB_RESTART_HANG = '''param($Name, $Ready, $ConfigFile, $StateDir)
New-Item -ItemType Directory -Force $StateDir | Out-Null
Set-Content -LiteralPath (Join-Path $StateDir 'hold') -Encoding UTF8 -Value "restart-leads.ps1 $(Get-Date -Format s) pid $PID"
Add-Content -LiteralPath $env:TEST_CALLS_FILE -Value "Name=$Name pid=$PID"
$s = [int]$env:TEST_RESTART_SLEEP
if ($s -gt 0) {
    $c = Start-Process -FilePath powershell.exe -ArgumentList '-NoProfile', '-Command', "Start-Sleep $s" -NoNewWindow -PassThru
    Add-Content -LiteralPath $env:TEST_CALLS_FILE -Value "child=$($c.Id)"
    $c.WaitForExit()
}
Remove-Item -LiteralPath (Join-Path $StateDir 'hold') -Force
Write-Output "Resumed lead: $($Name -join ',')"
'''


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the Pult watcher runs on Windows PowerShell")
class WatchServersRestartTimeoutTest(WatcherEnv, unittest.TestCase):
    """An idle lead stale in an extension (web-kit 1.0.0 -> 1.1.0, a critical release, in round 2) is restarted through
    the stub."""

    def setUp(self):
        super().setUp()
        (self.scripts / "restart-leads.ps1").write_text(STUB_RESTART_HANG, encoding="ascii")
        self.releases({"1.1.0": "critical"}, "web-kit")
        self.lead_chat(owner_said("go", 60), lead_said("Done."))  # a quiet lead: a critical release restarts it at once
        self.plan({2: [{"path": str(self.plugins / "web-kit" / ".claude-plugin" / "plugin.json"),
                        "write": plugin_json("1.1.0")}]})
        self.restart_sleep = 0

    def env(self):
        return dict(super().env(), TEST_RESTART_SLEEP=str(self.restart_sleep))

    def hold(self):
        return self.tmp / "pult" / "hold"

    # protects: Bug
    def test_hung_restart_is_stopped_its_hold_removed_and_the_loop_goes_on(self):
        self.restart_sleep = 120
        t = time.monotonic()
        log = self.run_watch(4, "-LeadRestartWaitSec", "3")
        took = time.monotonic() - t
        self.assertLess(took, 100)
        self.assertEqual(4, self.claude_calls(), "the watcher must go on with its rounds")
        timeouts = [l for l in log if " RESTART-LEAD-TIMEOUT " in l]
        self.assertEqual(1, len(timeouts), log)  # a failed restart is not tried again on the same versions
        self.assertIn(f"RESTART-LEAD-TIMEOUT {LEAD} (no end in 3 s, stopped)", timeouts[0])
        self.assertFalse(self.hold().exists())
        self.assertEqual(1, len([l for l in log if " HOLD-STALE " in l]), log)
        self.assertFalse([l for l in log if "RESTART-LEAD-FAILED" in l], log)
        calls = self.restart_calls()
        pids = [int(l.split("pid=")[1]) for l in calls if l.startswith("Name=")]
        children = [int(l.split("=")[1]) for l in calls if l.startswith("child=")]
        self.assertEqual(1, len(pids), calls)
        self.assertTrue(calls[0].startswith(f"Name={LEAD} pid="), calls)
        for pid in pids + children:  # the run and its child are stopped
            self.assertFalse(pid_alive(pid), pid)

    # protects: Flow
    def test_restart_that_ends_in_time_is_not_a_failure(self):
        log = self.run_watch(3, "-LeadRestartWaitSec", "60")
        self.assertEqual(1, len([l for l in log if f" RESTART-LEAD {LEAD} " in l]), log)
        self.assertFalse([l for l in log if "RESTART-LEAD-TIMEOUT" in l or "RESTART-LEAD-FAILED" in l
                          or "HOLD-STALE" in l], log)
        self.assertFalse(self.hold().exists())


if __name__ == "__main__":
    unittest.main()
