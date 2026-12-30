"""The Stop and UserPromptSubmit hook of the count line (plugins/agent-kit/hooks/question-line.py), run as the host runs
it: a process with one JSON call on stdin."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit"
HOOK = PLUGIN / "hooks" / "question-line.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "owner-overrides.json"
TWO = "**Раджу погодитись:**\n\n1. Перше?\n   (бо так)\n2. Друге?\n   (бо так)"
LINE = "\n\n**Чекаю на тебе (2):** назва і колір - приймаєш мої 2 поради?"
DOT = r"$\color{D9A05B}{\bullet}$ "
GREY = r"$\color{5F6875}{\small\textsf{Працює: меню (5 хв)}}$"


class QuestionLineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.transcript = self.tmp / "t.jsonl"
        self.rules(subprocess.run([sys.executable, "-I", str(PLUGIN / "hooks" / "session-line.py"), str(slot)],
                                  input=b'{"hook_event_name": "SessionStart"}', capture_output=True).stdout
                   for slot in range(6))

    def rules(self, outputs):
        """The transcript of a session that got these SessionStart texts."""
        texts = [json.loads(out)["hookSpecificOutput"]["additionalContext"] for out in outputs if out]
        self.transcript.write_text("".join(json.dumps({"type": "attachment", "attachment": {
            "type": "hook_additional_context", "hookEvent": "SessionStart", "content": [text]}}, separators=(",", ":"))
            + "\n" for text in texts), encoding="utf-8")

    def run_hook(self, event, raw=None, **call):
        call = {"hook_event_name": event, "session_id": "s-1", "transcript_path": str(self.transcript), **call}
        env = dict(os.environ, AGENT_KIT_STATE_DIR=str(self.tmp / "state"), DEV_KIT_OVERRIDES=str(FIXTURE))
        done = subprocess.run([sys.executable, "-I", str(HOOK)], input=raw or json.dumps(call).encode(),
                              capture_output=True, env=env, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        return json.loads(done.stdout) if done.stdout else None

    def stop(self, text, **call):
        return self.run_hook("Stop", last_assistant_message=text, **call)

    def test_a_paused_session_is_not_sent_back(self):
        # Rule: owner, 2026-12-28: a send-back after the pause line costs a pass on a full chat.
        self.assertIsNone(self.stop(TWO + "\n\n**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)"))

    def test_reply_with_a_question_and_no_line_is_sent_back_once(self):
        # Flow: a forgotten line leaves the owner without the number; a second send-back would loop.
        for text in (TWO, "Зробив. Запустити тести?", "**Зроби:** вхід - Chrome", TWO + LINE.replace("(2)", "(1)"),
                     TWO + LINE + "\n\nЩе текст.", "Пуш надіслано. Прийшов? + або -",
                     "Увімкнути тести? Рекомендую: так - вони швидкі."):
            out = self.stop(text)
            self.assertEqual(out["decision"], "block", text)
            self.assertIsNone(self.stop(text, stop_hook_active=True))
        self.assertIn("(2)", self.stop(TWO)["reason"])

    def test_right_replies_pass(self):
        # Edge: a higher number counts questions of earlier replies; service lines and push test steps have no line.
        paused = "\n\n**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)"
        for text in (TWO + LINE, LINE.strip() + paused, paused.strip(), TWO + LINE.replace("(2)", "(7)"), "Зробив.", "**Працює:** coder - меню (~5 хв)",
                     "Текст." + LINE, "**Без змін:**", TWO + LINE + "\n\n`оновлено-2026-12-18`", "> " + TWO.replace("\n", "\n> "),
                     "**Чекаю на тебе:** відповідь на 2 питання (з 14:05)\nПриймаєш мої поради до обох?",
                     "**Тест пушу:** напиши + і одразу закрий застосунок.",
                     "Написав листа:\n\n«Чи зручно вам у вівторок?»", "**Чекаю на тебе (0):** нічого"):
            self.assertIsNone(self.stop(text), text)

    # protects: Rule - while its own work runs, a session's last line says so and still counts the questions
    def test_line_of_a_session_that_works_on_is_a_count_line(self):
        works = LINE.replace("Чекаю на тебе", "Працюю далі, коли зможеш")
        for text in (TWO + works, "Зробив.\n\n**Still working, when you can (1):** the new game - yes or no?"):
            self.assertIsNone(self.stop(text), text)
        for text in (TWO + works.replace("(2)", "(1)"), "Зробив.\n\n**Працюю далі, коли зможеш (1):** так чи ні?"):
            self.assertEqual(self.stop(text)["decision"], "block", text)
        self.assertIn("<що> (N хв)", self.stop(TWO)["reason"])  # the status line stands under the count line now

    # protects: Rule - dot lines show their questions themselves, so they need no count line; what they hide does
    def test_dot_lines_need_no_count_line(self):
        ask = DOT + "**Виріши:** лишити?\n(раджу так, бо добре)"
        topics = f"# Меню\n\n**Готово:** меню.\n\n{ask}\n\n---\n\n# Вхід\n\n{DOT}**2. Зроби:** вхід - Chrome\n(напиши \"+\", коли готово)"
        for text in (ask, ask + "\n\n" + GREY, topics, DOT + "**Виріши (2):**\n\n1. Перше?\n2. Друге?", GREY,
                     DOT + "**Чекаю на тебе (3):** назва і колір\n\n" + GREY, DOT + "**Tell me:** which colour?",
                     "Зробив.\n\n" + GREY.replace("Працює: меню (5 хв)", "Чекаю на тебе (0): нічого"),
                     DOT + "**Тест пушу:** напиши + і одразу закрий застосунок."):
            self.assertIsNone(self.stop(text), text)
        story = DOT + "**1. Пошук:** Lead завис. Заборонити?\n\n" + DOT + "**2. Чат:** їх два. Закрити?"
        for text in (story, story + "\n\n" + GREY.replace("Працює: меню", "Меню"), GREY.replace("Працює: меню", "Меню")):
            self.assertIsNone(self.stop(text), text)
        for text in (story + f"\n\n{DOT}**Чекаю на тебе (1):** назва", "Зробив. Запустити тести?\n\n" + GREY, DOT + "**Чекаю на тебе (1):** так чи ні?",
                     DOT + "**Чекаю на тебе (2):**", f"{ask}\n\n{DOT}**2. Виріши:** ще?\n\n{DOT}**Чекаю на тебе (1):** назва",
                     "> " + ask.splitlines()[0] + "\n\nЗапустити?"):
            self.assertEqual(self.stop(text)["decision"], "block", text)
        self.assertIn(DOT + "**Чекаю на тебе (2):**", self.stop(TWO)["reason"])

    # protects: Rule - a bare «так» answers only the advice shown
    def test_note_after_dot_lines(self):
        self.stop(f"{DOT}**Виріши (2):**\n\n1. Перше?\n   (раджу так, бо раз)\n2. Друге?")
        note = self.run_hook("UserPromptSubmit", prompt="так")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("1 question(s)", note)

    def test_line_that_does_not_say_what_waits_is_sent_back_once(self):
        # Flow: «Чекаю на тебе (1): так чи ні?» left the owner asking «Що, так чи ні?».
        for line in ("**Чекаю на тебе (1):** так чи ні?", "**Чекаю на тебе (3!):** приймаєш мої 3 поради?",
                     "**Чекаю на тебе (1):** - так чи ні?", "**Waiting on you (2):** answer in words.",
                     "**Чекаю на тебе (2):** приймаєш мої 2 поради? (з 14:05)", "**Чекаю на тебе (1):**"):
            out = self.stop("Зробив.\n\n" + line)
            self.assertEqual(out["decision"], "block", line)
            self.assertIsNone(self.stop(line, stop_hook_active=True))
        for line in ("**Чекаю на тебе (1):** кінець розмови - так чи ні?", "**Чекаю на тебе (0):** нічого",
                     '**Чекаю на тебе (1):** вхід у Chrome - підтвердження "+"', "**Waiting on you (0):** nothing",
                     "**Чекаю на тебе (6!):** меню - приймаєш мої 2 поради? Ще 4 питання в черзі. (з 14:05)"):
            self.assertIsNone(self.stop("Зробив.\n\n" + line), line)

    def test_session_that_asks_nobody_sends_its_question_to_the_lead(self):
        # Bug: the hook told a Manager to count its question for the owner instead of taking it to its Lead.
        project = self.tmp / "project"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "agent-kit.json").write_text('{"no_user_title_prefixes": ["M:"]}', encoding="utf-8")
        given = self.transcript.read_text(encoding="utf-8")

        def stop(title, text, **call):
            self.transcript.write_text(given + json.dumps({"type": "custom-title", "customTitle": title}) + "\n",
                                       encoding="utf-8")
            with unittest.mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(project)}):
                return self.stop(text, **call)
        for text in (TWO, TWO + LINE, "Текст." + LINE):
            reason = stop("(1) M: меню", text)["reason"]
            self.assertIn("lead session", reason)
            self.assertIn("(0)", reason)
            self.assertNotIn("(2)", reason)
            self.assertIsNone(stop("(1) M: меню", text, stop_hook_active=True))
        for text in ("Зробив.", "**Чекаю на тебе (0):** нічого"):
            self.assertIsNone(stop("M: меню", text), text)
        self.assertIn("(2)", stop("Discuss: меню", TWO)["reason"])
        # Such a session starts without the count line section; the check must still know it is on these rules.
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project))
        self.rules(subprocess.run([sys.executable, "-I", str(PLUGIN / "hooks" / "session-line.py"), str(slot)], env=env,
                                  input=json.dumps({"hook_event_name": "SessionStart", "session_title": "M: меню",
                                                    "cwd": str(project)}).encode(), capture_output=True).stdout
                   for slot in range(6))
        given = self.transcript.read_text(encoding="utf-8")
        self.assertNotIn("## The count line", given)
        self.assertIn("lead session", stop("M: меню", TWO)["reason"])

    def test_script_run_keeps_its_last_reply(self):
        # Edge: the last reply of `claude -p` is a script's result; PC Service runs the same way in the home folder.
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}):
            self.assertIsNone(self.stop(TWO, cwd=str(self.tmp)))
            self.assertEqual(self.stop(TWO, cwd=str(Path.home()))["decision"], "block")

    def test_session_on_old_rules_is_left_alone(self):
        # Rule: the hook reaches sessions that were never told of the line; talk about its heading is no such rule.
        self.transcript.write_text(json.dumps({"type": "user", "message": {"content": "## The count line"}}) + "\n",
                                   encoding="utf-8")
        self.assertIsNone(self.stop(TWO))
        self.assertIsNone(self.run_hook("UserPromptSubmit", prompt="А що це?"))

    def test_error_lets_the_reply_pass(self):
        # Rule: the hook runs in every session of every project, so a failure must never hold a reply.
        self.assertIsNone(self.run_hook("Stop", raw=b"not json"))
        self.assertIsNone(self.stop(TWO, transcript_path=str(self.tmp / "gone.jsonl")))
        self.assertIsNone(self.stop(TWO, transcript_path=None))

    def test_note_only_while_a_question_stays_open(self):
        # Flow: the note saves a second turn; after a «так» to every advice, or for a host notice, it would be noise.
        def note(prompt):
            out = self.run_hook("UserPromptSubmit", prompt=prompt)
            return out and out["hookSpecificOutput"]["additionalContext"]
        self.stop(TWO + LINE)
        self.assertIn("2 question(s)", note("Зроби шрифт більшим"))
        self.assertIsNone(note("Так."))
        self.assertIsNone(note("<task-notification>x</task-notification>"))
        self.stop("**Чекаю на тебе (5):** меню - приймаєш мої 3 поради? На 2 інші питання відповідай словами.")
        self.assertIn("2 question(s)", note("так"))
        self.stop("Зробив.")
        self.assertIsNone(note("Дякую, далі"))

    def test_hook_is_registered(self):
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event in ("Stop", "UserPromptSubmit"):
            self.assertTrue(any("question-line.py" in hook["command"] for group in hooks[event] for hook in group["hooks"]))


if __name__ == "__main__":
    unittest.main()
