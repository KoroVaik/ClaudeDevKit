import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "hooks" / "message-form.py"
SPEC = importlib.util.spec_from_file_location("message_form", SCRIPT)
mf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mf)


def run(tool_input):
    call = {"tool_name": "SendMessage", "tool_input": tool_input}
    done = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call, ensure_ascii=False).encode("utf-8"),
                          capture_output=True, check=True)
    out = done.stdout.decode("utf-8").strip()
    return json.loads(out) if out else None


class MessageFormTests(unittest.TestCase):
    def test_kinds_come_from_messages_md(self):
        words = mf.kinds()
        for word in ("ГОТОВО", "ЗАКРИТО", "ВЛАСНИК ВІДПОВІВ", "ДОРУЧЕННЯ", "ВКАЗІВКА"):
            self.assertIn(word, words)
        self.assertLess(words.index("ВЛАСНИК ВІДПОВІВ"), words.index("ГОТОВО"))

    def test_kind_word_with_text_passes(self):
        words = mf.kinds()
        self.assertIsNone(mf.problem("ГОТОВО - зроблено\nрезультат\nнічого", words))
        self.assertIsNone(mf.problem("ВЛАСНИК ВІДПОВІВ - «так»", words))
        self.assertIsNone(mf.problem("ЧЕКАЮ - мало пам'яті, повтор о 14:30", words))
        self.assertIsNone(mf.problem("ПРОДОВЖУЮ", words))

    def test_missing_kind_word_is_refused(self):
        words = mf.kinds()
        self.assertIn("kind word", mf.problem("Редактор вільний?", words))
        self.assertIn("kind word", mf.problem("ГОТОВОСТІ немає", words))
        self.assertIn("kind word", mf.problem("готово - зроблено", words))

    def test_bare_ack_is_refused(self):
        words = mf.kinds()
        for ack in ("ВІДПОВІДЬ - ок", "ВІДПОВІДЬ - Прийняв.", "ВІДПОВІДЬ - OK!", "ВІДПОВІДЬ - +", "ВІДПОВІДЬ: дякую",
                    "ВІДПОВІДЬ — зрозумів"):
            self.assertIn("bare ack", mf.problem(ack, words), ack)
        self.assertIsNone(mf.problem("ВІДПОВІДЬ - ок, зливаю гілку після тестів", words))

    def test_only_named_sessions_are_checked(self):
        self.assertTrue(mf.checked("L: Zhratva"))
        self.assertTrue(mf.checked("M: Кошик"))
        self.assertFalse(mf.checked("a7ec54001f4388df6"))
        self.assertFalse(mf.checked("uds:/tmp/pipe"))
        self.assertFalse(mf.checked(""))

    def test_hook_denies_with_reason_and_reads_cyrillic(self):
        out = run({"to": "L: ClaudeDevKit", "message": "ВІДПОВІДЬ - прийнято"})
        self.assertEqual("deny", out["hookSpecificOutput"]["permissionDecision"])
        self.assertIn("прийнято", out["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(run({"to": "L: ClaudeDevKit", "message": "ПИТАННЯ - зливати гілку?"}))
        self.assertIsNone(run({"to": "a7ec54001f4388df6", "message": "ок"}))
        self.assertIsNone(run({"to": "L: X", "message": {"type": "shutdown_request"}}))


if __name__ == "__main__":
    unittest.main()
