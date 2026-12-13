import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "dictated-question.py"
SPEC = importlib.util.spec_from_file_location("dictated_question", SCRIPT)
dq = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dq)


class DictatedQuestionTests(unittest.TestCase):
    def test_dictated_questions_detected(self):
        # Rule: a dictated message that lost its «?» is flagged so the session decides question or statement.
        for prompt in ("а може зробити кнопку відгуків на кожному екрані", "чи варто додати кнопку відгуків",
                       "Добре. Як це буде виглядати на телефоні", "кнопку треба лишити чи прибрати",
                       "ok how would that work on the phone", "що буде якщо прибрати цей крок"):
            self.assertTrue(dq.looks_like_question(prompt), prompt)

    def test_answers_and_marked_questions_ignored(self):
        # Rule: short answers, plain statements, commands, pasted text and questions with «?» get no reminder.
        for prompt in ("так", "Так, роби", "ок", "1 так 2 ні", "додай кнопку відгуків у симулятор",
                       "Як це працює?", "/dev-kit:manager як воно", "<pasted_content>чи це питання</pasted_content> ок",
                       "лиши як є, все добре", ""):
            self.assertFalse(dq.looks_like_question(prompt), prompt)

    def test_hook_output(self):
        # Rule: the reminder arrives as UserPromptSubmit context; nothing for a plain answer.
        def run(prompt):
            return subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps({"prompt": prompt}).encode("utf-8"),
                                  capture_output=True, timeout=30).stdout
        out = json.loads(run("чи треба це прибрати").decode("utf-8"))["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "UserPromptSubmit")
        self.assertIn("reading check", out["additionalContext"])
        self.assertEqual(run("так"), b"")


if __name__ == "__main__":
    unittest.main()
