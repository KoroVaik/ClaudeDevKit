"""The marks that take old background chats off the desktop app's list (plugins/dev-kit/scripts/old_chats.py), against
throwaway projects, jobs and sessions folders."""
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
import unittest.mock
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "scripts"))
import old_chats  # noqa: E402
import title_count  # noqa: E402

HOUR = 3600


class OldChatsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for name in ("jobs", "sessions", "projects/P"):
            (self.tmp / name).mkdir(parents=True)
        env = unittest.mock.patch.dict(os.environ, {
            "DEV_KIT_JOBS_DIR": str(self.tmp / "jobs"), "DEV_KIT_PROJECTS_DIR": str(self.tmp / "projects"),
            "DEV_KIT_STATE_DIR": str(self.tmp / "state")})
        env.start()
        self.addCleanup(env.stop)

    def chat(self, sid, kinds=("bg", "bg"), age=HOUR):
        path = self.tmp / "projects" / "P" / f"{sid}.jsonl"
        rows = [{"type": "custom-title", "customTitle": "L: Proj", "sessionId": sid}]
        rows += [{"type": "user", "uuid": str(n), **({"sessionKind": kind} if kind else {})} for n, kind in enumerate(kinds)]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        os.utime(path, (time.time() - age,) * 2)
        return path

    def job(self, name, **data):
        (self.tmp / "jobs" / name).mkdir()
        (self.tmp / "jobs" / name / "state.json").write_text(json.dumps(data), encoding="utf-8")

    def mark_file(self, sid):
        return self.tmp / "projects" / "P" / sid / "archived.json"

    def test_old_background_chat_gets_the_apps_own_mark(self):
        # Flow: the row a compact leaves goes; the app is proven to take only this compact form.
        path = self.chat("old")
        before = path.read_bytes()
        self.assertEqual((["old"], []), old_chats.run())
        self.assertRegex(self.mark_file("old").read_text(encoding="utf-8"),
                         re.compile(r'\A\{"archived":true,"at":"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z","by":"sdk"\}\Z'))
        self.assertEqual(before, path.read_bytes())
        self.assertEqual(([], []), old_chats.run())  # the mark is valid: not written again

    def test_only_an_old_chat_of_a_background_session_is_marked(self):
        # Rule: a chat in use, or one the owner runs himself, stays in his list.
        self.job("j1", sessionId="before-compact", resumeSessionId="resumed", linkScanPath="C:\\x\\P\\scanned.jsonl")
        self.job("j2", sessionId="first")
        (self.tmp / "sessions" / "1.json").write_text('{"pid": 1, "sessionId": "process"}', encoding="utf-8")
        for sid in ("before-compact", "resumed", "scanned", "first", "process"):
            self.chat(sid)
        self.chat("own", kinds=(None, None))
        self.chat("went-on-in-a-terminal", kinds=("bg", None))
        self.chat("no-messages", kinds=())
        self.chat("fresh", age=5 * 60)
        self.chat("out-of-the-window", age=49 * HOUR)
        self.assertEqual((["before-compact"], []), old_chats.run())

    def test_current_chat_is_marked_only_when_it_shows_beside_its_remote_control_row(self):
        # Rule: a live session keeps one row; with no Remote Control row its chat is the only one, so it stays.
        now = time.time()
        for pid, (sid, age, link) in enumerate((("idle-a-day", 25, "session_a"), ("idle-an-hour", 1, "session_b"),
                                                ("no-remote-control", 25, None), ("two-processes", 25, "session_c"),
                                                ("two-processes", 1, "session_c"))):
            record = {"pid": pid, "sessionId": sid, "updatedAt": (now - age * HOUR) * 1000, "bridgeSessionId": link}
            (self.tmp / "sessions" / f"{pid}.json").write_text(json.dumps(record), encoding="utf-8")
            self.chat(sid)
        self.job("j1", sessionId="idle-a-day")
        self.assertEqual((["idle-a-day"], []), old_chats.run(now))

    def test_unreadable_jobs_or_sessions_mark_nothing(self):
        # Edge: without them a current chat looks like an old one.
        self.chat("old")
        self.job("j1", sessionId="x")
        for path in (self.tmp / "jobs" / "j1" / "state.json", self.tmp / "sessions" / "1.json"):
            with self.subTest(path=path.name):
                path.write_text('{"sessionId": ', encoding="utf-8")
                marked, failed = old_chats.run()
                self.assertEqual(([], 1), (marked, len(failed)))
                path.write_text('{"sessionId": "x"}', encoding="utf-8")
        shutil.rmtree(self.tmp / "jobs")
        self.assertEqual([], old_chats.run()[0])
        self.assertFalse(self.mark_file("old").exists())

    def test_mark_older_than_the_last_write_is_renewed_and_a_broken_one_stops_nothing(self):
        # Edge: the app ignores such a mark, so the row is back; one chat that fails must not keep the others listed.
        for sid in ("a-broken", "stale", "taken-back"):
            self.chat(sid)
        for sid, text in (("stale", '{"archived":true,"at":"2026-01-01T00:00:00.000Z","by":"sdk"}'),
                          ("taken-back", '{"archived":false,"at":"2999-01-01T00:00:00.000Z","by":"sdk"}')):
            self.mark_file(sid).parent.mkdir()
            self.mark_file(sid).write_text(text, encoding="utf-8")
        self.mark_file("a-broken").parent.write_text("a file where the folder goes", encoding="utf-8")
        marked, failed = old_chats.run()
        self.assertEqual((["stale"], 1), (marked, len(failed)))
        self.assertNotIn("2026-01-01T00", self.mark_file("stale").read_text(encoding="utf-8"))
        self.assertIn("false", self.mark_file("taken-back").read_text(encoding="utf-8"))

    def test_the_watchers_minute_check_marks_at_most_once_in_ten_minutes(self):
        # Flow: nothing else runs it; each minute would read the chats 10 times as often.
        self.chat("one")
        with unittest.mock.patch.object(title_count, "sweep", return_value=0):
            self.assertEqual(0, title_count.main(["sweep"]))
            self.assertTrue(self.mark_file("one").exists())
            self.chat("two")
            title_count.main(["sweep"])
            self.assertFalse(self.mark_file("two").exists())
        old_chats.tick(time.time() + 601)
        self.assertTrue(self.mark_file("two").exists())

    def moved(self, line, age):
        log = self.tmp / "pc-kit" / "logs" / "servers.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        at = datetime.fromtimestamp(time.time() - age).isoformat(timespec="seconds")
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(f"{at} {line}\n")

    def test_the_chat_a_compact_left_is_marked_at_the_next_minute_check(self):
        # Flow: a real move (2026-12-31, 12:25:32; the check a minute later): the old row stood beside the new one.
        old, new, lead = (f"{n}1f08b56-593e-4b0a-adc1-e5464c26b273" for n in "3fa")
        old_chats.tick()  # the full run was just now, so only the chats of a compact are looked at
        self.job("8eea1ad6", sessionId="first", resumeSessionId=new, linkScanPath=f"C:\\x\\P\\{new}.jsonl")
        self.chat(old, age=62)
        self.chat(new, age=1)
        self.chat(lead, age=62)
        self.chat("other", age=HOUR)
        self.moved(f"MOVE Discuss: Меню на кілька днів {old} 2026-12-31-0423-multi-day-menu.md", 60)
        self.moved(f"HANDOFF-CLEAR L: Proj {lead} 2026-12-31-0423-lead.md", 60)
        old_chats.tick()
        self.assertEqual([True, False, True, False], [self.mark_file(sid).exists() for sid in (old, new, lead, "other")])

    def test_a_failed_move_or_a_chat_that_goes_on_is_not_marked(self):
        # Edge: the old chat is the live one again; a mark would hide the only row of the session.
        failed, no_clear, went_on = (f"{n}1f08b56-593e-4b0a-adc1-e5464c26b273" for n in "3fa")
        old_chats.tick()
        self.job("j1", sessionId="first", resumeSessionId=no_clear)
        self.moved("MOVE-FAILED Discuss: A: the load resume failed: exit 1", 60)
        self.moved(f"MOVE-ASKED Discuss: A {failed} idle 50 min", 60)
        self.moved("MOVE-FALLBACK Discuss: B the /clear resume failed: exit 1", 62)
        self.moved(f"MOVE Discuss: B {no_clear} 2026-12-31-0423-b.md", 60)
        self.moved(f"MOVE Discuss: C {went_on} 2026-12-31-0423-c.md", 60)
        for sid, age in ((failed, 62), (no_clear, 62), (went_on, 5)):
            self.chat(sid, age=age)
        old_chats.tick()
        self.assertEqual(([], []), old_chats.run())

    def test_dry_run_writes_nothing(self):
        # Rule: a look at the real list must not change it.
        self.chat("old")
        with unittest.mock.patch("builtins.print") as out:
            self.assertEqual(0, old_chats.main(["--dry-run"]))
        self.assertIn("MARK L: Proj | P/old", out.call_args_list[0].args[0])
        self.assertFalse(self.mark_file("old").parent.exists())


if __name__ == "__main__":
    unittest.main()
