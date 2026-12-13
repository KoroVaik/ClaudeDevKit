"""Scheduled wakes (plugins/dev-kit/scripts/scheduled_wakes.py, `dev-kit-sessions schedule`): the profile section, which
wakes and checks are due (catch-up of one missed slot) and the code-word check on a transcript."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "dev-kit" / "scripts"))
import scheduled_wakes as sw  # noqa: E402
import sessions  # noqa: E402

PROFILE = """# Project

## schedule

- Scheduled: Jobs | daily 09:00 | word done-{date} | check after 120 min | Update the list now
- Bad line | daily 25:00 | word x | check after 5 min | text

## other
- not | a | schedule | line | here
"""


def at(text):
    return datetime.fromisoformat(text)  # naive: local time


class ParseTest(unittest.TestCase):
    # protects: Rule
    def test_section_is_read_and_a_bad_line_is_reported_not_used(self):
        entries, bad = sw.parse(PROFILE)
        self.assertEqual([("Scheduled: Jobs", 9, 0, "done-{date}", 120, "Update the list now")], [tuple(e) for e in entries])
        self.assertEqual(1, len(bad))

    # protects: Edge
    def test_wake_text_may_hold_a_bar(self):
        entries, _ = sw.parse("## schedule\n- S | daily 07:30 | word w-{date} | check after 5 min | a | b\n")
        self.assertEqual("a | b", entries[0].text)


class DueTest(unittest.TestCase):
    def setUp(self):
        self.entries, _ = sw.parse(PROFILE)

    # protects: Rule
    def test_wake_is_due_once_the_slot_time_passed_and_not_before(self):
        self.assertEqual([("wake", "Scheduled: Jobs", "2026-12-10T09:00", "Update the list now")],
                         sw.due(self.entries, {}, at("2026-12-10T09:00:30")))
        # before today's slot the newest slot is yesterday's, which is also never woken: it is caught up
        self.assertEqual("2026-12-09T09:00", sw.due(self.entries, {}, at("2026-12-10T08:59"))[0][2])

    # protects: Rule
    def test_catch_up_is_one_wake_for_the_newest_slot_not_one_per_missed_day(self):
        got = sw.due(self.entries, {"Scheduled: Jobs|2026-12-05T09:00": {"woke": "2026-12-05T09:00:05"}},
                     at("2026-12-10T15:00"))
        self.assertEqual(["2026-12-10T09:00"], [w[2] for w in got if w[0] == "wake"])

    # protects: Rule
    def test_a_woken_slot_is_not_due_again(self):
        state = {"Scheduled: Jobs|2026-12-10T09:00": {"woke": "2026-12-10T09:01:00", "checked": True}}
        self.assertEqual([], sw.due(self.entries, state, at("2026-12-10T20:00")))

    # protects: Rule
    def test_check_is_due_only_after_the_delay_from_the_wake(self):
        state = {"Scheduled: Jobs|2026-12-10T09:00": {"woke": "2026-12-10T09:10:00"}}
        self.assertEqual([], sw.due(self.entries, state, at("2026-12-10T11:09")))
        got = sw.due(self.entries, state, at("2026-12-10T11:10:01"))
        self.assertEqual(1, len(got))
        self.assertEqual(("check", "Scheduled: Jobs", "2026-12-10T09:00", "done-2026-12-10"), got[0][:4])

    # protects: Bug
    def test_a_never_woken_slot_is_due_as_unwoken_after_the_delay_from_the_later_of_slot_and_created(self):
        state = {"Scheduled: Jobs|2026-12-10T09:00": {"woke": "", "checked": False, "created": "2026-12-10T10:00:00"}}
        self.assertEqual([], [d for d in sw.due(self.entries, state, at("2026-12-10T11:59")) if d[0] == "unwoken"])
        got = sw.due(self.entries, state, at("2026-12-10T12:00:01"))
        self.assertIn(("unwoken", "Scheduled: Jobs", "2026-12-10T09:00"), got)
        self.assertNotIn("check", [d[0] for d in got])
        state["Scheduled: Jobs|2026-12-10T09:00"]["checked"] = True  # told once
        self.assertEqual([], [d for d in sw.due(self.entries, state, at("2026-12-10T13:00")) if d[0] == "unwoken"])

    # protects: Edge
    def test_a_slot_of_a_removed_entry_is_ignored(self):
        state = {"Gone|2026-12-10T09:00": {"woke": "2026-12-10T09:10:00"}}
        self.assertEqual([], [d for d in sw.due(self.entries, state, at("2026-12-11T00:00")) if d[0] == "check"])


    # protects: Edge
    def test_two_slots_of_one_session_keep_their_own_word_and_delay(self):
        entries, _ = sw.parse("## schedule\n- S | daily 08:00 | word a-{date} | check after 10 min | x\n"
                              "- S | daily 20:00 | word b-{date} | check after 300 min | y\n")
        state = {"S|2026-12-10T08:00": {"woke": "2026-12-10T08:00:00"}, "S|2026-12-10T20:00": {"woke": "x"}}
        got = [d for d in sw.due(entries, state, at("2026-12-10T08:11")) if d[0] == "check"]
        self.assertEqual([("check", "S", "2026-12-10T08:00", "a-2026-12-10")], [g[:4] for g in got])


class MovableTest(unittest.TestCase):
    def setUp(self):
        self.entries, _ = sw.parse(PROFILE)

    # protects: Rule
    def test_idle_move_only_after_the_slot_was_checked_and_not_close_to_the_next(self):
        done = {"Scheduled: Jobs|2026-12-10T09:00": {"woke": "2026-12-10T09:01:00", "checked": True}}
        woke = {"Scheduled: Jobs|2026-12-10T09:00": {"woke": "2026-12-10T09:01:00"}}
        for case, state, now, want in (("checked, next slot far", done, "2026-12-10T15:00", "yes"),
                                       ("woken, work not checked yet", woke, "2026-12-10T10:00", "no"),
                                       ("wake not sent yet", {}, "2026-12-10T09:05", "no"),
                                       ("next slot in 20 min", done, "2026-12-11T08:40", "no")):
            with self.subTest(case):
                self.assertEqual([("Scheduled: Jobs", want)], sw.movable(self.entries, state, at(now)))


class WordTest(unittest.TestCase):
    def transcript(self, *entries):
        f = Path(tempfile.mkdtemp()) / "t.jsonl"
        f.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")
        return f

    def assistant(self, when, text):
        return {"type": "assistant", "timestamp": when, "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}

    # protects: Rule
    def test_word_written_after_the_wake_is_found(self):
        f = self.transcript(self.assistant("2026-12-10T09:30:00.000Z", "all done-2026-12-10"))
        self.assertTrue(sw.word_after(f, "done-2026-12-10", at("2026-12-10T09:00:00+00:00")))

    # protects: Bug
    def test_word_written_before_the_wake_is_ignored(self):
        f = self.transcript(self.assistant("2026-12-09T09:30:00.000Z", "done-2026-12-10"))
        self.assertFalse(sw.word_after(f, "done-2026-12-10", at("2026-12-10T09:00:00+00:00")))

    # protects: Bug
    def test_the_wake_message_itself_does_not_count(self):
        user = {"type": "user", "timestamp": "2026-12-10T09:01:00.000Z",
                "message": {"role": "user", "content": "Update and write done-2026-12-10"}}
        tool = {"type": "assistant", "timestamp": "2026-12-10T09:02:00.000Z",
                "message": {"role": "assistant", "content": [{"type": "tool_use", "input": {"x": "done-2026-12-10"}}]}}
        f = self.transcript(user, tool)
        self.assertFalse(sw.word_after(f, "done-2026-12-10", at("2026-12-10T09:00:00+00:00")))

    # protects: Flow
    def test_cli_prints_due_lines_and_the_word_verdict(self):
        project = Path(tempfile.mkdtemp())
        (project / ".claude").mkdir()
        (project / ".claude" / "dev-kit.md").write_text(PROFILE, encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            code = sessions.main(["--project", str(project), "schedule", "due", "--now", "2026-12-10T09:05:00+00:00"])
        self.assertEqual(0, code)
        self.assertEqual(2, len(out.getvalue().splitlines()))
        self.assertTrue(out.getvalue().startswith("wake | Scheduled: Jobs | "), out.getvalue())
        self.assertEqual("move | Scheduled: Jobs | no", out.getvalue().splitlines()[1])
        f = self.transcript(self.assistant("2026-12-10T09:30:00.000Z", "done-2026-12-10"))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, sessions.main(["schedule", "word", "--file", str(f), "--word", "done-2026-12-10",
                                               "--after", "2026-12-10T09:00:00+00:00"]))
            self.assertEqual(1, sessions.main(["schedule", "word", "--file", str(f), "--word", "other",
                                               "--after", "2026-12-10T09:00:00+00:00"]))


if __name__ == "__main__":
    unittest.main()
