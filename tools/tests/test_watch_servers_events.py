"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). Event lines to a lead: delivery, the resend after a miss,
the hold while the owner talks, a lead marked for a restart. Uses the harness of watch_servers_harness.py."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import (  # noqa: E402
    HUB, LEAD, LEAD_QUIET, LEAD_SID, STALE_KEY, STALE_LINE, TASK, WatchServersWakeHarness)


class WatchServersEventsTest(WatchServersWakeHarness):
    # protects: Flow
    def test_lead_event_reaches_the_lead_in_bypass_and_is_marked_after_delivery(self):
        (self.pult / "logs" / "servers.log").write_text(
            f"2026-11-20T08:00:00 MODE {LEAD} auto (an old line: the sender never reads it)\n", encoding="utf-8")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertFalse([line for line in log if line.startswith("WARN")], log)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        w = wakes[0]
        self.assertEqual("bypassPermissions", self.arg(w, "--permission-mode"))
        self.assertEqual("SendMessage", self.arg(w, "--tools"))
        self.assertEqual("SendMessage", self.arg(w, "--allowedTools"))
        self.assertEqual("haiku", self.arg(w, "--model"))
        for flag in ("-p", "--no-session-persistence", "--safe-mode"):
            self.assertIn(flag, w["args"])
        self.assertEqual(str(self.pult / "wake"), w["cwd"])
        self.assertIn(f"brackets added: {LEAD}\n", w["stdin"])
        lines = self.message(w).split("\n")
        self.assertRegex(lines[0], r"^\[EVT-[0-9]{10}-[0-9a-f]{4}\] Watcher:$")
        self.assertEqual([f"stale: C: task | {TASK} | waiting 25 min", "Act on these lines per your project-lead skill.", LEAD_QUIET],
                         lines[1:])
        event_id = lines[0][5:20]
        self.assertIn(f"WAKE {LEAD} {event_id} cause=event kinds=stale [{LEAD_SID}]", log)
        self.assertTrue(any(line.startswith(f"WAKE-TAKEN {LEAD} {event_id} (") for line in log), log)
        self.assertEqual([f"stale|{TASK}|{STALE_KEY}"], self.marks())
        self.assertEqual(["--project", str(self.project), "mark"], self.sessions_calls("mark")[0][:3])
        self.assertEqual([], json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8")))

    # protects: Flow
    def test_event_wakes_a_paused_lead_and_its_long_line_goes_whole_after_the_move(self):
        # A `stale:` line of a paused talk ends with the ready text of its push (under 200 characters), which the lead pushes.
        push = "Чекає на тебе: «Discuss: Довга назва розмови» - " + "п" * 140 + " (5 год)"
        name = "Discuss: " + "Н" * 60
        (self.bin / "check.txt").write_text(f"stale | {name} | {TASK} | waiting 300 min | push: {push} | {STALE_KEY}\n", encoding="utf-8")
        marker = self.pause()
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertIn(f"MOVE-WOKEN {LEAD} pause-1.md (event)", log)
        self.assertEqual([0], [i["Tries"] for i in self.pending()])
        marker.unlink()  # moved
        self.run_watch(1)
        self.assertEqual([f"stale: {name} | {TASK} | waiting 300 min | push: {push}"],
                         [line for w in self.wakes() for line in self.message(w).split("\n") if line.startswith("stale:")])

    # protects: Rule
    def test_ask_to_move_or_restart_does_not_wake_a_paused_lead_nor_hold_up_what_does(self):
        # Its move brings the new versions anyway; an ask alone would be a paid start with nothing to do.
        (self.bin / "check.txt").write_text("restart | - | - | 0.1.79 clean | 0.1.79\n", encoding="utf-8")
        ask = {"Id": "ask-1", "Target": LEAD, "Kind": "lead", "Cause": "move", "Lines": ["MOVE idle: x"], "Kinds": ["move"],
               "Tries": 1, "Created": 1, "Sent": 1}
        (self.pult / "wake-pending.json").write_text(json.dumps([ask]), encoding="utf-8")
        self.pause()
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertFalse([line for line in log if line.startswith("MOVE-WOKEN")], log)
        self.assertEqual(["event"], [i["Cause"] for i in self.pending()], "the move ask is dropped")
        self.mail_due((LEAD, LEAD_SID, ["L1"], "Mailbox: 1 letter(s)\nx"))
        self.assertIn(f"MOVE-WOKEN {LEAD} pause-1.md (mail)", self.run_watch(1))

    # protects: Flow
    def test_handoff_request_reaches_the_lead_as_its_line_and_is_marked(self):
        # A lead that is not quiet is asked to move by this event (the project-lead skill, "Restart the Lead").
        (self.bin / "check.txt").write_text("handoff | - | - | handoff-2.md | handoff-2.md\n", encoding="utf-8")
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(["handoff requested: handoff-2.md", "Act on these lines per your project-lead skill.", LEAD_QUIET],
                         self.message(wakes[0]).split("\n")[1:])
        self.assertEqual(["handoff|-|handoff-2.md"], self.marks())

    # protects: Bug
    def test_delivery_is_seen_in_the_new_transcript_of_a_cleared_lead(self):
        # After /clear the lead keeps its session id but writes a new file; the old one never shows the event.
        new = self.projects / "99999999-aaaa-bbbb-cccc-000000000009.jsonl"
        new.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "x"}}) + "\n",
                       encoding="utf-8")
        job = self.tmp / "jobs" / LEAD_SID[:8]
        job.mkdir(parents=True)
        (job / "state.json").write_text(json.dumps({"sessionId": LEAD_SID, "resumeSessionId": new.stem,
                                                    "linkScanPath": str(new), "name": LEAD}), encoding="utf-8")
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "transcripts": {LEAD: str(new), HUB: str(self.pult_transcript)}}), encoding="utf-8")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertTrue(any(line.startswith(f"WAKE-TAKEN {LEAD} ") for line in log), log)
        self.assertEqual([f"stale|{TASK}|{STALE_KEY}"], self.marks())

    # protects: Bug
    # Broke: a live lead the send tool said was not reachable waited minutes for the next try (L: ClaudeDevKit, 2026-12-09)
    def test_send_that_fails_as_not_reachable_is_sent_again_in_the_same_round(self):
        (self.bin / "wake-plan.json").write_text(json.dumps(
            {"deliver": True, "fail_once": [LEAD], "transcripts": {LEAD: str(self.lead_transcript), HUB: str(self.pult_transcript)}}),
            encoding="utf-8")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(1, "-WakeUnreachableRetrySec", "0")
        self.assertTrue(any(line.startswith(f"WAKE-RETRY {LEAD} ") for line in log), log)
        self.assertEqual(2, len([w for w in self.wakes() if self.to(w) == LEAD]), log)
        self.assertTrue(any(line.startswith(f"WAKE-TAKEN {LEAD} ") for line in log), log)
        self.assertFalse(any(line.startswith(f"WAKE-FAILED {LEAD} ") for line in log), log)

    # protects: Rule
    def test_lead_on_an_older_dev_kit_is_left_to_its_own_watcher(self):
        self.set_version("dev-kit", "0.1.76")
        self.lead_record("0.1.76")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        self.registry_task()
        self.age_transcript(60)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual([], self.sessions_calls("check"))

    # protects: Rule
    def test_lead_with_a_working_task_or_busy_is_asked_for_a_critical_dev_kit_not_restarted(self):
        self.set_version("dev-kit", "0.1.79")
        (self.plugins / "dev-kit" / "releases.json").write_text(json.dumps(
            {"0.1.79": {"kind": "critical", "date": "2026-11-23", "reason": "test"}}), encoding="utf-8")
        self.registry_task()
        for n, (case, lead, task, why) in enumerate((("idle, task working", "idle", "busy", "idle, C: task working"),
                                                     ("busy", "busy", "idle", "busy")), 1):
            with self.subTest(case):
                (self.registry / "restart.json").unlink(missing_ok=True)
                self.agents(lead=lead, task=task)
                log = self.run_watch(2)
                self.assertFalse((self.tmp / "restart-calls.txt").exists(), log)
                asked = [line for line in log if line.startswith(f"RESTART-ASKED {LEAD} ")]
                self.assertEqual(n, len(asked), "asked once per run of two rounds")
                self.assertEqual(f"RESTART-ASKED {LEAD} (dev-kit 0.1.78 -> 0.1.79, critical, {why})", asked[-1])
                request = json.loads((self.registry / "restart.json").read_text(encoding="utf-8"))
                self.assertEqual("0.1.79", request["version"])
                self.assertNotIn("ready", request)

    # protects: Bug
    def test_cyrillic_task_name_reaches_the_sender_intact(self):
        (self.bin / "check.txt").write_text(STALE_LINE.replace("C: task", "C: Каталог страв") + "\n", encoding="utf-8")
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(f"stale: C: Каталог страв | {TASK} | waiting 25 min", self.message(wakes[0]).split("\n")[1])

    # protects: Rule
    def test_lead_marked_ready_gets_no_message_until_after_its_restart(self):
        self.set_version("dev-kit", "0.1.79")
        self.agents(lead="busy", task="idle")
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), "restart", "ready", "--version", "0.1.79"],
                       env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state)), check=True, capture_output=True,
                       timeout=60)
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        # the -Ready restart finds it busy: the ready mark stays
        log = self.run_watch(2, "-ReadyWarnSec", "0", restart_busy=True)
        self.assertEqual([], self.wakes(), log)
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        self.assertEqual([f"stale: C: task | {TASK} | waiting 25 min"], [line for item in pending for line in item["Lines"]])
        log = self.run_watch(1, "-ReadyWarnSec", "0")  # restarted with -Ready, the mark cleared: the message goes out
        self.assertIn(f"Name= Ready={LEAD}", (self.tmp / "restart-calls.txt").read_text(encoding="utf-8"))
        self.assertEqual(1, len(self.wakes()), log)

    FINISHED_LINE =f"finished | C: task | {TASK} | done | k-fin"

    # protects: Rule
    def test_non_urgent_event_waits_while_the_owner_talks_with_the_lead_and_goes_after(self):
        (self.bin / "check.txt").write_text(self.FINISHED_LINE + "\n", encoding="utf-8")
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        self.assertEqual([["finished"]], [p["Kinds"] for p in pending], "held, not dropped")
        self.assertEqual(2, len(self.sessions_calls("talk")), "asked once per lead per round")
        (self.bin / "talk.txt").write_text("free\n", encoding="utf-8")
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(f"finished: C: task | {TASK} | done", self.message(wakes[0]).split("\n")[1])

    # protects: Rule
    def test_urgent_event_goes_to_the_lead_during_a_talk(self):
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual([], self.sessions_calls("talk"), "an urgent event needs no talk check")

    # protects: Rule
    def test_missed_report_goes_to_the_lead_at_once_during_a_talk_and_is_marked(self):
        # Owner, 2026-12-13 (docs/features/task-time-left.md, "Progress reports"): a missed progress report wakes the
        # Lead to check its Manager, with no hold.
        line = f"missed | C: task | {TASK} | no report for 10 min of work (last estimate ~20 min) | start:x#m2"
        (self.bin / "check.txt").write_text(line + "\n", encoding="utf-8")
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(f"missed: C: task | {TASK} | no report for 10 min of work (last estimate ~20 min)",
                         self.message(wakes[0]).split("\n")[1])
        self.assertEqual([], self.sessions_calls("talk"))
        self.assertEqual([f"missed|{TASK}|start:x#m2"], self.marks())

    # protects: Bug
    def test_gone_line_of_a_session_the_watcher_still_brings_back_waits_until_it_gives_up(self):
        # The lead ends a `gone` session for good, so one that waits for its turn or for memory would never come back.
        other = "77777777-aaaa-bbbb-cccc-000000000007"
        rows = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))[:1]
        rows += [{"kind": "background", "name": name, "sessionId": sid, "id": sid[:8], "state": "done"}
                 for name, sid in (("C: task", TASK), ("C: other", other))]
        (self.bin / "agents.json").write_text(json.dumps(rows), encoding="utf-8")
        (self.registry / "sessions.json").write_text(json.dumps(
            [{"id": sid, "name": name, "worktree": str(self.project), "task": "t", "status": "active"}
             for name, sid in (("C: task", TASK), ("C: other", other))]), encoding="utf-8")
        (self.bin / "check.txt").write_text("".join(f"gone | {name} | {sid} | closed | {sid}\n" for name, sid in
                                                    (("C: task", TASK), ("C: other", other))), encoding="utf-8")
        for extra in ((), ("-MinFreeMB", "99999999", "-RetiredTellMin", "0")):
            with self.subTest(extra=extra):
                log = self.run_watch(4, *extra)
                self.assertFalse([w for w in self.wakes() if "gone:" in self.message(w)], log)
        log = self.run_watch(8, "-MaxHeals", "1")
        self.assertEqual(2, len([line for line in log if line.startswith("GIVEUP-TASK ")]), log)
        self.assertEqual(2, sum(self.message(w).count("gone: ") for w in self.wakes()), log)


if __name__ == "__main__":
    unittest.main()
