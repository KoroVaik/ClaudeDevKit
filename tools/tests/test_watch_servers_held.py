"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, Invoke-HeldPush) pushes the owner once for a background session that
stands on a permission prompt (docs/features/fewer-pushes.md). Uses the harness of watch_servers_harness.py;
`sessions.py held` is the real one."""
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import LEAD, TASK, WatchServersWakeHarness  # noqa: E402

DAY = ("-PushNightFrom", "0", "-PushNightTo", "0")  # no night, whatever the clock of the test run
NIGHT = ("-PushNightFrom", "0", "-PushNightTo", "24")


class HeldPushTest(WatchServersWakeHarness):
    def stand(self, minutes):
        """The task session has stood on a prompt for `minutes`; None: it works again."""
        self.agents(task="busy" if minutes is None else "waiting")
        if minutes is None:
            return
        f = self.bin / "agents.json"
        items = json.loads(f.read_text(encoding="utf-8"))
        items[1]["waitingFor"] = "permission prompt"
        f.write_text(json.dumps(items), encoding="utf-8")
        entry = self.tmp / "sessions" / f"{items[1]['pid']}.json"
        entry.parent.mkdir(exist_ok=True)
        entry.write_text(json.dumps({"status": "waiting", "waitingFor": "permission prompt",
                                     "statusUpdatedAt": (time.time() - minutes * 60) * 1000}), encoding="utf-8")

    def pushes(self):
        return [self.push(w) for w in self.wakes()]

    # protects: Flow
    def test_one_push_names_the_session_and_the_next_prompt_gets_its_own(self):
        self.stand(1)
        self.assertEqual([], self.run_watch(1, *DAY) and self.pushes())
        self.stand(5)
        log = self.run_watch(3, *DAY)
        self.assertEqual(["Чекає на тебе: «C: task» - дозволь або відхили команду (5 хв)"], self.pushes(), log)
        self.assertEqual(LEAD, self.to(self.wakes()[0]))
        self.run_watch(1, *DAY)  # a new Watcher run remembers it
        self.assertEqual(1, len(self.wakes()))
        self.stand(4)
        log = self.run_watch(2, *DAY)
        self.assertEqual(2, len(self.pushes()), log)

    # protects: Rule
    def test_a_night_prompt_is_pushed_in_the_morning_only_if_it_still_stands(self):
        self.stand(5)
        self.run_watch(2, *NIGHT)
        self.assertEqual([], self.pushes())
        log = self.run_watch(1, *DAY)
        self.assertEqual(1, len(self.pushes()), log)
        self.stand(4)
        self.run_watch(1, *NIGHT)
        self.stand(None)
        log = self.run_watch(2, *DAY)
        self.assertEqual(1, len(self.pushes()), log)
        self.assertTrue([line for line in log if line.startswith(f"HELD-OVER held-{TASK[:8]}-")], log)

    # protects: Edge - a request the relay did not take went to another relay after the owner had answered the prompt
    def test_a_push_not_taken_is_dropped_once_the_prompt_is_over(self):
        self.wake_plan(deliver=False)
        self.stand(5)
        self.run_watch(1, *DAY)
        self.assertEqual(1, len(self.wakes()))
        self.stand(None)
        log = self.run_watch(2, *DAY, "-WakeConfirmSec", "0")
        self.assertEqual(1, len(self.wakes()), log)

    # protects: Rule - the saving mode holds reminders, not what work stands on
    def test_the_saving_mode_lets_the_push_through(self):
        (self.state / "autostart-stop.json").write_text(json.dumps({"since": 1, "until": None, "keep": [], "mode": "saving"}), encoding="utf-8")
        self.stand(5)
        log = self.run_watch(2, *DAY)
        self.assertEqual(1, len(self.pushes()), log)

    # protects: Flow
    def test_the_lead_gets_the_event_line(self):
        self.stand(5)
        (self.bin / "check.txt").write_text(f"held | C: task | {TASK} | 5 min, approve Bash: node a.mjs | 17\n", encoding="utf-8")
        log = self.run_watch(3, *NIGHT)
        said = [self.message(w) for w in self.wakes()]
        self.assertEqual(1, len(said), log)
        self.assertIn(f"held: C: task | {TASK} | 5 min, approve Bash: node a.mjs", said[0])
        self.assertEqual([f"held|{TASK}|17"], self.marks())


if __name__ == "__main__":
    unittest.main()
