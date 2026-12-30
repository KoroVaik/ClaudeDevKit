"""The pause of a session after an idle handoff (plugins/dev-kit/scripts/compact_pause.py, hooks/autostart-gate.py;
plans/compact-waits-for-owner.md, "Build contract"). All state is in throwaway folders."""
import importlib.util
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

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import autostart  # noqa: E402
import compact_pause  # noqa: E402

HOOK = PLUGIN / "hooks" / "autostart-gate.py"
SPEC = importlib.util.spec_from_file_location("autostart_gate_pause", HOOK)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)
SID, NEW = "aaaa1111-2222-3333-4444-555566667777", "bbbb1111-2222-3333-4444-555566667777"
NAME = "Discuss: Меню"
LOAD = "/continue-work-in-another-context load h.md"


def peer(text):
    return f'<cross-session-message from="uds:x" from-name="M: Task" from-mode="bypass">\n{text}\n</cross-session-message>'


class PauseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.state, self.claude = self.tmp / "state", self.tmp / "claude"
        self.project, self.pckit = self.state / "work-1", self.claude / "pc-kit"
        self.project.mkdir(parents=True)
        self.pckit.mkdir(parents=True)
        (self.pckit / "wake-state.json").write_text("{}", encoding="utf-8")
        env = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(self.state), "AUTOSTART_CLAUDE_DIR": str(self.claude)})
        env.start()
        self.addCleanup(env.stop)

    def marker(self, at=f"handoff-{SID}.json", **fields):
        path = self.project / at
        data = {"file": "h.md", "saved": time.time() - 60, "go": False, "paused": True, "paused_at": time.time() - 60,
                "session": SID, **fields}
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def moving(self, ago=10, **fields):
        path = self.marker(go=True, go_at=time.time() - ago - 30, woken=time.time() - ago, **fields)
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["paused"]
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def payload(self, prompt, session=SID, fire=None, name=NAME):
        path = self.tmp / "t.jsonl"
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        entry = {"type": "system", "subtype": "scheduled_task_fire", "prompt": fire, "timestamp": stamp}
        path.write_text(json.dumps(entry if fire else {"type": "assistant"}) + "\n", encoding="utf-8")
        return {"hook_event_name": "UserPromptSubmit", "prompt": prompt, "transcript_path": str(path),
                "session_id": session, "session_title": name}

    def call(self, prompt, **options):
        return gate.handle(self.payload(prompt, **options))

    def context(self, out):
        return out["hookSpecificOutput"]["additionalContext"]

    def kinds(self):
        return [row["kind"] for row in autostart.held()]

    # protects: Flow - the owner's message reaches the moved session whole, with no turn in the old chat
    def test_message_is_held_wakes_the_marker_and_reaches_the_load_prompt(self):
        text = "Привіт!\nДругий рядок: «лапки» і \"ще\"\n\n- пункт"
        for session in (SID, NEW):  # after `/clear` the hook may get the old or the new id
            with self.subTest(session):
                path = self.marker()
                self.assertEqual({"decision": "block", "reason": gate.MOVING}, self.call(text))
                data = json.loads(path.read_text(encoding="utf-8"))
                self.assertTrue(data["go"] and data["woken"] and data["paused_at"])
                self.assertNotIn("paused", data)
                self.assertLess(data["go_at"], time.time() - 29)
                context = self.context(self.call(LOAD, session=session))
                self.assertTrue(context.startswith(gate.LOAD_HEAD))
                self.assertIn("[owner] " + text, context)
                self.assertNotIn("stopped", context)
                data = json.loads(path.read_text(encoding="utf-8"))
                self.assertTrue(data["go"])
                self.assertNotIn("woken", data)
                self.assertIsNone(self.call("Так", session=session))  # the pause is over, nothing is given twice
                path.unlink()  # the Watcher ends the move
                self.assertIsNone(self.call("Так", session=session))
                self.assertEqual([], autostart.held())

    # protects: Bug (owner, 2026-12-24: «Сесія проігнорувала питання після автокомпакта») - the first text was a status line
    # with no quote, and the next one a no-change line
    def test_the_load_asks_to_quote_his_message_in_every_text_until_the_answer(self):
        self.marker()
        self.call("Як?")
        head = self.context(self.call(LOAD)).partition("[owner] Як?")[0]
        for part in ("the first text you write after the load, even if it is only a status line", "one-line quote (`> ...`",
                     "{Шукаю відповідь (N хв)}", "Every later text", "wins over a no-change line or a count line alone"):
            self.assertIn(part, head)

    # protects: Flow - run as the real hook: UTF-8 in and out
    def test_the_hook_process_keeps_cyrillic(self):
        self.marker()
        out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(self.payload("Ґанок\nїжак"), ensure_ascii=False)
                             .encode("utf-8"), capture_output=True)
        self.assertEqual(gate.MOVING, json.loads(out.stdout.decode("utf-8"))["reason"], out.stderr)
        self.assertEqual("Ґанок\nїжак", autostart.held()[0]["text"])

    # protects: Edge - a second message while the move runs is kept too and does not restart the 5 minutes
    def test_two_messages_during_one_move(self):
        path = self.marker()
        self.call("Перше")
        woken = json.loads(path.read_text(encoding="utf-8"))["woken"]
        self.assertEqual("block", self.call("Друге")["decision"])
        self.assertEqual(woken, json.loads(path.read_text(encoding="utf-8"))["woken"])
        context = self.context(self.call(LOAD, session=NEW))
        self.assertLess(context.index("Перше"), context.index("Друге"))

    # protects: Rule - a move that did not come in 5 minutes: the message is answered in the old chat
    def test_after_a_failed_move_the_message_passes_with_the_kept_ones(self):
        path = self.marker()
        self.call("Перше")
        self.moving(ago=301)
        context = self.context(self.call("Друге"))
        self.assertTrue(context.startswith(gate.HERE_HEAD))
        self.assertIn("[owner] Перше", context)
        self.assertNotIn("Друге", context)
        self.assertFalse(path.exists())

    # protects: Edge - the move failed after its load prompt: the handoff loaded again brings the messages again
    def test_a_second_load_of_the_same_handoff_gets_the_messages_again(self):
        path = self.marker()
        self.call("Перше")
        for session in (SID, NEW, NEW):
            self.assertIn("[owner] Перше", self.context(self.call(LOAD, session=session)))
        path.unlink()
        self.marker(file="other.md")
        self.assertIsNone(self.call("/continue-work-in-another-context load other.md"))
        self.assertEqual([], autostart.held())

    # protects: Edge - between `/clear` and the load prompt the chat is empty and has a new id
    def test_message_in_the_just_cleared_chat_waits_for_the_load_prompt(self):
        self.moving(name=NAME)
        call = self.payload("Друге", session=NEW)
        transcript = Path(call["transcript_path"])
        transcript.write_text('{"type":"user"}\n', encoding="utf-8")
        self.assertEqual({"decision": "block", "reason": gate.MOVING}, gate.handle(call))
        self.assertIn("[owner] Друге", self.context(self.call(LOAD, session=NEW)))
        for change in ({"session_title": "Discuss: Інше"}, {"transcript_path": str(self.tmp / "none.jsonl")}):
            self.moving(name=NAME)
            self.assertIsNone(gate.handle({**call, **change}))
        self.moving(name=NAME)
        transcript.write_text('{"type":"assistant"}\n', encoding="utf-8")  # a chat at work that only shares the name
        self.assertIsNone(gate.handle(call))

    # protects: Edge - after `/clear` the name is the only link, and a woken session may carry its title mark in it
    def test_kept_message_is_found_when_the_name_carries_a_mark(self):
        for ends in ("load", "message"):
            with self.subTest(ends):
                self.marker(name=NAME)
                self.call("Перше")
                path = self.moving(ago=301, name=NAME)
                if ends == "load":
                    path.unlink()  # the Watcher cleared the marker before the load prompt came
                call = {**self.payload(LOAD if ends == "load" else "Друге", session=NEW), "session_title": "(Z) " + NAME}
                self.assertIn("[owner] Перше", self.context(gate.handle(call)))
                self.assertFalse(path.exists())

    # protects: Edge - the owner cleared the chat himself: a later letter must not load the old handoff over the new one
    def test_marker_of_a_chat_the_session_no_longer_has_is_removed(self):
        for make in (self.marker, lambda **fields: self.moving(ago=301, **fields)):
            for name, stays in ((NAME, False), ("Discuss: Інше", True), ("", True)):
                with self.subTest(name, make=make):
                    path = make(name=name)
                    self.assertIsNone(self.call("Так", session=NEW))
                    self.assertEqual(stays, path.exists())

    # protects: Rule - a lead back after a PC restart: its move brings the new versions, so the note is no news
    def test_restart_note_does_not_wake_a_paused_lead(self):
        path = self.marker("handoff.json")
        self.assertEqual(gate.STAYS, self.call("/dev-kit:project-lead restart: dev-kit 0.1.1 -> 0.1.2")["reason"])
        self.assertEqual("paused", compact_pause.state_of(compact_pause.read(path)))
        self.assertEqual([], autostart.held())

    # protects: Rule - each kind of message, by the contract
    def test_kinds(self):
        cases = ((peer("ГОТОВО - x"), "peer", True), ("TICK", "timer", True), (peer("[EVT-1] Watcher:\ngone: M: x"), "watcher", True),
                 ("<task-notification> done", "task", True), ("resume: you are still L: X", "script", True),
                 ("I hit my usage limit while you were working, but it has reset now. Go on", "app", False),
                 ("[SELF-PUSH] The owner", None, False), (peer("[SELF-PUSH] The owner"), None, False),
                 (peer("[EVT-2] Watcher: MOVE idle: you have been idle"), None, False),
                 ("Що таке [SELF-PUSH] і [EVT-1] Watcher: MOVE idle: ?", "owner", True))
        for prompt, kind, wakes in cases:
            with self.subTest(prompt):
                path = self.marker()
                (self.state / autostart.HELD_FILE).unlink(missing_ok=True)
                self.assertEqual("block", self.call(prompt, fire="TICK")["decision"])
                self.assertEqual([kind] if kind else [], self.kinds())
                self.assertEqual("woken" if wakes else "paused", compact_pause.state_of(compact_pause.read(path)))

    # protects: Rule - with no one to do the move the message must not be locked in
    def test_off_switch_silent_or_held_watcher_let_the_message_through(self):
        state_file, old = self.pckit / "wake-state.json", time.time() - 700

        def silent():
            os.utime(state_file, (old, old))
            (self.pckit / "guard-state.json").write_text("{}", encoding="utf-8")  # the guard's own file is no sign of life

        for name, prepare in (("off", lambda: (self.state / compact_pause.OFF_FILE).write_text("", encoding="utf-8")),
                              ("hold", lambda: (self.pckit / "hold").write_text("x", encoding="utf-8")),
                              ("silent", silent), ("no pc-kit", lambda: shutil.rmtree(self.pckit, True))):
            for make in (self.marker, self.moving):
                with self.subTest(name, make=make.__name__):
                    path = make()
                    prepare()
                    self.assertIsNone(self.call("Так"))
                    self.assertFalse(path.exists())
            (self.state / compact_pause.OFF_FILE).unlink(missing_ok=True)
            (self.pckit / "hold").unlink(missing_ok=True)

    # protects: Rule - during the owner's full stop nothing starts a move, and his own message ends the pause
    def test_full_stop_wins_over_the_pause(self):
        name = "L: Job"  # not kept; a talk with the owner is
        path = self.marker()
        autostart.write({"since": 1, "until": None, "keep": []}, self.state)
        self.assertNotEqual(gate.MOVING, self.call(peer("ГОТОВО"), name=name)["reason"])
        self.assertEqual("paused", compact_pause.state_of(compact_pause.read(path)))
        self.assertNotIn("decision", self.call("Так", name=name))  # with the letters held meanwhile
        self.assertFalse(path.exists())
        path = self.marker()
        self.assertNotIn("decision", self.call(LOAD, name=name) or {})
        self.assertFalse(path.exists())

    # protects: Rule - a talk with the owner is kept in the full stop with no name in the list: his message starts its compact
    def test_full_stop_keeps_the_pause_of_a_talk(self):
        path = self.marker()
        autostart.write({"since": 1, "until": None, "keep": []}, self.state)
        self.assertEqual(gate.MOVING, self.call("Так")["reason"])
        self.assertEqual("woken", compact_pause.state_of(compact_pause.read(path)))

    # protects: Rule - a kept session is compacted during the stop too, by the owner's message only
    def test_full_stop_keeps_the_pause_of_a_kept_session(self):
        path = self.marker()
        name = "L: Job"
        autostart.write({"since": 1, "until": None, "keep": [name]}, self.state)
        ask = peer("[EVT-1] Watcher:\nMOVE idle: you have been idle 50 min")
        self.assertEqual(gate.STAYS, self.call(ask, name=name)["reason"])
        self.assertNotIn(self.call(peer("[EVT-2] Watcher:\nstale: x"), name=name)["reason"], (gate.MOVING, gate.STAYS))
        self.assertEqual("paused", compact_pause.state_of(compact_pause.read(path)))
        self.assertEqual(gate.MOVING, self.call("Так", name=name)["reason"])
        self.assertEqual("woken", compact_pause.state_of(compact_pause.read(path)))
        self.assertIn("Так", self.context(self.call(LOAD, name=name)))
        path.unlink(missing_ok=True)
        self.assertIsNone(self.call(ask, name=name), "with no pause the ask starts its turn")
        self.assertEqual("block", self.call(ask, name="L: X")["decision"])

    # protects: Flow - the lead's marker has no id in its name, and its load prompt has another form
    def test_lead_marker_is_found_by_its_session_and_ended_by_its_load_prompt(self):
        path = self.marker("handoff.json")
        self.assertIsNone(self.call("Так", session=NEW))
        self.assertTrue(path.exists())
        self.assertEqual(gate.MOVING, self.call("Глянь handoff: h.md")["reason"])  # quoted by the owner: no load prompt
        self.marker("handoff.json")
        self.assertIn("Глянь", self.context(self.call("/dev-kit:project-lead handoff: h.md")))
        self.assertFalse(path.exists())

    # protects: Rule - no marker of its own, or a plain saved one: nothing changes for the session
    def test_other_sessions_are_untouched(self):
        path = self.marker(paused=False)
        self.marker(f"handoff-{NEW}.json", session=NEW)
        (self.project / "handoff-bad.json").write_text("{nope", encoding="utf-8")
        before = path.read_bytes()
        self.assertIsNone(self.call("Так"))
        self.assertIsNone(self.call(LOAD))
        self.assertEqual(before, path.read_bytes())
        self.assertEqual([], autostart.held())

    # protects: Edge - a phone photo with no words: the hook's prompt is empty
    def test_uploaded_files_are_named_once(self):
        folder = self.claude / "uploads" / SID
        folder.mkdir(parents=True)
        for name in ("old.jpg", "one.jpg"):
            (folder / name).write_bytes(b"x")
        self.marker(paused_at=time.time() + 100)  # both files are older than this pause
        self.call("")
        self.assertIn("no file reached", autostart.held()[0]["text"])
        (self.state / autostart.HELD_FILE).unlink()
        self.marker()
        self.call(peer("ГОТОВО"))
        self.call("")
        self.call("ще текст")
        texts = [row["text"] for row in autostart.held()]
        self.assertNotIn("Attached", texts[0])
        self.assertEqual([f"Attached file: {folder / 'old.jpg'}", f"Attached file: {folder / 'one.jpg'}"], sorted(texts[1].splitlines()))
        self.assertEqual("ще текст", texts[2])

    def picture(self, name="1.png", content=b"png"):
        path = self.claude / "temp" / "15dc3e485b3e62a4" / SID / "images" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def files(self, text):
        return [line.removeprefix(compact_pause.FILE_LINE) for line in text.splitlines() if line.startswith(compact_pause.FILE_LINE)]

    # protects: Bug (owner, 2026-12-28: a screenshot sent from the PC did not reach the chat after the compact)
    def test_pc_picture_is_copied_and_named_once(self):
        picture = self.picture()
        self.marker(paused_at=time.time() + 100)  # the picture is older than this pause
        self.call("Глянь")
        self.assertEqual("Глянь", autostart.held()[0]["text"])
        self.assertFalse((self.claude / "uploads").exists())
        (self.state / autostart.HELD_FILE).unlink()
        self.marker()
        self.call("Глянь")
        self.call("ще текст")
        first, second = (row["text"] for row in autostart.held())
        self.assertTrue(first.startswith("Глянь\n"))
        [copy] = self.files(first)
        self.assertEqual("ще текст", second)
        self.assertEqual(self.claude / "uploads" / SID, Path(copy).parent)
        picture.unlink()  # the Temp folder gets cleaned
        self.assertEqual(b"png", Path(copy).read_bytes())
        self.assertEqual([copy], self.files(self.context(self.call(LOAD, session=NEW))))

    # protects: Edge - the app writes the picture at the moment the hook runs, so it may come after the message was held
    def test_picture_that_comes_after_the_hold_reaches_every_load(self):
        self.marker()
        self.call("")
        self.assertEqual(compact_pause.EMPTY, autostart.held()[0]["text"])
        self.picture()
        for _load in range(2):  # the second one comes after a failed move
            context = self.context(self.call(LOAD, session=NEW))
            self.assertEqual(1, context.count("pc-"))
            self.assertNotIn(compact_pause.EMPTY, context)

    # protects: Edge - a full disk or a locked folder: the message still names the picture, by its own path and once
    def test_failed_copy_names_the_picture_itself(self):
        picture = self.picture()
        self.marker()
        with mock.patch.object(compact_pause.shutil, "copy2", side_effect=OSError):
            self.call("Глянь")
        self.call("ще текст")
        self.assertEqual([f"Глянь\nAttached file: {picture}", "ще текст"], [row["text"] for row in autostart.held()])

    # protects: Edge - a message is neither lost nor given twice when the wake fails or the pause ends meanwhile
    def test_failed_wake_lets_the_message_through(self):
        path = self.marker()
        with mock.patch.object(compact_pause, "write", side_effect=OSError):
            self.assertIsNone(self.call("Так"))
        self.assertEqual([], autostart.held())
        self.assertFalse(path.exists())
        self.marker()

        def ended(*_args):
            autostart.take_held(SID, NAME)  # the load prompt took the text between the hold and the wake
            return False
        with mock.patch.object(compact_pause, "wake", side_effect=ended):
            self.assertEqual("block", self.call("Так")["decision"])

    # protects: Edge - the host cuts a context over about 10,000 characters to a preview
    def test_long_texts_are_kept_whole_with_a_note_first(self):
        self.marker()
        self.call("я" * 20000)
        context = self.context(self.call(LOAD, session=NEW))
        self.assertTrue(context.startswith(gate.CUT_NOTE))
        self.assertIn("я" * 20000, context)

    # protects: Rule - the hook runs at every prompt of every session
    def test_no_marker_is_fast(self):
        for number in range(30):
            folder = self.state / f"p{number}"
            folder.mkdir()
            (folder / "handoff.json").write_text(json.dumps({"file": "h.md", "go": False}), encoding="utf-8")
        call = self.payload("Так")
        start = time.perf_counter()
        self.assertIsNone(gate.handle(call))
        self.assertLess(time.perf_counter() - start, 1)


if __name__ == "__main__":
    unittest.main()
