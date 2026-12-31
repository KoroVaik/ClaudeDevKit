"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). The ask to move an idle session to a fresh context
(docs/features/catch-wasted-work.md). Uses the harness of watch_servers_harness.py."""
import json
import os
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import HUB, LEAD, LEAD_SID, PULT_SID, TASK, WatchServersWakeHarness  # noqa: E402


class WatchServersMoveAskTest(WatchServersWakeHarness):
    # protects: Rule
    def test_idle_lead_with_a_working_task_is_asked_to_move(self):
        # Owner, 2026-12-04 (docs/features/session-mailbox.md, "What the owner sees"): no keep-warm ping any more; a lead whose
        # task session works goes the move-ask path like any idle session.
        self.agents(lead="idle", task="busy")
        self.registry_task()
        self.age_transcript(60)
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(LEAD, self.to(wakes[0]))
        line = self.message(wakes[0]).split("\n")[1]
        self.assertTrue(line.startswith("MOVE idle: you have been idle 50 min and your cache expires at 60."), line)
        self.assertTrue(any(re.match(rf"WAKE {LEAD} \S+ cause=move kinds=move \[{LEAD_SID}\]$", entry) for entry in log), log)
        self.assertFalse([entry for entry in log if "cause=ping" in entry], log)
        self.assertEqual(1, len(self.move_asked(log)), log)

    # protects: Regression
    def test_session_whose_cache_expired_during_the_full_stop_gets_no_move_ask(self):
        self.agents(lead="idle", task="busy")
        self.registry_task()
        self.age_transcript(60)
        stop = self.state / "autostart-stop.json"
        stop.write_text(json.dumps({"since": 1, "until": None, "keep": []}), encoding="utf-8")
        self.run_watch(1)
        stop.unlink()
        log = self.run_watch(2)
        self.assertEqual([], [w for w in self.wakes() if "MOVE idle" in self.message(w)], log)

    # protects: Rule
    def test_full_stop_lets_the_ask_of_a_kept_warm_lead_through(self):
        # Owner, 2026-12-26: coming back to a cold, grown lead costs more than the one turn that writes its notes.
        self.agents(lead="idle", task="busy")
        self.registry_task()
        stop = self.state / "autostart-stop.json"
        for minutes, keep, asks in ((51, [], 0), (59, [LEAD], 0), (51, [LEAD], 1)):
            with self.subTest(minutes=minutes, keep=keep):
                self.age_transcript(minutes)
                stop.write_text(json.dumps({"since": 1, "until": None, "keep": keep}), encoding="utf-8")
                log = self.run_watch(1)
                self.assertEqual(asks, len(self.wakes()), log)
        self.assertIn("MOVE idle", self.message(self.wakes()[0]))

    # protects: Rule
    def test_lead_with_a_handoff_marker_gets_no_move_ask(self):
        # It is about to be replaced (or its move failed): asking it again would only cost a turn.
        self.agents(lead="idle", task="busy")
        self.registry_task()
        self.age_transcript(60)
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), "handoff", "save", "--file", "handoff-1.md"],
                       env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state)), check=True, capture_output=True,
                       timeout=60)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual([], self.move_asked(log), log)
        subprocess.run([sys.executable, str(self.plugins / "dev-kit" / "scripts" / "sessions.py"), "--project",
                        str(self.project), "handoff", "clear"],
                       env=dict(os.environ, DEV_KIT_STATE_DIR=str(self.state)), check=True, capture_output=True,
                       timeout=60)
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual(1, len(self.move_asked(log)), "without the marker the same lead is asked to move")

    def move_asked(self, log):
        return [line for line in log if line.startswith("MOVE-ASKED ")]

    # protects: Flow
    def test_idle_lead_with_no_busy_task_is_asked_once_to_move(self):
        # Owner, 2026-11-27: every idle session moves to a fresh context before its cache expires.
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.age_transcript(51)
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(LEAD, self.to(wakes[0]))
        line = self.message(wakes[0]).split("\n")[1]
        self.assertTrue(line.startswith("MOVE idle: you have been idle 50 min and your cache expires at 60."), line)
        project = f'--project "{self.project}"'  # never the cwd: a lead in its handoffs folder missed the marker
        self.assertIn(f"dev-kit-sessions {project} handoff save --file <its file name> --pause, and end the turn with exactly the last text that command prints", line)
        self.assertIn(f'dev-kit-sessions {project} handoff refuse --reason "<that reason>"', line)
        self.assertNotIn("--session", line, "a lead has the project's own marker")
        self.assertTrue(any(re.match(rf"WAKE {LEAD} \S+ cause=move kinds=move \[{LEAD_SID}\]$", entry) for entry in log), log)
        self.assertFalse([entry for entry in log if "cause=ping" in entry], log)
        asked = self.move_asked(log)
        self.assertEqual(1, len(asked), log)
        self.assertRegex(asked[0], rf"^MOVE-ASKED {LEAD} 11111111 idle 5[12] min$")
        self.age_transcript(60)  # the delivered ask wrote the transcript; a lead that stays silent is not asked again
        self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), "no second ask within 50 minutes of the last wake")

    # protects: Flow
    def test_idle_pc_service_is_never_asked_to_move(self):
        # Owner, 2026-12-15 (docs/features/catch-wasted-work.md, "Moving by a custom compact"): built-in auto compact
        # keeps PC Service short, so an idle, grown PC Service gets no move ask. The state file of an older watcher (ServiceBaseDropAt) still loads.
        self.agents(lead="busy", pult=True)
        self.wake_state(ServiceNote=True, MoveBase={LEAD_SID: -1e6, TASK: -1e6, PULT_SID: -1e6},
                        ServiceBaseDropAt=time.time() - 1)
        self.sizes(PULT_SID, 200000)
        when = time.time() - 60 * 60
        os.utime(self.pult_transcript, (when, when))
        log = self.run_watch(1)
        self.assertEqual([], [w for w in self.wakes() if self.to(w) == HUB], log)
        self.assertEqual([], [e for e in self.move_asked(log) if e.startswith("MOVE-ASKED PC Service")], log)
        self.assertFalse([e for e in log if "WARN" in e and "wake-state" in e], log)

    # protects: Rule
    def test_idle_time_counts_from_the_last_turn_not_a_later_touch_of_the_transcript(self):
        # L: Prishch, 2026-12-05: the transcript was touched 28 min after the last turn with no new row; the ask came
        # 78 min idle, after the cache expired. The last row's timestamp, not the write time, is the idle clock.
        from datetime import datetime, timedelta, timezone
        self.agents(lead="idle", task="idle")
        self.registry_task()
        turn = (datetime.now(timezone.utc) - timedelta(minutes=51)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.lead_transcript.write_text(json.dumps({"type": "assistant", "timestamp": turn,
                                                    "message": {"role": "assistant", "content": "x"}}) + "\n"
                                        + json.dumps({"type": "last-prompt"}) + "\n", encoding="utf-8")
        self.age_transcript(20)  # the touch after the turn
        log = self.run_watch(1)
        asked = self.move_asked(log)
        self.assertEqual(1, len(asked), log)
        self.assertRegex(asked[0], rf"^MOVE-ASKED {LEAD} 11111111 idle 5[12] min$")

    # protects: Rule
    def test_a_held_message_does_not_restart_the_idle_clock(self):
        # L: ClaudeDevKit, 2026-12-27: a letter the full stop held left rows 38 min after the last turn, so the ask came
        # 88 min idle, on a cold cache. Only a model call refreshes the cache.
        from datetime import datetime, timedelta, timezone
        self.agents(lead="idle", task="idle")
        self.registry_task()
        def at(minutes):
            return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        rows = [{"type": "assistant", "message": {"role": "assistant", "content": "x"}, "timestamp": at(51)},
                {"type": "system", "subtype": "turn_duration", "timestamp": at(51)},
                {"type": "queue-operation", "operation": "enqueue", "timestamp": at(13), "content": '"type":"assistant"'},
                {"type": "system", "subtype": "informational", "timestamp": at(13)}]
        self.lead_transcript.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        self.age_transcript(13)
        log = self.run_watch(1)
        asked = self.move_asked(log)
        self.assertEqual(1, len(asked), log)
        self.assertRegex(asked[0], rf"^MOVE-ASKED {LEAD} 11111111 idle 5[12] min$")

    # protects: Rule
    def test_lead_asked_to_move_in_an_idle_period_is_not_asked_again_in_it(self):
        # A move ask the lead did not take (dropped after its tries) must not come back every round: the ask time is
        # kept in wake-state.json (Test-MoveAskDue).
        self.wake_plan(deliver=False)
        self.agents(lead="idle", task="idle")
        self.registry_task()
        self.age_transcript(55)
        self.run_watch(1)
        self.assertEqual(1, len(self.wakes()))
        (self.pult / "wake-pending.json").write_text("[]", encoding="utf-8")  # the ask was dropped
        state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))
        self.assertTrue(state["MoveAsked"][LEAD], state)
        state["LastWake"] = {}  # an hour of silence since
        (self.pult / "wake-state.json").write_text(json.dumps(state), encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), log)
        self.assertEqual(1, len(self.move_asked(log)), "the log of the first run only")

    def asked_before(self, key, asked_ago_min, written_after_min):
        """wake-state.json: `key` was asked `asked_ago_min` minutes ago and no wake has been sent since; returns the minutes
        since the transcript was written, `written_after_min` minutes after that ask."""
        self.wake_state(ServiceNote=True, MoveAsked={key: time.time() - asked_ago_min * 60})
        return asked_ago_min - written_after_min

    # protects: Bug
    def test_lead_that_was_moved_or_answered_the_ask_is_not_asked_again_while_it_stays_idle(self):
        # Live review: a lead that refused (or was moved) and sat idle was asked again every 50 minutes. The ask counts
        # from the last ask or move; only real work 10+ minutes after it, then 50 idle minutes, asks again.
        for case, written_after, asked in (("idle for 3 hours after its answer", 2, False),
                                           ("wrote 9 minutes after the ask", 9, False),
                                           ("worked 11 minutes after the ask, idle again", 11, True)):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="idle", task="idle")
                self.registry_task()
                self.age_transcript(self.asked_before(LEAD, 180, written_after))
                log = self.run_watch(1)
                self.assertEqual(1 if asked else 0, len(self.wakes()), log)

    # protects: Bug
    def test_task_session_that_was_moved_or_answered_the_ask_is_not_asked_again_while_it_stays_idle(self):
        self.registry_task()
        for case, written_after, asked in (("idle for 3 hours after its answer", 2, False),
                                           ("worked 11 minutes after the ask, idle again", 11, True)):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="busy", task="idle")
                self.registry_task()
                self.task_chat(self.asked_before(TASK, 180, written_after))
                log = self.run_watch(1)
                self.assertEqual(1 if asked else 0, len(self.wakes()), log)
                if asked:
                    self.assertEqual("C: task", self.to(self.wakes()[0]))

    # protects: Rule
    def test_lead_is_asked_to_move_only_when_idle_silent_and_without_a_marker(self):
        for case, setup in (("lead busy", lambda: self.agents(lead="busy", task="idle")),
                            ("lead spoke 10 min ago", lambda: self.age_transcript(10)),
                            ("paused", self.pause),
                            ("handoff marker", lambda: self.sessions_py("handoff", "save", "--file", "h.md"))):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="idle", task="idle")
                self.registry_task()
                self.age_transcript(60)
                setup()
                log = self.run_watch(1)
                self.assertEqual([], self.move_asked(log))
                self.assertFalse([w for w in self.wakes() if self.message(w).split("\n")[1].startswith("MOVE")])
                if case in ("paused", "handoff marker"):
                    self.sessions_py("handoff", "clear")

    # protects: Flow
    def test_idle_registry_session_is_asked_to_move_with_its_own_session_id(self):
        # A Manager idle for 51 minutes gets the ask with `--session <its id>`: its marker is its own, not the lead's.
        self.registry_task()
        for case, setup in (("task busy", lambda: self.agents(lead="busy", task="busy")),
                            ("owner session", lambda: self.registry_task(owner=True)),
                            ("spoke 10 min ago", lambda: self.task_chat(10)),
                            ("paused", lambda: self.pause(TASK)),
                            ("handoff marker", lambda: self.sessions_py("handoff", "save", "--session", TASK, "--file", "m.md"))):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="busy", task="idle")
                self.registry_task()
                self.task_chat(51)
                setup()
                # (with a marker the watcher tries the move itself; this fake `claude` cannot stop, so the lead is told)
                self.assertEqual([], self.move_asked(self.run_watch(1, "-HandoffStopWaitSec", "1")))
                if case in ("paused", "handoff marker"):
                    self.sessions_py("handoff", "clear", "--session", TASK)
        self.reset_wakes()
        self.agents(lead="busy", task="idle")
        self.registry_task()
        self.task_chat(51)
        log = self.run_watch(1)
        wakes = self.wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual("C: task", self.to(wakes[0]))
        line = self.message(wakes[0]).split("\n")[1]
        project = f'--project "{self.project}"'
        self.assertIn(f"dev-kit-sessions {project} handoff save --session {TASK} --file <its file name> --pause", line)
        self.assertIn(f'dev-kit-sessions {project} handoff refuse --session {TASK} --reason "<that reason>"', line)
        self.assertEqual(1, len(self.move_asked(log)), log)
        self.assertRegex(self.move_asked(log)[0], r"^MOVE-ASKED C: task 22222222 idle 5[12] min$")
        self.assertTrue(any(re.match(rf"WAKE C: task \S+ cause=move kinds=move \[{TASK}\]$", entry) for entry in log), log)
        self.assertTrue(any(entry.startswith("WAKE-TAKEN C: task ") for entry in log), log)
        self.run_watch(1)
        self.assertEqual(1, len(self.wakes()), "not asked again in the same idle period")

    # protects: Rule
    def test_closed_talk_gets_no_move_ask_and_one_that_waits_for_his_yes_does(self):
        # Owner, 2026-12-31: no compact of a talk that is over. A late yes on a cold cache costs more than the pause.
        for case, text, asked in (("closed", "**Обговорення закрито:** рішення записано.", 0),
                                  ("asked", "$\\color{D9A05B}{\\bullet}$ **Кінець розмови:** готово. Це все, що хотів обговорити?", 1)):
            with self.subTest(case):
                self.reset_wakes()
                self.agents(lead="busy", task="idle")
                self.registry_task()
                self.task_chat(51)
                self.task_transcript.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                    {"type": "text", "text": text}]}}, ensure_ascii=False) + "\n", encoding="utf-8")
                when = time.time() - 51 * 60
                os.utime(self.task_transcript, (when, when))
                log = self.run_watch(1)
                self.assertEqual(asked, len(self.move_asked(log)), log)

    # protects: Bug
    def test_unsent_move_ask_lapses_when_the_session_works_after_it(self):
        # Bug: Zhratva «Discuss: Картка нового типу страви», 2026-12-15: an ask queued 13:38 UTC waited unsent while
        # the owner talked with the session (13:40-14:15) and went out at 14:25, so the session moved mid-talk.
        self.agents(lead="busy", task="idle")
        self.registry_task()
        self.task_chat(2)  # the owner's talk, after the ask
        (self.pult / "wake-pending.json").write_text(json.dumps([{
            "Id": "ask-1", "Target": "C: task", "Kind": "task", "Cause": "move", "Lines": ["MOVE idle: x"],
            "Kinds": ["move"], "Tries": 0, "Created": time.time() - 10 * 60}]), encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual([], [w for w in self.wakes() if self.to(w) == "C: task"], log)
        self.assertTrue(any(e.startswith("MOVE-LAPSED C: task ask-1") for e in log), log)
        self.assertEqual([], [p for p in json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
                              if p["Cause"] == "move"])

    # protects: Bug
    def test_session_is_asked_to_move_only_after_its_context_grew_50k_over_its_baseline(self):
        # L: Prishch, 2026-11-30: a fresh lead (about 120k tokens) was asked to move every 2 hours with nothing new in its
        # context. The baseline is the first size seen idle after a start or move; the ask needs 50k tokens over it.
        for case, base, tokens, asked in (("no baseline yet: this size becomes it", None, 120000, False),
                                          ("grew 49k", 120000, 169000, False),
                                          ("grew 50k", 120000, 170000, True)):
            with self.subTest(case):
                self.reset_wakes()
                self.wake_state(ServiceNote=True, MoveBase={} if base is None else {LEAD_SID: base})
                self.agents(lead="idle", task="idle")
                self.registry_task()
                self.sizes(LEAD_SID, tokens)
                self.age_transcript(55)
                log = self.run_watch(1)
                self.assertEqual(1 if asked else 0, len(self.move_asked(log)), log)
                state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))
                self.assertEqual(base if base is not None else tokens, state["MoveBase"][LEAD_SID], case)
                if base is None:
                    self.assertIn(f"MOVE-BASE {LEAD} {LEAD_SID} {tokens}", log)

    # protects: Rule
    def test_no_session_under_150k_is_asked_to_move(self):
        # Owner, 2026-12-30 (docs/findings/custom-compact-payback.md): a compact under 150k tokens mostly does not pay back.
        for target, sid in ((LEAD, LEAD_SID), ("C: task", TASK)):
            for tokens, asked in ((140000, False), (149999, False), (150000, True), (160000, True)):
                with self.subTest(target=target, tokens=tokens):
                    self.reset_wakes()
                    self.wake_state(ServiceNote=True, MoveBase={sid: tokens - 60000})
                    self.agents(lead="idle" if sid == LEAD_SID else "busy", task="idle" if sid == TASK else "busy")
                    self.registry_task()
                    self.sizes(sid, tokens)
                    self.age_transcript(51) if sid == LEAD_SID else self.task_chat(51)
                    log = self.run_watch(1)
                    self.assertEqual([target] if asked else [], [self.to(w) for w in self.wakes()], log)

    # protects: Edge
    def test_registry_session_that_shares_its_name_is_not_asked_to_move(self):
        # A message names the session: with two live sessions of one name (a Manager refresh) it could reach the wrong one.
        self.registry_task()
        self.agents(lead="busy", task="idle")
        items = json.loads((self.bin / "agents.json").read_text(encoding="utf-8"))
        items.append({"pid": 999996, "kind": "background", "name": "C: task", "sessionId": "44444444-aaaa-bbbb-cccc-000000000004",
                      "id": "44444444", "state": "idle", "status": "idle"})
        (self.bin / "agents.json").write_text(json.dumps(items), encoding="utf-8")
        self.task_chat(60)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes())
        skipped = [entry for entry in log if entry.startswith("MOVE-SKIPPED ")]
        self.assertEqual(1, len(skipped), log)
        self.assertIn("(2 live sessions have this name)", skipped[0])


if __name__ == "__main__":
    unittest.main()
