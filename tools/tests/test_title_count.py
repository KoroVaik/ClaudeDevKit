"""The count of open questions in a session's app title (plugins/dev-kit/scripts/title_count.py and its hook), against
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
import title_count  # noqa: E402

BRIDGE = "cse_1"
ONE = "**Питання:**\n\nВидалити старі файли?\n(бо вони зайві)"
TWO = "**Питання:**\n\n1. Перше?\n   (бо так)\n2. Друге?\n   (бо так)"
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

    def job(self, name="Discuss: Меню", bridge=BRIDGE, folder="job1", session="s-1", resumed=None, transcript=None):
        path = self.tmp / "jobs" / folder
        path.mkdir(parents=True, exist_ok=True)
        (path / "state.json").write_text(json.dumps({
            "name": name, "bridgeSessionId": bridge, "sessionId": session, "resumeSessionId": resumed,
            "linkScanPath": str(transcript or self.transcript), "updatedAt": "2026-12-18T10:00:00Z"}), encoding="utf-8")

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
        return title_count.handle(call, start=lambda folder, bridge: self.started.append(bridge))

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
        return title_count.compute(self.transcript, record or {}, lead)["mark"]

    def sweep(self):
        lines = []
        return title_count.sweep(out=lines.append), lines

    def puts(self):
        return [call[2] for call in Api.calls if call[0] == "PUT"]


class CountTests(unittest.TestCase):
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
            self.assertEqual(title_count.verdict(text), count, text)

    def test_samples_and_service_lines_are_not_questions(self):
        # Edge: a quoted or fenced sample, a forced line, a push line and a news line ask nothing new.
        for text, result in (
                ("> **Питання:**\n> 1. Приклад?\n\nОсь зразок.", "none"),
                ("Зразок:\n```\n**Питання:**\n1. Приклад?\n```", "none"),
                ("**Питання:** немає", "none"),
                ("**Чекаю на тебе:** нічого не треба, чекаю на Lead", "settled"),
                ("**Чекаю на тебе:** відповідь на 2 питання (з 14:05)", "leave"), ("**Без змін:**", "leave"),
                ("**Пуш:** надіслано (14:20)", "leave"), ("**Готово:** coder - назви сесій", "leave"),
                ("**Проблема:** reviewer - звірка, немає файлу", "leave"),
                ("**Готово:** coder - назви\n\n" + TWO, 2)):
            self.assertEqual(title_count.verdict(text), result, text)

    def test_lead_counts_its_queue_line(self):
        # Rule: for a Lead the count is every question that waits, not only the window's two.
        self.assertEqual(title_count.verdict(LEAD_WINDOW, lead=True), 5)
        self.assertEqual(title_count.verdict(LEAD_WINDOW), 2)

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
            self.assertEqual(title_count.verdict(text), count, text)
            self.assertEqual(self_push.question_of(text), first, text)
        window = ("**Статуси сесій:** на 14:05\n\n**Працює:** «M: X» - меню\n\n**Питання:**\n\n*Lead*\n1. Перше? (так)\n"
                  "   (бо раз)\n\n*Retro: X*\n2. Друге? (ні)\n   (бо два)\n\nі ще 4 питання\n\nПриймаєш мої поради до обох?")
        self.assertEqual(title_count.verdict(window, lead=True), 6)

    def test_reply_that_ends_with_a_plain_question_is_unknown(self):
        # Bug (review): a question outside the question forms left the bare name while the session waited.
        for text in ("Зробив. Запустити тести?", "Зробив.\n\nЗапустити тести? (2 хв)\n(бо швидко)",
                     "**Готово:** меню перероблено\n\nПодивишся?\n\n> цитата", "**Працює:** coder - меню\n\n**Далі?**"):
            self.assertEqual(title_count.verdict(text), "open", text)
        self.assertEqual(title_count.verdict("Чому так? Бо швидше."), "none")
        self.assertEqual(title_count.verdict(ONE + "\n\nЩе щось?"), 1)

    def test_push_text_reads_the_same_block(self):
        # Rule: the push names the first question of the block the title counts, with no number of its own.
        self.assertEqual(self_push.question_of(TWO), "Перше?")
        self.assertEqual(self_push.question_of("**Питання:** Який рядок прибрати?"), "Який рядок прибрати?")


class MarkTests(Base):
    def both(self, name, steps):
        """The mark after the steps, by the hooks (the transcript one entry behind) and by the transcript alone."""
        self.job(name)
        mark = None
        for who, text in steps:
            mark = (self.prompt if who == "owner" else self.stop)(text)
        self.assertEqual(self.from_transcript(lead=title_count.is_lead(name)), mark, "hook and transcript differ")
        return mark

    def test_owner_message_and_reply_change_the_mark(self):
        # Rule (plan, item 5): each way a question closes, stays or becomes unknown.
        talk, lead = "Discuss: Меню", "L: Proj"
        for name, steps, mark in (
                (talk, [("session", TWO)], "2"),
                (talk, [("session", TWO), ("owner", "Так.")], "0"),
                (talk, [("session", TWO), ("owner", "+")], "0"),
                (talk, [("session", TWO), ("owner", "1 та 2")], "0"),
                (talk, [("session", TWO), ("owner", "<!-- reply 1 -->\n> Перше?\n\nтак")], "0"),
                (talk, [("session", TWO), ("owner", "А що це дасть?")], "2"),
                (talk, [("session", TWO), ("owner", "Зроби шрифт більшим")], "?"),
                (lead, [("session", LEAD_WINDOW), ("owner", "так")], "?"),
                (lead, [("session", LEAD_WINDOW), ("owner", "А чому?")], "5"),
                (talk, [("session", ONE), ("owner", "Так, але спершу тести"), ("session", "Зробив.")], "0"),
                (talk, [("session", TWO), ("owner", "Так, але спершу тести"), ("session", "Зробив.")], "?"),
                (talk, [("session", TWO), ("owner", "Шрифт малий"), ("session", "Так, малий.")], "?"),
                (talk, [("session", TWO), ("owner", "Роби"), ("session", "**Працює:** coder - меню (~5 хв)")], "0"),
                (talk, [("session", TWO), ("owner", "Роби"), ("session", "**Готово:** меню перероблено")], "0"),
                (talk, [("session", TWO), ("owner", "Досить"), ("session", "**Сесію закрито:** далі злиття")], "0"),
                (talk, [("session", TWO), ("owner", "Досить"), ("session", "**Обговорення закрито:** далі Lead")], "0"),
                (talk, [("session", TWO), ("owner", "Роби"), ("session", "**Готово:** coder - меню")], "?"),
                (talk, [("session", TWO), ("owner", "А що це дасть?"), ("session", "Менше файлів.")], "2"),
                (talk, [("session", TWO), ("owner", "Роби"), ("session", ONE)], "1"),
                (lead, [("session", LEAD_WINDOW), ("owner", "так"), ("session", LEAD_WINDOW)], "5"),
                (talk, [("session", TWO), ("session", "Помічник закінчив звірку.")], "2"),
                (talk, [("session", TWO), ("session", "**Працює:** coder - меню (~5 хв)")], "2"),
                (talk, [("owner", "Зроби меню"), ("session", "Зробив.")], "0"),
                # A plain question at the end: unknown whatever came before, and its number is never known.
                (talk, [("session", "Почати?")], "?"),
                (talk, [("session", ONE), ("owner", "Так, роби"), ("session", "Зробив. Запустити тести?")], "?"),
                (talk, [("session", "Почати?"), ("owner", "Так, роби"), ("session", "Зробив.")], "?"),
                # `?` that came from one known question still closes on a yes.
                (talk, [("session", ONE), ("owner", "Шрифт малий"), ("session", "Так, малий."),
                        ("owner", "Так, роби"), ("session", "Зробив.")], "0"),
                (talk, [("session", TWO), ("owner", "Шрифт малий"), ("session", "Так, малий."),
                        ("owner", "Так, роби"), ("session", "Зробив.")], "?")):
            with self.subTest(steps=steps):
                self.transcript.write_text("", encoding="utf-8")
                shutil.rmtree(self.folder, ignore_errors=True)
                self.assertEqual(self.both(name, steps), mark)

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
                self.assertIsNone(self.hook("UserPromptSubmit", prompt=text), text)
        self.says("Питання далі.", stop="tool_use")  # a step note before a tool call is no reply
        self.result("дані", call="toolu_9")
        self.assertEqual(self.from_transcript(), "2")

    def test_scripted_restart_prompt_keeps_the_mark(self):
        # Bug (review): the prompt a script resumes a Lead with was read as his message and turned the count into `?`.
        self.job("L: Proj")
        self.stop(LEAD_WINDOW)
        prompt = "/dev-kit:project-lead restart: plugin update"
        self.assertIsNone(self.hook("UserPromptSubmit", prompt=prompt))
        self.owner("<command-message>dev-kit:project-lead</command-message>\n<command-name>/dev-kit:project-lead"
                   "</command-name>\n<command-args>restart: plugin update</command-args>")
        self.assertEqual(self.from_transcript(lead=True), "5")

    def test_message_typed_while_the_session_works_counts(self):
        # Edge: such a message is written only as an attachment; missed, an answered question would stay open.
        self.says(TWO)
        self.entry({"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "prompt",
                                                         "prompt": "Так", "origin": {"kind": "human"}}})
        self.assertEqual(self.from_transcript(), "0")

    def test_question_with_buttons(self):
        # Flow: a question with buttons waits with no reply text, so only the tool call shows it.
        call = {"tool_name": "AskUserQuestion", "tool_input": {"questions": [{}, {}]}}
        self.assertEqual(self.hook("PreToolUse", **call), "2")
        self.asks(2)
        self.assertEqual(self.from_transcript(), "2")
        answer = "Your questions have been answered: \"A?\"=\"так\"."
        self.assertEqual(self.hook("PostToolUse", tool_response=answer, **call), "0")
        self.result(answer)
        self.assertEqual(self.from_transcript(), "0")
        for text, error, mark in (("The user did not answer the questions.", False, "?"),
                                  ("The user answered: \"A?\"=\"[User did not answer this question - they sent a "
                                   "message instead.]\"", False, "?"),
                                  ("PreToolUse hook error: refused", True, "0")):  # he never saw the question
            self.transcript.write_text("", encoding="utf-8")
            self.asks(1)
            self.result(text, error=error)
            self.assertEqual(self.from_transcript(), mark, text)

    def test_new_or_unreadable_transcript_is_unknown_until_a_reply(self):
        # Rule: after a `/clear` resume the new transcript does not say whether the question is still open.
        self.stop(TWO)
        self.transcript = self.tmp / "new.jsonl"
        self.transcript.write_text("", encoding="utf-8")
        self.job(session="s-1", resumed="s-2")
        load = "/continue-work-in-another-context load x"  # the script's prompt, not the owner's
        self.assertIsNone(self.hook("UserPromptSubmit", session="s-2", prompt=load))
        self.assertEqual(self.hook("Stop", session="s-2", last_assistant_message="**Працює:** читаю"), "?")
        self.assertEqual(self.hook("Stop", session="s-2", last_assistant_message=ONE), "1")
        self.assertEqual(title_count.compute(self.tmp / "gone.jsonl", {"mark": "2"}, False)["mark"], "?")
        self.assertEqual(title_count.compute(self.tmp / "gone.jsonl", {"mark": "0"}, False)["mark"], "0")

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
            self.assertEqual(self.from_transcript(record), "0")
            self.assertEqual(self.from_transcript({}), "0")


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
        shows("(?) Discuss: Меню")
        self.owner("Зроби шрифт більшим")
        run(hook_event_name="Stop", last_assistant_message="**Працює:** coder - шрифт")
        shows("Discuss: Меню")
        done = subprocess.run([sys.executable, "-I", str(PLUGIN / "hooks" / "title-count.py")], input=b"not json",
                              capture_output=True, timeout=30)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b"", b""))

    def test_hooks_are_registered(self):
        # Flow: an event missing from hooks.json leaves its change to the next check.
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event, matcher in (("Stop", None), ("UserPromptSubmit", None), ("PreToolUse", "AskUserQuestion"),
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
        self.prompt("так")  # the title is the bare name now
        second = threading.Thread(target=title_count.send, args=(self.folder, BRIDGE))
        second.start()
        time.sleep(0.3)
        self.assertEqual(len(self.puts()), 1)  # the second one waits for the first
        release.set()
        first.join(10)
        second.join(10)
        self.assertEqual(self.puts(), ["(2) Discuss: Меню", "Discuss: Меню"])
        self.assertEqual(self.record()["set"], "Discuss: Меню")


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
        self.assertEqual(self.sweep()[1], [f"TITLE (2) Discuss: Меню -> Discuss: Меню {BRIDGE}"])
        self.job("M: Меню")
        self.assertEqual(self.sweep()[1], [f"TITLE Discuss: Меню -> M: Меню {BRIDGE}"])

    def test_leaves_a_newer_hook_result_and_a_reply_being_written(self):
        # Bug guard: the transcript lags behind the Stop hook; the check must not bring the old mark back.
        self.settled()
        self.prompt("так", write=False)
        self.sweep()
        self.assertEqual(self.record()["mark"], "0")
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
        (self.tmp / "sessions").mkdir()
        (self.tmp / "sessions" / "1.json").write_text(json.dumps({"pid": os.getpid(), "jobId": "job1"}))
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
        self.assertEqual(self.stop("**Працює:** читаю"), "?")
        self.assertEqual(self.record("cse_2")["mark"], "?")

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
