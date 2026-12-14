from datetime import datetime
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import owner_values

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

WINDOW_STATUS = """**Статуси сесій** (14:05)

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

**Питання:**

{WINDOW_ITEMS}

і ще 24 питання

Приймаєш мої поради до обох?"""

# Two sub-sections: the Lead's own question and a session's, numbered through the block.
TWO_SUBSECTIONS = """**Питання:** (14:05)

*Lead*
1. Запустити нову сесію «M: Меню налаштувань»? (з'явиться екран налаштувань)
   Рекомендую: так - від тебе нічого не треба.

*M: Тести хуків*
2. Дозволити запис у main? (інакше тести стоять)
   Рекомендую: так - запис лише у тестову гілку.

Приймаєш мої поради до обох?"""

# A window with one item: that item is the last thing, no closing line.
SINGLE = """**Статуси сесій** (14:05)

- чекає на тебе - «M: Тести хуків» (дозвіл на запис у main)

**Відкриті питання**

*M: Тести хуків*
Дозволити запис у main? (інакше тести стоять)
Рекомендую: так - запис лише у тестову гілку."""

PROJECT_STATE = """**Статуси сесій** (14:05)

- готово - «M: Відкриті пункти каталогу продуктів»

**Стан проєкту**

Каталог продуктів закінчено: пошук і фільтри працюють. Далі за планом - кошик.

**Відкриті питання**

*Lead*
Запустити нову сесію «M: Кошик»? (з'явиться кошик у застосунку)
Рекомендую: так - від тебе нічого не треба."""

LAUNCH = "помічник: dev-kit:question-reader · модель: haiku · reasoning: стандартний · скіл: немає"

# A window with only resolved items: one line each, no recommendation.
RESOLVED = """**Питання:** (14:05)

✅ Вирішено: «Нові іконки» закрито.
✅ Вирішено: гілки видалено."""

EXCEPTIONS = [
    "",
    "Зараз нічого не працює і нічого не чекає на тебе.",
    "Без змін...",
    "Без змін.\nПриймаєш мої поради до обох?",
    "Без змін.",  # one question open: the one-dot line alone
    "Без змін з 14:05...",  # Edge: the transcript dates nothing, so any time passes
    "Без змін з 14:05.\nПриймаєш мої поради до обох?",
    "Без змін з 09:30.",
    "Чекаю на твою відповідь на 1 питання (з 14:05).",  # Edge: the transcript dates nothing, so any waiting line passes
    "Чекаю на твою відповідь на 2 питання (з 14:05).\nПриймаєш мої поради до обох?",
    "Відкрий сесію «Discuss: Нова тема» і говори там.",
    "Відкрий сесію «Обговорення: Нова тема» і говори там.",  # Edge: the old title, a lead that has not restarted yet
    "Відкрий сесію «Interaction: Тест входу» - там пройдемо вхід.",  # Flow: the launch line of an owner-test session
    "Тест пушу: напиши + і одразу закрий застосунок. Через 5 секунд прийде пуш «Тест 3 · 21:40».",
    "Злито: M: Значок відгуку",  # Rule: the one-line merge note of a ГОТОВО during the owner's talk
    "Пуш «Тест 3» надіслано. Прийшов? + або -",
    "⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (КАСТОМНИЙ КОМПАКТ)",
    "⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (ОНОВЛЕННЯ ІНСТРУМЕНТІВ)",
    WINDOW, TWO_SUBSECTIONS, SINGLE, PROJECT_STATE, RESOLVED,
    WINDOW.replace("*M: Тести хуків*", "✅ Вирішено: «Нові іконки» закрито.\n\n*M: Тести хуків*", 1),  # resolved lines above the sub-sections
    WINDOW.replace("**Питання:**", "**Відкриті питання**"),  # Edge: an old transcript's title still parses
    LAUNCH,  # Edge: the transcript does not hold the turn's last message yet
    LAUNCH + "\n\n" + WINDOW,
    "Помічник: dev-kit:reviewer · Модель: sonnet · reasoning: стандартний · скіл: немає\n\n" + WINDOW,  # Edge: a capitalized launch line
    "сесія: M: Пошук · модель: opus · reasoning: medium · скіл: dev-kit:manager\n" + SINGLE,
    WINDOW_STATUS + "\n\nГлянь у сповіщення Claude на телефоні: є пуш о 17:27? + або -",
]

BAD = [
    LAUNCH + "\n\nПеревіряю питання.",  # Edge: only the launch line is let through
    "помічник: читає питання",  # Edge: not a launch line
    "Без змін... Чекаю на «M: Пошук».",  # Edge: the no-change line takes nothing after it
    "Без змін.\nПриймаєш мою пораду?",  # Edge: the one-item closing form is gone
    "Без змін...\nПриймаєш мої поради до обох?",  # Edge: three dots take no question
    "Без змін. Приймаєш мої поради до обох?",  # Edge: two lines, not one
    "Без змін.\nЧекаю на «M: Пошук».\nПриймаєш мої поради до обох?",
    "Без змін.\nПриймаєш мої поради до обох?\n\nЧекаю на «M: Пошук».",
    "Сесія працює.\n\nБез змін.\nПриймаєш мої поради до обох?",
    "Без змін.\nПриймаєш мої поради до обох?\n\n" + SINGLE,
    "Без змін.\nВидалити гілки?",  # Edge: only the fixed closing questions
    "Без змін",  # Edge: without the three dots it is free text
    "Без змін з 14:05",  # Edge: the timed line needs its dots too
    "Без змін з 14:05...\nПриймаєш мої поради до обох?",
    "Без змін з 9:30...",  # Edge: two-digit hours only
    "Чекаю на твою відповідь на 2 питання (з 14:05). Приймаєш мої поради до обох?",  # Edge: two lines, not one
    "Чекаю на твою відповідь на 1 питання (з 14:05)",  # Edge: the line ends with a dot
    "Чекаю на твою відповідь на 1 питання (з 14:05).\nЧекаю на «M: Пошук».",
    "Прийняв. Чекаю на відповідь сесії.",
    "Прийняв.\n\n" + WINDOW,
    WINDOW + "\n\nПеревірю ще раз за 10 хвилин.",
    WINDOW.replace("Приймаєш мої поради до обох?", "Сесія «M: Пошук» застрягла, я її перезапущу.\n\nПриймаєш мої поради до обох?")
    .replace("\n\nПриймаєш", "\n\nЩе одна примітка.\n\nПриймаєш"),
    """**Статуси сесій**

- ще працюють: «M: Нові іконки»

Злиття не вдалося через конфлікт, розберу сам.

**Питання:**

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
        owner_values.use_owner(self)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_nudge_bans_a_waiting_line(self):
        text = owner_values.FIXTURE.read_text(encoding="utf-8")  # the nudge text lives in the user's values
        self.assertIn("жодного іншого рядка про очікування чи стан («чекаю на сесію...»", text)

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

    def test_relayed_request_line_passes_and_free_text_does_not(self):
        relayed = ("**Статуси сесій** (14:05)\n\n- передано «M: Пошук»: кнопка експорту\n"
                   "- ще працюють: «M: Нові іконки»")
        done = "**Статуси сесій** (14:05)\n\n- зроблено: тема перемкнута на темну"
        for text in (relayed, done):
            with self.subTest(text=text[-30:]):
                self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))
        out = self.run_hook("L: Zhratva", PEER, "Передав «M: Пошук» кнопку експорту.")
        self.assertEqual(out["decision"], "block")

    def test_result_line_above_blocks_passes(self):
        blocks = "**Статуси сесій** (14:05)\n\n- ще працюють: «M: Нові іконки»"
        for text in ("**Готово:** тестова копія запущена, посилання: http://x\n\n" + blocks,
                     "**Не вийшло:** копія не стартує, мало пам'яті\n\n" + blocks,
                     "**Готово:** тестова копія запущена"):
            with self.subTest(text=text[:20]):
                self.assertIsNone(self.run_hook("L: Zhratva", PEER, text))
        out = self.run_hook("L: Zhratva", PEER, "**Готово:** копія\n\nЩе текст.\n\n" + blocks)
        self.assertEqual(out["decision"], "block")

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
                       note, result, assistant("Без змін з 12:05...")]
            path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")
            call = json.dumps({"session_id": "s", "transcript_path": str(path), "hook_event_name": "Stop"})
            done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=call.encode("utf-8"),
                                  capture_output=True, timeout=30)
            out = done.stdout.decode("utf-8").strip()
            return json.loads(out) if out else None
        for early in ("Within the defect scope; I answer it myself.", "Перевіряю стан сесії."):
            with self.subTest(early=early):
                self.assertEqual("block", run(early)["decision"])
        self.assertIsNone(run("⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (оновлення)"))
        self.assertIsNone(run("помічник: dev-kit:investigator · модель: haiku · reasoning: low · скіл: немає"))

    def test_owner_turn_is_not_checked(self):
        self.assertIsNone(self.run_hook("L: Zhratva", OWNER, BAD[0]))

    def test_other_sessions_are_not_checked(self):
        for title in ("M: Пошук", "C: Пошук", "Discuss: Тема", "Обговорення: Тема", ""):
            with self.subTest(title=title):
                self.assertIsNone(self.run_hook(title, PEER, BAD[0]))

    def test_no_second_block_in_a_row(self):
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0], active=True))

    def run_timed(self, text, real_text="**Статуси сесій**\n\n- ще працюють: «M: Пошук»"):
        """A transcript whose Lead texts carry timestamps: a real reply, then a forced line; the turn ends with text."""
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

    def test_forced_line_names_the_time_of_the_last_real_message(self):
        """The time is the last real Lead text (a forced line does not move it), in local time; another time or none
        is flagged."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        from datetime import datetime, timezone
        hhmm = datetime(2026, 12, 4, 12, 5, 30, tzinfo=timezone.utc).astimezone().strftime("%H:%M")
        self.assertIsNone(self.run_timed(f"Без змін з {hhmm}..."))
        other = "00:01" if hhmm != "00:01" else "00:02"
        for text in (f"Без змін з {other}...", "Без змін...", "Без змін.", "Без змін.\nПриймаєш мої поради до обох?",
                     f"Без змін з {hhmm}.",  # Edge: the old one-dot form is gone
                     f"Чекаю на твою відповідь на 1 питання (з {hhmm})."):  # Edge: no window, nothing waits
            with self.subTest(text=text):
                out = self.run_timed(text)
                self.assertIsNotNone(out)
                self.assertIn(hhmm, out["reason"])
        lines = [json.loads(line) for line in (self.tmp / "timed.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(f"Без змін з {hhmm}...", unchanged_line.line(lines))
        self.assertEqual("Без змін...", unchanged_line.line([OWNER, PEER]))  # Edge: nothing to date it

    def test_waiting_line_names_the_window_size_and_its_time(self):
        """A question window shown last: the forced line waits on its N items (1 or 2, never the queue size) from its
        time, with the closing question under it for two; a wrong N, time or old line is flagged."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        two, one = WINDOW.replace("14:05", "12:04", 1), SINGLE.replace("14:05", "12:04", 1)
        cases = [(two, "Чекаю на твою відповідь на 2 питання (з 12:04).\nПриймаєш мої поради до обох?"),
                 (one, "Чекаю на твою відповідь на 1 питання (з 12:04)."),
                 (RESOLVED.replace("14:05", "12:04"), "Без змін з 12:04...")]  # Edge: only resolved lines, nothing waits
        for real_text, expected in cases:
            with self.subTest(expected=expected):
                self.assertIsNone(self.run_timed(expected, real_text))
                lines = [json.loads(line) for line in (self.tmp / "timed.jsonl").read_text(encoding="utf-8").splitlines()]
                self.assertEqual(expected, unchanged_line.line(lines))
        for text in ("Чекаю на твою відповідь на 1 питання (з 12:04).",  # Edge: N must be the window's 2
                     "Чекаю на твою відповідь на 2 питання (з 12:04).",  # Edge: two items keep the closing question
                     "Чекаю на твою відповідь на 2 питання (з 12:05).\nПриймаєш мої поради до обох?",
                     "Чекаю на твою відповідь на 26 питання (з 12:04).\nПриймаєш мої поради до обох?",  # not the queue
                     "Без змін з 12:04...", "Без змін з 12:04.\nПриймаєш мої поради до обох?"):
            with self.subTest(text=text):
                out = self.run_timed(text, two)
                self.assertIsNotNone(out)
                self.assertIn("на 2 питання (з 12:04)", out["reason"])
        # Edge: a later reply out of the block form (an answer to the owner) keeps the window and its time.
        real = dict(assistant(two, "m0"), timestamp="2026-12-04T12:05:30Z")
        reply = dict(assistant("### Чому\n\nТак задумано.", "m1"), timestamp="2026-12-04T12:30:00Z")
        self.assertEqual("Чекаю на твою відповідь на 2 питання (з 12:04).\nПриймаєш мої поради до обох?",
                         unchanged_line.line([OWNER, real, OWNER, reply, PEER]))
        # Edge: a later «**Готово:**» or «**Відповідь:**» message with no window ends the wait (plans/unchanged-after-done.md).
        for first in ("**Готово:** злито.", "**Не вийшло:** тест впав.", "**Відповідь:** так задумано."):
            with self.subTest(first=first):
                done = dict(assistant(first + "\n\n**Статуси сесій**\n\n- нічого", "m2"), timestamp="2026-12-04T12:42:00Z")
                hhmm = datetime.fromisoformat("2026-12-04T12:42:00+00:00").astimezone().strftime("%H:%M")
                self.assertEqual(f"Без змін з {hhmm}...", unchanged_line.line([OWNER, real, OWNER, done, PEER]))
        self.assertEqual("12:04", unchanged_line.title_time("**Готово:** злито.\n\n" + two))  # Edge: title after it
        self.assertEqual(2, unchanged_line.window_size(TWO_SUBSECTIONS))
        self.assertEqual(0, unchanged_line.window_size(WINDOW_STATUS))

    def test_window_far_up_is_shown_again(self):
        """Four or more messages after the window's message: the forced output is the window again in full, with
        the time now; three keep the waiting line; the hook flags a waiting line once the repeat is due."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        two = WINDOW.replace("14:05", "12:04", 1)
        real = dict(assistant(two, "m0"), timestamp="2026-12-04T12:05:30Z")
        reply = lambda n: dict(assistant("### Чому\n\nТак задумано.", f"r{n}"), timestamp="2026-12-04T12:30:00Z")
        three = [OWNER, real, OWNER, reply(1), OWNER, PEER]  # Edge: three messages after it, peer notes not counted
        self.assertTrue(unchanged_line.line(three).startswith("Чекаю на твою відповідь на 2 питання (з 12:04)."))
        four = [OWNER, real, OWNER, reply(1), OWNER, reply(2), PEER]
        again = unchanged_line.repeat(four, hhmm="13:10")
        self.assertTrue(again.startswith("**Питання:** (13:10)\n"), again)
        self.assertIn(WINDOW_ITEMS, again)
        self.assertTrue(again.endswith("Приймаєш мої поради до обох?"))
        self.assertNotIn("Статуси сесій", again)
        self.assertEqual(unchanged_line.window_size(two), unchanged_line.window_size(again))
        self.assertTrue(unchanged_line.line(four).startswith("**Питання:** ("))
        # Edge: the repeat sent is the window's message, so the count starts over.
        shown = dict(assistant(again, "m9"), timestamp="2026-12-04T13:10:00Z")
        self.assertTrue(unchanged_line.line(four + [shown, PEER]).startswith("Чекаю на твою відповідь на 2 питання (з 13:10)."))
        path = self.tmp / "far.jsonl"
        entries = [{"type": "custom-title", "customTitle": "L: Zhratva"}] + four + [
            assistant("Чекаю на твою відповідь на 2 питання (з 12:04).\nПриймаєш мої поради до обох?", "f1")]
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
                self.assertIn(same, out["reason"])
        out = self.run_stamped(SINGLE.replace(" (14:05)", "", 1), stamp)
        self.assertIn("dev-kit-sessions now", out["reason"])
        midnight = "2026-12-04T00:01:00Z"  # Edge: written at 23:59 local-equivalent, stamped two minutes later
        self.assertIsNone(self.run_stamped(SINGLE.replace("14:05", local(2026, 12, 3, 23, 59), 1), midnight))

    def test_forced_line_names_the_title_time_of_the_last_real_message(self):
        """«Без змін з HH:MM» names the time shown in the last real message's title, not its timestamp."""
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import unchanged_line
        real = dict(assistant(SINGLE.replace("14:05", "12:04", 1), "m0"), timestamp="2026-12-04T12:05:30Z")
        forced = dict(assistant("Чекаю на твою відповідь на 1 питання (з 12:04).", "m0b"), timestamp="2026-12-04T13:00:00Z")
        self.assertEqual("Чекаю на твою відповідь на 1 питання (з 12:04).",
                         unchanged_line.line([OWNER, real, PEER, forced, PEER]))
        plain = dict(assistant("**Статуси сесій** (12:04)\n\n- ще працюють: «M: Пошук»", "m0"), timestamp="2026-12-04T12:05:30Z")
        self.assertEqual("Без змін з 12:04...", unchanged_line.line([OWNER, plain, PEER]))
        self.assertEqual("12:04", unchanged_line.title_time("сесія: M: Х · модель: opus · reasoning: medium\n"
                                                            + SINGLE.replace("14:05", "12:04", 1)))
        self.assertIsNone(unchanged_line.title_time("**Статуси сесій**\n\n- x"))
        self.assertRegex(unchanged_line.now(), r"^\d{2}:\d{2}$")

    def test_broken_input_never_blocks(self):
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0], raw="not json"))
        self.assertIsNone(self.run_hook("L: Zhratva", PEER, BAD[0],
                                        raw=json.dumps({"transcript_path": str(self.tmp / "missing.jsonl")})))


if __name__ == "__main__":
    unittest.main()
