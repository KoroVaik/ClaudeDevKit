"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1) counts a phone push as done only when the relay made it, and an event
PC Service lost by an error goes to the phone. Uses watch_servers_harness.py."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import HUB, LEAD, LEAD_SID, SERVER, WatchServersWakeHarness  # noqa: E402


class WatchServersPhoneOutcomeTest(WatchServersWakeHarness):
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
        for plan in ({}, {"error": [LEAD]}):  # an error notice alone does not end its turn
            with self.subTest(plan=plan):
                self.reset_wakes()
                self.relay_plan(lead="busy", no_push=[LEAD], **plan)
                log = self.run_watch(4, "-WakeConfirmSec", "0")
                self.assertEqual([LEAD], self.pushed_by(), log)
                self.assertFalse([line for line in log if line.startswith("WAKE-TAKEN phone")], log)

    # protects: Bug
    def test_push_no_relay_makes_is_dropped_after_three_turns(self):
        self.relay_plan(no_push=[LEAD, HUB], reply=[LEAD, HUB])
        log = self.run_watch(7)
        self.assertEqual(3, len(self.pushed_by()), log)
        self.assertEqual(1, len([line for line in log if re.match(r"PUSH-DROPPED \S+ L: Lead: ", line)]), log)
        self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Rule
    def test_session_stopped_on_an_error_relays_only_when_no_other_can(self):
        self.relay_plan()
        with open(self.lead_transcript, "a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "uuid": "stop-1", "isApiErrorMessage": True,
                                "message": {"role": "assistant", "content": [{"type": "text", "text": "API Error: 500"}]}}) + "\n")
        log = self.run_watch(2, "-ErrorGraceSec", "9999")
        self.assertEqual([HUB], self.pushed_by(), log)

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


if __name__ == "__main__":
    unittest.main()
