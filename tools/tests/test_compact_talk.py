"""The custom compact of a session the owner talks with (plugins/dev-kit/scripts/compact_talk.py, hooks/compact-notice.py, the
`handoff ready|stopping|unstop|carry` steps of sessions.py). All state is in throwaway folders."""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import autostart  # noqa: E402
import compact_pause  # noqa: E402
import compact_talk  # noqa: E402
import sessions  # noqa: E402


def hook(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_talk", PLUGIN / "hooks" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


notice, gate = hook("compact-notice"), hook("autostart-gate")
SID, NAME = "cccc1111-2222-3333-4444-555566667777", "Discuss: Меню"
SOON, LATER = compact_talk.SOON[0], compact_talk.LATER[0]
FILL = "[EVT-1218100000-a1b2] Watcher:\nFILL self: your context passed a third of its window (34% of 1M). ... handoff save --session x --file <its file name> --go."
NOW = 1_798_660_000.0


def stamp(at):
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at))


def owner(at, text, as_list=True):
    return {"type": "user", "timestamp": stamp(at), "origin": {"kind": "human"},
            "message": {"content": [{"type": "text", "text": text}] if as_list else text}}


def queued(at, prompt):
    return {"type": "attachment", "timestamp": stamp(at), "attachment": {
        "type": "queued_command", "commandMode": "prompt", "origin": {"kind": "human"}, "prompt": prompt}}


def reply(at, text):
    return {"type": "assistant", "timestamp": stamp(at), "message": {"content": [{"type": "text", "text": text}]}}


def tool(at, command="x"):
    return {"type": "assistant", "timestamp": stamp(at), "message": {"content": [
        {"type": "tool_use", "name": "Bash", "input": {"command": command}}]}}


def result(at):
    return {"type": "user", "timestamp": stamp(at), "message": {"content": [{"type": "tool_result", "content": "ok"}]}}


def back(at):
    return {"type": "user", "isMeta": True, "timestamp": stamp(at), "message": {"content": "Stop hook feedback:\nx"}}


def newest_first(*rows):
    return list(reversed(rows))


class SaidTests(unittest.TestCase):
    # protects: Bug
    def test_a_message_as_a_list_in_mid_turn_or_only_a_picture_is_the_owners(self):
        # 89 of 111 mid-turn messages of 2026-12-16 to 30 were stored as a list and not seen.
        for prompt in ("так", [{"type": "text", "text": "так"}], [{"type": "image", "source": {}}, {"type": "text", "text": "так"}],
                       [{"type": "image", "source": {}}]):
            with self.subTest(prompt):
                rows = newest_first(owner(NOW - 900, "старе"), reply(NOW - 890, "було"), tool(NOW - 20), queued(NOW - 10, prompt))
                self.assertEqual("unanswered", compact_talk.wait(rows, NOW)[1])
        self.assertIn("[a picture", compact_talk.said([queued(NOW, [{"type": "image"}])])[0][2])

    # protects: Rule
    def test_the_move_waits_for_the_answer_and_its_reading_time(self):
        ask = owner(NOW - 100, "питання")
        long = "слово " * 150
        for rows, why in (
                ([], ""),
                ([ask], "unanswered"),
                ([ask, reply(NOW - 50, "Дивлюсь."), tool(NOW - 49), result(NOW - 40)], "unanswered"),
                ([ask, reply(NOW - 15, "коротко")], "reading"),
                ([ask, reply(NOW - 25, "коротко")], ""),
                ([ask, reply(NOW - 25, long)], "reading"),
                ([ask, reply(NOW - 45, long), back(NOW - 44), reply(NOW - 5, SOON)], "reading"),
                ([ask, reply(NOW - 61, long * 9)], ""),
                ([ask, reply(NOW - 80, "відповідь"), reply(NOW - 2, "$\\color{5F6875}{\\small\\textsf{Без змін:}}$\n\n" + SOON)], ""),
                ([owner(NOW - 1900, "давнє")], "")):
            with self.subTest(rows=len(rows), why=why):
                self.assertEqual(why, compact_talk.wait(newest_first(*rows), NOW)[1])

    # protects: Rule
    def test_what_was_said_after_the_go_is_carried_answered_apart_from_open(self):
        rows = [owner(NOW - 500, "до"), reply(NOW - 490, "старе"), reply(NOW - 100, SOON), queued(NOW - 90, [{"type": "text", "text": "перше"}]),
                reply(NOW - 80, "відповідь\n\n" + SOON), owner(NOW - 20, "друге")]
        text = compact_talk.carry(newest_first(*rows), NOW - 110)
        done, waiting = text.split("=== OWNER MESSAGES SENT AFTER")
        self.assertIn("перше\n--- reply he got ---\nвідповідь", done)
        self.assertIn("друге", waiting)
        self.assertNotIn("старе", text)
        self.assertNotIn(SOON, text)
        self.assertEqual("", compact_talk.carry(newest_first(*rows[:3]), NOW - 110), "nothing said after the go")
        cut = rows[:5] + [result(NOW - 70)]
        self.assertIn("OWNER MESSAGES SENT AFTER", compact_talk.carry(newest_first(*rows[:5]), NOW - 110, cut=True), "the stop may have cut it")
        letter = {"type": "user", "timestamp": stamp(NOW - 70), "origin": {"kind": "peer"}, "message": {"content": "лист"}}
        self.assertNotIn("OWNER MESSAGES SENT AFTER", compact_talk.carry(newest_first(*cut[:5], letter), NOW - 110, cut=True))

    # protects: Bug
    def test_a_turn_he_stopped_is_no_message_and_holds_no_move(self):
        stopped = {"type": "user", "timestamp": stamp(NOW - 5), "message": {"content": [
            {"type": "text", "text": "[Request interrupted by user]"}]}}
        rows = newest_first(owner(NOW - 60, "питання"), tool(NOW - 50), stopped)
        self.assertEqual((0, ""), compact_talk.wait(rows, NOW))
        self.assertNotIn("interrupted", compact_talk.carry(rows, NOW - 100))


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.state, self.claude = self.tmp / "state", self.tmp / "claude"
        self.project = self.state / "work-1"
        self.project.mkdir(parents=True)
        (self.claude / "pc-kit").mkdir(parents=True)
        (self.claude / "pc-kit" / "wake-state.json").write_text("{}", encoding="utf-8")
        env = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.state), "AUTOSTART_CLAUDE_DIR": str(self.claude)})
        env.start()
        self.addCleanup(env.stop)
        self.transcript = self.tmp / f"{SID}.jsonl"
        self.rows()

    def rows(self, *rows):
        self.transcript.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")

    def go(self, name=f"handoff-{SID}.json", **fields):
        path = self.project / name
        path.write_text(json.dumps({"file": "h.md", "saved": time.time(), "go": True, "go_at": time.time(), "session": SID, **fields}),
                        encoding="utf-8")
        return path

    def stop(self, text):
        return notice.handle({"hook_event_name": "Stop", "session_id": SID, "transcript_path": str(self.transcript),
                              "last_assistant_message": text})

    def prompt(self, text, module=notice):
        return module.handle({"hook_event_name": "UserPromptSubmit", "session_id": SID, "session_title": NAME,
                              "transcript_path": str(self.transcript), "prompt": text})

    # protects: Rule
    def test_a_reply_before_the_compact_ends_with_the_notice(self):
        self.assertIsNone(self.stop("Відповідь."), "no compact ahead")
        self.go()
        lead = self.go("handoff.json")
        (self.project / f"handoff-{SID}.json").unlink()
        self.assertIsNone(self.stop("Відповідь."), "a Lead has its own warning line")
        lead.unlink()
        self.go()
        count = "$\\color{D9A05B}{\\bullet}$ **Чекаю на тебе (2):** макет"
        grey = "$\\color{5F6875}{\\small\\textsf{Готово: пошук}}$"
        for text, good in (("Відповідь.", False), (f"{SOON}\n\n{count}", False), (f"{count}\n\n{SOON}\n\n{grey}", False),
                           (LATER, False), (f"{count}\n\n{grey}\n\n{SOON}", True), (f"Done.\n\n{compact_talk.SOON[1]}", True), ("", True)):
            with self.subTest(text):
                out = self.stop(text)
                self.assertEqual(good, out is None)
                if out:
                    self.assertIn(SOON, out["reason"])
        his = json.dumps(self.prompt("а що далі?"), ensure_ascii=False)
        self.assertIn(SOON, his)
        self.assertIn("do not write the handoff again", his)
        letter = json.dumps(self.prompt("<cross-session-message from=\"x\">ГОТОВО</cross-session-message>"), ensure_ascii=False)
        self.assertIn("to the saved handoff file", letter)
        self.assertNotIn("do not write the handoff again", letter)

    # protects: Rule
    def test_the_notice_stands_under_the_count_line(self):
        import unchanged_line
        for line in compact_talk.SOON + compact_talk.LATER + compact_talk.sized(compact_talk.SOON, 345) + compact_talk.sized(compact_talk.LATER, 345):
            self.assertTrue(unchanged_line.is_pause("текст\n\n" + line))
            self.assertTrue(unchanged_line.question_count.is_paused("текст\n\n" + line))
            text = f"$\\color{{D9A05B}}{{\\bullet}}$ **Меню:** є два види. Беремо перший?\n\n{line}"
            self.assertEqual(1, unchanged_line.question_count.count_line(text).n)
            self.assertEqual(["є два види. Беремо перший?"], unchanged_line.question_count.shown(text)[0])

    # protects: Rule
    def test_from_the_fill_line_until_the_save_the_notice_says_after_this_work(self):
        fill = {"type": "user", "timestamp": stamp(NOW), "message": {"content": FILL}}
        self.assertIn(LATER, json.dumps(self.prompt(FILL), ensure_ascii=False))
        self.rows(fill, tool(NOW + 1))
        self.assertIsNotNone(self.stop("Помічник ще працює."))
        self.assertIsNone(self.stop("Помічник ще працює.\n\n" + LATER))
        self.rows(fill, tool(NOW + 1, "dev-kit-sessions handoff refuse --reason x"))
        self.assertIsNone(self.stop("Відповідь."), "refused: no compact ahead")
        self.rows({**fill, "message": {"content": FILL.replace("--go.", "(no --go).")}})
        self.assertIsNone(self.stop("Відповідь."), "a Lead's line: it has its own warning")
        self.rows(reply(NOW, FILL), result(NOW))
        self.assertIsNone(self.stop("Відповідь."), "a quote of the line is no ask")

    # protects: Rule
    def test_the_notice_names_the_size_of_the_context_now(self):
        def used(tokens):
            row = reply(NOW, "x")
            row["message"].update(role="assistant", model="claude-opus-5-6", usage={
                "input_tokens": 400, "cache_creation_input_tokens": 5000, "cache_read_input_tokens": tokens - 5400, "output_tokens": 9000})
            return row
        path = self.go()
        self.rows(used(344_700))
        line, english = compact_talk.sized(compact_talk.SOON, 345)
        self.assertEqual("**Кастомний компакт:** за хвилину, зайнято 345 тис. токенів", line)
        self.assertEqual("**Custom compact:** in a minute, 345k tokens in use", english)
        self.assertIn(line, json.dumps(self.prompt("а що далі?"), ensure_ascii=False))
        for text, good in ((line, True), (english, True), (line.replace("345", "330"), True), (line.replace("345", "200"), False),
                           (SOON, False), (compact_talk.sized(compact_talk.LATER, 345)[0], False), (line + " і ще", False)):
            with self.subTest(text):
                out = self.stop("Відповідь.\n\n" + text)
                self.assertEqual(good, out is None)
                if out:
                    self.assertIn(line, out["reason"])
        path.unlink()
        self.rows(used(340_000), {"type": "user", "timestamp": stamp(NOW), "message": {"content": FILL}}, used(352_000))
        later = "**Кастомний компакт:** після цієї роботи, зайнято 352 тис. токенів"
        self.assertIn(later, self.stop("Помічник ще працює.")["reason"])
        self.assertIsNone(self.stop("Помічник ще працює.\n\n" + later))

    END = "$\\color{D9A05B}{\\bullet}$ **Кінець розмови:** усе готово. Це все, що хотів обговорити?"
    COUNT = "$\\color{D9A05B}{\\bullet}$ **Чекаю на тебе (%d):** кінець розмови"
    HANDED = "**Done:** x.\n\n$\\color{5F6875}{\\small\\textsf{Done: Lead merges, closes (by 14:05)}}$"

    # protects: Rule
    def test_a_talk_that_waits_only_for_its_end_is_at_its_end(self):
        # Owner, 2026-12-31: «Компактить немає сенсу вже дефакто завершену розмову».
        def peer(at, text):
            return {"type": "user", "timestamp": stamp(at), "origin": {"kind": "peer", "body": text}, "message": {"content": text}}
        ask, end = owner(NOW - 100, "роби"), reply(NOW - 90, "**Готово:** злито.\n\n" + self.END)
        check = self.END.replace("Це все, що хотів обговорити?", "Закриваємо?")
        for state, rows in (
                ("asked", [ask, end]), ("asked", [ask, reply(NOW - 90, check)]),
                ("asked", [ask, reply(NOW - 90, "**Питання:**\n\n1. Це все, що хотів обговорити?\n\n**Чекаю на тебе (1):** кінець розмови - так чи ні?")]),
                ("asked", [ask, end, peer(NOW - 80, "ДО ВІДОМА - x"), reply(NOW - 70, self.COUNT % 1), reply(NOW - 60, "No response requested.")]),
                ("asked", [ask, reply(NOW - 90, self.END + "\n\n" + SOON)]),
                ("closed", [ask, end, owner(NOW - 50, "Так."), reply(NOW - 40, "**Обговорення закрито:** решту вливає Lead")]),
                ("closed", [ask, reply(NOW - 90, self.HANDED)]),
                ("closed", [ask, reply(NOW - 90, self.HANDED), peer(NOW - 80, "ВКАЗІВКА - Не зливаю: брудна копія")]),
                ("closed", [ask, reply(NOW - 90, self.HANDED), peer(NOW - 80, "ВКАЗІВКА - Не зливаю: брудна копія"),
                            reply(NOW - 70, "**Не злито:** брудна копія")]),
                ("", [ask, reply(NOW - 90, "Працюю далі."), reply(NOW - 70, "**Не злито:** брудна копія")]),
                ("", [ask, reply(NOW - 90, self.HANDED), peer(NOW - 80, "ВКАЗІВКА - частина 3")]),
                ("", [ask, end, owner(NOW - 50, "Зроби ще одне")]), ("", [ask, end, queued(NOW - 50, "ще одне")]),
                ("", [ask, end, owner(NOW - 50, "Зроби ще одне"), reply(NOW - 40, self.COUNT % 1)]),
                ("", [ask, reply(NOW - 90, self.END + "\n\n" + self.COUNT % 2)]),
                ("", [ask, reply(NOW - 90, "$\\color{D9A05B}{\\bullet}$ **1. Меню:** два види. Перший?\n\n" + self.END.replace("**Кін", "**2. Кін"))]),
                ("", [ask, reply(NOW - 90, "Відповідь.")]), ("", [])):
            with self.subTest(state=state, rows=[row["type"] for row in rows], last=str(rows[-1:])[-90:]):
                self.assertEqual(state, compact_talk.ended(newest_first(*rows)))

    # protects: Rule
    def test_a_go_given_before_the_end_of_the_talk_is_dropped_and_the_limit_counts_anew(self):
        path = self.go()
        marks = self.project / sessions.DELIVERED
        marks.write_text(json.dumps({SID: {"fill": "fill:346000", "gone": "x"}}), encoding="utf-8")
        at = time.time()
        self.rows(owner(at - 900, "так"), reply(at - 800, self.END))
        self.assertIsNone(self.stop(self.END), "the question of the end needs no notice")
        self.rows(owner(at - 900, "скомпактся"), reply(at - 800, self.END))
        self.assertEqual("ready", self.step("ready"), "the owner's own compact is not dropped")
        self.assertEqual("wait 0 ended", self.step("stopping", by_watcher=True))
        self.assertFalse(path.exists())
        self.assertEqual({SID: {"gone": "x"}}, json.loads(marks.read_text(encoding="utf-8")))
        self.go()
        self.rows(owner(at - 900, "так"), reply(at - 800, self.END), owner(at - 700, "ще"), reply(at - 600, "Зроблено."))
        self.assertEqual("ready", self.step("stopping", by_watcher=True), "new work: the move goes on")

    # protects: Rule
    def test_a_leads_warning_names_the_size_and_is_no_running_work(self):
        import unchanged_line
        count = unchanged_line.question_count
        for size in (345, 1000, None):
            for line in compact_talk.lead_lines(size):
                with self.subTest(line):
                    inner = count.GREY_RE.match(line).group(1)
                    self.assertLessEqual(len(inner), 36)
                    self.assertIsNone(count.RUNS_RE.match(inner))
                    self.assertTrue(count.is_service(line))
        self.assertIn("{Компакт: 345 тис. токенів (30 с)}", compact_talk.lead_lines(345)[0])
        self.rows({"type": "assistant", "message": {"usage": {"input_tokens": 344_700}}})
        out = io.StringIO()
        with mock.patch.object(sessions, "find_transcript", return_value=self.transcript), contextlib.redirect_stdout(out), \
                mock.patch.object(sys, "argv", ["sessions.py", "handoff", "line"]):
            self.assertEqual(0, sessions.main())
        self.assertEqual("\n".join(compact_talk.lead_lines(345)), out.getvalue().strip())

    # protects: Bug
    def test_the_notice_is_asked_twice_at_most_and_not_with_no_watcher(self):
        self.go()
        mark = {"type": "user", "isMeta": True, "message": {"content": "Stop hook feedback:\n" + notice.MARK}}
        self.rows(owner(NOW, "так"), mark)
        self.assertIsNotNone(self.stop("Відповідь."))
        self.rows(owner(NOW, "так"), mark, mark)
        self.assertIsNone(self.stop("Відповідь."))
        self.rows(mark, mark, owner(NOW, "так"))
        self.assertIsNotNone(self.stop("Відповідь."), "a new message starts the count anew")
        (self.claude / "pc-kit" / "hold").write_text("", encoding="utf-8")
        self.assertIsNone(self.stop("Відповідь."), "the Watcher moves nothing now")

    def step(self, action, by_watcher=False):
        """One Watcher step through sessions.py; its output."""
        args = argparse.Namespace(handoff_action=action, id=SID, name=NAME, force=False, by_watcher=by_watcher)
        out = io.StringIO()
        target = self.project / f"handoff-{SID}.json"
        with mock.patch.object(sessions, "find_transcript", return_value=self.transcript), contextlib.redirect_stdout(out):
            self.assertEqual(0, sessions.cmd_move_step(args, target, compact_pause.read(target)))
        return out.getvalue().strip()

    # protects: Bug
    def test_a_go_that_moved_nothing_for_half_an_hour_asks_no_notice(self):
        self.go(go_at=time.time() - 1900)
        self.assertIsNone(self.stop("Відповідь."))

    # protects: Edge
    def test_a_long_carry_over_goes_through_a_file(self):
        self.go()
        text = compact_talk.carry(newest_first(owner(NOW, "лог " * 9000)), NOW - 1)
        words = sessions.long_carry(self.project / f"handoff-{SID}.json", SID, text)
        self.assertLess(len(words), 1000)
        self.assertEqual(text, (self.project / f"carry-{SID}.md").read_text(encoding="utf-8"))

    # protects: Bug
    def test_a_message_between_the_stop_and_the_load_reaches_the_new_chat(self):
        path = self.go()
        before = compact_pause.read(path)
        at = time.time()
        self.rows(owner(at - 9, "так"))
        self.assertRegex(self.step("stopping"), r"^wait \d+ unanswered$")
        self.assertEqual(before, compact_pause.read(path))
        self.rows(owner(at - 90, "так"), reply(at - 80, "Добре."))
        self.assertEqual("ready", self.step("stopping"))
        self.assertEqual("ready", self.step("ready"))
        self.assertIsNone(self.stop("Відповідь."), "a turn is not sent back once the move began")
        self.assertEqual("unstopped", self.step("unstop"))
        self.assertEqual(before, compact_pause.read(path), "the hold leaves no trace")
        self.step("stopping")
        out = self.prompt("ще одне", gate)
        self.assertEqual("block", out["decision"])
        self.assertEqual("held", self.step("unstop"), "a held message goes with the move")
        self.assertEqual(["ще одне"], [row["text"] for row in autostart.held()])
        load = json.dumps(self.prompt("/continue-work-in-another-context load h.md", gate), ensure_ascii=False)
        self.assertIn("ще одне", load)


if __name__ == "__main__":
    unittest.main()
