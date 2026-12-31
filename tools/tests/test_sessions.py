import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "plugins" / "dev-kit" / "scripts"))
import dev_kit_state  # noqa: E402
import session_transcripts  # noqa: E402
import sessions  # noqa: E402


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class SessionsTestCase(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.tmp = tmp
        self.state = tmp / "state"
        self.projects = tmp / "projects"
        (self.projects / "p1").mkdir(parents=True)
        self.project = tmp / "work"
        self.project.mkdir()
        self.jobs = tmp / "jobs"  # no job: transcripts are found by file name unless a test writes a job state
        env = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.state), "DEV_KIT_PROJECTS_DIR": str(self.projects),
                                           "DEV_KIT_JOBS_DIR": str(self.jobs),
                                           "RECORDS_DIR": str(tmp / "records"),
                                           sessions.NIGHT_ENV: "0-0"})  # the live records: never the real store
        env.start()
        self.addCleanup(env.stop)
        grace = mock.patch.object(sessions, "NEW_GRACE", 0)  # most tests register a session just now
        grace.start()
        self.addCleanup(grace.stop)

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sessions.main(["--project", str(self.project), *argv])
        return code, out.getvalue() + err.getvalue()

    def add(self, session_id, name="C: x", **extra):
        argv = ["add", "--id", session_id, "--name", name, "--worktree", "wt", "--task", "t.md"]
        for key, value in extra.items():
            if value:  # True is a flag without a value
                argv += [f"--{key}"] + ([] if value is True else [value])
        return self.run_main(*argv)

    def records(self):
        return json.loads((dev_kit_state.project_state_dir(self.project) / "sessions.json").read_text())

    def transcript(self, session_id, entries):
        lines = [json.dumps(entry) for entry in entries]
        (self.projects / "p1" / f"{session_id}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    @staticmethod
    def assistant(i, c, r, model="claude-haiku-4-5-20251001"):  # a 200K model unless a test says otherwise
        usage = {"input_tokens": i, "cache_creation_input_tokens": c, "cache_read_input_tokens": r, "output_tokens": 5}
        return {"type": "assistant", "message": {"role": "assistant", "model": model, "usage": usage}}

    def test_add_list_end(self):
        self.assertEqual(0, self.add("a1")[0])
        code, output = self.run_main("list")
        self.assertEqual(0, code)
        self.assertIn("C: x | a1 | wt | t.md |", output)
        self.assertEqual(0, self.run_main("end", "--id", "a1")[0])
        self.assertIn("no active sessions", self.run_main("list")[1])
        record = self.records()[0]
        self.assertEqual("done", record["status"])
        self.assertTrue(record["ended"])

    def test_duplicate_and_unknown_id(self):
        self.add("a1")
        self.assertEqual(1, self.add("a1")[0])
        self.assertEqual(1, self.run_main("end", "--id", "zz")[0])

    def test_end_by_short_id(self):
        self.add("abcd1234-0000")
        self.add("abcd9999-0000")
        self.assertEqual(1, self.run_main("end", "--id", "abcd")[0])  # too short
        self.assertEqual(1, self.run_main("end", "--id", "")[0])
        self.assertEqual(0, self.run_main("end", "--id", "abcd1234")[0])
        self.assertEqual("done", self.records()[0]["status"])
        self.assertEqual("active", self.records()[1]["status"])
        self.assertEqual(0, self.add("abcd5555-0000", predecessor="abcd9999")[0])
        self.assertEqual("replaced", self.records()[1]["status"])
        self.assertEqual("abcd9999-0000", self.records()[2]["predecessor"])

    def test_predecessor_marked_replaced(self):
        self.add("a1")
        self.assertEqual(0, self.add("a2", name="C: y", predecessor="a1", parent="p0")[0])
        records = self.records()
        self.assertEqual("replaced", records[0]["status"])
        self.assertEqual("a1", records[1]["predecessor"])
        self.assertEqual("p0", records[1]["parent"])
        self.assertEqual(1, self.add("a3", predecessor="nope")[0])

    def test_fill_sums_last_assistant_message(self):
        self.add("a1")
        self.transcript("a1", [self.assistant(1, 1, 1), {"type": "user"}, self.assistant(10, 200, 99790), {"type": "user"}])
        code, output = self.run_main("fill")
        self.assertEqual(0, code)
        self.assertIn("100000 tokens | window 200000 | 50% OVER", output)

    def test_fill_under_limit_and_window(self):
        self.add("a1")
        self.transcript("a1", [self.assistant(0, 0, 50000)])
        self.assertNotIn("OVER", self.run_main("fill")[1])
        self.assertIn("window 1000000 | 5%", self.run_main("fill", "--window", "1000000")[1])
        self.assertIn("OVER", self.run_main("fill", "--limit", "0.2")[1])

    def test_fill_default_limit_is_a_third(self):
        self.add("a1")
        self.transcript("a1", [self.assistant(0, 0, 64000)])
        self.assertNotIn("OVER", self.run_main("fill")[1])
        self.transcript("a1", [self.assistant(0, 0, 68000)])
        self.assertIn("OVER", self.run_main("fill")[1])

    # protects: Rule
    def test_a_chat_with_a_heavy_reload_has_more_room(self):
        # Owner, 2026-12-31: a session whose work needs much code in view was compacted again and again.
        def chat(first, at_20, now, answers=25):
            rows = [{"type": "user", "message": {"content": first}}]
            for number in range(1, answers + 1):
                row = self.assistant(0, 0, at_20 if number <= 20 else now, model="claude-opus-5-6")
                row["message"]["id"] = f"m{number}"
                rows += [row, row]  # one answer stands in several rows
            rows.append({**self.assistant(0, 0, 999000, model="claude-opus-5-6"), "isSidechain": True})
            self.transcript("a1", rows)
        load = "<command-message>x</command-message>\n<command-name>/continue-work-in-another-context</command-name>\n<command-args>load h.md</command-args>"
        lead = "<command-name>/dev-kit:project-lead</command-name>\n<command-args>handoff: h.md</command-args>"
        self.add("a1")
        for first, at_20, now, answers, over in (
                (load, 214000, 390000, 25, False), (load, 214000, 400000, 25, True), (lead, 214000, 390000, 25, False),
                ("/continue-work-in-another-context load h.md", 214000, 390000, 25, False),
                (load, 200000, 340000, 25, True), ("нова робота", 214000, 340000, 25, True), (load, 340000, 340000, 19, True)):
            with self.subTest(first=first[-20:], at_20=at_20, now=now, answers=answers):
                chat(first, at_20, now, answers)
                self.assertEqual(over, "OVER" in self.run_main("fill")[1])
                self.assertEqual(over, "OVER" in self.run_main("fill", "--self", "a1")[1])
                self.assertEqual(not over or now == 400000, " | limit=0.4" in self.run_main("size", "--id", "a1")[1])
        chat(load, 214000, 340000)
        self.assertIn("OVER", self.run_main("fill", "--limit", "0.3")[1], "a limit given by hand stands")

    # protects: Rule
    def test_a_talk_at_its_end_is_not_told_of_its_fill(self):
        # Owner, 2026-12-31: a talk got the compact 20 s after it asked «Це все, що хотів обговорити?».
        self.add("a1")
        self.live_list("a1")
        def chat(*texts):
            rows = []
            for kind, text in texts:
                row = self.assistant(0, 0, 340000, model="claude-opus-5-6") if kind == "a" else {"type": "user", "origin": {"kind": "human"}, "message": {}}
                row["message"]["content"] = [{"type": "text", "text": text}]
                rows.append(row)
            self.transcript("a1", rows)
        end = ("a", "$\\color{D9A05B}{\\bullet}$ **Кінець розмови:** готово. Це все, що хотів обговорити?")
        for texts, told, word in (([("u", "роби"), end], False, "asked"), ([end, ("u", "ще одне"), ("a", "Зроблено.")], True, "open")):
            with self.subTest(word):
                chat(*texts)
                self.assertEqual(told, "fill | " in self.run_main("check", "--id", "a1")[1])
                self.assertEqual(told, "OVER" in self.run_main("fill")[1])
                self.assertEqual((0, word + "\n"), self.run_main("ended", "--id", "a1"))

    def test_fill_one_million_model(self):
        self.add("a1")
        self.transcript("a1", [self.assistant(0, 0, 300000, model="claude-opus-4-6[1m]")])
        self.assertIn("window 1000000 | 30%", self.run_main("fill")[1])

    def test_fill_native_one_million_model_without_suffix(self):
        # Seen live: a fresh Sonnet 5.5 Manager at 80k tokens showed 40% against an assumed 200K window.
        self.add("a1")
        self.transcript("a1", [self.assistant(0, 0, 80000, model="claude-sonnet-5-5")])
        self.assertIn("window 1000000 | 8%", self.run_main("fill")[1])

    def test_window_for_models(self):
        one_m, two_k = sessions.NATIVE_1M_WINDOW, sessions.DEFAULT_WINDOW
        cases = {"claude-opus-5-5": one_m, "claude-sonnet-5-5": one_m, "claude-haiku-5-5": one_m,
                 "claude-fable-5-2": one_m, "claude-opus-4-7": one_m, "sonnet": one_m,
                 "claude-haiku-4-5-20251001": two_k, "claude-sonnet-4-6": two_k, "claude-opus-4-6": two_k,
                 "claude-sonnet-4-6[1m]": one_m, "": two_k}
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_DISABLE_1M_CONTEXT": ""}):
            for model, window in cases.items():
                self.assertEqual(window, sessions.window_for(model), model)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_DISABLE_1M_CONTEXT": "1"}):
            self.assertEqual(two_k, sessions.window_for("claude-opus-5-5"))

    def test_fill_large_transcript_reads_from_end(self):
        self.add("a1")
        filler = [{"type": "user", "text": "x" * 1000}] * 2000
        self.transcript("a1", [self.assistant(7, 0, 0)] + filler)
        self.assertIn("7 tokens", self.run_main("fill")[1])

    def test_fill_skips_zero_usage_messages(self):
        self.add("a1")
        self.transcript("a1", [self.assistant(3, 0, 40), self.assistant(0, 0, 0)])
        self.assertIn("43 tokens", self.run_main("fill")[1])

    def test_fill_non_ascii_and_chunk_boundary(self):
        self.add("a1")
        entries = [self.assistant(5, 0, 0)] + [{"type": "user", "text": "Привіт, світе " * 20}] * 30
        self.transcript("a1", entries)
        path = self.projects / "p1" / "a1.jsonl"
        for chunk in (7, 64, 1000, 4097):
            with mock.patch.object(session_transcripts, "CHUNK", chunk):
                self.assertEqual((5, "claude-haiku-4-5-20251001"), sessions.last_usage(path), chunk)
        # a usage line cut in the middle by the first read must still be found whole
        self.transcript("a1", [self.assistant(9, 0, 0, model="модель")] + [{"type": "user", "text": "й" * 50}] * 3)
        lines = path.read_bytes().split(b"\n")
        with mock.patch.object(session_transcripts, "CHUNK", len(lines[-2]) + len(lines[-3]) + 10):
            self.assertEqual((9, "модель"), sessions.last_usage(path))

    def test_fill_missing_transcript(self):
        self.add("a1")
        code, output = self.run_main("fill")
        self.assertEqual(0, code)
        self.assertIn("a1 | no transcript", output)

    def test_unreadable_registry(self):
        (dev_kit_state.project_state_dir(self.project) / "sessions.json").write_text("{nope", encoding="utf-8")
        self.assertEqual(2, self.run_main("list")[0])

    def test_state_dir_same_for_worktrees(self):
        repo = self.tmp / "repo"
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i")
        git(repo, "worktree", "add", "-q", str(self.tmp / "wt"), "-b", "side")
        first = dev_kit_state.project_state_dir(repo)
        self.assertEqual(first, dev_kit_state.project_state_dir(self.tmp / "wt"))
        self.assertTrue(first.name.startswith("repo-"))
        self.assertNotEqual(first, dev_kit_state.project_state_dir(self.project))

    def others_setup(self):
        """A repo on main with a worktree on branch `side` (one committed, one untracked file), and a session list."""
        repo, wt = self.tmp / "repo", self.tmp / "repo" / ".claude" / "worktrees" / "side"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i")
        git(repo, "worktree", "add", "-q", str(wt), "-b", "side")
        (wt / "a.md").write_text("a", encoding="utf-8")
        git(wt, "add", "a.md")
        git(wt, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "a")
        (wt / "b.py").write_text("b", encoding="utf-8")
        self.project = repo
        agents = [
            {"sessionId": "me", "name": "M: me", "cwd": str(repo), "kind": "background", "status": "busy"},
            {"sessionId": "lead", "name": "L: repo", "cwd": str(repo), "kind": "background", "status": "idle"},
            {"sessionId": "r1", "name": "Retro: repo", "cwd": str(repo), "kind": "background", "status": "busy"},
            {"sessionId": "d1", "name": "Docs: repo", "cwd": str(repo), "kind": "background",
             "status": "busy"},
            # Edge: sessions that still run under the old titles are left out too
            {"sessionId": "lead-old", "name": "P: repo", "cwd": str(repo), "kind": "background", "status": "idle"},
            {"sessionId": "r1-old", "name": "Ретро: repo", "cwd": str(repo), "kind": "background", "status": "busy"},
            {"sessionId": "d1-old", "name": "Документація: repo", "cwd": str(repo), "kind": "background",
             "status": "busy"},
            {"sessionId": "c1", "name": "M: side", "cwd": str(wt), "kind": "background", "status": "busy",
             "state": "working"},
            {"sessionId": "o1", "name": "Own idea", "cwd": str(repo), "kind": "interactive", "status": "idle"},
            {"sessionId": "x1", "name": "Elsewhere", "cwd": str(self.tmp), "kind": "interactive", "status": "idle"},
        ]
        listing = self.tmp / "agents.json"
        listing.write_text(json.dumps(agents), encoding="utf-8")
        env = mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(listing), "CLAUDE_CODE_SESSION_ID": "me"})
        env.start()
        self.addCleanup(env.stop)
        self.add("c1", name="M: side")
        return repo, wt

    def test_others_lists_sessions_of_this_repo(self):
        _, wt = self.others_setup()
        self.transcript("c1", [
            {"type": "user", "isMeta": True, "message": {"content": "<local-command-caveat>x</local-command-caveat>"}},
            {"type": "user", "origin": {"kind": "human"}, "message": {"content": "<command-name>/x</command-name>"
                                                                               "<command-args>Fix login</command-args>"}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "noise"}]}},
            {"type": "user", "isMeta": True, "origin": {"kind": "peer", "body": "Full task:  login bug"},
             "message": {"content": "wrapper"}},
            {"type": "user", "origin": {"kind": "human"}, "message": {"content": "third, not shown"}},
        ])
        code, output = self.run_main("others", "--json")
        self.assertEqual(0, code)
        rows = {row["sessionId"]: row for row in json.loads(output)}
        # not the caller, the lead, the retro, the docs session (old titles too) or another repo's session
        self.assertEqual({"c1", "o1"}, set(rows))
        self.assertEqual("lead", rows["c1"]["startedBy"])
        self.assertEqual("owner", rows["o1"]["startedBy"])
        self.assertEqual("side", rows["c1"]["branch"])
        self.assertEqual("working", rows["c1"]["status"])
        self.assertEqual(["a.md", "b.py"], rows["c1"]["files"])
        self.assertEqual("Fix login // Full task: login bug", rows["c1"]["task"])
        self.assertEqual("main", rows["o1"]["branch"])
        self.assertEqual([], rows["o1"]["files"])
        text = self.run_main("others")[1]
        self.assertIn("M: side | background working | started by lead | branch side |", text)
        self.assertIn("  files: a.md, b.py", text)
        self.assertIn(f"| {wt} | no link", text)
        self.assertIn("  task: (no transcript)", text)  # o1 has none

    def test_others_none_self_flag_and_unreadable_list(self):
        self.others_setup()
        with mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(self.tmp / "agents.json")}):
            (self.tmp / "agents.json").write_text(json.dumps([{"sessionId": "me", "cwd": str(self.project)}]))
            self.assertIn("no other sessions", self.run_main("others")[1])
            self.assertIn("(no name)", self.run_main("others", "--self", "other")[1])
            (self.tmp / "agents.json").write_text("{not json")
            self.assertEqual(3, self.run_main("others")[0])

    def test_others_task_text_is_cut(self):
        self.others_setup()
        self.transcript("c1", [{"type": "user", "message": {"content": "w " * 1000}}])
        rows = {row["sessionId"]: row for row in json.loads(self.run_main("others", "--json")[1])}
        self.assertEqual(sessions.TASK_CHARS + 3, len(rows["c1"]["task"]))


    def listing(self, agents):
        listing = self.tmp / "agents.json"
        listing.write_text(json.dumps(agents), encoding="utf-8")
        env = mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(listing)})
        env.start()
        self.addCleanup(env.stop)
        return listing

    def lock(self):
        return dev_kit_state.project_state_dir(self.project) / sessions.WATCH_LOCK

    def test_watch_exits_when_a_registered_session_is_gone(self):
        self.add("c1-live-session", name="C: live")
        self.add("c2-dead-session", name="C: dead")
        self.listing([{"sessionId": "c1-live-session", "pid": 11, "state": "working"}])  # c2 is not in the list
        code, out = self.run_main("watch", "--interval", "0")
        self.assertEqual(0, code)
        self.assertEqual("gone: C: dead | c2-dead-session | not in the session list\n", out)
        self.assertFalse(self.lock().exists())

    def test_watch_and_state_report_stopped_and_missing_sessions_as_gone(self):  # Rule
        self.add("c1-stopped-session", name="C: stopped")
        self.add("c2-missing-session", name="C: missing")
        self.listing([{"sessionId": "c1-stopped-session", "state": "stopped"}])
        gone = sessions.gone_sessions([("C: stopped", "c1-stopped-session"), ("C: missing", "c2-missing-session")],
                                      sessions.agents_list(include_ended=True))
        self.assertEqual([("C: stopped", "c1-stopped-session", "stopped"),
                          ("C: missing", "c2-missing-session", "not in the session list")], gone)
        self.assertEqual(["C: stopped | c1-stopped-session | closed | no process, the watcher may respawn it; (no reply text)",
                          "C: missing | c2-missing-session | gone | (no reply text)"], self.state_lines())

    def test_state_calls_a_closed_session_gone_only_after_the_check_grace(self):  # Rule: a reboot must not end a C
        self.add("c1-closed-session", name="C: closed")
        self.listing([{"sessionId": "c1-closed-session", "state": "stopped"}])  # after a reboot: listed, no pid
        closed = dev_kit_state.project_state_dir(self.project) / sessions.CLOSED
        closed.write_text(json.dumps({"c1-closed-session": time.time() - 60}), encoding="utf-8")
        self.assertEqual(["C: closed | c1-closed-session | closed | no process, the watcher may respawn it; (no reply text)"],
                         self.state_lines())
        closed.write_text(json.dumps({"c1-closed-session": time.time() - sessions.CLOSED_GRACE - 1}), encoding="utf-8")
        self.assertEqual(["C: closed | c1-closed-session | gone | (no reply text)"], self.state_lines())
        self.assertEqual("active", self.records()[0]["status"])  # state never ends a record

    def test_watch_missing_session_and_short_ids(self):
        self.listing([{"sessionId": "aaaaaaaa-1111", "name": "C: a", "pid": 1, "state": "done"}])
        code, out = self.run_main("watch", "--id", "aaaaaaaa", "--id", "bbbbbbbb", "--interval", "0")
        self.assertEqual(0, code)
        self.assertEqual("gone: (no name) | bbbbbbbb | not in the session list\n", out)

    def test_watch_waits_then_wakes_on_a_session_that_ends(self):
        self.add("c1-session", name="C: x")
        listing = self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        rounds = []

        def sleep(_seconds):
            rounds.append(1)
            if len(rounds) == 2:
                listing.write_text("[]", encoding="utf-8")

        with mock.patch.object(sessions.time, "sleep", sleep):
            code, out = self.run_main("watch", "--interval", "1")
        self.assertEqual((0, 2), (code, len(rounds)))
        self.assertIn("gone: C: x | c1-session | not in the session list", out)

    def test_watch_time_limit_and_nothing_to_watch(self):
        code, out = self.run_main("watch", "--interval", "0")
        self.assertEqual((5, "nothing to watch\n"), (code, out))
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")
        self.assertEqual((4, "time limit: 0.5 min, all alive\n"), (code, out))

    def test_watch_one_watcher_per_project(self):
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        lock = self.lock()
        lock.write_text(json.dumps({"pid": 999999, "beat": time.time()}), encoding="utf-8")

        def live_holder_beats(_seconds):
            lock.write_text(json.dumps({"pid": 999999, "beat": time.time() + 1}), encoding="utf-8")

        with mock.patch.object(sessions.time, "sleep", live_holder_beats), \
                mock.patch.object(sessions, "pid_alive", lambda _pid: True):
            code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")
        self.assertEqual((6, "already watching: pid 999999\n"), (code, out))
        self.assertTrue(lock.exists())

    def test_watch_takes_over_the_lock_of_a_killed_watcher(self):
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        self.lock().write_text(json.dumps({"pid": 999999, "beat": time.time() - 170}), encoding="utf-8")
        clock = [time.time()]

        def sleep(seconds):
            clock[0] += seconds

        with mock.patch.object(sessions.time, "sleep", sleep), \
                mock.patch.object(sessions.time, "time", lambda: clock[0]), \
                mock.patch.object(sessions, "pid_alive", lambda _pid: True):  # only the stale beat shows it is dead
            code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")
        self.assertEqual((4, "time limit: 0.5 min, all alive\n"), (code, out))
        self.assertFalse(self.lock().exists())

    def test_take_lock_takes_at_once_the_lock_of_a_dead_pid(self):  # Bug
        # Without this a watcher killed on low memory blocks the new one for 3 intervals (3 minutes).
        lock = self.lock()
        lock.write_text(json.dumps({"pid": 999999, "beat": time.time()}), encoding="utf-8")  # fresh beat
        with mock.patch.object(sessions, "pid_alive", lambda _pid: False), \
                mock.patch.object(sessions.time, "sleep", side_effect=AssertionError("must not wait")):
            self.assertIsNone(sessions.take_lock(lock, 60))
        self.assertEqual(os.getpid(), json.loads(lock.read_text(encoding="utf-8"))["pid"])

    def test_pid_alive_tells_a_live_process_from_an_ended_one(self):  # Edge
        self.assertTrue(sessions.pid_alive(os.getpid()))
        child = subprocess.Popen([sys.executable, "-c", "pass"])
        child.wait()
        self.assertFalse(sessions.pid_alive(child.pid))
        for bad in (None, 0, -1, "12", True):
            self.assertFalse(sessions.pid_alive(bad))

    def watch_with_clock(self, listing, on_sleep=None):
        """Run the registry watcher on a fake clock; returns (code, out, seconds waited)."""
        clock = [0.0]

        def sleep(seconds):
            clock[0] += seconds
            if on_sleep:
                on_sleep(clock[0], listing)

        with mock.patch.object(sessions.time, "sleep", sleep), \
                mock.patch.object(sessions.time, "monotonic", lambda: clock[0]):
            code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "20")
        return code, out, clock[0]

    def test_watch_gives_every_session_without_a_pid_the_grace_whatever_its_state(self):  # Rule
        # Live facts: an idle session shows done with a pid and keeps done after its process dies; Claude Code's own
        # retire leaves stopped, the same as `claude stop`.
        self.add("c1-session", name="C: x")
        for state in ("done", "stopped", "blocked"):
            listing = self.listing([{"sessionId": "c1-session", "state": state}])
            code, out, waited = self.watch_with_clock(listing)
            self.assertEqual((0, f"gone: C: x | c1-session | {state}\n"), (code, out), state)
            self.assertEqual(sessions.CLOSED_GRACE, waited, state)

    def test_watch_forgets_a_closed_session_that_comes_back(self):  # Rule
        self.add("c1-session", name="C: x")
        listing = self.listing([{"sessionId": "c1-session", "state": "blocked"}])
        closed, back = [{"sessionId": "c1-session", "state": "blocked"}], [{"sessionId": "c1-session", "pid": 7}]

        def on_sleep(at, path):
            if at == 120:
                path.write_text(json.dumps(back), encoding="utf-8")
            elif at == 180:
                path.write_text(json.dumps(closed), encoding="utf-8")

        code, out, waited = self.watch_with_clock(listing, on_sleep)
        self.assertEqual((0, "gone: C: x | c1-session | blocked\n"), (code, out))
        self.assertEqual(180 + sessions.CLOSED_GRACE, waited)  # the grace starts again, not at the first closing

    def test_watch_keeps_quiet_when_the_last_session_ends(self):
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        calls, clock = [], [0.0]

        def sleep(seconds):
            calls.append(1)
            clock[0] += seconds
            if len(calls) == 1:
                self.run_main("end", "--id", "c1-session")

        with mock.patch.object(sessions.time, "sleep", sleep), \
                mock.patch.object(sessions.time, "monotonic", lambda: clock[0]):
            code, out = self.run_main("watch", "--interval", "10", "--max-minutes", "0.5")
        self.assertEqual((5, "nothing to watch\n"), (code, out))
        self.assertEqual(3, len(calls))  # waited for the time limit, no early wake-up

    def test_watch_survives_a_momentary_unreadable_registry(self):
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        real_load = sessions.load
        calls = []

        def flaky_load(path):
            calls.append(1)
            if len(calls) == 2:  # the first call is main's own read, the second the watcher's first round
                raise sessions.Unreadable("busy")
            return real_load(path)

        clock = [0.0]

        def sleep(seconds):
            clock[0] += seconds

        with mock.patch.object(sessions, "load", flaky_load), mock.patch.object(sessions.time, "sleep", sleep), \
                mock.patch.object(sessions.time, "monotonic", lambda: clock[0]):
            code, out = self.run_main("watch", "--interval", "10", "--max-minutes", "0.5")
        self.assertEqual((4, "time limit: 0.5 min, all alive\n"), (code, out))
        self.assertGreaterEqual(len(calls), 3)

    def test_watch_unreadable_list_gives_up_after_several_rounds(self):
        self.add("c1-session")
        with mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(self.tmp / "missing.json")}), \
                mock.patch.object(sessions.time, "sleep") as sleep:
            code, out = self.run_main("watch", "--interval", "1")
        self.assertEqual(3, code)
        self.assertEqual(sessions.WATCH_FAILURES - 1, sleep.call_count)
        self.assertIn("could not be read", out)

    @staticmethod
    def reply(text, **extra):
        return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]},
                **extra}

    @staticmethod
    def human(text):
        return {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": text}}

    def state_lines(self, *argv):
        code, out = self.run_main("state", *argv)
        self.assertEqual(0, code, out)
        return out.splitlines()

    def test_add_owner_flag_is_stored_only_when_given(self):  # Rule
        self.add("a1")
        self.run_main("add", "--id", "a2", "--name", "Own", "--worktree", "wt", "--task", "t", "--owner")
        records = self.records()
        self.assertNotIn("owner", records[0])
        self.assertIs(True, records[1]["owner"])

    def test_state_has_four_outcomes(self):  # Flow
        for name in ("busy", "idle", "dead", "done"):
            self.add(f"{name}-session", name=f"S: {name}", owner=name == "done")
        self.listing([
            {"sessionId": "busy-session", "pid": 1, "status": "busy"},
            {"sessionId": "idle-session", "pid": 2, "status": "waiting", "waitingFor": "approval"},
            {"sessionId": "dead-session", "status": "stopped"},
            {"sessionId": "done-session", "pid": 4, "status": "idle"},
        ])
        self.transcript("busy-session", [self.human("go"), self.reply("Reading the files.")])
        self.transcript("idle-session", [self.reply("Which arbiter do you mean?")])
        self.transcript("done-session", [self.reply("Fixed it.\n\nРоботу завершено.")])
        lines = self.state_lines()
        self.assertEqual(["S: busy | busy-session | working | Reading the files.",
                          "S: idle | idle-session | waiting | Which arbiter do you mean?",
                          "S: dead | dead-session | closed | no process, the watcher may respawn it; (no reply text)",
                          "S: done | done-session | finished | Fixed it."], lines)

    @staticmethod
    def sent(to, text, stamp):
        return {"type": "assistant", "timestamp": stamp, "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "t1", "name": "SendMessage", "input": {"to": to, "message": text}}]}}

    def answers_lines(self, *argv):
        code, out = self.run_main("answers", *argv)
        self.assertEqual(0, code, out)
        return out.splitlines()

    def test_answers_shows_the_owner_answer_after_the_last_report(self):  # Bug
        # 2026-11-21: the owner said «Так» in a discussion after its report; the lead asked him again.
        self.add("d1", name="Discuss: x")
        self.listing([{"sessionId": "d1", "pid": 1, "status": "idle"}])
        self.transcript("d1", [
            self.human("old talk"), self.sent("L: x", "ПИТАННЯ old", "2026-11-21T09:00:00Z"),
            self.human("між"), self.sent("L: x", "ЗАКРИТО plan agreed", "2026-11-21T10:11:00Z"),
            self.reply("Закриваю цю сесію обговорення?"),
            {"type": "user", "timestamp": "2026-11-21T10:19:16Z", "origin": {"kind": "human"},
             "message": {"role": "user", "content": "Так"}},
            {"type": "user", "origin": {"kind": "peer", "body": "the Lead asks something"}, "message": {"content": "x"}},
            self.reply("Закрито."),
            self.sent("ad9edd9da0e244387", "subagent follow-up", "2026-11-21T10:20:00Z"),  # not a report
        ])
        lines = self.answers_lines()
        self.assertEqual(3, len(lines), lines)
        self.assertTrue(lines[0].startswith("Discuss: x | d1 | after report 2026-11-21 "), lines[0])
        self.assertTrue(lines[0].endswith(" | 1 owner message"), lines[0])
        self.assertTrue(lines[1].endswith(" owner: Так"), lines[1])
        self.assertEqual("  session after it: Закрито.", lines[2])

    def test_answers_counts_a_mail_send_as_the_report(self):  # Rule: docs/features/session-mailbox.md, "The retro"
        self.add("c1")
        self.listing([{"sessionId": "c1", "pid": 1, "status": "idle"}])
        call = {"type": "assistant", "timestamp": "2026-12-04T10:00:00Z", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "b1", "name": "Bash",
             "input": {"command": 'dev-kit-sessions mail send --to "L: x" --text-file q.md --wait 10 --why x'}}]}}
        echo = {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "b1",
             "content": [{"type": "text", "text": "mail sent | to=L: x | id=20261204100000-abcd | kind=ПИТАННЯ | wait=10"}]}]}}
        failed = {"type": "assistant", "timestamp": "2026-12-04T11:00:00Z", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "b2", "name": "Bash", "input": {"command": "dev-kit-sessions mail send --to x"}}]}}
        refused = {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "b2", "content": "send this with SendMessage: ..."}]}}
        self.transcript("c1", [self.human("old"), call, echo, self.human("Так"), failed, refused, self.reply("ok")])
        lines = self.answers_lines()
        self.assertTrue(lines[0].startswith("C: x | c1 | after report 2026-12-04 "), lines[0])
        self.assertTrue(lines[1].endswith(" owner: Так"), lines[1])

    def test_answers_without_owner_message_or_report(self):  # Edge
        self.add("c1")
        self.add("o1", name="Own", owner=True)
        self.listing([{"sessionId": "c1", "pid": 1, "status": "busy"}, {"sessionId": "o1", "pid": 2, "status": "idle"}])
        self.transcript("c1", [self.human("task"), self.sent("P: x", "ГОТОВО", "2026-11-21T10:00:00Z"),
                               self.reply("Готово")])
        self.transcript("o1", [self.human(f"m{i}") for i in range(5)] + [self.reply("ok")])
        lines = self.answers_lines()
        self.assertTrue(lines[0].endswith(" | no owner message"), lines[0])
        self.assertTrue(lines[1].startswith("Own | o1 | last 3, no report sent | 3 owner messages"), lines[1])
        self.assertEqual(["m2", "m3", "m4"], [line.rsplit(" owner: ", 1)[1] for line in lines[2:5]])
        self.assertEqual("  session after it: ok", lines[5])

    def test_state_matches_interactive_session_by_session_id_and_prefix(self):  # Flow
        self.add("12345678-aaaa-bbbb", name="Own idea")
        self.listing([{"sessionId": "12345678-aaaa-bbbb", "name": "Own idea", "kind": "interactive", "pid": 9,
                       "status": "idle"}, {"id": "abcd1234", "sessionId": "abcd1234-0000", "pid": 3, "status": "busy"}])
        self.transcript("12345678-aaaa-bbbb", [self.reply("Done?")])
        self.assertEqual(["Own idea | 12345678-aaaa-bbbb | waiting | Done?"], self.state_lines())
        self.assertEqual(["Own idea | 12345678-aaaa-bbbb | waiting | Done?"], self.state_lines("--id", "12345678"))
        self.assertEqual("(no name) | abcd1234 | working | (no reply text)",
                         self.state_lines("--id", "abcd1234")[0])  # the short `id` of a background entry

    def test_state_finished_marker_forms(self):  # Edge
        self.add("s1", name="Own", owner=True)
        self.listing([{"sessionId": "s1", "pid": 1, "status": "idle"}])
        cases = {"Роботу завершено": True, "  **Роботу завершено**!  ": True, "«Роботу завершено»": True,
                 "Work finished.": True, "роботу завершено": True,
                 "**Готово:** роботу завершено": True,  # Rule: the line in the one template of service lines
                 r"$\color{5F6875}{\small\textsf{Готово: роботу завершено}}$": True,
                 "**Готово:** роботу завершено частково": False,
                 "Я напишу «Роботу завершено», коли закінчу": False, "Роботу завершено частково": False}
        for text, finished in cases.items():
            self.transcript("s1", [self.reply(f"Result line\n{text}\n")])
            state = self.state_lines("--id", "s1")[0].split(" | ")[2]
            self.assertEqual("finished" if finished else "waiting", state, text)

    def test_state_is_not_finished_when_the_owner_asked_again(self):  # Bug
        # Without this a follow-up to a finished session would be closed at once by the lead.
        self.add("s1", name="Own", owner=True)
        self.listing([{"sessionId": "s1", "pid": 1, "status": "busy"}])
        self.transcript("s1", [self.reply("Роботу завершено"), self.human("one more thing"),
                               {"type": "user", "message": {"content": [{"type": "tool_result", "content": "x"}]}}])
        self.assertEqual("working", self.state_lines("--id", "s1")[0].split(" | ")[2])

    def test_state_uses_last_text_reply_and_cuts_the_gist(self):  # Edge
        self.listing([{"sessionId": "s1", "pid": 1, "status": "idle"}])
        tool_only = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash"}]}}
        long_text = "start " + "x" * 300 + " the question?"
        filler = [self.human("y" * 1000)] * 600  # pushes the reply out of the first chunk
        self.transcript("s1", [self.reply("old"), self.reply(long_text), tool_only, self.reply("ignored", isSidechain=True)])
        gist = self.state_lines("--id", "s1")[0].split(" | ", 3)[3]
        self.assertEqual(sessions.GIST_CHARS, len(gist))
        self.assertTrue(gist.startswith("...") and gist.endswith("the question?"))
        self.transcript("s1", [self.reply("far back")] + filler)
        self.assertIn("far back", self.state_lines("--id", "s1")[0])

    def test_state_unreadable_list_and_no_sessions(self):  # Edge
        self.listing([])
        self.assertEqual(["no active sessions"], self.state_lines())
        with mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(self.tmp / "missing.json")}):
            self.assertEqual(3, self.run_main("state")[0])

    def test_watch_exits_on_a_finished_session(self):  # Flow
        self.add("c1-session", name="Own idea", owner=True)
        self.add("c2-session", name="C: busy")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "idle"},
                      {"sessionId": "c2-session", "pid": 6, "status": "busy"}])
        self.transcript("c1-session", [self.reply("All done.\nРоботу завершено")])
        code, out = self.run_main("watch", "--interval", "0")
        self.assertEqual((0, "finished: Own idea | c1-session\n"), (code, out))

    def test_a_c_session_never_reports_finished(self):  # Bug
        # A Manager whose last line is the marker would otherwise make every re-armed watcher exit at once.
        self.add("c1-session", name="C: task")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "idle"}])
        self.transcript("c1-session", [self.reply("Work finished")])
        self.assertEqual(["C: task | c1-session | waiting | Work finished"], self.state_lines())
        code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")
        self.assertEqual((4, "time limit: 0.5 min, all alive\n"), (code, out))
        code, out = self.run_main("watch", "--id", "c1-session", "--interval", "60", "--max-minutes", "0.5")
        self.assertEqual(4, code)

    def test_watch_finished_and_gone_are_both_reported_once(self):  # Edge
        self.add("c1-session", name="A", owner=True)
        self.add("c2-session", name="B")
        self.listing([{"sessionId": "c1-session", "status": "stopped"}])  # c2 is not in the list
        self.transcript("c1-session", [self.reply("Роботу завершено")])
        code, out = self.run_main("watch", "--interval", "0")
        self.assertEqual((0, "gone: B | c2-session | not in the session list\nfinished: A | c1-session\n"), (code, out))

    def restart_file(self):
        return dev_kit_state.project_state_dir(self.project) / sessions.RESTART

    def restart_status(self):
        return self.run_main("restart", "status")[1]

    # protects: Flow
    def test_restart_handshake_request_ready_status_clear(self):
        self.assertEqual((0, "none\n"), self.run_main("restart", "status"))
        self.assertEqual((1, "dev-kit-sessions: no restart request is open\n"), self.run_main("restart", "ready"))
        self.assertEqual(0, self.run_main("restart", "request", "--version", "0.1.47")[0])
        self.assertRegex(self.restart_status(), r"^asked 0\.1\.47 \d+\n$")
        self.assertEqual(0, self.run_main("restart", "ready")[0])
        self.assertRegex(self.restart_status(), r"^ready 0\.1\.47 \d+\n$")
        self.assertEqual(0, self.run_main("restart", "clear")[0])
        self.assertFalse(self.restart_file().exists())
        self.assertEqual(0, self.run_main("restart", "clear")[0])  # absent is fine
        self.assertEqual("none\n", self.restart_status())

    # protects: Rule
    def test_restart_status_prints_the_age_of_the_last_mark(self):
        # The watcher restarts only on a ready mark younger than 10 minutes: it parses this number.
        self.restart_file().parent.mkdir(parents=True, exist_ok=True)
        self.restart_file().write_text(json.dumps({"version": "0.1.47", "asked": time.time() - 900,
                                                   "ready": time.time() - 120}), encoding="utf-8")
        age = int(self.restart_status().split()[2])
        self.assertTrue(120 <= age < 130, age)
        self.restart_file().write_text(json.dumps({"version": "0.1.47", "asked": time.time() - 900}), encoding="utf-8")
        self.assertTrue(900 <= int(self.restart_status().split()[2]) < 910)

    # protects: Rule
    def test_restart_request_for_the_same_version_keeps_it_and_another_replaces_it(self):
        self.run_main("restart", "request", "--version", "0.1.47")
        self.run_main("restart", "ready")
        asked = json.loads(self.restart_file().read_text())["asked"]
        self.run_main("restart", "request", "--version", "0.1.47")
        self.assertTrue(self.restart_status().startswith("ready 0.1.47 "))
        self.assertEqual(asked, json.loads(self.restart_file().read_text())["asked"])
        self.run_main("restart", "request", "--version", "0.1.48")
        self.assertTrue(self.restart_status().startswith("asked 0.1.48 "))

    # protects: Rule
    def test_clean_restart_request_reaches_the_lead_as_an_event_line_with_clean(self):
        # The watcher builds `restart requested: <V> clean` from this line and tells it from a plain request.
        self.run_main("restart", "request", "--version", "0.1.47", "--clean")
        self.assertRegex(self.restart_status(), r"^asked 0\.1\.47 \d+ clean\n$")
        self.assertEqual((0, "restart | - | - | 0.1.47 clean | 0.1.47\n"), self.run_main("check"))
        self.assertEqual(0, self.run_main("restart", "ready")[0])  # an old skill's plain answer: still ready, still clean
        self.assertRegex(self.restart_status(), r"^ready 0.1.47 \d+ clean\n$")
        self.run_main("restart", "clear")
        self.run_main("restart", "request", "--version", "0.1.47")
        self.assertRegex(self.restart_status(), r"^asked 0\.1\.47 \d+\n$")
        self.assertEqual((0, "restart | - | - | 0.1.47 | 0.1.47\n"), self.run_main("check"))

    # protects: Flow
    def test_restart_ready_with_a_version_needs_no_request(self):
        # The lead notices the bump itself, so no request exists when it marks itself ready.
        self.assertEqual(0, self.run_main("restart", "ready", "--version", "0.1.47")[0])
        self.assertTrue(self.restart_status().startswith("ready 0.1.47 "))
        self.assertNotIn("asked", json.loads(self.restart_file().read_text()))

    # protects: Edge
    def test_restart_ready_with_a_version_keeps_a_request_for_it_and_replaces_another(self):
        self.run_main("restart", "request", "--version", "0.1.47")
        self.run_main("restart", "ready", "--version", "0.1.47")
        self.assertIn("asked", json.loads(self.restart_file().read_text()))
        self.run_main("restart", "ready", "--version", "0.1.48")  # a request for an older version is not this one
        saved = json.loads(self.restart_file().read_text())
        self.assertEqual(("0.1.48", False), (saved["version"], "asked" in saved))

    # protects: Flow
    def test_watch_exits_7_on_an_open_restart_request_even_with_nothing_to_watch(self):
        self.run_main("restart", "request", "--version", "0.1.47")
        self.assertEqual((7, "restart requested: 0.1.47\n"), self.run_main("watch", "--interval", "0"))
        self.assertFalse(self.lock().exists())  # the exit leaves no lock of this watcher behind
        self.run_main("restart", "clear")
        self.run_main("restart", "request", "--version", "0.1.47")
        self.assertEqual(7, self.run_main("watch", "--id", "c1-session", "--interval", "0")[0])

    # protects: Bug
    # Broke: the lead's re-armed watcher exited 7 again at once on the same request, a wake-up loop
    def test_watch_exits_7_once_per_request(self):
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        self.run_main("restart", "request", "--version", "0.1.47")
        self.assertEqual(7, self.run_main("watch", "--interval", "0")[0])
        self.assertTrue(json.loads(self.restart_file().read_text())["notified"])
        self.assertEqual(4, self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")[0])
        self.run_main("restart", "request", "--version", "0.1.47")  # the same version keeps the notified mark
        self.assertEqual(4, self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")[0])
        self.run_main("restart", "request", "--version", "0.1.48")  # a new version is a new request
        self.assertEqual(7, self.run_main("watch", "--interval", "0")[0])

    # protects: Rule
    def test_watch_ignores_a_ready_or_absent_restart_request(self):
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])
        self.run_main("restart", "ready", "--version", "0.1.47")
        self.assertEqual(4, self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")[0])
        self.run_main("restart", "clear")
        self.assertEqual(4, self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")[0])

    # protects: Flow
    def test_watch_exits_7_when_a_request_arrives_while_it_waits(self):
        self.add("c1-session")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "working"}])

        def sleep(_seconds):
            self.run_main("restart", "request", "--version", "0.1.47")

        with mock.patch.object(sessions.time, "sleep", sleep):
            code, out = self.run_main("watch", "--interval", "1")
        self.assertEqual((7, "restart requested: 0.1.47\n"), (code, out))


    # protects: Bug
    def test_an_id_with_a_carriage_return_still_matches(self):  # the Lead pasted `claude --bg` output with a CR
        state = dev_kit_state.project_state_dir(self.project)
        (state / "sessions.json").write_text(json.dumps([{"id": "c1-session\r", "name": "C: cr", "status": "active"}]),
                                             encoding="utf-8")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "busy"}])
        self.assertEqual(["C: cr | c1-session | working | (no reply text)"], self.state_lines())
        self.add("c2-session\r\n", name="C: two")
        self.assertEqual("c2-session", self.records()[-1]["id"])
        self.assertEqual(0, self.run_main("end", "--id", "c2-session \r")[0])

    # protects: Bug
    def test_claude_is_found_in_the_usual_install_places_when_not_on_path(self):
        home = self.tmp / "home"
        native = home / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude")
        with mock.patch.object(sessions.shutil, "which", lambda _name: None), \
                mock.patch.object(sessions.Path, "home", lambda: home), \
                mock.patch.dict(os.environ, {"APPDATA": str(self.tmp / "roaming"), "LOCALAPPDATA": str(self.tmp / "local")}):
            self.assertIsNone(sessions.find_claude())
            with self.assertRaisesRegex(RuntimeError, "not on PATH or in the usual install places"), \
                    mock.patch.dict(os.environ, {sessions.AGENTS_ENV: ""}):
                sessions.agents_list()
            native.parent.mkdir(parents=True)
            native.write_text("", encoding="utf-8")
            self.assertEqual(str(native), sessions.find_claude())
            if os.name == "nt":
                npm = self.tmp / "roaming" / "npm" / "claude.cmd"
                npm.parent.mkdir(parents=True)
                npm.write_text("", encoding="utf-8")
                native.unlink()
                self.assertEqual(str(npm), sessions.find_claude())
        with mock.patch.object(sessions.shutil, "which", lambda _name: "/on/path/claude"):
            self.assertEqual("/on/path/claude", sessions.find_claude())

    @staticmethod
    def limit_notice(uuid="lim-1", resets=1795014000):
        return {"type": "assistant", "uuid": uuid, "isSidechain": False, "apiError": "usage_limit_reached",
                "error": "rate_limit", "isApiErrorMessage": True,
                "apiErrorParams": {"rate_limit_info": {"status": "rejected", "resetsAt": resets}},
                "message": {"role": "assistant", "model": "<synthetic>",
                            "content": [{"type": "text", "text": "You've hit your weekly limit"}]}}

    # protects: Rule
    def test_usage_limit_is_the_last_notice_only(self):
        path = self.projects / "p1" / "s1.jsonl"
        self.transcript("s1", [self.human("go"), self.reply("Working on it."), self.limit_notice()])
        self.assertEqual(("lim-1", 1795014000), sessions.usage_limit(path))
        meta = {"type": "user", "isMeta": True, "message": {"content": "<reminder>"}}
        side = dict(self.reply("subagent text"), isSidechain=True)
        self.transcript("s1", [self.reply("x"), self.limit_notice(), meta, side])
        self.assertEqual("lim-1", sessions.usage_limit(path)[0])
        self.transcript("s1", [self.limit_notice(), self.human("продовж")])  # asked again: not stopped any more
        self.assertIsNone(sessions.usage_limit(path))
        self.transcript("s1", [self.limit_notice(), self.reply("Back to work.")])
        self.assertIsNone(sessions.usage_limit(path))
        old = {k: v for k, v in self.limit_notice().items() if k not in ("apiError", "apiErrorParams")}
        self.transcript("s1", [old])
        self.assertEqual(("lim-1", None), sessions.usage_limit(path))

    # protects: Bug
    def test_usage_limit_ignores_helper_reports_that_arrive_after_the_notice(self):
        path = self.projects / "p1" / "s1.jsonl"
        report = {"type": "user", "uuid": "rep-1", "isSidechain": False,
                  "origin": {"kind": "task-notification", "producer": "session-task"},
                  "message": {"role": "user", "content": "<task-notification>\n<task-id>a1</task-id>\n</task-notification>"}}
        self.transcript("s1", [self.limit_notice(), report, dict(report, uuid="rep-2")])
        self.assertEqual(("lim-1", 1795014000), sessions.usage_limit(path))
        self.transcript("s1", [self.limit_notice(), report, self.reply("Back to work.")])
        self.assertIsNone(sessions.usage_limit(path))
        self.transcript("s1", [self.limit_notice(), report, self.human("продовж")])
        self.assertIsNone(sessions.usage_limit(path))

    # protects: Flow
    def test_state_shows_a_session_stopped_on_the_limit_as_limited(self):
        self.add("c1-session", name="C: lim")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "idle", "state": "blocked"}])
        self.transcript("c1-session", [self.reply("Halfway."), self.limit_notice(resets=None)])
        self.assertEqual(["C: lim | c1-session | limited | resets unknown; Halfway."], self.state_lines())

    # protects: Flow
    def test_watch_reports_a_limit_stop_once_and_a_new_one_again(self):
        self.add("c1-session", name="C: lim")
        self.add("c2-session", name="C: ok")
        self.listing([{"sessionId": "c1-session", "pid": 5, "state": "blocked"},
                      {"sessionId": "c2-session", "pid": 6, "state": "working"}])
        self.transcript("c1-session", [self.reply("x"), self.limit_notice(resets=None)])
        code, out = self.run_main("watch", "--interval", "0")
        self.assertEqual((0, "limited: C: lim | c1-session | resets unknown\n"), (code, out))
        code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")  # re-armed: same stop
        self.assertEqual((4, "time limit: 0.5 min, all alive\n"), (code, out))
        self.transcript("c1-session", [self.limit_notice(), self.human("продовж"), self.limit_notice("lim-2", None)])
        code, out = self.run_main("watch", "--interval", "0")
        self.assertEqual((0, "limited: C: lim | c1-session | resets unknown\n"), (code, out))

    # protects: Flow
    def test_limited_command_reads_transcripts_only(self):
        self.transcript("s1", [self.limit_notice(resets=None)])
        self.transcript("s2", [self.reply("fine")])
        with mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(self.tmp / "missing.json")}):
            code, out = self.run_main("limited", "--id", "s1", "--id", "s2", "--id", "s3")
        self.assertEqual((0, "s1 | unknown | lim-1\n"), (code, out))

    @staticmethod
    def error_notice(uuid="err-1", text="API Error: 500 | server\nerror"):
        return {"type": "assistant", "uuid": uuid, "isSidechain": False, "isApiErrorMessage": True,
                "timestamp": "2026-12-18T22:00:00.500Z",
                "message": {"role": "assistant", "model": "<synthetic>", "content": [{"type": "text", "text": text}]}}

    # protects: Flow
    def test_stopped_names_the_sessions_whose_last_entry_is_an_error(self):
        error = self.error_notice()
        line = "s1 | err-1 | 1797631200 | API Error: 500 / server error\n"
        report = {"type": "user", "origin": {"kind": "task-notification"}, "message": {"role": "user", "content": "<task-notification>"}}
        side = dict(self.reply("subagent text"), isSidechain=True)
        for name, entries, expected in (
                ("error last", [self.reply("x"), error], line),
                ("limit last", [error, self.limit_notice()], ""),
                ("a reply after", [error, self.reply("Back to work.")], ""),
                ("an owner message after", [error, self.human("продовж")], ""),
                ("a helper's report after", [error, report], line),
                ("a side chain after", [error, side], line),
                ("long text", [self.error_notice(text="e" * 200)], f"s1 | err-1 | 1797631200 | {'e' * 80}\n"),
                ("no uuid", [{k: v for k, v in error.items() if k != "uuid"}], line.replace("err-1", error["timestamp"]))):
            with self.subTest(name):
                self.transcript("s1", entries)
                self.assertEqual((0, expected), self.run_main("stopped", "--id", "s1", "--id", "missing"))

    # protects: Rule
    def test_stopped_names_the_work_the_end_of_a_process_cut(self):
        # 2026-12-30: after a PC restart sessions stood silent in the middle of their work until the owner asked.
        def at(minute, entry, **message):
            entry = json.loads(json.dumps(dict(entry, timestamp=f"2026-12-30T22:{minute:02}:00.000Z")))
            entry["message"].update(message)
            return entry
        start = 1798669800  # 2026-12-30 22:30 UTC
        call = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t", "name": "Bash", "input": {}}], "stop_reason": "tool_use"}}
        result = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t", "content": "x"}]}}
        lost = {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content":
                "<task-notification><summary>Background shell command didn't finish before the previous session ended</summary></task-notification>"}}
        peer = {"type": "user", "isMeta": True, "origin": {"kind": "peer", "body": "go"}, "message": {"content": "go"}}
        report = {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "<task-notification>done</task-notification>"}}
        none = at(31, self.reply("No response requested."), model="<synthetic>")
        ended = at(10, self.reply("Tests run (5 min)"), stop_reason="end_turn")
        for name, entries, cut in (
                ("in a tool call", [at(10, call)], "turn"),
                ("a result with no reply, then the synthetic line", [at(10, call), at(11, result), none], "turn"),
                ("a message with no reply", [ended, at(11, peer)], "turn"),
                ("a lost background command", [ended, at(30, lost)], "background"),
                ("its turn was over", [ended, none], "restart"),
                ("a turn since", [at(10, call), at(31, peer), at(32, self.reply("on it"))], ""),
                ("a message since", [at(10, call), at(31, peer)], ""),
                ("it waits for the owner", [at(10, self.reply("$\\color{D9A05B}{\\bullet}$ **X:** ok?"), stop_reason="end_turn"), at(30, lost)], ""),
                ("paused as it was asked", [at(10, self.reply("**Пауза:** ..."), stop_reason="end_turn")], "restart"),
                ("a second restart before a reply to the notice", [ended, at(20, lost)], "background"),
                ("it waits for the owner over two restarts", [at(10, self.reply("$\\color{D9A05B}{\\bullet}$ **X:** ok?"), stop_reason="end_turn"), at(20, lost)], ""),
                ("a question to the owner on the screen", [at(10, call, content=[dict(call["message"]["content"][0], name="AskUserQuestion")])], ""),
                ("in the middle of the text", [at(10, self.reply("Tests"), stop_reason=None)], "turn"),
                ("a helper's report with no reply", [ended, at(11, report)], "turn"),
                ("the usage limit, then a helper's report", [at(10, self.reply("limit"), model="<synthetic>") | {"isApiErrorMessage": True, "error": "rate_limit"}, at(11, report)], ""),
                ("cut long ago", [dict(at(10, call), timestamp="2026-12-20T22:10:00.000Z")], ""),
                ("the owner wrote after the ask", [at(25, self.human("go on")), at(26, self.reply("done"), stop_reason="end_turn")], ""),
                ("he interrupted it", [at(10, call), at(11, self.human("[Request interrupted by user for tool use]"))], ""),
                ("cleared", [at(11, self.human("<command-name>/clear</command-name>"))], "")):
            with self.subTest(name):
                self.transcript("s1", entries)
                expected = f"s1 | cut-{start} | {start} | cut: {cut}\n" if cut else ""
                self.assertEqual((0, expected), self.run_main("stopped", "--id", "s1", "--started", f"s1={start}", "--asked", f"s1={start - 600}"))
        self.transcript("s1", [at(10, self.reply("**Пауза:** ..."), stop_reason="end_turn"), at(30, lost)])
        self.assertEqual((0, ""), self.run_main("stopped", "--id", "s1", "--started", f"s1={start}"), "it is paused")
        self.transcript("s1", [ended, none])
        self.assertEqual((0, ""), self.run_main("stopped", "--id", "s1", "--started", f"s1={start}"), "nobody asked it to stop")
        self.assertEqual((0, ""), self.run_main("stopped", "--id", "s1", "--started", f"s1={start}", "--asked", f"s1={start - 7200}"),
                         "the restart was put off, it worked on")

    @staticmethod
    def push(message, call="t1"):
        return {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": call, "name": "PushNotification", "input": {"message": message}}]}}

    @staticmethod
    def tool_result(text, call="t1"):
        return {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call, "content": text}]}}

    @staticmethod
    def event(text="[EVT-e1] Watcher:\nact"):  # a peer message as Claude Code writes it: a meta note with an origin
        return {"type": "user", "isMeta": True, "origin": {"kind": "peer", "body": text},
                "message": {"role": "user", "content": f"Another Claude session sent a message:\n{text}"}}

    # protects: Flow
    def test_turn_tells_what_became_of_an_event_message(self):
        event, push, sent = self.event(), self.push("Lead is\n down"), self.tool_result("Mobile push requested.")
        for name, entries, text, expected in (
                ("absent", [self.event("[EVT-e2] other"), push, sent], None, "no | no | -"),
                ("no push", [event, self.reply("Done.")], None, "yes | no | -"),
                ("a push before", [push, sent, event], None, "yes | no | -"),
                ("any push", [event, push, sent], None, "yes | yes | -"),
                ("equal text", [event, push, sent], " Lead  is down", "yes | yes | -"),
                ("another text in its turn", [event, push, sent], "Lead is up", "yes | yes | -"),
                ("another text after the next message", [event, self.event("[EVT-e2] x"), push, sent], "Lead is up", "yes | no | -"),
                ("another text after an owner message", [event, self.human("hi"), push, sent], "Lead is up", "yes | no | -"),
                ("equal text after the next message", [event, self.event("[EVT-e2] x"), push, sent], "Lead is down", "yes | yes | -"),
                ("no result", [event, push, self.tool_result("x", "t2")], None, "yes | no | -"),
                ("error after", [event, push, sent, self.error_notice()], None, "yes | yes | err-1"),
                ("error before", [self.error_notice(), event], None, "yes | no | -"),
                ("error, then a reply", [event, self.error_notice(), self.reply("On it.")], None, "yes | no | -"),
                ("limit after", [event, self.limit_notice()], None, "yes | no | limit")):
            with self.subTest(name):
                self.transcript("s1", entries)
                extra = [] if text is None else ["--push-text", text]
                self.assertEqual((0, expected + "\n"), self.run_main("turn", "--id", "s1", "--evt", "e1", *extra))
        self.assertEqual((0, "no | no | -\n"), self.run_main("turn", "--id", "missing", "--evt", "e1"))

    # protects: Edge
    def test_turn_counts_a_delivered_message_not_a_mention_of_its_id(self):
        text = "[EVT-e1] Watcher: act"
        queued = {"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "prompt", "prompt": text}}
        hook = {"type": "attachment", "attachment": {"type": "hook_success", "stdout": text}}
        summary = {"type": "user", "isCompactSummary": True, "message": {"role": "user", "content": text}}
        waiting = {"type": "queue-operation", "operation": "enqueue", "content": text}
        for name, entries, expected in (
                ("taken mid-turn", [queued], "yes | no | -"),
                ("only quoted", [waiting, self.tool_result(text), self.reply(text), hook, summary], "no | no | -"),
                ("quoted after the push", [self.event(), self.push("x"), self.tool_result("ok"), summary], "yes | yes | -")):
            with self.subTest(name):
                self.transcript("s1", entries)
                self.assertEqual((0, expected + "\n"), self.run_main("turn", "--id", "s1", "--evt", "e1"))

    # protects: Edge
    def test_usage_limit_reads_past_the_first_window(self):
        path = self.projects / "p1" / "s1.jsonl"
        big = self.reply("y" * (sessions.CHUNK + 10))
        self.transcript("s1", [self.limit_notice("old"), self.human("go"), big, self.limit_notice("new")])
        self.assertEqual("new", sessions.usage_limit(path)[0])
        self.transcript("s1", [self.limit_notice("old"), big])  # the last entry is larger than one window
        self.assertIsNone(sessions.usage_limit(path))
        entries = list(sessions.tail_entries(path))
        self.assertEqual(["assistant", "assistant"], [entry["type"] for entry in entries])
        self.assertEqual("old", entries[1]["uuid"])

    # protects: Rule
    def test_a_limited_session_without_a_pid_is_closed(self):
        self.add("c1-session", name="C: lim")
        self.listing([{"sessionId": "c1-session", "status": "stopped"}])
        self.transcript("c1-session", [self.limit_notice(resets=None)])
        self.assertEqual(["C: lim | c1-session | closed | no process, the watcher may respawn it; (no reply text)"], self.state_lines())
        self.assertEqual([], sessions.limited_sessions([("C: lim", "c1-session")], sessions.agents_list(True)))

    # protects: Bug
    def test_limits_file_keeps_the_stops_of_other_watchers(self):
        path = dev_kit_state.project_state_dir(self.project) / sessions.REGISTRY
        (path.with_name(sessions.LIMITS)).write_text(json.dumps({"other": "k0"}), encoding="utf-8")
        self.assertEqual([("n", "me", "k1", None)], sessions.new_limits([("n", "me", "k1", None)], path, {"me"}))
        self.assertEqual({"other": "k0", "me": "k1"}, json.loads(path.with_name(sessions.LIMITS).read_text()))
        self.assertEqual([], sessions.new_limits([], path, {"me"}))
        self.assertEqual({"other": "k0"}, json.loads(path.with_name(sessions.LIMITS).read_text()))

    # protects: Edge
    def test_reset_time_in_seconds_or_milliseconds(self):
        self.assertEqual(sessions.reset_text(1795014000), sessions.reset_text(1795014000000))
        self.assertEqual("unknown", sessions.reset_text(None))

    @staticmethod
    def ago(minutes):
        from datetime import datetime, timedelta, timezone
        return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")

    # protects: Flow
    def test_watch_reports_a_long_wait_once(self):
        self.add("c1-session", name="C: wait")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "idle", "state": "idle"}])
        self.transcript("c1-session", [self.human("go"), self.reply("Question?", timestamp=self.ago(19))])
        code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5", "--stale-minutes", "20")
        self.assertEqual((4, "time limit: 0.5 min, all alive\n"), (code, out))
        wait = self.ago(21)
        self.transcript("c1-session", [self.human("go"), self.reply("Question?", timestamp=wait)])
        code, out = self.run_main("watch", "--interval", "0", "--stale-minutes", "20")
        self.assertEqual((0, "stale: C: wait | c1-session | waiting 21 min\n"), (code, out))
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "busy"}])  # a busy flicker keeps the record
        self.assertEqual(4, self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")[0])
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "idle", "state": "idle"}])
        code, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5")  # restarted: same wait
        self.assertEqual((4, "time limit: 0.5 min, all alive\n"), (code, out))
        self.transcript("c1-session", [self.reply("Question?", timestamp=wait), self.human("yes"),
                                       self.reply("Next question?", timestamp=self.ago(20))])
        code, out = self.run_main("watch", "--interval", "0", "--stale-minutes", "20")  # a new wait reports again
        self.assertEqual((0, "stale: C: wait | c1-session | waiting 20 min\n"), (code, out))

    # protects: Bug
    def test_a_server_alone_does_not_hold_a_wait_back(self):
        # The list says busy also while only a background command runs, so a session with a dev server never got a push.
        self.add("c1-session", name="C: wait")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "busy", "state": "blocked"}])
        self.transcript("c1-session", [self.human("go"), self.reply("Question?", timestamp=self.ago(21))])
        (self.tmp / "sessions").mkdir()
        (self.jobs / "j1").mkdir(parents=True)
        for command, status, stale in (("npm test", "shell", False), ("npm run dev", "busy", False),
                                       ("npm run dev", "shell", True)):
            (self.tmp / "sessions" / "5.json").write_text(json.dumps({"pid": 5, "status": status}), encoding="utf-8")
            (self.jobs / "j1" / "state.json").write_text(json.dumps({
                "sessionId": "c1-session", "inFlight": {"tasks": 1, "kinds": ["local_bash"]},
                "fan": [{"id": "b1", "kind": "shell", "label": command}]}), encoding="utf-8")
            _, out = self.run_main("state", "--id", "c1-session")
            self.assertIn("| waiting |" if stale else "| working |", out, (command, status))
            _, out = self.run_main("watch", "--interval", "60", "--max-minutes", "0.5", "--stale-minutes", "20")
            self.assertEqual(stale, out.startswith("stale: C: wait"), (command, status, out))

    # protects: Rule
    def test_a_manager_is_reported_at_40_minutes_and_a_talk_at_5_hours(self):
        names = {"c1-session": "Interaction: тест", "c2-session": "Discuss: тема", "c3-session": "M: task"}
        listing = []
        for pid, (sid, name) in enumerate(names.items(), start=5):
            self.add(sid, name=name)
            listing.append({"sessionId": sid, "pid": pid, "status": "idle", "state": "idle"})
            self.transcript(sid, [self.human("go"), self.reply("Question?", timestamp=self.ago(41))])
        self.listing(listing)
        agents = sessions.agents_list(True)
        watched = list((name, sid) for sid, name in names.items())
        self.assertEqual(["c3-session"], [s[1] for s in sessions.stale_sessions(watched, agents, 40, time.time())])
        for sid in names:
            self.transcript(sid, [self.human("go"), self.reply("Question?", timestamp=self.ago(30))])
        self.assertEqual([], sessions.stale_sessions(watched, agents, 40, time.time()))
        for sid in ("c1-session", "c2-session"):
            self.transcript(sid, [self.human("go"), self.reply("Question?", timestamp=self.ago(301))])
        self.assertEqual(["c1-session", "c2-session"],
                         sorted(s[1] for s in sessions.stale_sessions(watched, agents, 40, time.time())
                                if s[1] != "c3-session"))

    # protects: Rule
    def test_a_manager_wait_is_reported_at_40_minutes_5_hours_later_then_daily(self):
        self.add("c1-session", name="M: task")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "idle", "state": "idle"}])
        agents = sessions.agents_list(True)
        watched = [("M: task", "c1-session")]
        keys = []
        for minutes in (39, 41, 339, 341, 1439, 1441, 2881):
            self.transcript("c1-session", [self.human("go"), self.reply("Q?", timestamp=self.ago(minutes))])
            found = sessions.stale_sessions(watched, agents, 40, time.time())
            keys.append(found[0][2].rsplit("#", 1)[-1] if found and "#" in found[0][2] else ("s1" if found else ""))
        self.assertEqual(["", "s1", "s1", "s2", "s2", "s3", "s4"], keys)

    # protects: Rule
    def test_a_busy_asked_or_limited_session_is_not_stale(self):
        self.add("c1-session", name="C: busy")
        self.add("c2-session", name="C: asked")
        self.listing([{"sessionId": "c1-session", "pid": 5, "status": "busy"},
                      {"sessionId": "c2-session", "pid": 6, "status": "idle"}])
        self.transcript("c1-session", [self.reply("x", timestamp=self.ago(30))])
        self.transcript("c2-session", [self.reply("x", timestamp=self.ago(30)), self.human("go on")])
        agents = sessions.agents_list(True)
        watched = [("C: busy", "c1-session"), ("C: asked", "c2-session")]
        self.assertEqual([], sessions.stale_sessions(watched, agents, 20, time.time()))
        self.transcript("c2-session", [self.reply("x", timestamp=self.ago(30)), self.limit_notice(resets=None)])
        self.assertEqual([], sessions.stale_sessions(watched, agents, 20, time.time()))

    def check_setup(self):
        """Six registered sessions, one of each kind of event, and an open restart request. Returns the lines
        `check` must print."""
        self.add("o1-session", name="O: done", owner=True)
        self.add("g1-session", name="C: gone")
        self.add("l1-session", name="C: lim")
        self.add("s1-session", name="C: wait")
        self.add("f1-session", name="C: big")
        self.listing([{"sessionId": "o1-session", "pid": 1, "state": "idle"},
                      {"sessionId": "l1-session", "pid": 2, "state": "blocked"},
                      {"sessionId": "s1-session", "pid": 3, "state": "idle"},
                      {"sessionId": "f1-session", "pid": 4, "status": "busy"}])  # g1 is not in the list
        self.transcript("o1-session", [self.human("go"), self.reply("Done.\nWork finished", timestamp="2026-11-20T10:00:00Z")])
        self.transcript("g1-session", [self.reply("bye", timestamp="2026-11-20T09:00:00Z")])
        self.transcript("l1-session", [self.reply("x"), self.limit_notice(resets=None)])
        self.transcript("s1-session", [self.human("go"), self.reply("Question?", timestamp=self.ago(45))])
        self.transcript("f1-session", [self.assistant(0, 0, 130000)])
        self.run_main("restart", "request", "--version", "9.9.9")
        return ["restart | - | - | 9.9.9 | 9.9.9",
                "gone | C: gone | g1-session | not in the session list | 2026-11-20T09:00:00Z",
                "finished | O: done | o1-session | finished | 2026-11-20T10:00:00Z",
                "limited | C: lim | l1-session | resets unknown | lim-1",
                "fill | C: big | f1-session | 65% of 200000 | fill"]

    # protects: Flow
    def test_check_prints_each_kind_of_event_and_writes_no_marks(self):
        expected = self.check_setup()
        code, out = self.run_main("check")
        self.assertEqual(0, code)
        lines = out.splitlines()
        stale = [line for line in lines if line.startswith("stale | ")]
        self.assertEqual(1, len(stale))
        self.assertRegex(stale[0], r"^stale \| C: wait \| s1-session \| waiting 45 min \| \S+Z$")
        self.assertEqual(expected, [line for line in lines if not line.startswith("stale | ")])
        folder = dev_kit_state.project_state_dir(self.project)
        for name in (sessions.LIMITS, sessions.STALE, sessions.DELIVERED):
            self.assertFalse((folder / name).exists(), name)
        self.assertNotIn("notified", json.loads((folder / sessions.RESTART).read_text()))
        self.assertEqual(out, self.run_main("check")[1])  # nothing was marked: the same lines again

    # protects: Flow
    def test_check_leaves_out_what_mark_recorded_and_reports_a_new_key(self):
        self.check_setup()
        lines = [line.split(" | ") for line in self.run_main("check")[1].splitlines()]
        self.assertEqual(6, len(lines))
        for kind, _name, wanted, _detail, key in lines:
            argv = ["mark", "--kind", kind, "--key", key] + ([] if kind == "restart" else ["--id", wanted])
            self.assertEqual((0, f"marked {kind} {'-' if kind == 'restart' else wanted}\n"), self.run_main(*argv))
        self.assertEqual((0, ""), self.run_main("check"))
        folder = dev_kit_state.project_state_dir(self.project)
        self.assertEqual({"g1-session": {"gone": "2026-11-20T09:00:00Z"}, "o1-session": {"finished": "2026-11-20T10:00:00Z"},
                          "f1-session": {"fill": "fill:130000"}}, json.loads((folder / sessions.DELIVERED).read_text()))
        self.assertEqual("lim-1", json.loads((folder / sessions.LIMITS).read_text())["l1-session"])
        self.assertIn("notified", json.loads((folder / sessions.RESTART).read_text()))
        self.assertEqual("not marked", self.run_main("mark", "--kind", "restart", "--key", "1.0.0")[1][:10])
        self.transcript("g1-session", [self.reply("back", timestamp="2026-11-20T11:00:00Z")])  # came back, went again
        self.assertEqual((0, "gone | C: gone | g1-session | not in the session list | 2026-11-20T11:00:00Z\n"),
                         self.run_main("check", "--id", "g1-session"))

    # protects: Rule
    def test_check_keeps_the_closed_grace_across_calls(self):
        self.add("c1-session", name="C: x")
        self.listing([{"sessionId": "c1-session", "state": "stopped"}])
        closed = dev_kit_state.project_state_dir(self.project) / sessions.CLOSED
        self.assertEqual((0, ""), self.run_main("check"))
        first = json.loads(closed.read_text())["c1-session"]
        self.assertEqual((0, ""), self.run_main("check"))
        self.assertEqual(first, json.loads(closed.read_text())["c1-session"])  # the clock is not restarted
        closed.write_text(json.dumps({"c1-session": first - sessions.CLOSED_GRACE - 1}), encoding="utf-8")
        self.assertEqual((0, "gone | C: x | c1-session | stopped | none\n"), self.run_main("check"))
        self.listing([{"sessionId": "c1-session", "pid": 7}])  # a pid again clears the clock
        self.assertEqual((0, ""), self.run_main("check"))
        self.assertEqual({}, json.loads(closed.read_text()))

    # protects: Regression
    def test_a_session_closed_during_the_full_stop_gets_its_grace_after_it(self):
        self.add("c1-session", name="C: x")
        self.listing([{"sessionId": "c1-session", "state": "stopped"}])
        closed = dev_kit_state.project_state_dir(self.project) / sessions.CLOSED
        closed.write_text(json.dumps({"c1-session": time.time() - sessions.CLOSED_GRACE - 1}), encoding="utf-8")
        stop = dev_kit_state.project_state_dir(self.project).parent / "autostart-stop.json"
        stop.write_text(json.dumps({"since": 1, "until": None, "keep": []}), encoding="utf-8")
        self.addCleanup(stop.unlink, missing_ok=True)
        self.assertEqual((0, ""), self.run_main("check"))
        stop.unlink()
        self.assertEqual((0, ""), self.run_main("check"))  # the grace runs from the end of the stop

    # protects: Edge
    def test_check_with_an_unreadable_session_list_exits_3(self):
        self.add("c1-session")
        with mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(self.tmp / "missing.json")}):
            code, out = self.run_main("check")
        self.assertEqual(3, code)
        self.assertIn("could not be read", out)

    # protects: Rule
    def test_fill_over_only_prints_only_the_over_rows(self):
        self.assertEqual((0, ""), self.run_main("fill", "--over-only"))
        self.add("c1-session", name="C: big")
        self.add("c2-session", name="C: small")
        self.add("c3-session", name="C: none")
        self.transcript("c1-session", [self.assistant(0, 0, 150000)])
        self.transcript("c2-session", [self.assistant(0, 0, 1000)])
        self.assertEqual((0, "C: big | c1-session | 150000 tokens | window 200000 | 75% OVER\n"),
                         self.run_main("fill", "--over-only"))
        self.assertIn("C: none | c3-session | no transcript", self.run_main("fill")[1])

    # protects: Bug
    def test_last_usage_skips_side_chain_lines(self):
        path = self.projects / "p1" / "s1.jsonl"
        side = dict(self.assistant(0, 0, 500), isSidechain=True)  # a subagent's small context, written last
        self.transcript("s1", [self.assistant(0, 0, 150000), side])
        self.assertEqual(150000, sessions.last_usage(path)[0])
        self.transcript("s1", [side])
        self.assertIsNone(sessions.last_usage(path))

    # protects: Flow
    def test_size_prints_the_context_and_counts_turn_starts_and_units_since_the_last_call(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "plugins" / "spend-kit" / "scripts"))
        import spend  # the test reads the expected units from spend-kit; sessions.py itself runs the `spend-kit` command
        path = self.projects / "p1" / "s1.jsonl"
        state = self.tmp / "wakes.json"
        first = self.assistant(100, 0, 5000)
        first["message"]["id"] = "m1"
        self.transcript("s1", [self.human("go"), first])
        self.assertEqual((0, "s1 | 5100 | 200000 | claude-haiku-4-5-20251001\n"), self.run_main("size", "--id", "s1", "--id", "none"))
        self.assertFalse(state.exists())
        self.assertEqual((0, "s1 | 5100 | 200000 | claude-haiku-4-5-20251001 | owner=0 peer=0 notify=0 | units=0\n"),
                         self.run_main("size", "--id", "s1", "--wakes", str(state)))  # the first call counts nothing
        second = self.assistant(10, 0, 6000)
        second["message"]["id"] = "m2"
        entries = [{"type": "user", "message": {"role": "user", "content": "next"}},
                   {"type": "user", "isMeta": True, "origin": {"kind": "peer", "body": "hi"},
                    "message": {"role": "user", "content": "<cross-session>hi</cross-session>"}},
                   {"type": "user", "origin": {"kind": "task-notification"},
                    "message": {"role": "user", "content": "<task-notification>done</task-notification>"}},
                   {"type": "user", "isMeta": True, "message": {"role": "user", "content": "<reminder>x</reminder>"}},
                   {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}},
                   dict(self.human("side question"), isSidechain=True),
                   second, second, dict(self.assistant(0, 0, 9000), isSidechain=True)]
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("\n".join(json.dumps(entry) for entry in entries) + "\n")
        units = round(spend.units_of(second["message"]["usage"], second["message"]["model"]))  # the twin counts once
        code, out = self.run_main("size", "--id", "s1", "--wakes", str(state))
        self.assertEqual((0, f"s1 | 6010 | 200000 | claude-haiku-4-5-20251001 | owner=1 peer=1 notify=2 | units={units}\n"),
                         (code, out))
        self.assertIn("owner=0 peer=0 notify=0 | units=0", self.run_main("size", "--id", "s1", "--wakes", str(state))[1])

    def handoff_file(self):
        return dev_kit_state.project_state_dir(self.project) / sessions.HANDOFF

    # protects: Bug - a session kept polling after --go and called the pending move a failure (2026-12-09)
    def test_handoff_go_tells_session_to_end_turn(self):
        sid = "aaaa1111-2222-3333-4444-555566667777"
        self.live_list(sid)
        self.run_main("handoff", "save", "--session", sid, "--file", "a.md")
        out = self.run_main("handoff", "go", "--session", sid)[1]
        self.assertIn("end your turn", out)
        self.assertIn("not a failure", out)

    # protects: Flow
    def test_handoff_save_status_go_clear(self):
        # The lead saves, the watcher reads the status and clears the marker once the new lead runs.
        self.assertEqual((0, "none\n"), self.run_main("handoff", "status"))
        self.assertEqual((0, "handoff saved: handoff-1.md\n"), self.run_main("handoff", "save", "--file", "handoff-1.md"))
        self.assertRegex(self.run_main("handoff", "status")[1], r"^saved handoff-1\.md \d+\n$")
        self.assertEqual({"file": "handoff-1.md", "go": False}, {k: json.loads(self.handoff_file().read_text())[k] for k in ("file", "go")})
        self.assertEqual((0, "handoff go: handoff-1.md\n"), self.run_main("handoff", "go"))
        self.assertRegex(self.run_main("handoff", "status")[1], r"^go handoff-1\.md \d+\n$")
        self.assertEqual((0, "handoff cleared\n"), self.run_main("handoff", "clear"))
        self.assertFalse(self.handoff_file().exists())
        self.assertEqual((0, "handoff cleared\n"), self.run_main("handoff", "clear"))  # absent is fine
        self.assertEqual("none\n", self.run_main("handoff", "status")[1])

    # protects: Rule
    def test_handoff_save_accepts_only_a_bare_markdown_file_name(self):
        # The name ends up in a command line of the watcher: no path, no space, no quote.
        for bad in ("../x.md", "a/b.md", "a\\b.md", "x.txt", "x", ".x.md", "a b.md", 'a"b.md', "a;b.md", "-x.md", "a.md\nb", ""):
            code, out = self.run_main("handoff", "save", f"--file={bad}")
            self.assertEqual(1, code, bad)
            self.assertFalse(self.handoff_file().exists(), bad)
        self.assertEqual(0, self.run_main("handoff", "save", "--file", "Handoff-a.b_2.md")[0])

    # protects: Edge
    def test_handoff_go_without_a_saved_handoff_fails(self):
        self.assertEqual((1, "dev-kit-sessions: no handoff is saved\n"), self.run_main("handoff", "go"))
        self.assertFalse(self.handoff_file().exists())

    # protects: Rule
    def test_handoff_save_with_go_and_a_re_save_keeps_go(self):
        # A lead that was told "go" must not lose it when it saves the file again.
        self.run_main("handoff", "save", "--file", "a.md", "--go")
        self.assertTrue(json.loads(self.handoff_file().read_text())["go"])
        self.run_main("handoff", "save", "--file", "b.md")
        saved = json.loads(self.handoff_file().read_text())
        self.assertEqual(("b.md", True), (saved["file"], saved["go"]))
        self.assertRegex(self.run_main("handoff", "status")[1], r"^go b\.md \d+\n$")
        self.run_main("handoff", "clear")
        self.run_main("handoff", "save", "--file", "c.md")
        self.assertFalse(json.loads(self.handoff_file().read_text())["go"])

    # protects: Rule
    def test_handoff_status_prints_the_age_since_the_save(self):
        # The watcher parses this number.
        self.handoff_file().parent.mkdir(parents=True, exist_ok=True)
        self.handoff_file().write_text(json.dumps({"file": "a.md", "saved": time.time() - 700, "go": False}), encoding="utf-8")
        self.assertTrue(700 <= int(self.run_main("handoff", "status")[1].split()[2]) < 710)

    # protects: Edge
    def test_handoff_works_with_an_unreadable_registry(self):
        # The lead hands off when it is full, whatever state the registry is in.
        (dev_kit_state.project_state_dir(self.project) / "sessions.json").write_text("{nope", encoding="utf-8")
        self.assertEqual(0, self.run_main("handoff", "save", "--file", "a.md")[0])
        self.assertTrue(self.run_main("handoff", "status")[1].startswith("saved a.md "))
        self.assertEqual(0, self.run_main("handoff", "go")[0])
        self.assertEqual(0, self.run_main("handoff", "clear")[0])

    # protects: Edge
    def test_handoff_status_of_a_broken_file_is_none(self):
        self.handoff_file().parent.mkdir(parents=True, exist_ok=True)
        self.handoff_file().write_text("{nope", encoding="utf-8")
        self.assertEqual((0, "none\n"), self.run_main("handoff", "status"))

    # protects: Rule
    def test_handoff_go_status_counts_from_the_go_not_from_the_save(self):
        # The watcher moves a go lead 30 s after its CAPS warning, which comes right before `handoff go`.
        self.handoff_file().parent.mkdir(parents=True, exist_ok=True)
        self.handoff_file().write_text(json.dumps({"file": "a.md", "saved": time.time() - 700, "go": False}), encoding="utf-8")
        self.assertEqual((0, "handoff go: a.md\n"), self.run_main("handoff", "go"))
        self.assertLess(int(self.run_main("handoff", "status")[1].split()[2]), 10)
        self.run_main("handoff", "save", "--file", "b.md")  # a re-save keeps the go time
        self.assertRegex(self.run_main("handoff", "status")[1], r"^go b\.md \d\n$")
        # A go file written before go_at existed: the age since the save, as before.
        self.handoff_file().write_text(json.dumps({"file": "a.md", "saved": time.time() - 700, "go": True}), encoding="utf-8")
        self.assertTrue(700 <= int(self.run_main("handoff", "status")[1].split()[2]) < 710)

    def own_id(self, session_id):
        env = mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": session_id})
        env.start()
        self.addCleanup(env.stop)

    # protects: Flow - an idle session stands paused instead of moving at once (plans/compact-waits-for-owner.md)
    def test_handoff_save_pause_marks_the_session_and_go_wakes_it(self):
        sid = "aaaa1111-2222-3333-4444-555566667777"
        self.live_list(sid)
        self.own_id(sid)
        line = sessions.compact_pause.PAUSE_LINE
        for args, marker in ((("--session", sid), self.session_marker(sid)), ((), self.handoff_file())):
            with self.subTest(args):
                self.run_main("handoff", "save", *args, "--file", "a.md", "--go")
                code, out = self.run_main("handoff", "save", *args, "--file", "b.md", "--pause")
                self.assertEqual((0, line), (code, out.splitlines()[-1]))
                self.assertIn(" ".join(("handoff clear", *args)) + "`", out)
                data = json.loads(marker.read_text(encoding="utf-8"))
                self.assertEqual((False, True, sid), (data["go"], data["paused"], data["session"]))
                self.assertNotIn("go_at", data)
                marker.write_text(json.dumps({**data, "saved": 1, "paused_at": time.time() - 700}), encoding="utf-8")
                self.assertRegex(self.run_main("handoff", "status", *args)[1], r"^paused b\.md 70\d\n$")
                self.run_main("handoff", "go", *args)
                data = json.loads(marker.read_text(encoding="utf-8"))
                self.assertTrue(data["go"] and data["woken"] and data["paused_at"] and data["go_at"] < time.time() - 29)
                self.assertRegex(self.run_main("handoff", "status", *args)[1], r"^go b\.md 3\d\n$")
                for again, word in (((), "saved"), (("--go",), "go")):
                    self.run_main("handoff", "clear", *args)
                    self.run_main("handoff", "save", *args, "--file", "c.md", "--pause")
                    self.run_main("handoff", "save", *args, "--file", "d.md", *again)
                    self.assertTrue(self.run_main("handoff", "status", *args)[1].startswith(f"{word} d.md"))
        with self.assertRaises(SystemExit):
            self.run_main("handoff", "save", "--file", "a.md", "--go", "--pause")

    # protects: Flow - the owner sees what waits without scrolling up (docs/features/catch-wasted-work.md, "A paused session")
    def test_pause_shows_the_count_line_of_an_open_question(self):
        self.own_id("me-1")
        pause = sessions.compact_pause.PAUSE_LINE
        one = "**Чекаю на тебе (1):** доля ідеї - приймаєш мою пораду?"
        ask = "**Раджу погодитись:**\n\n1. Лишити ідею?\n   (бо так)"
        mixed = "**Чекаю на тебе (3!):** назви - приймаєш мої 2 поради? На 1 інше питання відповідай словами."
        noise = "**Без змін:**"  # a service line after it changes nothing
        dot, grey = r"$\color{D9A05B}{\bullet}$ ", r"$\color{5F6875}{\small\textsf{Готово: reviewer - помилок нема}}$"
        cases = (("open", (ask + "\n\n" + one, noise), one), ("no question", ("Готово.",), ""),
                 ("closed by a yes", (ask + "\n\n" + one, "так"), ""), ("nothing waits", ("**Чекаю на тебе (0):** нічого",), ""),
                 ("urgent, dated", (one.replace("(1)", "(1!)") + " (з 14:05)",), one.replace("(1)", "(1!)")),
                 ("already paused once", (one + "\n\n" + pause,), one),
                 ("no count line", (ask,), "**Чекаю на тебе (1):** Лишити ідею? - так чи ні?"),
                 ("partly answered", (mixed, "так"), "**Чекаю на тебе (1!):** питання без відповіді - відповідай словами."), ("no transcript", None, ""),
                 ("a dot count line", (dot + one + "\n\n" + grey,), one),
                 ("dot lines", (f"{dot}**1. Виріши:** Лишити ідею?\n(раджу так, бо так)\n\n---\n\n{dot}**2. Зроби:** вхід - Chrome",),
                  "**Чекаю на тебе (2):** Лишити ідею? і ще 1"))
        for case, texts, waits in cases:
            for title in ("Discuss: Меню", "M: Меню", "L: Work"):
                with self.subTest(case, title=title):
                    path = self.projects / "p1" / "me-1.jsonl"
                    path.unlink(missing_ok=True)
                    if texts:
                        rows = [{"type": "custom-title", "customTitle": title}, self.human("Почнімо")]
                        for number, text in enumerate(texts):
                            row = self.human(text) if text == "так" else self.reply(text, timestamp=self.ago(60 - number))
                            if text != "так":
                                row["message"].update(id=f"r{number}", stop_reason="end_turn")
                            rows.append(row)
                        self.transcript("me-1", rows)
                    expected = waits
                    if title.startswith("L: ") and "так" in (texts or ()):  # a bare yes to a Lead takes nothing off
                        expected = texts[0].splitlines()[-1]
                    out = self.run_main("handoff", "save", "--file", "a.md", "--pause")[1]
                    self.assertEqual((dot + expected + "\n\n" if expected else "") + pause,
                                     out.partition("exactly what stands below:\n")[2].rstrip("\n"))
                    self.run_main("handoff", "clear")

    # protects: Edge - a broken transcript must not stop the pause
    def test_pause_line_stands_alone_when_the_questions_cannot_be_read(self):
        import title_count
        self.own_id("me-1")
        with mock.patch.object(title_count, "open_line", side_effect=ValueError):
            code, out = self.run_main("handoff", "save", "--file", "a.md", "--pause")
        self.assertEqual((0, "exactly what stands below:", sessions.compact_pause.PAUSE_LINE),
                         (code, out.splitlines()[-2][-26:], out.splitlines()[-1]))

    # protects: Rule - with the switch off, or no own id for the hook to know the session by, a pause is a move
    def test_handoff_save_pause_acts_as_go_when_off_or_without_an_own_id(self):
        for own, off in (("me-1", True), ("", False)):
            with self.subTest(own=own):
                self.own_id(own)
                switch = self.state / sessions.compact_pause.OFF_FILE
                self.state.mkdir(exist_ok=True)
                switch.write_text("", encoding="utf-8") if off else switch.unlink(missing_ok=True)
                out = self.run_main("handoff", "save", "--file", "a.md", "--pause")[1]
                self.assertEqual(f"handoff saved: a.md\n{sessions.LEAD_GO_NOTE}\n{sessions.PAUSE_OFF_NOTE}\n", out)
                self.assertTrue(json.loads(self.handoff_file().read_text())["go"])
                self.run_main("handoff", "clear")

    # protects: Rule - a paused lead is not told of its own handoff, nor is a paused session at work
    def test_paused_marker_is_no_request_and_no_work(self):
        self.own_id("me-1")
        self.run_main("handoff", "save", "--file", "a.md")
        self.run_main("handoff", "request")
        self.run_main("handoff", "save", "--file", "a.md", "--pause")
        self.assertEqual((0, ""), self.run_main("check"))
        self.add("m1-session", name="M: task")
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "busy"}])
        folder = dev_kit_state.project_state_dir(self.project)
        (folder / "handoff-m1-session.json").write_text(json.dumps({"file": "h.md", "paused": True}), encoding="utf-8")
        self.assertFalse(sessions.session_works(sessions.agents_list(True), "m1-session", "M: task", folder))

    # protects: Flow - the Lead sends the reminder of a paused talk, once, and other lines stay as they were
    def test_stale_line_of_a_paused_talk_ends_with_its_push(self):
        import self_push
        names = {"t1-session": "Discuss: Меню", "t2-session": "Design: Екран", "m1-session": "M: task"}
        folder, push = dev_kit_state.project_state_dir(self.project), self_push.root()
        started = time.time() - 6 * 3600 - 60
        for sid, name in names.items():
            self.add(sid, name=name)
            self.transcript(sid, [self.human("go"), self.reply("Так?", timestamp=self.ago(301))])
            self_push.save(push, sid, {"name": name, "since": started, "sent": 0, "question": "Беремо | синю \u2014 чи\nні?"})
        self.listing([{"sessionId": sid, "pid": pid, "status": "idle", "state": "idle"} for pid, sid in enumerate(names, 5)])

        def pause(sid):
            (folder / f"handoff-{sid}.json").write_text(json.dumps(
                {"file": "h.md", "paused": True, "paused_at": time.time() - 60, "session": sid}), encoding="utf-8")
        plain = {sid: f"stale: {name} | {sid} | waiting 301 min" for sid, name in names.items()}
        self.assertEqual(sorted(plain.values()), sorted(self.run_main("watch", "--interval", "0")[1].splitlines()))
        path = folder / sessions.STALE
        path.unlink()
        pause("t1-session")
        pause("m1-session")
        text = "Чекає на тебе: «Discuss: Меню» - Беремо / синю - чи ні? (6 год)"
        checked = [line for line in self.run_main("check")[1].splitlines() if "t1-session" in line][0].split(" | ")
        self.assertEqual(["waiting 301 min", f"push: {text}"], checked[3:-1])
        expected = {**plain, "t1-session": f"{plain['t1-session']} | push: {text}"}
        self.assertEqual(sorted(expected.values()), sorted(self.run_main("watch", "--interval", "0")[1].splitlines()))
        self.assertEqual((1, 0), tuple(self_push.load(push, sid)["sent"] for sid in ("t1-session", "t2-session")))
        for change in ({"off": True}, {"since": None}):  # no pushes wanted; or it waits for another session
            path.unlink()
            self_push.save(push, "t1-session", {"name": names["t1-session"], "since": started, "sent": 0, **change})
            self.assertEqual(sorted(plain.values()), sorted(self.run_main("watch", "--interval", "0")[1].splitlines()))

    # protects: Flow
    def test_handoff_request_reaches_the_lead_once_through_check_and_mark(self):
        # A lead that is not quiet is asked once; the watcher delivers the event and marks it.
        self.assertEqual((1, "dev-kit-sessions: no handoff is saved\n"), self.run_main("handoff", "request"))
        self.run_main("handoff", "save", "--file", "a.md")
        self.assertEqual((0, ""), self.run_main("check"))
        self.assertEqual((0, "handoff asked: a.md\n"), self.run_main("handoff", "request"))
        self.assertEqual((0, "handoff already asked: a.md\n"), self.run_main("handoff", "request"))
        self.assertEqual((0, "handoff | - | - | a.md | a.md\n"), self.run_main("check"))
        self.assertEqual((0, "not marked handoff - (no open request for b.md)\n"),
                         self.run_main("mark", "--kind", "handoff", "--key", "b.md"))
        self.assertEqual((0, "marked handoff -\n"), self.run_main("mark", "--kind", "handoff", "--key", "a.md"))
        self.assertEqual((0, ""), self.run_main("check"))
        self.run_main("handoff", "save", "--file", "b.md")  # a new file is the same move: no second request
        saved = json.loads(self.handoff_file().read_text())
        self.assertTrue(saved["asked"] and saved["notified"])
        self.assertEqual((0, ""), self.run_main("check"))
        self.run_main("handoff", "clear")
        self.run_main("handoff", "save", "--file", "c.md")
        self.run_main("handoff", "request")
        self.run_main("handoff", "go")  # the lead answered before the event reached it
        self.assertEqual((0, ""), self.run_main("check"))

    def live_list(self, *ids, pid=4242):
        """Make the session list show these session ids (pid None: ended ones) for the rest of the test."""
        listing = self.tmp / "live-agents.json"
        listing.write_text(json.dumps([{"sessionId": i, "id": i[:8], "pid": pid} for i in ids]), encoding="utf-8")
        env = mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(listing)})
        env.start()
        self.addCleanup(env.stop)

    # protects: Bug
    def test_handoff_save_refuses_an_id_no_live_session_has(self):
        # Job, 2026-12-17: the marker of a wrong full id was saved, nobody read it and the compact never ran.
        sid = "aaaa1111-2222-3333-4444-555566667777"
        for case, ids, pid in (("unknown", ("bbbb1111-2222-3333-4444-555566667777",), 4242), ("ended", (sid,), None)):
            with self.subTest(case):
                self.live_list(*ids, pid=pid)
                code, out = self.run_main("handoff", "save", "--session", sid, "--file", "m-1.md", "--go")
                self.assertEqual(1, code, out)
                self.assertIn("no live session has the id " + sid, out)
                self.assertFalse(self.session_marker(sid).exists())
        self.live_list(sid)
        self.assertEqual(1, self.run_main("handoff", "save", "--session", sid[:13], "--file", "m-1.md")[0], "a cut id")
        self.assertEqual(0, self.run_main("handoff", "save", "--session", sid, "--file", "m-1.md")[0])

    # protects: Edge
    def test_handoff_save_goes_on_with_a_warning_when_the_session_list_is_unreadable(self):
        sid = "aaaa1111-2222-3333-4444-555566667777"
        with mock.patch.dict(os.environ, {sessions.AGENTS_ENV: str(self.tmp / "missing.json")}):
            code, out = self.run_main("handoff", "save", "--session", sid, "--file", "m-1.md")
        self.assertEqual(0, code)
        self.assertIn("was not checked", out)
        self.assertTrue(self.session_marker(sid).exists())

    def session_marker(self, session_id):
        return dev_kit_state.project_state_dir(self.project) / f"handoff-{session_id}.json"

    # protects: Flow
    def test_handoff_marker_of_a_registry_session_is_kept_apart_from_the_leads(self):
        # The watcher asks an idle Manager to move; its marker must not be taken for the lead's, nor another Manager's.
        sid = "aaaa1111-2222-3333-4444-555566667777"
        self.live_list(sid)
        self.assertEqual((0, "none\n"), self.run_main("handoff", "status", "--session", sid))
        self.assertEqual((0, "handoff saved: m-1.md\n" + sessions.GO_NOTE.format(*sessions.compact_talk.SOON) + "\n"),
                         self.run_main("handoff", "save", "--session", sid, "--file", "m-1.md", "--go"))
        self.assertRegex(self.run_main("handoff", "status", "--session", sid)[1], r"^go m-1\.md \d+\n$")
        self.assertEqual("none\n", self.run_main("handoff", "status")[1], "the lead's marker is its own")
        self.assertEqual("none\n", self.run_main("handoff", "status", "--session", "bbbb")[1])
        self.assertTrue(self.session_marker(sid).exists())
        self.assertFalse(self.handoff_file().exists())
        self.assertEqual((0, "handoff cleared\n"), self.run_main("handoff", "clear", "--session", sid))
        self.assertFalse(self.session_marker(sid).exists())

    # protects: Bug
    def test_handoff_short_id_writes_the_marker_under_the_full_id_the_watcher_reads(self):
        # 2026-12-10: `--session f25655f8` made handoff-f25655f8.json, which the watcher (full id) never saw.
        full = "f25655f8-6c7c-4862-ad4e-bf4df517f616"
        self.live_list(full)
        self.run_main("add", "--id", full, "--name", "M: x", "--worktree", "wt", "--task", "t")
        self.run_main("add", "--id", "f25655f8-0000-4862-ad4e-bf4df517f617", "--name", "M: y", "--worktree", "wt", "--task", "t")
        code, out = self.run_main("handoff", "save", "--session", "f25655f8", "--file", "m-1.md", "--go")
        self.assertEqual(1, code, "two sessions start with it: ambiguous")
        self.assertEqual(0, self.run_main("end", "--id", "f25655f8-0000-4862-ad4e-bf4df517f617")[0])
        code, out = self.run_main("handoff", "save", "--session", "f25655f8", "--file", "m-1.md", "--go")
        self.assertEqual(0, code, out)
        self.assertTrue(self.session_marker(full).exists())
        self.assertFalse(self.session_marker("f25655f8").exists())
        self.assertRegex(self.run_main("handoff", "status", "--session", "f25655f8")[1], r"^go m-1\.md \d+\n$")
        self.assertEqual(1, self.run_main("handoff", "status", "--session", "deadbeef")[0], "unknown short id")

    # protects: Bug
    # Broke: each command resolved a session's ids itself, so one that took the full id missed a moved session's others
    def test_every_id_of_a_moved_session_reaches_its_record_and_its_marker(self):
        first, second = "aaaa1111-first", "bbbb2222-second"
        self.job("aaaa1111", first, self.projects / "p1" / "x.jsonl", resume_id=second)
        self.add(second, name="M: x")
        self.live_list(second)
        refusals = dev_kit_state.project_state_dir(self.project) / sessions.REFUSALS
        for given in (first, second, "aaaa1111", "bbbb2222"):
            with self.subTest(given=given):
                code, out = self.run_main("handoff", "save", "--session", given, "--file", "m-1.md")
                self.assertEqual(0, code, out)
                self.assertTrue(self.session_marker(second).exists())
                self.assertEqual(0, self.run_main("handoff", "go", "--session", given)[0])
                self.assertRegex(self.run_main("handoff", "status", "--session", given)[1], r"^go m-1\.md")
                self.assertEqual(0, self.run_main("handoff", "clear", "--session", given)[0])
                self.assertFalse(self.session_marker(second).exists())
                with mock.patch.object(sessions.slot_plugin, "run", return_value=None):
                    self.assertEqual(0, self.run_main("handoff", "refuse", "--session", given, "--reason", "busy")[0])
                last = json.loads(refusals.read_text(encoding="utf-8").splitlines()[-1])
                self.assertEqual((second, "M: x"), (last["session"], last["name"]))
        self.session_marker(first).write_text(json.dumps({"file": "m-1.md", "go": True}), encoding="utf-8")  # saved before the move
        self.assertEqual(0, self.run_main("handoff", "clear", "--session", first)[0])
        self.assertFalse(self.session_marker(first).exists(), "the watcher clears the old id after the record took the new one")
        self.assertEqual(second, sessions.resolve(self.records(), "aaaa1111")["id"])
        self.assertEqual(0, self.run_main("end", "--id", "aaaa1111")[0])

    # protects: Rule
    def test_handoff_session_id_must_be_a_plain_id(self):
        # It becomes part of a file name: no path may come in through it.
        for bad in ("..\\x", "a/b", "a b", "x.json"):
            code, out = self.run_main("handoff", "save", f"--session={bad}", "--file", "a.md")
            self.assertEqual(1, code, bad)
        self.assertEqual([], [p.name for p in dev_kit_state.project_state_dir(self.project).glob("handoff*")])

    # protects: Regression
    def test_handoff_from_inside_the_claude_folder_is_refused(self):
        # L: Zhratva, 2026-11-30: the Lead ran `handoff save --go` from ~/.claude/handoffs/Zhratva, the marker went to the
        # state folder of ~/.claude and the watcher never moved it. Run from there, the handshake refuses; status still works.
        claude = self.tmp / "claude-config"
        inside = claude / "handoffs" / "Zhratva"
        inside.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(claude)}):
            for argv in (["save", "--file", "a.md", "--go"], ["go"], ["request"], ["refuse", "--reason", "x"],
                         ["save", "--session", "abc-1", "--file", "a.md"]):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    code = sessions.main(["--project", str(inside), "handoff", *argv])
                self.assertEqual(1, code, argv)
                self.assertIn("not in a project", err.getvalue(), argv)
            self.assertEqual([], list(self.state.rglob("handoff*")))
            self.assertEqual((0, "handoff saved: a.md\n"), self.run_main("handoff", "save", "--file", "a.md"))

    def stub_rules_kit(self, exit_code=0):
        """A retro command that records its arguments (env DEV_KIT_SLOT_RETRO_BIN); the file of the calls."""
        calls = self.tmp / "rules-kit-calls.jsonl"
        stub = self.tmp / "stub_rules_kit.py"
        stub.write_text("import json, sys\nopen(%r, 'a', encoding='utf-8').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                        "print('added to x')\nsys.exit(%d)\n" % (str(calls), exit_code), encoding="utf-8")
        env = mock.patch.dict(os.environ, {"DEV_KIT_SLOT_RETRO_BIN": str(stub)})
        env.start()
        self.addCleanup(env.stop)
        return calls

    # protects: Rule
    def test_handoff_refuse_logs_the_reason_and_reports_it_as_critical_to_the_retro(self):
        calls = self.stub_rules_kit()
        self.add("aaaa1111-2222", name="M: ship it")
        code, out = self.run_main("handoff", "refuse", "--session", "aaaa1111-2222", "--reason", "a  build\nruns")
        self.assertEqual((0, "refusal logged: M: ship it\n"), (code, out))
        log = dev_kit_state.project_state_dir(self.project) / "refusals.jsonl"
        entry = json.loads(log.read_text(encoding="utf-8"))
        self.assertEqual(("aaaa1111-2222", "M: ship it", "a build runs"), (entry["session"], entry["name"], entry["reason"]))
        self.assertTrue(entry["time"])
        argv = json.loads(calls.read_text(encoding="utf-8"))
        self.assertEqual(["add", "--set", "pc-kit", "--critical", "--from", "M: ship it", "--text",
                          "move refusal | M: ship it: a build runs"], argv)

    # protects: Rule
    def test_handoff_refuse_again_within_12_hours_is_logged_but_not_reported_again(self):
        # A session asked every hour and refusing every time is one finding for the retro, not one per ask.
        calls = self.stub_rules_kit()
        self.add("aaaa1111-2222", name="M: ship it")
        self.add("bbbb1111-2222", name="M: other")
        log = dev_kit_state.project_state_dir(self.project) / "refusals.jsonl"
        old = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(time.time() - 13 * 3600))
        old = old[:-2] + ":" + old[-2:]  # +0300 -> +03:00
        log.write_text(json.dumps({"time": old, "session": "aaaa1111-2222", "name": "M: ship it", "reason": "r"}) + "\n"
                       + "not json\n", encoding="utf-8")
        self.assertEqual(0, self.run_main("handoff", "refuse", "--session", "aaaa1111-2222", "--reason", "13 h later")[0])
        self.assertEqual(1, len(calls.read_text(encoding="utf-8").splitlines()), "13 hours old: reported again")
        code, out = self.run_main("handoff", "refuse", "--session", "aaaa1111-2222", "--reason", "an hour later")
        self.assertEqual(0, code)
        self.assertIn("within the last 12 hours", out)
        self.assertEqual(1, len(calls.read_text(encoding="utf-8").splitlines()), "within 12 hours: not reported again")
        self.assertEqual(3, len([line for line in log.read_text(encoding="utf-8").splitlines() if line.startswith("{")]),
                         "every refusal is still logged")
        self.run_main("handoff", "refuse", "--session", "bbbb1111-2222", "--reason", "another session")
        self.assertEqual(2, len(calls.read_text(encoding="utf-8").splitlines()), "another session is its own finding")

    # protects: Rule
    def test_handoff_refuse_with_an_empty_reason_is_refused_and_logs_nothing(self):
        calls = self.stub_rules_kit()
        for reason in ("", "   "):
            self.assertEqual(2, self.run_main("handoff", "refuse", "--reason", reason)[0])
        self.assertFalse((dev_kit_state.project_state_dir(self.project) / "refusals.jsonl").exists())
        self.assertFalse(calls.exists())

    # protects: Rule
    def test_handoff_refuse_still_logs_when_the_retro_report_fails(self):
        # The report is a courtesy of the command, never its failure: the log line is what the retro reads later.
        self.stub_rules_kit(exit_code=2)
        code, out = self.run_main("handoff", "refuse", "--reason", "a decision is only in my head")
        self.assertEqual(0, code)
        self.assertIn("not reported to the retro", out)
        log = dev_kit_state.project_state_dir(self.project) / "refusals.jsonl"
        self.assertEqual(1, len(log.read_text().splitlines()))
        log.unlink()  # (a second refusal within 12 hours is not reported at all)
        with mock.patch.dict(os.environ, {"DEV_KIT_SLOT_RETRO_BIN": str(self.tmp / "missing.py")}), \
                mock.patch.object(sessions.slot_plugin, "lookup", return_value=None):
            code, out = self.run_main("handoff", "refuse", "--reason", "again")
        self.assertEqual(0, code)
        self.assertIn("not reported to the retro", out)

    # protects: Flow
    def test_rekey_gives_the_record_the_new_session_id_and_keeps_the_rest(self):
        # A /clear move gives the job a new session id: the registry must follow it or the Manager looks gone.
        self.add("abcd1234-0000", name="M: x", parent="p0")
        self.add("zzzz9999-0000", name="M: y")
        before = self.records()[0]
        self.assertEqual(0, self.run_main("rekey", "--old", "abcd1234", "--new", "ffff0000-1111")[0])  # short id as in `end`
        after = self.records()[0]
        self.assertEqual("ffff0000-1111", after["id"])
        self.assertEqual({k: v for k, v in before.items() if k != "id"}, {k: v for k, v in after.items() if k != "id"})
        self.assertEqual("zzzz9999-0000", self.records()[1]["id"])

    # protects: Bug
    def test_moved_session_that_fills_up_again_is_reported_again(self):
        # Review, 2026-12-18: a talk session moves in place, and the rekey carried its `fill` mark to the fresh context.
        self.add("abcd1234-0000", name="Discuss: x")
        self.assertEqual(0, self.run_main("mark", "--kind", "fill", "--id", "abcd1234-0000", "--key", "fill")[0])
        self.assertEqual(0, self.run_main("rekey", "--old", "abcd1234-0000", "--new", "ffff0000-1111")[0])
        self.transcript("ffff0000-1111", [self.assistant(0, 0, 150000)])
        self.listing([{"id": "ffff0000", "kind": "background", "sessionId": "ffff0000-1111", "pid": 11, "state": "working"}])
        self.assertIn("fill | Discuss: x | ffff0000-1111 | 75% of 200000 | fill\n", self.run_main("check")[1])

    # protects: Bug
    def test_session_that_did_not_move_is_reported_again_after_growth_or_a_compaction(self):
        # Retro 2026-12-30: one ask per id let a session run compaction after compaction with no second ask.
        self.add("abcd1234-0000", name="Interaction: x")
        self.listing([{"id": "abcd1234", "kind": "background", "sessionId": "abcd1234-0000", "pid": 11, "state": "working"}])
        for tokens, told in ((70000, True), (89000, False), (90000, True), (20000, False), (65000, False), (67000, True)):
            self.transcript("abcd1234-0000", [self.assistant(0, 0, tokens)])
            out = self.run_main("check")[1]
            self.assertEqual(told, "fill | Interaction: x | abcd1234-0000 | " in out, (tokens, out))
            if told:
                self.run_main("mark", "--kind", "fill", "--id", "abcd1234-0000", "--key", "fill")
                self.assertNotIn("fill | ", self.run_main("check")[1], tokens)

    # protects: Edge
    def test_rekey_refuses_an_unknown_old_id_and_a_new_id_of_another_record(self):
        self.add("aaaa1111-0000")
        self.add("bbbb2222-0000")
        self.assertEqual(1, self.run_main("rekey", "--old", "nope", "--new", "cccc3333-0000")[0])
        self.assertEqual(1, self.run_main("rekey", "--old", "aaaa1111-0000", "--new", "bbbb2222-0000")[0])
        self.assertEqual(0, self.run_main("rekey", "--old", "aaaa1111-0000", "--new", "aaaa1111-0000")[0])
        self.assertEqual(["aaaa1111-0000", "bbbb2222-0000"], [r["id"] for r in self.records()])

    def job(self, short, session_id, link, resume_id=None):
        folder = self.jobs / short
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "state.json").write_text(json.dumps({"sessionId": session_id, "resumeSessionId": resume_id or session_id,
                                                       "linkScanPath": str(link), "name": "P: x"}), encoding="utf-8")

    # protects: Bug
    def test_transcript_follows_the_jobs_new_file_after_a_clear(self):
        # After /clear the job keeps its sessionId but writes a new file; the old one would make the lead look full.
        self.transcript("old-session", [self.assistant(0, 0, 150000)])
        self.transcript("new-session", [self.assistant(0, 0, 2000)])
        self.job("oldsess1", "old-session", self.projects / "p1" / "new-session.jsonl", resume_id="new-session")
        self.job("other111", "other-session", self.projects / "p1" / "other-session.jsonl")
        for own in ("old-session", "new-session"):  # CLAUDE_CODE_SESSION_ID may hold either after the clear
            with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": own}):
                self.assertEqual((0, f"self | {own} | 2000 tokens | window 200000 | 1%\n"), self.run_main("fill", "--self"))
        self.assertEqual((0, "old-session | 2000 | 200000 | claude-haiku-4-5-20251001\n"),
                         self.run_main("size", "--id", "old-session"))
        (self.projects / "p1" / "new-session.jsonl").unlink()  # a job whose file is gone: the id's own file
        self.assertEqual((0, "self | old-session | 150000 tokens | window 200000 | 75% OVER\n"),
                         self.run_main("fill", "--self", "old-session"))

    # protects: Bug
    def test_moved_session_listed_under_its_other_id_is_not_gone(self):
        # After a move the session list flips between the job's two ids; a live Manager was reported gone.
        self.job("aaaa1111", "aaaa1111-first", self.projects / "p1" / "x.jsonl", resume_id="bbbb2222-second")
        for own, shown in (("bbbb2222-second", "aaaa1111-first"), ("aaaa1111-first", "bbbb2222-second")):
            with self.subTest(own=own):
                live = [{"id": "aaaa1111", "sessionId": shown, "pid": 11, "state": "working"}]
                self.assertEqual([], sessions.gone_sessions([("M: x", own)], live))
                ended = [{"id": "aaaa1111", "sessionId": shown, "state": "stopped"}]
                self.assertEqual([("M: x", own, "stopped")], sessions.gone_sessions([("M: x", own)], ended))
                other = [{"id": "cccc3333", "sessionId": "cccc3333-other", "pid": 12, "state": "working"}]
                self.assertEqual([("M: x", own, "not in the session list")],
                                 sessions.gone_sessions([("M: x", own)], other))

    # protects: Bug
    def test_check_follows_the_job_when_its_session_id_changes_past_both_job_ids(self):
        # Zhratva, 2026-12-07: the record kept a session id the job state no longer named (the list showed a third
        # id), so a live Manager was reported gone and a closed one was never respawned.
        self.job("aaaa1111", "aaaa1111-first", self.projects / "p1" / "x.jsonl", resume_id="bbbb2222-second")
        self.add("bbbb2222-second", name="M: x")
        self.assertEqual("aaaa1111", self.records()[0].get("job"))  # add keeps the job's short id
        self.job("aaaa1111", "aaaa1111-first", self.projects / "p1" / "x.jsonl", resume_id="cccc3333-third")
        self.listing([{"id": "aaaa1111", "kind": "background", "sessionId": "cccc3333-third", "pid": 11,
                       "state": "working"}])
        self.assertEqual((0, ""), self.run_main("check"))
        record = self.records()[0]
        self.assertEqual(("cccc3333-third", "aaaa1111"), (record["id"], record["job"]))  # the record follows the job
        self.assertEqual((0, "unchanged: M: x (cccc3333-third)\n"),  # the watcher's own rekey after its move
                         self.run_main("rekey", "--old", "bbbb2222-second", "--new", "cccc3333-third"))
        for kind in ("finished", "fill"):
            self.assertEqual(0, self.run_main("mark", "--kind", kind, "--id", "cccc3333-third", "--key", kind)[0])
        self.job("aaaa1111", "aaaa1111-first", self.projects / "p1" / "x.jsonl", resume_id="dddd4444-fourth")
        self.listing([{"id": "aaaa1111", "kind": "background", "sessionId": "dddd4444-fourth", "state": "stopped"}])
        self.run_main("check")  # a closed one: the record still follows, so the watcher can respawn it
        self.assertEqual("dddd4444-fourth", self.records()[0]["id"])
        delivered = json.loads((dev_kit_state.project_state_dir(self.project) / sessions.DELIVERED).read_text())
        # The marks follow, so no event comes twice; only `fill` does not: the new id is a fresh context that may fill again.
        self.assertEqual({"dddd4444-fourth": {"finished": "finished"}}, delivered)
        closed = json.loads((dev_kit_state.project_state_dir(self.project) / sessions.CLOSED).read_text())
        self.assertEqual(["dddd4444-fourth"], list(closed))

    # protects: Edge
    def test_check_fills_the_job_of_an_old_record_while_its_id_still_matches(self):
        self.add("eeee5555-0000", name="M: old")
        self.listing([{"id": "eeee5555", "kind": "background", "sessionId": "eeee5555-0000", "pid": 3, "state": "working"},
                      {"pid": 4, "kind": "interactive", "sessionId": "ffff6666-0000"}])
        self.assertEqual((0, ""), self.run_main("check"))
        self.assertEqual(("eeee5555-0000", "eeee5555"), (self.records()[0]["id"], self.records()[0].get("job")))

    # protects: Flow
    def test_fill_self_reads_the_own_transcript_by_env_or_by_id(self):
        # The lead asks about its own context; the registry holds only the Manager sessions.
        self.transcript("me-session", [self.assistant(0, 0, 50000)])
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "me-session"}):
            self.assertEqual((0, "self | me-session | 50000 tokens | window 200000 | 25%\n"), self.run_main("fill", "--self"))
        self.assertEqual((0, "self | me-session | 50000 tokens | window 200000 | 25%\n"),
                         self.run_main("fill", "--self", "me-session"))
        self.assertEqual((0, "self | other | no transcript\n"), self.run_main("fill", "--self", "other"))

    # protects: Edge
    def test_fill_self_without_an_id_fails(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": ""}):
            code, out = self.run_main("fill", "--self")
        self.assertEqual(1, code)
        self.assertIn("session id", out)

    # protects: Rule
    def test_fill_self_ignores_the_registry_and_honours_limit_window_and_over_only(self):
        self.add("a1")
        self.transcript("a1", [self.assistant(0, 0, 150000)])  # a Manager row that must not show up
        (dev_kit_state.project_state_dir(self.project) / "sessions.json").write_text("{nope", encoding="utf-8")
        self.transcript("me-session", [self.assistant(0, 0, 150000)])
        self.assertEqual((0, "self | me-session | 150000 tokens | window 200000 | 75% OVER\n"),
                         self.run_main("fill", "--self", "me-session"))
        self.assertEqual((0, "self | me-session | 150000 tokens | window 200000 | 75% OVER\n"),
                         self.run_main("fill", "--self", "me-session", "--over-only"))
        self.assertIn("window 1000000 | 15%\n", self.run_main("fill", "--self", "me-session", "--window", "1000000")[1])
        self.assertEqual((0, ""), self.run_main("fill", "--self", "me-session", "--limit", "0.9", "--over-only"))
        self.assertEqual((0, ""), self.run_main("fill", "--self", "other", "--over-only"))

    def releases(self, data):
        path = self.tmp / "releases.json"
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return str(path)

    # protects: Rule
    def test_release_names_the_newest_critical_release_the_lead_lacks(self):
        marks = self.releases({
            "0.1.9": {"kind": "critical", "date": "2026-11-20", "reason": "old"},
            "0.1.10": {"kind": "critical", "date": "2026-11-21", "reason": "a"},
            "0.1.11": {"kind": "routine", "date": "2026-11-21", "reason": "r"},
            "0.1.12": {"kind": "critical", "date": "2026-11-22", "reason": "b"},
            "0.1.13": {"kind": "critical", "date": "2026-11-23", "reason": "c"}})
        for start, to, said in (("0.1.9", "0.1.12", "critical 0.1.12: b\n"),  # 0.1.10 > 0.1.9: compared as numbers
                                ("0.1.9", "0.1.10", "critical 0.1.10: a\n"),
                                ("0.1.10", "0.1.11", "routine\n"),  # the version it started on is not lacked
                                ("0.1.12", "0.1.12", "routine\n")):
            with self.subTest(start=start, to=to):
                self.assertEqual((0, said), self.run_main("release", "--from", start, "--to", to, "--file", marks))

    # protects: Rule
    def test_release_for_an_unknown_start_version_goes_by_the_start_day(self):
        marks = self.releases({"0.1.10": {"kind": "critical", "date": "2026-11-21", "reason": "a"},
                               "0.1.11": {"kind": "critical", "date": "2026-11-22", "reason": "b"},
                               "0.1.12": {"kind": "routine", "date": "2026-11-23", "reason": "r"}})
        started = datetime_local(2026, 11, 22, 12)
        self.assertEqual((0, "critical 0.1.11: b\n"), self.run_main(
            "release", "--from", "older", "--to", "0.1.12", "--started", started, "--file", marks))
        self.assertEqual((0, "routine\n"), self.run_main(
            "release", "--from", "older", "--to", "0.1.12", "--started", datetime_local(2026, 11, 23, 9), "--file", marks))
        self.assertEqual((0, "routine\n"), self.run_main("release", "--from", "older", "--to", "0.1.12", "--file", marks),
                         "no start time either: nothing is known, so routine")

    # protects: Rule
    def test_release_tells_a_clean_mark_in_the_range_whatever_the_kind(self):
        # A clean mark (a rename a running lead holds in its context) comes as a second line after the kind line.
        marks = self.releases({
            "0.1.9": {"kind": "routine", "date": "2026-11-20", "reason": "old", "clean": True},
            "0.1.10": {"kind": "critical", "date": "2026-11-21", "reason": "a"},
            "0.1.11": {"kind": "routine", "date": "2026-11-22", "reason": "r", "clean": True},
            "0.1.12": {"kind": "routine", "date": "2026-11-23", "reason": "n", "clean": False}})
        for start, to, said in (("0.1.9", "0.1.10", "critical 0.1.10: a\n"),  # 0.1.9 is not lacked: not clean
                                ("0.1.9", "0.1.11", "critical 0.1.10: a\nclean\n"),
                                ("0.1.10", "0.1.12", "routine\nclean\n"),
                                ("0.1.11", "0.1.12", "routine\n")):  # false and a missing field mean not clean
            with self.subTest(start=start, to=to):
                self.assertEqual((0, said), self.run_main("release", "--from", start, "--to", to, "--file", marks))
        started = datetime_local(2026, 11, 22, 12)  # unknown start version: by the start day, as for critical
        self.assertEqual((0, "routine\nclean\n"), self.run_main(
            "release", "--from", "older", "--to", "0.1.12", "--started", started, "--file", marks))

    # protects: Edge
    def test_release_counts_a_clean_value_that_is_not_true_as_not_clean_with_a_warning(self):
        marks = self.releases({"0.1.2": {"kind": "routine", "date": "2026-11-23", "reason": "x", "clean": "yes"}})
        code, out = self.run_main("release", "--from", "0.1.1", "--to", "0.1.2", "--file", marks)
        self.assertEqual(0, code)
        self.assertIn("routine\n", out)
        self.assertNotIn("\nclean\n", out)
        self.assertIn("dev-kit-sessions: ", out)

    # protects: Edge
    def test_release_with_a_missing_or_broken_mark_counts_as_routine(self):
        missing = str(self.tmp / "none.json")
        self.assertEqual((0, "routine\n"), self.run_main("release", "--from", "0.1.1", "--to", "0.1.2", "--file", missing))
        for data in ("{nope", "[]", {"0.1.2": {"kind": "urgent", "date": "2026-11-23", "reason": "x"}},
                     {"0.1.2": {"kind": "critical", "date": "23.11.2026", "reason": "x"}}):
            with self.subTest(data=data):
                code, out = self.run_main("release", "--from", "0.1.1", "--to", "0.1.2", "--file", self.releases(data))
                self.assertEqual(0, code)
                self.assertIn("routine\n", out)
                self.assertIn("dev-kit-sessions: ", out)
                self.assertNotIn("critical", out)

    def owner(self, text, minutes_ago):
        return {"type": "user", "timestamp": self.ago(minutes_ago), "origin": {"kind": "human"},
                "message": {"role": "user", "content": text}}

    # protects: Rule
    def test_quiet_tells_a_recent_owner_message_and_an_open_question(self):
        tool_result = {"type": "user", "timestamp": self.ago(0),
                       "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}}
        peer = {"type": "user", "timestamp": self.ago(1), "isMeta": True, "origin": {"kind": "peer", "body": "C: done"},
                "message": {"role": "user", "content": "C: done"}}
        question = "Звіт.\n\nЛишаємо X? (бо так простіше)\n   Рекомендую: так - це дешевше.\n"
        new_question = "Звіт.\n\n**Раджу погодитись:**\n\n1. Лишаємо X?\n   (бо це дешевше)\n"
        cases = (("question with the new bracketed advice line", [self.owner("go", 10), self.reply(new_question)],
                  "active open question"),
                 ("owner wrote 2 min ago", [self.owner("go on", 2), self.reply("Done.")], "active owner "),
                 ("question with its recommendation", [self.owner("go", 10), self.reply(question)], "active open question"),
                 ("dot question above a grey line", [self.owner("go", 10), self.reply(
                     r"$\color{D9A05B}{\bullet}$ **Виріши:** Лишаємо X?" "\n\n" r"$\color{5F6875}{\small\textsf{Готово: coder - меню}}$")],
                  "active open question"),
                 ("bold question", [self.owner("go", 10), self.reply("Merge it?**  ")], "active open question"),
                 ("answered long ago", [self.reply(question), self.owner("так", 10), self.reply("Merged.")], "quiet"),
                 ("question answered", [self.reply(question), self.owner("так", 10)], "quiet"),
                 ("peer and tool result are not the owner", [self.owner("go", 10), self.reply("Done."), peer, tool_result],
                  "quiet"),
                 ("a subagent's question is not the lead's", [self.owner("go", 10), self.reply("Done."),
                                                             self.reply("Which file?", isSidechain=True)], "quiet"))
        for case, entries, said in cases:
            with self.subTest(case):
                self.transcript("lead-1", entries)
                code, out = self.run_main("quiet", "--id", "lead-1")
                self.assertEqual(0, code)
                self.assertTrue(out.startswith(said), out)
        self.transcript("lead-1", [self.owner("go on", 2), self.reply("Done.")])
        self.assertEqual("quiet\n", self.run_main("quiet", "--id", "lead-1", "--minutes", "1")[1])
        self.assertEqual("active no transcript\n", self.run_main("quiet", "--id", "missing")[1])

    # ---- the report clock (docs/features/task-time-left.md, "Progress reports") ----

    def clock_file(self):
        return dev_kit_state.project_state_dir(self.project) / sessions.report_clock.FILE

    def clock(self):
        return json.loads(self.clock_file().read_text(encoding="utf-8"))

    def back_date(self, session_id, seconds):
        """Move the clock's last update `seconds` back, as if that much time passed since the last check."""
        data = self.clock()
        data[session_id]["at"] -= seconds
        self.clock_file().write_text(json.dumps(data), encoding="utf-8")

    def missed_lines(self):
        code, out = self.run_main("check")
        self.assertEqual(0, code, out)
        return [line for line in out.splitlines() if line.startswith("missed | ")]

    # protects: Rule
    def test_a_missed_report_counts_only_work_time_and_is_reported_once_per_due(self):
        # Owner, 2026-12-13, points 3, 6 and 12: the first report is due at minute 10 of work; waiting is not work.
        self.add("m1-session", name="M: task", estimate="20")
        self.assertEqual(20, self.clock()["m1-session"]["estimate_min"])
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "idle", "state": "idle"}])
        self.transcript("m1-session", [self.human("go"), self.reply("Question?")])
        for _ in range(4):  # 20 idle minutes: the clock stands
            self.back_date("m1-session", 300)
            self.assertEqual([], self.missed_lines())
        self.assertEqual(600, self.clock()["m1-session"]["left_s"])
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "busy"}])
        self.back_date("m1-session", 3600)  # a long gap counts as MAX_STEP_S only
        self.assertEqual([], self.missed_lines())
        self.back_date("m1-session", 300)
        (line,) = self.missed_lines()
        key = self.clock()["m1-session"]["due_key"]
        self.assertEqual(f"missed | M: task | m1-session | no report for 10 min of work (last estimate ~20 min), no activity | {key}", line)
        self.assertTrue(key.startswith("start:"))
        self.assertEqual([line], self.missed_lines(), "not marked: shown again")
        self.assertEqual(0, self.run_main("mark", "--kind", "missed", "--id", "m1-session", "--key", key)[0])
        self.assertEqual([], self.missed_lines(), "marked: armed again for the next interval")
        self.assertEqual(f"{key}#m2", self.clock()["m1-session"]["due_key"])
        for _ in range(2):
            self.back_date("m1-session", 300)
            found = self.missed_lines()
        self.assertEqual([f"missed | M: task | m1-session | no report for 20 min of work (last estimate ~20 min), no activity | {key}#m2"],
                         found)

    def tool_use(self, minutes_ago):
        return {"type": "assistant", "timestamp": self.ago(minutes_ago), "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "x"}}]}}

    def due_again(self, *entries):
        """The clock ran out on a busy session whose transcript is `entries`: the `missed` lines of the next check."""
        self.transcript("m1-session", list(entries))
        data = self.clock()
        data["m1-session"]["left_s"] = 0
        self.clock_file().write_text(json.dumps(data), encoding="utf-8")
        return self.missed_lines()

    # protects: Rule
    def test_an_overdue_report_of_an_active_manager_wakes_the_lead_at_the_third_miss_in_a_row(self):
        # Replays «M: Звичайні кількості в рецептах», 2026-12-16 15:18, 15:32, 15:45 UTC: overdue at 48, 62 and 74 min of
        # work with fresh tool calls each time; the lead was woken three times and only the last wake was of use.
        self.add("m1-session", name="M: task", estimate="20")
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "busy"}])
        self.assertEqual([], self.due_again(self.tool_use(3)))
        self.assertEqual([], self.due_again(self.tool_use(1)))
        (line,) = self.due_again(self.tool_use(2))
        key = line.split(" | ")[-1]
        self.assertTrue(key.endswith("#m3"), key)
        self.assertIn("), active, miss 3 in a row | ", line)
        self.assertEqual([line], self.missed_lines(), "not marked: shown again")
        self.run_main("mark", "--kind", "missed", "--id", "m1-session", "--key", key)
        self.assertEqual([], self.missed_lines())
        self.assertEqual([], self.due_again(self.tool_use(1)), "delivered: the count starts anew")

    # protects: Rule
    def test_an_overdue_report_of_a_silent_manager_wakes_the_lead_at_once(self):
        # Replays «M: Старі «Невідомо» в рецептах», 2026-12-15 15:06 UTC: no transcript entry for 12.9 min; the lead asked
        # it for a report. Its words, a queued message and a helper that writes nothing are no activity.
        self.add("m1-session", name="M: task", estimate="20")
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "busy"}])
        incoming = {"type": "user", "timestamp": self.ago(1), "message": {"role": "user", "content": "[EVT-1] x"}}
        helper = self.projects / "p1" / "m1-session" / "subagents" / "agent-a1.jsonl"
        helper.parent.mkdir(parents=True)
        helper.write_text(json.dumps(self.tool_use(12)) + "\n", encoding="utf-8")
        self.assertEqual(1, len(self.due_again(self.tool_use(12.9), incoming)))
        helper.write_text(json.dumps(self.tool_use(2)) + "\n", encoding="utf-8")
        self.assertEqual([], self.due_again(self.tool_use(12.9), incoming), "its helper works")

    # protects: Bug
    def test_a_report_stored_while_check_runs_is_not_overwritten(self):
        # Reviewer, 2026-12-13: check read the clock, looked at the sessions, then wrote its old copy over a ПРОГРЕС sent
        # meanwhile, so a fresh report was lost and a false `missed` came.
        self.add("m1-session", name="M: task", estimate="20")
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "busy"}])
        self.back_date("m1-session", 300)
        real = sessions.session_works

        def report_meanwhile(*args):
            data = sessions.report_clock.read(self.clock_file())
            sessions.report_clock.report(data, "m1-session", 90, time.time(), "letter-1")
            sessions.report_clock.write(self.clock_file(), data)
            return real(*args)

        with mock.patch.object(sessions, "session_works", side_effect=report_meanwhile):
            self.assertEqual([], self.missed_lines())
        entry = self.clock()["m1-session"]
        self.assertEqual(("letter-1", 90, 1620), (entry["due_key"], entry["estimate_min"], entry["left_s"]))

    # protects: Edge
    def test_an_idle_manager_works_while_its_own_background_run_goes_but_not_after_zastriah(self):
        # Settled by the closing check, 2026-12-13: a background run the Manager waits on counts as work.
        self.add("m1-session", name="M: task", estimate="30")
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "idle"}])
        run = [{"type": "assistant", "message": {"role": "assistant", "content": [
                   {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "npm test", "run_in_background": True}}]}},
               {"type": "user", "message": {"role": "user", "content": [
                   {"type": "tool_result", "tool_use_id": "t1", "content": "Command running in background with ID: b1"}]}}]
        self.transcript("m1-session", run)
        agents = sessions.agents_list(True)
        folder = dev_kit_state.project_state_dir(self.project)
        self.assertTrue(sessions.session_works(agents, "m1-session", "M: task", folder))
        stuck = {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "t2", "name": "SendMessage", "input": {"to": "L: P", "message": "ЗАСТРЯГ - впав git"}}]}}
        self.transcript("m1-session", run + [stuck])
        self.assertFalse(sessions.session_works(agents, "m1-session", "M: task", folder))
        done = {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "t3", "name": "Bash", "input": {"command": "dev-kit-sessions mail send --to 'L: P' --text 'ГОТОВО - зроблено'"}}]}}
        self.transcript("m1-session", run + [done])
        self.assertFalse(sessions.session_works(agents, "m1-session", "M: task", folder),
                         "Zhratva, 2026-12-17: a Manager done and waiting on a review is not working")
        self.transcript("m1-session", run)
        (folder / "handoff-m1-session.json").write_text(json.dumps({"file": "h.md"}), encoding="utf-8")
        self.assertFalse(sessions.session_works(agents, "m1-session", "M: task", folder))

    def send_progress(self, text, *extra):
        self.listing([{"sessionId": "m1-session", "pid": 5, "status": "busy", "name": "M: task"},
                      {"sessionId": "lead-1", "pid": 6, "status": "idle", "name": "L: Proj"}])
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "m1-session"}):
            return self.run_main("mail", "send", "--to", "L: Proj", "--text", text, *extra)

    # protects: Rule
    def test_a_progress_report_sets_the_next_due_and_a_big_growth_comes_at_once(self):
        # Owner, 2026-12-13, points 4, 5 and 8: next report after 30% of the time left, never under 10 minutes; a
        # growth of about half again or more reaches the owner at once (wait 0: a talk does not hold it).
        self.add("m1-session", name="M: task", estimate="20")
        code, out = self.send_progress("ПРОГРЕС - лишилось ~15 хв: пишу тести")
        self.assertEqual(0, code, out)
        self.assertIn("kind=ПРОГРЕС | wait=-", out.splitlines()[0])
        self.assertEqual("next report due after ~10 min of work", out.splitlines()[-1])
        self.assertEqual((15, 600), (self.clock()["m1-session"]["estimate_min"], self.clock()["m1-session"]["left_s"]))
        code, out = self.send_progress("ПРОГРЕС - лишилось ~2 год: усі тести; виросло: тести всього репозиторію")
        self.assertEqual(0, code, out)
        self.assertIn("wait=0", out.splitlines()[0])
        self.assertEqual("next report due after ~36 min of work", out.splitlines()[-1])
        code, out = self.send_progress("ПРОГРЕС - лишилось ~100 хв: далі", "--next", "50")
        self.assertIn("wait=-", out.splitlines()[0], "100 is under 1.5 times 120: no growth")
        self.assertEqual("next report due after ~50 min of work", out.splitlines()[-1])
        estimates = [json.loads(line) for line in (self.tmp / "records" / "live.jsonl").read_text(encoding="utf-8").splitlines()
                     if json.loads(line)["kind"] == "estimate"]
        self.assertEqual([("lead", 20, None), ("manager", 15, None), ("manager", 120, "тести всього репозиторію"),
                          ("manager", 100, None)],
                         [(row["source"], row["minutes"], row.get("reason")) for row in estimates])
        self.assertEqual(2, self.send_progress("ПРОГРЕС - пишу тести")[0], "no time left given")
        self.assertEqual(2, self.send_progress("ПРОГРЕС - лишилось ~30 хв: x", "--next", "5")[0])

    # protects: Flow
    # protects: Rule
    def test_add_of_a_manager_with_no_estimate_takes_the_project_median(self):
        # Retro 2026-12-16 (estimates-far-over-real): the Lead's estimates ran over twice too long; the median is the default.
        from unittest import mock
        with mock.patch.object(sessions, "estimate_basis", return_value=("Alpha", 9, 3)):
            self.add("m1-session", name="M: task")
            self.add("d1-session", name="Discuss: talk")
        self.assertEqual(9, self.clock()["m1-session"]["estimate_min"])
        self.assertNotIn("d1-session", self.clock())

    def test_estimate_basis_gives_the_median_active_minutes_of_past_managers(self):
        code, out = self.run_main("estimate-basis", "--project", "Alpha")
        self.assertEqual((0, "estimate basis Alpha: no data (no past Manager task of this project in the records store)\n"),
                         (code, out))
        conn = sessions.records_db().connect()
        rows = [("s1", "M: a", "Alpha", 300000), ("s1", "M: a", "Alpha", 240000), ("s2", "C: b", "Alpha", 1200000),
                ("s3", "M: c", "Alpha", 60000), ("s4", "L: Alpha", "Alpha", 9000000), ("s5", "M: d", "Beta", 9000000)]
        for number, (sid, name, project, ms) in enumerate(rows):
            conn.execute("INSERT OR IGNORE INTO sessions(session_id, project, name) VALUES(?,?,?)", (sid, project, name))
            conn.execute("INSERT INTO system_records(file_id, uuid, session_id, project, kind, ts, duration_ms)"
                         " VALUES(1,?,?,?,?,?,?)",
                         (f"u{number}", sid, project, "turn_duration", f"2026-11-20T1{number}:00:00Z", ms))
        # A helper launched in s1's last turn (10:56-11:00) and done 6 minutes after it: 5 + 4 + 6 minutes.
        conn.execute("INSERT INTO tool_calls(file_id, call_id, session_id, tool, ts, background, end_ts)"
                     " VALUES(1, 'c1', 's1', 'Agent', '2026-11-20T10:58:00Z', 1, '2026-11-20T11:06:00Z')")
        conn.commit()
        # A store no import touched since the update has no `active_spans` yet: no data, no crash.
        self.assertIn("no data", self.run_main("estimate-basis", "--project", "Alpha")[1])
        conn.executescript((Path(sessions.__file__).parent / "records" / "views.sql").read_text(encoding="utf-8"))
        conn.close()
        self.assertEqual((0, "estimate basis Alpha: median ~15 min of active work over 3 past Manager tasks\n"),
                         self.run_main("estimate-basis", "--project", "Alpha"))


def datetime_local(*parts):
    """An ISO time with the local offset: its local date is the given one in any time zone."""
    from datetime import datetime
    return datetime(*parts).astimezone().isoformat()


class NewSessionGraceTest(unittest.TestCase):
    def test_a_session_registered_after_the_list_was_read_is_not_gone(self):  # Rule: no false gone for a new Manager
        at = 1_800_000_000
        fresh = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at - 30))
        old = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at - 600))
        records = [{"id": "new", "started": fresh}, {"id": "old", "started": old}, {"id": "listed", "started": fresh}]
        gone = [("N", "new", "not in the session list"), ("O", "old", "not in the session list"),
                ("L", "listed", "done")]
        agents = [{"sessionId": "listed", "state": "done"}]
        self.assertEqual([item[1] for item in sessions.not_new(gone, agents, records, at)], ["old", "listed"])


class ReleaseMarksRepoTest(unittest.TestCase):
    # protects: Rule
    def test_installed_version_of_every_plugin_has_a_release_mark(self):
        # The watcher reads each plugin's own file to decide when the leads restart; a bump without a mark counts
        # as routine.
        plugins = Path(__file__).resolve().parent.parent.parent / "plugins"
        for plugin in ("design-kit", "dev-kit", "pc-kit", "rules-kit", "spend-kit", "unity-kit", "web-kit"):
            with self.subTest(plugin=plugin):
                folder = plugins / plugin
                version = json.loads((folder / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
                marks = json.loads((folder / "releases.json").read_text(encoding="utf-8"))
                self.assertIn(version, marks, f"add the release mark of the new version to plugins/{plugin}/releases.json")
                entries, warnings = sessions.read_releases(folder / "releases.json")
                self.assertEqual([], warnings)
                self.assertIn(version, [entry[1] for entry in entries])
                self.assertTrue(marks[version]["reason"].strip())


class MailSendOwnerAskTests(unittest.TestCase):
    def test_owner_ask_letter_is_refused_with_exit_3(self):  # Rule: plugins/dev-kit/messages.md, «On the owner's ask»
        import argparse
        args = argparse.Namespace(text="ДО ВІДОМА - На прохання власника: «консоль видно»", text_file=None,
                                  to="L: Job", wait=None, why=None, at_once=False)
        setattr(args, "self", "me")
        out = io.StringIO()
        with mock.patch.object(sessions, "find_transcript", return_value=None), \
                mock.patch.object(sessions, "agents_list", side_effect=AssertionError("must refuse first")), \
                redirect_stdout(out):
            code = sessions.mail_send(args, Path(tempfile.gettempdir()), 0)
        self.assertEqual(code, 3)
        self.assertIn("ДОРУЧЕННЯ", out.getvalue())

    def test_at_once_stores_a_doruchennia_with_wait_0(self):
        # Rule: plugins/dev-kit/messages.md, «How it is sent»: a scheduled task session reaches a lead only through
        # the mailbox, so its ДОРУЧЕННЯ is stored with --at-once and comes at once.
        import argparse
        text = "ДОРУЧЕННЯ - На прохання власника: «перевір прод»"
        args = argparse.Namespace(text=text, text_file=None, to="L: Job", wait=None, why=None, at_once=True, project=".")
        setattr(args, "self", "me")
        agents = [{"pid": 1, "sessionId": "lead-1", "name": "L: Job"}]
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sessions, "find_transcript", return_value=None), \
                mock.patch.object(sessions, "agents_list", return_value=agents), \
                mock.patch.object(sessions.mailbox, "registry", return_value=[]), \
                redirect_stdout(io.StringIO()) as out:
            code = sessions.mail_send(args, Path(tmp), time.time())
            letters = sessions.mailbox.folders(Path(tmp)).get("lead-1", [])
        self.assertEqual(0, code, out.getvalue())
        self.assertEqual(["ДОРУЧЕННЯ"], [letter["kind"] for letter in letters])
        self.assertEqual(0, letters[0]["wait_min"])
        args.wait = 5
        with mock.patch.object(sessions, "find_transcript", return_value=None), redirect_stderr(io.StringIO()):
            self.assertEqual(2, sessions.mail_send(args, Path(tempfile.gettempdir()), 0))


if __name__ == "__main__":
    unittest.main()
