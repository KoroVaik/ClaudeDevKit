import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "mistake-form.py"
SPEC = importlib.util.spec_from_file_location("mistake_form", SCRIPT)
mf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mf)
MISTAKES = ["Mistake", "Помилка"]
EDITS = ["Write this down", "Записати"]
# L: ClaudeDevKit, 2026-12-16 12:05: the owner had to ask twice whether the mistake would repeat.
REAL = "Так, моя помилка: цифру «14 год» я написав о 01:45 і потім не оновив."
STANDARD = ("**Помилка:** у питанні стояло «через 14 год», написане о 01:45.\n\n"
            "Причина: правило питань не вимагало часу годинником.\n\n**Питання:**\n\n"
            "1. Записати: у питаннях Lead час лише годинником? (плагін dev-kit, пряма правка)\n"
            "   (раджу так, бо черговий час не застаріває)")


class MistakeFormTests(unittest.TestCase):
    def test_real_admission_is_caught(self):
        # Rule: an admission without the mistake line and the rule-edit question is sent back.
        found, missing = mf.check(REAL, MISTAKES, EDITS)
        self.assertIn("моя помилка", found)
        self.assertIn("no mistake line", missing)
        self.assertIn("no rule-edit question", missing)

    def test_standard_form_passes(self):
        # Rule: the standard form (mistake line, cause, rule-edit question) passes.
        self.assertIsNone(mf.check(STANDARD, MISTAKES, EDITS))

    def test_other_phrases_caught(self):
        # Rule: other admission phrases in Ukrainian and English count too.
        for text in ("Ти правий, я не перевірив лог.", "Маєш рацію, виправив.", "Я забув оновити план.",
                     "Вибач, переробив.", "You're right, I missed the second file.", "My mistake, fixed now.",
                     "Sorry, I forgot the test."):
            self.assertIsNotNone(mf.check(text, MISTAKES, EDITS), text)

    def test_label_without_question_caught(self):
        # Rule: the mistake line alone, with no rule-edit question, is not the form.
        self.assertIn("no rule-edit question", mf.check("**Помилка:** не оновив час.\n\nПричина: x.", MISTAKES, EDITS)[1])

    def test_label_and_question_without_cause_caught(self):
        # Rule: the rule-edit question right after the mistake line is not a cause.
        # Rule: the bracketed advice line of the new question form is not a cause either; the old line still parses.
        for title, advice in (("**Раджу погодитись:**", "(бо x)"), ("**Питання:**", "(раджу так, бо x)"),
                              ("**Питання:**", "Рекомендую: так - x")):
            text = f"**Помилка:** не оновив час.\n\n{title}\n\n1. Записати: час годинником? (dev-kit)\n   {advice}"
            self.assertIn("no cause", mf.check(text, MISTAKES, EDITS)[1], advice)

    def test_lead_first_line_then_mistake_passes(self):
        # Rule: a role's own first line may come before the mistake line.
        self.assertIsNone(mf.check("**Відповідь:** так.\n\n" + STANDARD, MISTAKES, EDITS))

    def test_plain_replies_and_quotes_pass(self):
        # Rule: a reply admitting nothing, or a phrase only in a quote or code, passes.
        for text in ("**Готово:** тести зелені.", "Пропустив тест через збій мережі.",
                     "> ти правий, писав власник\n\nПеревірив.", "```\nsorry\n```\nГотово."):
            self.assertIsNone(mf.check(text, MISTAKES, EDITS), text)

    def run_hook(self, call, home):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "DEV_KIT_OVERRIDES")}
        env.update({"USERPROFILE": str(home), "HOME": str(home)})
        out = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call).encode("utf-8"),
                             capture_output=True, timeout=30, env=env).stdout
        return json.loads(out.decode("utf-8")) if out else None

    def test_hook_blocks_once(self):
        # Rule: the reply is sent back once; the retry passes, and the form named is the user's own.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            out = self.run_hook({"last_assistant_message": REAL}, home)
            self.assertEqual(out["decision"], "block")
            self.assertIn("**Mistake:** <what happened>", out["reason"])
            self.assertIn("Send only the missing lines", out["reason"])
            self.assertNotIn("Write the reply again", out["reason"])
            self.assertIsNone(self.run_hook({"last_assistant_message": REAL, "stop_hook_active": True}, home))
            self.assertIsNone(self.run_hook({"last_assistant_message": STANDARD}, home))
            (home / ".claude").mkdir()
            (home / ".claude" / "agent-kit.json").write_text(json.dumps(
                {"values": {"templates": {"mistake": "**Помилка:** <що сталося>"}}}), encoding="utf-8")
            self.assertIn("**Помилка:** <що сталося>", self.run_hook({"last_assistant_message": REAL}, home)["reason"])


if __name__ == "__main__":
    unittest.main()
