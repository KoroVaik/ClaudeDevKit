"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, Invoke-FillAsk) tells a lead whose context passed a third of its
window to save a handoff, once per session id, so its move no longer waits for the lead's own `fill --self`. A session the
owner talks in is told itself (Invoke-TalkFillAsks), a Manager's `fill:` line goes to its lead. Uses the
harness of test_watch_servers_wake.py (fake `claude`, fake sessions.py whose `size` prints size.txt, fake sender)."""
import json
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

    # ---- `fill` lines of `check` for the registry's sessions ----

    def overfull(self, name, status="idle"):
        """A registered live session `name` for which `check` prints a fill line."""
        self.agents(lead="idle", task=status)
        f = self.bin / "agents.json"
        f.write_text(f.read_text(encoding="utf-8").replace("C: task", name), encoding="utf-8")
        record = {"id": TASK, "name": name, "worktree": str(self.project), "task": "t", "status": "active"}
        (self.registry / "sessions.json").write_text(json.dumps([record]), encoding="utf-8")
        (self.bin / "check.txt").write_text(f"fill | {name} | {TASK} | 40% of 1000000 | fill\n", encoding="utf-8")
        self.task_chat(2)
        plan = json.loads((self.bin / "wake-plan.json").read_text(encoding="utf-8"))
        plan["transcripts"][name] = str(self.task_transcript)
        (self.bin / "wake-plan.json").write_text(json.dumps(plan), encoding="utf-8")

    # protects: Bug
    def test_overfull_talk_session_is_told_itself_once_and_its_lead_nothing(self):
        # Bug: L: Job, 2026-12-10: the fill line of a «Discuss:» session went to the Lead, which only passed it on.
        for name in ("Discuss: topic", "Design: screen", "Interaction: test"):
            with self.subTest(name):
                self.reset_wakes()
                (self.bin / "marks.txt").unlink(missing_ok=True)
                self.overfull(name)
                log = self.run_watch(2)
                wakes = self.wakes()
                self.assertEqual([name], [self.to(w) for w in wakes], log)
                line = self.message(wakes[0]).split("\n")[1]
                self.assertTrue(line.startswith("FILL self: "), line)
                self.assertIn("(40% of 1000000)", line)
                self.assertIn(f'dev-kit-sessions --project "{self.project}" handoff save --session {TASK} --file <its file name> --go', line)
                self.assertEqual([f"fill|{TASK}|fill"], self.marks(), "marked once taken")
                state = json.loads((self.pult / "wake-state.json").read_text(encoding="utf-8"))
                self.assertIn(TASK, state["FillAsked"], "its go then counts as asked by the watcher, so it is not forced")

    # protects: Rule
    def test_overfull_manager_line_still_goes_to_its_lead(self):
        self.overfull("M: task")
        log = self.run_watch(2)
        wakes = self.wakes()
        self.assertEqual([LEAD], [self.to(w) for w in wakes], log)
        self.assertEqual(f"fill: M: task | {TASK} | 40% of 1000000", self.message(wakes[0]).split("\n")[1])

    # protects: Rule
    def test_fill_ask_waits_while_the_owner_talks_in_the_session(self):
        self.overfull("Discuss: topic")
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        pending = json.loads((self.pult / "wake-pending.json").read_text(encoding="utf-8"))
        self.assertEqual([["Discuss: topic", "fill"]], [[p["Target"], p["Cause"]] for p in pending], "held once, not dropped")
        (self.bin / "talk.txt").write_text("free\n", encoding="utf-8")
        log = self.run_watch(1)
        self.assertEqual(["Discuss: topic"], [self.to(w) for w in self.wakes()], log)

    # protects: Edge
    def test_held_fill_ask_is_dropped_when_the_session_saved_a_handoff_meanwhile(self):
        self.overfull("Discuss: topic", status="busy")  # busy: the marker is not acted on in this test
        (self.bin / "talk.txt").write_text("talk\n", encoding="utf-8")
        self.run_watch(1)
        (self.bin / "talk.txt").write_text("free\n", encoding="utf-8")
        self.sessions_py("handoff", "save", "--session", TASK, "--file", "m.md")
        log = self.run_watch(2)
        self.assertEqual([], self.wakes(), log)
        self.assertEqual([], self.marks())


def load_tests(loader, tests, pattern):
    """Only this file's tests: the imported harness class keeps its own in test_watch_servers_wake.py."""
    names = [n for n in WatchServersFillTest.__dict__ if n.startswith("test_")]
    return unittest.TestSuite(WatchServersFillTest(n) for n in names)


if __name__ == "__main__":
    unittest.main()
