"""Live records (docs/tech/record-store.md, "Live records"): the facts no file keeps are appended as one JSON line each to
`live.jsonl` of the records store. This file tests the Python writers (events.py, sessions.py) and the PowerShell
writer (plugins/pc-kit/scripts/records-lib.ps1). The watcher's own records are tested in test_watch_servers_records.py.
Every case writes to a temp folder: no test touches the real `~/.claude/records`."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS = ROOT / "plugins" / "dev-kit" / "scripts"
PULT_SCRIPTS = ROOT / "plugins" / "pc-kit" / "scripts"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "records"))
import events  # noqa: E402
import sessions  # noqa: E402

TASK = "aaaaaaaa-1111-2222-3333-000000000001"
NEXT = "bbbbbbbb-1111-2222-3333-000000000002"


class SessionRecordsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.project = self.tmp / "work"
        self.project.mkdir()
        self.records = self.tmp / "records"
        env = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.tmp / "state"), "RECORDS_DIR": str(self.records)})
        env.start()
        self.addCleanup(env.stop)

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = sessions.main(["--project", str(self.project), *argv])
            except SystemExit as exc:  # argparse refusing an option
                code = exc.code
        return code, out.getvalue() + err.getvalue()

    def add(self, session_id=TASK, *extra):
        return self.run_main("add", "--id", session_id, "--name", "M: x", "--worktree", "wt", "--task", "t.md", *extra)

    def lines(self, kind=None):
        f = self.records / "live.jsonl"
        rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
        return [row for row in rows if kind is None or row["kind"] == kind]

    def registry(self):
        path = sessions.registry_path(str(self.project))
        return json.loads(path.read_text(encoding="utf-8"))

    # protects: Flow
    def test_add_stores_task_id_and_reason_and_writes_a_registry_line(self):
        code, _ = self.add(TASK, "--task-id", "plans/x.md", "--reason", "fresh")
        self.assertEqual(0, code)
        record = self.registry()[0]
        self.assertEqual(("plans/x.md", "fresh", "t.md"), (record["task_id"], record["reason"], record["task"]))
        (row,) = self.lines("registry")
        self.assertEqual(("add", TASK, "plans/x.md", "fresh", "sessions"),
                         (row["action"], row["session"], row["task_id"], row["reason"], row["source"]))
        self.assertTrue(row["ts"].endswith("Z"))  # a UTC time stamp

    # protects: Rule
    def test_the_registry_line_keeps_a_task_only_as_a_plan_path(self):
        words = "Fix the very secret thing"
        self.run_main("add", "--id", TASK, "--name", "M: x", "--worktree", "wt", "--task", words)
        self.run_main("add", "--id", NEXT, "--name", "M: y", "--worktree", "wt", "--task", "plans/y.md (section 4)")
        first, second = self.lines("registry")
        self.assertNotIn("task", first)
        self.assertNotIn(words, json.dumps(first))
        self.assertEqual("plans/y.md", second["task"])
        self.assertEqual(words, self.registry()[0]["task"])  # the registry file itself keeps what it was given

    # protects: Rule
    def test_a_reason_code_outside_the_list_is_refused(self):
        code, said = self.add(TASK, "--reason", "because")
        self.assertEqual(2, code, said)
        self.assertFalse((self.records / "live.jsonl").exists())

    # protects: Flow
    def test_predecessor_change_end_and_rekey_are_each_a_registry_line(self):
        self.add(TASK)
        self.add(NEXT, "--predecessor", TASK)
        self.run_main("rekey", "--old", NEXT, "--new", "cccccccc-1111-2222-3333-000000000003")
        self.run_main("end", "--id", "cccccccc-1111-2222-3333-000000000003")
        rows = self.lines("registry")
        self.assertEqual(["add", "status", "add", "rekey", "end"], [row["action"] for row in rows])
        status = rows[1]
        self.assertEqual((TASK, "replaced", NEXT), (status["session"], status["status"], status["replaced_by"]))
        self.assertEqual(TASK, rows[2]["replaced"])
        self.assertEqual(NEXT, rows[3]["old_session"])
        self.assertEqual("done", rows[4]["status"])

    # protects: Flow
    def test_end_with_a_redone_outcome_writes_the_outcome_and_the_problem_line(self):
        self.add(TASK, "--task-id", "BACKLOG-7")
        code, _ = self.run_main("end", "--id", TASK, "--outcome", "redone")
        self.assertEqual(0, code)
        (outcome,) = self.lines("outcome")
        self.assertEqual(("redone", TASK, "BACKLOG-7"), (outcome["outcome"], outcome["session"], outcome["task_id"]))
        (problem,) = self.lines("problem")
        self.assertEqual(("task_redone", f"task_redone:{TASK}", "BACKLOG-7"),
                         (problem["problem_kind"], problem["key"], problem["task"]))

    # protects: Rule
    def test_an_accepted_outcome_has_no_problem_line_and_end_without_outcome_has_no_outcome_line(self):
        self.add(TASK)
        self.add(NEXT)
        self.run_main("end", "--id", TASK, "--outcome", "accepted", "--task-id", "plans/y.md")
        self.run_main("end", "--id", NEXT)
        self.assertEqual(["plans/y.md"], [row["task_id"] for row in self.lines("outcome")])
        self.assertEqual([], self.lines("problem"))

    # protects: Rule
    def test_records_py_outcome_and_events_outcome_write_the_same_lines(self):
        events.outcome("s1", "cancelled", project="P", name="n", task_id="t")
        first = [(row["kind"], row.get("problem_kind"), row.get("key")) for row in self.lines()]
        shutil.rmtree(self.records)
        import records
        records.main(["outcome", "--session", "s1", "--outcome", "cancelled", "--project", "P", "--name", "n", "--task-id", "t"])
        self.assertEqual(first, [(row["kind"], row.get("problem_kind"), row.get("key")) for row in self.lines()])
        self.assertEqual(["outcome", "problem"], [row["kind"] for row in self.lines()])

    # protects: Flow
    def test_handoff_and_restart_markers_write_their_lines(self):
        listing = self.tmp / "agents.json"
        listing.write_text(json.dumps([{"sessionId": TASK, "pid": 4242}]), encoding="utf-8")
        with mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(listing)}):
            self.run_main("handoff", "save", "--file", "handoff-1.md", "--session", TASK)
        self.run_main("handoff", "go", "--session", TASK)
        self.run_main("handoff", "clear", "--session", TASK)
        self.run_main("handoff", "clear", "--session", TASK)  # nothing left to clear: no line
        self.run_main("restart", "request", "--version", "0.1.9", "--clean")
        self.run_main("restart", "clear")
        self.assertEqual(["save", "go", "clear"], [row["action"] for row in self.lines("handoff")])
        self.assertEqual({"handoff-1.md"}, {row["file"] for row in self.lines("handoff")})
        self.assertEqual([("request", "0.1.9", True), ("clear", "0.1.9", None)],
                         [(row["action"], row["version"], row.get("clean")) for row in self.lines("restart")])

    # protects: Flow
    def test_size_with_wakes_writes_one_size_state_line_per_changed_offset(self):
        projects = self.tmp / "projects" / "p1"
        projects.mkdir(parents=True)
        transcript = projects / f"{TASK}.jsonl"
        transcript.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}}) + "\n",
                              encoding="utf-8")
        state = self.tmp / "size-state.json"
        with mock.patch.dict(os.environ, {"DEV_KIT_PROJECTS_DIR": str(projects.parent), "DEV_KIT_JOBS_DIR": str(self.tmp / "jobs")}):
            self.run_main("size", "--id", TASK, "--wakes", str(state))  # the first call stores the end
            self.run_main("size", "--id", TASK, "--wakes", str(state))  # nothing new: no line
            with open(transcript, "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"type": "user", "message": {"role": "user", "content": "hi"}}) + "\n")
            self.run_main("size", "--id", TASK, "--wakes", str(state))
        rows = self.lines("size_state")
        self.assertEqual(2, len(rows), rows)
        self.assertTrue(rows[0].get("first"))
        self.assertEqual(rows[0]["offset_to"], rows[1]["offset_from"])
        self.assertEqual(1, rows[1]["owner"])

    # protects: Edge
    def test_a_throwaway_run_writes_nothing_to_the_home_folder(self):
        home = self.tmp / "home"
        with mock.patch.dict(os.environ, {"USERPROFILE": str(home), "HOME": str(home)}):
            os.environ.pop("RECORDS_DIR")  # a state folder set by env and no records folder: a test run
            self.add(TASK, "--reason", "new")
        self.assertFalse((home / ".claude" / "records").exists())
        self.assertFalse(self.records.exists())

    # protects: Edge
    def test_a_records_folder_that_cannot_be_written_never_breaks_the_command(self):
        blocker = self.tmp / "blocked"
        blocker.write_text("a file where the folder should be", encoding="utf-8")
        with mock.patch.dict(os.environ, {"RECORDS_DIR": str(blocker / "sub")}):
            code, _ = self.add(TASK)
        self.assertEqual(0, code)


WRITER = ("import importlib.util, sys\n"
          "spec = importlib.util.spec_from_file_location('w', sys.argv[1])\n"
          "module = importlib.util.module_from_spec(spec)\n"
          "spec.loader.exec_module(module)\n"
          "for n in range(300):\n"
          "    module.append('x', worker=sys.argv[2], n=n, pad='p' * 300)\n")


class AtomicAppendTest(unittest.TestCase):
    # protects: Bug (two processes appending on Windows mixed or lost lines: the C runtime's append seeks, then writes)
    def test_six_processes_writing_300_lines_each_leave_1800_whole_lines(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        script = tmp / "writer.py"
        script.write_text(WRITER, encoding="utf-8")
        env = {**os.environ, "RECORDS_DIR": str(tmp / "records")}
        plugins = ROOT / "plugins"
        for path in (SCRIPTS / "records" / "events.py", plugins / "spend-kit" / "scripts" / "record_events.py",
                     plugins / "rules-kit" / "scripts" / "record_events.py"):
            live = tmp / "records" / "live.jsonl"
            live.unlink(missing_ok=True)
            procs = [subprocess.Popen([sys.executable, "-I", "-X", "utf8", str(script), str(path), str(worker)], env=env)
                     for worker in range(6)]
            self.assertEqual([0] * 6, [proc.wait(timeout=150) for proc in procs])
            found = [json.loads(line) for line in live.read_text(encoding="utf-8").splitlines()]  # a mixed line fails here
            self.assertEqual(1800, len(found), path.name)
            for worker in range(6):
                self.assertEqual(list(range(300)), sorted(row["n"] for row in found if row["worker"] == str(worker)), path.name)


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the PowerShell writer runs on Windows PowerShell")
class WriteRecordTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def run_ps(self, body, env=None):
        script = f". '{PULT_SCRIPTS / 'records-lib.ps1'}'\n{body}\n"
        file = self.tmp / "t.ps1"
        file.write_text(script, encoding="utf-8-sig")
        full = {k: v for k, v in os.environ.items() if k not in ("RECORDS_DIR", "DEV_KIT_STATE_DIR")}
        full.update(env or {})
        return subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(file)], env=full,
                              capture_output=True, timeout=120)

    # protects: Flow
    def test_one_utf8_line_without_bom_with_the_fixed_keys_first(self):
        folder = self.tmp / "rec"
        done = self.run_ps("Write-Record 'x' @{ name = 'L: caf' + [char]0x00e9; reason = ''; zeta = 1; session = 'abc'; skip = $null }\n"
                           "Write-Record 'y' @{ kind = 'bad'; ts = 'bad' }", {"RECORDS_DIR": str(folder)})
        self.assertEqual(0, done.returncode, done.stderr)
        raw = (folder / "live.jsonl").read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        first, second = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
        self.assertEqual(["ts", "kind", "session", "name", "zeta"], list(first))
        self.assertEqual("L: café", first["name"])
        self.assertTrue(first["ts"].endswith("Z"))
        self.assertEqual("y", second["kind"])  # an extra key named kind or ts never replaces the fixed one
        self.assertNotEqual("bad", second["ts"])

    # protects: Edge
    def test_a_throwaway_run_writes_nothing_and_an_unwritable_folder_never_throws(self):
        home = self.tmp / "home"
        env = {"USERPROFILE": str(home), "DEV_KIT_STATE_DIR": str(self.tmp / "state")}
        self.assertEqual(0, self.run_ps("Write-Record 'x' @{ a = 1 }", env).returncode)
        self.assertEqual(0, self.run_ps("$RecordsOff = $true\nWrite-Record 'x' @{ a = 1 }", {"USERPROFILE": str(home)}).returncode)
        self.assertFalse((home / ".claude").exists())
        blocker = self.tmp / "blocked"
        blocker.write_text("x", encoding="utf-8")
        done = self.run_ps("$ErrorActionPreference = 'Stop'\nWrite-Record 'x' @{ a = 1 }\n'alive'", {"RECORDS_DIR": str(blocker / "sub")})
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertIn(b"alive", done.stdout)


if __name__ == "__main__":
    unittest.main()
