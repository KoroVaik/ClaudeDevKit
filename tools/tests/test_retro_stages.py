"""The split of retro.py into stage modules (retro_analyse, retro_items, retro_due, retro_daily, retro_checks, retro_messages, retro_talk, retro_spend, retro_samples): each
imports on its own, retro.py stays small, every command still dispatches and a patch of `retro.<name>` reaches the stage
code."""
import io
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from test_retro import PLUGIN, RetroFixture  # noqa: E402

import retro  # noqa: E402  (the path is set by test_retro)

SCRIPTS = PLUGIN / "scripts"
STAGES = ("retro_analyse", "retro_items", "retro_due", "retro_daily", "retro_checks", "retro_messages", "retro_talk", "retro_spend", "retro_samples")
CORE_MAX_LINES = 2500


class StageModulesTestCase(unittest.TestCase):
    # protects: Edge
    def test_each_stage_module_imports_on_its_own(self):
        for name in STAGES:
            with self.subTest(module=name):
                result = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c",
                                         f"import sys; sys.path.insert(0, {str(SCRIPTS)!r}); import {name}"],
                                        capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr)

    # protects: Rule
    def test_retro_core_stays_under_the_line_limit(self):
        lines = (SCRIPTS / "retro.py").read_text(encoding="utf-8").count("\n")
        self.assertLess(lines, CORE_MAX_LINES)

    # protects: Rule
    def test_stage_functions_are_retro_names_run_on_retro_globals(self):
        import retro_messages
        self.assertIs(retro.messages_command.__code__, retro_messages.messages_command.__code__)
        self.assertIs(retro.messages_command.__globals__, vars(retro))
        with mock.patch.object(retro, "parse_time", return_value=None) as patched:
            self.assertIsNone(retro.local_day("2026-12-01T10:00:00Z"))  # a stage function calls the patched helper
        patched.assert_called_once()


class StageDispatchTestCase(RetroFixture):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            code = retro.main(argv)
        return code, out.getvalue(), err.getvalue()

    # protects: Flow
    def test_a_command_of_each_stage_still_dispatches(self):
        empty = self.tmp / "no-project"
        empty.mkdir()
        answers = self.tmp / "answers.txt"
        answers.write_text("", encoding="utf-8")
        cases = [
            (["sets"], 0, None),  # the core
            (["lines", "--transcript", "none", "--lines", "x"], 2, "--lines needs numbers"),  # retro_analyse
            (["list"], 0, None),  # retro_items
            (["facts", "--project", str(empty)], 2, "no retro project"),  # retro_due
            (["daily", "--project", str(empty)], 2, "no retro project"),  # retro_daily
            (["check", "--project", str(empty)], 2, "no retro project"),  # retro_checks
            (["messages", "--batch", "0"], 2, "--batch needs a number"),  # retro_messages
            (["talk-scores", "--project", str(empty), "--file", str(answers)], 2, "no retro project"),  # retro_talk
            (["report", "--days", "0", "--out", str(self.tmp / "r.md")], 2, "--days needs a number"),  # retro_spend
        ]
        for argv, want, said in cases:
            with self.subTest(command=argv[0]):
                code, _, err = self.run_main(argv)
                self.assertEqual(code, want, err)
                if said:
                    self.assertIn(said, err)


if __name__ == "__main__":
    unittest.main()
