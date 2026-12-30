"""The script lines of a project's `## schedule` section (plugins/dev-kit/scripts/scheduled_scripts.py): the script runs on
time with no model call, and its session is woken only when it printed something."""
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "dev-kit" / "scripts"))
import scheduled_scripts as ss  # noqa: E402
import scheduled_wakes as sw  # noqa: E402

LINE = "- L: Jobs | every 60 min | run python look.py | Push this:"


class ScriptLineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "project"
        (self.project / ".claude").mkdir(parents=True)
        (self.project / ".claude" / "dev-kit.md").write_text(f"## schedule\n\n{LINE}\n", encoding="utf-8")
        env = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(Path(tmp.name) / "state")})
        env.start()
        self.addCleanup(env.stop)
        self.says, self.runs = ("", ""), 0

    def due(self, at, state=None, run=True, taken=True):
        def command(_command, _project):
            self.runs += 1
            return self.says
        with mock.patch.object(ss, "run_command", command):
            return ss.due(str(self.project), state or {}, at, run, lambda session, slot: taken)

    # protects: Contract
    def test_a_script_line_is_read_and_a_broken_one_is_reported(self):
        self.assertEqual(("L: Jobs", 60, "python look.py", "Push this:"), tuple(ss.parse_line(LINE)))
        bad = ["- L: Jobs | every 1 min | run x | text", "- L: Jobs | every 60 min | x | text", "- L: Jobs | every 60 min | run x"]
        self.assertEqual(([], bad), sw.parse("## schedule\n" + "\n".join([LINE, *bad]) + "\n"))

    # protects: Rule
    def test_a_day_of_checks_with_nothing_to_say_wakes_nobody(self):
        # Replays L: Job, 2026-12-24: 22 hourly checks from 00:30 UTC, each a turn of the lead, none printed anything.
        start = datetime(2026, 12, 24, 0, 30)
        lines = [self.due(start + timedelta(minutes=minute)) for minute in range(22 * 60)]
        self.assertEqual((22, []), (self.runs, [line for found in lines for line in found]))

    # protects: Edge
    def test_what_the_script_printed_is_kept_until_the_session_was_woken(self):
        # A script that marks its lines as told prints them once: a busy or closed session must still get them.
        at = datetime(2026, 12, 24, 9, 7)
        self.says = ("Letter from Google", "")
        slot = ss.slot_of(ss.parse_line(LINE), at)
        wake = ("wake", "L: Jobs", slot, "Push this: Letter from Google")
        self.assertEqual([wake], self.due(at))
        self.says = ("", "")
        self.assertEqual([wake], self.due(at + timedelta(hours=3)))
        self.assertEqual(1, self.runs)
        woken = {f"L: Jobs|{slot}": {"woke": "2026-12-24T12:07:30"}}
        self.assertEqual([], self.due(at + timedelta(hours=3, minutes=1), woken))

    # protects: Edge
    def test_a_wake_with_no_trace_in_the_session_goes_once_more(self):
        at = datetime(2026, 12, 24, 9, 7)
        self.says = ("Letter", "")
        (wake,) = self.due(at)
        first = {f"L: Jobs|{wake[2]}": {"woke": "2026-12-24T09:07:10"}}
        self.assertEqual([], self.due(at + timedelta(minutes=1), first, taken=False))
        self.assertEqual([wake], self.due(at + timedelta(minutes=4), first, taken=False))
        self.assertEqual([wake], self.due(at + timedelta(minutes=5), first, taken=False), "the session was busy")
        second = {f"L: Jobs|{wake[2]}": {"woke": "2026-12-24T09:12:10"}}
        self.assertEqual([], self.due(at + timedelta(minutes=6), second, taken=False))

    # protects: Edge
    def test_a_long_output_comes_whole_in_several_wakes(self):
        at, got, state = datetime(2026, 12, 24, 9, 7), "", {}
        self.says = ("".join(chr(97 + i % 26) for i in range(2000)), "")
        for minute in range(9):
            for _, session, slot, text in self.due(at + timedelta(minutes=minute), state):
                got += text.removeprefix("Push this: ")
                state[f"{session}|{slot}"] = {"woke": (at + timedelta(minutes=minute)).isoformat()}
        self.assertEqual(self.says[0], got)

    # protects: Rule
    def test_a_session_of_script_lines_moves_when_nothing_waits_for_it_and_a_lead_never_by_this(self):
        profile = self.project / ".claude" / "dev-kit.md"
        profile.write_text(f"## schedule\n\n{LINE}\n{LINE.replace('L: Jobs', 'Scheduled: Jobs')}\n", encoding="utf-8")
        self.assertEqual([("Scheduled: Jobs", "yes")], ss.movable(str(self.project), set()))
        self.says = ("Letter", "")
        self.due(datetime(2026, 12, 24, 9))
        self.assertEqual([("Scheduled: Jobs", "no")], ss.movable(str(self.project), set()))

    # protects: Rule
    def test_everything_stopped_runs_no_script(self):
        self.assertEqual([], self.due(datetime(2026, 12, 24, 9), run=False))
        self.assertEqual(0, self.runs)

    # protects: Edge
    def test_a_row_of_failures_keeps_the_slot_of_the_first_one(self):
        at = datetime(2026, 12, 24, 9)
        self.says = ("", "exit 3")
        first = ("failed", "L: Jobs", ss.slot_of(ss.parse_line(LINE), at), "exit 3")
        self.assertEqual([first], self.due(at))
        self.assertEqual([first], self.due(at + timedelta(hours=1)))
        self.says = ("", "")
        self.assertEqual([], self.due(at + timedelta(hours=2)))

    # protects: Contract
    def test_a_program_of_the_project_runs_in_its_folder_with_utf8_output(self):
        (self.project / "look.py").write_text("print('Лист')\nprint('Another')\n", encoding="utf-8")
        self.assertEqual(("Лист / Another", ""), ss.run_command("python look.py", self.project))
        (self.project / "bin").mkdir()
        tool = self.project / "bin" / ("tool.cmd" if os.name == "nt" else "tool")
        tool.write_text("@echo ok\n" if os.name == "nt" else "#!/bin/sh\necho ok\n", encoding="utf-8")
        tool.chmod(0o755)
        self.assertEqual(("ok", ""), ss.run_command("bin/tool", self.project))
        (self.project / "slow.py").write_text("import subprocess, sys\nsubprocess.run([sys.executable, '-c', 'import time; time.sleep(60)'])\n",
                                              encoding="utf-8")
        began = time.monotonic()
        with mock.patch.object(ss, "RUN_S", 1):
            self.assertEqual("no end in 1 s", ss.run_command("python slow.py", self.project)[1])
        self.assertLess(time.monotonic() - began, 30)
        self.assertEqual("exit 2", ss.run_command("python missing.py", self.project)[1])


if __name__ == "__main__":
    unittest.main()
