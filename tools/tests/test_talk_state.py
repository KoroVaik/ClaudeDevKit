"""What a talk waits for when it stands (plugins/dev-kit/scripts/talk_state.py), and the two hooks that use it on the same
Stop: the title's mark and the reminders. Throwaway state, jobs and transcripts; no sender and no waiter is started."""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
import unittest.mock
from datetime import datetime, timezone
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import self_push  # noqa: E402
import session_mailbox  # noqa: E402
import talk_state  # noqa: E402
import title_count  # noqa: E402

SPEC = importlib.util.spec_from_file_location("self_push_hook_of_talks", PLUGIN / "hooks" / "self-push.py")
push_hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(push_hook)

TALK, LEAD, TASK = "Discuss: Меню", "L: Proj", "M: Кнопка"
ONE = "**Питання:**\n\nВидалити старі файли?\n(бо вони зайві)"
DONE = "**Пофіксив:** кнопка вища"
ASKS = DONE + "\n\n**Питання:**\n\nТак добре?"
ZERO = "**Чекаю на тебе (0):** нічого"
PIPE = "uds:\\\\.\\pipe\\LOCAL\\cc-msg-"
MESSAGE_ID = "5e01261d-23f9-4feb-99df-ba52eed9de6b"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = unittest.mock.patch.dict(os.environ, {
            "DEV_KIT_STATE_DIR": str(self.tmp / "state"), "DEV_KIT_JOBS_DIR": str(self.tmp / "jobs"),
            "DEV_KIT_PROJECTS_DIR": str(self.tmp / "projects"), "DEV_KIT_NIGHT_HOURS": "0-0"})
        env.start()
        self.addCleanup(env.stop)
        self.name, self.calls = TALK, 0
        self.new_transcript()

    def new_transcript(self, title=TALK):
        self.name = title
        self.transcript = self.tmp / f"t{len(list(self.tmp.glob('t*.jsonl')))}.jsonl"
        self.at = time.time() - 3600
        self.entry({"type": "custom-title", "customTitle": title})

    # Transcript entries, in the forms Claude Code writes.
    def entry(self, entry):
        self.at += 10
        stamp = datetime.fromtimestamp(self.at, timezone.utc).isoformat().replace("+00:00", "Z")
        with open(self.transcript, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(dict(entry, timestamp=stamp), ensure_ascii=False) + "\n")

    def says(self, text):
        self.entry({"type": "assistant", "message": {"id": f"m{self.at}", "model": "opus", "stop_reason": "end_turn",
                                                     "content": [{"type": "text", "text": text}]}})

    def owner(self, text):
        self.entry({"type": "user", "origin": {"kind": "human"}, "turnOrigin": "human",
                    "message": {"role": "user", "content": text}})

    def tool(self, tool, given, result, error=False):
        self.calls += 1
        call = f"toolu_{self.calls}"
        self.entry({"type": "assistant", "message": {"id": f"c{self.calls}", "model": "opus", "stop_reason": "tool_use",
                                                     "content": [{"type": "tool_use", "id": call, "name": tool, "input": given}]}})
        self.entry({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call, "content": result, "is_error": error}]}})

    def send(self, to, text, answer=None, error=False):
        """A SendMessage; `answer` = its result, the usual one of a message that reached the session by default."""
        usual = {"success": True, "msg_id": MESSAGE_ID, "message": (
            f"“Note” → {to} (another Claude session on this machine; in that session's inbox, not yet read by its Claude"
            " - a [Cross-session delivery notice] follows if that session holds it or refuses it)")}
        answer = usual if answer is None else answer
        self.tool("SendMessage", {"to": to, "message": text},
                  answer if isinstance(answer, str) else [{"type": "text", "text": json.dumps(answer, ensure_ascii=False)}],
                  error)

    def mail(self, to, text, kind, shell="Bash"):
        """A letter given by a file: only the echo of the command shows its kind and text."""
        self.tool(shell, {"command": f'dev-kit-sessions mail send --to "{to}" --text-file letter.txt'},
                  f"mail sent | to={to} | id=20261218100000-1a2b | kind={kind} | wait=-\r\n{text}\r\n")

    def peer(self, name, text, address="a1", attachment=False):
        origin = {"kind": "peer", "from": PIPE + address, "name": name, "body": text}
        tag = f'<cross-session-message from="{PIPE + address}" from-name="{name}">\n{text}\n</cross-session-message>'
        if attachment:
            self.entry({"type": "attachment", "attachment": {
                "type": "queued_command", "commandMode": "prompt", "isMeta": True, "prompt": tag, "origin": origin}})
        else:
            self.entry({"type": "user", "isMeta": True, "origin": origin, "turnOrigin": "peer", "message": {
                "role": "user", "content": "Another Claude session sent a message:\n" + tag}})

    def letters(self, *senders):
        """What the watcher brings in one wake."""
        self.peer("wake-c4", "[EVT-1218100000-a1b2] Watcher:\n" + session_mailbox.delivery_text([
            {"kind": "ВІДПОВІДЬ", "from": name, "sent": "2026-12-18T10:00:00Z", "text": "ВІДПОВІДЬ - так"} for name in senders]))

    def state(self, stored=None):
        return talk_state.read(self.transcript, stored or {}, self.name)["state"]

    def mark(self, stored=None):
        return title_count.mark_of(talk_state.read(self.transcript, stored or {}, self.name))


class WaitTests(Base):
    def test_kinds_that_wait(self):
        # Rule: a question, a block, a wait and a closing letter wait for their receiver; any other kind does not.
        for kind, state in (("ПИТАННЯ", "other"), ("ЗАСТРЯГ", "other"), ("ЧЕКАЮ", "other"), ("ГОТОВО", "other"),
                            ("ЗАКРИТО", "other"), ("ВКАЗІВКА", "nothing"), ("ДО ВІДОМА", "nothing"), ("ВЛАСНИК ВІДПОВІВ", "nothing")):
            for way in ("SendMessage", "Bash", "PowerShell"):
                with self.subTest(kind=kind, way=way):
                    self.new_transcript()
                    self.owner("Роби")
                    if way == "SendMessage":
                        self.send(LEAD, f"{kind} - меню")
                    else:
                        self.mail(LEAD, f"{kind} - меню", kind, way)
                    self.says("Написав.")
                    self.assertEqual(self.state(), state)
                    self.assertEqual(self.mark(), "Z")

    def test_message_that_was_not_sent_is_no_wait(self):
        # Edge: each result of a real send that reached nobody, and a subagent; a wait on it would never end.
        failed = {"success": False, "message": f"No agent named '{LEAD}' is reachable."}
        offline = {"success": True, "message": f"“Note” → {LEAD} (a Claude session on another machine, over Remote Control; "
                                               "it is offline right now - delivery is queued until that machine reconnects)"}
        queued = {"success": True, "message": "Message queued for session local_1 (\"Меню\"). (delivery: queued; message_id: 1)"}
        helper = {"success": True, "message": "Resuming agent", "resumedAgentId": "a1", "pin": {"id": "a1"}}
        for to, answer, error in ((LEAD, failed, False), (LEAD, offline, False), ("local_1", queued, False),
                                  (LEAD, "Message form: Цей лист іде через скриньку", True), ("coder", helper, False),
                                  ("af1b18cbfe1238920", {"success": True, "message": "ok"}, False)):
            with self.subTest(to=to, answer=answer):
                self.new_transcript()
                self.owner("Роби")
                self.send(to, "ПИТАННЯ - меню", answer, error)
                self.says("Написав.")
                self.assertEqual(self.state(), "nothing")
        self.new_transcript()
        self.tool("Bash", {"command": f'dev-kit-sessions mail send --to "{LEAD}" --text "ПИТАННЯ - меню"'},
                  f"send this with SendMessage: the watcher cannot wake '{LEAD}'", True)
        self.says("Не пішло.")
        self.assertEqual(self.state(), "nothing")

    def test_message_held_after_all_is_no_wait(self):
        # Edge: the send says «in its inbox», and a later notice of the host says it was held.
        self.owner("Роби")
        self.send(LEAD, "ПИТАННЯ - меню")
        self.entry({"type": "user", "isMeta": True, "turnOrigin": "system", "message": {"role": "user", "content": (
            "[Cross-session delivery notice] Your message to another session was held by that session (recipient: x; "
            f"msg_id: {MESSAGE_ID}). NOT delivered: its Claude has not seen it.")}})
        self.says("Лист не дійшов.")
        self.assertEqual(self.state(), "nothing")

    def test_wait_ends_with_its_receivers_message_only(self):
        # Rule: an unrelated message ends nothing; a prompt, a message taken mid-turn, letters of one wake and a read
        # mailbox all bring the receiver's; its name may hold a title mark.
        def read_mailbox():
            self.tool("Bash", {"command": "dev-kit-sessions mail read"}, session_mailbox.full_block(
                [{"kind": "ВІДПОВІДЬ", "from": LEAD, "sent": "2026-12-18T10:00:00Z", "text": "так"}]))
        for how, state in ((lambda: self.peer(TASK, "ВКАЗІВКА - інше"), "other"), (lambda: self.letters(TASK), "other"),
                           (lambda: self.letters("?"), "other"), (lambda: self.peer("", "так"), "other"),
                           (lambda: self.peer(LEAD, "ВІДПОВІДЬ - так"), "nothing"),
                           (lambda: self.peer("(2>) " + LEAD, "ВІДПОВІДЬ - так"), "nothing"),
                           (lambda: self.peer(LEAD, "ВІДПОВІДЬ - так", attachment=True), "nothing"),
                           (lambda: self.letters(TASK, LEAD), "nothing"), (read_mailbox, "nothing")):
            self.new_transcript()
            self.owner("Роби")
            self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
            self.says("Написав.")
            how()
            self.says(DONE)
            self.assertEqual(self.state(), state)

    def test_several_waits_stand_at_once(self):
        # Rule: each ends on its own, and a later message of another kind hides none.
        self.owner("Роби")
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        self.send(TASK, "ПИТАННЯ - кнопка")
        self.send(TASK, "ВКАЗІВКА - вище")
        self.peer(TASK, "ВІДПОВІДЬ - так")
        self.says("Далі чекаю на Lead.")
        self.assertEqual(talk_state.read(self.transcript, {}, TALK)["waits"], [{"kind": "ПИТАННЯ", "to": [LEAD]}])
        self.peer(LEAD, "ВІДПОВІДЬ - так")
        self.says(DONE)
        self.assertEqual(self.state(), "nothing")

    def test_wait_about_a_third_session(self):
        # Rule: a ЧЕКАЮ that names a third session ends with that one's message or ПРОДОВЖУЮ, not with its receiver's.
        for how, state in ((lambda: self.peer(LEAD, "ВКАЗІВКА - інше"), "other"), (lambda: self.peer(TASK, "ГОТОВО - є"), "nothing"),
                           (lambda: self.mail(LEAD, "ПРОДОВЖУЮ - далі", "ПРОДОВЖУЮ"), "nothing")):
            self.new_transcript()
            self.owner("Роби")
            self.mail(LEAD, f"ЧЕКАЮ - доки «{TASK}» закінчить «нову» кнопку", "ЧЕКАЮ")
            self.says("Чекаю.")
            how()
            self.says(DONE)
            self.assertEqual(self.state(), state)
        self.new_transcript()
        self.mail(TASK, f"ЧЕКАЮ - твій результат, він потрібен і для «{LEAD}»", "ЧЕКАЮ")
        self.peer(TASK, "ГОТОВО - є")  # Edge: a receiver that is no Lead is waited for, whomever the letter names
        self.says(DONE)
        self.assertEqual(self.state(), "nothing")
        self.new_transcript()
        self.mail(LEAD, "ЧЕКАЮ - на «нову» кнопку", "ЧЕКАЮ")  # Edge: a quoted word is no session
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        self.mail(LEAD, "ПРОДОВЖУЮ - далі", "ПРОДОВЖУЮ")  # ends the ЧЕКАЮ, not the question
        self.says("Далі.")
        self.assertEqual([wait["kind"] for wait in talk_state.read(self.transcript, {}, TALK)["waits"]], ["ПИТАННЯ"])

    def test_reply_to_an_address_waits_for_the_name_behind_it(self):
        # Edge: a session answers a message by its address; its partner restarts and writes from a new address.
        self.peer(LEAD, "ВКАЗІВКА - меню", "old")
        self.owner("Роби")
        self.send(PIPE + "old", "ПИТАННЯ - яке?", {"success": True, "message": f"“Note” → {PIPE}old; in that session's inbox"})
        self.says("Питаю.")
        self.assertEqual(self.state(), "other")
        self.peer(LEAD, "ВІДПОВІДЬ - це", "new")
        self.says(DONE)
        self.assertEqual(self.state(), "nothing")

    def test_owner_message_ends_every_wait(self):
        # Rule: his message, typed mid-work or an answer by a button too, ends the waits sent before it, not later ones.
        def typed():
            self.entry({"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "prompt",
                                                             "prompt": "Вище", "origin": {"kind": "human"}}})

        def button():
            self.tool("AskUserQuestion", {"questions": [{}]}, 'Your questions have been answered: "A?"="так".')
        for how in (lambda: self.owner("Вище"), typed, button):
            self.new_transcript()
            self.owner("Роби")
            self.send(LEAD, "ЗАКРИТО - меню")
            self.says("Закрито.")
            self.assertEqual(self.mark(), "Z")
            how()
            self.says(DONE)
            self.assertEqual(self.mark(), "Z")
            self.send(LEAD, "ЗАКРИТО - меню")
            self.says("Закрито.")
            self.assertEqual(self.mark(), "Z")

    def test_timer_of_the_turn_that_just_ended(self):
        # Rule: a timer set in this turn is a wait; a stopped or cancelled one, one of an earlier turn and a monitor are not.
        wakeup = ("ScheduleWakeup", {"delaySeconds": 240, "prompt": "x"}, "Next wakeup scheduled for 15:37:00 (in 282s).")
        cron = ("CronCreate", {"cron": "7 * * * *", "prompt": "x"}, "Scheduled one-shot task 9ea8cbee (7 * * * *). Next run: x")
        refused = ("CronCreate", {"cron": "x"}, "bad cron", True)
        for tools, state in (((wakeup,), "other"), ((cron,), "other"), ((refused,), "nothing"),
                             ((wakeup, ("ScheduleWakeup", {"stop": True}, "Loop stopped")), "nothing"),
                             ((cron, ("CronDelete", {"id": "9ea8cbee"}, "Cancelled job 9ea8cbee.")), "nothing"),
                             ((("Monitor", {"command": "x"}, "Monitor started"),), "nothing")):
            with self.subTest(tools=tools):
                self.new_transcript()
                self.owner("Роби")
                for tool in tools:
                    self.tool(*tool)
                self.entry({"type": "user", "isMeta": True, "message": {"role": "user", "content": "Base directory: x"}})
                self.says("Гляну пізніше.")
                self.assertEqual(self.state(), state)
        self.new_transcript()
        self.owner("Роби")
        self.tool(*wakeup)
        self.says("Гляну пізніше.")
        stored = talk_state.read(self.transcript, {}, TALK)
        self.entry({"type": "user", "isMeta": True, "turnOrigin": "scheduled", "message": {"role": "user", "content": "x"}})
        self.says(DONE)
        self.assertEqual(self.state(stored), "nothing")

    def test_question_to_the_owner_wins(self):
        # Rule: an open question, of this reply or kept from before, shows its number while another session is awaited too.
        self.owner("Роби")
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        self.says(ONE)
        self.assertEqual((self.state(), self.mark()), ("owner", "1"))
        self.peer(TASK, "ДО ВІДОМА - інше")
        self.says("**Без змін:**")
        self.assertEqual((self.state(), self.mark()), ("owner", "1"))
        self.says(ZERO)
        self.assertEqual((self.state(), self.mark()), ("other", "Z"))

    def test_explicit_zero_needs_nothing(self):
        # Rule: a postponed question ends with «(0)», and the push turn's own lines keep it; the next reply counts again.
        self.owner("Поки не біля пк")
        self.says("Добре.\n\n" + ZERO)
        self.assertEqual((self.state(), self.mark()), ("nothing", "Z"))
        for line in ("**Пуш:** надіслано (14:20)", "**Без змін:**"):
            self.peer("wake-1", self_push.wake_text(TALK))
            self.says(line)
            self.assertEqual((self.state(), self.mark()), ("nothing", "Z"), line)
        self.says(DONE)
        self.assertEqual(self.mark(), "Z")

    def test_a_reply_that_asks_nothing_shows_no_number(self):
        # Rule (owner, 2026-12-27): a number with no question behind it cannot be answered away, so only a question counts.
        self.owner("Роби")
        self.says(DONE)
        for name, mark in ((TALK, "Z"), ("(2) Design: Меню", "Z"), ("Interaction: Тест", "Z"), (LEAD, "Z"), (TASK, "Z"),
                           ("Docs: Proj", "Z"), ("Retro: Proj", "Z")):
            self.name = name
            self.assertEqual(self.mark(), mark, name)
        self.name = TALK
        self.says(ASKS)
        self.assertEqual((self.state(), self.mark()), ("owner", "1"))

    def test_count_line_with_what_is_waited_for(self):
        # Edge: the count line that names what waits is read like the old one.
        line = title_count.verdict("Текст.\n\n**Чекаю на тебе (1):** назва кнопки - приймаєш мою пораду?")
        self.assertEqual((line.n, line.advice), (1, 1))

    def test_wait_goes_on_in_a_new_transcript(self):
        # Flow: a custom compact starts an empty transcript while the Lead's answer is still awaited.
        self.owner("Роби")
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        self.says("Написав.")
        stored = json.loads(json.dumps(talk_state.read(self.transcript, {}, TALK)))
        self.new_transcript()
        self.owner("/continue-work-in-another-context load x.md")
        self.says("Прочитав, чекаю далі.")
        self.assertEqual(self.mark(stored), "Z")
        self.peer(LEAD, "ВІДПОВІДЬ - так")
        self.says(DONE)
        self.assertEqual(self.mark(stored), "Z")

    def test_long_transcript_goes_on_from_the_stored_waits(self):
        # Edge: the owner's message and the letter stand further back than the bounded read reaches.
        self.owner("Роби")
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        stored = talk_state.read(self.transcript, {}, TALK)
        for _ in range(30):
            self.tool("Read", {"file_path": "x"}, "x" * 1000)
        self.says("Чекаю.")
        with unittest.mock.patch.object(title_count, "READ_LIMIT", 5000), \
                unittest.mock.patch.object(title_count, "CHUNK", 1000):
            self.assertEqual((self.state(stored), self.state()), ("other", "nothing"))

    def test_unknown_transcript_form_never_hides_a_question(self):
        # Rule: an error in the check of the waits leaves no wait and keeps the owner's question.
        self.says(DONE)
        stored = {"waits": [{"kind": "ПИТАННЯ", "to": [LEAD]}]}
        self.assertEqual(self.state(stored), "other")
        with unittest.mock.patch.object(talk_state, "scan", side_effect=KeyError("new form")):
            self.assertEqual(self.state(stored), "nothing")
            self.says(ASKS)
            self.assertEqual(self.state(stored), "owner")


class HookTests(Base):
    """Both hooks on one event, in either order, as the host runs them."""
    def setUp(self):
        super().setUp()
        self.started, self.first = [], "title"
        self.folder = self_push.root()
        alive = unittest.mock.patch.object(self_push, "pid_alive", lambda pid: False)
        alive.start()
        self.addCleanup(alive.stop)
        self.job()

    def job(self, session="s-1"):
        path = self.tmp / "jobs" / "job1"
        path.mkdir(parents=True, exist_ok=True)
        (path / "state.json").write_text(json.dumps({
            "name": self.name, "bridgeSessionId": "cse_1", "sessionId": session, "linkScanPath": str(self.transcript),
            "updatedAt": "2026-12-18T10:00:00Z", "createdAt": "2026-12-18T09:00:00Z"}), encoding="utf-8")

    def hook(self, event, session="s-1", **fields):
        call = {"hook_event_name": event, "session_id": session, "transcript_path": str(self.transcript), **fields}
        runs = [lambda: title_count.handle(call, start=lambda *a: None),
                lambda: push_hook.handle(call, self.folder, lambda folder, sid: self.started.append(sid))]
        done = [run() for run in (runs if self.first == "title" else runs[::-1])]
        return done[0 if self.first == "title" else 1]

    def stop(self, text, **more):
        mark = self.hook("Stop", last_assistant_message=text, **more)
        self.says(text)
        return mark

    def prompt(self, text, **more):
        mark = self.hook("UserPromptSubmit", prompt=text, **more)
        self.owner(text)
        return mark

    def push(self, session="s-1"):
        return self_push.load(self.folder, session)

    def test_result_with_its_question_shows_one_until_the_owner_writes(self):
        # Flow (the case that started it): «Пофіксив» with a question waits for his verdict; his message shows `>` at once.
        self.name = "Design: Меню"
        self.new_transcript(self.name)
        self.job()
        self.prompt("Зроби вище")
        self.assertEqual(self.stop(ASKS), "1")
        self.assertEqual(self.stop("**Пофіксив:** ще одне\n\n**Питання:**\n\nТак добре?"), "1")
        self.assertIsNotNone(self.push()["since"])
        self.assertEqual(self.prompt("Трохи не так"), ">")
        self.assertIsNone(self.push()["since"])
        self.assertEqual(self.stop(DONE), "Z")  # it asks nothing: no number and no push
        self.assertIsNone(self.push()["since"])

    def test_no_reminder_while_another_session_is_awaited(self):
        # Flow: a question to the Lead gives «(Z)» and no reminder; after the answer the result gives «(1)» and reminders
        # counted from then, with no older question; the Lead's mark stays.
        for self.first in ("title", "push"):
            with self.subTest(first=self.first):
                shutil.rmtree(self.tmp / "state", ignore_errors=True)
                self.new_transcript()
                self.job()
                self.stop(ONE)
                self_push.update(self.folder, "s-1", critical=True, by=LEAD, sent=1, since=1000.0)
                self.assertEqual(self.push()["question"], "Видалити старі файли?")
                self.stop("**Чекаю на тебе (0):** нічого")
                self.assertEqual(self.push()["since"], 1000.0)  # a postponed question keeps its reminders
                self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
                self.started.clear()
                self.assertEqual(self.stop("Питаю в Lead."), "Z")
                record = self.push()
                self.assertEqual((record["since"], record["sent"], record["critical"], record["by"]), (None, 0, True, LEAD))
                self.assertNotIn("question", record)
                self.assertEqual(self.started, [])
                self.assertEqual(self_push.wait(self.folder, "s-1", sleep=lambda s: None,
                                                sender=lambda *a: self.fail("sent")), "gone")
                self.peer(LEAD, "ВІДПОВІДЬ - так")
                before = time.time()
                self.assertEqual(self.stop(ASKS), "1")
                record = self.push()
                self.assertGreaterEqual(record["since"], before)
                self.assertEqual(record["question"], "Так добре?")
                self.assertEqual(self.started, ["s-1"])

    def test_closed_talk_the_owner_writes_in_again(self):
        # Flow: after ЗАКРИТО nothing waits for him; he writes there again and the reply asks him.
        self.prompt("так")
        self.send(LEAD, "ЗАКРИТО - меню")
        self.assertEqual(self.stop("**Сесію закрито:** далі злиття"), "Z")
        self.assertIsNone(self.push()["since"])
        self.prompt("Ще одне")
        self.assertEqual(self.stop(ASKS), "1")
        self.assertIsNotNone(self.push()["since"])

    def test_wait_outlives_a_custom_compact_in_both_records(self):
        # Flow: a new id and an empty transcript; each hook goes on from its own stored copy.
        self.prompt("Роби")
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        self.assertEqual(self.stop("Питаю в Lead."), "Z")
        self.new_transcript()
        self.job("s-2")
        self.prompt("/continue-work-in-another-context load x.md", session="s-2")
        self.assertEqual(self.stop("Прочитав, чекаю далі.", session="s-2"), "Z")
        self.assertIsNone(self.push("s-2")["since"])
        self.assertIsNone(self.push("s-1"))

    def test_error_in_the_check_keeps_the_reminders(self):
        # Rule: any error means the wait is armed as before, never silence.
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        with unittest.mock.patch.object(talk_state, "read", side_effect=RuntimeError("x")):
            result = push_hook.handle({"hook_event_name": "Stop", "session_id": "s-1", "transcript_path": str(self.transcript),
                                       "last_assistant_message": DONE}, self.folder, lambda folder, sid: None)
        self.assertEqual(result, "armed+waiter")
        self.assertIsNotNone(self.push()["since"])

    def test_talk_with_no_link_to_the_app_has_the_same_reminders(self):
        # Edge: no job, so no title; the reminders use the same check.
        shutil.rmtree(self.tmp / "jobs")
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        self.assertIsNone(self.stop("Питаю в Lead."))
        self.assertIsNone(self.push()["since"])
        self.peer(LEAD, "ВІДПОВІДЬ - так")
        self.stop(ASKS)
        self.assertIsNotNone(self.push()["since"])

    def test_regular_check_keeps_the_hooks_mark(self):
        # Flow: the check recomputes from the transcript; it repairs a record of the version before (a talk that asks nothing held at 1).
        self.prompt("Роби")
        self.mail(LEAD, "ПИТАННЯ - меню", "ПИТАННЯ")
        self.assertEqual(self.stop("Питаю в Lead."), "Z")
        folder, (job,) = title_count.root(), title_count.read_jobs()[0]
        ahead = time.time() + 60
        self.assertEqual(title_count.refresh(folder, job, ahead)["mark"], "Z")
        self.peer(LEAD, "ВІДПОВІДЬ - так")
        self.says(ASKS)
        self.assertEqual(title_count.refresh(folder, job, ahead + 200)["mark"], "1")
        record = title_count.load(folder, "cse_1")
        self.assertNotIn("implied", record)
        self.says(DONE)
        title_count.save(folder, "cse_1", dict(record, n=1, implied=True, mark="1"))
        record = title_count.refresh(folder, job, ahead + 300)
        self.assertEqual((record["mark"], "implied" in record), ("Z", False))


if __name__ == "__main__":
    unittest.main()
