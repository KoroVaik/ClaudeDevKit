"""The two saving modes for the weekly limit (plugins/dev-kit/scripts/saving_modes.py, autostart.py, the gate and message
hooks; docs/features/save-the-weekly-limit.md). State, `.claude` folder, session list and limit are throwaway: nothing real is switched."""
import importlib.util
import json
import os
import subprocess
import sys
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_autostart import PLUGINS, Env, GateTests, autostart, gate, iso  # noqa: E402
import saving_modes  # noqa: E402
import session_mailbox  # noqa: E402
import sessions  # noqa: E402

SPEC = importlib.util.spec_from_file_location("message_form", PLUGINS / "dev-kit" / "hooks" / "message-form.py")
form = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(form)
DAY = 86400
TALK, LEAD, IDLE_TALK = "Discuss: Меню", "L: Job", "Discuss: Старе"


class ModeEnv(Env):
    def setUp(self):
        super().setUp()
        self.agents_file = self.tmp / "agents.json"
        self.transcripts = self.tmp / "projects"
        patch = mock.patch.dict(os.environ, {"DEV_KIT_AGENTS_JSON": str(self.agents_file), "CLAUDE_CODE_SESSION_ID": "s-lead",
                                             "DEV_KIT_PROJECTS_DIR": str(self.transcripts)})
        patch.start()
        self.addCleanup(patch.stop)
        now = time.time()
        self.agents({LEAD: "s-lead", TALK: "s-talk", IDLE_TALK: "s-old", "M: Задача": "s-task"})
        for session, hours in (("s-talk", 2), ("s-old", 50)):
            path = self.transcripts / "p" / f"{session}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"type": "user", "turnOrigin": "human", "timestamp": iso(now - hours * 3600),
                                        "message": {"content": "Так"}}) + "\n", encoding="utf-8")

    def agents(self, names):
        self.agents_file.write_text(json.dumps([{"pid": 1, "kind": "background", "name": n, "sessionId": s, "id": s[:8], "status": "idle"}
                                                for n, s in names.items()]), encoding="utf-8")

    def limit(self, left, days):
        os.environ["AUTOSTART_READING"] = f"{100 - left},{time.time() + days * DAY}"
        self.addCleanup(os.environ.pop, "AUTOSTART_READING", None)

    def pushes(self):
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((self.state / "push-queue").glob("*.json"))]

    def tick(self):
        return self.run_cmd("tick")[1]


class SwitchTests(ModeEnv):
    # protects: Rule
    def test_the_owners_examples_pick_the_mode(self):
        # His words, 2026-12-29, with the lines he then agreed: 4.5 and 1.5 per cent a day.
        for left, days, mode, asks in ((10, 4, "saving", False), (3, 4, "saving", True), (10, 5, "saving", False), (5, 4, "saving", True),
                                       (8, 3, "saving", False), (3, 3, "saving", True), (50, 5, "", False), (2, 0.25, "", False)):
            with self.subTest(left=left, days=days):
                for path in list(self.state.glob("*.json")) + list((self.state / "push-queue").glob("*.json")):
                    path.unlink()
                self.limit(left, days)
                self.tick()
                self.assertEqual(mode, autostart.mode())
                self.assertEqual(asks, any("суперекономію" in p["text"] for p in self.pushes()))

    # protects: Flow
    def test_saving_starts_with_one_push_and_ends_at_the_reset(self):
        self.limit(10, 4)
        self.tick()
        self.tick()
        self.assertEqual(1, len(self.pushes()))
        self.assertTrue(self.pushes()[0]["saving"])
        end = autostart.current()["until"]
        self.assertTrue(autostart.stopped(end - 1))
        self.assertFalse(autostart.stopped(end + 1))

    # protects: Rule
    def test_what_he_switched_off_stays_off_until_the_reset(self):
        self.limit(10, 4)
        self.tick()
        self.run_cmd("start")
        self.tick()
        self.assertEqual("", autostart.mode())
        self.limit(20, 6)  # the next week: another reset
        self.tick()
        self.assertEqual("saving", autostart.mode())

    # protects: Rule
    def test_super_waits_for_his_yes_and_is_asked_once_a_day(self):
        self.limit(2, 3)
        self.tick()
        self.assertEqual("saving", autostart.mode())
        ask = self.pushes()
        self.assertEqual(1, len(ask))
        self.assertIn(f"«{TALK}»", ask[0]["detail"])
        self.assertNotIn(IDLE_TALK, ask[0]["detail"])
        self.assertIn("dev-kit-autostart super", saving_modes.note_of(LEAD, autostart.current()))
        self.run_cmd("super", "--no")
        self.assertNotIn("dev-kit-autostart super", saving_modes.note_of(LEAD, autostart.current()))
        self.tick()
        self.assertEqual(1, len(self.pushes()))
        saving_modes.do_tick(sys.stderr, time.time() + DAY + 60)
        self.assertEqual(2, len(self.pushes()))

    # protects: Flow
    def test_his_yes_keeps_the_list_with_what_he_adds_and_drops(self):
        self.limit(3, 3)
        code, out = self.run_cmd("super", "--keep", "задача", "--drop", "Меню")
        self.assertEqual((0, ["M: Задача"], "super"), (code, autostart.current()["keep"], autostart.mode()), out)
        self.assertIn(f"Закриються за кілька хвилин, після компакту: {LEAD}, {TALK}, {IDLE_TALK}", out)
        self.assertEqual(0, self.run_cmd("keep", "Меню")[0])
        self.assertEqual(["M: Задача", TALK], autostart.current()["keep"])

    # protects: Edge
    def test_a_name_that_fits_no_or_two_sessions_switches_nothing(self):
        self.limit(3, 3)
        for word in ("Нема такої", "Discuss"):
            self.assertEqual(2, self.run_cmd("super", "--keep", word)[0])
        self.assertEqual("", autostart.mode())

    # protects: Regression
    def test_a_changed_list_keeps_the_start_of_the_mode(self):
        # The Watcher tells a chat he opened since the switch by its start time: a new start would close it.
        self.limit(3, 3)
        self.run_cmd("super")
        stop = autostart.current()
        autostart.write({**stop, "since": stop["since"] - 500}, self.state)
        self.run_cmd("super", "--drop", "Меню", "--keep", LEAD)
        self.assertEqual((stop["since"] - 500, [LEAD]), (autostart.current()["since"], autostart.current()["keep"]))

    # protects: Rule
    def test_his_yes_in_pc_service_may_keep_no_other_session(self):
        rows = [{"pid": 1, "kind": k, "name": n, "sessionId": s, "id": s, "status": "idle"}
                for k, n, s in (("interactive", "pc-d2", "s-pc"), ("background", LEAD, "s-lead"))]
        self.agents_file.write_text(json.dumps(rows), encoding="utf-8")
        self.limit(3, 3)
        os.environ["CLAUDE_CODE_SESSION_ID"] = "unknown"
        self.assertEqual(2, self.run_cmd("super")[0])
        os.environ["CLAUDE_CODE_SESSION_ID"] = "s-pc"
        self.assertEqual((0, []), (self.run_cmd("super")[0], autostart.current()["keep"]))

    # protects: Rule
    def test_with_no_talk_of_his_the_chat_he_answers_in_stays(self):
        self.agents({LEAD: "s-lead", "M: Задача": "s-task"})
        self.limit(3, 3)
        self.run_cmd("super")
        self.assertEqual([LEAD], autostart.current()["keep"])

    # protects: Rule
    def test_the_full_stop_wins_over_a_mode(self):
        self.limit(3, 3)
        self.run_cmd("save")
        self.run_cmd("stop")
        self.assertEqual(("stop", None), (autostart.mode(), autostart.current()["until"]))
        self.tick()
        self.assertEqual(("stop", []), (autostart.mode(), self.pushes()))

    # protects: Edge
    def test_an_unknown_mode_is_the_full_stop(self):
        autostart.write({"since": 1, "until": None, "keep": [], "mode": "x"}, self.state)
        self.assertEqual("stop", autostart.mode())

    # protects: Rule
    def test_the_list_says_what_goes_on(self):
        self.limit(10, 4)
        out = self.run_cmd("save")[1]
        self.assertIn("РЕЖИМ ЕКОНОМІЇ", out)
        self.assertIn("[вимкнено] Ретро проєкту", out)
        self.assertIn("[лише: ті, на яких стоїть робота] Повідомлення однієї сесії іншій", out)

    # protects: Rule
    def test_the_highest_reading_of_the_last_hour_counts(self):
        # A session at rest goes on reporting the per cent of its own last call.
        import sqlite3
        store = self.tmp / "records"
        store.mkdir()
        reset = int(time.time() + 3 * DAY)
        with sqlite3.connect(store / "records.sqlite") as conn:
            conn.execute("CREATE TABLE usage_readings (ts TEXT, week_pct REAL, week_resets INTEGER)")
            now = time.time()
            conn.executemany("INSERT INTO usage_readings VALUES (?, ?, ?)", [
                (iso(now - 90), 91, reset), (iso(now - 60), 95, reset), (iso(now - 30), 90, reset), (iso(now - 7200), 99, reset),
                (iso(now - 10), 40, int(now - 5))])
        conn.close()
        with mock.patch.dict(os.environ, {"RECORDS_DIR": str(store)}):
            os.environ.pop("AUTOSTART_CLAUDE_DIR")
            self.assertEqual((5.0, float(reset)), saving_modes.read_limit())


class LockTests(ModeEnv):
    call, peer = GateTests.call, GateTests.peer

    def passes(self, prompt, name=LEAD, fire=None):
        return "decision" not in (self.call(prompt, fire=fire, name=name, session="s-x") or {})

    # protects: Rule
    def test_saving_mode_wakes_only_for_what_work_stands_on(self):
        self.limit(10, 4)
        self.run_cmd("save")
        for text in ("ГОТОВО - x", "ЗАКРИТО - x", "ПИТАННЯ - x", "ЗАСТРЯГ - x", "ВІДПОВІДЬ - x", "ВКАЗІВКА - x", "ДОРУЧЕННЯ - «x»",
                     "ДО ВІДОМА - Частина готова: x, гілка c/x", "[EVT-1] Watcher:\ngone: M: x", "[EVT-1] Watcher:\nMOVE idle: x",
                     "[EVT-1] Watcher:\nretro due: critical - x\nAct on these lines per your project-lead skill.",
                     "[EVT-1] Watcher:\nrestart requested: 1.2\ngone: M: x\nAct on these lines per your project-lead skill.",
                     "[EVT-1] Watcher:\nГОТОВО from «M: x»"):
            self.assertTrue(self.passes(self.peer(text)), text)
        for text in ("ДО ВІДОМА - x", "ЧЕКАЮ - x", "ПРОДОВЖУЮ - x", "ПРОГРЕС - x", "ПУШ - x", "[EVT-1] Watcher:\nretro due: retro - x\nAct on these lines per your project-lead skill.\nThis turn: no text",
                     "[EVT-1] Watcher:\nschedule missed: x", "[EVT-1] Watcher:\nrestart requested: 1.2", "Scheduled wake 2026-12-30: x",
                     "[SELF-PUSH] The owner"):
            self.assertFalse(self.passes(self.peer(text)), text)
        self.assertFalse(self.passes("TICK", fire="TICK"))
        self.assertTrue(self.passes(autostart.LIMIT_BACK + " Please continue"))
        self.assertFalse(self.passes('<system-reminder>\nThe session "x" ended'))
        self.assertTrue(self.passes("Так"))

    # protects: Rule
    def test_super_mode_lets_only_the_owner_and_compacts_through(self):
        self.limit(3, 3)
        self.run_cmd("super")
        for name in (TALK, LEAD):
            for text in ("ГОТОВО - x", "ЗАКРИТО - x", "ВІДПОВІДЬ - x", "ЗАСТРЯГ терміново - x", "[EVT-1] Watcher:\ngone: M: x"):
                self.assertFalse(self.passes(self.peer(text), name=name), (name, text))
            self.assertTrue(self.passes("Так", name=name))
            self.assertTrue(self.passes(self.peer("ДОРУЧЕННЯ - На прохання власника: «x»"), name=name))
            self.assertTrue(self.passes(self.peer("[EVT-1] Watcher:\nMOVE close: x"), name=name))
            self.assertFalse(self.passes(autostart.LIMIT_BACK, name=name))
        self.assertTrue(self.passes(self.peer("[EVT-1] Watcher:\nMOVE idle: x"), name=TALK))
        self.assertFalse(self.passes(self.peer("[EVT-1] Watcher:\nMOVE idle: x"), name=LEAD))

    # protects: Rule
    def test_each_session_is_told_its_part(self):
        self.limit(10, 4)
        self.run_cmd("save")
        note = str(self.call("Так", name=LEAD))
        self.assertIn("start nothing by yourself", note)
        self.assertIn("start nothing by yourself", str(self.call(self.peer("ГОТОВО - x"), name=LEAD)))
        self.assertIn("Large work", str(self.call("Так", name=TALK)))
        self.assertNotIn("Large work", str(self.call("Так", name="M: Задача")))  # it never asks him
        self.limit(3, 3)
        self.run_cmd("super")
        self.assertIn("--approved", str(self.call("Так", name=TALK)))

    # protects: Rule
    def test_letters_in_the_super_mode(self):
        self.assertIsNone(form.saving_problem("ГОТОВО - x"))
        self.limit(3, 3)
        self.run_cmd("super")
        self.assertIn("dev-kit-autostart finish", form.saving_problem("ЗАКРИТО - x"))
        self.assertIn("never written to", form.saving_problem("ПИТАННЯ терміново - x"))
        self.assertIsNone(form.saving_problem("ДОРУЧЕННЯ - На прохання власника: «x»"))

    # protects: Rule
    def test_mailbox_in_the_saving_mode_wakes_for_finished_work_and_brings_the_rest_along(self):
        self.limit(10, 4)
        self.run_cmd("save")
        folder = self.tmp / "project-state"
        now = time.time()

        def due():
            out = self.tmp / "due.txt"
            with open(out, "w", encoding="utf-8") as handle, mock.patch("sys.stdout", handle):
                sessions.mail_due(None, folder, now)
            return [json.loads(line)["ids"] for line in out.read_text(encoding="utf-8").splitlines() if line.startswith("{")]
        info = session_mailbox.new_letter(now - 60, "M: x", "s-task", LEAD, "s-lead", "ДО ВІДОМА", "ДО ВІДОМА - дрібниця")
        session_mailbox.store(folder, info)
        self.assertEqual([], due())
        done = session_mailbox.new_letter(now, "M: x", "s-task", LEAD, "s-lead", "ГОТОВО", "ГОТОВО - зроблено")
        session_mailbox.store(folder, done)
        self.assertEqual([[info["id"], done["id"]]], due())

    # protects: Rule
    def test_two_helpers_at_once_and_more_after_his_yes(self):
        path = self.tmp / "t.jsonl"
        path.write_text("", encoding="utf-8")

        def launch(n, tool="Agent"):
            out = gate.handle({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {}, "session_id": "s-lead",
                               "tool_use_id": f"toolu_{n}", "transcript_path": str(path)})
            return out is None
        self.assertEqual([True] * 7, [launch(n) for n in range(7)])  # no mode
        self.limit(10, 4)
        self.run_cmd("save")
        self.assertEqual([True] * 5 + [False, False], [launch(n) for n in range(30, 35)] + [launch(35), launch(36, "Workflow")])
        for name in (LEAD, TALK, "M: Задача", "Моя сесія"):
            self.assertIn("Up to 5 helpers at once", saving_modes.note_of(name, autostart.current()))
        self.run_cmd("helpers", "6")
        self.assertEqual([True, False], [launch(35), launch(37)])
        self.run_cmd("helpers", "3")  # his yes to a workflow of few helpers
        self.assertTrue(launch(38, "Workflow"))
        self.limit(3, 3)
        self.run_cmd("super")
        path.write_text("".join(f"<tool-use-id>toolu_{n}</tool-use-id>\n" for n in range(30, 36)), encoding="utf-8")
        self.assertEqual([True, True, False, False], [launch(10), launch(11), launch(12), launch(13, "Workflow")])
        path.write_text(json.dumps({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "toolu_10", "content": "Async agent launched successfully."}]}}) + "\n", encoding="utf-8")
        self.assertFalse(launch(14))
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"type": "user", "message": {"content": "<task-notification><tool-use-id>toolu_10</tool-use-id>"}}) + "\n")
        self.assertEqual([True, False], [launch(15), launch(16)])
        self.run_cmd("helpers", "4")
        self.assertEqual([True, True, False], [launch(17), launch(18), launch(19)])
        self.assertTrue(launch(20, "Workflow"))


class RestartTests(ModeEnv):
    # protects: Rule
    def test_his_yes_to_restart_the_leads_counts_only_in_the_saving_mode(self):
        ask = "[EVT-1] Watcher:\nrestart requested: 1.2.0\nThis turn: no text"
        self.assertEqual(1, self.run_cmd("leads")[0])
        self.limit(10, 4)
        self.run_cmd("save")
        self.assertFalse(autostart.turn_allowed("peer", LEAD, ask, autostart.current()))
        self.assertEqual(0, self.run_cmd("leads")[0])
        self.assertTrue(autostart.turn_allowed("peer", LEAD, ask, autostart.current()))
        self.run_cmd("save")  # a new end of the same mode keeps his yes
        self.assertIn("restarts", autostart.current())
        self.run_cmd("super", "--keep", LEAD)
        self.assertNotIn("restarts", autostart.current())
        self.assertEqual(1, self.run_cmd("leads")[0])


class ProofTests(ModeEnv):
    def turn(self, text, origin, name=LEAD):
        path = self.claude / "projects" / "p" / "s.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"type": "custom-title", "customTitle": name}) + "\n")
            handle.write(json.dumps({"type": "user", "turnOrigin": origin, "timestamp": iso(time.time() - 60),
                                     "message": {"content": text}}) + "\n")

    def stand(self, mode, keep=()):
        self.limit(10 if mode == "saving" else 3, 4)
        autostart.write({"since": time.time() - 3600, "until": time.time() + DAY, "keep": list(keep), "mode": mode}, self.state)

    # protects: Flow
    def test_a_turn_that_got_through_is_named_to_him_once(self):
        self.stand("saving")
        self.turn('<cross-session-message from="x" from-name="M: x">\nГОТОВО - x', "peer")
        self.turn("[EVT-1] Watcher:\ngone: M: x", "peer")
        self.turn("/dev-kit:project-lead handoff: h.md", "human")
        self.assertIn("PROOF 0 turns got through, 2 allowed, 1 compacts", self.tick())
        self.assertEqual([], self.pushes())
        self.stand("super", [TALK])
        self.turn("TICK", "scheduled")
        out = self.tick()
        self.assertIn("LEAK", out)
        leaks = [p for p in self.pushes() if p["id"].startswith("saving-leak")]
        self.assertEqual(1, len(leaks))
        self.assertIn(f"{LEAD} (таймер)", leaks[0]["text"])
        self.assertNotIn("PROOF", self.tick())

    # protects: Regression
    def test_his_word_during_the_proof_is_not_written_over(self):
        self.stand("saving")

        def scan(*_):
            saving_modes.note_off()
            return [], 0, 0, 0
        with mock.patch.object(autostart, "turns_since", scan):
            self.tick()
        self.assertTrue(saving_modes.read_json(saving_modes.MEMO, {})["off"])

    # protects: Rule
    def test_check_judges_by_the_mode(self):
        self.turn('<cross-session-message from="x" from-name="M: x">\nГОТОВО - x', "peer")
        self.stand("saving")
        self.assertEqual(0, self.run_cmd("check")[1].count("ПРОЙШЛО"))
        self.stand("super", [TALK])
        self.assertEqual(1, self.run_cmd("check")[1].count("ПРОЙШЛО"))


class FinishTests(ModeEnv):
    def setUp(self):
        super().setUp()
        self.main, self.tree = self.tmp / "main", self.tmp / "tree"
        self.main.mkdir()
        self.git(self.main, "init", "-q", "-b", "main")
        for key, value in (("user.name", "t"), ("user.email", "t@t")):
            self.git(self.main, "config", key, value)
        self.commit(self.main, "a.txt", "1")
        self.git(self.main, "worktree", "add", "-q", "-b", "c/talk", str(self.tree))
        os.environ["CLAUDE_CODE_SESSION_ID"] = "s-talk"
        before = os.getcwd()
        os.chdir(self.tree)
        self.addCleanup(os.chdir, before)
        patch = mock.patch.object(autostart, "lead_paths", return_value={LEAD: str(self.main)})
        patch.start()
        self.addCleanup(patch.stop)
        self.limit(3, 3)

    def git(self, folder, *args):
        return subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, folder, name, text):
        (folder / name).write_text(text, encoding="utf-8")
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-q", "-m", name)

    def letters(self):
        return [json.loads(p.read_text(encoding="utf-8"))["text"] for p in self.state.glob("*/mail/*/*.json")]

    def finish(self):
        return self.run_cmd("finish", "--text", "ЗАКРИТО - усе показано")

    # protects: Flow
    def test_a_talk_ends_with_no_lead(self):
        self.commit(self.tree, "b.txt", "2")
        self.assertEqual(2, self.finish()[0])  # not the super mode: the lead does it
        self.run_cmd("super")
        self.assertIn(TALK, autostart.current()["keep"])
        code, out = self.finish()
        self.assertEqual(0, code, out)
        self.assertTrue((self.main / "b.txt").exists())
        self.assertNotIn(TALK, autostart.current()["keep"])
        self.assertEqual(["s-talk"], [r["id"] for r in saving_modes.read_json(saving_modes.FINISH_FILE, [])])
        self.assertEqual(1, len(self.letters()), out)
        self.assertIn("злито в main скриптом, не запушено", self.letters()[0])

    # protects: Rule
    def test_what_cannot_be_merged_stays_for_the_lead_and_the_chat_still_closes(self):
        self.commit(self.tree, "a.txt", "2")
        self.commit(self.main, "a.txt", "3")
        self.run_cmd("super")
        code, out = self.finish()
        self.assertEqual(0, code, out)
        self.assertIn("NOT MERGED", out)
        self.assertEqual("3", (self.main / "a.txt").read_text(encoding="utf-8"))
        self.assertEqual("", self.git(self.tree, "status", "--porcelain"))
        self.assertIn("злити гілку", self.letters()[0])
        self.assertEqual(1, len(saving_modes.read_json(saving_modes.FINISH_FILE, [])))

    # protects: Edge
    def test_a_commit_on_no_branch_is_never_called_merged(self):
        self.git(self.tree, "checkout", "-q", "--detach")
        self.commit(self.tree, "c.txt", "2")
        self.run_cmd("super")
        self.assertIn("NOT MERGED", self.finish()[1])

    # protects: Edge
    def test_uncommitted_work_or_a_deleted_file_is_never_merged_away(self):
        self.run_cmd("super")
        (self.tree / "a.txt").write_text("x", encoding="utf-8")
        self.assertEqual(2, self.finish()[0])
        self.assertEqual([], saving_modes.read_json(saving_modes.FINISH_FILE, []))
        self.git(self.tree, "checkout", "--", "a.txt")
        self.git(self.tree, "rm", "-q", "a.txt")
        self.git(self.tree, "commit", "-q", "-m", "rm")
        self.assertIn("NOT MERGED", self.finish()[1])
        self.assertTrue((self.main / "a.txt").exists())


del Env, GateTests  # imported cases run in their own file

if __name__ == "__main__":
    unittest.main()
