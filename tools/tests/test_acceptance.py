"""A script accepts a Manager's plain finished work (plugins/dev-kit/scripts/acceptance.py): the letter is staged, the branch merged,
the session closed, and the Lead gets one letter with the result; every doubtful case reaches the Lead as before.
Real git repositories in a temp folder; `claude` is a fake that writes down its call."""
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_mailbox  # noqa: E402  its test case class stays in its module, so its tests do not run here too
from test_mailbox import LEAD, owner, reply, stamp  # noqa: E402
import acceptance  # noqa: E402
import dev_kit_state  # noqa: E402
import docs_weekly  # noqa: E402
import session_mailbox as mailbox  # noqa: E402
import sessions  # noqa: E402

MANAGER = {"name": "M: Captions", "sessionId": "m-1", "id": "aaaabbbb", "pid": 12, "status": "idle", "state": "idle"}
# The letter of «M: Підписи до картинок», 2026-12-30, cut to its shape.
LETTER = "ГОТОВО - підписи до картинок: гілка c/captions, новішого main немає.\nПідпис - один рядок.\nПотрібно: злити."


class AcceptanceTest(test_mailbox.MailboxTestCase):
    def setUp(self):
        super().setUp()
        for key, value in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                           "GIT_COMMITTER_EMAIL": "t@t"}.items():
            os.environ[key] = value  # restored with the base class's patch
        self.git("init", "-q", "-b", "main")
        self.state = dev_kit_state.project_state_dir(self.project)  # a repository's state folder has another name
        (self.project / ".gitignore").write_text(".claude/worktrees/\n", encoding="utf-8")
        self.commit(self.project, "app.py", "1")
        self.commit(self.project, "docs/a.md", "a")
        self.tree = self.project / ".claude" / "worktrees" / "captions"
        self.git("worktree", "add", "-q", "-b", "c/captions", str(self.tree))
        self.commit(self.tree, "app.py", "2")
        self.commit(self.tree, "docs/a.md", "b")
        self.record = {"id": "m-1", "name": "M: Captions", "worktree": str(self.tree), "status": "active", "started": "2026-12-30T10:00:00+01:00"}
        self.registry([self.record])
        self.agents([LEAD, MANAGER])
        self.prompt = {"type": "user", "timestamp": stamp(600),
                       "message": {"role": "user", "content": "/dev-kit:manager Task from the Lead"}}
        self.talk_file([self.prompt, reply(5)])
        self.closed = []
        self.failing = ""

    def run_mail(self, *args):
        return self.run_main("mail", *args)

    def git(self, *args, cwd=None):
        return subprocess.run(["git", "-C", str(cwd or self.project), *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, folder, name, text):
        path = Path(folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.git("add", "-A", cwd=folder)
        self.git("commit", "-qm", name, cwd=folder)

    def registry(self, rows):
        (self.state / "sessions.json").write_text(json.dumps(rows), encoding="utf-8")

    def talk_file(self, entries):
        (self.projects / "p1" / "m-1.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")

    def step(self, argv, cwd):
        """The closing steps: the app and the phone list are not touched in a test, the rest runs for real."""
        name = next(word for word in ("rm", "archive", "end", "stop", "remove") if word in argv)
        self.closed.append(name)
        if name == self.failing:
            return 1, "No session matching aaaabbbb"
        if name in ("rm", "archive", "stop"):
            return 0, "removed aaaabbbb"
        return self.real_run(argv, cwd)

    def finish(self, text=LETTER):
        """The Manager's send, then rounds of the watcher; the letters the Lead has after them."""
        self.assertEqual(0, self.run_mail("send", "--to", "L: Proj", "--text", text)[0])
        self.real_run = acceptance.run

        def spawn(argv, cwd=None):
            self.assertEqual(0, self.run_mail(*argv[argv.index("mail") + 1:])[0])

        with mock.patch.object(docs_weekly, "spawn", spawn), mock.patch.object(acceptance, "run", self.step), \
                mock.patch.object(sessions, "find_claude", lambda: "claude"):
            self.run_mail("due")
        return [letter["text"] for letter in mailbox.folders(self.state).get("lead-1", [])]

    def head(self):
        return self.git("rev-parse", "main")

    # protects: Flow
    def test_a_plain_branch_is_merged_and_its_session_closed_before_the_lead_hears_of_it(self):
        tip = self.git("rev-parse", "c/captions")
        (text,) = self.finish()
        self.assertEqual(tip, self.head())
        self.assertTrue(text.startswith(LETTER), text)
        self.assertIn("Скрипт злив c/captions у main, не запушено. Сесію закрито", text)
        self.assertIn("Змінені документи: docs/a.md.", text)
        self.assertEqual(["end", "stop", "rm", "archive", "remove"], self.closed)
        self.assertFalse(self.tree.exists())
        self.assertEqual("main", self.git("branch", "--format=%(refname:short)"))
        self.assertEqual("done", json.loads((self.state / "sessions.json").read_text(encoding="utf-8"))[0]["status"])

    # protects: Rule
    def test_main_that_moved_in_other_files_is_merged_into_the_branch_first(self):
        self.commit(self.project, "other.py", "x")
        (text,) = self.finish()
        self.assertIn("Скрипт злив", text)
        self.assertEqual("2", self.git("show", "main:app.py"))
        self.assertEqual("x", self.git("show", "main:other.py"))

    # protects: Rule
    def test_every_doubtful_case_goes_to_the_lead_and_changes_nothing(self):
        talk = mailbox.new_letter(time.time(), "Discuss: Captions", "d-1", "L: Proj", "lead-1", "ЧЕКАЮ",
                                  "ЧЕКАЮ - на «M: Captions»", token="0001")

        def talk_letter():
            mailbox.store(self.state, talk)
            mailbox.done(self.state, [talk["id"]], time.time())

        peer = {"type": "user", "timestamp": "2026-12-30T10:01:00Z", "origin": {"kind": "peer"},
                "message": {"role": "user", "content": "ВКАЗІВКА - May message: «Discuss: Captions»"}}
        cases = {
            "dirty main": lambda: (self.project / "app.py").write_text("mine", encoding="utf-8"),
            "a new file in main": lambda: (self.project / "note.txt").write_text("mine", encoding="utf-8"),
            "main on another branch": lambda: self.git("checkout", "-qb", "side"),
            "an uncommitted file": lambda: (self.tree / "left.py").write_text("x", encoding="utf-8"),
            "a deleted file": lambda: (self.git("rm", "-q", "docs/a.md", cwd=self.tree), self.git("commit", "-qm", "d", cwd=self.tree)),
            "a renamed file": lambda: (self.git("mv", "app.py", "b.py", cwd=self.tree), self.git("commit", "-qm", "r", cwd=self.tree)),
            "an overlap": lambda: self.commit(self.project, "app.py", "3"),
            "a docs task": lambda: self.registry([{**self.record, "name": "M: Docs 2026-12-30"}]),
            "a talk's session": lambda: self.registry([{**self.record, "name": "Discuss: Captions"}]),
            "a talk waits for it": talk_letter,
            "it may message a talk": lambda: self.talk_file([self.prompt, peer, reply(5)]),
            "the owner wrote there": lambda: self.talk_file([self.prompt, owner(60), reply(5)]),
        }
        for case, change in cases.items():
            with self.subTest(case):
                self.doCleanups()
                self.setUp()
                change()
                before = self.head()
                self.assertEqual([LETTER], self.finish())
                self.assertEqual((before, []), (self.head(), self.closed))
                self.assertTrue(self.tree.exists())
        for text in ("ГОТОВО - перша частина. Потрібно: злити.", "ГОТОВО - гілка c/captions. Потрібно: злити. Лишаємо X?"):
            with self.subTest(text):
                self.doCleanups()
                self.setUp()
                self.assertEqual([text], self.finish(text))
                self.assertEqual([], self.closed)

    # protects: Edge
    def test_a_change_after_the_send_stops_the_merge_and_the_letter_says_why(self):
        self.assertEqual(0, self.run_mail("send", "--to", "L: Proj", "--text", LETTER)[0])
        self.assertEqual({}, mailbox.folders(self.state), "the lead must not start the same merge")
        (self.project / "app.py").write_text("mine", encoding="utf-8")
        before = self.head()
        (letter,) = acceptance.staged(self.state)
        note = acceptance.accept(self.state, self.project, letter, self.record, self.projects / "p1" / "m-1.jsonl", "aaaabbbb", "claude", time.time())
        self.assertIn("Скрипт не злив: у головній копії є незбережені зміни", note)
        self.assertEqual((before, []), (self.head(), acceptance.staged(self.state)))
        self.assertTrue(mailbox.folders(self.state)["lead-1"][0]["text"].endswith(note))

    # protects: Edge
    def test_a_failed_closing_step_stops_the_rest_and_is_named(self):
        self.failing = "rm"
        (text,) = self.finish()
        self.assertIn("Скрипт злив c/captions у main", text)
        self.assertIn("«claude rm» не вдалось (No session matching aaaabbbb)", text)
        self.assertEqual(["end", "stop", "rm"], self.closed)
        self.assertTrue(self.tree.exists())

    # protects: Edge
    def test_a_staged_letter_never_stays_behind(self):
        self.assertEqual(0, self.run_mail("send", "--to", "L: Proj", "--text", LETTER)[0])
        (letter,) = acceptance.staged(self.state)
        sent = mailbox.epoch(letter["sent"])
        self.assertIsNone(acceptance.due(self.state, sent + 60, lambda sender: False))
        self.assertEqual({}, mailbox.folders(self.state))
        self.assertIsNone(acceptance.due(self.state, sent + acceptance.WAIT_S, lambda sender: False))  # its turn never ended
        self.assertIn("Скрипт не злив", mailbox.folders(self.state)["lead-1"][0]["text"])
        acceptance.stage(self.state, letter)
        self.assertEqual(letter["id"], acceptance.due(self.state, sent, lambda sender: True)["id"])
        self.assertIsNone(acceptance.due(self.state, sent + 10, lambda sender: True), "one run at a time")
        self.assertIsNone(acceptance.due(self.state, sent + acceptance.RUN_S, lambda sender: True))  # the run died
        self.assertEqual([], acceptance.staged(self.state))
        self.assertIn("не закінчив", mailbox.folders(self.state)["lead-1"][0]["text"])


for inherited in [name for name in dir(test_mailbox.MailboxTestCase) if name.startswith("test")]:
    setattr(AcceptanceTest, inherited, None)  # the fixture is reused, not its tests


if __name__ == "__main__":
    unittest.main()
