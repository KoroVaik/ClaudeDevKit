"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, Invoke-ErrorCheck) sends a session that stopped on a Claude error one
message, and tells the owner on the phone when that did not help. Uses the harness of watch_servers_harness.py (fake
`claude`, fake sender; `sessions.py stopped` and `turn` are the real ones)."""
import datetime
import json
import os
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import HUB, LEAD, LEAD_SID, TASK, WatchServersWakeHarness  # noqa: E402

NAME = "C: task"
PUSH = f"{NAME} зупинилась з помилкою: API Error: 500"


class WatchServersErrorTest(WatchServersWakeHarness):
    def setUp(self):
        super().setUp()
        self.task_transcript = self.projects / f"{TASK}.jsonl"
        self.agents(task="idle")  # the task session is in no registry: any live session counts

    def plan(self, **changes):
        f = self.bin / "wake-plan.json"
        plan = json.loads(f.read_text(encoding="utf-8"))
        plan["transcripts"][NAME] = str(self.task_transcript)
        plan.update(changes)
        f.write_text(json.dumps(plan), encoding="utf-8")

    def stop(self, age_sec, path=None, uuid="stop-1", **fields):
        """The transcript (default: the task session's) ends with an error notice `age_sec` seconds old."""
        when = datetime.datetime.fromtimestamp(time.time() - age_sec, datetime.timezone.utc)
        entry = {"type": "assistant", "uuid": uuid, "timestamp": when.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                 "isApiErrorMessage": True,
                 "message": {"role": "assistant", "content": [{"type": "text", "text": "API Error: 500"}]}, **fields}
        with open(path or self.task_transcript, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        self.plan()

    def to_task(self):
        return [self.message(w) for w in self.wakes() if self.to(w) == NAME]

    def pushes(self):
        return [(self.to(w), self.push(w)) for w in self.wakes() if self.push(w) is not None]

    @staticmethod
    def kinds(log):
        return [line.split(" ")[0] for line in log if line.startswith("ERROR-")]

    # protects: Rule
    def test_message_goes_two_minutes_after_the_stop_and_not_before(self):
        self.stop(40)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual([f"ERROR-STOP {NAME} {TASK} (API Error: 500)"], [line for line in log if line.startswith("ERROR-")])
        (self.pult / "wake-state.json").unlink()
        self.wake_state(ServiceNote=True)
        self.task_transcript.unlink()
        self.stop(125)
        log = self.run_watch(1)
        self.assertEqual(1, len(self.to_task()), log)
        self.assertIn("your last turn was cut by a Claude error: API Error: 500. Finish what was cut.", self.to_task()[0])

    def cut(self, stop_reason, began_sec, asked=False):
        """The task session ended 2 hours ago with a `stop_reason` entry; its process of now began `began_sec` seconds ago."""
        when = datetime.datetime.fromtimestamp(time.time() - 7200, datetime.timezone.utc)
        self.task_transcript.write_text(json.dumps({"type": "assistant", "timestamp": when.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "message": {
            "role": "assistant", "stop_reason": stop_reason, "content": [{"type": "text", "text": "Tests"}]}}) + "\n", encoding="utf-8")
        f = self.bin / "agents.json"
        items = json.loads(f.read_text(encoding="utf-8"))
        items[1]["startedAt"] = int((time.time() - began_sec) * 1000)
        f.write_text(json.dumps(items), encoding="utf-8")
        mark = self.pult / "restart-asked" / TASK
        if asked:
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(NAME, encoding="utf-8")
            os.utime(mark, (time.time() - 3600,) * 2)
        self.plan(reply=[NAME])
        return mark

    # protects: Rule
    def test_session_cut_by_a_pc_restart_is_told_to_go_on_once_and_a_finished_one_is_left_alone(self):
        # Owner, 2026-12-30: «вони не відновлюють самі свою роботу».
        self.cut("end_turn", 60)
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.cut("tool_use", 5)
        log = self.run_watch(1)
        self.assertEqual([], self.wakes(), "its first seconds")
        (self.pult / "wake-state.json").unlink()
        self.wake_state(ServiceNote=True)
        self.cut("tool_use", 60)
        log = self.run_watch(4, "-WakeConfirmSec", "0")
        self.assertEqual(1, len(self.to_task()), log)
        self.assertIn("in the middle of your turn. Go on with the work by yourself", self.to_task()[0])
        self.assertEqual([], self.pushes(), log)

    # protects: Bug - the second restart gave a false push and no message
    def test_session_cut_again_before_its_next_turn_ended_gets_a_new_message(self):
        self.cut("tool_use", 60)
        log = self.run_watch(2)
        self.assertEqual(1, len(self.to_task()), log)
        self.cut("tool_use", 30)
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        self.assertEqual(2, len(self.to_task()), log)
        self.assertEqual([], self.pushes(), log)

    # protects: Rule
    def test_session_asked_to_stop_for_a_restart_goes_on_after_it_and_not_during_a_full_stop(self):
        mark = self.cut("end_turn", 60, asked=True)
        stop = self.state / "autostart-stop.json"
        stop.write_text(json.dumps({"since": 1, "until": None, "keep": []}), encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual([], self.to_task(), log)
        stop.unlink()
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        self.assertEqual(1, len(self.to_task()), log)
        self.assertIn("after you were asked to stop for that restart", self.to_task()[0])
        self.assertFalse(mark.exists())

    # protects: Flow
    def test_session_the_message_helped_gets_no_push_and_a_later_stop_gets_a_new_message(self):
        self.stop(300)
        self.plan(reply=[NAME])
        log = self.run_watch(4, "-WakeConfirmSec", "0")
        self.assertEqual([], self.pushes(), log)
        self.assertEqual(["ERROR-STOP", "ERROR-RESUME", "ERROR-END"], self.kinds(log))
        self.stop(300, uuid="stop-2")
        log = self.run_watch(1)
        self.assertEqual(2, len(self.to_task()), log)

    # protects: Flow
    def test_same_error_again_gives_one_push_and_no_second_message_also_after_a_watcher_restart(self):
        self.stop(300)
        self.plan(error=[NAME])
        self.run_watch(3, "-WakeConfirmSec", "0")
        self.stop(300, uuid="stop-3")  # the owner tried too: still the same stop
        log = self.run_watch(3, "-WakeConfirmSec", "0")  # a new watcher run
        self.assertEqual(1, len(self.to_task()), log)
        self.assertEqual([(LEAD, f"{NAME} зупинилась з помилкою: API Error: again")], self.pushes(), log)
        self.assertEqual(["ERROR-STOP", "ERROR-RESUME", "ERROR-PUSH"], self.kinds(log))

    # protects: Flow
    def test_message_not_taken_by_an_idle_session_gives_a_push(self):
        self.stop(300)
        self.plan(deliver=[LEAD])
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        self.assertEqual(1, len(self.to_task()), log)
        self.assertEqual([(LEAD, PUSH)], self.pushes(), log)

    # protects: Rule
    def test_session_still_busy_gets_no_message_and_gives_no_push(self):
        self.agents(task="busy")  # Claude Code goes on by itself after the notice
        self.stop(300)
        self.plan(error=[NAME])
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        self.assertEqual([], self.wakes(), log)
        self.agents(task="idle")
        self.run_watch(1, "-WakeConfirmSec", "0")
        self.agents(task="busy")  # an error again in the turn of the message, and it goes on by itself
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        self.assertEqual(1, len(self.to_task()), log)
        self.assertEqual([], self.pushes(), log)

    # protects: Bug
    def test_session_kept_busy_by_a_background_shell_gets_its_message_after_ten_minutes(self):
        self.agents(task="busy")
        self.stop(700)
        log = self.run_watch(2)
        self.assertEqual(1, len(self.to_task()), log)

    # protects: Bug
    def test_stopped_session_whose_message_is_still_due_is_no_relay(self):
        self.stop(300, path=self.lead_transcript)
        self.plan(fail=[LEAD])
        log = self.run_watch(5, "-LimitRetrySec", "0")
        self.assertEqual([], self.pushes(), log)
        self.assertTrue([line for line in log if line.startswith("WAKE-FALLBACK-NONE")], log)

    # protects: Edge
    def test_message_the_sender_cannot_send_is_pushed_after_three_failures_and_still_goes_later(self):
        self.stop(300)
        self.plan(fail=[NAME])
        log = self.run_watch(5, "-LimitRetrySec", "0")
        self.assertEqual(5, len(self.to_task()), log)
        self.assertEqual([(LEAD, PUSH)], self.pushes(), log)
        self.assertEqual(["ERROR-STOP", "ERROR-RESUME-FAILED", "ERROR-PUSH"], self.kinds(log))
        self.plan(fail=[], reply=[NAME])  # sends work again
        log = self.run_watch(3, "-LimitRetrySec", "0")
        self.assertEqual(6, len(self.to_task()), log)
        self.assertEqual(1, len(self.pushes()), log)
        self.assertEqual(["ERROR-RESUME", "ERROR-END"], self.kinds(log)[-2:])

    # protects: Rule
    def test_stopped_session_pushes_its_own_stop_when_it_is_the_only_relay(self):
        self.stop(300, path=self.lead_transcript)
        self.plan(deliver=False)
        log = self.run_watch(2, "-WakeConfirmSec", "0")
        self.assertEqual([LEAD], [to for to, _ in self.pushes()], log)
        self.assertFalse([line for line in log if line.startswith("WAKE-FALLBACK-NONE")], log)

    # protects: Rule
    def test_session_that_shares_its_name_gets_only_the_push(self):
        self.stop(300)
        f = self.bin / "agents.json"
        items = json.loads(f.read_text(encoding="utf-8"))
        items.append(dict(items[1], sessionId="55555555-aaaa-bbbb-cccc-000000000005", id="55555555"))
        f.write_text(json.dumps(items), encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual([], self.to_task(), log)
        self.assertEqual([(LEAD, PUSH)], self.pushes(), log)

    # protects: Rule
    def test_old_stop_is_only_marked_and_one_with_no_time_counts_as_new(self):
        self.stop(2 * 3600)
        log = self.run_watch(3, "-ErrorGraceSec", "0")
        self.assertEqual([], self.wakes(), log)
        self.assertIn(f"ERROR-STOP {NAME} {TASK} (API Error: 500); old, only marked", log)
        self.stop(0, path=self.pult_transcript, timestamp=None)
        self.agents(task="idle", pult=True)
        log = self.run_watch(1, "-ErrorGraceSec", "0")
        self.assertEqual([HUB], [self.to(w) for w in self.wakes()], log)
        self.assertEqual("default", self.arg(self.wakes()[0], "--permission-mode"))  # PC Service holds a bypass sender's message

    # protects: Rule
    def test_usage_limit_stop_is_left_to_its_own_path(self):
        self.stop(300, apiError="usage_limit_reached", error="rate_limit")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual([], self.kinds(log))

    # protects: Rule
    def test_several_stops_share_one_push_which_goes_through_none_of_them(self):
        self.agents(task="idle", pult=True)
        self.stop(300)
        self.stop(300, path=self.lead_transcript)
        self.plan(deliver=[HUB])
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        self.assertEqual([HUB], [to for to, _ in self.pushes()], log)
        for name in (NAME, LEAD):
            self.assertIn(f"{name} зупинилась з помилкою: API Error: 500", self.pushes()[0][1])

    # protects: Rule
    def test_waiting_push_is_dropped_when_the_session_went_on(self):
        self.config(lead=False)  # nobody can push
        self.stop(300)
        self.plan(deliver=False)
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        pending = self.pult / "wake-pending.json"
        self.assertEqual([PUSH], [item["Text"] for item in json.loads(pending.read_text(encoding="utf-8"))], log)
        with open(self.task_transcript, "a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "going on"}}) + "\n")
        log = self.run_watch(2)
        self.assertEqual([], json.loads(pending.read_text(encoding="utf-8")), log)
        self.assertEqual("ERROR-END", self.kinds(log)[-1])

    # protects: Rule
    def test_stopped_relay_is_told_not_to_send_the_push_another_session_sends(self):
        self.agents(task="idle", pult=True)
        (self.bin / "size.txt").write_text(f"{TASK} | 1000 | 1000000 | m\n{LEAD_SID} | 750000 | 1000000 | m\n", encoding="utf-8")
        self.plan(no_push=[LEAD], error=[LEAD])
        log = self.run_watch(3, "-ErrorGraceSec", "0")
        self.assertEqual([LEAD, HUB], [to for to, _ in self.pushes()][:2], log)
        told = [self.message(w) for w in self.wakes() if self.to(w) == LEAD and self.push(w) is None]
        self.assertEqual(1, len(told), log)
        self.assertIn("Do not send the phone push you were asked for: another session sends it.", told[0])


if __name__ == "__main__":
    unittest.main()
