import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
SCRIPT = PLUGIN / "hooks" / "word-caps.py"
_spec = importlib.util.spec_from_file_location("word_caps", SCRIPT)
caps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(caps)

OWNER = {"type": "user", "turnOrigin": "human", "origin": {"kind": "human"},
         "message": {"role": "user", "content": "Як там?"}}
PEER = {"type": "user", "isMeta": True, "turnOrigin": "peer", "origin": {"kind": "peer"},
        "message": {"role": "user", "content": "ГОТОВО - ..."}}

LONG_ITEM = "- " + " ".join(["слово"] * 16)
GOOD_REPORT = """- Хук тепер рахує слова в пунктах і реченнях відповіді.
- Рядок про підрахунок слів прибрано з правил."""
QUESTIONS = """**Відкриті питання**

1. Лишаємо хук м'яким, без повтору відповіді? (власник не бачить дублів)
   Рекомендую: так - так само працює хук форми Lead."""


def run(entries, extra=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "t.jsonl"
        path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
        call = {"transcript_path": str(path), **(extra or {})}
        out = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT)], input=json.dumps(call).encode(),
                             capture_output=True, timeout=30)
        text = out.stdout.decode("utf-8").strip()
        return json.loads(text) if text else None


def reply(text):
    return {"type": "assistant", "message": {"id": "m1", "role": "assistant", "content": [{"type": "text", "text": text}]}}


def title(name):
    return {"type": "custom-title", "customTitle": name}


class CapsTest(unittest.TestCase):
    def test_long_item_refused(self):
        self.assertIn("16 слів", caps.caps_problem(LONG_ITEM))

    def test_good_report_and_questions_pass(self):
        self.assertIsNone(caps.caps_problem(GOOD_REPORT + "\n\n" + QUESTIONS))

    def test_long_bracket_and_advice(self):
        self.assertIn("дужки", caps.caps_problem("**Відкриті питання**\n\n1. Робимо? (" + "а " * 7 + ")"))
        self.assertIn("Рекомендую", caps.caps_problem("1. Робимо?\n   Рекомендую: так - " + "б " * 13))

    def test_long_sentence_and_many_sentences(self):
        self.assertIn("речення", caps.caps_problem(" ".join(["слово"] * 16) + "."))
        self.assertIn("6 речень", caps.caps_problem("Раз. Два. Три. Чотири. Пять. Шість."))

    def test_path_is_one_word(self):
        self.assertIsNone(caps.caps_problem("- Зміни в plugins/dev-kit/hooks/word-caps.py і tools/tests."))

    def test_code_quote_table_launch_skipped(self):
        text = ("```\n" + LONG_ITEM + "\n```\n\n> " + "x " * 30 + "\n\n| " + "y " * 30 + "|\n\n"
                "помічник: dev-kit:coder · модель: opus · reasoning: low · скіл: немає")
        self.assertIsNone(caps.caps_problem(text))


class HookTest(unittest.TestCase):
    def test_owner_turn_refused(self):
        out = run([title("M: Хук"), OWNER, reply(LONG_ITEM)])
        self.assertEqual(out["decision"], "block")

    def test_good_reply_passes(self):
        self.assertIsNone(run([title("M: Хук"), OWNER, reply(GOOD_REPORT)]))

    def test_retry_passes(self):
        self.assertIsNone(run([OWNER, reply(LONG_ITEM)], {"stop_hook_active": True}))

    def test_lead_event_turn_and_retro_skipped(self):
        self.assertIsNone(run([title("L: Kit"), PEER, reply(LONG_ITEM)]))
        self.assertIsNone(run([title("Retro: Kit"), OWNER, reply(LONG_ITEM)]))
        self.assertEqual(run([title("L: Kit"), OWNER, reply(LONG_ITEM)])["decision"], "block")

    def test_lead_template_skipped(self):
        status = "**Статуси сесій**\n\n- ще працюють: " + ", ".join(f"«M: Сесія {n}»" for n in range(9))
        self.assertIsNone(run([title("L: Kit"), OWNER, reply(status)]))


if __name__ == "__main__":
    unittest.main()
