import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
SCRIPT = PLUGIN / "hooks" / "lead-reply-form.py"

PEER = {"type": "user", "isMeta": True, "turnOrigin": "peer",
        "origin": {"kind": "peer", "name": "M: Пошук"},
        "message": {"role": "user", "content": "Another Claude session sent a message:\nГОТОВО - ..."}}
OWNER = {"type": "user", "turnOrigin": "human", "origin": {"kind": "human"},
         "message": {"role": "user", "content": "Так"}}
TASK = {"type": "user", "turnOrigin": "task_notification", "origin": {"kind": "task-notification"},
        "message": {"role": "user", "content": "<task-notification>..."}}
TIMER = {"type": "user", "isMeta": True, "turnOrigin": "scheduled",
         "message": {"role": "user", "content": "Reminder for the owner: ..."}}

WINDOW_STATUS = """**Статуси сесій**

- чекає на тебе - «M: Тести хуків» (дозвіл на запис у main)
- ще працюють: «M: Пошук у журналі», «M: Нові іконки»"""

WINDOW_ITEMS = """*M: Тести хуків*
1. ❗ Дозволити запис у main? (інакше тести стоять)
   Рекомендую: так - запис лише у тестову гілку.

*M: Меню налаштувань*
2. Запустити нову сесію «M: Меню налаштувань»? (з'явиться екран налаштувань)
   Рекомендую: так - від тебе нічого не треба."""

# The question window: two items, the counter line, the closing question.
WINDOW = f"""{WINDOW_STATUS}

**Відкриті питання**

{WINDOW_ITEMS}

і ще 24 питання

Приймаєш мої поради до обох?"""

# Two sub-sections: the Lead's own question and a session's, numbered through the block.
TWO_SUBSECTIONS = """**Відкриті питання**

*Lead*
1. Запустити нову сесію «M: Меню налаштувань»? (з'явиться екран налаштувань)
   Рекомендую: так - від тебе нічого не треба.

*M: Тести хуків*
2. Дозволити запис у main? (інакше тести стоять)
   Рекомендую: так - запис лише у тестову гілку.

Приймаєш мої поради до обох?"""

# A window with one item: that item is the last thing, no closing line.
SINGLE = """**Статуси сесій**

- чекає на тебе - «M: Тести хуків» (дозвіл на запис у main)

**Відкриті питання**

*M: Тести хуків*
Дозволити запис у main? (інакше тести стоять)
Рекомендую: так - запис лише у тестову гілку."""

PROJECT_STATE = """**Статуси сесій**

- готово - «M: Відкриті пункти каталогу продуктів»

**Стан проєкту**

Каталог продуктів закінчено: пошук і фільтри працюють. Далі за планом - кошик.

**Відкриті питання**

*Lead*
Запустити нову сесію «M: Кошик»? (з'явиться кошик у застосунку)
Рекомендую: так - від тебе нічого не треба."""

LAUNCH = "помічник: dev-kit:question-reader · модель: haiku · reasoning: стандартний · скіл: немає"

# A window with only resolved items: one line each, no recommendation.
RESOLVED = """**Відкриті питання**

✅ Вирішено: «Нові іконки» закрито.
✅ Вирішено: гілки видалено."""

EXCEPTIONS = [
    "",
    "Зараз нічого не працює і нічого не чекає на тебе.",
    "Без змін...",
    "Без змін.\nПриймаєш мої поради до обох?",
    "Без змін.\nПриймаєш мою пораду?",
    "Відкрий сесію «Discuss: Нова тема» і говори там.",
    "Відкрий сесію «Обговорення: Нова тема» і говори там.",  # Edge: the old title, a lead that has not restarted yet
    "Тест пушу: напиши + і одразу закрий застосунок. Через 5 секунд прийде пуш «Тест 3 · 21:40».",
    "Пуш «Тест 3» надіслано. Прийшов? + або -",
    "⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (КАСТОМНИЙ КОМПАКТ)",
    "⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (ОНОВЛЕННЯ ІНСТРУМЕНТІВ)",
    WINDOW, TWO_SUBSECTIONS, SINGLE, PROJECT_STATE, RESOLVED,
    WINDOW.replace("*M: Тести хуків*", "✅ Вирішено: «Нові іконки» закрито.\n\n*M: Тести хуків*", 1),  # resolved lines above the sub-sections
    LAUNCH,  # Edge: the transcript does not hold the turn's last message yet
    LAUNCH + "\n\n" + WINDOW,
    "сесія: M: Пошук · модель: opus · reasoning: medium · скіл: dev-kit:manager\n" + SINGLE,
    WINDOW_STATUS + "\n\nГлянь у сповіщення Claude на телефоні: є пуш о 17:27? + або -",
]

BAD = [
    LAUNCH + "\n\nПеревіряю питання.",  # Edge: only the launch line is let through
    "помічник: читає питання",  # Edge: not a launch line
    "Без змін... Чекаю на «M: Пошук».",  # Edge: the no-change line takes nothing after it
    "Без змін.",  # Edge: one dot needs the closing question under it
    "Без змін...\nПриймаєш мою пораду?",  # Edge: three dots take no question
    "Без змін. Приймаєш мою пораду?",  # Edge: two lines, not one
    "Без змін.\nЧекаю на «M: Пошук».\nПриймаєш мої поради до обох?",
    "Без змін.\nПриймаєш мої поради до обох?\n\nЧекаю на «M: Пошук».",
    "Сесія працює.\n\nБез змін.\nПриймаєш мою пораду?",
    "Без змін.\nПриймаєш мою пораду?\n\n" + SINGLE,
    "Без змін.\nВидалити гілки?",  # Edge: only the fixed closing questions
    "Без змін",  # Edge: without the three dots it is free text
    "Прийняв. Чекаю на відповідь сесії.",
    "Прийняв.\n\n" + WINDOW,
    WINDOW + "\n\nПеревірю ще раз за 10 хвилин.",
    WINDOW.replace("Приймаєш мої поради до обох?", "Сесія «M: Пошук» застрягла, я її перезапущу.\n\nПриймаєш мої поради до обох?")
    .replace("\n\nПриймаєш", "\n\nЩе одна примітка.\n\nПриймаєш"),
    """**Статуси сесій**

- ще працюють: «M: Нові іконки»

Злиття не вдалося через конфлікт, розберу сам.

**Відкриті питання**

*M: Тести хуків*
Дозволити запис у main? (інакше тести стоять)
Рекомендую: так - запис лише у тестову гілку.""",
    # Edge: the old full-list titles no longer exist; a Lead that has not restarted gets the note.
    "**Питання сесій**\n\n" + WINDOW_ITEMS,
    "**Питання без відповіді**\n\n" + WINDOW_ITEMS,  # Edge: the window's old title is no longer a block title
]


def assistant(text, msg_id="m1"):
    return {"type": "assistant", "message": {"id": msg_id, "role": "assistant", "stop_reason": "end_turn",
                                             "content": [{"type": "text", "text": text}]}}


class LeadReplyFormTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_reply_to_a_waiting_owner_question_is_not_checked(self):
        """The owner asked, the Lead waited on a subagent with no reply yet: the subagent's turn answers the owner."""
        self.assertIsNone(self.run_hook("L: Zhratva", TASK, "### Чому картка зверху\n\nТак задумано.", answered=False))
        self.assertIsNotNone(self.run_hook("L: Zhratva", TASK, "### Чому картка зверху\n\nТак задумано."))

    def run_hook(self, title, trigger, text, active=False, raw=None, answered=True):
        path = self.tmp / "t.jsonl"
        earlier = assistant("old", "m0") if answered else {"type": "assistant", "message": {
            "id": "m0", "role": "assistant", "stop_reason": "end_turn", "content": [{"type": "thinking"}]}}
        entries = [{"type": "custom-title", "customTitle": title}, OWNER, earlier, trigger,
                   {"type": "assistant", "message": {"id": "m1", "role": "assistant",
                                                     "content": [{"type": "thinking", "thinking": "x"}]}}]
        if text:
            entries.append(assistant(text))
        path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
        call = raw if raw is not None else json.dumps({"session_id": "s", "transcript_path": str(path),
                                                       "stop_hook_active": active, "hook_event_name": "Stop"})
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=call.encode("utf-8"),
                              capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        out = done.stdout.decode("utf-8").strip()
        return json.loads(out) if out else None

    def test_every_named_exception_passes(self):
        for text in EXCEPTIONS:
            for trigger in (PEER, TASK, TIMER):
                with self.subTest(text=text[:40], trigger=trigger["turnOrigin"]):
                    self.assertIsNone(self.run_hook("L: Zhratva", trigger, text))

    def test_free_text_beside_blocks_is_flagged(self):
        for text in BAD:
            with self.subTest(text=text[:40]):
                out = self.run_hook("L: Zhratva", PEER, text)
                self.assertIsNotNone(out)
                self.assertEqual(out["decision"], "block")
                self.assertIn("не надсилай її знову", out["reason"])

    def test_owner_turn_is_not_checked(self):
        self.assertIsNone(self.run_hook("L: Zhratva", OWNER, BAD[0]))

    def test_other_sessions_are_not_checked(self):
        for title in ("M: Пошук", "C: Пошук", "Discuss: Тема", "Обговорення: Тема", ""):
            with self.subTest(title=title):
                self.assertIsNone(self.run_hook(title, PEER, BAD[0]))

    def test_old_lead_title_is_still_checked(self):
        """Edge: a lead that runs under «P: » (not yet restarted as «L: ») keeps its message form checked."""
        out = self.run_hook("P: Zhratva", PEER, BAD[0])
        self.assertIsNotNone(out)
        self.assertEqual(out["decision"], "block")
        self.assertIn("Lead", out["reason"])
        self.assertNotIn("керівник", out["reason"])

    def test_no_second_block_in_a_row(self):
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0], active=True))

    def test_broken_input_never_blocks(self):
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0], raw="not json"))
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0],
                                        raw=json.dumps({"transcript_path": str(self.tmp / "missing.jsonl")})))


if __name__ == "__main__":
    unittest.main()
