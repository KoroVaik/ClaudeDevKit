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

# Prishch session 23e1b0c1, a Manager, 2026-12-25 00:13:27: the hook sent it back and it asked the owner a question.
MANAGER_REAL = (
    "**Помилка:** мій прогін гри збігся в часі з прогоном іншої сесії, і її числа швидкості зіпсовані.\n"
    "\n"
    "- **Причина:** я перевірив, що гра не запущена, за хвилину до старту, а не безпосередньо перед ним. Lead про це вже знає.\n"
    "- **Результат:** гра тричі запустилася позаду вікон і жодного разу не вийшла вперед.\n"
    "- **Далі:** чекаю від Lead вікно для перевірки Unity.\n"
    "- **Правило на майбутнє:** пропоную, щоб `prishch.py` сам відмовлявся запускати гру, поки з `Builds/agent` уже працює інша. Це рішення передам Lead.")


class MistakeFormTests(unittest.TestCase):
    def test_real_admission_is_caught(self):
        # Rule: an admission without the mistake line and the rule-edit question is sent back.
        found, missing = mf.check(REAL, MISTAKES, EDITS)
        self.assertIn("моя помилка", found)
        self.assertIn("no mistake line", missing)
        self.assertIn("no line on what becomes of the rule", missing)

    def test_standard_form_passes(self):
        # Rule: the standard form (mistake line, cause, rule-edit question) passes.
        self.assertIsNone(mf.check(STANDARD, MISTAKES, EDITS))

    def test_other_phrases_caught(self):
        # Rule: other admission phrases in Ukrainian and English count too.
        for text in ("Ти правий, я не перевірив лог.", "Я забув оновити план.",
                     "Вибач, переробив.", "You're right, I missed the second file.", "My mistake, fixed now.",
                     "Sorry, I forgot the test.", "Так, ти правий: сервер працює, мій висновок був хибний.",
                     "Маєш рацію, це мій недогляд.", "Ти правий, я неправильно прочитав лог.", "You're right, I misread the log.",
                     "Ти правий. Я порушив правило: кожен пункт займав кілька речень."):
            self.assertIsNotNone(mf.check(text, MISTAKES, EDITS), text)

    def test_plain_agreement_passes(self):
        # Bug: agreeing with the owner's opinion was sent back as an admission, and he got a confusing correction line.
        for text in ("Ти правий: мишка діє тільки на палець, а шкіру тягне вже він.",
                     "Так, маєш рацію: стара межа швидкості вже зайва.", "You're right, the phone has no part in it.",
                     "Ви праві, ділити їх простіше.", "Готово. Я не перевірив її на телефоні."):
            self.assertIsNone(mf.check(text, MISTAKES, EDITS), text)

    def test_label_without_question_caught(self):
        # Rule: the mistake line alone, with no rule-edit question, is not the form.
        self.assertIn("no line on what becomes of the rule", mf.check("**Помилка:** не оновив час.\n\nПричина: x.", MISTAKES, EDITS)[1])

    def test_label_and_question_without_cause_caught(self):
        # Rule: the rule-edit question right after the mistake line is not a cause.
        # Rule: the bracketed advice line of the new question form is not a cause either; the old line still parses.
        for title, advice in (("**Раджу погодитись:**", "(бо x)"), ("**Питання:**", "(раджу так, бо x)"),
                              ("**Питання:**", "Рекомендую: так - x")):
            text = f"**Помилка:** не оновив час.\n\n{title}\n\n1. Записати: час годинником? (dev-kit)\n   {advice}"
            self.assertIn("no cause", mf.check(text, MISTAKES, EDITS)[1], advice)

    # protects: Rule - the form in dot lines passes, with the user's old template and with the new one; another question does not
    def test_dot_question_closes_the_form(self):
        dot = r"$\color{D9A05B}{\bullet}$ "
        new = mf.edit_label(dot + "**Виріши:** записати <ідея>? (<де>)")
        self.assertEqual((new, mf.edit_label("Записати: <ідея>?")), ("записати", "Записати"))
        mistake, ask = "**Помилка:** не оновив час.\n\n", dot + "**2. Виріши:** записати час годинником? (dev-kit)\n(раджу так, бо x)"
        for edits in (EDITS, [new]):
            self.assertIsNone(mf.check(mistake + "**Причина:** правила не було.\n\n" + ask, MISTAKES, edits))
            self.assertIn("no cause", mf.check(mistake + ask, MISTAKES, edits)[1])
            self.assertIn("no line on what becomes of the rule", mf.check(mistake + "**Причина:** x.\n\n" + dot + "**Виріши:** лишити?", MISTAKES, edits)[1])
            self.assertIsNone(mf.check(STANDARD, MISTAKES, edits))

    def test_question_with_a_story_closes_the_form(self):
        # Rule: the question «<story>. Записати правило, що <idea>?» is known by «записати» in its question, not in its story.
        dot = r"$\color{D9A05B}{\bullet}$ "
        self.assertEqual(mf.edit_label(dot + "**<Тема>:** <що сталося>. Записати правило, що <ідея>?"), "Записати")
        self.assertEqual(mf.edit_label(dot + "**<Topic>:** <what>. Write down a rule that <idea>?"), "Write down")
        start = "**Помилка:** не оновив час.\n\n**Причина:** правила не було.\n\n" + dot
        self.assertIsNone(mf.check(start + "**2. Час:** я писав час напам'ять. Записати правило, що час беруть з годинника?", MISTAKES, ["Записати"]))
        self.assertIn("no line on what becomes of the rule",
                      mf.check(start + "**Час:** я забув записати час. Лишити так?", MISTAKES, ["Записати"])[1])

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

    def test_a_line_on_the_rule_closes_the_form_with_no_question(self):
        # Rule: a rule edit is approved by a helper, so the reply asks nothing: it shows the running edit, the changed rule,
        # the reason against it, or where the idea went. Other running work says nothing about the rule.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude").mkdir()
            grey = "$\\color{5F6875}{\\small\\textsf{%s}}$"
            (home / ".claude" / "agent-kit.json").write_text(json.dumps({"values": {"templates": {
                "mistake": "**Помилка:** <що сталося>", "rule_changed": "**Правило змінено:** <що>. Не подобається - напиши «поверни».",
                "rule_kept": "**Правило не змінено:** <причина>", "rule_running": grey % "Правка правила (N хв)",
                "rule_passed": "**Передано:** <Lead> - <ідея>"}}}), encoding="utf-8")
            start = "**Помилка:** відповідь вийшла довга.\n\n**Причина:** правило не мало межі.\n\n"
            for last in ("**Правило змінено:** відповіді коротші. Не подобається - напиши «поверни».", "**Правило не змінено:** межа вже є.",
                         "**Передано:** L: ClaudeDevKit - коротші відповіді", grey % "Правка правила (5 хв)", grey % "Rule edit (5 min)",
                         "**Rule changed:** shorter replies.", "- **Правило змінено:** відповіді коротші."):
                self.assertIsNone(self.run_hook({"last_assistant_message": start + last}, home), last)
            for last in ("", grey % "Прогін тестів (5 хв)", "Далі правило змінено: буде коротше."):
                out = self.run_hook({"last_assistant_message": start + last}, home)
                self.assertIn("what becomes of the rule", out["reason"], last)
                self.assertIn("**Правило змінено:** <що>", out["reason"])
            self.assertIn("no cause", self.run_hook({"last_assistant_message": "**Помилка:** довга.\n\n**Правило змінено:** коротші."}, home)["reason"])

    def test_session_that_asks_nobody_passes_the_rule_to_its_lead(self):
        # Bug: the hook made a Manager ask the owner a rule-edit question in its own chat.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude").mkdir()
            (home / ".claude" / "agent-kit.json").write_text(json.dumps(
                {"no_user_title_prefixes": ["M:", "Retro:"], "values": {"templates": {
                    "mistake": "**Помилка:** <що сталося>", "rule_edit": "Записати: <ідея>?",
                    "rule_passed": "**Передано:** <Lead> - <ідея>"}}}), encoding="utf-8")
            transcript = home / "t.jsonl"

            def run(title, text, **call):
                transcript.write_text(json.dumps({"type": "custom-title", "customTitle": title}) + "\n", encoding="utf-8")
                return self.run_hook({"last_assistant_message": text, "transcript_path": str(transcript), **call}, home)
            for title in ("M: Вікна гри", "(1) M: Вікна гри", "(2!>) M: Вікна гри", "Retro: Prishch"):
                reason = run(title, MANAGER_REAL)["reason"]
                self.assertNotIn("Записати", reason, title)
                self.assertNotIn("question", reason, title)
                self.assertIn("**Передано:** <Lead> - <ідея>", reason, title)
                self.assertIsNone(run(title, MANAGER_REAL, stop_hook_active=True), title)
                self.assertIsNone(run(title, MANAGER_REAL + "\n\n**Передано:** L: Prishch - гра не стартує двічі"), title)
            self.assertIn("no cause", run("M: x", "**Помилка:** збіг.\n\n**Передано:** L: Prishch - правило")["reason"])
            for title in ("L: Prishch", "Discuss: M: меню", "(1) Design: Меню"):
                self.assertIn("Записати: <ідея>?", run(title, MANAGER_REAL)["reason"], title)
            transcript.unlink()
            self.assertIn("Записати: <ідея>?", self.run_hook(
                {"last_assistant_message": MANAGER_REAL, "transcript_path": str(transcript)}, home)["reason"])


if __name__ == "__main__":
    unittest.main()
