"""A «Design:» session's reply that names an item with no screenshot is sent back (hooks/lead-reply-form.py)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "hooks" / "lead-reply-form.py"
OWNER = {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "Ну ок"}}
TASK = {"type": "user", "origin": {"kind": "task-notification"}, "message": {"role": "user", "content": "<task-notification>"}}
NOTE = {"type": "user", "isMeta": True, "message": {"role": "user", "content": "Base directory for this skill"}}
FIXED = "**Пофіксив:** кнопки більше не зникають, бо ↶ їм не заважає"
SKIPPED = "**Наступний айтем:** запит від партнера стоїть занизько.\n\n**Скіпаю:** це зміна підбору страв."


def says(text):
    return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def shot(name="a.png", error=False):
    return [{"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "s1", "name": "SendUserFile", "input": {"files": [name], "caption": "x"}}]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "s1", "is_error": error, "content": "ok"}]}}]


class DesignShots(unittest.TestCase):
    def run_hook(self, *entries, title="Design: Екрани", raw=None, **call):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.jsonl"
            lines = [{"type": "custom-title", "customTitle": title}, *entries]
            path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in lines), encoding="utf-8")
            data = raw if raw is not None else json.dumps({"transcript_path": str(path), **call}).encode("utf-8")
            done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=data, capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout.decode("utf-8")) if done.stdout.strip() else None

    def test_item_line_without_a_shot_is_sent_back(self):
        for text in (FIXED, SKIPPED, "**Беру айтем:** кнопка. Зроблю", "Скіпаю: потім", "**Готово:** злито\n\n" + FIXED):
            for trigger in (OWNER, TASK):
                with self.subTest(text=text, trigger=trigger["origin"]["kind"]):
                    out = self.run_hook(trigger, says(text))
                    self.assertEqual(out["decision"], "block")
                    self.assertIn("SendUserFile", out["reason"])

    def test_reason_names_the_lines_found(self):
        self.assertIn("«Наступний айтем», «Скіпаю»", self.run_hook(OWNER, says(SKIPPED))["reason"])

    def test_one_shot_in_the_turn_is_enough(self):
        self.assertIsNone(self.run_hook(OWNER, *shot(), says(SKIPPED)))
        self.assertIsNone(self.run_hook(OWNER, *shot(), NOTE, says(FIXED)))  # a skill loaded after the shot

    def test_a_shot_that_does_not_count(self):
        self.assertIsNotNone(self.run_hook(*shot(), OWNER, says(FIXED)))  # an earlier turn's
        self.assertIsNotNone(self.run_hook(OWNER, *shot(error=True), says(FIXED)))  # refused
        self.assertIsNotNone(self.run_hook(OWNER, *shot("notes.md"), says(FIXED)))  # not a picture

    def test_last_message_not_yet_in_the_transcript(self):
        self.assertIsNotNone(self.run_hook(OWNER, last_assistant_message=FIXED))

    def test_text_that_names_no_item_passes(self):
        for text in ("**Відкрий:** [пісочниця](x)", "Дописати це до правила про «Беру айтем»?",
                     "**Як буде:**\n\n> **Скіпаю:** потім", "```\n**Скіпаю:** потім\n```"):
            with self.subTest(text=text):
                self.assertIsNone(self.run_hook(OWNER, says(text)))

    def test_other_session_kinds_pass(self):
        for title in ("L: Zhratva", "M: Design", "Discuss: Design: екрани", ""):
            with self.subTest(title=title):
                self.assertIsNone(self.run_hook(OWNER, says(FIXED), title=title))

    def test_sent_back_once_and_errors_pass(self):
        self.assertIsNone(self.run_hook(OWNER, says(FIXED), stop_hook_active=True))
        self.assertIsNone(self.run_hook(raw=b"not json"))
        self.assertIsNone(self.run_hook(raw=b'{"transcript_path": "missing.jsonl"}'))


if __name__ == "__main__":
    unittest.main()
