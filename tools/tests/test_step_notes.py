"""The UserPromptSubmit hook that tells a session about its step notes (plugins/agent-kit/hooks/step-notes.py), run
as the host runs it."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "step-notes.py"
TOOL = {"type": "tool_use", "name": "Bash", "input": {}}
NOTE = "Знайшов кнопку, дивлюся її стиль."


def user(text):
    return {"type": "user", "message": {"content": text}}


def says(*content):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": part} if isinstance(part, str) else part
                                                         for part in content]}}


RESULT = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}
ASKED = {"type": "attachment", "attachment": {"type": "silent_turn_reminder"}}


class StepNotesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def run_hook(self, *entries, prompt="далі", settings=None):
        path = self.tmp / "t.jsonl"
        path.write_text("".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries), encoding="utf-8")
        if settings:
            (self.tmp / ".claude").mkdir(exist_ok=True)
            (self.tmp / ".claude" / "agent-kit.json").write_text(json.dumps(settings), encoding="utf-8")
        done = subprocess.run([sys.executable, "-I", str(HOOK)], capture_output=True, timeout=30,
                              env=dict(os.environ, CLAUDE_PROJECT_DIR=str(self.tmp)),
                              input=json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "s", "prompt": prompt,
                                                "cwd": str(self.tmp), "transcript_path": str(path)}).encode())
        self.assertEqual(done.returncode, 0)
        out = done.stdout.decode("utf-8")
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""

    # Protects: a session that wrote a step note hears of it with the user's next message; Input: a note before a tool call
    def test_a_note_is_named(self):
        turn = [user("виправ кнопку"), says(NOTE), says(TOOL), RESULT, says("**Готово:** кнопка зелена.")]
        self.assertIn(NOTE, self.run_hook(*turn))
        self.assertIn(NOTE, self.run_hook(*turn, user("далі")))  # the new message already stands in the transcript

    # Protects: a session with no step notes gets no text at all; Input: the allowed lines, a final reply, a long answer
    def test_nothing_to_say(self):
        ask = user("виправ кнопку")
        for turn in ([ask, says("**Працює:** виправляю кнопку (~10 хв)", TOOL), RESULT, says("**Готово:** зелена.")],
                     [ask, says(r"$\color{5F6875}{\small\textsf{Працює: виправляю кнопку (10 хв)}}$", TOOL), RESULT],
                     [ask, says("Кнопка зелена."), user("<task-notification> done"), says(TOOL), RESULT],
                     [ask, says("Довга відповідь. " * 40, TOOL), RESULT],
                     [ask, says("# Задача\n\nУмова.\n\nПитання.", TOOL), RESULT],
                     [ask, ASKED, says(NOTE, TOOL), RESULT]):
            with self.subTest(turn=turn):
                self.assertEqual(self.run_hook(*turn), "")

    # Protects: the rules' order (text, picture, text, picture, last text) is no step note; Input: such a turn, then a note before other calls
    def test_a_text_over_its_picture_is_no_note(self):
        def sent(name):
            return {"type": "tool_use", "name": "SendUserFile", "input": {"files": [name], "caption": "*[Головна]*"}}
        ask, last = user("покажи екрани"), says("Лишити так?")
        turn = [ask, says("Кнопка тепер зелена."), says(sent("a.png")), RESULT, says("Кошик став ширшим.", sent("C:/x/b.PNG")), RESULT]
        self.assertEqual(self.run_hook(*turn, last), "")
        self.assertIn(NOTE, self.run_hook(*turn, says(NOTE, TOOL), RESULT, last))
        self.assertIn(NOTE, self.run_hook(ask, says(NOTE, sent("report.html")), RESULT, last))
        self.assertIn(NOTE, self.run_hook(ask, says(NOTE, TOOL), RESULT, says(sent("a.png")), RESULT, last))

    # Protects: after a slip every later message of the user carries the short reminder, until a compaction; Input: two clean turns after a note
    def test_a_slip_is_reminded_later(self):
        turn = [user("виправ кнопку"), says(NOTE, TOOL), RESULT, says("Готово."), user("ще"), says("Так.")]
        for later in (turn, [*turn, user("далі")], [*turn, user("далі"), says(TOOL), RESULT, says("Готово.")]):
            with self.subTest(later=later):
                told = self.run_hook(*later)
                self.assertIn("earlier in this talk", told)
                self.assertNotIn(NOTE, told)
        summary = {**user("This session is being continued"), "isCompactSummary": True}
        self.assertEqual(self.run_hook(*turn, summary, says("Готово."), user("ще"), says("Так.")), "")

    # Protects: each note is named once and none is lost; Input: a message sent mid-turn, a slash command, a compaction
    def test_what_parts_two_messages(self):
        turn = [user("виправ кнопку"), says(NOTE, TOOL), RESULT]
        queued = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "ще", "origin": {"kind": "human"}}}
        self.assertNotIn(NOTE, self.run_hook(*turn, queued, says(TOOL), RESULT, says("Готово.")))
        summary = {**user("This session is being continued"), "isCompactSummary": True}
        for between in (user("<command-message>x</command-message>"), summary):
            with self.subTest(between=between):
                self.assertIn(NOTE, self.run_hook(*turn, between, says(TOOL), RESULT, says("Готово.")))

    # Protects: only the user's own message carries the reminder; Input: a helper's notice, a session that asks nobody
    def test_not_the_users_message(self):
        turn = [user("виправ кнопку"), says(NOTE, TOOL), RESULT]
        self.assertEqual(self.run_hook(*turn, prompt="<task-notification> done"), "")
        titled = [{"type": "custom-title", "customTitle": "(1) M: Кнопка"}, *turn]
        self.assertEqual(self.run_hook(*titled, settings={"no_user_title_prefixes": ["M:"]}), "")


if __name__ == "__main__":
    unittest.main()
