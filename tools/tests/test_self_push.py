import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import self_push  # noqa: E402

SPEC = importlib.util.spec_from_file_location("self_push_hook", PLUGIN / "hooks" / "self-push.py")
hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook)


WAITS = "**Чекаю на тебе (1):** відповідай словами."  # a question is open; it names none


class SelfPushTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.folder = self.dir / "self-push"
        self.started = []
        night = unittest.mock.patch.dict(os.environ, {"DEV_KIT_NIGHT_HOURS": "0-0"})  # no night in these tests
        night.start()
        self.addCleanup(night.stop)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def transcript(self, title):
        path = self.dir / "t.jsonl"
        path.write_text(json.dumps({"type": "custom-title", "customTitle": title}) + "\n", encoding="utf-8")
        return str(path)

    def call(self, event, title="Discuss: Меню", prompt="так", session="abc-1", reply=WAITS, tasks=()):
        payload = {"hook_event_name": event, "session_id": session, "transcript_path": self.transcript(title),
                   "prompt": prompt, "last_assistant_message": reply, "background_tasks": list(tasks)}
        return hook.handle(payload, self.folder, lambda folder, sid: self.started.append(sid))

    def test_stop_in_discussion_arms_and_starts_one_waiter(self):
        # Flow: a Discuss reply arms the wait with no tool call of the model; one waiter per session.
        self.assertEqual(self.call("Stop"), "armed+waiter")
        self.assertEqual(self_push.load(self.folder, "abc-1")["name"], "Discuss: Меню")
        self_push.set_waiter(self.folder, "abc-1", self_push.os.getpid())  # a live waiter
        self.assertEqual(self.call("Stop"), "armed")
        self.assertEqual(self.started, ["abc-1"])

    # protects: Rule - no push says a talk waits while its own work goes on; its next reply without that line arms the wait
    def test_a_talk_that_works_on_does_not_wait(self):
        works = "**Зроби:** нова гра - телефон\n**Працюю далі, коли зможеш (1):** нова гра - підтвердження \"+\""
        self.assertEqual(self.call("Stop", reply="**Чекаю на тебе (1):** колір - так чи ні?"), "armed+waiter")
        self.assertEqual(self.call("Stop", reply=works), "armed")
        record = self_push.load(self.folder, "abc-1")
        self.assertIsNone(record["since"])
        self.assertEqual(record["question"], "нова гра - телефон")
        helper = {"type": "subagent", "status": "running", "description": "Build the menu"}
        self.assertEqual(self.call("Stop", reply="**Помічник:** coder · opus - меню (~5 хв)", tasks=[helper]), "armed")
        self.assertIsNone(self_push.load(self.folder, "abc-1")["since"])  # Edge: one of its helpers still works
        self.assertEqual(self.call("Stop"), "armed+waiter")  # Edge: its work ended and it said nothing
        self.assertIsNotNone(self_push.load(self.folder, "abc-1")["since"])

    # protects: Bug - a talk that said nothing waits, with its helper at work, pushed «відповідь (5 год)»
    def test_a_talk_that_counts_nothing_while_its_helper_works_does_not_wait(self):
        nothing = r"$\color{5F6875}{\small\textsf{Чекаю на тебе (0): нічого}}$"
        helper = {"type": "subagent", "status": "running", "description": "Draw the page"}
        self.assertEqual(self.call("Stop", reply=nothing, tasks=[helper]), "armed")
        self.assertIsNone(self_push.load(self.folder, "abc-1")["since"])
        self.assertEqual(self.call("Stop", reply=nothing), "armed+waiter")  # a postponed question keeps its pushes

    # protects: Rule - the same in the dot and grey lines; the push names the question without the marks
    def test_a_talk_with_a_grey_work_line_does_not_wait(self):
        ask = r"$\color{D9A05B}{\bullet}$ **1. Виріши:** лишити **синій**? (для меню)" + "\n(раджу так, бо видно)"
        works = "\n\n" + r"$\color{5F6875}{\small\textsf{Помічник: coder, opus - меню (5 хв)}}$"
        self.assertEqual(self.call("Stop", reply=ask + works), "armed")
        record = self_push.load(self.folder, "abc-1")
        self.assertIsNone(record["since"])
        self.assertEqual(record["question"], "лишити синій?")
        self.assertEqual(self.call("Stop", reply=ask), "armed+waiter")
        # Rule: a question with a story goes into the push as its topic and question; a running line has no label
        ask = r"$\color{D9A05B}{\bullet}$ **1!. Старі гілки:** 12 гілок уже в main. Видалити їх?"
        works = "\n\n" + r"$\color{5F6875}{\small\textsf{Звірка питання (1 хв)}}$"
        self.assertEqual(self.call("Stop", reply=ask + works), "armed")
        self.assertEqual(self_push.load(self.folder, "abc-1")["question"], "Старі гілки: Видалити їх?")

    def test_a_waiting_process_does_not_keep_the_folder_it_was_started_in(self):
        # Bug: 2026-12-25, a waiter outlived its stopped session in the session's folder; Windows refused to rename it.
        here, folder = os.getcwd(), self.dir / "talk"
        folder.mkdir()
        self.addCleanup(os.chdir, here)
        os.chdir(folder)
        ready = self.dir / "ready"
        waiter = self_push.detached([sys.executable, "-I", "-c", "import pathlib, sys, time; "
                                     "pathlib.Path(sys.argv[1]).touch(); time.sleep(60)", str(ready)])
        self.addCleanup(waiter.wait)
        self.addCleanup(waiter.kill)
        os.chdir(here)
        until = time.monotonic() + 30
        while not ready.exists() and time.monotonic() < until:  # before it runs it holds no folder
            time.sleep(0.05)
        self.assertTrue(ready.exists())
        folder.rename(self.dir / "renamed")
        self.assertIsNone(waiter.poll())

    def test_a_title_mark_does_not_hide_a_talk(self):
        # Bug: a session brought back carries its app title's mark in the transcript.
        self.assertEqual(self.call("Stop", title="(Z) Discuss: Меню"), "armed+waiter")
        self.assertEqual(self_push.load(self.folder, "abc-1")["name"], "Discuss: Меню")

    def test_the_wake_names_the_session_as_it_is_called_now(self):
        # Bug: a talk brought back is called «(1) Discuss: Меню»; a message to the bare name does not reach it.
        def called(stdout):
            with unittest.mock.patch.object(self_push.subprocess, "run", return_value=unittest.mock.Mock(
                    stdout=stdout.encode("utf-8"))):
                return self_push.called_now("Discuss: Меню", "claude")
        marked, bare = {"name": "(1) Discuss: Меню", "pid": 1}, {"name": "Discuss: Меню", "pid": 2}
        self.assertEqual(called(json.dumps([marked])), "(1) Discuss: Меню")
        self.assertEqual(called(json.dumps([marked, bare])), "Discuss: Меню")
        self.assertEqual(called("no list"), "Discuss: Меню")

    def test_other_sessions_are_not_armed(self):
        # Rule: only discussion sessions push the owner.
        for title in ("L: Proj", "M: Task", ""):
            self.assertEqual(self.call("Stop", title=title), "skip", title)
        self.assertIsNone(self_push.load(self.folder, "abc-1"))

    def test_owner_message_cancels_but_peer_and_wake_do_not(self):
        # Rule: only the owner's message cancels; the wake and a Lead message are not his.
        self.call("Stop")
        for prompt in (self_push.wake_text("Discuss: Меню"), "Another Claude session sent a message:\nВКАЗІВКА"):
            self.assertEqual(self.call("UserPromptSubmit", prompt=prompt), "skip")
        self.assertEqual(self.call("UserPromptSubmit"), "cleared")
        self.assertIsNone(self_push.load(self.folder, "abc-1")["since"])

    # protects: Bug
    # Broke: `mark` set the mark, then died with a UnicodeEncodeError printing a Cyrillic session name to a pipe
    def test_mark_prints_a_cyrillic_name_where_the_output_is_not_utf8(self):
        done = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "self_push.py"), "mark", "--name", "Discuss: Меню",
                               "--critical", "on", "--folder", str(self.folder)], capture_output=True,
                              env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        self.assertIn("marked critical: Discuss: Меню", done.stdout.decode("utf-8"))

    def test_quiet_talk_pushes_at_5_hours_not_40_minutes(self):
        # Rule: a quiet talk sends no 40-minute push; its first one comes 5 hours after.
        self.call("Stop")
        since = self_push.load(self.folder, "abc-1")["since"]
        record = self_push.load(self.folder, "abc-1")
        self.assertEqual(self_push.next_push(record, since + 41 * 60)[0], "wait")
        self.assertEqual(self_push.next_push(record, since + 5 * 3600 + 30)[:2], ("due", 1))

    def test_critical_talk_pushes_at_40_minutes_with_who_waits(self):
        # Rule: a critical talk pushes after 40 minutes, naming who stands until its result.
        self.call("Stop")
        self.assertEqual(self_push.main(["mark", "--name", "Discuss: Меню", "--critical", "on", "--by", "L: Job",
                                         "--folder", str(self.folder)]), 0)
        record = self_push.load(self.folder, "abc-1")
        now = record["since"] + 41 * 60
        self.assertEqual(self_push.next_push(record, now)[:2], ("due", 1))
        self.assertEqual(self_push.push_body(record, 1, now), "Чекаю на тебе: на мене чекає L: Job (41 хв)")

    def test_push_turn_does_not_rearm_and_owner_message_keeps_the_mark(self):
        # Bug: the push turn's own Stop must not restart the wait; the owner's message clears it but not the mark.
        self.call("Stop")
        self_push.main(["mark", "--session", "abc-1", "--critical", "on", "--folder", str(self.folder)])
        since = self_push.load(self.folder, "abc-1")["since"]
        self_push.update(self.folder, "abc-1", sent=1)
        self.call("Stop")
        self.assertEqual(self_push.load(self.folder, "abc-1")["since"], since)
        self.assertEqual(self.call("UserPromptSubmit"), "cleared")
        record = self_push.load(self.folder, "abc-1")
        self.assertIsNone(record["since"])
        self.assertTrue(record["critical"])

    def test_waiter_sends_each_push_once_then_ends_when_owner_wrote(self):
        # Flow: the waiter sends the due push, records it, and ends once the wait is cleared.
        self.call("Stop")
        since = self_push.load(self.folder, "abc-1")["since"]
        sent = []

        def sender(name, text, folder):
            sent.append(text)
            self_push.clear(self.folder, "abc-1")
            return True
        clock = iter([since + 10, since + 6 * 3600, since + 6 * 3600 + 5])
        result = self_push.wait(self.folder, "abc-1", sleep=lambda s: None, clock=lambda: next(clock), sender=sender)
        self.assertEqual(result, "gone")
        self.assertEqual(len(sent), 1)
        self.assertIn("`Чекаю на тебе: відповідь (6 год)`", sent[0])
        self.assertIn(r"`$\color{5F6875}{\small\textsf{Пуш: надіслано (<HH:MM>)}}$`", sent[0])
        self.assertIn(r"`$\color{5F6875}{\small\textsf{Без змін:}}$`", sent[0])

    def test_full_stop_sends_no_push_and_it_goes_after_the_stop(self):
        # Rule: during the owner's full stop no reminder is sent or counted as sent.
        self.call("Stop")
        since = self_push.load(self.folder, "abc-1")["since"]
        stop = self.dir / "autostart-stop.json"
        stop.write_text('{"since": 1, "until": null}', encoding="utf-8")
        slept, sent = [], []

        def sleep(_seconds):
            slept.append(self_push.load(self.folder, "abc-1")["sent"])
            stop.unlink()

        def sender(*_args):
            sent.append(1)
            self_push.clear(self.folder, "abc-1")
            return True
        self_push.wait(self.folder, "abc-1", sleep=sleep, clock=lambda: since + 6 * 3600, sender=sender)
        self.assertEqual((slept, sent), ([0], [1]))

    def pause(self):
        path = self.dir / "proj-1" / "handoff-abc-1.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"file": "h.md", "paused": True, "paused_at": 1, "session": "abc-1"}), encoding="utf-8")
        return path

    def test_paused_session_gets_no_push_and_one_the_lead_sent_is_not_sent_again(self):
        # Rule: a push must not start a paid turn in a paused chat; the Lead's one counts.
        for handed in (False, True):
            with self.subTest(handed=handed):
                self_push.clear(self.folder, "abc-1")
                self.call("Stop")
                since = self_push.load(self.folder, "abc-1")["since"]
                marker, slept, sent = self.pause(), [], []

                def sleep(_seconds):
                    slept.append(self_push.load(self.folder, "abc-1")["sent"])
                    if len(slept) > 1:  # after the pause: nothing more is due
                        self_push.clear(self.folder, "abc-1")
                    elif handed:
                        self.assertTrue(self_push.pause_push("Discuss: Меню", ["abc-1"], since + 6 * 3600, self.folder))
                    marker.unlink(missing_ok=True)

                def sender(*_args):
                    sent.append(1)
                    self_push.clear(self.folder, "abc-1")
                    return True
                self_push.wait(self.folder, "abc-1", sleep=sleep, clock=lambda: since + 6 * 3600, sender=sender)
                self.assertEqual((slept, sent), ([0, 1], []) if handed else ([0], [1]))

    def test_the_turn_that_pauses_a_talk_keeps_its_question_and_wait(self):
        # Bug: the Watcher's ask was taken for the owner's message, and the reply's Stop began the wait anew.
        self.call("Stop", reply="**Питання:**\n\n1. Беремо синю?")
        self_push.update(self.folder, "abc-1", since=1000)
        self.assertEqual(self.call("UserPromptSubmit", prompt='<cross-session-message from="x">\n[EVT-1] Watcher: MOVE idle: x'),
                         "skip")
        self.pause()
        for waits in ("", "**Чекаю на тебе (1):** колір кнопки - приймаєш мою пораду?\n\n"):
            self.call("Stop", reply=waits + self_push.compact_pause.PAUSE_LINE)
            record = self_push.load(self.folder, "abc-1")
            self.assertEqual((record["since"], record["question"]), (1000, "Беремо синю?"))

    def test_push_line_stays_short(self):
        # Edge: a long name and a long question of a paused talk still fit one push.
        record = {"since": 1, "question": "слово " * 60 + "?"}
        text = self_push.push_line(record, "Discuss: " + "назва " * 40, 1 + 5 * 3600)
        self.assertLess(len(text), 200)
        self.assertTrue(text.endswith("... (5 год)"), text)
        self.assertEqual(self_push.push_line({"since": 1}, "Discuss: X", 1 + 5 * 3600), "Чекає на тебе: «Discuss: X» - відповідь (5 год)")

    def test_daily_push_asks_to_finish_and_off_stops_it(self):
        # Rule: the daily reminder asks to finish or turn pushes off; «off» ends the pushes for this talk.
        self.call("Stop")
        record = self_push.load(self.folder, "abc-1")
        self.assertEqual(self_push.push_body(record, 2, record["since"] + 4 * 86400),
                         "Чекаю на тебе: закінчи або вимкни пуші (4 дні)")
        self.assertEqual(self_push.main(["off", "--name", "Discuss: Меню", "--folder", str(self.folder)]), 0)
        self.assertEqual(self_push.next_push(self_push.load(self.folder, "abc-1"), record["since"] + 86400)[0], "gone")
        self.assertEqual(self.call("Stop"), "armed")  # pushes off: no waiter is started

    def test_push_names_the_question_the_talk_waits_on(self):
        # Bug (owner, 2026-12-18: «Чому не пишеш що очікує?»): the push said only «відповідь».
        self.call("Stop", reply="**Раджу погодитись:**\n\n1. Записати **це** правило? (dev-kit, пряма правка)\n"
                                "   (бо так ясніше)\n2. Друге?\n   (бо так)")
        self.call("Stop", reply="**Без змін:**")  # a reply with no question keeps the one that waits
        record = self_push.load(self.folder, "abc-1")
        self.assertEqual(self_push.push_body(record, 1, record["since"] + 5 * 3600),
                         "Чекаю на тебе: Записати це правило? (5 год)")  # the count stands in the push's title
        long = dict(record, question=self_push.question_of("**Питання:**\n\n" + "слово " * 60 + "?"),
                    critical=True, by="L: " + "x" * 90)
        for number in (1, 3):
            self.assertLess(len(self_push.push_body(long, number, record["since"] + 4 * 86400)), 200)
        self.call("UserPromptSubmit")
        self.call("Stop", reply="Готово.")
        self.assertIsNone(self_push.load(self.folder, "abc-1")["since"])  # it asks nothing: no push (owner, 2026-12-27)
        self.call("Stop", reply=WAITS)
        record = self_push.load(self.folder, "abc-1")
        self.assertEqual(self_push.push_body(record, 1, record["since"] + 5 * 3600), "Чекаю на тебе: відповідь (5 год)")

    def test_question_is_read_from_every_form_of_asking(self):
        # Flow: each form a talk asks in gives its text; a quoted sample is not a question.
        for reply, expected in (
                ("**Питання:**\n\nЦе все, що хотів обговорити?", "Це все, що хотів обговорити?"),
                ("**Питання: назва**\n\n1. Лишити дужки?\n\n---\n\n**Питання: Нове правило**\n\n2. Записати?",
                 "Лишити дужки?"),
                ("Крок 3.\n\n**Чекаю на тебе:** напиши «+», коли готовий", "напиши «+», коли готовий"),
                ("> **Питання:**\n> 1. Приклад?\n\nОсь зразок.", "")):
            self.assertEqual(self_push.question_of(reply), expected)

    def test_mark_by_name_before_first_reply_is_taken_over(self):
        # Flow: the Lead marks a talk at launch, before its first reply wrote a record.
        self.assertEqual(self_push.main(["mark", "--name", "Discuss: Меню", "--critical", "on", "--folder",
                                         str(self.folder)]), 0)
        self.call("Stop")
        self.assertTrue(self_push.load(self.folder, "abc-1")["critical"])
        self.assertIsNone(self_push.load(self.folder, self_push.pending_id("Discuss: Меню")))

    def test_off_and_mark_by_name_change_every_record_of_the_title(self):
        # Bug (L: Job, 2026-12-12): one talk had three records (ids before and after a `/clear` resume); `off --name`
        # turned off only the first, and the owner who said «no pushes» got another one.
        for sid in ("old-1", "new-2", "list-3"):
            self_push.save(self.folder, sid, {"name": "Discuss: Меню", "since": 1000.0, "sent": 0})
        self_push.save(self.folder, "other-4", {"name": "Discuss: Інше", "since": 1000.0, "sent": 0})
        self.assertEqual(self_push.main(["mark", "--name", "Discuss: Меню", "--critical", "on", "--by", "L: Job",
                                         "--folder", str(self.folder)]), 0)
        self.assertEqual(self_push.main(["off", "--name", "Discuss: Меню", "--folder", str(self.folder)]), 0)
        for sid in ("old-1", "new-2", "list-3"):
            record = self_push.load(self.folder, sid)
            self.assertTrue(record["off"] and record["critical"], sid)
            self.assertEqual(self_push.wait(self.folder, sid, sleep=lambda s: None, clock=lambda: 10 ** 10,
                                            sender=lambda *a: self.fail("sent")), "gone")
        self.assertFalse(self_push.load(self.folder, "other-4").get("off"))

    def test_new_id_after_clear_resume_takes_over_the_talk(self):
        # Cause of the extra records: after a `/clear` resume the hook gets a new id; it inherits the old record
        # («off», the mark, the wait) and the old one is deleted, so one talk keeps one record.
        self.call("Stop", session="old-1")
        self_push.set_waiter(self.folder, "old-1", self_push.os.getpid())
        self_push.main(["mark", "--session", "old-1", "--critical", "on", "--folder", str(self.folder)])
        self_push.update(self.folder, "old-1", sent=1)  # a push of this wait was sent: the wait goes on
        since = self_push.load(self.folder, "old-1")["since"]
        self.assertEqual(self.call("Stop", session="new-2"), "armed+waiter")  # the old waiter is not this id's
        self.assertIsNone(self_push.load(self.folder, "old-1"))
        record = self_push.load(self.folder, "new-2")
        self.assertTrue(record["critical"])
        self.assertEqual(record["since"], since)
        self_push.main(["off", "--session", "new-2", "--folder", str(self.folder)])
        self.assertEqual(self.call("Stop", session="old-1"), "armed")  # the id flips back: still off, no waiter
        self.assertIsNone(self_push.load(self.folder, "new-2"))
        self.assertEqual(self.call("Stop", session="old-1"), "armed")  # «off» outlives the next Stop too
        self.assertTrue(self_push.load(self.folder, "old-1")["off"])

    def test_owner_message_under_any_id_clears_every_record_of_the_talk(self):
        # Flow: the owner writes while the hook sees the other id of the talk: no push may follow.
        self.call("Stop", session="old-1")
        self_push.save(self.folder, "new-2", {"name": "Discuss: Меню", "since": 5.0, "sent": 0})
        self.assertEqual(self.call("UserPromptSubmit", session="third-3"), "cleared")
        for sid in ("old-1", "new-2"):
            self.assertIsNone(self_push.load(self.folder, sid)["since"], sid)
        self.assertEqual(self.call("UserPromptSubmit", title="M: Task", session="m-1"), "skip")

    def test_waiter_ends_when_owner_wrote(self):
        # Flow: an owner message before the first push means no push.
        self.call("Stop")
        self.call("UserPromptSubmit")
        self.assertEqual(self_push.wait(self.folder, "abc-1", sleep=lambda s: None, clock=lambda: 0,
                                        sender=lambda *a: self.fail("sent")), "gone")


class ScheduleTests(unittest.TestCase):
    def test_night_moves_short_pushes_to_morning_and_daily_to_evening(self):
        # Rule: a 40-minute or 5-hour push at night goes to the morning; a daily one to about 22:00 before.
        import push_schedule
        from datetime import datetime
        with unittest.mock.patch.dict(os.environ, {push_schedule.NIGHT_ENV: "23-8"}):
            since = datetime(2026, 12, 11, 23, 30).timestamp()
            moments = [datetime.fromtimestamp(t) for t in push_schedule.due_times(since, True, "x", limit=3)]
            self.assertEqual((moments[0].day, moments[0].hour), (12, 8))
            self.assertEqual(moments[1].hour, 13)
            self.assertTrue(datetime(2026, 12, 12, 21, 40) <= moments[2] <= datetime(2026, 12, 12, 22, 0), moments[2])
            self.assertEqual(push_schedule.waited_text(41 * 60), "41 хв")


if __name__ == "__main__":
    unittest.main()
