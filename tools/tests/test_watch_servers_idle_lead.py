"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). A lead that does nothing is not woken for a limit notice
(docs/features/wind-down-at-weekly-limit.md, "An idle lead is not woken"). Uses the harness of
watch_servers_harness.py."""
import json
import re
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import LEAD, LEAD_SID, STALE_LINE, LimitNoticesHarness  # noqa: E402


class WatchServersIdleLeadTest(LimitNoticesHarness):
    def week(self, *thresholds):
        self.resets = getattr(self, "resets", int(time.time()) + 3 * 24 * 3600)  # one window per test
        self.notices(*[f"notice | week | {n} | {n} | {self.resets} | LIMITTEXT week {n}" for n in thresholds])

    def back(self, limit="week"):
        self.notices(f"back | {limit} | {self.resets} | LIMITTEXT limit is back")

    def told(self, threshold, limit="week"):
        """The idle lead as if it got the notice of `threshold` of `limit` earlier; no reset yet."""
        self.resets = int(time.time()) + (3 * 24 if limit == "week" else 3) * 3600
        key = f"{limit}|{self.resets}"
        self.wake_state(ServiceNote=True, LimitNotified={key: [LEAD]}, LimitTold={f"{key}|{LEAD}": threshold},
                        LimitLast={key: {"T": threshold, "Text": f"LIMITTEXT {limit} {threshold}"}})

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
    def test_idle_lead_told_of_the_weekly_90_gets_the_reset_line_at_once(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.told(90)
        self.back()
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)

    # protects: Rule
    def test_idle_lead_told_of_the_5_hour_limit_gets_the_reset_line_at_once_only_with_an_active_manager(self):
        self.stub_notices()
        self.agents(lead="idle", task="idle")
        self.told(90, "five")
        self.back("five")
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


if __name__ == "__main__":
    unittest.main()
