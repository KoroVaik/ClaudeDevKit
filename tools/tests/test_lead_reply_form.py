from datetime import datetime
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import owner_values

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
SCRIPT = PLUGIN / "hooks" / "lead-reply-form.py"
sys.path.insert(0, str(PLUGIN / "scripts"))
import unchanged_line  # noqa: E402

PEER = {"type": "user", "isMeta": True, "turnOrigin": "peer",
        "origin": {"kind": "peer", "name": "M: Пошук"},
        "message": {"role": "user", "content": "Another Claude session sent a message:\nГОТОВО - ..."}}
OWNER = {"type": "user", "turnOrigin": "human", "origin": {"kind": "human"},
         "message": {"role": "user", "content": "Так"}}
TASK = {"type": "user", "turnOrigin": "task_notification", "origin": {"kind": "task-notification"},
        "message": {"role": "user", "content": "<task-notification>..."}}
TIMER = {"type": "user", "isMeta": True, "turnOrigin": "scheduled",
         "message": {"role": "user", "content": "Reminder for the owner: ..."}}

# The Lead's list lines in the one template of service lines (docs/features/one-look-for-service-lines.md), with or
# without the list mark.
WINDOW_STATUS = """**Статуси сесій:** на 14:05

- **Чекає на тебе:** «M: Тести хуків» - дозвіл на запис у main
**Працює:** «M: Пошук у журналі» - пошук (~15 хв)
- **Працює:** «M: Нові іконки» - іконки (~2 год: тести довші)"""

WINDOW_ITEMS = """*M: Тести хуків*
1. ❗ Дозволити запис у main? (інакше тести стоять)
   (бо запис лише у тестову гілку)

*M: Меню налаштувань*
2. Запустити нову сесію «M: Меню налаштувань»? (з'явиться екран налаштувань)
   (бо від тебе нічого не треба)"""

# The question window: two items, the counter line, the closing question.
WINDOW = f"""{WINDOW_STATUS}

**Раджу погодитись:**

{WINDOW_ITEMS}

і ще 24 питання

Приймаєш мої поради до обох?"""

# The same window with the count line, which counts the whole queue (agent-kit's rules, "The count line").
COUNT = "**Чекаю на тебе (26!):** приймаєш мої 2 поради? Ще 24 питання в черзі."
COUNT_WINDOW = WINDOW.replace("і ще 24 питання\n\nПриймаєш мої поради до обох?", COUNT)

# Two sub-sections: the Lead's own question and a session's, numbered through the block; a mixed list.
TWO_SUBSECTIONS = """**Питання:** на 14:05

*Lead*
1. Запустити нову сесію «M: Меню налаштувань»? (з'явиться екран налаштувань)
   (раджу так, бо від тебе нічого не треба)

*M: Тести хуків*
2. Яку гілку брати для тестів?

Приймаєш мої поради до обох?"""

# A window with one item: that item is the last thing, no closing line.
SINGLE = """**Статуси сесій:** на 14:05

**Чекає на тебе:** «M: Тести хуків» - дозвіл на запис у main

**Раджу погодитись:**

*M: Тести хуків*
Дозволити запис у main? (інакше тести стоять)
(бо запис лише у тестову гілку)"""

PROJECT_STATE = """**Статуси сесій:** на 14:05

**Готово:** «M: Відкриті пункти каталогу продуктів» - злито

**Стан проєкту:**

Каталог продуктів закінчено: пошук і фільтри працюють. Далі за планом - кошик.

**Раджу погодитись:**

*Lead*
Запустити нову сесію «M: Кошик»? (з'явиться кошик у застосунку)
(бо від тебе нічого не треба)"""

LAUNCH = "**Помічник:** question-reader · haiku - читає питання (~2 хв)"

# A window with only resolved items: one line each, no advice.
RESOLVED = """**Питання:** на 14:05

**Вирішено:** «Нові іконки» - закрито
**Вирішено:** гілки - видалено"""

DOT = r"$\color{D9A05B}{\bullet}$ "
DOT_WINDOW = (DOT + "**Виріши (2):**\n\n1. Дозволити запис у main? (інакше тести стоять)\n   (раджу так, бо запис лише у тестову гілку)\n"
              "2. Запустити «M: Меню»?")
# One item: the asking session stands above the dot line.
# The question form with a topic and a story, each question its own dot line.
STORY_WINDOW = (DOT + "**1!. Запис у main:** «M: Тести хуків» стоїть. Дозволити запис?\n\n"
                + DOT + "**2. Старі гілки:** 12 гілок уже в main. Видалити їх?")
DOT_ONE = "*M: Тести хуків*\n\n" + DOT + "**Виріши:** Дозволити запис у main? (інакше тести стоять)\n(раджу так, бо запис лише у тестову гілку)"


def grey(text):
    return r"$\color{5F6875}{\small\textsf{" + text + "}}$"


EXCEPTIONS = [
    "",
    "**Без змін:** нічого не працює і не чекає на тебе",
    "**Без змін:**",
    "**Без змін:** з 14:05",  # Edge: the transcript dates nothing, so any time passes
    "**Чекаю на тебе:** відповідь на 1 питання (з 14:05)",  # Edge: the transcript dates nothing, so any waiting line passes
    "**Чекаю на тебе:** відповідь на 2 питання (з 14:05)\nПриймаєш мої поради до обох?",
    "**Відкрий:** «Discuss: Нова тема» - там обговориш усе по задачі",
    "**Відкрий:** «Interaction: Тест входу» - там пройдемо вхід",  # Flow: the launch line of an owner-test session
    "**Тест пушу:** напиши + і одразу закрий застосунок. Через 5 секунд прийде пуш «Тест 3 · 21:40».",
    "**Злито:** «M: Значок відгуку» - значок у main",  # Rule: the one-line merge note of a ГОТОВО during the owner's talk
    "Пуш «Тест 3» надіслано. Прийшов? + або -",
    "**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)",  # Rule: the last line of a paused session
    "> І як сесія вирішила проблему?\n\n**Працює:** шукаю відповідь у записах помічників (~8 хв)",  # Rule: his message, not answered yet after a compact
    "> І як сесія вирішила проблему?\n\n**Працює:** шукаю відповідь у записах помічників (~8 хв)\n\n" + COUNT,
    "> І як сесія вирішила проблему?\n\n**Відповідь:** через новий запис",  # Rule: the answer itself, on an event turn
    "> І як сесія вирішила проблему?\n\n" + COUNT_WINDOW,
    "**Waiting on you (1):** the colour - yes or no?\n\n**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)",
    COUNT + "\n\n**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)",  # Rule: with a question open
    "**Перезапуск:** кастомний компакт - через 30 сек",
    "**Перезапуск:** оновлення інструментів - через 30 сек",
    "**Обговорення закрито:** будову запускає Lead",
    COUNT_WINDOW, COUNT_WINDOW.replace("\n\n" + COUNT, "\n" + COUNT),
    SINGLE + "\n\n**Чекаю на тебе (1):** приймаєш мою пораду?",
    COUNT + " (з 14:05)",  # Edge: the transcript dates nothing, so any count line passes
    "**Помилка:** посилання вигадане.\nПричина: сесії немає у списку.\n\n" + COUNT_WINDOW,  # Rule: an admitted mistake opens it
    "**Готово:** злито\n\n**Помилка:** посилання вигадане, бо я його не перевірив\n\n" + COUNT_WINDOW,
    COUNT_WINDOW.replace("Чекаю на тебе (26!)", "Працюю далі, коли зможеш (26)"),  # Edge: the wrong label for a Lead is no reason to send a window back
    WINDOW, TWO_SUBSECTIONS, SINGLE, PROJECT_STATE, RESOLVED,
    # Rule: a step the owner may do is one plain line of the status list, alone in it too
    "**Статуси сесій:** на 14:05\n\n- **Можна зробити:** 4 нові картки в «Перевірці» - до того 4 правила діють не повністю",
    SINGLE.replace("\n\n**Раджу", "\n- **Можна зробити:** 4 нові картки в «Перевірці» - до того 4 правила діють не повністю\n\n**Раджу"),
    WINDOW.replace("*M: Тести хуків*", "**Вирішено:** «Нові іконки» - закрито\n\n*M: Тести хуків*", 1),  # resolved lines above the sub-sections
    WINDOW.replace("**Раджу погодитись:**", "**Питання:**").replace("(бо ", "(раджу так, бо "),  # Rule: the mixed title
    LAUNCH,  # Edge: the transcript does not hold the turn's last message yet
    LAUNCH + "\n\n" + WINDOW,
    "**Помічник:** готує гру (~7 хв)\n\n" + WINDOW,  # Rule: the short launch line beside a long reply
    "**Висновок:** А читається легше. Б тісний.\n\n" + WINDOW,  # Rule: one conclusion under a set of pictures
    "**Готово:** зразки\n\n**Висновок:** А читається легше.\n\n" + WINDOW,
    "**Помічник:** reviewer · sonnet · reasoning **high** - перевіряє план (~5 хв)\n\n" + WINDOW,
    "**Запущено:** «M: Пошук» · opus - пошук у журналі\n" + SINGLE,
    "помічник: dev-kit:reviewer · модель: sonnet · reasoning: стандартний · скіл: немає\n\n" + WINDOW,  # Edge: an old launch line is still left out
    WINDOW_STATUS + "\n\nГлянь у сповіщення Claude на телефоні: є пуш о 17:27? + або -",
    # Rule: the look of chat text: dot lines ask, grey lines tell service news
    WINDOW_STATUS + "\n\n" + DOT_WINDOW, DOT_WINDOW, DOT_ONE, WINDOW_STATUS + "\n\n" + DOT_ONE,
    WINDOW_STATUS + "\n\n" + DOT + "**Виріши (2!):**\n\n" + WINDOW_ITEMS + "\n\n" + DOT + "**Чекаю на тебе (26!):** ще 24 питання в черзі",
    "**Готово:** злито.\n\n" + DOT + "**Зроби:** вхід - Chrome\n(напиши \"+\", коли готово)\n\n" + WINDOW_STATUS + "\n\n" + DOT_ONE,
"**Готово:** злито.\n\n" + DOT_WINDOW + "\n\n" + grey("Працює: «M: X» - меню (5 хв)"),
    "**Помилка:** посилання вигадане.\n\n**Причина:** не перевірив.\n\n" + DOT_WINDOW,
    # Rule: the changed-rule line stands alone or among the first lines, before or after the others
    "**Правило змінено:** відповіді коротші. Не подобається - напиши «поверни».",
    "**Правило змінено:** відповіді коротші. Не подобається - напиши «поверни».\n\n" + DOT_WINDOW,
    "**Готово:** злито\n**Правило не змінено:** межа вже є.\n\n" + DOT_WINDOW,
    "**Готово:** злито\n\n**Повернуто:** коротші відповіді\n\n" + DOT_WINDOW,
    grey("Без змін: з 14:05"), grey("Злито: «M: X» - меню в main"), grey("Перезапуск: кастомний компакт - через 30 сек"),
    grey("Помічник: reviewer, sonnet - перевіряє план (5 хв)") + "\n\n" + WINDOW, DOT + COUNT + " (з 14:05)",
    "> І як сесія вирішила проблему?\n\n" + grey("Працює: шукаю відповідь (8 хв)"),
    STORY_WINDOW, WINDOW_STATUS + "\n\n" + STORY_WINDOW + "\n\n" + DOT + "**Чекаю на тебе (26!):** ще 24 питання в черзі",
    # Rule: running work has no label
    grey("Перевірка плану (5 хв)") + "\n\n" + STORY_WINDOW, STORY_WINDOW + "\n\n" + grey("Меню (5 хв)"),
    "> І як сесія вирішила проблему?\n\n" + grey("Шукаю відповідь (8 хв)"),
    "> І як сесія вирішила проблему?\n\n" + grey("Шукаю відповідь (8 хв)") + "\n\n" + DOT + COUNT,
    grey("Без змін: нічого не чекає на тебе"), grey("Злито: меню в main"), grey("Перезапуск: кастомний компакт (30 с)"),
    grey("Компакт: 345 тис. токенів (30 с)"), grey("Compact: 345k tokens (30 s)"), grey("Компакт: за 30 с"),
]

BAD = [
    "Прийняв.\n\n" + DOT_WINDOW, DOT_WINDOW + "\n\nПеревірю ще раз за 10 хвилин.",  # Edge: free text beside dot lines
    grey("Працює: шукаю відповідь (8 хв)"),  # Edge: no quote above it
    LAUNCH + "\n\nПеревіряю питання.",  # Edge: only the launch line is let through
    "**Помічник:** " + "читає питання " * 8,  # Edge: too long for the short launch line and names no model
    "**Висновок:** А читається легше.\n\nЩе текст.\n\n" + WINDOW,  # Edge: only the conclusion itself is let through
    "**Висновок:** А читається легше.\nЩе текст.\n\n" + WINDOW,
    "**Без змін:** з 14:05 Чекаю на «M: Пошук».",  # Edge: the no-change line takes nothing after it
    "**Без змін:**\nПриймаєш мої поради до обох?",  # Edge: only the waiting line takes the closing question
    "**Без змін:** з 14:05\nПриймаєш мої поради до обох?",
    "**Без змін:**\nЧекаю на «M: Пошук».",
    "Сесія працює.\n\n**Без змін:**",
    COUNT_WINDOW + "\n\nПеревірю ще раз за 10 хвилин.",  # Edge: the count line is the last line
    "Прийняв.\n\n" + COUNT,
    "> І як сесія вирішила проблему?\n\n**Працює:** шукаю відповідь у записах помічників (~8 хв)\n\nЩе текст.",
    "> І як?\n\nЩе шукаю.",
    "**Працює:** шукаю відповідь (~8 хв)",  # Edge: no quote above it
    COUNT + " (з 14:05)\nЧекаю на «M: Пошук».",
    "**Без змін:** з 9:30",  # Edge: two-digit hours only
    "**Чекаю на тебе:** відповідь на 2 питання (з 14:05) Приймаєш мої поради до обох?",  # Edge: two lines, not one
    "**Чекаю на тебе:** відповідь на 1 питання (з 14:05)\nЧекаю на «M: Пошук».",
    "Прийняв. Чекаю на відповідь сесії.",
    "Прийняв.\n\n" + WINDOW,
    WINDOW + "\n\nПеревірю ще раз за 10 хвилин.",
    WINDOW.replace("Приймаєш мої поради до обох?", "Сесія «M: Пошук» застрягла, я її перезапущу.\n\nПриймаєш мої поради до обох?")
    .replace("\n\nПриймаєш", "\n\nЩе одна примітка.\n\nПриймаєш"),
    """**Статуси сесій:** на 14:05

**Працює:** «M: Нові іконки» - іконки (~10 хв)

Злиття не вдалося через конфлікт, розберу сам.

**Раджу погодитись:**

*M: Тести хуків*
Дозволити запис у main? (інакше тести стоять)
(бо запис лише у тестову гілку)""",
    "**Питання сесій:**\n\n" + WINDOW_ITEMS,  # Edge: not a block title
    # Edge: the old forms are refused now (docs/features/one-look-for-service-lines.md).
    "Без змін...",
    "Без змін з 14:05...",
    "Чекаю на твою відповідь на 1 питання (з 14:05).",
    "Зараз нічого не працює і нічого не чекає на тебе.",
    "Відкрий сесію «Discuss: Нова тема» і говори там.",
    "Тест пушу: напиши + і одразу закрий застосунок.",
    "Злито: M: Значок відгуку",
    "⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (КАСТОМНИЙ КОМПАКТ)",
    "Обговорення закрите, будову запускає Lead.",
    SINGLE.replace("**Статуси сесій:** на 14:05", "**Статуси сесій** (14:05)"),  # old title and time
    SINGLE.replace("**Статуси сесій:** на 14:05", "**Статуси сесій:** (14:05)"),  # old time in brackets
    SINGLE.replace("**Раджу погодитись:**", "**Відкриті питання**"),  # old window title
    SINGLE.replace("(бо запис лише у тестову гілку)", "Рекомендую: так - запис лише у тестову гілку."),  # old advice
    SINGLE.replace("**Чекає на тебе:** «M: Тести хуків» - дозвіл на запис у main",
                   "- чекає на тебе - «M: Тести хуків» (дозвіл на запис у main)"),  # old list line
    SINGLE.replace("**Чекає на тебе:** «M: Тести хуків» - дозвіл на запис у main",
                   "- працює - «M: Тести» (лишилось ~15 хв)"),
    SINGLE.replace("**Чекає на тебе:** «M: Тести хуків» - дозвіл на запис у main",
                   "**Працює:** «M: Тести» - тести (лишилось ~15 хв)"),  # Edge: time left without «лишилось»
    RESOLVED.replace("**Вирішено:** гілки - видалено", "✅ Вирішено: гілки видалено."),
]


def assistant(text, msg_id="m1"):
    return {"type": "assistant", "message": {"id": msg_id, "role": "assistant", "stop_reason": "end_turn",
                                             "content": [{"type": "text", "text": text}]}}


class LeadReplyFormTests(unittest.TestCase):
    def setUp(self):
        owner_values.use_owner(self)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def now(self):
        import datetime
        return datetime.datetime.now().strftime("%H:%M")

    def test_nudge_bans_a_waiting_line(self):
        text = owner_values.FIXTURE.read_text(encoding="utf-8")  # the nudge text lives in the user's values
        self.assertIn("жодного іншого рядка про очікування чи стан («чекаю на сесію...»", text)

    def test_reply_to_a_waiting_owner_question_is_not_checked(self):
        """The owner asked, the Lead waited on a subagent with no reply yet: the subagent's turn answers the owner."""
        self.assertIsNone(self.run_hook("L: Zhratva", TASK, "### Чому картка зверху\n\nТак задумано.", answered=False))
        self.assertIsNotNone(self.run_hook("L: Zhratva", TASK, "### Чому картка зверху\n\nТак задумано."))

    def run_hook(self, title, trigger, text, active=False, raw=None, answered=True, last=None):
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
                                                       "stop_hook_active": active, "hook_event_name": "Stop",
                                                       "last_assistant_message": last})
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

    # protects: Flow - lines the Lead's own rules prescribe
    def test_prescribed_lines_pass(self):
        for text in ("**Відкрий:** [«Discuss: Меню»](https://claude.ai/code/x) - там обговориш усе по задачі",
                     "**Пуш:** надіслано (16:07)", "**Від PC Service:** перезапустити застосунок",
                     "**Від «Discuss: Меню»:** додати кнопку"):
            with self.subTest(text=text):
                self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))

    # protects: Rule - the alarm line of an expiring limit reset stands above any reply and hides no miss
    def test_the_alarm_line_above_a_reply_is_left_out_of_the_check(self):
        alarm = "🚨 РЕЗЕТ ЗГОРИТЬ ЗАВТРА О 08:59. НАТИСНИ: САЙТ CLAUDE, НАЛАШТУВАННЯ, ВИКОРИСТАННЯ\n\n"
        for text in ("**Без змін:**", "> Що там?\n\n**Працює:** шукаю відповідь (~2 хв)", f"**Статуси сесій:** на {self.now()}\n\n**Працює:** «M: X» - меню (~15 хв)"):
            with self.subTest(text=text[:20]):
                self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))
                self.assertIsNone(self.run_hook("L: Zhratva", PEER, alarm + text))
        self.assertIsNotNone(self.run_hook("L: Zhratva", PEER, alarm + "Working as planned, nothing to change."))

    # protects: Edge - the transcript may not hold the last message yet; the hook gets it with the call
    def test_last_message_missing_in_the_transcript_is_checked(self):
        self.assertIsNotNone(self.run_hook("L: Zhratva", PEER, "", last="Working as planned, nothing to change."))
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, "", last="**Без змін:**"))
        whole = "**Готово:** копія запущена\n\n**Статуси сесій:** на 14:05\n\n**Працює:** «M: Х» - пошук (~10 хв)"
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, whole.split("\n")[0], last=whole.replace("14:05", self.now())))

    # protects: Edge - `dev-kit-sessions unchanged` run after the turn's own restart line dates the forced line by it
    def test_forced_line_after_the_turns_own_restart_line(self):
        import datetime as dt
        path = self.tmp / "restart.jsonl"
        def at(entry, stamp):
            return dict(entry, timestamp=stamp)
        def local(stamp):
            return dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().strftime("%H:%M")
        old, restart, last = "2026-12-13T23:16:00Z", "2026-12-13T23:21:00Z", "2026-12-13T23:21:30Z"
        for said, passes in ((local(restart), True), (local(old), True), (local("2026-12-13T22:00:00Z"), False)):
            entries = [{"type": "custom-title", "customTitle": "L: Zhratva"}, OWNER,
                       at(assistant("**Готово:** меню", "m0"), old), PEER,
                       at(assistant("**Перезапуск:** оновлення інструментів - через 30 сек", "m1"), restart),
                       at(assistant(f"**Без змін:** з {said}", "m2"), last)]
            path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
            call = json.dumps({"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"})
            with self.subTest(said=said):
                out = self.run_hook("L: Zhratva", PEER, "", raw=call)
                self.assertEqual(passes, out is None)

    def test_free_text_beside_blocks_is_flagged(self):
        for text in BAD:
            with self.subTest(text=text[:40]):
                out = self.run_hook("L: Zhratva", PEER, text)
                self.assertIsNotNone(out)
                self.assertEqual(out["decision"], "block")
                self.assertIn("не надсилай її знову", out["reason"])

    def test_relayed_request_line_passes_and_free_text_does_not(self):
        relayed = ("**Статуси сесій:** на 14:05\n\n- передано «M: Пошук»: кнопка експорту\n"
                   "**Працює:** «M: Нові іконки» - іконки (~10 хв)")
        done = "**Статуси сесій:** на 14:05\n\n**Готово:** тема - перемкнута на темну"
        for text in (relayed, done):
            with self.subTest(text=text[-30:]):
                self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))
        out = self.run_hook("L: Zhratva", PEER, "Передав «M: Пошук» кнопку експорту.")
        self.assertEqual(out["decision"], "block")

    def test_result_line_above_blocks_passes(self):
        blocks = "**Статуси сесій:** на 14:05\n\n**Працює:** «M: Нові іконки» - іконки (~10 хв)"
        for text in ("**Готово:** тестова копія запущена, посилання: http://x\n\n" + blocks,
                     "**Не вийшло:** копія не стартує, мало пам'яті\n\n" + blocks,
                     "**Готово:** тестова копія запущена"):
            with self.subTest(text=text[:20]):
                self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))
        out = self.run_hook("L: Zhratva", PEER, "**Готово:** копія\n\nЩе текст.\n\n" + blocks)
        self.assertEqual(out["decision"], "block")

    # protects: Rule - a message on several topics: each under its heading, free text allowed there, `---` between them
    def test_several_topics_under_headings(self):
        dot = r"$\color{D9A05B}{\bullet}$ "
        blocks = "**Статуси сесій:** на 14:05\n\n- **Працює:** «M: Нові іконки» - іконки (~10 хв)"
        report = f"# Звіт ретро\n\nТри правила виправлено.\n\n> # Зразок\n\n{dot}**1. Звіт:** він готовий. Показувати щотижня?"
        rule = f"# Нове правило\n\n**Як буде:** ось так.\n\n{dot}**2. Заголовки:** теми змішались. Записати правило, що вони окремо?"
        good = "\n\n---\n\n".join((report, "# Сесії\n\n" + blocks, rule))
        fenced = good.replace("> # Зразок", "```\n**Статуси сесій:** на 10:00\n```")
        act = dot + '**Зроби:** вхід - Chrome\n(напиши "+", коли готово)'
        for text in (good, "\n\n---\n\n".join((report, rule)), fenced, f"**Готово:** копія\n\n{good}", f"{act}\n\n{good}"):
            self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))
        for text in ("# А\n\nЧекаю.\n\n---\n\n# Б\n\nНапишу пізніше.", good.replace("---", "", 1), "Ось звіт.\n\n" + good, good.replace(blocks, blocks + "\n\nЩе текст."),
                     good.replace("Три правила виправлено.\n\n> # Зразок", "").replace(f"{dot}**1. Звіт:** він готовий. Показувати щотижня?", ""),
                     good.replace(" на 14:05", ""), "# Звіт ретро\n\nТри правила виправлено.\n\n" + blocks):
            with self.subTest(text=text[:60]):
                self.assertEqual("block", self.run_hook("L: Zhratva", PEER, text)["decision"])
        # The no-change line still finds the window and its time in such a message
        shown = unchanged_line.old_line([OWNER, assistant(good, "m0"), PEER])
        self.assertIn("(2)", shown)
        self.assertIn("14:05", shown)

    # protects: Flow
    def test_request_to_act_above_blocks_passes(self):
        act, wait = "**Зроби:** вхід у Console - вкладка Chrome", 'Чекаю на підтвердження "+"'
        count = '**Чекаю на тебе (1):** підтвердження "+"'
        for head in (act, f"{act}\n{wait}", f"{act}\n\n{wait}", f"{act}\n{count}", f"{act}\n\n{count}"):
            for text in (head, f"{head}\n\n{WINDOW}", f"{head}\n\n{COUNT_WINDOW}"):
                with self.subTest(text=text[:90]):
                    self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))
        for head in (f"**Готово:** копія\n\n{act}", f"{act}\n\n**Зроби:** вхід у GitHub - вкладка Chrome"):
            self.assertIsNone(self.run_hook("L: Zhratva", PEER, f"{head}\n\n{COUNT_WINDOW}"))
        for text in (f"{act}\n\nЩе текст.\n\n{WINDOW}", f"{wait}\n\n{WINDOW}"):
            with self.subTest(text=text[:90]):
                self.assertEqual("block", self.run_hook("L: Zhratva", PEER, text)["decision"])

    # protects: Flow
    def test_a_step_note_before_a_tool_call_is_flagged(self):
        """Owner, 2026-12-13: on an event turn no line before or between tool calls, in any language."""
        def run(early):
            path = self.tmp / "early.jsonl"
            note = {"type": "assistant", "message": {"id": "e1", "role": "assistant", "content": [
                {"type": "text", "text": early}, {"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]}}
            result = {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}}
            entries = [{"type": "custom-title", "customTitle": "L: Zhratva"}, OWNER, assistant("old", "m0"), PEER,
                       note, result, assistant("**Без змін:**")]
            path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
            call = json.dumps({"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"})
            done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=call.encode("utf-8"),
                                  capture_output=True, timeout=30)
            out = done.stdout.decode("utf-8").strip()
            return json.loads(out) if out else None
        for early in ("Within the defect scope; I answer it myself.", "Перевіряю стан сесії.",
                      "⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (оновлення)"):  # Edge: the old restart line is a note now
            with self.subTest(early=early):
                self.assertEqual("block", run(early)["decision"])
        self.assertIsNone(run("**Перезапуск:** оновлення інструментів - через 30 сек"))
        self.assertIsNone(run("**Помічник:** investigator · haiku - шукає причину (~5 хв)"))

    # protects: Flow
    def test_a_text_over_its_picture_passes(self):
        def run(files, tool="SendUserFile"):
            path = self.tmp / "picture.jsonl"
            result = {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}}
            entries = [{"type": "custom-title", "customTitle": "L: Zhratva"}, OWNER, assistant("old", "m0"), PEER]
            for number, name in enumerate(files):  # the host writes each block of a message as its own row
                call = {"type": "tool_use", "id": "t1", "name": tool, "input": {"files": [name]}}
                entries += [assistant("Кнопка тепер зелена.", f"p{number}"),
                            {"type": "assistant", "message": {"id": f"p{number}", "role": "assistant", "content": [call]}}, result]
            entries.append(assistant("**Без змін:**"))
            path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
            done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], capture_output=True, timeout=30, input=json.dumps(
                {"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"}).encode("utf-8"))
            return done.stdout.decode("utf-8").strip()
        self.assertEqual("", run(["a.png", "b.jpg"]))
        self.assertIn("block", run(["a.png", "report.html"]))
        self.assertIn("block", run(["a.png"], tool="Bash"))

    def test_owner_turn_is_not_checked(self):
        self.assertIsNone(self.run_hook("L: Zhratva", OWNER, BAD[0]))

    def test_other_sessions_are_not_checked(self):
        for title in ("M: Пошук", "C: Пошук", "Discuss: Тема", "Обговорення: Тема", ""):
            with self.subTest(title=title):
                self.assertIsNone(self.run_hook(title, PEER, BAD[0]))

    def test_no_second_block_in_a_row(self):
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0], active=True))

    def run_timed(self, text, real_text="**Статуси сесій:**\n\n**Працює:** «M: Пошук» - пошук (~5 хв)"):
        """A transcript whose Lead texts carry timestamps: a real reply, then a forced line (the old form: an old
        transcript still reads), then the turn ends with text."""
        path = self.tmp / "timed.jsonl"
        real = dict(assistant(real_text, "m0"), timestamp="2026-12-04T12:05:30Z")
        forced = dict(assistant("Без змін з 12:05...", "m0b"), timestamp="2026-12-04T13:00:00Z")
        entries = [{"type": "custom-title", "customTitle": "L: Zhratva"}, OWNER, real, PEER, forced, PEER,
                   assistant(text)]
        path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
        call = json.dumps({"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"})
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=call.encode("utf-8"),
                              capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        out = done.stdout.decode("utf-8").strip()
        return json.loads(out) if out else None

    def test_nothing_sends_a_paused_lead_back(self):
        # Rule: owner, 2026-12-28: a step note made the check wake a paused Lead for two passes over a full chat.
        pause = "**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)"
        for text in (pause, COUNT + "\n\n" + pause, "Прийняв.\n\n" + pause):
            self.assertIsNone(self.run_hook("L: X", PEER, "Пишу файл передачі.", last=text), text)
            self.assertEqual(unchanged_line.old_line([assistant(text)]), text)
            self.assertEqual(unchanged_line.old_line([assistant(text), assistant("**Без змін:** з 14:05", "m2")]), text)
        self.assertEqual(unchanged_line.old_line([assistant(pause), assistant("**Готово:** злито", "m2")]), "**Без змін:**")

    def test_forced_line_names_the_time_of_the_last_real_message(self):
        """The time is the last real Lead text (a forced line does not move it), in local time; another time or none
        is flagged."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        from datetime import datetime, timezone
        hhmm = datetime(2026, 12, 4, 12, 5, 30, tzinfo=timezone.utc).astimezone().strftime("%H:%M")
        self.assertIsNone(self.run_timed(f"**Без змін:** з {hhmm}"))
        other = "00:01" if hhmm != "00:01" else "00:02"
        for text in (f"**Без змін:** з {other}", "**Без змін:**",
                     f"Без змін з {hhmm}...",  # Edge: the old form is refused even with the right time
                     f"**Чекаю на тебе:** відповідь на 1 питання (з {hhmm})"):  # Edge: no window, nothing waits
            with self.subTest(text=text):
                out = self.run_timed(text)
                self.assertIsNotNone(out)
                self.assertIn(hhmm, out["reason"])
        lines = [json.loads(line) for line in (self.tmp / "timed.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(f"**Без змін:** з {hhmm}", unchanged_line.old_line(lines))
        self.assertEqual("**Без змін:**", unchanged_line.old_line([OWNER, PEER]))  # Edge: nothing to date it

    # protects: Rule - a lone «Відкрий:» line answers the window before it, so the no-change line does not bring it back
    def test_lone_open_line_ends_the_wait(self):
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        entries = [assistant(SINGLE, "m0"), OWNER, assistant("**Відкрий:** «Discuss: Меню» - там обговориш", "m1"), PEER]
        self.assertEqual("**Без змін:**", unchanged_line.old_line(entries))

    def test_waiting_line_names_the_window_size_and_its_time(self):
        """A question window shown last: the forced line waits on its N items (1 or 2, never the queue size) from its
        time, with the closing question under it for two; a wrong N, time or old line is flagged."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        two, one = WINDOW.replace("14:05", "12:04", 1), SINGLE.replace("14:05", "12:04", 1)
        cases = [(two, "**Чекаю на тебе:** відповідь на 2 питання (з 12:04)\nПриймаєш мої поради до обох?"),
                 (one, "**Чекаю на тебе:** відповідь на 1 питання (з 12:04)"),
                 ("> Що далі?\n\n" + one, "**Чекаю на тебе:** відповідь на 1 питання (з 12:04)"),  # Edge: under his quoted message
                 # Bug: a window under the line that opens a talk was not seen
                 ("**Відкрий:** «Discuss: Меню» - там обговориш\n\n" + one, "**Чекаю на тебе:** відповідь на 1 питання (з 12:04)"),
                 (RESOLVED.replace("14:05", "12:04"), "**Без змін:** з 12:04")]  # Edge: only resolved lines, nothing waits
        for real_text, expected in cases:
            with self.subTest(expected=expected):
                self.assertIsNone(self.run_timed(expected, real_text))
                lines = [json.loads(line) for line in (self.tmp / "timed.jsonl").read_text(encoding="utf-8").splitlines()]
                self.assertEqual(expected, unchanged_line.old_line(lines))
        for text in ("**Чекаю на тебе:** відповідь на 1 питання (з 12:04)",  # Edge: N must be the window's 2
                     "**Чекаю на тебе:** відповідь на 2 питання (з 12:04)",  # Edge: two items keep the closing question
                     "**Чекаю на тебе:** відповідь на 2 питання (з 12:05)\nПриймаєш мої поради до обох?",
                     "**Чекаю на тебе:** відповідь на 26 питання (з 12:04)\nПриймаєш мої поради до обох?",  # not the queue
                     "**Без змін:** з 12:04",
                     "Чекаю на твою відповідь на 2 питання (з 12:04).\nПриймаєш мої поради до обох?"):  # Edge: old form
            with self.subTest(text=text):
                out = self.run_timed(text, two)
                self.assertIsNotNone(out)
                self.assertIn("на 2 питання (з 12:04)", out["reason"])
        # Edge: a later reply out of the block form (an answer to the owner) keeps the window and its time.
        real = dict(assistant(two, "m0"), timestamp="2026-12-04T12:05:30Z")
        reply = dict(assistant("### Чому\n\nТак задумано.", "m1"), timestamp="2026-12-04T12:30:00Z")
        self.assertEqual("**Чекаю на тебе:** відповідь на 2 питання (з 12:04)\nПриймаєш мої поради до обох?",
                         unchanged_line.old_line([OWNER, real, OWNER, reply, PEER]))
        # Edge: a later «**Готово:**» or «**Відповідь:**» message with no window ends the wait (docs/features/lead-messages-to-the-owner.md).
        for first in ("**Готово:** злито.", "**Не вийшло:** тест впав.", "**Відповідь:** так задумано."):
            with self.subTest(first=first):
                done = dict(assistant(first + "\n\n**Статуси сесій:**\n\n- нічого", "m2"), timestamp="2026-12-04T12:42:00Z")
                hhmm = datetime.fromisoformat("2026-12-04T12:42:00+00:00").astimezone().strftime("%H:%M")
                self.assertEqual(f"**Без змін:** з {hhmm}", unchanged_line.old_line([OWNER, real, OWNER, done, PEER]))
        self.assertEqual("12:04", unchanged_line.title_time("**Готово:** злито.\n\n" + two))  # Edge: title after it
        act = '**Зроби:** вхід - Chrome\nЧекаю на підтвердження "+"\n\n' + two  # Edge: a request to act above the window
        self.assertEqual("12:04", unchanged_line.title_time(act))
        self.assertEqual(2, unchanged_line.window_size(act))
        alone = dict(assistant('**Зроби:** вхід - Chrome\nЧекаю на підтвердження "+"', "m3"), timestamp="2026-12-04T12:50:00Z")
        self.assertEqual("**Чекаю на тебе:** відповідь на 2 питання (з 12:04)\nПриймаєш мої поради до обох?",
                         unchanged_line.old_line([OWNER, real, PEER, alone, PEER]))  # Edge: alone it ends no wait
        self.assertEqual(2, unchanged_line.window_size(TWO_SUBSECTIONS))
        self.assertEqual(1, unchanged_line.window_size(SINGLE))  # Rule: one unnumbered item with its «(бо ...)» line
        self.assertEqual(0, unchanged_line.window_size(WINDOW_STATUS))
        # Edge: an old transcript's window («Відкриті питання», «Рекомендую:») still counts.
        old = "**Відкриті питання**\n\nДозволити запис?\nРекомендую: так - x."
        self.assertEqual(1, unchanged_line.window_size(old))

    # protects: Bug
    # Broke: a message that opened with «Помилка:» was no window message, so the no-change line hid its open question
    def test_window_under_any_opening_text_waits(self):
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        count = "**Чекаю на тебе (1):** правило - приймаєш мою пораду?"
        for opener in ("**Помилка:** посилання вигадане.\nПричина: сесії немає у списку.", "Просте речення."):
            shown = opener + "\n\n" + SINGLE.replace("14:05", "12:04", 1) + "\n\n" + count
            entries = [OWNER, assistant(shown, "m0"), PEER]
            self.assertEqual(count + " (з 12:04)", unchanged_line.old_line(entries))
        # Edge: the mistake lines alone, sent after a hook asked for them, end no wait; with blocks and no window they do
        lone = assistant("**Помилка:** посилання вигадане.\nПричина: не перевірив.", "m1")
        self.assertEqual(count + " (з 12:04)", unchanged_line.old_line([*entries, lone, PEER]))
        answered = assistant("**Помилка:** x.\n\n**Статуси сесій:** на 12:40\n\n- нічого", "m2")
        self.assertEqual("**Без змін:** з 12:40", unchanged_line.old_line([*entries, answered, PEER]))
        # Edge: the line of a session that works on never stays in a Lead's repeated line
        works = shown.replace("Чекаю на тебе (1)", "Працюю далі, коли зможеш (1)")
        self.assertEqual(count + " (з 12:04)", unchanged_line.old_line([OWNER, assistant(works, "m0"), PEER]))

    # protects: Bug
    # Broke: a Lead made up a session's address; the link led nowhere
    def test_a_link_no_output_showed_is_sent_back(self):
        path = self.tmp / "link.jsonl"
        jobs = self.tmp / "jobs" / "abc"
        jobs.mkdir(parents=True)
        (jobs / "state.json").write_text('{"bridgeSessionId": "cse_01Live"}', encoding="utf-8")
        listed = {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "content": "M: A | https://claude.ai/code/session_01Listed"}]}}
        refused = {"type": "user", "isMeta": True, "message": {"role": "user", "content":
                   "Stop hook feedback:\nhttps://claude.ai/code/session_01Made"}}

        reason = "Session link hook: ... https://claude.ai/code/session_01Made"
        blocked = [{"type": "attachment", "attachment": {"type": "hook_blocking_error", "blockingError": reason}},
                   {"type": "system", "subtype": "stop_hook_summary", "hookErrors": [reason]}]

        def run(link, wake):
            text = f"**Злито:** [«M: A»](https://claude.ai/code/{link}) - правила в main"
            entries = [{"type": "custom-title", "customTitle": "L: Job"}, listed, assistant(text, "m0"), refused, *blocked, wake,
                       assistant(text, "m1")]
            path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
            call = json.dumps({"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"})
            with unittest.mock.patch.dict("os.environ", {"DEV_KIT_JOBS_DIR": str(self.tmp / "jobs")}):
                done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=call.encode("utf-8"),
                                      capture_output=True, timeout=30)
            return done.stdout.decode("utf-8")
        for wake in (PEER, OWNER):  # Edge: also in an answer to the owner
            self.assertIn("session_01Made", run("session_01Made", wake))
            self.assertEqual("", run("session_01Listed", wake))
            self.assertEqual("", run("session_01Live", wake))

    # protects: Flow
    def test_forced_line_repeats_the_count_line_of_the_window(self):
        """A window with a count line: the forced line is that line, its number the whole queue, with the window's time."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        window = COUNT_WINDOW.replace("14:05", "12:04", 1)
        self.assertIsNone(self.run_timed(COUNT + " (з 12:04)", window))
        for text in (COUNT, COUNT + " (з 12:05)", COUNT.replace("26!", "2") + " (з 12:04)", "**Без змін:** з 12:04",
                     "**Чекаю на тебе:** відповідь на 2 питання (з 12:04)\nПриймаєш мої поради до обох?"):
            with self.subTest(text=text):
                out = self.run_timed(text, window)
                self.assertIsNotNone(out)
                self.assertIn(COUNT + " (з 12:04)", out["reason"])
        shown = dict(assistant(window, "m0"), timestamp="2026-12-04T12:05:30Z")
        # Edge: the count line sent alone after the window (the question-line hook asked for it) is the newer number.
        alone = dict(assistant(COUNT.replace("26!", "27!"), "m1"), timestamp="2026-12-04T12:06:00Z")
        self.assertEqual(COUNT.replace("26!", "27!") + " (з 12:04)", unchanged_line.old_line([OWNER, shown, alone, PEER]))
        # Edge: a forced line repeated does not grow a second time.
        forced = dict(assistant(COUNT + " (з 12:04)", "m2"), timestamp="2026-12-04T13:00:00Z")
        self.assertEqual(COUNT + " (з 12:04)", unchanged_line.old_line([OWNER, shown, PEER, forced, PEER]))
        # Edge: the window shown again in full keeps its count line.
        reply = lambda n: dict(assistant("### Чому\n\nТак задумано.", f"r{n}"), timestamp="2026-12-04T12:30:00Z")
        again = unchanged_line.repeat([OWNER, shown, OWNER, reply(1), OWNER, reply(2), PEER], hhmm="13:10")
        self.assertTrue(again.startswith("**Раджу погодитись:** на 13:10\n") and again.endswith(COUNT), again)

    # protects: Rule - `dev-kit-sessions unchanged` prints the look, from a window in the look and from an older one
    def test_forced_line_in_the_look(self):
        def said(text, name="m0"):
            return dict(assistant(text, name), timestamp="2026-12-04T12:05:30Z")
        hhmm = datetime.fromisoformat("2026-12-04T12:05:30+00:00").astimezone().strftime("%H:%M")
        waits = DOT + f"**Чекаю на тебе (2):** Дозволити запис у main? і ще 1 (з {hhmm})"
        older, count = WINDOW.replace("14:05", "12:04", 1), DOT + "**Чекаю на тебе (3!):** назви і меню"
        for text, expected in (
                (DOT_WINDOW, waits), ("**Готово:** злито.\n\n" + DOT_WINDOW + "\n\n" + grey("Працює: меню (5 хв)"), waits),
                ("**Готово:** злито.\n\n" + count + "\n\n" + grey("Працює: меню (5 хв)"), count + f" (з {hhmm})"),
                (DOT_WINDOW + "\n\n" + DOT + "**Чекаю на тебе (6!):** ще 4 питання в черзі", waits.replace("(2)", "(6!)").replace("ще 1", "ще 5")),
                (DOT_ONE, DOT + f"**Чекаю на тебе (1):** Дозволити запис у main? (з {hhmm})"),
                (STORY_WINDOW, DOT + f"**Чекаю на тебе (2!):** Запис у main і ще 1 (з {hhmm})"),
                (older, DOT + "**Чекаю на тебе (2):** відповідь на 2 питання (з 12:04)"),
                (COUNT_WINDOW.replace("14:05", "12:04", 1), DOT + COUNT + " (з 12:04)"),
                ("**Готово:** злито.", grey(f"Без змін: з {hhmm}"))):
            with self.subTest(text=text):
                entries = [OWNER, said(text), PEER]
                self.assertEqual(unchanged_line.line(entries), expected)
                self.assertEqual(unchanged_line.line([*entries, said(expected, "m1"), PEER]), expected)  # said once, it changes nothing
                self.assertEqual(unchanged_line.line([*entries, said(grey("Готово: coder - меню"), "m2"), PEER]), expected)
                self.assertIsNone(self.run_timed(expected, text))
        self.assertIn(waits, self.run_timed(grey(f"Без змін: з {hhmm}"), DOT_WINDOW)["reason"])
        # Edge: far up, the dot lines come again as they are
        for window in (DOT_WINDOW, DOT_ONE, STORY_WINDOW):
            far = [OWNER, said("**Готово:** злито.\n\n" + window), *[said("Так задумано.", f"r{n}") for n in range(4)], PEER]
            self.assertEqual(unchanged_line.line(far), window)

    def test_window_far_up_is_shown_again(self):
        """Four or more messages after the window's message: the forced output is the window again in full, with
        the time now; three keep the waiting line; the hook flags a waiting line once the repeat is due."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        two = WINDOW.replace("14:05", "12:04", 1)
        real = dict(assistant(two, "m0"), timestamp="2026-12-04T12:05:30Z")
        reply = lambda n: dict(assistant("### Чому\n\nТак задумано.", f"r{n}"), timestamp="2026-12-04T12:30:00Z")
        three = [OWNER, real, OWNER, reply(1), OWNER, PEER]  # Edge: three messages after it, peer notes not counted
        self.assertTrue(unchanged_line.old_line(three).startswith("**Чекаю на тебе:** відповідь на 2 питання (з 12:04)"))
        four = [OWNER, real, OWNER, reply(1), OWNER, reply(2), PEER]
        again = unchanged_line.repeat(four, hhmm="13:10")
        self.assertTrue(again.startswith("**Раджу погодитись:** на 13:10\n"), again)
        self.assertIn(WINDOW_ITEMS, again)
        self.assertTrue(again.endswith("Приймаєш мої поради до обох?"))
        self.assertNotIn("Статуси сесій", again)
        self.assertEqual(unchanged_line.window_size(two), unchanged_line.window_size(again))
        self.assertTrue(unchanged_line.old_line(four).startswith("**Раджу погодитись:** на "))
        # Edge: the repeat sent is the window's message, so the count starts over.
        shown = dict(assistant(again, "m9"), timestamp="2026-12-04T13:10:00Z")
        self.assertTrue(unchanged_line.old_line(four + [shown, PEER]).startswith(
            "**Чекаю на тебе:** відповідь на 2 питання (з 13:10)"))
        path = self.tmp / "far.jsonl"
        entries = [{"type": "custom-title", "customTitle": "L: Zhratva"}] + four + [
            assistant("**Чекаю на тебе:** відповідь на 2 питання (з 12:04)\nПриймаєш мої поради до обох?", "f1")]
        path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
        call = json.dumps({"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"})
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=call.encode("utf-8"),
                              capture_output=True, timeout=30)
        self.assertIn("покажи його знову повністю", json.loads(done.stdout.decode("utf-8"))["reason"])

    def run_stamped(self, text, stamp):
        """The turn's final message carries `stamp` (UTC ISO) as its timestamp."""
        path = self.tmp / "stamped.jsonl"
        entries = [{"type": "custom-title", "customTitle": "L: Zhratva"}, OWNER, assistant("old", "m0"), PEER,
                   dict(assistant(text), timestamp=stamp)]
        path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
        call = json.dumps({"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"})
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=call.encode("utf-8"),
                              capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        out = done.stdout.decode("utf-8").strip()
        return json.loads(out) if out else None

    def test_first_title_names_the_message_time(self):
        """The title time is the message's local time, up to a few minutes before it; a later or older one is
        flagged with the right time, across midnight too."""
        from datetime import datetime, timezone
        def local(*args):
            return datetime(*args, tzinfo=timezone.utc).astimezone().strftime("%H:%M")
        stamp = "2026-12-04T12:05:30Z"
        same, before = local(2026, 12, 4, 12, 5), local(2026, 12, 4, 12, 3)
        for hhmm in (same, before):
            with self.subTest(hhmm=hhmm):
                self.assertIsNone(self.run_stamped(SINGLE.replace("14:05", hhmm, 1), stamp))
        for hhmm in (local(2026, 12, 4, 12, 6), local(2026, 12, 4, 11, 55)):  # Edge: a minute ahead; ten minutes old
            with self.subTest(hhmm=hhmm):
                out = self.run_stamped(SINGLE.replace("14:05", hhmm, 1), stamp)
                self.assertIsNotNone(out)
                self.assertIn("на " + same, out["reason"])
        out = self.run_stamped(SINGLE.replace(" на 14:05", "", 1), stamp)
        self.assertIn("dev-kit-sessions now", out["reason"])
        midnight = "2026-12-04T00:01:00Z"  # Edge: written at 23:59 local-equivalent, stamped two minutes later
        self.assertIsNone(self.run_stamped(SINGLE.replace("14:05", local(2026, 12, 3, 23, 59), 1), midnight))

    def test_forced_line_names_the_title_time_of_the_last_real_message(self):
        """«**Без змін:** з HH:MM» names the time shown in the last real message's title, not its timestamp."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        real = dict(assistant(SINGLE.replace("14:05", "12:04", 1), "m0"), timestamp="2026-12-04T12:05:30Z")
        forced = dict(assistant("**Чекаю на тебе:** відповідь на 1 питання (з 12:04)", "m0b"),
                      timestamp="2026-12-04T13:00:00Z")
        self.assertEqual("**Чекаю на тебе:** відповідь на 1 питання (з 12:04)",
                         unchanged_line.old_line([OWNER, real, PEER, forced, PEER]))
        plain = dict(assistant("**Статуси сесій:** на 12:04\n\n**Працює:** «M: Пошук» - пошук", "m0"),
                     timestamp="2026-12-04T12:05:30Z")
        self.assertEqual("**Без змін:** з 12:04", unchanged_line.old_line([OWNER, plain, PEER]))
        # Edge: an old transcript's title «**Статуси сесій** (12:04)» still dates the forced line.
        old = dict(assistant("**Статуси сесій** (12:04)\n\n- ще працюють: «M: Пошук»", "m0"), timestamp="2026-12-04T12:05:30Z")
        self.assertEqual("**Без змін:** з 12:04", unchanged_line.old_line([OWNER, old, PEER]))
        for launch in ("**Запущено:** «M: Х» · opus - пошук\n", "сесія: M: Х · модель: opus · reasoning: medium\n"):
            self.assertEqual("12:04", unchanged_line.title_time(launch + SINGLE.replace("14:05", "12:04", 1)))
        # Rule: a message that opens with the conclusion under pictures is still a block message with its window and time.
        shown = dict(assistant("**Висновок:** А легше.\n\n" + SINGLE.replace("14:05", "12:10", 1), "m1"),
                     timestamp="2026-12-04T12:10:30Z")
        self.assertEqual("12:10", unchanged_line.title_time("**Висновок:** А легше.\n\n" + SINGLE.replace("14:05", "12:10", 1)))
        self.assertIn("12:10", unchanged_line.old_line([OWNER, plain, PEER, shown, PEER]))
        self.assertIn("**Чекаю на тебе", unchanged_line.old_line([OWNER, plain, PEER, shown, PEER]))
        alone = dict(assistant("**Висновок:** А легше.", "m2"), timestamp="2026-12-04T12:20:30Z")
        self.assertIn("**Чекаю на тебе", unchanged_line.old_line([OWNER, real, PEER, alone, PEER]))
        self.assertIsNone(unchanged_line.title_time("**Статуси сесій:**\n\n- x"))
        self.assertRegex(unchanged_line.now(), r"^\d{2}:\d{2}$")

    def test_broken_input_never_blocks(self):
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0], raw="not json"))
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0],
                                        raw=json.dumps({"transcript_path": str(self.tmp / "missing.jsonl")})))


if __name__ == "__main__":
    unittest.main()
