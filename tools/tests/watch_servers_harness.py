"""Shared harness of the Watcher wake tests (test_watch_servers_events.py and the files next to it); it holds no tests.

The Watcher (plugins/pc-kit/scripts/watch-servers.ps1) wakes PC Service and the project leads by a cross-session message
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
        request = re.search(r"as its text, then write [^\n]*\.\n([^\n]*)\n", text)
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
class WatchServersWakeHarness(unittest.TestCase):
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
        shutil.copytree(PLUGINS / "agent-kit" / "scripts", self.plugins / "agent-kit" / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))  # question_count.py reads the end of a talk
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
        self.sizes(LEAD_SID, 200000)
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
        """What the fake `sessions.py size` prints: the lead and the task session at 200000 tokens (over the floor of the move ask), `sid` at `tokens`."""
        rows = {LEAD_SID: 200000, TASK: 200000, sid: tokens}
        (self.bin / "size.txt").write_text("".join(f"{k} | {v} | 1000000 | m\n" for k, v in rows.items()), encoding="utf-8")

    def wake_state(self, **state):
        # The lead and the task session have grown past their move baseline unless a test says otherwise (Test-MoveGrown).
        state.setdefault("MoveBase", {LEAD_SID: -1e6, TASK: -1e6})
        if "FillAsked" not in state:
            state.setdefault("FillTokens", {LEAD_SID: 1e9})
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
                   PC_MEMORY_SESSIONS_DIR=str(self.tmp / "claude-sessions"),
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

    def sessions_py(self, *words):
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), *words], env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state),
                       DEV_KIT_AGENTS_JSON=str(self.bin / "agents.json")), check=True, capture_output=True, timeout=60)

    def pause(self, session=None, hours_ago=5):
        """The marker `handoff save --pause` leaves (the lead's own, or a registry session's), written by hand."""
        at = time.time() - hours_ago * 3600
        marker = Path(self.registry) / (f"handoff-{session}.json" if session else "handoff.json")
        marker.write_text(json.dumps({"file": "pause-1.md", "saved": at, "go": False, "paused": True, "paused_at": at,
                                      "session": session or LEAD_SID}), encoding="utf-8")
        return marker

    def pending(self, target=LEAD):
        items = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        return [i for i in (items if isinstance(items, list) else [items]) if i and i["Target"] == target]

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

    def usage_log(self, rows):
        """rows: (hours ago, weekly per cent); the window resets in 3 days."""
        folder = self.tmp / "usage"
        folder.mkdir(exist_ok=True)
        now, resets = time.time(), int(time.time()) + 3 * 24 * 3600
        (folder / "usage-log.jsonl").write_text("".join(json.dumps(
            {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - h * 3600)), "week_pct": p,
             "week_resets": resets, "five_hour_pct": None}) + "\n" for h, p in rows), encoding="utf-8")

    def mail_due(self, *batches):
        """What the fake `mail due` prints: one JSON line per (to, to_id, ids, text)."""
        (self.bin / "mail-due.txt").write_text("".join(
            json.dumps({"to": to, "to_id": sid, "ids": ids, "text": text}, ensure_ascii=False) + "\n"
            for to, sid, ids, text in batches), encoding="utf-8")


class LimitNoticesHarness(WatchServersWakeHarness):
    """The helpers of the limit notice tests (limit_notices.py notices is stubbed)."""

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

    def notices(self, *lines):
        (self.bin / "notices.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def limit_texts(self):
        """target -> the limit lines of the messages sent to it."""
        out = {}
        for w in self.wakes():
            out.setdefault(self.to(w), []).extend(
                line for line in self.message(w).split("\n") if line.startswith("LIMITTEXT"))
        return out

    def wake_saved(self):
        return json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))
