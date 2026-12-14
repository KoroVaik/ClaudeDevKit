import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "puzzled-marks.py"
SPEC = importlib.util.spec_from_file_location("puzzled_marks", SCRIPT)
pm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pm)


class PuzzledMarksTests(unittest.TestCase):
    def test_marks_detected(self):
        # Rule: the user's puzzled or heated marks send the session to check for a process mistake.
        for prompt in ("що це!!!", "????", "нащо????", "?", " ?? ", "ну!!!!"):
            self.assertTrue(pm.has_marks(prompt), prompt)

    def test_plain_and_pasted_ignored(self):
        # Rule: a plain question and marks inside pasted text are not the user's reaction.
        for prompt in ("Що далі?", "Так", "а це??", "глянь <pasted_content>error!!! ????</pasted_content> що тут?",
                       "<pasted_content>????"):
            self.assertFalse(pm.has_marks(prompt), prompt)

    def test_reports_and_letters_ignored(self):
        # Rule: marks inside a helper report or another session's letter are not the user's own words.
        for prompt in ("<task-notification><result>Failed!!! ????</result></task-notification>",
                       '<cross-session-message from="uds:x" from-name="L">чому????</cross-session-message>',
                       "<task-notification>???"):
            self.assertFalse(pm.has_marks(prompt), prompt)
        self.assertTrue(pm.has_marks("<task-notification>ok</task-notification> що це!!!"))

    def run_hook(self, home, prompt):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        env.update({"USERPROFILE": str(home), "HOME": str(home)})
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps({"prompt": prompt}).encode("utf-8"),
                                capture_output=True, timeout=30, env=env)
        return result.stdout

    def test_hook_note_names_the_plugin_doc_or_the_set_doc(self):
        # Rule: with no `process_mistakes_doc` the note names the plugin's own doc; with it, the note names that doc.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            out = json.loads(self.run_hook(home, "!!!").decode("utf-8"))["hookSpecificOutput"]
            self.assertEqual(out["hookEventName"], "UserPromptSubmit")
            self.assertIn(pm.PLUGIN_DOC.as_posix(), out["additionalContext"])
            (home / ".claude").mkdir()
            (home / ".claude" / "agent-kit.json").write_text(
                json.dumps({"process_mistakes_doc": "~/.claude/docs/process-mistakes.md"}), encoding="utf-8")
            out = json.loads(self.run_hook(home, "!!!").decode("utf-8"))["hookSpecificOutput"]
            self.assertIn((home / ".claude/docs/process-mistakes.md").as_posix(), out["additionalContext"])
            self.assertEqual(self.run_hook(home, "ok"), b"")


if __name__ == "__main__":
    unittest.main()
