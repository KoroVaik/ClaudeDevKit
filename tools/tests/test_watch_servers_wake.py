"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1) wakes PC Service and the project leads by a cross-session message
only when something needs them (the wakes in its header). Runs a copy of the pult and dev-kit scripts in a temp folder
with a fake `claude` on PATH (the session list), a fake one-shot sender (-WakeExe: records its stdin and arguments,
prints a json result and, when told to, writes the event id into the target's transcript as a delivered message; a
phone push is such a message to a relay session too), a
fake sessions.py (-SessionsPy: `check` prints a file's lines not marked yet, `mark` records, `size` prints a file; the
rest goes to the real one) and a stub restart-leads.ps1, so no real session, watcher or `claude` is touched. The "lead"
is this test process (its pid is alive)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent.parent
PLUGINS = ROOT / "plugins"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
sys.path.insert(0, str(PLUGINS / "dev-kit" / "scripts"))
import dev_kit_state  # noqa: E402

LEAD_QUIET = ('This turn: no text before or between tool calls, in any language; only the final message your rules allow'
              ' (a launch line or the restart line is fine).')
LEAD = "L: Lead"
LEAD_SID = "11111111-aaaa-bbbb-cccc-000000000001"
TASK = "22222222-aaaa-bbbb-cccc-000000000002"
PULT_SID = "33333333-aaaa-bbbb-cccc-000000000003"
HUB = "PC Service"  # the hub session's name (servers.psd1) and the watcher's target key for it
SERVER = "Srv-wake-test-7f3a"  # a server row no real process matches
OLD_TIME = 946684800  # 2000-01-01: every plugin.json is older than the "lead" process
STALE_KEY = "2026-11-20T09:00:00.000Z"
STALE_LINE = f"stale | C: task | {TASK} | waiting 25 min | {STALE_KEY}"

FAKE_SESSIONS = r'''import json, os, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")  # as the real sessions.py
d = Path(os.environ["TEST_DIR"])
argv = sys.argv[1:]
with open(d / "sessions-calls.txt", "a", encoding="utf-8") as f:
    f.write(json.dumps(argv) + "\n")
words = argv[2:] if argv[:1] == ["--project"] else argv
marks = d / "marks.txt"
done = marks.read_text(encoding="utf-8").splitlines() if marks.exists() else []
if words[0] == "check":
    f = d / "check.txt"
    for line in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []):
        p = [x.strip() for x in line.split(" | ")]
        if f"{p[0]}|{p[2]}|{p[-1]}" not in done:
            print(line)
elif words[0] == "mark":
    a = dict(zip(words[1::2], words[2::2]))
    with open(marks, "a", encoding="utf-8") as f:
        f.write(f"{a['--kind']}|{a.get('--id', '-')}|{a['--key']}\n")
    print("marked")
elif words[0] == "size":
    f = d / "size.txt"
    if f.exists():
        print(f.read_text(encoding="utf-8").strip())
elif words[0] == "mail":  # the mailbox contract (docs/tech/project-lead.md, "Mailbox"): mail-due.txt holds its JSON lines
    f, closed = d / "mail-due.txt", d / "mail-done.txt"
    due = [json.loads(x) for x in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []) if x.strip()]
    gone = set(closed.read_text(encoding="utf-8").split()) if closed.exists() else set()
    if words[1] == "due":
        for o in due:
            if not gone & set(o["ids"]):
                print(json.dumps(o, ensure_ascii=False))
        nxt = d / "mail-next.txt"  # its `next-due <epoch>` line, when present
        if nxt.exists():
            print(nxt.read_text(encoding="utf-8").strip())
    elif words[1] == "late":  # mail-late.txt holds its JSON lines; a key marked by late-mark is not printed again
        f, marked = d / "mail-late.txt", d / "mail-late-marks.txt"
        seen = marked.read_text(encoding="utf-8").splitlines() if marked.exists() else []
        for x in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []):
            o = json.loads(x)
            if f"{o['to_id']}|{o['key']}" not in seen:
                print(json.dumps(o, ensure_ascii=False))
    elif words[1] == "late-mark":
        a = dict(zip(words[2::2], words[3::2]))
        with open(d / "mail-late-marks.txt", "a", encoding="utf-8") as out:
            out.write(f"{a['--id']}|{a['--key']}\n")
    elif words[1] == "ids":  # mail-ids.txt, when present, says which letters still wait
        ids = d / "mail-ids.txt"
        print("\n".join(ids.read_text(encoding="utf-8").split() if ids.exists()
                        else [i for o in due for i in o["ids"] if i not in gone]))
    elif words[1] == "done":
        with open(closed, "a", encoding="utf-8") as out:
            out.write("\n".join(words[words.index("--ids") + 1].split(",")) + "\n")
    elif words[1] == "talk":
        t = d / "talk.txt"
        print(t.read_text(encoding="utf-8").strip() if t.exists() else "free")
else:
    sys.exit(subprocess.run([sys.executable, os.environ["TEST_REAL_SESSIONS"], *argv]).returncode)
'''

FAKE_WAKE = r'''import json, os, re, sys
from pathlib import Path
d = Path(os.environ["TEST_DIR"])
text = sys.stdin.buffer.read().decode("utf-8")
plan = json.loads((d / "wake-plan.json").read_text(encoding="utf-8"))
with open(d / "wakes.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"args": sys.argv[1:], "stdin": text, "cwd": os.getcwd()}) + "\n")
to = re.search(r"no quotes or brackets added: (.+)", text)
eid = re.search(r"\[EVT-[^\]]+\]", text)
deliver = plan.get("deliver")  # true: every target takes it; a list: only those
failed = bool(to and to.group(1) in plan.get("fail", []))  # the send to these targets fails, nothing delivered
flaky = d / "flaky-done.txt"  # "fail_once": the first send to these targets fails as not reachable (the tool's own words)
unreachable = bool(to and to.group(1) in plan.get("fail_once", []) and not flaky.exists())
if unreachable:
    flaky.write_text("1", encoding="utf-8")
    failed = True
if to and eid and deliver and not failed and (deliver is True or to.group(1) in deliver) and to.group(1) in plan["transcripts"]:
    entry = {"type": "user", "isMeta": True, "origin": {"kind": "peer"},
             "message": {"role": "user", "content": eid.group(0) + " Watcher: ..."}}
    with open(plan["transcripts"][to.group(1)], "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
        if plan.get("relimit"):  # the turn the message starts hits the usage limit again: a new notice
            f.write(json.dumps(dict(plan["relimit"], uuid=eid.group(0))) + "\n")
        request = re.search(r"as its text, then write nothing else\.\n(.*)\nEND-", text)
        if request and to.group(1) not in plan.get("no_push", []):  # the relay makes the push it was asked for
            f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "push" + eid.group(0), "name": "PushNotification", "input": {"message": request.group(1)}}]}}) + "\n")
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "push" + eid.group(0), "content": "ok"}]}}) + "\n")
        if to.group(1) in plan.get("reply", []):  # its turn ends plainly
            f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "done"}]}}) + "\n")
        if to.group(1) in plan.get("error", []):  # its turn ends with a Claude error
            f.write(json.dumps({"type": "assistant", "uuid": "again" + eid.group(0), "isApiErrorMessage": True,
                                "message": {"role": "assistant", "content": [{"type": "text", "text": "API Error: again"}]}}) + "\n")
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": ("failed: No agent named 'ClaudeDevKit' is reachable." if unreachable else "failed: test") if failed else plan.get("result", "sent")}))
'''

STUB_RESTART = '''param($Name, $Ready, $ConfigFile, $StateDir)
Add-Content -LiteralPath $env:TEST_CALLS_FILE -Value "Name=$Name Ready=$Ready"
if ($env:TEST_RESTART_BUSY) { Write-Output "Busy, skipped: $($Ready -join ',')"; return }
Write-Output "Resumed lead: $($Name -join ',')"
'''


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the Watcher runs on Windows PowerShell")
class WatchServersWakeTest(unittest.TestCase):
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
        shutil.copytree(PLUGINS / "pc-kit" / "scripts", self.plugins / "pc-kit" / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(PLUGINS / "dev-kit" / "scripts", self.plugins / "dev-kit" / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(PLUGINS / "spend-kit" / "scripts", self.plugins / "spend-kit" / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))  # the limit notices run its limit_notices.py
        shutil.copy(PLUGINS / "spend-kit" / "slots.md", self.plugins / "spend-kit" / "slots.md")  # found by its slot
        self.scripts = self.plugins / "pc-kit" / "scripts"
        (self.scripts / "restart-leads.ps1").write_text(STUB_RESTART, encoding="ascii")
        self.set_version("pc-kit", "1.0.0")
        self.set_version("dev-kit", "0.1.78")
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.state = self.tmp / "devkit-state"
        self.state.mkdir()
        with mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.state)}):
            self.registry = dev_kit_state.project_state_dir(str(self.project))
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
        self.wake_state()
        self.sizes(LEAD_SID, 1000)
        self.lead_transcript = self.projects / f"{LEAD_SID}.jsonl"
        self.pult_transcript = self.projects / f"{PULT_SID}.jsonl"
        for f in (self.lead_transcript, self.pult_transcript):
            f.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}}) + "\n",
                         encoding="utf-8")
        self.wake_plan(deliver=True)
        self.config(lead=True)
        self.agents(lead="idle", task="busy")
        self.lead_record("0.1.78")
        self.wake_state(ServiceNote=True)

    # ---- the environment ----

    def set_version(self, name, version):
        f = self.plugins / name / ".claude-plugin" / "plugin.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"name": name, "version": version}), encoding="ascii")
        os.utime(f, (OLD_TIME, OLD_TIME))

    def config(self, lead=True, server=False):
        rows = []
        if lead:
            rows.append(f"@{{ Session = '{LEAD}'; Lead = $true; Path = '{self.project}' }}")
        if server:
            rows.append(f"@{{ Session = '{SERVER}'; Path = '{self.tmp}' }}")
        self.config_file = self.tmp / "servers.psd1"
        self.config_file.write_text("@{ Servers = @( %s ) }\n" % ", ".join(rows), encoding="utf-8-sig")

    def agents(self, lead="idle", task="busy", pult=False, hub_name=None):
        items = [{"pid": os.getpid(), "kind": "background", "name": LEAD, "sessionId": LEAD_SID, "id": LEAD_SID[:8],
                  "state": "working" if lead == "busy" else "idle", "status": lead},
                 {"pid": 999998, "kind": "background", "name": "C: task", "sessionId": TASK, "id": TASK[:8],
                  "state": "working" if task == "busy" else "idle", "status": task}]
        if pult:
            items.append({"pid": 999997, "kind": "interactive", "name": HUB, "sessionId": PULT_SID,
                          "id": PULT_SID[:8], "status": "idle"})
        if hub_name:  # the hub's Remote Control session: a system name, cwd = the home folder
            items.append({"pid": 999997, "kind": "interactive", "name": hub_name, "sessionId": PULT_SID,
                          "id": PULT_SID[:8], "status": "idle", "cwd": str(Path.home())})
        (self.bin / "agents.json").write_text(json.dumps(items), encoding="utf-8")

    def registry_task(self, owner=False):
        record = {"id": TASK, "name": "C: task", "worktree": str(self.project), "task": "t", "status": "active"}
        if owner:
            record["owner"] = True
        (self.registry / "sessions.json").write_text(json.dumps([record]), encoding="utf-8")

    def lead_record(self, version):
        (self.pult / "lead-versions.json").write_text(json.dumps(
            {LEAD: {"pid": os.getpid(), "started": self.started, "version": version, "ext": {}}}), encoding="utf-8")

    def sizes(self, sid, tokens):
        """What the fake `sessions.py size` prints: the lead and the task session at 1000 tokens, `sid` at `tokens`."""
        rows = {LEAD_SID: 1000, TASK: 1000, sid: tokens}
        (self.bin / "size.txt").write_text("".join(f"{k} | {v} | 1000000 | m\n" for k, v in rows.items()), encoding="utf-8")

    def wake_state(self, **state):
        # The lead and the task session have grown past their move baseline unless a test says otherwise (Test-MoveGrown).
        state.setdefault("MoveBase", {LEAD_SID: -1e6, TASK: -1e6})
        state.setdefault("FillAsked", {LEAD_SID: 1.0})  # the lead was asked already: a size over a third sends no FILL line here (test_watch_servers_fill.py covers it)
        (self.pult / "wake-state.json").write_text(json.dumps(state), encoding="utf-8")

    def wake_plan(self, deliver):
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": deliver, "transcripts": {LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript)}}),
            encoding="utf-8")

    def age_transcript(self, minutes):
        when = time.time() - minutes * 60
        os.utime(self.lead_transcript, (when, when))

    def run_watch(self, rounds, *extra, restart_busy=False, interval=0, cooldown=0, started=None):
        """Runs the watcher for `rounds` rounds; `started`: called with the Popen while it runs (then waited for)."""
        env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ.get("PATH", ""),
                   DEV_KIT_PROJECTS_DIR=str(self.projects.parent), DEV_KIT_STATE_DIR=str(self.state),
                   DEV_KIT_JOBS_DIR=str(self.tmp / "jobs"), DEV_KIT_USAGE_LOG=str(self.tmp / "usage"),
                   RECORDS_DIR=str(self.tmp / "records"), RECORDS_CLAUDE_DIR=str(self.tmp / "claude"),  # never the real store
                   TEST_DIR=str(self.bin), TEST_CALLS_FILE=str(self.tmp / "restart-calls.txt"),
                   TEST_REAL_SESSIONS=str(self.plugins / "dev-kit" / "scripts" / "sessions.py"))
        env.pop("TEST_RESTART_BUSY", None)
        if restart_busy:  # the stub restart-leads.ps1 answers "Busy, skipped": the ready mark stays
            env["TEST_RESTART_BUSY"] = "1"
        command = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                   str(self.scripts / "watch-servers.ps1"),
                   "-Rounds", str(rounds), "-IntervalSec", str(interval), "-ConfigFile", str(self.config_file),
                   "-StateDir", str(self.pult), "-DevKitStateDir", str(self.state),
                   "-DaemonLog", str(self.tmp / "daemon.log"), "-DevKitDir", str(self.plugins / "dev-kit"),
                   "-SessionsPy", str(self.bin / "fake_sessions.py"), "-WakeExe", str(self.bin / "wake.cmd"),
                   "-WakeCooldownSec", str(cooldown), *extra]
        if started is None:
            subprocess.run(command, env=env, check=True, capture_output=True, timeout=300)
        else:
            with subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
                try:
                    started(proc)
                    self.assertEqual(0, proc.wait(timeout=300))
                finally:
                    if proc.poll() is None:
                        proc.kill()
        log = (self.pult / "logs" / "servers.log").read_text(encoding="utf-8-sig")
        return [line.split(" ", 1)[1] for line in log.splitlines() if " " in line]

    def reset_wakes(self):
        """Forget what the sender recorded and the watcher's wake files (a new case of one test)."""
        for f in (self.bin / "wakes.jsonl", self.pult / "wake-pending.json"):
            f.unlink(missing_ok=True)
        self.wake_state(ServiceNote=True)

    def wakes(self):
        f = self.bin / "wakes.jsonl"
        return [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []

    def marks(self):
        f = self.bin / "marks.txt"
        return f.read_text(encoding="utf-8").splitlines() if f.exists() else []

    def sessions_calls(self, action):
        f = self.bin / "sessions-calls.txt"
        calls = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
        return [c for c in calls if action in c]

    @staticmethod
    def message(wake):
        """The text the sender was told to pass on (between its BEGIN-<id> and END-<id> lines)."""
        return re.search(r"\nBEGIN-\S+\n(.*)\nEND-\S+\n", wake["stdin"], re.S).group(1)

    @staticmethod
    def arg(wake, flag):
        return wake["args"][wake["args"].index(flag) + 1]

    @staticmethod
    def to(wake):
        return re.search(r"no quotes or brackets added: (.+)", wake["stdin"]).group(1)

    def push(self, wake):
        """The text a phone push request asks its relay to push, or None for another message."""
        lines = self.message(wake).split("\n")
        if not lines[0].endswith("] Watcher: phone push request."):
            return None
        self.assertEqual("Call the PushNotification tool once with exactly the next line as its text, then write "
                         "nothing else.", lines[1])
        self.assertEqual(3, len(lines))
        return lines[2]

    # ---- the tests ----

    # protects: Flow
    def test_lead_event_reaches_the_lead_in_bypass_and_is_marked_after_delivery(self):
        (self.pult / "logs" / "servers.log").write_text(
            f"2026-11-20T08:00:00 MODE {LEAD} auto (an old line: the sender never reads it)\n", encoding="utf-8")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertFalse([line for line in log if line.startswith("WARN")], log)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        w = wakes[0]
        self.assertEqual("bypassPermissions", self.arg(w, "--permission-mode"))
        self.assertEqual("SendMessage", self.arg(w, "--tools"))
        self.assertEqual("SendMessage", self.arg(w, "--allowedTools"))
        self.assertEqual("haiku", self.arg(w, "--model"))
        for flag in ("-p", "--no-session-persistence", "--safe-mode"):
            self.assertIn(flag, w["args"])
        self.assertEqual(str(self.pult / "wake"), w["cwd"])
        self.assertIn(f"brackets added: {LEAD}\n", w["stdin"])
        lines = self.message(w).split("\n")
        self.assertRegex(lines[0], r"^\[EVT-[0-9]{10}-[0-9a-f]{4}\] Watcher:$")
        self.assertEqual([f"stale: C: task | {TASK} | waiting 25 min", "Act on these lines per your project-lead skill.", LEAD_QUIET],
                         lines[1:])
        event_id = lines[0][5:20]
        self.assertIn(f"WAKE {LEAD} {event_id} cause=event kinds=stale [{LEAD_SID}]", log)
        self.assertTrue(any(line.startswith(f"WAKE-TAKEN {LEAD} {event_id} (") for line in log), log)
        self.assertEqual([f"stale|{TASK}|{STALE_KEY}"], self.marks())
        self.assertEqual(["--project", str(self.project), "mark"], self.sessions_calls("mark")[0][:3])
        self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Flow
    def test_handoff_request_reaches_the_lead_as_its_line_and_is_marked(self):
        # A lead that is not quiet is asked to move by this event (the project-lead skill, "Restart the Lead").
        (self.bin / "check.txt").write_text("handoff | - | - | handoff-2.md | handoff-2.md\n", encoding="utf-8")
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(["handoff requested: handoff-2.md", "Act on these lines per your project-lead skill.", LEAD_QUIET],
                         self.message(wakes[0]).split("\n")[1:])
        self.assertEqual(["handoff|-|handoff-2.md"], self.marks())

    # protects: Bug
    def test_delivery_is_seen_in_the_new_transcript_of_a_cleared_lead(self):
        # After /clear the lead keeps its session id but writes a new file; the old one never shows the event.
        new = self.projects / "99999999-aaaa-bbbb-cccc-000000000009.jsonl"
        new.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}}) + "\n",
                       encoding="utf-8")
        job = self.tmp / "jobs" / LEAD_SID[:8]
        job.mkdir(parents=True)
        (job / "state.json").write_text(json.dumps({"sessionId": LEAD_SID, "resumeSessionId": new.stem,
                                                    "linkScanPath": str(new), "name": LEAD}), encoding="utf-8")
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "transcripts": {LEAD: str(new), HUB: str(self.pult_transcript)}}), encoding="utf-8")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertTrue(any(line.startswith(f"WAKE-TAKEN {LEAD} ") for line in log), log)
        self.assertEqual([f"stale|{TASK}|{STALE_KEY}"], self.marks())

    # protects: Bug
    # Broke: a live lead the send tool said was not reachable waited minutes for the next try (L: ClaudeDevKit, 2026-12-09)
    def test_send_that_fails_as_not_reachable_is_sent_again_in_the_same_round(self):
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "fail_once": [LEAD], "transcripts": {LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript)}}),
            encoding="utf-8")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(1, "-WakeUnreachableRetrySec", "0")
        self.assertTrue(any(line.startswith(f"WAKE-RETRY {LEAD} ") for line in log), log)
        self.assertEqual(2, len([w for w in self.wakes() if self.to(w) == LEAD]), log)
        self.assertTrue(any(line.startswith(f"WAKE-TAKEN {LEAD} ") for line in log), log)
        self.assertFalse(any(line.startswith(f"WAKE-FAILED {LEAD} ") for line in log), log)

    # protects: Flow
    def test_message_not_taken_is_sent_again_then_pushed_through_pult(self):
        self.wake_plan(deliver=[HUB])  # the lead takes nothing
        self.agents(pult=True)
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(5, "-WakeConfirmSec", "0")
        wakes = self.wakes()
        self.assertEqual([LEAD] * 3 + [HUB], [self.to(w) for w in wakes], log)
        self.assertEqual(["SendMessage"] * 4, [self.arg(w, "--tools") for w in wakes], "no one-shot push of its own")
        self.assertEqual(1, len({self.message(w).split("\n")[0] for w in wakes[:3]}), "a retry keeps the event id")
        self.assertEqual("default", self.arg(wakes[3], "--permission-mode"))
        push = self.push(wakes[3])
        self.assertLess(len(push), 200)
        self.assertTrue(push.startswith(f"{LEAD} не взяв повідомлення; stale: C: task | {TASK}"), push)
        self.assertTrue(any(line.startswith(f"WAKE-FALLBACK {LEAD} ") and "not taken after 3 sends" in line
                            for line in log), log)
        self.assertTrue(any(re.match(r"WAKE-TAKEN phone \S+ via PC Service \(", line) for line in log), log)
        self.assertEqual([f"stale|{TASK}|{STALE_KEY}"], self.marks(), "marked once, after PC Service took the push")

    # protects: Flow
    def test_pult_down_its_giveup_is_pushed_through_a_live_lead_in_bypass(self):
        self.config(lead=True, server=True)
        log = self.run_watch(2, "-MaxHeals", "0", "-WakeDownSec", "0")
        wakes = self.wakes()
        self.assertEqual([LEAD], [self.to(w) for w in wakes], log)
        self.assertEqual("bypassPermissions", self.arg(wakes[0], "--permission-mode"))
        self.assertTrue(self.push(wakes[0]).startswith(f"PC Service не піднявся - запусти його на комп'ютері; GIVEUP {SERVER} ("))
        self.assertTrue(any(re.match(rf"WAKE-TAKEN phone \S+ via {LEAD} \(", line) for line in log), log)

    # protects: Rule
    def test_push_with_no_live_relay_waits_and_is_kept(self):
        self.config(lead=False, server=True)
        log = self.run_watch(3, "-MaxHeals", "0", "-WakeDownSec", "0")
        self.assertEqual([], self.wakes(), log)
        self.assertEqual(1, len([line for line in log if line.startswith("WAKE-FALLBACK-NONE phone ")]),
                         "tried again only after the retry time")
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        self.assertEqual(["phone"], [item["Kind"] for item in pending])

    # protects: Flow
    def test_pult_gets_giveup_lines_and_the_one_time_note(self):
        self.config(lead=False, server=True)
        self.agents(pult=True)
        self.wake_state()
        log = self.run_watch(3, "-MaxHeals", "0")
        self.assertFalse([line for line in log if line.startswith("WARN")], log)
        wakes = self.wakes()
        self.assertEqual(2, len(wakes), log)
        self.assertEqual(["default"] * 2, [self.arg(w, "--permission-mode") for w in wakes])  # the hub holds a bypass sender's message
        self.assertIn("brackets added: PC Service\n", wakes[0]["stdin"])
        self.assertIn("watch-log.py) is retired", self.message(wakes[0]))
        giveup = self.message(wakes[1]).split("\n")
        self.assertTrue(giveup[1].startswith(f"GIVEUP {SERVER} ("), giveup)
        self.assertEqual('Act on these lines per your hub rules, section "Phone push".', giveup[2])
        self.assertTrue(any(re.match(r"WAKE PC Service \S+ cause=note kinds=note( \[[0-9a-f-]{36}\])?$", line) for line in log), log)
        self.assertTrue(any(re.match(r"WAKE PC Service \S+ cause=event kinds=GIVEUP( \[[0-9a-f-]{36}\])?$", line) for line in log), log)
        self.assertEqual(2, len([line for line in log if line.startswith("WAKE-TAKEN PC Service ")]), log)
        self.assertTrue(json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["ServiceNote"])

    # protects: Bug
    def test_pult_hub_listed_with_a_system_name_gets_the_giveup_under_that_name(self):
        # The hub's session shows as "<user>-e9" in the session list, never "PC Service": it is still live, the message is
        # addressed by the system name and no "PC Service did not come up" phone push goes out.
        system_name = "user-e9"
        self.config(lead=False, server=True)
        self.agents(hub_name=system_name)
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "transcripts": {LEAD: str(self.lead_transcript), system_name: str(self.pult_transcript)}}),
            encoding="utf-8")
        log = self.run_watch(3, "-MaxHeals", "0", "-WakeDownSec", "0")
        wakes = self.wakes()
        self.assertEqual([system_name], [self.to(w) for w in wakes], log)
        giveup = self.message(wakes[0]).split("\n")
        self.assertTrue(giveup[1].startswith(f"GIVEUP {SERVER} ("), giveup)
        self.assertTrue(any(re.match(r"WAKE PC Service \S+ cause=event kinds=GIVEUP( \[[0-9a-f-]{36}\])?$", line) for line in log), log)
        self.assertTrue(any(line.startswith("WAKE-TAKEN PC Service ") for line in log), log)
        self.assertFalse([line for line in log if "FALLBACK" in line or "phone" in line], log)
        self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Rule
    def test_lead_on_an_older_dev_kit_is_left_to_its_own_watcher(self):
        self.set_version("dev-kit", "0.1.76")
        self.lead_record("0.1.76")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        self.registry_task()
        self.age_transcript(60)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual([], self.sessions_calls("check"))

    # protects: Rule
    def test_idle_lead_with_a_working_task_is_asked_to_move(self):
        # Owner, 2026-12-04 (docs/features/session-mailbox.md, "What the owner sees"): no keep-warm ping any more; a lead whose
        # task session works goes the move-ask path like any idle session.
        self.agents(lead="idle", task="busy")
        self.registry_task()
        self.age_transcript(60)
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(LEAD, self.to(wakes[0]))
        line = self.message(wakes[0]).split("\n")[1]
        self.assertTrue(line.startswith("MOVE idle: you have been idle 50 min and your cache expires at 60."), line)
        self.assertTrue(any(re.match(rf"WAKE {LEAD} \S+ cause=move kinds=move \[{LEAD_SID}\]$", entry) for entry in log), log)
        self.assertFalse([entry for entry in log if "cause=ping" in entry], log)
        self.assertEqual(1, len(self.move_asked(log)), log)

    # protects: Rule
    def test_lead_with_a_handoff_marker_gets_no_move_ask(self):
        # It is about to be replaced (or its move failed): asking it again would only cost a turn.
        self.agents(lead="idle", task="busy")
        self.registry_task()
        self.age_transcript(60)
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), "handoff", "save", "--file", "handoff-1.md"],
                       env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state)), check=True, capture_output=True,
                       timeout=60)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual([], self.move_asked(log), log)
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), "handoff", "clear"],
                       env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state)), check=True, capture_output=True,
                       timeout=60)
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual(1, len(self.move_asked(log)), "without the marker the same lead is asked to move")

    # ---- the move ask (docs/features/catch-wasted-work.md) ----

    def sessions_py(self, *words):
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), *words], env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state),
                       DEV_KIT_AGENTS_JSON=str(self.bin / "agents.json")), check=True, capture_output=True, timeout=60)

    def task_chat(self, minutes):
        """The registered task session's transcript, last written `minutes` ago; the sender may deliver into it."""
        self.task_transcript = self.projects / f"{TASK}.jsonl"
        self.task_transcript.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}})
                                        + "\n", encoding="utf-8")
        when = time.time() - minutes * 60
        os.utime(self.task_transcript, (when, when))
        (self.bin / "wake-plan.json").write_text(json.dumps({"deliver": True, "transcripts": {
            LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript), "C: task": str(self.task_transcript)}}),
            encoding="utf-8")

    def move_asked(self, log):
        return [line for line in log if line.startswith("MOVE-ASKED ")]

    # protects: Flow
    def test_idle_lead_with_no_busy_task_is_asked_once_to_move(self):
        # Owner, 2026-11-27: every idle session moves to a fresh context before its cache expires.
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.age_transcript(51)
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(LEAD, self.to(wakes[0]))
        line = self.message(wakes[0]).split("\n")[1]
        self.assertTrue(line.startswith("MOVE idle: you have been idle 50 min and your cache expires at 60."), line)
        project = f'--project "{self.project}"'  # never the cwd: a lead in its handoffs folder missed the marker
        self.assertIn(f"dev-kit-sessions {project} handoff save --file <its file name> --go", line)
        self.assertIn(f'dev-kit-sessions {project} handoff refuse --reason "<that reason>"', line)
        self.assertNotIn("--session", line, "a lead has the project's own marker")
        self.assertTrue(any(re.match(rf"WAKE {LEAD} \S+ cause=move kinds=move \[{LEAD_SID}\]$", entry) for entry in log), log)
        self.assertFalse([entry for entry in log if "cause=ping" in entry], log)
        asked = self.move_asked(log)
        self.assertEqual(1, len(asked), log)
        self.assertRegex(asked[0], rf"^MOVE-ASKED {LEAD} 11111111 idle 5[12] min$")
        self.age_transcript(60)  # the delivered ask wrote the transcript; a lead that stays silent is not asked again
        self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), "no second ask within 50 minutes of the last wake")

    # protects: Flow
    def test_idle_pc_service_is_never_asked_to_move(self):
        # Owner, 2026-12-15 (docs/features/catch-wasted-work.md, "Moving by a custom compact"): built-in auto compact
        # keeps PC Service short, so an idle, grown PC Service gets no move ask. The state file of an older watcher (ServiceBaseDropAt) still loads.
        self.agents(lead="busy", pult=True)
        self.wake_state(ServiceNote=True, MoveBase={LEAD_SID: -1e6, TASK: -1e6, PULT_SID: -1e6},
                        ServiceBaseDropAt=time.time() - 1)
        self.sizes(PULT_SID, 1000)
        when = time.time() - 60 * 60
        os.utime(self.pult_transcript, (when, when))
        log = self.run_watch(1)
        self.assertEqual([], [w for w in self.wakes() if self.to(w) == HUB], log)
        self.assertEqual([], [e for e in self.move_asked(log) if e.startswith("MOVE-ASKED PC Service")], log)
        self.assertFalse([e for e in log if "WARN" in e and "wake-state" in e], log)

    # protects: Rule
    def test_idle_time_counts_from_the_last_turn_not_a_later_touch_of_the_transcript(self):
        # L: Prishch, 2026-12-05: the transcript was touched 28 min after the last turn with no new row; the ask came
        # 78 min idle, after the cache expired. The last row's timestamp, not the write time, is the idle clock.
        from datetime import datetime, timedelta, timezone
        self.agents(lead="idle", task="idle")
        self.registry_task()
        turn = (datetime.now(timezone.utc) - timedelta(minutes=51)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.lead_transcript.write_text(json.dumps({"type": "assistant", "timestamp": turn,
                                                    "message": {"role": "assistant", "content": "x"}}) + "\n"
                                        + json.dumps({"type": "last-prompt"}) + "\n", encoding="utf-8")
        self.age_transcript(20)  # the touch after the turn
        log = self.run_watch(1)
        asked = self.move_asked(log)
        self.assertEqual(1, len(asked), log)
        self.assertRegex(asked[0], rf"^MOVE-ASKED {LEAD} 11111111 idle 5[12] min$")

    # protects: Rule
    def test_lead_asked_to_move_in_an_idle_period_is_not_asked_again_in_it(self):
        # A move ask the lead did not take (dropped after its tries) must not come back every round: the ask time is
        # kept in wake-state.json (Test-MoveAskDue).
        self.wake_plan(deliver=False)
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.age_transcript(55)
        self.run_watch(1)
        self.assertEqual(1, len(self.wakes()))
        (self.pult / "wake-pending.json").write_text("[]", encoding="utf-8")  # the ask was dropped
        state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))
        self.assertTrue(state["MoveAsked"][LEAD], state)
        state["LastWake"] = {}  # an hour of silence since
        (self.pult / "wake-state.json").write_text(json.dumps(state), encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual(1, len(self.move_asked(log)), "the log of the first run only")

    def asked_before(self, key, asked_ago_min, written_after_min):
        """wake-state.json: `key` was asked `asked_ago_min` minutes ago and no wake has been sent since; returns the minutes
        since the transcript was written, `written_after_min` minutes after that ask."""
        self.wake_state(ServiceNote=True, MoveAsked={key: time.time() - asked_ago_min * 60})
        return asked_ago_min - written_after_min

    # protects: Bug
    def test_lead_that_was_moved_or_answered_the_ask_is_not_asked_again_while_it_stays_idle(self):
        # Live review: a lead that refused (or was moved) and sat idle was asked again every 50 minutes. The ask counts
        # from the last ask or move; only real work 10+ minutes after it, then 50 idle minutes, asks again.
        for case, written_after, asked in (("idle for 3 hours after its answer", 2, False),
                                           ("wrote 9 minutes after the ask", 9, False),
                                           ("worked 11 minutes after the ask, idle again", 11, True)):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="idle", task="idle")
                self.registry_task()
                self.age_transcript(self.asked_before(LEAD, 180, written_after))
                log = self.run_watch(1)
                self.assertEqual(1 if asked else 0, len(self.wakes()), log)

    # protects: Bug
    def test_task_session_that_was_moved_or_answered_the_ask_is_not_asked_again_while_it_stays_idle(self):
        self.registry_task()
        for case, written_after, asked in (("idle for 3 hours after its answer", 2, False),
                                           ("worked 11 minutes after the ask, idle again", 11, True)):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="busy", task="idle")
                self.registry_task()
                self.task_chat(self.asked_before(TASK, 180, written_after))
                log = self.run_watch(1)
                self.assertEqual(1 if asked else 0, len(self.wakes()), log)
                if asked:
                    self.assertEqual("C: task", self.to(self.wakes()[0]))

    # protects: Rule
    def test_lead_is_asked_to_move_only_when_idle_silent_and_without_a_marker(self):
        for case, setup in (("lead busy", lambda: self.agents(lead="busy", task="idle")),
                            ("lead spoke 10 min ago", lambda: self.age_transcript(10)),
                            ("handoff marker", lambda: self.sessions_py("handoff", "save", "--file", "h.md"))):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="idle", task="idle")
                self.registry_task()
                self.age_transcript(60)
                setup()
                log = self.run_watch(1)
                self.assertEqual([], self.move_asked(log))
                self.assertFalse([w for w in self.wakes() if self.message(w).split("\n")[1].startswith("MOVE")])
                if case == "handoff marker":
                    self.sessions_py("handoff", "clear")

    # protects: Flow
    def test_idle_registry_session_is_asked_to_move_with_its_own_session_id(self):
        # A Manager idle for 51 minutes gets the ask with `--session <its id>`: its marker is its own, not the lead's.
        self.registry_task()
        for case, setup in (("task busy", lambda: self.agents(lead="busy", task="busy")),
                            ("owner session", lambda: self.registry_task(owner=True)),
                            ("spoke 10 min ago", lambda: self.task_chat(10)),
                            ("handoff marker", lambda: self.sessions_py("handoff", "save", "--session", TASK, "--file", "m.md"))):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="busy", task="idle")
                self.registry_task()
                self.task_chat(51)
                setup()
                # (with a marker the watcher tries the move itself; this fake `claude` cannot stop, so the lead is told)
                self.assertEqual([], self.move_asked(self.run_watch(1, "-HandoffStopWaitSec", "1")))
                if case == "handoff marker":
                    self.sessions_py("handoff", "clear", "--session", TASK)
        self.reset_wakes()
        self.agents(lead="busy", task="idle")
        self.registry_task()
        self.task_chat(51)
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual("C: task", self.to(wakes[0]))
        line = self.message(wakes[0]).split("\n")[1]
        project = f'--project "{self.project}"'
        self.assertIn(f"dev-kit-sessions {project} handoff save --session {TASK} --file <its file name> --go", line)
        self.assertIn(f'dev-kit-sessions {project} handoff refuse --session {TASK} --reason "<that reason>"', line)
        self.assertEqual(1, len(self.move_asked(log)), log)
        self.assertRegex(self.move_asked(log)[0], r"^MOVE-ASKED C: task 22222222 idle 5[12] min$")
        self.assertTrue(any(re.match(rf"WAKE C: task \S+ cause=move kinds=move \[{TASK}\]$", entry) for entry in log), log)
        self.assertTrue(any(entry.startswith("WAKE-TAKEN C: task ") for entry in log), log)
        self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), "not asked again in the same idle period")

    # protects: Bug
    def test_unsent_move_ask_lapses_when_the_session_works_after_it(self):
        # Bug: Zhratva «Discuss: Картка нового типу страви», 2026-12-15: an ask queued 13:38 UTC waited unsent while
        # the owner talked with the session (13:40-14:15) and went out at 14:25, so the session moved mid-talk.
        self.agents(lead="busy", task="idle")
        self.registry_task()
        self.task_chat(2)  # the owner's talk, after the ask
        (self.pult / "wake-pending.json").write_text(json.dumps([{
            "Id": "ask-1", "Target": "C: task", "Kind": "task", "Cause": "move", "Lines": ["MOVE idle: x"],
            "Kinds": ["move"], "Tries": 0, "Created": time.time() - 10 * 60}]), encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual([], [w for w in self.wakes() if self.to(w) == "C: task"], log)
        self.assertTrue(any(e.startswith("MOVE-LAPSED C: task ask-1") for e in log), log)
        self.assertEqual([], [p for p in json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
                              if p["Cause"] == "move"])

    # protects: Bug
    def test_session_is_asked_to_move_only_after_its_context_grew_50k_over_its_baseline(self):
        # L: Prishch, 2026-11-30: a fresh lead (about 120k tokens) was asked to move every 2 hours with nothing new in its
        # context. The baseline is the first size seen idle after a start or move; the ask needs 50k tokens over it.
        for case, base, tokens, asked in (("no baseline yet: this size becomes it", None, 120000, False),
                                          ("grew 49k", 120000, 169000, False),
                                          ("grew 50k", 120000, 170000, True)):
            with self.subTest(case):
                self.reset_wakes()
                self.wake_state(ServiceNote=True, MoveBase={} if base is None else {LEAD_SID: base})
                self.agents(lead="idle", task="idle")
                self.registry_task()
                self.sizes(LEAD_SID, tokens)
                self.age_transcript(55)
                log = self.run_watch(1)
                self.assertEqual(1 if asked else 0, len(self.move_asked(log)), log)
                state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))
                self.assertEqual(base if base is not None else tokens, state["MoveBase"][LEAD_SID], case)
                if base is None:
                    self.assertIn(f"MOVE-BASE {LEAD} {LEAD_SID} {tokens}", log)

    # protects: Edge
    def test_registry_session_that_shares_its_name_is_not_asked_to_move(self):
        # A message names the session: with two live sessions of one name (a Manager refresh) it could reach the wrong one.
        self.registry_task()
        self.agents(lead="busy", task="idle")
        items = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        items.append({"pid": 999996, "kind": "background", "name": "C: task", "sessionId": "44444444-aaaa-bbbb-cccc-000000000004",
                      "id": "44444444", "state": "idle", "status": "idle"})
        (self.bin / "agents.json").write_text(json.dumps(items), encoding="utf-8")
        self.task_chat(60)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes())
        skipped = [entry for entry in log if entry.startswith("MOVE-SKIPPED ")]
        self.assertEqual(1, len(skipped), log)
        self.assertIn("(2 live sessions have this name)", skipped[0])

    # protects: Rule
    def test_conversation_past_0_7_of_its_window_gets_one_phone_push(self):
        (self.bin / "size.txt").write_text(
            f"{LEAD_SID} | 750000 | 1000000 | claude-opus-4-7 | owner=1 peer=2 notify=0 | units=12.5\n"
            f"{TASK} | 600000 | 1000000 | claude-opus-4-7 | owner=0 peer=0 notify=1 | units=3\n"
            f"{PULT_SID} | 900000 | 1000000 | claude-opus-4-7\n", encoding="utf-8")
        self.registry_task()
        self.agents(pult=True)
        self.run_watch(3)
        log = self.run_watch(2)  # a new watcher run (as after WATCH-RESTART) pushes no second time; the log holds both
        pushes = [w for w in self.wakes() if self.push(w) is not None]
        self.assertEqual(1, len(pushes), "the sessions that pass in one round share one push")
        self.assertEqual(LEAD, self.to(pushes[0]), "a live lead relays the push before PC Service")
        self.assertEqual(f"{LEAD}: 750 тис., PC Service: 900 тис. токенів - перенеси ці розмови в нові сесії",
                         self.push(pushes[0]))
        self.assertEqual([f"PUSH-SIZE {LEAD} {LEAD_SID} 750000", f"PUSH-SIZE PC Service {PULT_SID} 900000"],
                         [line for line in log if line.startswith("PUSH-SIZE")])
        self.assertIn(f"SIZE {LEAD} {LEAD_SID} 750000 owner=1 peer=2 notify=0 units=12.5", log)
        self.assertIn(f"SIZE C: task {TASK} 600000 owner=0 peer=0 notify=1 units=3", log)
        wakes_args = [c for c in self.sessions_calls("size")]
        self.assertEqual(5, len(wakes_args))
        self.assertEqual([True, False, False, True, False], ["--wakes" in c for c in wakes_args],
                         "the SIZE lines every 10 minutes, and at the start of a run")

    # protects: Rule (plugins/pc-kit/rules/hub.md, "Phone push": PC Service relays only when a lead cannot)
    def test_push_goes_to_pult_after_the_lead_send_failed(self):
        (self.bin / "size.txt").write_text(f"{LEAD_SID} | 750000 | 1000000 | claude-opus-4-7\n", encoding="utf-8")
        self.agents(pult=True)
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "fail": [LEAD], "transcripts": {LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript)}}),
            encoding="utf-8")
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        pushes = [w for w in self.wakes() if self.push(w) is not None]
        self.assertEqual([LEAD, HUB], [self.to(w) for w in pushes][:2], log)
        self.assertTrue(any(re.match(r"WAKE-TAKEN phone \S+ via PC Service \(", line) for line in log), log)

    # protects: Rule (a lead that gets the push request but does not take it counts as a failed relay)
    def test_push_goes_to_pc_service_after_the_lead_did_not_take_it(self):
        (self.bin / "size.txt").write_text(f"{LEAD_SID} | 750000 | 1000000 | claude-opus-4-7\n", encoding="utf-8")
        self.agents(pult=True)
        self.wake_plan(deliver=[HUB])  # the send to the lead works, but it never shows in its transcript
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        pushes = [w for w in self.wakes() if self.push(w) is not None]
        self.assertEqual([LEAD, HUB], [self.to(w) for w in pushes][:2], log)
        self.assertTrue(any(re.match(r"WAKE-TAKEN phone \S+ via PC Service \(", line) for line in log), log)

    # ---- a push counts as done only when it was made ----

    def relay_plan(self, lead="idle", **plan):
        """A size push is due, PC Service is live too; `plan`: what the fake sender does more (no_push, reply, error)."""
        (self.bin / "size.txt").write_text(f"{LEAD_SID} | 750000 | 1000000 | claude-opus-4-7\n", encoding="utf-8")
        self.agents(lead=lead, pult=True)
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "transcripts": {LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript)}, **plan}),
            encoding="utf-8")

    def pushed_by(self):
        return [self.to(w) for w in self.wakes() if self.push(w) is not None]

    # protects: Bug
    def test_relay_that_took_the_request_but_made_no_push_hands_it_over(self):
        for end in ("reply", "error"):
            with self.subTest(end=end):
                self.reset_wakes()
                self.relay_plan(no_push=[LEAD], **{end: [LEAD]})
                log = self.run_watch(4, "-ErrorGraceSec", "9999")
                self.assertEqual([LEAD, HUB], self.pushed_by(), log)
                self.assertTrue(any(re.match(r"WAKE-TAKEN phone \S+ via PC Service \(", line) for line in log), log)
                self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Rule
    def test_relay_that_still_works_on_the_request_is_waited_for(self):
        self.relay_plan(lead="busy", no_push=[LEAD])
        log = self.run_watch(4, "-WakeConfirmSec", "0")
        self.assertEqual([LEAD], self.pushed_by(), log)
        self.assertFalse([line for line in log if line.startswith("WAKE-TAKEN phone")], log)

    # protects: Bug
    def test_event_pc_service_lost_by_an_error_goes_to_the_phone_and_one_it_ended_plainly_does_not(self):
        for end, pushes in (("reply", 0), ("error", 1)):
            with self.subTest(end=end):
                self.reset_wakes()
                (self.pult / "logs" / "servers.log").unlink(missing_ok=True)
                self.config(lead=True, server=True)
                self.agents(pult=True)
                (self.bin / "wake-plan.json").write_text(json.dumps(
                    {"deliver": True, end: [HUB], "transcripts": {LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript)}}),
                    encoding="utf-8")
                log = self.run_watch(6, "-MaxHeals", "0", "-ErrorGraceSec", "0", "-WakeConfirmSec", "0")
                lost = [self.push(w) for w in self.wakes() if "не обробив" in (self.push(w) or "")]
                self.assertEqual(pushes, len(lost), log)
                self.assertEqual(pushes, len([line for line in log if line.startswith("WAKE-FALLBACK PC Service ")]), log)
                for text in lost:
                    self.assertTrue(text.startswith(f"PC Service не обробив повідомлення; GIVEUP {SERVER} ("), text)
                self.assertNotIn(HUB, self.pushed_by(), log)
                self.assertFalse([item for item in json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
                                  if item["Target"] == HUB], log)

    def usage_log(self, rows):
        """rows: (hours ago, weekly per cent); the window resets in 3 days."""
        folder = self.tmp / "usage"
        folder.mkdir(exist_ok=True)
        now, resets = time.time(), int(time.time()) + 3 * 24 * 3600
        (folder / "usage-log.jsonl").write_text("".join(json.dumps(
            {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - h * 3600)), "week_pct": p,
             "week_resets": resets, "five_hour_pct": None}) + "\n" for h, p in rows), encoding="utf-8")

    # protects: Rule
    def test_fast_weekly_pace_with_open_tasks_gets_no_phone_push(self):
        """The weekly limit forecast push was removed (owner, 2026-11-25, docs/features/wind-down-at-weekly-limit.md)."""
        self.usage_log([(3, 40), (1, 50)])  # 5 %/h: runs out in about 9 hours, days before the reset
        self.registry_task()
        self.agents(pult=True)
        log = self.run_watch(2)
        self.assertEqual([], [w for w in self.wakes() if self.push(w) is not None], log)
        self.assertFalse((self.pult / "limit-forecast.json").exists())

    # protects: Rule
    def test_lead_with_a_working_task_or_busy_is_asked_for_a_critical_dev_kit_not_restarted(self):
        self.set_version("dev-kit", "0.1.79")
        (self.plugins / "dev-kit" / "releases.json").write_text(json.dumps(
            {"0.1.79": {"kind": "critical", "date": "2026-11-23", "reason": "test"}}), encoding="utf-8")
        self.registry_task()
        for n, (case, lead, task, why) in enumerate((("idle, task working", "idle", "busy", "idle, C: task working"),
                                                     ("busy", "busy", "idle", "busy")), 1):
            with self.subTest(case):
                (self.registry / "restart.json").unlink(missing_ok=True)
                self.agents(lead=lead, task=task)
                log = self.run_watch(2)
                self.assertFalse((self.tmp / "restart-calls.txt").exists(), log)
                asked = [line for line in log if line.startswith(f"RESTART-ASKED {LEAD} ")]
                self.assertEqual(n, len(asked), "asked once per run of two rounds")
                self.assertEqual(f"RESTART-ASKED {LEAD} (dev-kit 0.1.78 -> 0.1.79, critical, {why})", asked[-1])
                request = json.loads((self.registry / "restart.json").read_text(encoding="utf-8"))
                self.assertEqual("0.1.79", request["version"])
                self.assertNotIn("ready", request)

    # protects: Bug
    def test_cyrillic_task_name_reaches_the_sender_intact(self):
        (self.bin / "check.txt").write_text(STALE_LINE.replace("C: task", "C: Каталог страв") + "\n", encoding="utf-8")
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(f"stale: C: Каталог страв | {TASK} | waiting 25 min", self.message(wakes[0]).split("\n")[1])

    # protects: Rule
    def test_lead_marked_ready_gets_no_message_until_after_its_restart(self):
        self.set_version("dev-kit", "0.1.79")
        self.agents(lead="busy", task="idle")
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), "restart", "ready", "--version", "0.1.79"],
                       env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state)), check=True, capture_output=True,
                       timeout=60)
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        # the -Ready restart finds it busy: the ready mark stays
        log = self.run_watch(2, "-ReadyWarnSec", "0", restart_busy=True)
        self.assertEqual([], self.wakes(), log)
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        self.assertEqual([f"stale: C: task | {TASK} | waiting 25 min"], [line for item in pending for line in item["Lines"]])
        log = self.run_watch(1, "-ReadyWarnSec", "0")  # restarted with -Ready, the mark cleared: the message goes out
        self.assertIn(f"Name= Ready={LEAD}", (self.tmp / "restart-calls.txt").read_text(encoding="utf-8"))
        self.assertEqual(1, len(self.wakes()), log)

    # ---- a session stopped on the usage limit is woken after the reset ----

    def limit_stop(self, resets_in_sec):
        """The task session is registered, live and its transcript ends with a usage-limit notice whose reset is
        $resets_in_sec from now (negative: past). Returns the transcript path; the sender can deliver to it."""
        self.registry_task()
        transcript = self.projects / f"{TASK}.jsonl"
        notice = {"type": "assistant", "uuid": "task-stop", "apiError": "usage_limit_reached", "isApiErrorMessage": True,
                  "apiErrorParams": {"rate_limit_info": {"resetsAt": int(time.time()) + resets_in_sec}},
                  "message": {"role": "assistant", "model": "<synthetic>", "content": [{"type": "text", "text": "limit"}]}}
        transcript.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}}) + "\n"
                              + json.dumps(notice) + "\n", encoding="utf-8")
        plan = json.loads((self.bin / "wake-plan.json").read_text(encoding="utf-8"))
        plan["transcripts"]["C: task"] = str(transcript)
        (self.bin / "wake-plan.json").write_text(json.dumps(plan), encoding="utf-8")
        (self.bin / "check.txt").write_text(f"limited | C: task | {TASK} | resets x | task-stop\n", encoding="utf-8")
        return transcript

    @staticmethod
    def resume_lines(log):
        return [line for line in log if line.startswith("LIMIT")]

    # protects: Flow
    def test_session_past_its_limit_reset_gets_one_continue_message_and_the_lead_none(self):
        self.limit_stop(-3600)
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(["C: task"], [self.to(w) for w in wakes], log)
        self.assertIn("the usage limit that stopped you has reset. Go on with your task", self.message(wakes[0]))
        lines = self.resume_lines(log)
        self.assertEqual(3, len(lines), lines)
        self.assertTrue(lines[1].startswith(f"LIMIT-RESUME C: task {TASK} ") and lines[1].endswith("(try 1)"), lines)
        self.assertTrue(lines[2].startswith(f"LIMIT-RESUME-TAKEN C: task {TASK} "), lines)

    # protects: Rule
    def test_session_before_its_limit_reset_gets_no_message(self):
        self.limit_stop(3600)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual(1, len(self.resume_lines(log)), log)

    # protects: Flow
    def test_resume_not_taken_is_sent_three_times_then_the_lead_hears_of_the_stop(self):
        self.limit_stop(-3600)
        self.wake_plan(deliver=[LEAD])  # the task session never takes it; the lead does
        log = self.run_watch(5, "-WakeConfirmSec", "0")
        to_task = [w for w in self.wakes() if self.to(w) == "C: task"]
        self.assertEqual(3, len(to_task), log)
        self.assertIn(f"LIMIT-RESUME-GIVEUP C: task {TASK} (not taken after 3 sends)", log)
        to_lead = [self.message(w) for w in self.wakes() if self.to(w) == LEAD]
        self.assertEqual(1, len(to_lead), log)
        self.assertIn(f"limited: C: task | {TASK} | resets x", to_lead[0])

    # protects: Bug
    def test_session_that_hits_the_limit_again_is_messaged_at_most_three_times(self):
        transcript = self.limit_stop(-3600)
        plan = json.loads((self.bin / "wake-plan.json").read_text(encoding="utf-8"))
        plan["relimit"] = json.loads(transcript.read_text(encoding="utf-8").splitlines()[-1])
        (self.bin / "wake-plan.json").write_text(json.dumps(plan), encoding="utf-8")
        log = self.run_watch(6, "-WakeConfirmSec", "0")
        self.assertEqual(3, len([w for w in self.wakes() if self.to(w) == "C: task"]), log)
        self.assertTrue([line for line in log if line.startswith(f"LIMIT-RESUME-GIVEUP C: task {TASK}")], log)

    # protects: Bug
    def test_send_refused_while_still_limited_counts_no_try_and_logs_once(self):
        self.limit_stop(-3600)
        plan = json.loads((self.bin / "wake-plan.json").read_text(encoding="utf-8"))
        plan["result"], plan["deliver"] = "You've hit your limit", False
        (self.bin / "wake-plan.json").write_text(json.dumps(plan), encoding="utf-8")
        log = self.run_watch(5, "-LimitRetrySec", "0")
        self.assertGreater(len([w for w in self.wakes() if self.to(w) == "C: task"]), 3, log)  # past $WakeMaxTries
        failed = [line for line in log if line.startswith("LIMIT-RESUME-FAILED")]
        self.assertEqual([f"LIMIT-RESUME-FAILED C: task {TASK} You've hit your limit"], failed)
        self.assertFalse([line for line in log if "GIVEUP" in line], log)

    # ---- limit notices (limit_notices.py notices is stubbed: the script owns thresholds and marks) ----

    def stub_notices(self, fail=False):
        """Replaces the copied limit_notices.py: `notices` prints notices.txt once (and logs the call), or fails when
        told to."""
        (self.plugins / "spend-kit" / "scripts" / "limit_notices.py").write_text(
            "import json, os, sys\nfrom pathlib import Path\nd = Path(os.environ['TEST_DIR'])\n"
            "with open(d / 'notices-calls.txt', 'a', encoding='utf-8') as f:\n    f.write(json.dumps(sys.argv[1:]) + '\\n')\n"
            "sys.stdout.reconfigure(encoding='utf-8')\n"
            "if sys.argv[1] == 'notices':\n"
            f"    if {fail!r}:\n        print('boom')\n        sys.exit(2)\n"
            "    n = d / 'notices.txt'\n    if n.exists():\n        print(n.read_text(encoding='utf-8').strip())\n"
            "        n.unlink()\n", encoding="utf-8")
        self.usage_log([(1, 10)])

    def works(self):
        """A Manager of the lead's registry is busy (agents() lists it so): the lead gets a limit line at once."""
        self.registry_task()

    def notices(self, *lines):
        (self.bin / "notices.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def notices_calls(self):
        f = self.bin / "notices-calls.txt"
        calls = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
        return [c for c in calls if c[0] == "notices"]

    def two_leads(self, second_live):
        """A second lead 'L: Second' on the same project; listed live (like the first) or not."""
        second, sid = "L: Second", "44444444-aaaa-bbbb-cccc-000000000004"
        transcript = self.projects / f"{sid}.jsonl"
        transcript.write_text(self.lead_transcript.read_text(encoding="utf-8"), encoding="utf-8")
        self.config_file.write_text("@{ Servers = @( @{ Session = '%s'; Lead = $true; Path = '%s' }, "
                                    "@{ Session = '%s'; Lead = $true; Path = '%s' } ) }\n" % (LEAD, self.project, second, self.project),
                                    encoding="utf-8-sig")
        records = json.loads((self.pult / "lead-versions.json").read_text(encoding="utf-8"))
        records[second] = dict(records[LEAD])
        (self.pult / "lead-versions.json").write_text(json.dumps(records), encoding="utf-8")
        items = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        if second_live:
            items.append(dict(items[0], name=second, sessionId=sid, id=sid[:8]))
        (self.bin / "agents.json").write_text(json.dumps(items), encoding="utf-8")
        plan = json.loads((self.bin / "wake-plan.json").read_text(encoding="utf-8"))
        plan["transcripts"][second] = str(transcript)
        (self.bin / "wake-plan.json").write_text(json.dumps(plan), encoding="utf-8")
        return second

    def limit_texts(self):
        """target -> the limit lines of the messages sent to it."""
        out = {}
        for w in self.wakes():
            out.setdefault(self.to(w), []).extend(
                line for line in self.message(w).split("\n") if line.startswith("LIMITTEXT"))
        return out

    # protects: Flow
    def test_limit_notice_goes_to_every_live_lead_and_back_only_to_those_told(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=False)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | week | 80 | 83 | {resets} | LIMITTEXT slow down | wind down")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT slow down | wind down"]}, self.limit_texts(), log)  # the dead lead gets none
        self.assertIn("LIMIT-NOTICE week 80 83 leads=L: Lead", log)
        self.assertEqual([LEAD], json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["LimitNotified"][f"week|{resets}"])
        self.assertEqual([], self.marks(), "a limit line needs no sessions.py mark")
        self.assertEqual(1, len(self.notices_calls()), "a second round with an unchanged usage log makes no call")
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)  # live only now: the back line (handled before the late notices) skips it
        self.notices(f"back | week | {resets} | LIMITTEXT limit is back")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertNotIn(second, self.limit_texts())
        self.assertIn("LIMIT-BACK week leads=L: Lead", log)
        self.assertEqual({}, json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["LimitNotified"])

    def wake_saved(self):
        return json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))

    def stop_second(self, second):
        """The second lead is no longer in the live session list."""
        items = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        (self.bin / "agents.json").write_text(json.dumps([a for a in items if a["name"] != second]), encoding="utf-8")

    # protects: Bug (docs/features/wind-down-at-weekly-limit.md: a notice was lost for a lead not live at the threshold)
    def test_lead_that_starts_after_a_notice_gets_the_last_one_once(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=False)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | week | 90 | 91 | {resets} | LIMITTEXT week 90",
                     f"notice | week | 95 | 96 | {resets} | LIMITTEXT week 95")
        self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT week 90", "LIMITTEXT week 95"]}, self.limit_texts())
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)  # the second lead starts; the first one is restarted under its name
        log = self.run_watch(2)
        self.assertEqual({second: ["LIMITTEXT week 95"]}, self.limit_texts(), log)  # only the last, and not to the first again
        self.assertIn(f"LIMIT-NOTICE-LATE week 95 lead={second}", log)
        self.assertEqual([LEAD, second], self.wake_saved()["LimitNotified"][f"week|{resets}"])
        (self.bin / "wakes.jsonl").unlink()
        self.run_watch(2)
        self.assertEqual({}, self.limit_texts(), "a late notice goes once")
        self.notices(f"back | week | {resets} | LIMITTEXT limit is back")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"], second: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertEqual({}, self.wake_saved()["LimitLast"])
        self.assertEqual({}, self.wake_saved()["LimitTold"])

    # protects: Bug
    def test_lead_down_at_a_higher_threshold_gets_only_that_one_later(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=True)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | week | 90 | 91 | {resets} | LIMITTEXT week 90")
        self.run_watch(2)
        self.stop_second(second)
        (self.bin / "wakes.jsonl").unlink()
        self.notices(f"notice | week | 95 | 96 | {resets} | LIMITTEXT week 95")
        self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT week 95"]}, self.limit_texts())
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)
        log = self.run_watch(2)
        self.assertEqual({second: ["LIMITTEXT week 95"]}, self.limit_texts(), log)

    # protects: Bug
    def test_lead_down_at_the_reset_gets_the_back_line_when_it_starts(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=True)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | five | 90 | 91 | {resets} | LIMITTEXT five-hour limit")
        self.run_watch(2)
        (self.bin / "wakes.jsonl").unlink()
        self.stop_second(second)
        self.notices(f"back | five | {resets} | LIMITTEXT limit is back")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertIn(f"LIMIT-BACK five leads={LEAD} later={second}", log)
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)
        log = self.run_watch(2)
        self.assertEqual({second: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertIn(f"LIMIT-BACK-LATE five lead={second}", log)
        self.assertEqual({}, self.wake_saved()["LimitBack"])

    # protects: Edge
    def test_no_late_notice_past_the_reset_and_old_keys_drop(self):
        self.stub_notices()
        past, old = int(time.time()) - 60, int(time.time()) - 9 * 24 * 3600
        self.wake_state(ServiceNote=True, LimitLast={f"week|{past}": {"T": 90, "Text": "LIMITTEXT stale"},
                                                  f"five|{old}": {"T": 90, "Text": "LIMITTEXT old"}},
                        LimitBack={f"week|{old}": {"Text": "LIMITTEXT old back", "To": ["L: Gone"]}})
        log = self.run_watch(2)
        self.assertEqual({}, self.limit_texts(), log)
        self.assertEqual([f"week|{past}"], list(self.wake_saved()["LimitLast"]))
        self.assertEqual({}, self.wake_saved()["LimitBack"])

    # protects: Flow
    def test_limit_notice_reaches_all_live_leads(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=True)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | five | 90 | 91 | {resets} | LIMITTEXT five-hour limit")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT five-hour limit"], second: ["LIMITTEXT five-hour limit"]}, self.limit_texts(), log)
        self.assertIn(f"LIMIT-NOTICE five 90 91 leads={LEAD},{second}", log)

    # ---- a lead that does nothing is not woken (docs/features/wind-down-at-weekly-limit.md, "An idle lead is not woken") ----

    def week(self, *thresholds):
        self.resets = getattr(self, "resets", int(time.time()) + 3 * 24 * 3600)  # one window per test
        self.notices(*[f"notice | week | {n} | {n} | {self.resets} | LIMITTEXT week {n}" for n in thresholds])

    def back(self):
        self.notices(f"back | week | {self.resets} | LIMITTEXT limit is back")

    def told(self, threshold):
        """The idle lead as if it got the weekly notice of `threshold` earlier; no reset yet."""
        self.resets = int(time.time()) + 3 * 24 * 3600
        key = f"week|{self.resets}"
        self.wake_state(ServiceNote=True, LimitNotified={key: [LEAD]}, LimitTold={f"{key}|{LEAD}": threshold},
                        LimitLast={key: {"T": threshold, "Text": f"LIMITTEXT week {threshold}"}})

    # protects: Rule
    def test_idle_lead_gets_no_notice_then_only_the_latest_inside_its_next_event(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.week(90)
        log = self.run_watch(2)
        self.week(95)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertTrue(any(re.match(rf"LIMIT-NOTICE week 95 95 leads=none held={LEAD}$", x) for x in log), log)
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(3)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual({LEAD: ["LIMITTEXT week 95"]}, self.limit_texts(), log)
        self.assertIn(f"LIMIT-NOTICE-LATE week 95 lead={LEAD}", log)

    # protects: Rule
    def test_held_notice_goes_inside_the_next_mail_message(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.week(90)
        self.run_watch(1)
        self.mail_due((LEAD, LEAD_SID, ["m1"], "ПИТАННЯ from «M: x»"))
        log = self.run_watch(3)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual({LEAD: ["LIMITTEXT week 90"]}, self.limit_texts(), log)
        self.assertEqual(90, self.wake_saved()["LimitTold"][f"week|{self.resets}|{LEAD}"])

    # protects: Bug (a line queued behind a letter woke the lead again after it had gone idle)
    def test_notice_in_the_round_of_a_letter_goes_inside_it(self):
        self.stub_notices()
        self.agents(lead="busy", task="idle")
        self.week(90)
        self.mail_due((LEAD, LEAD_SID, ["m1"], "ПИТАННЯ from «M: x»"))
        log = self.run_watch(3)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual({LEAD: ["LIMITTEXT week 90"]}, self.limit_texts(), log)

    # protects: Rule
    def test_held_notice_goes_once_a_manager_works_or_the_lead_is_busy(self):
        for busy in ({"lead": "idle", "task": "busy"}, {"lead": "busy", "task": "idle"}):
            with self.subTest(**busy):
                self.reset_wakes()
                self.stub_notices()
                self.agents(lead="idle", task="idle")
                self.registry_task()
                self.week(90)
                self.run_watch(1)
                self.assertEqual([], self.wakes())
                self.agents(**busy)
                log = self.run_watch(2)
                self.assertEqual({LEAD: ["LIMITTEXT week 90"]}, self.limit_texts(), log)

    # protects: Rule
    def test_an_owner_session_that_works_does_not_count_and_a_talk_queues_nothing(self):
        self.stub_notices()
        self.registry_task(owner=True)
        self.week(90)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.agents(lead="busy", task="idle")  # the owner talks with the lead: a line queued now would wake it after the talk
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        self.run_watch(1)
        (self.bin / "talk.txt").unlink()
        self.agents(lead="idle", task="idle")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)

    # protects: Rule
    def test_held_notice_is_dropped_at_the_reset(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.week(95)
        self.run_watch(1)
        self.back()
        self.run_watch(1)
        self.agents(lead="busy", task="idle")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual({}, self.wake_saved()["LimitBack"])

    # protects: Rule
    def test_idle_lead_told_of_95_gets_the_reset_line_at_once(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.told(95)
        self.back()
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)

    # protects: Rule
    def test_idle_lead_told_of_90_gets_the_reset_line_at_once_only_with_an_active_manager(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.told(90)
        self.back()
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.registry_task()  # an idle Manager, maybe paused until the reset
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)

    # protects: Flow
    def test_notice_the_owner_message_showed_counts_as_told(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.week(90)
        self.run_watch(1)
        held = self.registry / "limit-held.json"
        rows = json.loads(held.read_text(encoding="utf-8"))[LEAD_SID]
        self.assertEqual([(f"week|{self.resets}|90", "LIMITTEXT week 90", self.resets)],
                         [(r["id"], r["text"], r["until"]) for r in rows])
        job = self.tmp / "jobs" / LEAD_SID[:8]  # after a /clear the hook gets another id of the same job
        job.mkdir(parents=True)
        (job / "state.json").write_text(json.dumps({"sessionId": LEAD_SID, "resumeSessionId": "new-id"}), encoding="utf-8")
        self.run_watch(1)
        self.assertEqual(rows, json.loads(held.read_text(encoding="utf-8"))["new-id"])
        (self.registry / "limit-shown.json").write_text(json.dumps({"new-id": [rows[0]["id"]]}), encoding="utf-8")
        self.agents(lead="busy", task="idle")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual({}, json.loads(held.read_text(encoding="utf-8")))
        self.assertEqual([LEAD], self.wake_saved()["LimitNotified"][f"week|{self.resets}"])

    # protects: Edge
    def test_limit_notices_script_printing_nothing_sends_nothing(self):
        self.stub_notices()
        log = self.run_watch(3)
        self.assertEqual([], self.wakes())
        self.assertFalse([line for line in log if line.startswith("LIMIT-NOTICE") or line.startswith("LIMIT-BACK")], log)
        self.assertEqual(1, len(self.notices_calls()))

    # protects: Edge
    def test_limit_notice_key_more_than_8_days_old_is_dropped(self):
        self.stub_notices()
        old, fresh = int(time.time()) - 9 * 24 * 3600, int(time.time()) + 3600
        self.wake_state(ServiceNote=True, LimitNotified={f"week|{old}": [LEAD], f"five|{fresh}": [LEAD]})
        self.run_watch(1)
        kept = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["LimitNotified"]
        self.assertEqual({f"five|{fresh}": [LEAD]}, kept)

    # protects: Bug
    def test_failing_limit_notices_script_warns_once_and_sends_nothing(self):
        self.stub_notices(fail=True)
        self.notices(f"notice | week | 80 | 83 | {int(time.time()) + 3600} | LIMITTEXT never")
        log = self.run_watch(3)
        self.assertEqual(["WARN limit notices failed (exit 2): boom"], [line.strip() for line in log if "limit notices failed" in line], log)
        self.assertEqual([], self.wakes())

    # ---- live records (docs/tech/record-store.md, "Live records") ----

    # ---- the mailbox (docs/tech/project-lead.md, "Mailbox") ----

    def mail_due(self, *batches):
        """What the fake `mail due` prints: one JSON line per (to, to_id, ids, text)."""
        (self.bin / "mail-due.txt").write_text("".join(
            json.dumps({"to": to, "to_id": sid, "ids": ids, "text": text}, ensure_ascii=False) + "\n"
            for to, sid, ids, text in batches), encoding="utf-8")

    def mail_closed(self):
        f = self.bin / "mail-done.txt"
        return f.read_text(encoding="utf-8").split() if f.exists() else []

    MAIL_TEXT = ("Mailbox: 2 letter(s) (read them like messages from those sessions).\n"
                 "ГОТОВО from «C: task» (10:00): " + "x" * 400 + "\n"
                 "ЧЕКАЮ from «C: task» (10:05): the review")

    # protects: Flow
    def test_mail_batch_reaches_the_lead_whole_and_its_letters_are_closed_after_delivery(self):
        self.mail_due((LEAD, LEAD_SID, ["L1", "L2"], self.MAIL_TEXT))
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(LEAD, self.to(wakes[0]))
        lines = self.message(wakes[0]).split("\n")
        self.assertRegex(lines[0], r"^\[EVT-[0-9]{10}-[0-9a-f]{4}\] Watcher:$")
        self.assertEqual(self.MAIL_TEXT.split("\n") + [LEAD_QUIET], lines[1:], "the text as given, then the quiet line")
        event_id = lines[0][5:20]
        self.assertIn(f"WAKE {LEAD} {event_id} cause=mail kinds=mail [{LEAD_SID}]", log)
        self.assertTrue(any(line.startswith(f"WAKE-TAKEN {LEAD} {event_id} (") for line in log), log)
        self.assertEqual(["L1", "L2"], self.mail_closed())
        self.assertEqual(["--project", str(self.project), "mail", "done", "--ids", "L1,L2"], self.sessions_calls("done")[0])
        self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Flow
    def test_mail_batch_to_a_registry_session_reaches_it_by_its_session_id(self):
        self.registry_task()
        self.agents(lead="busy", task="idle")
        self.task_chat(1)
        self.mail_due(("C: task", TASK, ["T1"], "Mailbox: 1 letter(s) (read them like messages from those sessions).\n"
                                               "ВІДПОВІДЬ from «L: Lead» (10:00): go on"))
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual("C: task", self.to(wakes[0]))
        self.assertTrue(any(re.match(rf"WAKE C: task \S+ cause=mail kinds=mail \[{TASK}\]$", line) for line in log), log)
        self.assertTrue(any(line.startswith("WAKE-TAKEN C: task ") for line in log), log)
        self.assertEqual(["T1"], self.mail_closed())

    # protects: Rule
    def test_mail_batch_not_taken_is_queued_once_sent_three_times_then_dropped_not_pushed(self):
        self.wake_plan(deliver=False)
        self.agents(pult=True)
        self.mail_due((LEAD, LEAD_SID, ["L1"], "Mailbox: 1 letter(s)\nГОТОВО from «C: task» (10:00): done"))
        log = self.run_watch(4, "-WakeConfirmSec", "0")
        wakes = self.wakes()
        self.assertEqual([LEAD] * 3, [self.to(w) for w in wakes], log)
        self.assertEqual(1, len({self.message(w).split("\n")[0] for w in wakes}), "one message, sent again; never a second copy")
        self.assertTrue(any("a mail is not pushed, dropped" in line for line in log), log)
        self.assertFalse([w for w in wakes if self.push(w)], "a letter is never pushed to the phone")
        self.assertEqual([], self.mail_closed(), "the letters stay in the mailbox")

    # protects: Rule
    def test_mail_batch_whose_letters_the_receiver_read_itself_is_dropped_unsent(self):
        self.mail_due((LEAD, LEAD_SID, ["L1", "L2"], "Mailbox: 2 letter(s)\na\nb"))
        (self.bin / "mail-ids.txt").write_text("L2\n", encoding="utf-8")  # L1 was read by `mail read`
        log = self.run_watch(1)
        self.assertEqual([], self.wakes(), log)
        self.assertTrue(any(re.match(rf"MAIL-READ {LEAD} \S+ \(L1\) \[{LEAD_SID}\]$", line) for line in log), log)
        self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Bug
    def test_queued_mail_batch_waits_while_mail_due_no_longer_lists_it_and_goes_when_it_does(self):
        # Round 1: the stale event takes the lead's one send, the batch stays queued. Then a talk begins: dev-kit's
        # `mail due` lists nothing, so the queued batch is held; once listed again it goes.
        self.wake_plan(deliver=False)
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        self.mail_due((LEAD, LEAD_SID, ["L1"], "Mailbox: 1 letter(s)\nГОТОВО from «C: task» (10:00): done"))
        self.run_watch(1)
        self.assertEqual(1, len(self.wakes()))
        (self.bin / "check.txt").write_text("", encoding="utf-8")
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        (self.pult / "wake-pending.json").write_text(json.dumps([p for p in pending if p["Cause"] == "mail"]), encoding="utf-8")
        self.mail_due()
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual(["mail"], [p["Cause"] for p in json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))])
        self.mail_due((LEAD, LEAD_SID, ["L1"], "Mailbox: 1 letter(s)\nГОТОВО from «C: task» (10:00): done"))
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(2, len(wakes), log)
        self.assertIn("ГОТОВО from «C: task» (10:00): done", self.message(wakes[1]))

    # protects: Rule
    def test_ready_mail_skips_the_wake_cooldown_and_other_mail_keeps_it(self):
        # Owner, 2026-12-13 (docs/features/session-mailbox.md, "When a letter is read"): a ГОТОВО reaches a Lead
        # woken just before.
        for text, sent in (("Mailbox: 1 letter\nЧЕКАЮ from «C: task» (10:00): ревʼю", 0),
                           ("Mailbox: 1 letter\nГОТОВО from «C: task» (10:00): done", 1)):
            self.reset_wakes()
            self.wake_state(ServiceNote=True, LastWake={LEAD: time.time()})
            self.mail_due((LEAD, LEAD_SID, ["L1"], text))
            log = self.run_watch(1, cooldown=120)
            self.assertEqual(sent, len(self.wakes()), (text, log))

    def mail_letter(self, name="20261213120000-abcd.json"):
        box = self.registry / "mail" / LEAD_SID
        box.mkdir(parents=True, exist_ok=True)
        (box / name).write_text("{}", encoding="utf-8")

    # protects: Flow
    def test_a_due_held_letter_starts_the_next_round_within_seconds(self):
        (self.bin / "mail-next.txt").write_text(f"next-due {int(time.time()) + 2}\n", encoding="utf-8")
        began = time.time()
        self.run_watch(2, "-GoPollSec", "1", interval=120)
        self.assertLess(time.time() - began, 60, "the look started the round, not the 120 s wait")
        self.assertEqual(2, len(self.sessions_calls("due")))

    # protects: Flow
    def test_a_new_letter_file_starts_the_next_round_within_seconds(self):
        self.mail_letter("20261213110000-0000.json")  # an old letter: no early round by itself

        def write_letter(proc):
            deadline = time.time() + 120
            while not self.sessions_calls("due") and time.time() < deadline and proc.poll() is None:
                time.sleep(0.2)
            time.sleep(1)
            self.mail_letter()
        began = time.time()
        self.run_watch(2, "-GoPollSec", "1", interval=120, started=write_letter)
        self.assertLess(time.time() - began, 100, "the new file started the round, not the 120 s wait")
        self.assertEqual(2, len(self.sessions_calls("due")))

    def late_line(self, key, text):
        with open(self.bin / "mail-late.txt", "a", encoding="utf-8") as f:
            f.write(json.dumps({"to": "C: task", "to_id": TASK, "key": key, "text": text}, ensure_ascii=False) + "\n")

    # protects: Flow
    def test_late_reason_reaches_the_manager_once_and_is_marked_and_a_new_reason_goes_again(self):
        self.registry_task()
        self.agents(lead="busy", task="idle")
        self.task_chat(1)
        text = "PC Service, причина затримки злиття - покажи власнику один рядок: Ще не злито: лист у Ліда з 12:08, причина невідома."
        self.late_line("L1|unknown", text)
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(["C: task"], [self.to(w) for w in wakes], log)
        self.assertEqual([text], self.message(wakes[0]).split("\n")[1:], "the line as given, no instruction line")
        self.assertTrue(any(line.startswith(f"LATE C: task L1|unknown [{TASK}]") for line in log), log)
        self.assertEqual([f"{TASK}|L1|unknown"], (self.bin / "mail-late-marks.txt").read_text(encoding="utf-8").split())
        self.late_line("L1|busy", text.replace("лист у Ліда з 12:08, причина невідома", "Лід зайнятий іншою роботою з 12:08"))
        self.run_watch(1)
        self.assertEqual(2, len(self.wakes()))
        self.assertIn("Лід зайнятий", self.message(self.wakes()[1]))

    # protects: Rule
    def test_late_is_told_when_the_last_wake_to_the_lead_failed(self):
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "fail": [LEAD], "transcripts": {LEAD: str(self.lead_transcript)}}), encoding="utf-8")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        self.run_watch(2, "-WakeUnreachableRetrySec", "0")
        late = self.sessions_calls("late")
        self.assertNotIn("--wake-failed", late[0], "round 1 runs before any send")
        self.assertIn("--wake-failed", late[-1])

    FINISHED_LINE =f"finished | C: task | {TASK} | done | k-fin"

    # protects: Rule
    def test_non_urgent_event_waits_while_the_owner_talks_with_the_lead_and_goes_after(self):
        (self.bin / "check.txt").write_text(self.FINISHED_LINE + "\n", encoding="utf-8")
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        self.assertEqual([["finished"]], [p["Kinds"] for p in pending], "held, not dropped")
        self.assertEqual(2, len(self.sessions_calls("talk")), "asked once per lead per round")
        (self.bin / "talk.txt").write_text("free\n", encoding="utf-8")
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(f"finished: C: task | {TASK} | done", self.message(wakes[0]).split("\n")[1])

    # protects: Rule
    def test_urgent_event_goes_to_the_lead_during_a_talk(self):
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual([], self.sessions_calls("talk"), "an urgent event needs no talk check")

    # protects: Rule
    def test_missed_report_goes_to_the_lead_at_once_during_a_talk_and_is_marked(self):
        # Owner, 2026-12-13 (docs/features/task-time-left.md, "Progress reports"): a missed progress report wakes the
        # Lead to check its Manager, with no hold.
        line = f"missed | C: task | {TASK} | no report for 10 min of work (last estimate ~20 min) | start:x#m2"
        (self.bin / "check.txt").write_text(line + "\n", encoding="utf-8")
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(f"missed: C: task | {TASK} | no report for 10 min of work (last estimate ~20 min)",
                         self.message(wakes[0]).split("\n")[1])
        self.assertEqual([], self.sessions_calls("talk"))
        self.assertEqual([f"missed|{TASK}|start:x#m2"], self.marks())

    def records(self, kind=None):
        f = self.tmp / "records" / "live.jsonl"
        rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
        return [row for row in rows if kind is None or row["kind"] == kind]

    def stub_import(self, code=0, said=""):
        """A records.py in the copied dev-kit that counts its calls and exits with `code`."""
        stub = self.plugins / "dev-kit" / "scripts" / "records" / "records.py"
        stub.write_text("import sys, os\n"
                        "open(os.path.join(os.environ['TEST_DIR'], 'import-calls.txt'), 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
                        f"print({said!r})\n"
                        f"sys.exit({code})\n", encoding="utf-8")
        return self.bin / "import-calls.txt"

    # protects: Flow
    def test_a_wake_leaves_its_records_and_never_the_message_text(self):
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        event_id = next(re.match(rf"WAKE {LEAD} (\S+) ", line).group(1) for line in log if line.startswith(f"WAKE {LEAD} "))
        pending = [(row["action"], row.get("reason")) for row in self.records("wake_pending") if row["evt"] == event_id]
        self.assertEqual([("add", "stale"), ("drop", "taken")], pending, self.records())
        sends = self.records("send_usage")
        self.assertEqual([(LEAD, event_id, True)], [(row["name"], row["evt"], row["ok"]) for row in sends], sends)
        self.assertEqual(LEAD_SID, sends[0]["target_session"])
        self.assertNotIn("waiting 25 min", (self.tmp / "records" / "live.jsonl").read_text(encoding="utf-8"),
                         "the text of a message is never recorded")
        changed = [row for row in self.records("wake_state") if row.get("name") == LEAD]
        self.assertTrue(changed and "LastWake" in changed[0]["changes"], self.records())

    # protects: Rule
    def test_a_decision_is_written_once_per_reason_not_every_round(self):
        # The lead is idle but its transcript is fresh: the move ask waits (idle_short) in every one of the 3 rounds.
        log = self.run_watch(3)
        rows = [row for row in self.records("decision") if row["name"] == LEAD and row["decision"] == "move_ask"]
        self.assertEqual(["idle_short"], [row["reason"] for row in rows], log)
        self.assertEqual(LEAD_SID, rows[0]["session"])
        self.age_transcript(60)  # now the ask is due: a new reason is a new row
        self.run_watch(1)
        rows = [row["reason"] for row in self.records("decision") if row["name"] == LEAD and row["decision"] == "move_ask"]
        self.assertEqual(["idle_short", "asked"], rows)

    # protects: Bug
    def test_a_failing_records_import_warns_once_and_does_not_break_the_round(self):
        calls = self.stub_import(code=3, said="boom")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(3)
        self.assertEqual(["WARN records import failed (exit 3): boom"], [line for line in log if "records import" in line], log)
        self.assertEqual(1, len(self.wakes()), "the wake of the round was sent")
        self.assertEqual(["import --quiet --max-seconds 40"], calls.read_text(encoding="utf-8").splitlines(),
                         "one import in 3 rounds: at most one per 5 minutes")

    # protects: Edge
    def test_the_import_runs_every_round_while_the_log_is_near_its_rotation_size_and_never_with_once(self):
        calls = self.stub_import()
        (self.pult / "logs" / "servers.log").write_text("2026-11-20T08:00:00 X " + "x" * int(0.95 * 1024 * 1024) + "\n", encoding="utf-8")
        self.run_watch(3)
        self.assertEqual(3, len(calls.read_text(encoding="utf-8").splitlines()))
        calls.unlink()
        self.run_watch(1, "-Once")
        self.assertFalse(calls.exists())


if __name__ == "__main__":
    unittest.main()
