"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). The mailbox: letters, the early round and the late reasons
(docs/tech/project-lead.md, "Mailbox"). Uses the harness of watch_servers_harness.py."""
import json
import re
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import LEAD, LEAD_QUIET, LEAD_SID, STALE_LINE, TASK, WatchServersWakeHarness  # noqa: E402


class WatchServersMailTest(WatchServersWakeHarness):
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
        (self.bin / "mail-ids.txt").write_text("L1\n", encoding="utf-8")  # still in the mailbox
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual(["mail"], [p["Cause"] for p in json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))])
        self.mail_due((LEAD, LEAD_SID, ["L1"], "Mailbox: 1 letter(s)\nГОТОВО from «C: task» (10:00): done"))
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(2, len(wakes), log)
        self.assertIn("ГОТОВО from «C: task» (10:00): done", self.message(wakes[1]))

    # protects: Bug
    def test_queued_mail_batch_is_dropped_once_its_letters_are_read_or_its_receiver_moved(self):
        # Retro 2026-12-23 (dev-kit/lead-context-grows-long): a letter the lead read itself is never due again, so the
        # queued message stayed for ten days and no idle move was asked of the lead ('message_pending').
        for ids, session, logged in (("", LEAD_SID, "MAIL-READ"), ("L1\n", "old-session-id", "MAIL-MOVED")):
            with self.subTest(logged):
                self.wake_plan(deliver=False)
                (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
                self.mail_due((LEAD, LEAD_SID, ["L1"], "Mailbox: 1 letter(s)\nГОТОВО from «C: task» (10:00): done"))
                self.run_watch(1)
                (self.bin / "check.txt").write_text("", encoding="utf-8")
                pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
                mail = [dict(p, SessionId=session) for p in pending if p["Cause"] == "mail"]
                self.assertEqual(1, len(mail), pending)
                (self.pult / "wake-pending.json").write_text(json.dumps(mail), encoding="utf-8")
                self.mail_due()
                (self.bin / "mail-ids.txt").write_text(ids, encoding="utf-8")
                sent = len(self.wakes())
                log = self.run_watch(1)
                self.assertEqual(sent, len(self.wakes()), log)
                self.assertTrue(any(line.startswith(f"{logged} {LEAD} ") for line in log), log)
                self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))
                (self.bin / "mail-ids.txt").unlink()

    # protects: Flow
    def test_letter_to_a_paused_lead_wakes_it_and_goes_after_the_move(self):
        text = "Mailbox: 1 letter(s)\nГОТОВО from «C: task» (10:00): done"
        marker = self.pause()
        self.mail_due((LEAD, LEAD_SID, ["L1"], text))
        log = self.run_watch(2)  # the move itself is refused here (no hard bans in the test project): the marker stays woken
        self.assertEqual([], self.wakes(), log)
        self.assertEqual(1, len([line for line in log if line == f"MOVE-WOKEN {LEAD} pause-1.md (mail)"]), log)
        data = json.loads(marker.read_text(encoding="utf-8"))
        self.assertEqual((True, None), (data["go"], data.get("paused")))
        self.assertEqual([("mail", 0)], [(i["Cause"], i["Tries"]) for i in self.pending()], "no try is counted")
        marker.unlink()  # moved: a new session id, the letter is due for it
        items = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        items[0]["sessionId"] = "55555555-aaaa-bbbb-cccc-000000000005"
        (self.bin / "agents.json").write_text(json.dumps(items), encoding="utf-8")
        self.mail_due((LEAD, items[0]["sessionId"], ["L1"], text))
        log = self.run_watch(2)
        self.assertEqual([LEAD], [self.to(w) for w in self.wakes()], log)
        self.assertIn("done", self.message(self.wakes()[0]))

    # protects: Edge
    def test_failed_move_of_a_paused_session_gets_one_message_that_frees_the_kept_ones(self):
        # Without it the owner's kept message waits until someone writes to the session again.
        def woken(ago):
            data = {k: v for k, v in json.loads(marker.read_text(encoding="utf-8")).items() if k != "paused"}
            marker.write_text(json.dumps({**data, "go": True, "go_at": time.time() - ago, "woken": time.time() - ago}), encoding="utf-8")

        for session, name in ((None, LEAD), (TASK, "C: task")):
            with self.subTest(name):
                self.reset_wakes()
                self.registry_task()
                self.agents(task="idle")
                self.task_chat(1)
                marker = self.pause(session)
                self.run_watch(1)
                woken(200)
                self.run_watch(1)
                self.assertNotIn(name, [self.to(w) for w in self.wakes()], "the move may still come")
                woken(400)
                log = self.run_watch(3)
                told = [self.message(w) for w in self.wakes() if self.to(w) == name]  # the lead is also told of the task's failed move
                self.assertEqual(1, len(told), log)
                self.assertIn("(handoff file: pause-1.md)", told[0])
                marker.unlink()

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


if __name__ == "__main__":
    unittest.main()
