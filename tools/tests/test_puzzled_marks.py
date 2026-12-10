import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "hooks" / "puzzled-marks.py"
SPEC = importlib.util.spec_from_file_location("puzzled_marks", SCRIPT)
pm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pm)


class PuzzledMarksTests(unittest.TestCase):
    def test_marks_detected(self):
        # Rule: the owner's puzzled or heated marks send the session to the process-mistakes rule.
        for prompt in ("що це!!!", "????", "нащо????", "?", " ?? ", "ну!!!!"):
            self.assertTrue(pm.has_marks(prompt), prompt)

    def test_plain_and_pasted_ignored(self):
        # Rule: a plain question and marks inside pasted text are not the owner's reaction.
        for prompt in ("Що далі?", "Так", "а це??", "глянь <pasted_content>error!!! ????</pasted_content> що тут?",
                       "<pasted_content>????"):
            self.assertFalse(pm.has_marks(prompt), prompt)

    def test_hook_adds_note_with_home_path(self):
        # Flow: the note reaches the session as context, with the path built from the user's home.
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps({"prompt": "!!!"}).encode("utf-8"),
                                capture_output=True, timeout=30)
        out = json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "UserPromptSubmit")
        self.assertIn((Path.home() / ".claude/docs/process-mistakes.md").as_posix(), out["additionalContext"])
        quiet = subprocess.run([sys.executable, str(SCRIPT)], input=b'{"prompt": "ok"}', capture_output=True,
                               timeout=30)
        self.assertEqual(quiet.stdout, b"")


if __name__ == "__main__":
    unittest.main()
