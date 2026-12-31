"""The mark (open questions, works, sleeps, broke) in a session's app title (plugins/dev-kit/scripts/title_count.py and its hook), against
throwaway state, jobs and transcripts and a local HTTP server standing in for the sessions API."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import self_push  # noqa: E402
import talk_state  # noqa: E402
import title_count  # noqa: E402

BRIDGE = "cse_1"
ONE = "**Питання:**\n\nВидалити старі файли?\n(бо вони зайві)"
TWO = "**Питання:**\n\n1. Перше?\n   (бо так)\n2. Друге?\n   (бо так)"
NAME = "Discuss: Меню"
LEAD_LINE = "**Чекаю на тебе (6!):** приймаєш мої 2 поради? Ще 4 питання в черзі."
LEAD_WINDOW = "**Статуси сесій:** на 14:05\n\n**Питання:**\n\n1. Перше?\n2. Друге?\n\nі ще 3 питання"


class Api(BaseHTTPRequestHandler):
    titles, archived, calls, fail, slow = {}, set(), [], 0, {}

    def _answer(self, code, body=None):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(body or {}).encode())

    def do_GET(self):
        bridge = self.path.rsplit("/", 1)[-1]
        Api.calls.append(("GET", bridge))
        if bridge not in Api.titles:
            return self._answer(404)
        status = "archived" if bridge in Api.archived else "active"
        self._answer(200, {"response_shape": {"title": Api.titles[bridge], "status": status}})

    def do_PUT(self):
        bridge = self.path.rsplit("/", 1)[-1]
        title = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["title"]
        Api.calls.append(("PUT", bridge, title, self.headers.get("Authorization")))
        if Api.fail:
            Api.fail -= 1
            return self._answer(500)
        if title in Api.slow:
            Api.slow[title].wait(10)
        Api.titles[bridge] = title
        self._answer(200)

    def log_message(self, *a):
        pass


def stamp(at):
    return datetime.fromtimestamp(at, timezone.utc).isoformat().replace("+00:00", "Z")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Api)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        Api.titles, Api.archived, Api.calls, Api.fail, Api.slow = {BRIDGE: "Discuss: Меню"}, set(), [], 0, {}
        env = unittest.mock.patch.dict(os.environ, {
            "DEV_KIT_STATE_DIR": str(self.tmp / "state"), "DEV_KIT_JOBS_DIR": str(self.tmp / "jobs"),
            "DEV_KIT_PROJECTS_DIR": str(self.tmp / "projects"),
            "DEV_KIT_CREDENTIALS_FILE": str(self.tmp / "creds.json"),
            "DEV_KIT_SESSIONS_API": f"http://127.0.0.1:{server.server_address[1]}"})
        env.start()
        self.addCleanup(env.stop)
        self.login("tok")
        self.folder = title_count.root()
        self.transcript = self.tmp / "t.jsonl"
        self.transcript.write_text("", encoding="utf-8")
        self.at = time.time() - 3600  # the time of the next transcript entry
        self.started = []
        self.job()

    def login(self, token):
        (self.tmp / "creds.json").write_text(json.dumps({"claudeAiOauth": {"accessToken": token}}), encoding="utf-8")

    def job(self, name="Discuss: Меню", bridge=BRIDGE, folder="job1", session="s-1", resumed=None, transcript=None,
            **more):
        path = self.tmp / "jobs" / folder
        path.mkdir(parents=True, exist_ok=True)
        (path / "state.json").write_text(json.dumps({
            "name": name, "bridgeSessionId": bridge, "sessionId": session, "resumeSessionId": resumed,
            "linkScanPath": str(transcript or self.transcript), "updatedAt": "2026-12-18T10:00:00Z",
            "createdAt": "2026-12-18T09:00:00Z", **more}), encoding="utf-8")

    def process(self, number="1", job="job1", status="idle", since=3600, **more):
        """The entry of a running session; with job None, of one the owner started."""
        (self.tmp / "sessions").mkdir(exist_ok=True)
        entry = {"pid": os.getpid(), "jobId": job, "status": status, "statusUpdatedAt": (time.time() - since) * 1000}
        (self.tmp / "sessions" / f"{number}.json").write_text(
            json.dumps({key: value for key, value in {**entry, **more}.items() if value is not None}), encoding="utf-8")

    def error(self, kind, text, at=None, **more):
        self.entry({"type": "assistant", "isApiErrorMessage": True, "error": kind, "message": {
            "id": f"e{self.at}", "model": "<synthetic>", "stop_reason": "stop_sequence",
            "content": [{"type": "text", "text": text}]}, **more}, at)

    # Transcript entries, in the forms Claude Code writes.
    def entry(self, entry, at=None):
        self.at += 10
        with open(self.transcript, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(dict(entry, timestamp=stamp(at or self.at)), ensure_ascii=False) + "\n")

    def says(self, text, stop="end_turn", at=None, **more):
        self.entry({"type": "assistant", "message": {"id": f"m{self.at}", "model": "opus", "stop_reason": stop,
                                                     "content": [{"type": "text", "text": text}]}, **more}, at)

    def owner(self, text, at=None, **more):
        self.entry({"type": "user", "message": {"role": "user", "content": text},
                    **{"origin": {"kind": "human"}, **more}}, at)

    def asks(self, count, call="toolu_1"):
        self.entry({"type": "assistant", "message": {"id": call, "model": "opus", "stop_reason": "tool_use", "content": [
            {"type": "tool_use", "id": call, "name": "AskUserQuestion",
             "input": {"questions": [{"question": "?"}] * count}}]}})

    def result(self, text, call="toolu_1", error=False):
        self.entry({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call, "content": text, "is_error": error}]}})

    def hook(self, event, session="s-1", **fields):
        call = {"hook_event_name": event, "session_id": session, "transcript_path": str(self.transcript), **fields}
        return title_count.handle(call, start=lambda folder, bridge, turn=None: self.started.append(
            bridge if turn is None else (bridge, turn)))

    def stop(self, text, write=True):
        mark = self.hook("Stop", last_assistant_message=text)
        if write:
            self.says(text)
        return mark

    def prompt(self, text, write=True):
        mark = self.hook("UserPromptSubmit", prompt=text)
        if write:
            self.owner(text)
        return mark

    def record(self, bridge=BRIDGE):
        return title_count.load(self.folder, bridge)

    def from_transcript(self, record=None, lead=False):
        return title_count.mark_of(talk_state.read(self.transcript, record or {}, "L: Proj" if lead else NAME))

    def sweep(self):
        lines = []
        return title_count.sweep(out=lines.append), lines

    def puts(self):
        return [call[2] for call in Api.calls if call[0] == "PUT"]


class CountTests(unittest.TestCase):
    def count(self, text, **more):
        line = title_count.verdict(text, **more)
        return None if line is None else line.n

    def test_every_form_of_asking_is_counted(self):
        # Flow: a form the count misses leaves a waiting session with a bare name on the phone.
        for text, count in (
                (TWO, 2), (ONE, 1), ("Текст.\n\n**Питання:** Який рядок прибрати?", 1),
                ("**Питання: назва**\n\n1. Лишити?\n\n---\n\n**Питання: Нове правило**\n\n2. Записати?\n3. Де?", 3),
                ("**Питання 1/4:**\n\nЯкий колір?", 1),
                ("**Раджу погодитись:**\n\n1. Так?\n2. І так?", 2),
                ("**Questions:**\n\n1. One?\n2. Two?", 2), ("**Recommend agreeing:**\n\n1. One?", 1),
                ("**Чекаю на тебе:** напиши «+», коли готовий", 1), ("**Зроби:** натисни «Так» - у вікні", 1),
                ("**Тест пушу:** закрий застосунок Claude", 1),
                ("**Питання:**\n\nЯкий варіант?\n   1. червоний\n   2. синій", 1)):
            self.assertEqual(self.count(text), count, text)

    def test_count_line_wins(self):
        # Rule: the number is the one of the last line, whatever the reply shows; only what it calls advice goes on a yes.
        line = title_count.question_count.Line
        for text, result in (
                (TWO + "\n\n**Чекаю на тебе (3!):** приймаєш мої 3 поради?", line(3, True, 3)),
                ("Текст.\n\n**Чекаю на тебе (1):** приймаєш мою пораду?", line(1, False, 1)),
                ("**Чекаю на тебе (5):** приймаєш мої 3 поради? На 2 інші питання відповідай словами.", line(5, False, 3)),
                ("**Чекаю на тебе (2):** відповідай словами.", line(2, False, 0)),
                ("**Чекаю на тебе (1):** так чи ні?", line(1, False, 1)),
                ("Текст.\n\n**Працюю далі, коли зможеш (2):** гра і колір - приймаєш мої 2 поради?", line(2, False, 2, True)),
                ('**Still working, when you can (1):** the game - confirmation "+"', line(1, False, 1, True)),
                ('**Зроби:** вхід - Chrome\n**Чекаю на тебе (1):** підтвердження "+"', line(1, False, 1)),
                # Rule: the count line above the pause line of a paused session still counts.
                (LEAD_LINE + "\n\n**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)", line(6, True, 2)),
                (LEAD_WINDOW + "\n\n" + LEAD_LINE, line(6, True, 2)), (LEAD_LINE + " (з 14:05)", line(6, True, 2)),
                ("**Waiting on you (5):** do you accept my 3 pieces of advice? Answer the other 2 in words.", line(5, False, 3)),
                ("**Чекаю на тебе (3):** приймаєш мої 3 поради?\n\n" + ONE, line(1, False, 1)),  # Edge: not the last line
                ("> **Чекаю на тебе (3):** приймаєш мої 3 поради?", line(0, False, 0))):
            self.assertEqual(title_count.verdict(text), result, text)

    # protects: Rule - the dot lines of a reply give the number, with no count line
    def test_dot_lines_are_counted(self):
        line, dot = title_count.question_count.Line, r"$\color{D9A05B}{\bullet}$ "
        grey = lambda text: "\n\n" + r"$\color{5F6875}{\small\textsf{" + text + "}}$"
        advice, zero = "\n(раджу так, бо швидше)", grey("Чекаю на тебе (0): нічого")
        three = dot + "**Виріши (3):**\n\n1. Перше?\n   (раджу так, бо раз)\n2. Друге?\n   (раджу так, бо два)\n3. Третє?"
        topics = (f"# Меню\n\n**Готово:** меню.\n\n{dot}**1. Виріши:** лишити?{advice}\n\n---\n\n# Вхід\n\n"
                  f"{dot}**2. Зроби:** вхід - Chrome\n(напиши \"+\", коли готово)\n\n---\n\n# Нове правило\n\n**Чому:** так.\n\n"
                  f"**Як буде:** ось.\n\n{dot}**3. Розкажи:** який колір?")
        for text, result in (
                (f"{dot}**Виріши:** лишити?", line(1, False, 1)),
                (f"{dot}**Розкажи:** що ще?", line(1, False, 0)),
                (f"{dot}**Decide (2):**\n1. a?\n2. b?\n\n**Чекаю на тебе (5):** злиття - приймаєш мої 2 поради?", line(5, False, 2)),
                (f"{dot}**Виріши:** злити?\n\n{zero}", line(0, False, 0)), (f"{dot}**Виріши:** лишити?{advice}", line(1, False, 1)),
                (three, line(3, False, 2)), (three.replace("(3)", "(3!)"), line(3, True, 2)), (topics, line(3, False, 2)),
                (topics + grey("Працює: меню (5 хв)"), line(3, False, 2, True)),
                (f"{dot}**Виріши:** лишити?" + grey("Помічник: coder, opus - меню (5 хв)"), line(1, False, 1, True)),
                (f"{dot}**Виріши:** лишити?" + grey("Готово: reviewer - помилок нема"), line(1, False, 1)),
                # Rule: a question with a topic and a story; a bare yes answers it; `!` after the number or alone is urgent
                (f"{dot}**Пошук у папці:** Lead завис. Заборонити?", line(1, False, 1)),
                (f"{dot}**1. Пошук:** Lead завис. Заборонити?\n\n{dot}**2. Чат:** їх два. Закрити?", line(2, False, 2)),
                (f"{dot}**1!. Пошук:** Lead завис. Заборонити?\n\n{dot}**2. Розкажи:** який колір?", line(2, True, 1)),
                (f"{dot}**! Пошук:** Lead завис. Заборонити?", line(1, True, 1)),
                (f"{dot}**Звіт (3):** він третій. Лишити?", line(1, False, 1)),  # Edge: brackets of the topic are no number
                # Rule: running work has no label, only its time; a line with a label tells of something finished
                (f"{dot}**Чат:** їх два. Закрити?" + grey("Звірка питання (1 хв)"), line(1, False, 1, True)),
                (f"{dot}**Чат:** їх два. Закрити?" + grey("Тести (5-10 хв)"), line(1, False, 1, True)),
                (f"{dot}**Чат:** їх два. Закрити?" + grey("Тести (2 год: усі файли)"), line(1, False, 1, True)),
                (f"{dot}**Чат:** їх два. Закрити?" + grey("Пошук причини збою (Fable, 9 хв)"), line(1, False, 1, True)),
                (f"{dot}**Чат:** їх два. Закрити?" + grey("Готово: звірка питання"), line(1, False, 1)),
                (f"{dot}**Чат:** їх два. Закрити?" + grey("Перезапуск: оновлення (30 с)"), line(1, False, 1)),
                (grey("Звірка питання (1 хв)"), None), (grey("Готово: звірка питання"), None),
                (f"{dot}**Чекаю на тебе (4!):** назви" + grey("Готово: reviewer - помилок нема"), line(4, True, 0)),
                (f"{dot}**Виріши:** лишити?{advice}\n\n{dot}**Чекаю на тебе (4):** назви і меню", line(4, False, 1)),
                (f"{dot}**Decide (2):**\n\n1. One?\n   (I advise yes, because x)\n2. Two?", line(2, False, 1)),
                (f"{dot}**Tell me:** which?" + grey("Helper: coder, opus - menu (5 min)"), line(1, False, 0, True)),
                (f"{dot}**Do:** sign in - Chrome", line(1, False, 0)),
                (f"{dot}**Виріши:** який колір?\n1. червоний\n2. синій", line(1, False, 0)),  # Edge: options of one question
                ("Зробив." + zero, line(0, False, 0)), (zero, line(0, False, 0)),
                (f"> {dot}**Виріши:** лишити?\n\nОсь зразок.", line(0, False, 0)),
                (f"```\n{dot}**Виріши:** лишити?\n```\nОсь зразок.", line(0, False, 0)),
                (grey("Працює: меню (5 хв)"), None), (grey("Помічник: coder, opus - меню (5 хв)"), None),
                (grey("Без змін: з 14:05"), None), (grey("Пуш: надіслано (14:20)") + grey("дрібниця поза темою"), None),
                (TWO + "\n\n**Чекаю на тебе (2):** назви - приймаєш мої 2 поради?" + grey("Готово: reviewer - ок"), line(2, False, 2))):
            self.assertEqual(title_count.verdict(text), result, text)
        self.assertEqual(self_push.question_of(three), "Перше?")
        self.assertEqual(self_push.question_of(topics), "лишити?")

    def test_samples_and_service_lines_are_not_questions(self):
        # Edge: a quoted or fenced sample asks nothing; a service line says nothing about the questions before it.
        for text, result in (
                ("> **Питання:**\n> 1. Приклад?\n\nОсь зразок.", 0),
                ("Зразок:\n```\n**Питання:**\n1. Приклад?\n```", 0), ("**Питання:** немає", 0),
                ("**Чекаю на тебе:** нічого не треба, чекаю на Lead", 0), ("**Готово:** меню перероблено", 0),
                ("**Сесію закрито:** далі злиття", 0), ("Чому так? Бо швидше.", 0),
                ("**Чекаю на тебе:** відповідь на 2 питання (з 14:05)", None), ("**Без змін:**", None),
                ("**Пуш:** надіслано (14:20)", None), ("**Готово:** coder - назви сесій", None),
                ("**Проблема:** reviewer - звірка, немає файлу", None), ("**Працює:** coder - меню (~5 хв)", None),
                ("**Готово:** [«M: X»](https://claude.ai/x) - меню", None), ("**Злито:** «M: X» - меню в main", None),
                ("**Помічник:** coder · opus - меню (~5 хв)", None),
                ("**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)", None),
                ("**Готово:** coder - назви\n\n" + TWO, 2)):
            self.assertEqual(self.count(text), result, text)

    def test_lead_counts_its_queue_line(self):
        # Rule: for a Lead on older rules the count is every question that waits, not only the window's two.
        self.assertEqual(self.count(LEAD_WINDOW, lead=True), 5)
        self.assertEqual(self.count(LEAD_WINDOW), 2)

    # protects: Rule - a Lead writes «Відкрий:» alone only when no question is open
    def test_lone_open_line_of_a_lead_means_no_question(self):
        link = "**Відкрий:** [«Discuss: Меню»](https://claude.ai/x) - там обговориш усе по задачі"
        plain = "**Відкрий:** «Interaction: Вхід» - там пройдемо вхід"
        for text, lead, count in (
                (link, True, 0), (plain, True, 0), ("**Open:** «Discuss: Menu» - talk there", True, 0),
                ("**Запущено:** «Discuss: Меню» · opus - меню\n\n" + link, True, 0),
                (link, False, None), (plain, False, None),
                (link + "\n\n" + ONE + "\n\n" + LEAD_LINE, True, 6),
                (link + "\n\n**Злито:** «M: X» - меню в main", True, None),
                ("**Злито:** «M: X» - меню в main", True, None), ("**Без змін:**", True, None),
                ("**Можна зробити:** 4 нові картки в «Перевірці» - до того 4 правила діють не повністю", True, 0),
                ("**Статуси сесій:** на 14:05\n\n- **Ще працюють:** «M: X»\n- **Можна зробити:** 4 картки - у «Перевірці»\n\n"
                 + ONE + "\n\n**Чекаю на тебе (1):** файли - приймаєш мою пораду?", True, 1)):
            with self.subTest(text=text, lead=lead):
                self.assertEqual(self.count(text, lead=lead), count)

    def test_numbered_lines_that_are_no_questions(self):
        # Bug (review): a plan or a list of options under one question raised the count, and the push named an option.
        for text, count, first in (
                ("**Питання:**\n\nЯкий колір? (для кнопки)\n1. червоний\n2. синій\n\n(бо так видно)", 1,
                 "Який колір?"),
                ("**Питання:** Який колір?\n1. червоний\n2. синій", 1, "Який колір?"),
                ("**Питання:**\n\n1. Почати?\n   (бо час)\n\n**Що далі:**\n\n1. Тести\n2. Злиття", 1, "Почати?"),
                ("**Питання:**\n\nДва питання, бо вони пов'язані?\n1. Перше?\n2. Друге?", 2, "Перше?"),
                ("**Питання: Назви**\n\n1. Лишити дужки?\n(бо коротше)\n\n---\n\n**Питання: Нове правило**\n\n"
                 "**Чому:**\n\nсплутали назви.\n\n**Як буде:** одна назва.\n\n2. Записати: одна назва? (проєкт)\n"
                 "(бо ясніше)\n\n**Приймаєш мої поради до обох?**", 2, "Лишити дужки?")):
            self.assertEqual(self.count(text), count, text)
            self.assertEqual(self_push.question_of(text), first, text)
        window = ("**Статуси сесій:** на 14:05\n\n**Працює:** «M: X» - меню\n\n**Питання:**\n\n*Lead*\n1. Перше? (так)\n"
                  "   (бо раз)\n\n*Retro: X*\n2. Друге? (ні)\n   (бо два)\n\nі ще 4 питання\n\nПриймаєш мої поради до обох?")
        self.assertEqual(self.count(window, lead=True), 6)

    def test_reply_that_ends_with_a_plain_question_counts_one(self):
        # Bug (review): a question outside the question forms left the bare name while the session waited.
        for text in ("Зробив. Запустити тести?", "Зробив.\n\nЗапустити тести? (2 хв)\n(бо швидко)",
                     "**Готово:** меню перероблено\n\nПодивишся?\n\n> цитата", "**Працює:** coder - меню\n\n**Далі?**",
                     ONE + "\n\nЩе щось?"):
            self.assertEqual(self.count(text), 1, text)
        self.assertEqual(self.count(ONE + "\n\n**Зроби:** вхід - Chrome"), 2)  # a request to act is one more

    def test_push_text_reads_the_same_block(self):
        # Rule: the push names the first question of the block the title counts, with no number of its own.
        self.assertEqual(self_push.question_of(TWO), "Перше?")
        self.assertEqual(self_push.question_of("**Питання:** Який рядок прибрати?"), "Який рядок прибрати?")
        self.assertEqual(self_push.question_of(ONE + "\n\n**Чекаю на тебе (1):** приймаєш мою пораду?"),
                         "Видалити старі файли?")


class MarkTests(Base):
    def both(self, name, steps):
        """(mark, stored number) after the steps, by the hooks (the transcript one entry behind) and by the transcript."""
        self.job(name)
        for who, text in steps:
            (self.prompt if who == "owner" else self.stop)(text)
        stored = self.record()
        read = talk_state.read(self.transcript, {"shown": stored.get("shown")}, name)
        self.assertEqual(title_count.count_of(read), title_count.count_of(stored), "hook and transcript differ")
        return stored["mark"], f"{stored['n']}{'!' if stored['urgent'] else ''}"

    def test_owner_message_and_reply_change_the_number(self):
        # Rule (feature, "What changes the number"): each way a question closes or stays.
        talk, lead, task = "Discuss: Меню", "L: Proj", "M: Меню"
        five = "**Чекаю на тебе (5!):** приймаєш мої 3 поради? На 2 інші питання відповідай словами."
        joblog = "Добре, відкладаю Joblog. Напиши «Joblog», коли будеш біля ПК."
        for name, steps, number in (
                (talk, [("session", TWO)], "2"),
                (talk, [("session", TWO), ("owner", "Так.")], "0"),
                (talk, [("session", TWO), ("owner", "+")], "0"),
                (talk, [("session", TWO), ("owner", "<!-- reply 1 -->\n> Перше?\n\nтак")], "0"),
                (talk, [("session", five), ("owner", "так")], "2!"),
                (talk, [("session", five), ("owner", "так"), ("owner", "так")], "2!"),  # Edge: it takes the advice off once
                (talk, [("session", "**Чекаю на тебе (2):** відповідай словами."), ("owner", "так")], "2"),
                (talk, [("session", TWO), ("owner", "1 так")], "2"),
                (talk, [("session", TWO), ("owner", "А що це дасть?")], "2"),
                (talk, [("session", TWO), ("owner", "Зроби шрифт більшим")], "2"),
                (lead, [("session", LEAD_WINDOW + "\n\n" + LEAD_LINE), ("owner", "так")], "6!"),
                (lead, [("session", LEAD_WINDOW), ("owner", "так")], "5"),
                # The case that started it: a postponed question is not open any more.
                (talk, [("session", ONE), ("owner", "Поки не біля пк"),
                        ("session", joblog + "\n\n**Чекаю на тебе (0):** нічого")], "0"),
                (task, [("session", ONE), ("owner", "Поки не біля пк"), ("session", joblog)], "0"),
                # A talk's reply that asks nothing counts nothing (owner, 2026-12-27).
                # Bug: the Lead's answered question came back after it opened a talk.
                (lead, [("session", ONE), ("owner", "так"), ("session", "**Відкрий:** [«Discuss: X»](https://c/x) - там")], "0"),
                (task, [("session", ONE), ("owner", "А що це?"), ("session", "**Відкрий:** «Discuss: X» - там")], "1"),
                (talk, [("session", "**Пофіксив:** кнопка вища")], "0"),
                (talk, [("session", "**Пофіксив:** кнопка вища\n\nТак добре?")], "1"),
                ("Design: Меню", [("session", "Раз."), ("owner", "так"), ("session", "**Пофіксив:** два")], "0"),
                ("Interaction: Тест", [("session", "Крок.")], "0"),
                (talk, [("session", "**Пофіксив:** два"), ("session", "**Без змін:**")], "0"),
                (task, [("session", "**Пофіксив:** кнопка вища")], "0"),
                ("Docs: Proj", [("session", "Зробив.")], "0"), ("Retro: Proj", [("session", "Зробив.")], "0"),
                (lead, [("session", "Зробив.")], "0"),
                (talk, [("session", TWO), ("owner", "Шрифт малий"),
                        ("session", "Так, малий.\n\n**Чекаю на тебе (2):** приймаєш мої 2 поради?")], "2"),
                (talk, [("session", TWO), ("owner", "Роби"), ("session", "**Працює:** coder - меню (~5 хв)")], "2"),
                (talk, [("session", TWO), ("owner", "Роби"), ("session", "**Готово:** меню перероблено")], "0"),
                (talk, [("session", TWO), ("owner", "Роби"), ("session", ONE)], "1"),
                (talk, [("session", "Почати?"), ("owner", "Так"), ("session", "Зробив. Запустити тести?")], "1")):
            with self.subTest(steps=steps):
                self.transcript.write_text("", encoding="utf-8")
                shutil.rmtree(self.folder, ignore_errors=True)
                # After his message the title shows `>`, the number stays stored; a reply shows it.
                mark = ">" if steps[-1][0] == "owner" else number.replace("0", "Z")
                self.assertEqual(self.both(name, steps), (mark, number))

    def test_reply_to_a_stop_hook_keeps_the_number_of_the_reply_before(self):
        # Edge: a hook sends a reply back; the short text it asks for says nothing about the questions.
        self.stop(TWO)
        self.entry({"type": "user", "isMeta": True, "message": {"role": "user", "content": "Stop hook feedback:\nx"}})
        self.hook("Stop", last_assistant_message="Причина - я забув.", stop_hook_active=True)
        self.says("Причина - я забув.")
        self.assertEqual((self.record()["n"], self.from_transcript()), (2, "2"))
        self.hook("Stop", last_assistant_message="**Чекаю на тебе (3):** приймаєш мої 3 поради?", stop_hook_active=True)
        self.assertEqual(self.record()["n"], 3)
        # Bug (review): a quote taken for a question left «(1)»; the line the hook then asks for says nothing waits.
        self.hook("Stop", last_assistant_message="**Чекаю на тебе (0):** нічого", stop_hook_active=True)
        self.says("**Чекаю на тебе (0):** нічого")
        self.assertEqual((self.record()["n"], self.from_transcript()), (0, "Z"))

    def test_messages_of_others_are_not_the_owners(self):
        # Edge: host notices, other sessions and the self-push wake come as user messages; none answers a question.
        self.stop(TWO)
        peer = "Another Claude session sent a message:\n<cross-session-message from-name=\"L: X\">так</cross-session-message>"
        for text, more in (("<task-notification>\n<task-id>b1</task-id>", {"origin": {"kind": "task-notification"}}),
                           (peer, {"origin": {"kind": "peer"}, "isMeta": True}),
                           ("[SYSTEM NOTIFICATION - NOT USER INPUT] так", {"origin": None}),
                           ("<system-reminder>\nтак\n</system-reminder>", {"isMeta": True, "origin": None}),
                           ("так", {"isSidechain": True}),
                           (self_push.wake_text("Discuss: Меню"), {"origin": {"kind": "peer"}, "isMeta": True})):
            self.owner(text, **more)
            self.assertEqual(self.from_transcript(), "2", text)
            if not more.get("isSidechain"):
                self.hook("UserPromptSubmit", prompt=text)
                self.assertEqual(self.record()["n"], 2, text)
        self.says("Питання далі.", stop="tool_use")  # a step note before a tool call is no reply
        self.result("дані", call="toolu_9")
        self.assertEqual(self.from_transcript(), "2")

    def test_scripted_restart_prompt_keeps_the_mark(self):
        # Bug (review): the prompt a script resumes a Lead with was read as his message and turned the count into `?`.
        self.job("L: Proj")
        self.stop(LEAD_WINDOW)
        prompt = "/dev-kit:project-lead restart: plugin update"
        self.hook("UserPromptSubmit", prompt=prompt)
        self.assertEqual(self.record()["n"], 5)
        self.owner("<command-message>dev-kit:project-lead</command-message>\n<command-name>/dev-kit:project-lead"
                   "</command-name>\n<command-args>restart: plugin update</command-args>")
        self.assertEqual(self.from_transcript(lead=True), "5")

    def test_message_typed_while_the_session_works_counts(self):
        # Edge: such a message is written only as an attachment; missed, an answered question would stay open.
        self.says(TWO)
        self.entry({"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "prompt",
                                                         "prompt": "Так", "origin": {"kind": "human"}}})
        self.assertEqual(self.from_transcript(), "Z")

    def test_question_with_buttons(self):
        # Flow: a question with buttons waits with no reply text, so only the tool call shows it.
        call = {"tool_name": "AskUserQuestion", "tool_input": {"questions": [{}, {}]}}
        self.assertEqual(self.hook("PreToolUse", **call), "2")
        self.asks(2)
        self.assertEqual(self.from_transcript(), "2")
        answer = "Your questions have been answered: \"A?\"=\"так\"."
        self.assertEqual(self.hook("PostToolUse", tool_response=answer, **call), ">")
        self.result(answer)
        self.assertEqual(self.from_transcript(), "Z")
        message = "The user answered: \"A?\"=\"[User did not answer this question - they sent a message instead.]\""
        for text, error, count, hidden in (("The user did not answer the questions.", False, 1, False),
                                           (message, False, 1, True),
                                           ("PreToolUse hook error: refused", True, 0, False)):  # he never saw it
            self.transcript.write_text("", encoding="utf-8")
            self.asks(1)
            self.result(text, error=error)
            read = title_count.compute(self.transcript, {}, False)
            self.assertEqual((read["n"], read["hidden"]), (count, hidden), text)
        self.assertEqual(self.hook("PreToolUse", **call), "2")
        self.assertEqual(self.hook("PostToolUse", tool_response=message, **call), ">")  # a message of his like any other

    def test_new_transcript_keeps_the_number(self):
        # Flow: a move (`/clear`) starts an empty transcript while the questions are still open.
        self.stop(TWO)
        self.transcript = self.tmp / "new.jsonl"
        self.transcript.write_text("", encoding="utf-8")
        self.job(session="s-1", resumed="s-2")
        self.hook("UserPromptSubmit", session="s-2", prompt="/continue-work-in-another-context load x")  # a script's
        self.assertEqual(self.hook("Stop", session="s-2", last_assistant_message="**Працює:** читаю"), "2")
        self.assertEqual(self.hook("Stop", session="s-2", last_assistant_message=ONE), "1")

    def test_record_of_the_version_before_is_read(self):
        # Flow: the update meets stored records that hold only "mark"; their `?` is gone and their number stays.
        for mark, count in (("2", 2), ("?", 0), ("0", 0)):
            self.assertEqual(title_count.count_of({"mark": mark})["n"], count)

    def test_marks(self):
        # Rule: the table of the feature file, every row with a mark of the script.
        for record, mark in (({"n": 3}, "3"), ({"n": 3, "urgent": True}, "3!"), ({"n": 3, "work": True}, "3>"),
                             ({"n": 3, "urgent": True, "work": True}, "3!>"), ({"n": 0, "work": True}, ">"), ({"n": 0}, "Z"),
                             ({"n": 3, "work": True, "lost": True}, "?"), ({"n": 3, "lost": True, "broken": True}, "!?")):
            self.assertEqual(title_count.mark_of(record), mark)
            self.assertTrue(title_count.MARK_RE.match(f"({mark}) x"), mark)

    def test_long_transcript_goes_on_from_the_stored_mark(self):
        # Edge: the last question stands further back than the bounded read reaches.
        self.says(TWO)
        record = title_count.compute(self.transcript, {}, False)
        record["transcript"] = str(self.transcript)
        for _ in range(30):
            self.says("x" * 1000, stop="tool_use")
        with unittest.mock.patch.object(title_count.read_events, "__defaults__", (False, 5000)), \
                unittest.mock.patch.object(title_count, "CHUNK", 1000):
            self.assertEqual(self.from_transcript(record), "2")
            self.owner("так")
            self.assertEqual(self.from_transcript(record), "Z")


class HiddenNumberTests(Base):
    """A message of the owner hides the number (feature, "What changes the number"), by the hooks with the regular check
    after each step, and by the check alone. The clock is moved, so every entry has its real order in time."""
    FIVE = "**Чекаю на тебе (5):** приймаєш мої 3 поради? На 2 інші питання відповідай словами."
    LAUNCH = "**Помічник:** coder · opus - меню (~5 хв)"
    PEER = "Another Claude session sent a message:\n<cross-session-message from-name=\"L: X\">так</cross-session-message>"

    def setUp(self):
        self.ahead, real = 0, time.time
        clock = unittest.mock.patch("time.time", lambda: real() + self.ahead)
        clock.start()
        self.addCleanup(clock.stop)
        super().setUp()

    def check(self, status, since=20, tasks=0):
        self.process(status=status, since=since)
        self.job(self.name, inFlight={"tasks": tasks})
        self.sweep()
        self.assertEqual(Api.titles[BRIDGE], f"({self.record()['mark']}) {self.name}")
        return self.record()["mark"]

    def step(self, who, text, tasks, hooks):
        """One step and the mark of a check well after it; with hooks, also the marks the hook and an early check give."""
        self.ahead += 60
        now, marks = time.time(), []
        self.job(self.name, inFlight={"tasks": tasks})
        if who == "session":
            marks += [self.stop(text, write=False)] if hooks else []
            self.says(text, at=now)
        elif who == "limit":
            self.error("rate_limit", "You've hit your 5-hour limit", now, quotaLimits={"status": "rejected"})
        elif who == "interrupt":
            self.owner("[Request interrupted by user]", at=now, origin=None)
        elif who == "owner":
            if hooks:
                self.started.clear()
                marks.append(self.prompt(text, write=False))
                self.assertEqual(self.started, [BRIDGE])  # the title changes now, not after WORK_SEC
                marks += [self.check("idle", tasks=tasks), self.check("busy", 1, tasks)]  # before its entry, and after
            self.owner(text, at=now)
            marks += [self.check("idle", tasks=tasks), self.check("busy", 1, tasks)]
        elif who == "peer":
            if hooks:
                self.hook("UserPromptSubmit", prompt=text)
            self.owner(text, at=now, origin={"kind": "peer"}, isMeta=True)
            self.says("Читаю.", stop="tool_use", at=now + 1)
        self.ahead += 30
        marks.append(self.check("busy" if who in ("owner", "peer") else "idle", tasks=tasks))
        self.assertEqual(len(set(marks)), 1, (who, text, marks))
        return marks[0]

    def test_number_hides_at_his_message_and_comes_back(self):
        # Rule: any words of his hide the number at once; a reply sets it, a session that stands shows it again.
        talk, lead, one = "Discuss: Меню", "L: Proj", "Далі.\n\n**Чекаю на тебе (1):** приймаєш мою пораду?"
        two = ("session", TWO, 0, "2")
        for name, steps in (
                (talk, [two, ("owner", "1 так", 0, ">"), ("session", one, 0, "1"),
                        ("owner", "А що це дасть?", 0, ">"), ("session", "Зробив. Так добре?", 0, "1"),
                        ("owner", "Ще вище", 0, ">"), ("limit", "", 0, "Z")]),
                (talk, [("session", "Запускаю перевірку.", 1, ">"), ("session", "**Пофіксив:** два\n\nТак добре?", 0, "1"),
                        ("peer", self.PEER, 0, "1>"), ("session", "**Без змін:**", 0, "1")]),
                ("M: Меню", [two, ("owner", "Роби", 0, ">"), ("session", "Зробив.", 0, "Z")]),
                (lead, [("session", LEAD_WINDOW + "\n\n" + LEAD_LINE, 0, "6!"), ("owner", "так", 0, ">"),
                        ("session", "**Без змін:**", 0, "6!")]),
                (talk, [("session", self.FIVE, 0, "5"), ("owner", "так", 0, ">"),
                        ("session", "**Чекаю на тебе (2):** відповідай словами.", 0, "2")]),
                (talk, [("session", self.FIVE, 0, "5"), ("owner", "так", 0, ">"), ("session", self.LAUNCH, 0, "2")]),
                (talk, [two, ("owner", "Роби", 0, ">"), ("session", self.LAUNCH, 1, ">"), ("stands", "", 0, "2"),
                        ("owner", "Швидше", 0, ">"), ("session", self.LAUNCH, 0, "2"), ("peer", self.PEER, 0, "2>")]),
                (talk, [two, ("owner", "Роби", 0, ">"), ("limit", "", 0, "Z"), ("stands", "", 0, "Z"),
                        ("peer", self.PEER, 0, ">"), ("session", self.LAUNCH, 0, "2")]),
                (talk, [two, ("owner", "Роби", 0, ">"), ("interrupt", "", 0, "2"), ("owner", "Роби", 0, ">")])):
            for hooks in (True, False):
                self.name = name
                self.transcript.write_text("", encoding="utf-8")
                shutil.rmtree(self.folder, ignore_errors=True)
                for number, (who, text, tasks, mark) in enumerate(steps):
                    with self.subTest(hooks=hooks, steps=steps[:number + 1]):
                        self.assertEqual(self.step(who, text, tasks, hooks), mark)

    def test_number_comes_back_when_the_process_stopped(self):
        # Edge: no reply will come from a stopped process; a hidden number would be lost.
        self.name = NAME
        self.step("session", TWO, 0, True)
        self.assertEqual(self.step("owner", "Роби", 0, True), ">")
        (self.tmp / "sessions" / "1.json").unlink()
        self.sweep()
        self.assertEqual(self.record()["mark"], "2")

    def test_check_between_the_reply_and_its_hook_keeps_the_mark(self):
        # Edge: the reply is written and the process idle, but its Stop hook has not run: neither «(2)» nor «(Z)» flashes.
        self.name = NAME
        self.step("session", TWO, 0, True)
        self.step("owner", "1 так", 0, True)
        self.says(ONE, at=time.time())
        self.assertEqual(self.check("idle", 1), ">")
        self.assertEqual(self.stop(ONE, write=False), "1")

    def test_helper_the_job_file_does_not_list_yet_keeps_the_number_hidden(self):
        # Edge: the job file lags behind a helper launched just before the Stop; the Stop call itself names it.
        self.name = NAME
        for kind, mark in (("shell", ">"), ("monitor", "2")):
            with self.subTest(kind=kind):
                self.step("session", TWO, 0, True)
                self.step("owner", "Роби", 0, True)
                self.ahead += 60
                self.assertEqual(self.hook("Stop", last_assistant_message=self.LAUNCH, background_tasks=[
                    {"id": "b1", "type": kind, "status": "running"}]), mark)
                self.says(self.LAUNCH, at=time.time())
                self.ahead += 30
                self.assertEqual(self.check("idle", tasks=int(kind == "shell")), mark)

    def test_hidden_number_goes_over_to_a_new_link(self):
        # Edge: a reconnect gives a new app entry while the helper runs; the number is neither shown early nor lost.
        self.stop(TWO)
        self.prompt("Роби")
        self.transcript.write_text("", encoding="utf-8")
        self.job(bridge="cse_2", inFlight={"tasks": 1})
        self.assertEqual(self.stop(self.LAUNCH), ">")
        self.job(bridge="cse_2")
        self.assertEqual(self.stop(self.LAUNCH), "2")


class HookTests(Base):
    def test_hook_process_sets_the_title_and_prints_nothing(self):
        # Flow: question, title with the count, answer, bare name; output would cost tokens in every session.
        def run(**call):
            payload = {"session_id": "s-1", "transcript_path": str(self.transcript), **call}
            done = subprocess.run([sys.executable, "-I", str(PLUGIN / "hooks" / "title-count.py")],
                                  input=json.dumps(payload).encode(), capture_output=True, timeout=30)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b"", b""))

        def shows(title):
            end = time.monotonic() + 20
            while time.monotonic() < end and (Api.titles[BRIDGE] != title or (self.record() or {}).get("set") != title):
                time.sleep(0.05)
            self.assertEqual(Api.titles[BRIDGE], title)
        run(hook_event_name="Stop", last_assistant_message=TWO)
        shows("(2) Discuss: Меню")
        self.says(TWO)
        run(hook_event_name="UserPromptSubmit", prompt="Зроби шрифт більшим")
        shows("(>) Discuss: Меню")
        self.owner("Зроби шрифт більшим")
        run(hook_event_name="Stop", last_assistant_message="Зробив. Так добре?")
        shows("(1) Discuss: Меню")
        run(hook_event_name="Stop", last_assistant_message="**Чекаю на тебе (0):** нічого")
        shows("(Z) Discuss: Меню")
        run(hook_event_name="UserPromptSubmit", prompt="Ще одне")
        shows("(>) Discuss: Меню")  # after WORK_SEC, by the waiting sender
        done = subprocess.run([sys.executable, "-I", str(PLUGIN / "hooks" / "title-count.py")], input=b"not json",
                              capture_output=True, timeout=30)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b"", b""))

    def test_waking_session_keeps_its_own_name(self):
        # Bug (live test): a session woken under the title «(2) M: X» took it over as its name, so a lead or a manager was
        # no longer known by its prefix and the next title held two marks.
        def run(**call):
            done = subprocess.run([sys.executable, "-I", str(PLUGIN / "hooks" / "title-count.py")], input=json.dumps(
                {"session_id": "s-1", "transcript_path": str(self.transcript), **call}).encode(), capture_output=True,
                timeout=30)
            self.assertEqual((done.returncode, done.stderr), (0, b""))
            return done.stdout.decode("utf-8")
        wake = {"hook_event_name": "SessionStart", "source": "resume"}
        self.assertEqual(run(**wake), "")
        self.assertEqual(Api.calls, [])  # Edge: a session that never had a mark
        self.says(TWO)
        self.stop(TWO, write=False)
        self.assertTrue(title_count.send(self.folder, BRIDGE))
        run(**{**wake, "source": "compact"})  # Edge: the session runs on, its link stays
        self.assertEqual(Api.titles[BRIDGE], "(2) Discuss: Меню")
        run(**wake)
        self.assertEqual(Api.titles[BRIDGE], "Discuss: Меню")
        with self.assertRaises(title_count.Busy):  # no mark before the session has read its title
            title_count.put_title(self.folder, BRIDGE)
        title_count.change(self.folder, BRIDGE, woken=time.time() - title_count.WAKE_SEC - 1)
        self.assertTrue(title_count.send(self.folder, BRIDGE))
        self.assertEqual(Api.titles[BRIDGE], "(2) Discuss: Меню")
        # A session that did take it over: the titles hold one mark, and the next prompt gives the name back.
        self.job("(Z) (2) Discuss: Меню")
        self.assertEqual(title_count.read_jobs()[0][0]["name"], "Discuss: Меню")
        out = json.loads(run(hook_event_name="UserPromptSubmit", prompt="Далі", session_title="(2) Discuss: Меню"))
        self.assertEqual(out["hookSpecificOutput"]["sessionTitle"], "Discuss: Меню")
        for title in ("Discuss: Меню", "(M) Мій чат", "(чернетка) Меню", None):
            self.assertEqual(run(hook_event_name="UserPromptSubmit", prompt="Далі", session_title=title), "", title)

    def test_hooks_are_registered(self):
        # Flow: an event missing from hooks.json leaves its change to the next check.
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event, matcher in (("Stop", None), ("UserPromptSubmit", None), ("SessionStart", None),
                               ("PreToolUse", "AskUserQuestion"),
                               ("PostToolUse", "AskUserQuestion")):
            self.assertTrue(any(group.get("matcher") == matcher and "title-count.py" in hook["command"]
                                for group in hooks[event] for hook in group["hooks"]), event)

    def test_sender_starts_only_for_a_title_that_differs(self):
        # Rule: a session with no link to the app has no title; an unchanged title makes no call.
        self.assertIsNone(self.hook("Stop", session="other", last_assistant_message=TWO))
        self.stop(TWO)
        self.assertTrue(title_count.send(self.folder, BRIDGE))
        self.stop(TWO)
        self.assertEqual(self.started, [BRIDGE])
        self.assertEqual(self.puts(), ["(2) Discuss: Меню"])

    def test_failed_put_is_tried_again_with_the_login_of_that_moment(self):
        # Flow: no network or an expired login must not leave an old count on the phone.
        self.stop(TWO)
        Api.fail, pauses = 2, []

        def sleep(seconds):
            pauses.append(seconds)
            self.assertIsNone(self.record()["set"])  # not recorded as set before it succeeds
            self.login("new")
        self.assertTrue(title_count.send(self.folder, BRIDGE, sleep))
        self.assertEqual(pauses, list(title_count.PAUSES[:2]))
        self.assertEqual(Api.titles[BRIDGE], "(2) Discuss: Меню")
        self.assertEqual([call[3] for call in Api.calls if call[0] == "PUT"], ["Bearer tok", "Bearer new", "Bearer new"])

    def test_of_two_senders_the_newest_title_stays(self):
        # Bug guard: a slow call with the old title must not land after the new title.
        self.stop(TWO)
        release = Api.slow["(2) Discuss: Меню"] = threading.Event()
        first = threading.Thread(target=title_count.send, args=(self.folder, BRIDGE))
        first.start()
        while not self.puts():
            time.sleep(0.01)
        self.prompt("так")
        second = threading.Thread(target=title_count.send, args=(self.folder, BRIDGE))
        second.start()
        time.sleep(0.3)
        self.assertEqual(len(self.puts()), 1)  # the second one waits for the first
        release.set()
        first.join(10)
        second.join(10)
        self.assertEqual(self.puts(), ["(2) Discuss: Меню", "(>) Discuss: Меню"])
        self.assertEqual(self.record()["set"], "(>) Discuss: Меню")


    def test_short_turn_changes_no_title(self):
        # Rule: `>` comes only after WORK_SEC, and not when the turn ended or stands on a question with buttons.
        def turn():
            self.started.clear()
            self.prompt("Зроби меню")
            (_bridge, began), = self.started
            return lambda: title_count.mark_work(self.folder, BRIDGE, began, sleep=lambda seconds: None)
        self.job("M: Меню")  # in a talk his message takes the number off, so `>` comes at once
        self.stop("Привіт.")
        title_count.send(self.folder, BRIDGE)
        lasts = turn()
        self.stop("Зробив.")
        self.assertFalse(lasts())
        lasts = turn()
        self.hook("PreToolUse", tool_name="AskUserQuestion", tool_input={"questions": [{}]})
        self.assertFalse(lasts())
        self.assertEqual(self.record()["mark"], "1")
        self.hook("Stop", last_assistant_message="Зробив.")
        title_count.send(self.folder, BRIDGE)
        self.assertTrue(turn()())
        self.assertEqual(self.record()["mark"], ">")
        self.job("M: Меню", inFlight={"tasks": 1})
        self.assertEqual(self.stop("**Працює:** coder - меню"), ">")  # its helper still works


class LogTests(Base):
    """Every mark the app got leaves one line with its reason (scripts/title_log.py)."""

    def lines(self):
        """The new lines, without the time and the name."""
        path = self.folder / "changes.log"
        rows = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        new, self.read = rows[getattr(self, "read", 0):], len(rows)
        for row in new:
            self.assertRegex(row, r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d «[^»]+»: ")
        return [row.split("»: ", 1)[1] for row in new]

    def sent(self):
        self.assertTrue(title_count.send(self.folder, BRIDGE, sleep=lambda seconds: None))
        return self.lines()

    def work(self):
        self.assertTrue(title_count.mark_work(self.folder, BRIDGE, self.record()["turn"], sleep=lambda seconds: None))
        return self.sent()

    # protects: Rule
    def test_changes_of_the_hook_name_their_reason(self):
        self.stop(TWO)
        self.assertEqual(self.sent(), ["без позначки -> (2), бо позначки ще не було; відкритих питань у відповіді сесії: 2"])
        self.assertEqual(self.sent(), [])  # nothing changed
        self.prompt("А чому перше?")
        self.assertEqual(self.sent(), ["(2) -> (>), бо твоє повідомлення «А чому перше?»"])
        self.hook("Stop", last_assistant_message=ONE, background_tasks=[
            {"id": "b1", "type": "shell", "status": "running", "command": "npm test", "description": "Run the tests"},
            {"id": "b2", "type": "shell", "status": "running", "command": "npm run dev", "description": "Start the server"}])
        self.says(ONE)
        self.assertEqual(self.sent(), ["(>) -> (1>), бо відкритих питань у відповіді сесії: 1"])
        self.hook("Stop", last_assistant_message=ONE)
        self.assertEqual(self.sent(), ["(1>) -> (1), бо робота закінчилась"])
        self.hook("Stop", last_assistant_message=ONE, background_tasks=[
            {"id": "b1", "type": "shell", "status": "running", "command": "npm test", "description": "Run the tests"}])
        self.assertEqual(self.sent(), ["(1) -> (1>), бо працює «Run the tests»"])
        self.hook("Stop", last_assistant_message=ONE)
        self.sent()
        self.hook("UserPromptSubmit", prompt='<cross-session-message from="x" from-name="L: Proj">\nВКАЗІВКА - a')
        self.assertEqual(self.work(), ["(1) -> (1>), бо прийшло повідомлення сесії «L: Proj»"])

    # protects: Rule
    def test_changes_of_the_check_name_their_reason(self):
        self.stop(ONE)
        self.sent()
        self.process(status="shell")
        self.entry({"type": "assistant", "message": {"id": "b1", "content": [
            {"type": "tool_use", "id": "tb1", "name": "Bash", "input": {
                "command": "npm test", "description": "Run the tests", "run_in_background": True}}]}})
        self.result("Command running in background with ID: b1. Output is being written to: x", "tb1")
        self.job(inFlight={"tasks": 1, "kinds": ["local_bash"]}, fan=[{"id": "b1", "kind": "shell", "label": "npm test"}])
        self.assertEqual(self.sweep()[0], 0)
        self.assertEqual(self.lines(), ["(1) -> (1>), бо працює «Run the tests»"])
        Api.titles[BRIDGE] = NAME
        title_count.change(self.folder, BRIDGE, checked=0)
        self.assertEqual(self.sweep()[0], 0)
        self.assertEqual(self.lines(), ["без позначки -> (1>), бо у застосунку стояла інша назва, її виправлено"])
        self.job()
        self.process(status="idle")
        self.error("invalid_request", "safeguards stopped this")
        self.assertEqual(self.sweep()[0], 0)
        self.assertEqual(self.lines(), ["(1>) -> (!?), бо Claude відмовився вести цю розмову далі"])

    # protects: Edge
    def test_failed_call_and_wake_keep_the_mark_before(self):
        self.stop(ONE)
        self.sent()
        self.prompt("Так")
        Api.fail = 2
        self.assertEqual(self.sent(), ["(1) -> (>), бо твоє повідомлення «Так»"])  # one line, though three calls
        title_count.on_start({"session_id": "s-1", "source": "resume"}, now=time.time() - 60)
        self.assertEqual(self.lines(), ["(>) -> без позначки, бо сесія прокидається, позначка зараз повернеться"])
        self.assertEqual(self.sent(), ["без позначки -> (>), бо сесія прокинулась, позначка повернулась"])
        self.stop(ONE)
        real = title_count.call

        def lost(method, *args, **more):  # the app takes the title, but the answer never comes
            real(method, *args, **more)
            raise TimeoutError
        with unittest.mock.patch.object(title_count, "call", lost), self.assertRaises(TimeoutError):
            title_count.put_title(self.folder, BRIDGE)
        self.assertEqual(self.lines(), [])
        self.process()
        self.assertEqual(self.sweep()[0], 0)
        self.assertEqual(self.lines(), ["(>) -> (1), бо відкритих питань у відповіді сесії: 1; робота закінчилась"])

    # protects: Edge
    def test_reasons_of_a_crash_an_interrupted_turn_and_buttons(self):
        def reason(old, new, **record):
            return title_count.title_log.reason(old, new, record)
        self.assertEqual(reason("1>", "1", down=5.0), "процес сесії зупинився")
        self.assertEqual(reason("1>", "1", error={"kind": "limit"}), "сесію зупинив ліміт Claude")
        self.assertEqual(reason("!?", "Z", down=5.0), "процесу сесії немає, відлік до поломки почався спочатку")
        self.assertEqual(reason(">", "2", last={"k": "owner", "text": "Ні"}, shown=9, at=5),
                         "хід перервано без відповіді, питання знову чекають: 2; робота закінчилась")
        self.assertEqual(reason(">", "2", buttons=True), "питання з кнопками: 2")

    # protects: Edge
    def test_half_an_emoji_does_not_stop_the_mark(self):
        self.stop(ONE)
        self.sent()
        self.assertEqual(self.hook("UserPromptSubmit", prompt="Ні \ud83d далі"), ">")
        self.assertEqual(self.sent(), ["(1) -> (>), бо твоє повідомлення «Ні ? далі»"])

    # protects: Edge
    def test_log_stays_bounded_and_its_failure_keeps_the_title(self):
        self.stop(ONE)
        with unittest.mock.patch.object(title_count.title_log, "LIMIT", 10):
            self.sent()
            self.prompt("Так")
            title_count.send(self.folder, BRIDGE)
        self.assertEqual(len((self.folder / "changes.log").read_text(encoding="utf-8").splitlines()), 1)
        self.assertTrue((self.folder / "changes.log.old").exists())
        (self.folder / "changes.log").unlink()
        (self.folder / "changes.log").mkdir()
        self.stop(ONE)
        self.assertTrue(title_count.send(self.folder, BRIDGE))
        self.assertEqual(Api.titles[BRIDGE], f"(1) {NAME}")


class SweepTests(Base):
    def settled(self, text=TWO):
        self.says(text)
        self.assertEqual(self.stop(text, write=False), "2")
        self.assertTrue(title_count.send(self.folder, BRIDGE))
        Api.calls.clear()

    def test_repairs_a_title_changed_elsewhere_and_is_silent_when_right(self):
        # Flow: a restart resets the title to the bare name; the check reads it back and puts the count again.
        self.settled()
        self.assertEqual(self.sweep(), (0, []))
        self.assertEqual(self.sweep(), (0, []))
        self.assertEqual(Api.calls, [("GET", BRIDGE)])  # the real title is read at most every CHECK_SEC
        Api.titles[BRIDGE] = "Discuss: Меню"
        title_count.change(self.folder, BRIDGE, checked=time.time() - title_count.CHECK_SEC - 1)
        self.assertEqual(self.sweep(), (0, [f"TITLE Discuss: Меню -> (2) Discuss: Меню {BRIDGE}"]))
        self.assertEqual(Api.titles[BRIDGE], "(2) Discuss: Меню")

    def test_applies_what_no_hook_handled_and_a_new_name(self):
        # Flow: a missed hook or a rename leaves a wrong title; the transcript and the job's name repair it.
        self.settled()
        self.sweep()
        self.owner("так")
        self.assertEqual(self.sweep()[1], [f"TITLE (2) Discuss: Меню -> (Z) Discuss: Меню {BRIDGE}"])
        self.job("M: Меню")
        self.assertEqual(self.sweep()[1], [f"TITLE (Z) Discuss: Меню -> (Z) M: Меню {BRIDGE}"])

    def test_leaves_a_newer_hook_result_and_a_reply_being_written(self):
        # Bug guard: the transcript lags behind the Stop hook; the check must not bring the old mark back.
        self.settled()
        self.prompt("так", write=False)
        self.sweep()
        self.assertEqual(self.record()["n"], 0)
        title_count.change(self.folder, BRIDGE, at=time.time() - title_count.LAG_SEC - 1, seen=None)
        self.sweep()
        self.assertEqual(self.record()["mark"], "2")  # the message never reached the transcript: that one wins
        self.says("**Питання:**\n\nПерша частина", at=time.time())
        self.sweep()
        self.assertEqual(self.record()["mark"], "2")

    def test_live_session_without_state_gets_its_count(self):
        # Flow: sessions that run when the plugin is updated have no state yet; ended ones stay out.
        self.says(TWO)
        self.assertEqual(self.sweep(), (0, []))
        self.assertEqual(Api.calls, [])
        self.process()
        self.assertEqual(self.sweep()[1], [f"TITLE Discuss: Меню -> (2) Discuss: Меню {BRIDGE}"])

    def test_state_of_a_gone_or_archived_session_is_removed(self):
        # Rule: without it the state grows and every check calls the API for dead sessions.
        for end in ("job", "archive", "404"):
            with self.subTest(end=end):
                Api.titles, Api.archived = {BRIDGE: "Discuss: Меню"}, set()
                self.job()
                self.settled()
                if end == "job":
                    shutil.rmtree(self.tmp / "jobs" / "job1")
                    path = self.folder / f"{BRIDGE}.json"
                    os.utime(path, (time.time() - 100,) * 2)
                elif end == "archive":
                    Api.archived.add(BRIDGE)
                else:
                    Api.titles.clear()
                self.assertEqual(self.sweep(), (0, []))
                self.assertEqual(list(self.folder.glob(f"{BRIDGE}*")), [])
                self.transcript.write_text("", encoding="utf-8")

    def test_crashed_session_archived_in_the_app_is_asked_about_once(self):
        # Bug (review): its state file was removed and made again at every check, one API call a minute with no end.
        self.sweep()  # installed before the crash
        self.says(ONE)
        self.job(state="crashed", updatedAt=stamp(time.time() + 1))
        Api.archived.add(BRIDGE)
        for _ in range(3):
            self.assertEqual(self.sweep(), (0, []))
        self.assertEqual(Api.calls, [("GET", BRIDGE)])
        Api.archived.clear()
        self.job(state="working", updatedAt=stamp(time.time() + 5))  # it was brought back
        self.process()
        self.sweep()
        self.assertEqual(Api.titles[BRIDGE], "(1) Discuss: Меню")

    def test_one_state_file_that_fails_does_not_stop_the_others(self):
        # Bug (review): a state file another program held open ended the whole check, so no title was repaired.
        self.job("M: Друга", bridge="cse_2", folder="job2", session="s-2")
        Api.titles["cse_2"] = "M: Друга"
        self.says(TWO)
        for bridge in (BRIDGE, "cse_2"):
            self.folder.mkdir(parents=True, exist_ok=True)
            title_count.save(self.folder, bridge, {"name": "x", "mark": "0"})
        real = title_count.change
        for field in ("tried", "checked"):  # before the call to the app, and after it
            with self.subTest(field=field):
                Api.titles["cse_2"] = "M: Друга"
                for bridge in (BRIDGE, "cse_2"):
                    real(self.folder, bridge, set=None, tried=0)

                def change(folder, bridge, **fields):
                    if bridge == BRIDGE and field in fields:
                        raise PermissionError("in use")
                    return real(folder, bridge, **fields)
                with unittest.mock.patch.object(title_count, "change", change):
                    code, lines = self.sweep()
                self.assertEqual(code, 1)
                self.assertEqual(lines, [f"TITLE-FAILED Discuss: Меню {BRIDGE}: PermissionError: in use",
                                         "TITLE M: Друга -> (2) M: Друга cse_2"])

    def mark(self):
        """The mark after a check, with the transcript read again."""
        if self.record():
            title_count.change(self.folder, BRIDGE, seen=None)
        self.sweep()
        return (self.record() or {}).get("mark")

    def test_work_is_read_from_the_process_and_the_job(self):
        # Flow: a missed hook, a background helper or a killed session leaves a wrong `>`; the check repairs it.
        self.says(ONE)
        for status, since, tasks, mark in (("busy", 60, 0, "1>"), ("idle", 60, 0, "1"), ("busy", 2, 0, "1"),
                                           ("shell", 60, 1, "1>"), ("busy", 2, 0, "1>"), ("idle", 60, 1, "1>"), ("idle", 60, 0, "1")):
            self.process(status=status, since=since)
            self.job(inFlight={"tasks": tasks})
            self.assertEqual(self.mark(), mark, (status, since, tasks))
        self.process(status="busy", since=60)
        self.asks(1)
        self.assertEqual(self.mark(), "1")  # a question with buttons is open
        self.result("Your questions have been answered")
        self.assertEqual(self.mark(), ">")
        self.error("rate_limit", "You've hit your 5-hour limit", quotaLimits={"status": "rejected"})
        self.assertEqual(self.mark(), "Z")

    # protects: Bug - a talk whose helper stood on a permission prompt for 8 hours showed «(>)»
    def test_a_permission_prompt_counts_as_an_urgent_question_and_no_work(self):
        self.owner("Ок")
        self.says("$\\color{5F6875}{\\small\\textsf{Чекаю на тебе (0): нічого}}$")
        self.job(inFlight={"tasks": 1, "kinds": ["subagent"]})
        prompt = {"status": "waiting", "waitingFor": "permission prompt"}
        self.process(since=20, **prompt)
        self.assertEqual(self.mark(), ">")  # one just shown may be answered at once
        self.process(since=90, **prompt)
        self.assertEqual(self.mark(), "1!")
        self.process(since=90, status="waiting", waitingFor="input")
        self.assertEqual(self.mark(), ">")
        self.process(status="busy", since=60)
        self.assertEqual(self.mark(), ">")
        log = (self.folder / "changes.log").read_text(encoding="utf-8")
        self.assertIn("(>) -> (1!), бо команда чекає твого дозволу", log)
        self.assertIn("(1!) -> (>), бо команда більше не чекає дозволу", log)
        self.says(TWO)
        self.process(since=90, **prompt)
        self.assertEqual(self.mark(), "3!")
        self.job(inFlight={"tasks": 1, "kinds": ["local_bash"]}, fan=[{"id": "b1", "kind": "shell", "label": "npm run dev"}])
        self.assertEqual(self.mark(), "3!")  # a dev server beside it

    # protects: Edge - a hook between two checks wrote «(1!>)», or kept the mark of a prompt already answered
    def test_a_hook_keeps_the_mark_of_a_prompt_only_while_it_stands(self):
        self.says("Готово.")
        self.process(since=90, status="waiting", waitingFor="permission prompt", sessionId="s-1")
        self.assertEqual(self.mark(), "1!")
        call = {"hook_event_name": "Stop", "session_id": "s-1", "transcript_path": str(self.transcript), "last_assistant_message": "Готово.",
                "background_tasks": [{"type": "subagent", "status": "running", "description": "x"}]}
        self.assertEqual(title_count.handle(call, start=lambda *a: None), "1!")
        self.process(status="busy", sessionId="s-1")
        self.assertEqual(title_count.handle(call, start=lambda *a: None), ">")

    def test_timer_alone_is_not_work(self):
        # Rule ("`>` comes after about 10 seconds"): L: Job stood with an hourly timer only and showed «(>)»; a helper or
        # command beside the timer is work. The records are those Claude Code 2.1.336 writes; `kinds` names a kind once.
        self.process()
        for tasks, kinds, mark in ((1, ["session_cron"], "Z"), (2, ["local_agent", "session_cron"], ">"),
                                   (3, ["local_bash", "session_cron"], ">"), (2, ["monitor", "session_cron"], "Z"),
                                   (1, ["local_agent"], ">"), (1, ["monitor"], "Z")):
            with self.subTest(kinds=kinds):
                self.transcript.write_text("", encoding="utf-8")
                self.job("L: Job", inFlight={"tasks": tasks, "queued": 0, "kinds": kinds, "drainableMonitors": 0})
                self.assertEqual(self.stop("**Без змін:** з 00:02"), mark)  # the Stop hook
                self.assertEqual(self.mark(), mark)  # the regular check

    def test_server_alone_is_not_work(self):
        # Bug: «Discuss: Навчальна гра» stood with five questions and showed «(5>)» for its game server and a wait for the
        # owner. The records are those Claude Code 2.1.357 writes.
        serve = ("b1", "node game/server.mjs", "Serve the game from this worktree")
        wait = ("b2", "node game/watch.mjs", "Wait for the owner's Done in the game")
        tests = ("b3", "npm test", "Run the tests")
        cut = ("b4", "npm run dev && " + "x" * 200, "Start the dev server")
        self.process(status="shell")
        for runs, extra, mark in (([serve], [], "1"), ([serve, wait], [], "1"), ([serve, wait], ["session_cron"], "1"),
                                  ([serve, tests], [], "1>"), ([serve], ["local_agent"], "1>"), ([tests], [], "1>"),
                                  ([cut], [], "1>")):
            with self.subTest(runs=runs, extra=extra):
                self.transcript.write_text("", encoding="utf-8")
                for run, command, about in runs:
                    self.entry({"type": "assistant", "message": {"id": run, "content": [
                        {"type": "tool_use", "id": f"t{run}", "name": "Bash", "input": {
                            "command": command, "description": about, "run_in_background": True}}]}})
                    self.result(f"Command running in background with ID: {run}. Output is being written to: x", f"t{run}")
                self.job("L: Job", inFlight={"tasks": len(runs) + len(extra), "kinds": ["local_bash", *extra]}, fan=[
                    {"id": run, "kind": "shell", "label": command if len(command) < 200 else command[:199] + "…"}
                    for run, command, _about in runs])
                named = [{"id": run, "type": "shell", "status": "running", "command": command, "description": about}
                         for run, command, about in runs]
                self.assertEqual(self.hook("Stop", last_assistant_message=ONE, background_tasks=named), mark)
                self.says(ONE)
                self.assertEqual(self.mark(), mark)  # the regular check

    def test_long_command_in_a_quiet_session_loses_the_sign(self):
        # Bug: the regular check, with no turn, must take `>` off once a command only stands by its hours.
        self.stop(ONE)
        hours_ago = lambda hours: time.time() - hours * 3600  # noqa: E731
        for status, turn, mark in (("shell", 2, "1>"), ("shell", 4, "1"), ("busy", 4, "1>")):
            self.process(status=status)
            self.job(updatedAt=stamp(hours_ago(turn)), inFlight={"tasks": 1, "kinds": ["local_bash"]}, fan=[
                {"id": "b1", "kind": "shell", "label": "node game/watch.mjs", "startedAt": int(hours_ago(5) * 1000)}])
            self.assertEqual(self.mark(), mark, (status, turn))

    def test_claude_error_breaks_the_session(self):
        # Rule ("When `(!?)` shows"): the safeguards at once, another error after 10 minutes, never the usage limit.
        self.process()
        long_ago, now = time.time() - title_count.BROKEN_SEC - 5, time.time()
        for kind, text, at, mark in (
                ("invalid_request", "API Error: Opus 5.5's safeguards flagged this session", now, "!?"),
                ("invalid_request", "API Error: an image could not be processed", now, "1"),
                ("invalid_request", "API Error: an image could not be processed", long_ago, "!?"),
                ("server_error", "API Error: Connection lost", long_ago, "!?"),
                ("rate_limit", "You've hit your weekly limit", long_ago, "1")):
            self.transcript.write_text("", encoding="utf-8")
            self.says(ONE, at=long_ago - 5)
            self.error(kind, text, at)
            self.assertEqual(self.mark(), mark, text)
        self.error("server_error", "API Error: Connection lost", long_ago)
        self.assertEqual(self.mark(), "!?")
        self.owner("Продовж")
        self.assertEqual(self.mark(), "1")  # it went on: the number is back

    def test_crash_shows_after_ten_minutes_with_no_process(self):
        # Rule: crashed and not back; never on purpose, finished, on hold, or before this check was installed.
        ago = lambda seconds: stamp(time.time() - seconds)  # noqa: E731
        self.says(ONE)
        self.process()
        self.assertEqual(self.mark(), "1")
        (self.tmp / "sessions" / "1.json").unlink()
        for state, seconds, mark in (("crashed", 60, "1"), ("crashed", 700, "!?"), ("failed", 700, "!?"),
                                     ("stopped", 700, "1"), ("done", 700, "1"), ("working", 700, "1")):
            self.job(state=state, updatedAt=ago(seconds))
            self.assertEqual(self.mark(), mark, state)
        self.job(state="crashed", updatedAt=ago(700))
        with unittest.mock.patch.dict(os.environ, {"DEV_KIT_HOLD": "1"}):
            self.assertEqual(self.mark(), "1")
        self.assertEqual(self.mark(), "!?")
        self.process()
        self.assertEqual(self.mark(), "1")  # it runs again
        # A session of a lead's registry is brought back even after a death its job file does not show.
        (self.tmp / "sessions" / "1.json").unlink()
        registry = self.folder.parent / "proj" / "sessions.json"
        registry.parent.mkdir()
        registry.write_text(json.dumps([{"id": "s-1", "status": "active"}]), encoding="utf-8")
        self.job(state="working")
        self.assertEqual(self.mark(), "1")
        title_count.change(self.folder, BRIDGE, down=time.time() - title_count.BROKEN_SEC - 5)
        self.assertEqual(self.mark(), "!?")
        # Edge: the PC was off since: the time off does not count, the session may still be brought back.
        awake = self.folder / "own" / "awake.json"
        awake.write_text(json.dumps({"last": time.time() - 3600, "awake": 0}), encoding="utf-8")
        self.assertEqual(self.mark(), "1")
        title_count.remove(self.folder, BRIDGE)
        registry.unlink()
        for seconds, mark in ((60 * 60, None), (-5, "Z")):  # crashed before and after the first check, never titled
            self.job(state="crashed", updatedAt=ago(seconds))
            self.transcript.write_text("", encoding="utf-8")
            self.assertEqual(self.mark(), mark)

    def test_unreadable_session_shows_a_question_mark(self):
        # Rule: `?` only when the script cannot read the session; a session that just started has no transcript yet.
        self.transcript.unlink()
        self.process()
        self.job(createdAt=stamp(time.time()))
        self.assertEqual(self.mark(), "Z")
        self.job()
        self.assertEqual(self.mark(), "?")
        self.transcript.write_text('{"type": "new-form"}\n' * 20000, encoding="utf-8")
        self.assertEqual(self.mark(), "?")
        self.says(ONE)
        self.assertEqual(self.mark(), "1")

    def test_owners_own_session_is_marked_once(self):
        # Rule ("Your own sessions"): marked once, then never read or repaired; PC Service and background jobs are not his.
        Api.titles.update(session_own="Мій чат", session_pc="PC Service", session_bg="x", session_new="korov-1")
        shutil.rmtree(self.tmp / "jobs" / "job1")
        home = {"cwd": str(Path.home()), "entrypoint": "sdk-cli"}
        self.process("1", None, bridgeSessionId="session_own", name="Мій чат", kind="interactive", cwd="C:/x")
        self.process("2", None, bridgeSessionId="session_pc", name="korov-91", nameSource="derived", **home)
        self.process("3", None, bridgeSessionId="session_bg", name="x", kind="bg")
        self.process("4", None, bridgeSessionId="session_new", name="korov-1", nameSource="derived",
                     startedAt=time.time() * 1000)
        Api.fail = 1
        self.assertEqual(self.sweep()[0], 1)
        self.assertEqual(self.sweep(), (0, ["TITLE Мій чат -> (M) Мій чат session_own"]))
        Api.titles["session_own"] = "Нова назва"
        Api.calls.clear()
        self.assertEqual(self.sweep(), (0, []))
        self.assertEqual(Api.calls, [])
        self.assertEqual((Api.titles["session_pc"], Api.titles["session_bg"], Api.titles["session_new"]),
                         ("PC Service", "x", "korov-1"))

    def test_unreadable_job_keeps_every_state(self):
        # Edge: a job file caught in the middle of a write must not look like an ended session.
        self.settled()
        (self.tmp / "jobs" / "job1" / "state.json").write_text("{", encoding="utf-8")
        os.utime(self.folder / f"{BRIDGE}.json", (time.time() - 100,) * 2)
        self.assertEqual(self.sweep(), (0, []))
        self.assertIsNotNone(self.record())

    def test_new_link_of_the_same_job_takes_the_mark_over(self):
        # Edge: a reconnect gives a new app entry; its first title must not hide the open question.
        self.settled()
        self.transcript.write_text("", encoding="utf-8")
        self.job(bridge="cse_2")
        Api.titles["cse_2"] = "Discuss: Меню"
        self.assertEqual(self.stop("**Працює:** читаю"), "2")
        self.assertEqual(self.record("cse_2")["mark"], "2")

    def test_failure_is_one_line_and_exit_1_and_one_sweep_runs_at_a_time(self):
        # Flow: the watcher reads the lines and the exit code; overlapping checks would pile up.
        self.stop(TWO)
        env = dict(os.environ)
        command = [sys.executable, "-I", "-X", "utf8", str(PLUGIN / "scripts" / "title_count.py"), "sweep"]
        Api.fail = 1
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=env, timeout=45)
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertRegex(done.stdout, rf"^TITLE-FAILED Discuss: Меню {BRIDGE}: .*500.*\n$")
        with title_count.locked(self.folder, "sweep.lock") as taken:
            self.assertTrue(taken)
            done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=env, timeout=45)
            self.assertEqual((done.returncode, done.stdout), (0, ""))
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=env, timeout=45)
        self.assertEqual((done.returncode, done.stdout), (0, f"TITLE Discuss: Меню -> (2) Discuss: Меню {BRIDGE}\n"))

    def test_sweep_that_hangs_ends_itself(self):
        # Edge: a call that never returns must not block the watcher past its bound.
        code = ("import sys, time; sys.path.insert(0, sys.argv[1]); import title_count; title_count.HARD_SEC = 0.5; "
                "title_count.sweep = lambda: time.sleep(60); title_count.main(['sweep'])")
        started = time.monotonic()
        done = subprocess.run([sys.executable, "-I", "-c", code, str(PLUGIN / "scripts")], timeout=30)
        self.assertEqual(done.returncode, 1)
        self.assertLess(time.monotonic() - started, 20)


if __name__ == "__main__":
    unittest.main()
