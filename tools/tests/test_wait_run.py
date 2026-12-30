import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "unity-kit" / "scripts" / "wait_run.py"
sys.path.insert(0, str(SCRIPT.parent))
import wait_run  # noqa: E402


class WaitRun(unittest.TestCase):
    def run_on(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.output"
            path.write_text(text, encoding="utf-8")
            out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            with redirect_stdout(out):
                code = wait_run.main([str(path), "--seconds", "0"])
            out.flush()
            return code, out.buffer.getvalue().decode("utf-8")

    def test_a_failed_command_gives_its_status_and_lines(self):
        """Rule: the helper returns the exit status and the printed lines as they are."""
        code, out = self.run_on("compile: OK\nFAIL складка\nunity-kit-exit 75\n")
        self.assertEqual(code, 0)
        self.assertIn("ENDED, exit status 75", out)
        self.assertIn("compile: OK\nFAIL складка", out.replace("\r", ""))

    def test_a_running_command_asks_for_the_same_call(self):
        """Bug: a helper ended its turn while its command ran and woke the session that waits for it."""
        for text in ("", "compile: OK\n"):
            self.assertIn("RUNNING", self.run_on(text)[1])

    def test_the_end_is_seen_when_the_mark_is_not_a_last_line_of_its_own(self):
        """Edge: output with no final newline, and an editor the command opened that prints on."""
        for text in ("no newlineunity-kit-exit 1\n", "x\nunity-kit-exit 1\nlicence check\n"):
            self.assertIn("ENDED, exit status 1", self.run_on(text)[1])

    def test_a_command_the_host_killed_is_reported(self):
        """Edge: a command killed by the host never writes its mark, so the wait must not go on for ever."""
        with mock.patch.object(wait_run.os.path, "getctime", return_value=0):
            self.assertIn("NO END", self.run_on("building\n")[1])


if __name__ == "__main__":
    unittest.main()
