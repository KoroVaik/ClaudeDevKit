"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, Invoke-ErrorCheck) sends a session that stopped on a Claude error one
message, and tells the owner on the phone when that did not help. Uses the harness of test_watch_servers_wake.py (fake
`claude`, fake sender; `sessions.py stopped` and `turn` are the real ones)."""
import datetime
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from test_watch_servers_wake import HUB, LEAD, LEAD_SID, TASK, WatchServersWakeTest  # noqa: E402

NAME = "C: task"
PUSH = f"{NAME} зупинилась з помилкою: API Error: 500"


class WatchServersErrorTest(WatchServersWakeTest):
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
    def test_session_still_busy_gives_no_push(self):
        self.agents(task="busy")
        self.stop(300)
        log = self.run_watch(3, "-WakeConfirmSec", "0")
        self.assertEqual(1, len(self.to_task()), log)
        self.assertEqual([], self.pushes(), log)

    # protects: Edge
    def test_message_the_sender_could_not_send_is_tried_three_times_then_pushed(self):
        self.stop(300)
        self.plan(fail=[NAME])
        log = self.run_watch(5, "-WakeConfirmSec", "0")
        self.assertEqual(3, len(self.to_task()), log)
        self.assertEqual([(LEAD, PUSH)], self.pushes(), log)
        self.assertEqual(["ERROR-STOP", "ERROR-RESUME-FAILED", "ERROR-PUSH"], self.kinds(log))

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


def load_tests(loader, tests, pattern):
    """Only this file's tests: the imported harness class keeps its own in test_watch_servers_wake.py."""
    names = [n for n in WatchServersErrorTest.__dict__ if n.startswith("test_")]
    return unittest.TestSuite(WatchServersErrorTest(n) for n in names)


if __name__ == "__main__":
    unittest.main()
