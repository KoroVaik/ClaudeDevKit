import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "plugins" / "dev-kit" / "scripts"))
import dev_kit_state  # noqa: E402
import session_mailbox as mailbox  # noqa: E402  the dev-kit session mailbox
import sessions  # noqa: E402

LEAD = {"name": "L: Proj", "sessionId": "lead-1", "pid": 11}
SENDER = {"name": "M: a", "sessionId": "m-1", "pid": 12}
ECHO = re.compile(r"^mail sent \| to=(.+) \| id=(\d{14}-[0-9a-f]{4}) \| kind=(\S+) \| wait=(\S+)$")


def stamp(seconds_ago):
    return datetime.fromtimestamp(time.time() - seconds_ago, timezone.utc).isoformat().replace("+00:00", "Z")


def owner(seconds_ago, text="питання"):
    return {"type": "user", "timestamp": stamp(seconds_ago), "message": {"role": "user", "content": text}}


def reply(seconds_ago, text="відповідь"):
    return {"type": "assistant", "timestamp": stamp(seconds_ago),
            "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def tool_use(seconds_ago):
    return {"type": "assistant", "timestamp": stamp(seconds_ago),
            "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "t", "name": "Bash", "input": {}}]}}


class MailboxTestCase(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.project = tmp / "work"
        self.project.mkdir()
        self.projects = tmp / "projects"
        (self.projects / "p1").mkdir(parents=True)
        self.agents_file = tmp / "agents.json"
        env = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(tmp / "state"), "DEV_KIT_PROJECTS_DIR": str(self.projects),
                                           "DEV_KIT_JOBS_DIR": str(tmp / "jobs"), "RECORDS_DIR": str(tmp / "records"),
                                           "DEV_KIT_AGENTS_JSON": str(self.agents_file), "CLAUDE_CODE_SESSION_ID": "m-1"})
        env.start()
        self.addCleanup(env.stop)
        self.state = dev_kit_state.project_state_dir(self.project)
        self.agents([LEAD, SENDER])

    def agents(self, entries):
        self.agents_file.write_text(json.dumps(entries), encoding="utf-8")

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sessions.main(["--project", str(self.project), *argv])
        return code, out.getvalue(), err.getvalue()

    def send(self, to, text, *extra):
        return self.run_main("mail", "send", "--to", to, "--text", text, *extra)

    def transcript(self, session_id, entries):
        lines = [json.dumps(entry, ensure_ascii=False) for entry in entries]
        (self.projects / "p1" / f"{session_id}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def due(self):
        code, out, err = self.run_main("mail", "due")
        self.assertEqual(0, code, err)
        return [json.loads(line) for line in out.splitlines() if line.startswith("{")]

    def next_due(self):
        out = self.run_main("mail", "due")[1]
        found = [float(line.split()[1]) for line in out.splitlines() if line.startswith("next-due ")]
        return found[0] if found else None

    def put(self, to, to_id, text, wait=None, ago=0, kind="ГОТОВО", token="0000"):
        letter = mailbox.new_letter(time.time() - ago, "M: a", "m-1", to, to_id, kind, text, wait, "x" if wait else None,
                                    token)
        mailbox.store(self.state, letter)
        return letter["id"]

    def test_send_to_lead_stores_the_letter_and_echoes(self):  # Flow
        code, out, err = self.send("L: Proj", "ГОТОВО - зроблено\nдеталі")
        self.assertEqual(0, code, err)
        lines = out.splitlines()
        match = ECHO.match(lines[0])
        self.assertEqual(("L: Proj", "ГОТОВО", "-"), (match.group(1), match.group(3), match.group(4)), lines[0])
        self.assertEqual(["ГОТОВО - зроблено", "деталі"], lines[1:3])
        self.assertRegex(lines[3], r"^closing line: «\$\\color\{5F6875\}\{\\small\\textsf\{Done: Lead - merges the work and closes the "
                                   r"session \(by \d\d:\d\d\)\}\}\$»$")
        self.assertRegex(lines[4], r"^closing line in a Ukrainian chat: «\$\\color\{5F6875\}\{\\small\\textsf\{Готово: Lead - зіллє роботу "
                                   r"і закриє сесію \(до \d\d:\d\d\)\}\}\$»$")
        letter = json.loads((self.state / "mail" / "lead-1" / f"{match.group(2)}.json").read_text(encoding="utf-8"))
        self.assertEqual(("M: a", "m-1", "lead-1", None), (letter["from"], letter["from_id"], letter["to_id"],
                                                          letter["wait_min"]))

    def test_a_letter_reaches_a_lead_that_carries_a_title_mark(self):  # Bug: 2026-12-25, a lead after `claude respawn`
        self.agents([{**LEAD, "name": "(Z) L: Proj"}, SENDER])
        for to in ("L: Proj", "(Z) L: Proj"):
            code, _out, err = self.send(to, "ГОТОВО - зроблено")
            self.assertEqual(0, code, err)
        self.assertEqual(["L: Proj"], [item["to"] for item in self.due()])

    def elsewhere(self):
        """Two git projects and a Claude folder that is a repository too, with a job's temp folder inside; the current
        folder is that temp folder. Returns the two projects."""
        base = self.project.parent
        one, two, claude = base / "one", base / "two", base / "claude"
        for repo in (one, two, claude):
            repo.mkdir()
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
        inside = claude / "jobs" / "a1" / "tmp"
        inside.mkdir(parents=True)
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(claude)})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(inside)
        return one, two

    def bare(self, *argv):
        """A command with no --project."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sessions.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def letters(self, project):
        return mailbox.folders(dev_kit_state.project_state_dir(project, create=False))

    def test_send_from_the_claude_folder_reaches_the_receivers_project(self):  # Bug: 2026-12-23, letters lay in ~/.claude's store
        one, two = self.elsewhere()
        state = Path(os.environ["DEV_KIT_STATE_DIR"])
        before = {path.name for path in state.iterdir()}
        self.agents([{**LEAD, "cwd": str(one)}, {**SENDER, "cwd": str(two)}])
        code, out, err = self.bare("mail", "send", "--to", "L: Proj", "--text", "ГОТОВО - зроблено")
        self.assertEqual(0, code, err)
        self.assertEqual(["lead-1"], list(self.letters(one)))
        self.assertEqual({dev_kit_state.folder_name(one)}, {path.name for path in state.iterdir()} - before)
        code, out, _ = self.bare("mail", "read", "--self", "lead-1")
        self.assertEqual(0, code)
        self.assertIn("зроблено", out)
        os.chdir(two)  # another project's folder: the same store
        self.assertEqual(0, self.bare("mail", "send", "--to", "L: Proj", "--text", "ГОТОВО - друге")[0])
        self.assertEqual((1, 0), (len(self.letters(one)["lead-1"]), len(self.letters(two))))

    def test_send_refuses_when_the_receivers_project_cannot_be_told(self):  # Bug: 2026-12-23, never `mail sent` for a lost letter
        one, two = self.elsewhere()
        gone = str(one / "deleted")
        for entries in ([LEAD], [{**LEAD, "cwd": gone}], [{**LEAD, "cwd": os.getcwd()}],
                        [{**LEAD, "cwd": str(one)}, {**LEAD, "sessionId": "lead-2", "cwd": str(two)}]):
            self.agents(entries)
            code, out, err = self.bare("mail", "send", "--to", "L: Proj", "--text", "ГОТОВО - зроблено")
            self.assertEqual((2, ""), (code, out), entries)
            self.assertIn("nothing sent", err)
        self.assertEqual([], list(Path(os.environ["DEV_KIT_STATE_DIR"]).rglob("mail")))
        code = self.bare("--project", str(two), "mail", "send", "--to", "L: Proj", "--text", "ГОТОВО - зроблено")[0]
        self.assertEqual((0, ["lead-2"]), (code, list(self.letters(two))))  # --project picks one of two

    def test_send_to_the_lead_from_a_worktree(self):  # Flow: the usual send of a Manager
        one, _ = self.elsewhere()
        git = ["git", "-C", str(one), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        tree = one / ".claude" / "worktrees" / "a"
        subprocess.run([*git, "worktree", "add", "-q", str(tree)], check=True, capture_output=True)
        self.agents([{**LEAD, "cwd": str(one)}, {**SENDER, "cwd": str(tree)}])
        for folder in (tree, one):
            os.chdir(folder)
            self.assertEqual(0, self.bare("mail", "send", "--to", "L: Proj", "--text", "ГОТОВО - зроблено")[0])
        self.assertEqual(0, self.bare("--project", str(tree), "mail", "send", "--to", "L: Proj", "--text", "ГОТОВО - x")[0])
        self.assertEqual(3, len(self.letters(one)["lead-1"]))

    def test_progress_clock_and_handoff_from_the_claude_folder_use_the_sessions_project(self):  # Bug: 2026-12-23
        one, _ = self.elsewhere()
        self.agents([{**LEAD, "cwd": str(one)}, {**SENDER, "cwd": str(one)}])
        self.assertEqual(0, self.bare("add", "--id", "m-1", "--name", "M: a", "--worktree", "wt", "--task", "t")[0])
        code, out, err = self.bare("mail", "send", "--to", "L: Proj", "--text", "ПРОГРЕС - лишилось ~40 хв: тести")
        self.assertEqual(0, code, err)
        self.assertIn("next report due", out)
        self.assertEqual(0, self.bare("handoff", "save", "--session", "m-1", "--file", "a.md")[0])
        self.assertEqual(0, self.bare("handoff", "save", "--file", "b.md")[0])
        store = dev_kit_state.project_state_dir(one, create=False)
        for name in ("sessions.json", "report-clock.json", "handoff-m-1.json", "handoff.json"):
            self.assertTrue((store / name).is_file(), name)

    def test_state_writes_with_no_project_are_refused(self):  # Bug: 2026-12-23, state written where nobody reads it
        self.elsewhere()
        self.agents([])
        loose = self.project.parent / "loose"  # in no repository
        loose.mkdir()
        before = sorted(Path(os.environ["DEV_KIT_STATE_DIR"]).rglob("*"))
        for folder in (os.getcwd(), loose):
            os.chdir(folder)
            for argv in (["add", "--id", "x-1", "--name", "M: x", "--worktree", "w", "--task", "t"], ["end", "--id", "x-1"],
                         ["rekey", "--old", "a", "--new", "b"], ["mark", "--kind", "gone", "--id", "x", "--key", "k"],
                         ["restart", "request", "--version", "1"], ["handoff", "save", "--file", "a.md"], ["handoff", "clear"], ["mail", "read"]):
                code, _, err = self.bare(*argv)
                self.assertEqual(1, code, argv)
                self.assertIn("not in a project", err, argv)
        self.assertEqual(before, sorted(Path(os.environ["DEV_KIT_STATE_DIR"]).rglob("*")))

    def test_a_repository_wins_over_the_plain_folder_a_session_started_in(self):  # Edge: a session started in the home folder
        one, _ = self.elsewhere()
        self.agents([{**SENDER, "cwd": str(self.project)}])
        os.chdir(one)
        self.assertEqual(0, self.bare("handoff", "save", "--file", "a.md")[0])
        self.assertTrue((dev_kit_state.project_state_dir(one, create=False) / "handoff.json").is_file())

    def test_archive_of_a_bridge_runs_from_any_folder(self):  # Rule: the watcher calls it with no --project
        self.elsewhere()
        self.agents([])
        with mock.patch.object(sessions, "cmd_archive", return_value=0) as archive:
            self.assertEqual(0, self.bare("archive", "--bridge", "b-1")[0])
        archive.assert_called_once()

    def test_send_an_info_letter_with_no_wait(self):  # Rule: ДО ВІДОМА goes through the mailbox, takes no wait
        code, out, err = self.send("L: Proj", "ДО ВІДОМА - тест пройдено")
        self.assertEqual(0, code, err)
        self.assertIn("| kind=ДО ВІДОМА | wait=-", out.splitlines()[0])
        self.assertNotEqual(0, self.send("L: Proj", "ДО ВІДОМА - x", "--wait", "5", "--why", "y")[0])

    def test_send_to_a_registry_session_with_wait(self):  # Flow
        self.run_main("add", "--id", "m-2", "--name", "M: b", "--worktree", "wt", "--task", "t")
        self.agents([LEAD, SENDER, {"name": "M: b", "sessionId": "m-2", "pid": 13}])
        code, out, err = self.send("M: b", "ПИТАННЯ - злити?", "--wait", "10", "--why", "не горить")
        self.assertEqual(0, code, err)
        self.assertEqual("10", ECHO.match(out.splitlines()[0]).group(4))
        self.assertEqual(1, len(list((self.state / "mail" / "m-2").glob("*.json"))))

    def test_refusals_and_their_exit_codes(self):  # Rule: the contract's exit 2 and 3
        self.run_main("add", "--id", "o-1", "--name", "Own", "--worktree", "wt", "--task", "t", "--owner")
        self.agents([LEAD, SENDER, {"name": "Own", "sessionId": "o-1", "pid": 14}])
        for text, extra in (("ВІДПОВІДЬ - так, зливай", ()), ("ПИТАННЯ терміново - сервер впав, що робити?", ())):
            code, out, _ = self.send("L: Proj", text, *extra)
            self.assertEqual(3, code, text)
            self.assertTrue(out.startswith("send this with SendMessage: "), out)
        self.assertEqual(3, self.send("Own", "ГОТОВО - зроблено")[0])
        for to, text, extra in (("L: Proj", "ПИТАННЯ - злити?", ()), ("L: Proj", "ПИТАННЯ - злити?", ("--wait", "5")),
                                ("L: Proj", "ГОТОВО - зроблено", ("--wait", "5", "--why", "x")),
                                ("L: Proj", "ПИТАННЯ - злити?", ("--wait", "0", "--why", "x")),
                                ("L: Gone", "ГОТОВО - зроблено", ()), ("L: Proj", "зроблено", ()),
                                ("L: Proj", "ГОТОВО - ок", ())):
            code, _, err = self.send(to, text, *extra)
            self.assertEqual(2, code, (to, text, extra))
            self.assertTrue(err, text)
        self.assertFalse((self.state / "mail").exists())

    def test_read_prints_whole_letters_and_moves_them_to_done(self):  # Flow
        self.put("L: Proj", "lead-1", "ГОТОВО - перший", token="0001")
        self.put("L: Proj", "lead-1", "ЧЕКАЮ - другий", kind="ЧЕКАЮ", token="0002")
        code, out, _ = self.run_main("mail", "read", "--self", "lead-1")
        self.assertEqual(0, code)
        lines = out.splitlines()
        self.assertEqual("Mailbox: 2 letters (read them like messages from those sessions).", lines[0])
        self.assertRegex(lines[1], r"^ГОТОВО from «M: a» \(\d\d:\d\d\): перший$")
        self.assertRegex(lines[2], r"^ЧЕКАЮ from «M: a» \(\d\d:\d\d\): другий$")
        self.assertEqual(2, len(list((self.state / "mail" / "lead-1" / "done").glob("*.json"))))
        self.assertEqual("no letters\n", self.run_main("mail", "read", "--self", "lead-1")[1])

    def test_due_waits_for_the_talk_but_not_for_short_or_expired_waits(self):  # Rule: talk gate (point 3, 4)
        plain = self.put("L: Proj", "lead-1", "ЧЕКАЮ - ревʼю", kind="ЧЕКАЮ", token="0001")
        self.transcript("lead-1", [owner(3600), reply(3500)])
        rows = self.due()
        self.assertEqual([("L: Proj", "lead-1", [plain])], [(r["to"], r["to_id"], r["ids"]) for r in rows])
        self.assertIn("ЧЕКАЮ from «M: a»", rows[0]["text"])
        self.transcript("lead-1", [owner(30)])  # the owner just wrote, no reply yet
        self.assertEqual([], self.due())
        short = self.put("L: Proj", "lead-1", "ПИТАННЯ - так?", wait=2, kind="ПИТАННЯ", token="0002")
        self.assertEqual([[short]], [r["ids"] for r in self.due()])
        mailbox.done(self.state, [short], time.time())
        expired = self.put("L: Proj", "lead-1", "ЗАСТРЯГ - тест", wait=10, ago=700, kind="ЗАСТРЯГ", token="0003")
        self.put("L: Proj", "lead-1", "ПИТАННЯ - пізніше", wait=10, kind="ПИТАННЯ", token="0004")
        self.assertEqual([[expired]], [r["ids"] for r in self.due()])

    def test_ready_letter_is_due_during_a_talk_and_others_stay_held(self):  # Rule: owner 2026-12-13, ГОТОВО never held
        held = self.put("L: Proj", "lead-1", "ЧЕКАЮ - ревʼю", kind="ЧЕКАЮ", token="0001")
        ready = self.put("L: Proj", "lead-1", "ГОТОВО - зроблено", token="0002")
        short = self.put("L: Proj", "lead-1", "ПИТАННЯ - так?", wait=2, kind="ПИТАННЯ", token="0003")
        self.transcript("lead-1", [owner(30)])
        rows = self.due()
        self.assertEqual([[ready, short]], [r["ids"] for r in rows])
        self.assertNotIn("ЧЕКАЮ", rows[0]["text"])
        self.assertIn(held, self.run_main("mail", "ids")[1].split())

    def test_next_due_names_when_a_held_letter_comes(self):  # Flow: the watcher's 5-second look starts a round then
        self.put("L: Proj", "lead-1", "ЧЕКАЮ - ревʼю", kind="ЧЕКАЮ", token="0001")
        self.transcript("lead-1", [owner(60), reply(10)])  # talk ends 10 s from now
        self.assertAlmostEqual(time.time() + 10, self.next_due(), delta=3)
        self.transcript("lead-1", [owner(30)])  # no reply yet: looked at again TALK_AFTER_REPLY s from now
        self.assertAlmostEqual(time.time() + mailbox.TALK_AFTER_REPLY, self.next_due(), delta=3)
        self.transcript("lead-1", [owner(3600), reply(3500)])  # no talk: all due, nothing held
        self.assertIsNone(self.next_due())

    def test_progress_letters_alone_wait_for_another_letter(self):  # Bug: retro 2026-12-24, each one woke the Lead
        first = self.put("L: Proj", "lead-1", "ПРОГРЕС - лишилось ~40 хв: тести", kind="ПРОГРЕС", token="0001", ago=900)
        second = self.put("L: Proj", "lead-1", "ПРОГРЕС - лишилось ~20 хв: тести", kind="ПРОГРЕС", token="0002")
        self.assertEqual([], self.due())
        self.assertIsNone(self.next_due())
        self.transcript("lead-1", [owner(30)])  # a talk: no 20-second looks for letters that wake nobody
        self.assertEqual([], self.due())
        self.assertIsNone(self.next_due())
        self.transcript("lead-1", [owner(3600), reply(3500)])
        self.assertEqual({first, second}, set(self.run_main("mail", "ids")[1].split()), "kept, not dropped")
        other = self.put("L: Proj", "lead-1", "ЧЕКАЮ - ревʼю", kind="ЧЕКАЮ", token="0003")
        self.assertEqual([{first, second, other}], [set(row["ids"]) for row in self.due()])

    def test_a_scripts_quiet_letter_wakes_nobody_and_a_plain_one_comes_at_once(self):  # Contract: pc-kit's pc_memory.py
        post = ("mail", "post", "--from", "пам'ять ПК", "--text", "ДО ВІДОМА - закрито", "--to")
        code, out, err = self.run_main(*post, "L: Proj", "--quiet")
        self.assertEqual((0, True, []), (code, out.startswith("mail posted | to=L: Proj"), self.due()), err)
        self.assertEqual(0, self.run_main(*post, "L: Proj")[0])
        self.assertEqual(2, len(self.due()[0]["ids"]))
        self.assertIn("пам'ять ПК", self.run_main("mail", "read", "--self", "lead-1")[1])
        self.agents([SENDER])  # the lead is not live: its letter waits for it
        self.assertEqual(0, self.run_main(*post, "L: Proj")[0])
        self.assertEqual(1, self.run_main(*post, "M: нема")[0])
        self.agents([dict(LEAD, sessionId="lead-2"), SENDER])
        self.assertEqual(1, len(self.due()[0]["ids"]))
        self.assertIn("закрито", self.run_main("mail", "read", "--self", "lead-2")[1])

    def test_a_grown_progress_letter_comes_at_once(self):  # Rule: the owner sees the new time left at once
        plain = self.put("L: Proj", "lead-1", "ПРОГРЕС - лишилось ~20 хв: тести", kind="ПРОГРЕС", token="0001", ago=60)
        code, out, err = self.send("L: Proj", "ПРОГРЕС - лишилось ~2 год: тести; виросло: запустив усі тести")
        self.assertEqual(0, code, err)
        grown = ECHO.match(out.splitlines()[0]).group(2)
        self.assertEqual([{plain, grown}], [set(row["ids"]) for row in self.due()])
        self.transcript("lead-1", [owner(30)])
        self.assertEqual([[grown]], [row["ids"] for row in self.due()], "during a talk too")

    def test_due_skips_a_receiver_with_a_saved_handoff_or_not_live(self):  # Rule: no letter to a context mid-move
        self.put("L: Proj", "lead-1", "ГОТОВО - зроблено")
        (self.state / "handoff.json").write_text(json.dumps({"file": "h.md", "saved": 1}), encoding="utf-8")
        self.assertEqual([], self.due())
        (self.state / "handoff.json").write_text(json.dumps({"file": "h.md", "saved": 1, "paused": True}), encoding="utf-8")
        self.assertEqual(1, len(self.due()), "a letter wakes a paused session")
        (self.state / "handoff.json").unlink()
        self.agents([SENDER])
        self.assertEqual([], self.due())

    def test_due_rekeys_letters_after_a_new_session_id(self):  # Edge: a /clear move gives a new id
        self.run_main("add", "--id", "m-old", "--name", "M: b", "--worktree", "wt", "--task", "t")
        letter = self.put("M: b", "m-old", "ГОТОВО - зроблено")
        self.agents([LEAD, SENDER, {"name": "M: b", "sessionId": "m-new", "pid": 15}])
        self.assertEqual([("m-new", [letter])], [(r["to_id"], r["ids"]) for r in self.due()])
        self.assertTrue((self.state / "mail" / "m-new" / f"{letter}.json").is_file())
        self.assertFalse(list((self.state / "mail" / "m-old").glob("*.json")))

    def test_long_batch_switches_to_the_list_form(self):  # Edge: one-shot size cap
        for i in range(12):
            self.put("L: Proj", "lead-1", "ГОТОВО - " + "довгий текст " * 20, token=f"{i:04x}")
        text = self.due()[0]["text"]
        lines = text.splitlines()
        self.assertEqual(14, len(lines))
        self.assertTrue(lines[0].startswith("Mailbox: 12 letters"))
        self.assertRegex(lines[1], r"^ГОТОВО from «M: a»: .{80}\.\.\. \(no wait\)$")
        self.assertEqual(mailbox.READ_HINT, lines[-1])

    def test_ids_done_and_cleanup(self):  # Flow
        first = self.put("L: Proj", "lead-1", "ГОТОВО - 1", token="0001")
        second = self.put("L: Proj", "lead-1", "ГОТОВО - 2", token="0002")
        self.assertEqual([first, second], self.run_main("mail", "ids")[1].split())
        self.assertEqual(0, self.run_main("mail", "done", "--ids", f"{first},missing")[0])
        self.assertEqual([second], self.run_main("mail", "ids")[1].split())
        old = time.time() - 15 * 86400
        mailbox.done(self.state, [second], old)
        self.run_main("mail", "ids")  # any mail call cleans up
        kept = [path.stem for path in (self.state / "mail" / "lead-1" / "done").glob("*.json")]
        self.assertEqual([first], kept)

    def test_talk_command_and_rules(self):  # Rule: talk window 20 s after the reply (owner 2026-12-13)
        self.transcript("lead-1", [owner(60), reply(15)])
        self.assertEqual("talk\n", self.run_main("mail", "talk", "--id", "lead-1")[1])
        self.transcript("lead-1", [owner(60), reply(25)])
        self.assertEqual("free\n", self.run_main("mail", "talk", "--id", "lead-1")[1])
        self.assertEqual("free\n", self.run_main("mail", "talk", "--id", "nobody")[1])
        now = time.time()
        newest_first = lambda entries: list(reversed(entries))  # noqa: E731
        self.assertTrue(mailbox.talk(newest_first([owner(600), reply(500), tool_use(499)]), now))  # mid-turn text
        self.assertFalse(mailbox.talk(newest_first([owner(31 * 60)]), now))
        self.assertTrue(mailbox.talk(newest_first([owner(29 * 60)]), now))
        peer = {"type": "user", "timestamp": stamp(10), "origin": {"kind": "peer", "body": "x"}, "message": {"content": "x"}}
        self.assertFalse(mailbox.talk(newest_first([owner(600), reply(500), peer]), now))

    def test_owner_message_queued_mid_turn_starts_a_talk(self):  # Bug: review 2026-12-04, queued owner prompt missed
        def queued(seconds_ago, kind="human"):
            return {"type": "attachment", "timestamp": stamp(seconds_ago),
                    "attachment": {"type": "queued_command", "commandMode": "prompt", "prompt": "стоп, зачекай",
                                   "origin": {"kind": kind}}}
        self.transcript("lead-1", [owner(3600), reply(3500), tool_use(20), queued(10)])
        self.assertEqual("talk\n", self.run_main("mail", "talk", "--id", "lead-1")[1])
        self.transcript("lead-1", [owner(3600), reply(3500), tool_use(20), queued(10, "peer")])
        self.assertEqual("free\n", self.run_main("mail", "talk", "--id", "lead-1")[1])

    def test_text_file_and_stdin_encodings(self):  # Edge: Windows tools write UTF-16 or BOM files
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        for name, data in (("bom.md", "ГОТОВО - зроблено".encode("utf-8-sig")),
                           ("u16.md", "ГОТОВО - зроблено".encode("utf-16"))):
            (folder / name).write_bytes(data)
            code, out, err = self.run_main("mail", "send", "--to", "L: Proj", "--text-file", str(folder / name))
            self.assertEqual(0, code, err)
            self.assertEqual("ГОТОВО - зроблено", out.splitlines()[1])
        (folder / "bad.md").write_bytes(b"\xc3\x28 bad")
        code, _, err = self.run_main("mail", "send", "--to", "L: Proj", "--text-file", str(folder / "bad.md"))
        self.assertEqual(2, code)
        self.assertIn("not UTF-8", err)
        stdin = io.TextIOWrapper(io.BytesIO("ГОТОВО - з stdin".encode("utf-8")), encoding="cp1252")
        with mock.patch.object(sys, "stdin", stdin):
            code, out, err = self.run_main("mail", "send", "--to", "L: Proj", "--text", "-")
        self.assertEqual(0, code, err)
        self.assertEqual("ГОТОВО - з stdin", out.splitlines()[1])

    # ---- `mail late`: the reason line for a Manager whose ГОТОВО is not merged in 5 minutes (owner 2026-12-13) ----

    def late(self, *extra):
        code, out, err = self.run_main("mail", "late", *extra)
        self.assertEqual(0, code, err)
        return [json.loads(line) for line in out.splitlines()]

    @staticmethod
    def hhmm(seconds_ago):
        return datetime.fromtimestamp(time.time() - seconds_ago).strftime("%H:%M")

    def late_setup(self, read=True, lead_status="idle"):
        self.run_main("add", "--id", "m-1", "--name", "M: a", "--worktree", "wt", "--task", "t")
        self.agents([dict(LEAD, status=lead_status), SENDER])
        letter = self.put("L: Proj", "lead-1", "ГОТОВО - зроблено", ago=400)
        if read:
            mailbox.done(self.state, [letter], time.time() - 300)
        return letter

    def test_late_unknown_reason_once_until_it_changes(self):  # Rule: one line per reason, a new one on a change
        letter = self.late_setup()
        rows = self.late()
        line = f"**Не злито:** Лід - лист у нього, причина невідома (з {self.hhmm(400)})"
        self.assertEqual([{"to": "M: a", "to_id": "m-1", "key": f"{letter}|unknown", "text": mailbox.LATE_HEAD + line}], rows)
        self.assertEqual(1, len(self.late()), "not delivered yet: listed again")
        self.assertEqual(0, self.run_main("mail", "late-mark", "--id", "m-1", "--key", f"{letter}|unknown")[0])
        self.assertEqual([], self.late(), "the same reason after the new deadline sends nothing")
        failed = time.time() - 120
        rows = self.late("--wake-failed", str(failed))
        self.assertEqual([(f"{letter}|down", mailbox.LATE_HEAD + f"**Не злито:** Лід - не відповідає, PC Service пробує ще (з {mailbox.clock(failed)})")],
                         [(r["key"], r["text"]) for r in rows])

    def test_late_busy_and_owner_reasons(self):  # Rule: the Lead's running turn, on other work or answering the owner
        self.late_setup(read=False, lead_status="busy")
        peer = {"type": "user", "timestamp": stamp(200), "isMeta": True, "origin": {"kind": "peer"}, "message": {"content": "x"}}
        self.transcript("lead-1", [owner(3600), reply(3500), peer, tool_use(100)])
        deadline = self.hhmm(-300)
        self.assertEqual([f"**Не злито:** Лід - зайнятий іншою роботою з {self.hhmm(200)} (новий строк {deadline})"],
                         [r["text"][len(mailbox.LATE_HEAD):] for r in self.late()])
        self.transcript("lead-1", [owner(3600), reply(3500), owner(90), tool_use(60)])
        self.assertEqual([f"**Не злито:** Лід - відповідає тобі з {self.hhmm(90)} (новий строк {deadline})"],
                         [r["text"][len(mailbox.LATE_HEAD):] for r in self.late()])

    def test_late_nothing_when_answered_early_or_sender_ended(self):  # Rule: the Manager already shows the Lead's reason
        letter = self.late_setup()
        send = {"type": "assistant", "timestamp": stamp(60), "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "s", "name": "SendMessage",
             "input": {"to": "M: a", "message": "ВКАЗІВКА - Не зливаю: у головній копії незбережені зміни."}}]}}
        self.transcript("lead-1", [owner(3600), reply(3500), send])
        self.assertEqual([], self.late())
        self.assertEqual({"m-1": f"{letter}|answered"}, mailbox.late_state(self.state))
        self.transcript("lead-1", [owner(3600), reply(3500)])
        self.run_main("end", "--id", "m-1")
        self.assertEqual([], self.late(), "merged: the Lead ended the Manager")
        self.assertEqual({}, mailbox.late_state(self.state))
        self.run_main("add", "--id", "m-1", "--name", "M: a", "--worktree", "wt", "--task", "t")
        self.put("L: Proj", "lead-1", "ГОТОВО - ще", ago=60, token="0009")
        self.assertEqual([], self.late(), "under 5 minutes")

    def test_late_nothing_when_the_part_is_on_main(self):  # Bug: 2026-12-24, «Не злито» after the merge of a task's part
        def git(*args, ago=None):
            when = {} if ago is None else {"GIT_COMMITTER_DATE": stamp(ago), "GIT_AUTHOR_DATE": stamp(ago)}
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.project, check=True,
                           capture_output=True, env={**os.environ, **when})
        git("init", "-b", "main")
        git("commit", "--allow-empty", "-m", "old", ago=9000)
        git("worktree", "add", "-b", "c/a", "wt")
        self.state = dev_kit_state.project_state_dir(self.project)  # a repository now: another key
        letter = self.late_setup()
        registry = self.state / mailbox.REGISTRY
        text = registry.read_text(encoding="utf-8")
        started = next(r["started"] for r in mailbox.registry(self.state) if r["id"] == "m-1")
        registry.write_text(text.replace(started, stamp(3000)), encoding="utf-8")
        self.assertEqual(1, len(self.late()), "no commit of its own: main holds only the old one")
        git("-C", "wt", "commit", "--allow-empty", "-m", "part 1", ago=600)
        self.assertEqual(1, len(self.late()), "not on main yet")
        git("merge", "--ff-only", "c/a")
        git("-C", "wt", "commit", "--allow-empty", "-m", "part 2 goes on", ago=100)
        self.assertEqual([], self.late())
        self.assertEqual({"m-1": f"{letter}|merged"}, mailbox.late_state(self.state))

    def test_wakeable(self):  # Rule: which receivers the hook and send route to the mailbox
        self.run_main("add", "--id", "m-2", "--name", "M: b", "--worktree", "wt", "--task", "t")
        self.run_main("add", "--id", "o-1", "--name", "Own", "--worktree", "wt", "--task", "t", "--owner")
        self.assertTrue(mailbox.wakeable("L: Proj", self.state))
        self.assertTrue(mailbox.wakeable("M: b", self.state))
        self.assertFalse(mailbox.wakeable("Own", self.state))
        self.assertFalse(mailbox.wakeable("M: unknown", self.state))


if __name__ == "__main__":
    unittest.main()
