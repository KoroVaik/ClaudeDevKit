"""spend-kit's numbers from the store of records (`dev-kit-records` run as a process on a temp store): equal to the ones from
the transcripts, and the transcripts read where the store has no answer. Synthetic transcripts in temp folders."""
import datetime
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import test_spend_stats  # noqa: E402  as a module: its test class must not be collected here again
from test_spend import SpendFixture  # noqa: E402
from test_spend_stats import ALPHA, BETA_TREE, NOW, message, owner, tool_result  # noqa: E402

import records_client  # noqa: E402
import spend  # noqa: E402

RECORDS = TESTS.parent.parent / "plugins" / "dev-kit" / "scripts" / "records" / "records.py"
START = NOW - datetime.timedelta(days=3)


def cached(mid, stamp, write=100_000, read=0, **fields):
    entry = message(mid, 0, stamp, **fields)
    entry["message"]["usage"] = {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": read,
                                 "cache_creation_input_tokens": write}
    return entry


class StoreFixture(SpendFixture):
    agent = test_spend_stats.StatsFixture.agent
    log = test_spend_stats.StatsFixture.log

    def setUp(self):
        super().setUp()
        clock = mock.patch.object(spend, "now_utc", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)
        patcher = mock.patch.dict(os.environ, {"RECORDS_DIR": str(self.tmp / "records"), "RECORDS_CLAUDE_DIR": str(self.tmp),
                                               "RECORDS_TOKENTRACKER_DIR": str(self.tmp / "tracker"),
                                               records_client.BIN_ENV: str(RECORDS)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(records_client._timed_out.clear)

    def sessions(self):
        """A session with a skill, a cold turn, a wake and a helper; a resumed copy of it with other numbers on a copied id; a
        session in another project, and one only before the window."""
        rows = [{"type": "custom-title", "customTitle": "First"}, owner("2026-11-24T09:00:00Z"),
                cached("m1", "2026-11-24T09:01:00Z", write=300_000), tool_result("2026-11-24T09:02:00Z"),
                owner("2026-11-24T10:00:00Z", "<command-name>/dev-kit:fix-bug</command-name>"),
                cached("m2", "2026-11-24T10:01:00Z"), cached("m2", "2026-11-24T10:01:05Z"),
                message("m3", 1, "2026-11-24T10:02:00Z", "dev-kit:manager"),
                {**owner("2026-11-24T10:03:00Z", "<task-notification>x"), "origin": {"kind": "task-notification"}},
                message("m4", 1, "2026-11-24T10:04:00Z"), owner("2026-11-24T10:05:00Z", "/clear next"),
                message("m5", 1, "2026-11-24T10:06:00Z", model="<synthetic>"),
                message("m6", 1, "2026-11-24T10:06:00.500Z"), {"type": "custom-title", "customTitle": "Second"}]
        self.write(f"{ALPHA}/sess1.jsonl", [message("edge", 1, "2026-11-22T11:59:59.900Z"),
                                            message("edge", 1, "2026-11-22T12:00:00.100Z"), *rows])
        self.agent("sess1", "agent-a", "dev-kit:coder", owner("2026-11-24T10:00:00Z"),
                   cached("h1", "2026-11-24T10:01:00Z", model="claude-opus-5-5"))
        self.write(f"{ALPHA}/sess2.jsonl", [cached("m1", "2026-11-24T09:01:00Z", write=999_999), *rows[4:8],
                                            owner("2026-11-24T11:00:00Z"), cached("n1", "2026-11-24T11:01:00Z")])
        self.write(f"{BETA_TREE}/sess3.jsonl", [message("b1", 2, "2026-11-24T12:00:00Z")])
        self.write(f"{BETA_TREE}/old.jsonl", [message("o1", 2, "2026-11-10T12:00:00Z")])

    def both(self, call):
        """The result from the transcripts, then from the store with the transcripts' readers made to fail."""
        with mock.patch.dict(os.environ, {records_client.BIN_ENV: ""}):
            plain = call()
        banned = {name: mock.Mock(side_effect=AssertionError(name)) for name in ("stats_events", "cause_lines",
                                                                                 "usage_messages")}
        with mock.patch.multiple(spend, **banned):
            return plain, call()


class EqualNumbersTestCase(StoreFixture):
    # protects: Rule
    def test_a_window_has_the_same_numbers_from_the_store_as_from_the_transcripts(self):
        self.sessions()
        plain, stored = self.both(lambda: spend.collect(START, NOW))
        self.assertEqual(plain, stored)
        self.assertIn("Alpha · Second", stored["tasks"])
        self.assertEqual(set(stored["skills"]), {"fix-bug", "manager"})
        self.assertEqual(list(stored["agents"]), ["coder · Opus"])
        self.assertGreater(stored["causes"]["cold restarts"], 0)
        self.assertGreater(stored["causes"]["large context"], 0)
        plain, stored = self.both(lambda: spend.collect(START, NOW, project="alpha"))
        self.assertEqual(plain, stored)
        self.assertEqual(set(stored["projects"]), {"Alpha"})

    # protects: Rule
    def test_the_limit_fit_counts_the_same_units_from_the_store(self):
        self.sessions()
        spans = [(START, NOW - datetime.timedelta(days=1), 5, True), (NOW - datetime.timedelta(days=1), NOW, 5, False)]
        files = spend.transcripts(self.projects)
        plain, stored = self.both(lambda: spend.units_in_spans(spans, files, self.projects))
        self.assertEqual(plain, stored)
        self.assertGreater(stored[0], 0)

    # protects: Edge
    def test_a_session_copied_to_another_folder_keeps_the_title_of_each_copy(self):
        for folder, title in ((ALPHA, "In Alpha"), (BETA_TREE, "In Beta")):
            self.write(f"{folder}/same.jsonl", [{"type": "custom-title", "customTitle": title},
                                                message(f"x{title}", 1, "2026-11-24T09:01:00Z")])
        plain, stored = self.both(lambda: spend.collect(START, NOW))
        self.assertEqual(plain, stored)
        self.assertEqual(set(stored["tasks"]), {"Alpha · In Alpha", "Beta · In Beta"})

    # protects: Rule
    def test_a_deleted_transcript_kept_by_the_store_does_not_count(self):
        self.sessions()
        spend.collect(START, NOW)  # the store imports it
        (self.projects / BETA_TREE / "sess3.jsonl").unlink()
        plain, stored = self.both(lambda: spend.collect(START, NOW))
        self.assertEqual(plain, stored)
        self.assertNotIn("Beta", stored["projects"])


class FallbackTestCase(StoreFixture):
    # protects: Flow
    def test_with_no_command_the_transcripts_are_read_and_no_store_is_made(self):
        self.sessions()
        with mock.patch.dict(os.environ, {records_client.BIN_ENV: str(self.tmp / "none")}):
            self.assertGreater(spend.collect(START, NOW)["units"], 0)
        self.assertFalse((self.tmp / "records").exists())

    # protects: Rule
    def test_a_file_the_store_did_not_read_whole_is_read_from_its_transcript(self):
        self.sessions()
        last = self.write(f"{BETA_TREE}/sess4.jsonl", [message("c1", 1, "2026-11-24T12:00:00Z")])
        last.write_bytes(last.read_bytes().rstrip())  # a last line with no line end is not imported
        data = spend.collect(START, NOW)
        self.assertEqual(data, spend.collect(START, NOW, use_store=False))
        self.assertEqual(data["projects"]["Beta"], 15_000_000)

    # protects: Rule
    def test_a_failing_or_slow_command_gives_no_answer_and_a_slow_one_is_not_asked_again(self):
        broken = self.tmp / "broken.py"
        broken.write_text("print('no json')", encoding="utf-8")
        with mock.patch.dict(os.environ, {records_client.BIN_ENV: str(broken)}):
            self.assertIsNone(records_client.rows("SELECT 1"))
        broken.write_text("import time; time.sleep(20)", encoding="utf-8")
        with mock.patch.dict(os.environ, {records_client.BIN_ENV: str(broken)}):
            self.assertIsNone(records_client.rows("SELECT 1", timeout=0.5))
            with mock.patch.object(records_client.subprocess, "run") as run:
                self.assertIsNone(records_client.rows("SELECT 1"))
            run.assert_not_called()

    # protects: Rule
    def test_the_store_is_not_asked_about_another_projects_folder_or_in_a_throwaway_run(self):
        self.assertTrue(records_client.reads(self.projects))
        self.assertFalse(records_client.reads(self.tmp / "other"))
        os.environ.pop("RECORDS_DIR")  # restored by the fixture's patch; SPEND_KIT_DIR marks the run
        self.assertFalse(records_client.reads(self.projects))

    # protects: Rule
    def test_the_archive_line_of_a_session_end_does_not_ask_the_store(self):
        path = self.write(f"{ALPHA}/sess1.jsonl", [message("m1", 1, "2026-11-18T09:01:00Z")])
        end = datetime.datetime(2026, 11, 23, tzinfo=datetime.timezone.utc)
        self.log(("2026-11-20T00:00:00Z", 40, end))
        with mock.patch.object(records_client, "rows") as rows:
            spend.main(["write-session", "--path", str(path), "--archive"])
        rows.assert_not_called()
        self.assertEqual(len(spend.read_weekly()), 1)


if __name__ == "__main__":
    unittest.main()
