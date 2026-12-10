"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, Invoke-FillAsk) tells a lead whose context passed a third of its
window to save a handoff, once per session id, so its move no longer waits for the lead's own `fill --self`. Uses the
harness of test_watch_servers_wake.py (fake `claude`, fake sessions.py whose `size` prints size.txt, fake sender)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from test_watch_servers_wake import LEAD, LEAD_SID, TASK, WatchServersWakeTest  # noqa: E402


class WatchServersFillTest(WatchServersWakeTest):
    def setUp(self):
        super().setUp()
        self.wake_state(ServiceNote=True, FillAsked={})  # the harness marks the lead as asked; here it is not

    def fill_wakes(self):
        return [w for w in self.wakes() if "FILL self:" in self.message(w)]

    def fill_asked(self, log):
        return [line for line in log if line.startswith("FILL-ASKED ")]

    # protects: Flow
    def test_lead_past_a_third_of_its_window_is_told_once_across_rounds(self):
        self.sizes(LEAD_SID, 400000)  # 40% of 1000000
        log = self.run_watch(2)
        wakes = self.fill_wakes()
        self.assertEqual(1, len(wakes), log)
        self.assertEqual(LEAD, self.to(wakes[0]))
        line = next(x for x in self.message(wakes[0]).split("\n") if x.startswith("FILL self:"))
        self.assertIn("(40% of 1000000)", line)
        self.assertIn(f'dev-kit-sessions --project "{self.project}" handoff save --file <its file name> (no --go)', line)
        self.assertEqual([f"FILL-ASKED {LEAD} {LEAD_SID} 400000"], self.fill_asked(log))
        log = self.run_watch(1)
        self.assertEqual(1, len(self.fill_wakes()), "the same session id is not told again")
        self.assertEqual(1, len(self.fill_asked(log)), "the log keeps the first run's line only")

    # protects: Edge
    def test_lead_under_a_third_gets_no_fill_line(self):
        self.sizes(LEAD_SID, 320000)
        log = self.run_watch(1)
        self.assertEqual([], self.fill_wakes(), log)
        self.assertEqual([], self.fill_asked(log))

    # protects: Rule
    def test_task_session_past_a_third_gets_no_fill_line(self):
        self.registry_task()
        self.sizes(TASK, 600000)
        log = self.run_watch(1)
        self.assertEqual([], self.fill_wakes(), log)
        self.assertEqual([], self.fill_asked(log))


def load_tests(loader, tests, pattern):
    """Only this file's tests: the imported harness class keeps its own in test_watch_servers_wake.py."""
    names = [n for n in WatchServersFillTest.__dict__ if n.startswith("test_")]
    return unittest.TestSuite(WatchServersFillTest(n) for n in names)


if __name__ == "__main__":
    unittest.main()
