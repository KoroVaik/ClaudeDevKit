"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). Phone pushes through a live relay session, and the give-up
lines and note PC Service gets. Uses the harness of watch_servers_harness.py."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import (  # noqa: E402
    HUB, LEAD, LEAD_SID, PULT_SID, SERVER, STALE_KEY, STALE_LINE, TASK, WatchServersWakeHarness)


class WatchServersPushesTest(WatchServersWakeHarness):
    # protects: Flow
    def test_message_not_taken_is_sent_again_then_pushed_through_pult(self):
        self.wake_plan(deliver=[HUB])  # the lead takes nothing
        self.agents(pult=True)
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(5, "-WakeConfirmSec", "0")
        wakes = self.wakes()
        self.assertEqual([LEAD] * 3 + [HUB], [self.to(w) for w in wakes], log)
        self.assertEqual(["SendMessage"] * 4, [self.arg(w, "--tools") for w in wakes], "no one-shot push of its own")
        self.assertEqual(1, len({self.message(w).split("\n")[0] for w in wakes[:3]}), "a retry keeps the event id")
        self.assertEqual("default", self.arg(wakes[3], "--permission-mode"))
        push = self.push(wakes[3])
        self.assertLess(len(push), 200)
        self.assertTrue(push.startswith(f"{LEAD} не взяв повідомлення; stale: C: task | {TASK}"), push)
        self.assertTrue(any(line.startswith(f"WAKE-FALLBACK {LEAD} ") and "not taken after 3 sends" in line
                            for line in log), log)
        self.assertTrue(any(re.match(r"WAKE-TAKEN phone \S+ via PC Service \(", line) for line in log), log)
        self.assertEqual([f"stale|{TASK}|{STALE_KEY}"], self.marks(), "marked once, after PC Service took the push")

    # protects: Flow
    def test_pult_down_its_giveup_is_pushed_through_a_live_lead_in_bypass(self):
        self.config(lead=True, server=True)
        log = self.run_watch(2, "-MaxHeals", "0", "-WakeDownSec", "0")
        wakes = self.wakes()
        self.assertEqual([LEAD], [self.to(w) for w in wakes], log)
        self.assertEqual("bypassPermissions", self.arg(wakes[0], "--permission-mode"))
        self.assertTrue(self.push(wakes[0]).startswith(f"PC Service не піднявся - запусти його на комп'ютері; GIVEUP {SERVER} ("))
        self.assertTrue(any(re.match(rf"WAKE-TAKEN phone \S+ via {LEAD} \(", line) for line in log), log)

    # protects: Rule
    def test_paused_lead_relays_a_push_only_when_nobody_else_can_and_is_woken_first(self):
        # A push through a paused lead costs a whole start of its new context.
        for hub, sent, woken in ((True, [HUB], 0), (False, [], 1)):
            with self.subTest(hub=hub):
                self.reset_wakes()
                self.agents(pult=hub)
                self.sizes(LEAD_SID, 750000)
                self.pause()
                log = self.run_watch(2)
                self.assertEqual(sent, [self.to(w) for w in self.wakes()], log)
                self.assertEqual(woken, len([line for line in log if line == f"MOVE-WOKEN {LEAD} pause-1.md (phone)"]), log)
        self.assertEqual([("phone", 0)], [(i["Kind"], i["Tries"]) for i in self.pending("phone")], "the push waits for the move")

    # protects: Rule
    def test_push_with_no_live_relay_waits_and_is_kept(self):
        self.config(lead=False, server=True)
        log = self.run_watch(3, "-MaxHeals", "0", "-WakeDownSec", "0")
        self.assertEqual([], self.wakes(), log)
        self.assertEqual(1, len([line for line in log if line.startswith("WAKE-FALLBACK-NONE phone ")]),
                         "tried again only after the retry time")
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        self.assertEqual(["phone"], [item["Kind"] for item in pending])

    # protects: Flow
    def test_pult_gets_giveup_lines_and_the_one_time_note(self):
        self.config(lead=False, server=True)
        self.agents(pult=True)
        self.wake_state()
        log = self.run_watch(3, "-MaxHeals", "0")
        self.assertFalse([line for line in log if line.startswith("WARN")], log)
        wakes = self.wakes()
        self.assertEqual(2, len(wakes), log)
        self.assertEqual(["default"] * 2, [self.arg(w, "--permission-mode") for w in wakes])  # the hub holds a bypass sender's message
        self.assertIn("brackets added: PC Service\n", wakes[0]["stdin"])
        self.assertIn("watch-log.py) is retired", self.message(wakes[0]))
        giveup = self.message(wakes[1]).split("\n")
        self.assertTrue(giveup[1].startswith(f"GIVEUP {SERVER} ("), giveup)
        self.assertEqual('Act on these lines per your hub rules, section "Phone push".', giveup[2])
        self.assertTrue(any(re.match(r"WAKE PC Service \S+ cause=note kinds=note( \[[0-9a-f-]{36}\])?$", line) for line in log), log)
        self.assertTrue(any(re.match(r"WAKE PC Service \S+ cause=event kinds=GIVEUP( \[[0-9a-f-]{36}\])?$", line) for line in log), log)
        self.assertEqual(2, len([line for line in log if line.startswith("WAKE-TAKEN PC Service ")]), log)
        self.assertTrue(json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))["ServiceNote"])

    # protects: Bug
    def test_pult_hub_listed_with_a_system_name_gets_the_giveup_under_that_name(self):
        # The hub's session shows as "<user>-e9" in the session list, never "PC Service": it is still live, the message is
        # addressed by the system name and no "PC Service did not come up" phone push goes out.
        system_name = "user-e9"
        self.config(lead=False, server=True)
        self.agents(hub_name=system_name)
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "transcripts": {LEAD: str(self.lead_transcript), system_name: str(self.pult_transcript)}}),
            encoding="utf-8")
        log = self.run_watch(3, "-MaxHeals", "0", "-WakeDownSec", "0")
        wakes = self.wakes()
        self.assertEqual([system_name], [self.to(w) for w in wakes], log)
        giveup = self.message(wakes[0]).split("\n")
        self.assertTrue(giveup[1].startswith(f"GIVEUP {SERVER} ("), giveup)
        self.assertTrue(any(re.match(r"WAKE PC Service \S+ cause=event kinds=GIVEUP( \[[0-9a-f-]{36}\])?$", line) for line in log), log)
        self.assertTrue(any(line.startswith("WAKE-TAKEN PC Service ") for line in log), log)
        self.assertFalse([line for line in log if "FALLBACK" in line or "phone" in line], log)
        self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Rule
    def test_conversation_past_0_7_of_its_window_gets_one_phone_push(self):
        (self.bin / "size.txt").write_text(
            f"{LEAD_SID} | 750000 | 1000000 | claude-opus-4-7 | owner=1 peer=2 notify=0 | units=12.5\n"
            f"{TASK} | 600000 | 1000000 | claude-opus-4-7 | owner=0 peer=0 notify=1 | units=3\n"
            f"{PULT_SID} | 900000 | 1000000 | claude-opus-4-7\n", encoding="utf-8")
        self.registry_task()
        self.agents(pult=True)
        self.run_watch(3)
        log = self.run_watch(2)  # a new watcher run (as after WATCH-RESTART) pushes no second time; the log holds both
        pushes = [w for w in self.wakes() if self.push(w) is not None]
        self.assertEqual(1, len(pushes), "the sessions that pass in one round share one push")
        self.assertEqual(LEAD, self.to(pushes[0]), "a live lead relays the push before PC Service")
        self.assertEqual(f"{LEAD}: 750 тис., PC Service: 900 тис. токенів - перенеси ці розмови в нові сесії",
                         self.push(pushes[0]))
        self.assertEqual([f"PUSH-SIZE {LEAD} {LEAD_SID} 750000", f"PUSH-SIZE PC Service {PULT_SID} 900000"],
                         [line for line in log if line.startswith("PUSH-SIZE")])
        self.assertIn(f"SIZE {LEAD} {LEAD_SID} 750000 owner=1 peer=2 notify=0 units=12.5", log)
        self.assertIn(f"SIZE C: task {TASK} 600000 owner=0 peer=0 notify=1 units=3", log)
        wakes_args = [c for c in self.sessions_calls("size")]
        self.assertEqual(5, len(wakes_args))
        self.assertEqual([True, False, False, True, False], ["--wakes" in c for c in wakes_args],
                         "the SIZE lines every 10 minutes, and at the start of a run")

    # protects: Rule (plugins/pc-kit/rules/hub.md, "Phone push": PC Service relays only when a lead cannot)
    def test_push_goes_to_pult_after_the_lead_send_failed(self):
        (self.bin / "size.txt").write_text(f"{LEAD_SID} | 750000 | 1000000 | claude-opus-4-7\n", encoding="utf-8")
        self.agents(pult=True)
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "fail": [LEAD], "transcripts": {LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript)}}),
            encoding="utf-8")
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        pushes = [w for w in self.wakes() if self.push(w) is not None]
        self.assertEqual([LEAD, HUB], [self.to(w) for w in pushes][:2], log)
        self.assertTrue(any(re.match(r"WAKE-TAKEN phone \S+ via PC Service \(", line) for line in log), log)

    # protects: Rule (a lead that gets the push request but does not take it counts as a failed relay)
    def test_push_goes_to_pc_service_after_the_lead_did_not_take_it(self):
        (self.bin / "size.txt").write_text(f"{LEAD_SID} | 750000 | 1000000 | claude-opus-4-7\n", encoding="utf-8")
        self.agents(pult=True)
        self.wake_plan(deliver=[HUB])  # the send to the lead works, but it never shows in its transcript
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        pushes = [w for w in self.wakes() if self.push(w) is not None]
        self.assertEqual([LEAD, HUB], [self.to(w) for w in pushes][:2], log)
        self.assertTrue(any(re.match(r"WAKE-TAKEN phone \S+ via PC Service \(", line) for line in log), log)

    # protects: Rule
    def test_fast_weekly_pace_with_open_tasks_gets_no_phone_push(self):
        """The weekly limit forecast push was removed (owner, 2026-11-25, docs/features/wind-down-at-weekly-limit.md)."""
        self.usage_log([(3, 40), (1, 50)])  # 5 %/h: runs out in about 9 hours, days before the reset
        self.registry_task()
        self.agents(pult=True)
        log = self.run_watch(2)
        self.assertEqual([], [w for w in self.wakes() if self.push(w) is not None], log)
        self.assertFalse((self.pult / "limit-forecast.json").exists())


if __name__ == "__main__":
    unittest.main()
