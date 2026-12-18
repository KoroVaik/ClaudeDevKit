"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). Usage limit notices to the live leads (limit_notices.py
notices is stubbed: the script owns thresholds and marks). Uses the harness of watch_servers_harness.py."""
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import LEAD, LimitNoticesHarness  # noqa: E402


class WatchServersLimitNoticesTest(LimitNoticesHarness):
    def works(self):
        """A Manager of the lead's registry is busy (agents() lists it so): the lead gets a limit line at once."""
        self.registry_task()

    def notices_calls(self):
        f = self.bin / "notices-calls.txt"
        calls = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
        return [c for c in calls if c[0] == "notices"]

    def two_leads(self, second_live):
        """A second lead 'L: Second' on the same project; listed live (like the first) or not."""
        second, sid = "L: Second", "44444444-aaaa-bbbb-cccc-000000000004"
        transcript = self.projects / f"{sid}.jsonl"
        transcript.write_text(self.lead_transcript.read_text(encoding="utf-8"), encoding="utf-8")
        self.config_file.write_text("@{ Servers = @( @{ Session = '%s'; Lead = $true; Path = '%s' }, "
                                    "@{ Session = '%s'; Lead = $true; Path = '%s' } ) }\n" % (LEAD, self.project, second, self.project),
                                    encoding="utf-8-sig")
        records = json.loads((self.pult / "lead-versions.json").read_text(encoding="utf-8"))
        records[second] = dict(records[LEAD])
        (self.pult / "lead-versions.json").write_text(json.dumps(records), encoding="utf-8")
        items = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        if second_live:
            items.append(dict(items[0], name=second, sessionId=sid, id=sid[:8]))
        (self.bin / "agents.json").write_text(json.dumps(items), encoding="utf-8")
        plan = json.loads((self.bin / "wake-plan.json").read_text(encoding="utf-8"))
        plan["transcripts"][second] = str(transcript)
        (self.bin / "wake-plan.json").write_text(json.dumps(plan), encoding="utf-8")
        return second

    # protects: Flow
    def test_limit_notice_goes_to_every_live_lead_and_back_only_to_those_told(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=False)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | week | 80 | 83 | {resets} | LIMITTEXT slow down | wind down")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT slow down | wind down"]}, self.limit_texts(), log)  # the dead lead gets none
        self.assertIn("LIMIT-NOTICE week 80 83 leads=L: Lead", log)
        self.assertEqual([LEAD], json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["LimitNotified"][f"week|{resets}"])
        self.assertEqual([], self.marks(), "a limit line needs no sessions.py mark")
        self.assertEqual(1, len(self.notices_calls()), "a second round with an unchanged usage log makes no call")
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)  # live only now: the back line (handled before the late notices) skips it
        self.notices(f"back | week | {resets} | LIMITTEXT limit is back")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertNotIn(second, self.limit_texts())
        self.assertIn("LIMIT-BACK week leads=L: Lead", log)
        self.assertEqual({}, json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["LimitNotified"])

    def stop_second(self, second):
        """The second lead is no longer in the live session list."""
        items = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        (self.bin / "agents.json").write_text(json.dumps([a for a in items if a["name"] != second]), encoding="utf-8")

    # protects: Bug (docs/features/wind-down-at-weekly-limit.md: a notice was lost for a lead not live at the threshold)
    def test_lead_that_starts_after_a_notice_gets_the_last_one_once(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=False)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | week | 90 | 91 | {resets} | LIMITTEXT week 90",
                     f"notice | week | 95 | 96 | {resets} | LIMITTEXT week 95")
        self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT week 90", "LIMITTEXT week 95"]}, self.limit_texts())
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)  # the second lead starts; the first one is restarted under its name
        log = self.run_watch(2)
        self.assertEqual({second: ["LIMITTEXT week 95"]}, self.limit_texts(), log)  # only the last, and not to the first again
        self.assertIn(f"LIMIT-NOTICE-LATE week 95 lead={second}", log)
        self.assertEqual([LEAD, second], self.wake_saved()["LimitNotified"][f"week|{resets}"])
        (self.bin / "wakes.jsonl").unlink()
        self.run_watch(2)
        self.assertEqual({}, self.limit_texts(), "a late notice goes once")
        self.notices(f"back | week | {resets} | LIMITTEXT limit is back")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"], second: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertEqual({}, self.wake_saved()["LimitLast"])
        self.assertEqual({}, self.wake_saved()["LimitTold"])

    # protects: Bug
    def test_lead_down_at_a_higher_threshold_gets_only_that_one_later(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=True)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | week | 90 | 91 | {resets} | LIMITTEXT week 90")
        self.run_watch(2)
        self.stop_second(second)
        (self.bin / "wakes.jsonl").unlink()
        self.notices(f"notice | week | 95 | 96 | {resets} | LIMITTEXT week 95")
        self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT week 95"]}, self.limit_texts())
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)
        log = self.run_watch(2)
        self.assertEqual({second: ["LIMITTEXT week 95"]}, self.limit_texts(), log)

    # protects: Bug
    def test_lead_down_at_the_reset_gets_the_back_line_when_it_starts(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=True)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | five | 90 | 91 | {resets} | LIMITTEXT five-hour limit")
        self.run_watch(2)
        (self.bin / "wakes.jsonl").unlink()
        self.stop_second(second)
        self.notices(f"back | five | {resets} | LIMITTEXT limit is back")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertIn(f"LIMIT-BACK five leads={LEAD} later={second}", log)
        (self.bin / "wakes.jsonl").unlink()
        self.two_leads(second_live=True)
        log = self.run_watch(2)
        self.assertEqual({second: ["LIMITTEXT limit is back"]}, self.limit_texts(), log)
        self.assertIn(f"LIMIT-BACK-LATE five lead={second}", log)
        self.assertEqual({}, self.wake_saved()["LimitBack"])

    # protects: Edge
    def test_no_late_notice_past_the_reset_and_old_keys_drop(self):
        self.stub_notices()
        past, old = int(time.time()) - 60, int(time.time()) - 9 * 24 * 3600
        self.wake_state(ServiceNote=True, LimitLast={f"week|{past}": {"T": 90, "Text": "LIMITTEXT stale"},
                                                  f"five|{old}": {"T": 90, "Text": "LIMITTEXT old"}},
                        LimitBack={f"week|{old}": {"Text": "LIMITTEXT old back", "To": ["L: Gone"]}})
        log = self.run_watch(2)
        self.assertEqual({}, self.limit_texts(), log)
        self.assertEqual([f"week|{past}"], list(self.wake_saved()["LimitLast"]))
        self.assertEqual({}, self.wake_saved()["LimitBack"])

    # protects: Flow
    def test_limit_notice_reaches_all_live_leads(self):
        self.stub_notices()
        self.works()
        second = self.two_leads(second_live=True)
        resets = int(time.time()) + 3 * 24 * 3600
        self.notices(f"notice | five | 90 | 91 | {resets} | LIMITTEXT five-hour limit")
        log = self.run_watch(2)
        self.assertEqual({LEAD: ["LIMITTEXT five-hour limit"], second: ["LIMITTEXT five-hour limit"]}, self.limit_texts(), log)
        self.assertIn(f"LIMIT-NOTICE five 90 91 leads={LEAD},{second}", log)

    # protects: Edge
    def test_limit_notices_script_printing_nothing_sends_nothing(self):
        self.stub_notices()
        log = self.run_watch(3)
        self.assertEqual([], self.wakes())
        self.assertFalse([line for line in log if line.startswith("LIMIT-NOTICE") or line.startswith("LIMIT-BACK")], log)
        self.assertEqual(1, len(self.notices_calls()))

    # protects: Edge
    def test_limit_notice_key_more_than_8_days_old_is_dropped(self):
        self.stub_notices()
        old, fresh = int(time.time()) - 9 * 24 * 3600, int(time.time()) + 3600
        self.wake_state(ServiceNote=True, LimitNotified={f"week|{old}": [LEAD], f"five|{fresh}": [LEAD]})
        self.run_watch(1)
        kept = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["LimitNotified"]
        self.assertEqual({f"five|{fresh}": [LEAD]}, kept)

    # protects: Bug
    def test_failing_limit_notices_script_warns_once_and_sends_nothing(self):
        self.stub_notices(fail=True)
        self.notices(f"notice | week | 80 | 83 | {int(time.time()) + 3600} | LIMITTEXT never")
        log = self.run_watch(3)
        self.assertEqual(["WARN limit notices failed (exit 2): boom"], [line.strip() for line in log if "limit notices failed" in line], log)
        self.assertEqual([], self.wakes())


if __name__ == "__main__":
    unittest.main()
