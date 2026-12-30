"""The daily read, the causes, when a fixing run starts, the news run and the script's verdicts on other sessions' edits
(retro_daily.py, retro_due.py, retro_checks.py). The model is a stand-in; folders are temp ones."""
import datetime
import io
import json
import os
import re
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from test_retro import SUBSCRIPTION, owner_says  # noqa: E402
from test_retro_messages import MessagesFixture, ago  # noqa: E402

import claude_path  # noqa: E402
import fixes  # noqa: E402
import retro  # noqa: E402
import subscriptions  # noqa: E402

READER, PARTS, MATCHER = "# Message reader", "# Part reader", "# Cause matcher"


class DailyFixture(MessagesFixture):
    def setUp(self):
        super().setUp()
        self.asked = []
        retro.save_project(self.pfolder, {"root": str(self.repo), "last_review": ago(days=1)})

    def put(self, rel, text):
        path = self.folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def day(self, reader=None, matcher=None, parts=None, force=True):
        """One `daily` run; each stand-in takes the message text and gives the answer (None: the call fails)."""
        answers = {READER: reader or self.calm, PARTS: parts or (lambda text: None), MATCHER: matcher or (lambda text: "")}

        def caller(project, out):
            def call(jobs):
                found = []
                for system, text in jobs:
                    who = next(name for name in answers if name in system)
                    self.asked.append(who)
                    found.append(answers[who](text))
                return found
            return call
        out = io.StringIO()
        with mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(retro.daily_command(str(self.repo), force, out, caller), 0)
        return out.getvalue()

    @staticmethod
    def calm(text):
        return "\n".join(f"{ref} | none" for ref in re.findall(r"^### (.+)$", text, re.M))

    @staticmethod
    def level(level):
        return lambda text: "\n".join(f"{ref} | {level} | he said so" for ref in re.findall(r"^### (.+)$", text, re.M))

    @staticmethod
    def match(set_name, key, urgent="no"):
        return lambda text: "\n".join(f"{number} | {set_name} | {key} | {urgent}" for number in re.findall(r"^(\d+)\. \[", text, re.M))

    def state(self):
        return retro.load_project(self.pfolder)

    def reasons(self, **state):
        retro.save_project(self.pfolder, {**self.state(), **state})
        registry = retro.load_registry(roots=[self.repo])
        return retro.retro_reasons(["repo"], self.state(), registry)

    def critical(self):
        return [line for path in (self.folder / "new").glob("*-critical.md") for line in retro.read_lines(path)]


class DailyReadTestCase(DailyFixture):
    # protects: Rule
    def test_every_owner_message_is_read_once_and_its_level_is_kept(self):
        self.lead_session()
        self.assertIn("messages read 2, left 0", self.day(self.level("low")))
        self.assertEqual(self.new_text().count("owner correction"), 1, "the re-ask is the scan's own find")
        self.assertIn("messages read 0, left 0", self.day())
        self.assertIn("already read today", self.day(force=False))
        self.assertIn("score | L: | L: repo (aaaa1111) | not scored | messages 2", self.project_cmd("talk-scores"))

    # protects: Rule
    def test_a_failed_call_or_an_answer_that_misses_a_message_loses_nothing(self):
        self.lead_session()
        self.assertIn("read 0, left 2", self.day(lambda text: None))
        self.assertIn("read 0, left 2", self.day(lambda text: "I read them, all fine"))
        self.assertIn("read 1, left 1", self.day(lambda text: self.calm(text).splitlines()[0]))
        self.assertIn("messages: 1 owner in 1 session(s)", self.project_cmd("messages"), "a fixing run reads what is left")
        self.assertIn("read 1, left 0", self.day())

    # protects: Edge
    def test_a_level_with_no_reason_is_read_again_and_a_running_retro_keeps_the_daily_read_away(self):
        self.lead_session()
        self.assertIn("read 0, left 2", self.day(lambda text: self.calm(text).replace("none", "high")))
        retro.save_project(self.pfolder, {**self.state(), "retro_started": ago(minutes=1), "last_review": ago(days=5)})
        self.assertIn("a retro of the project runs", self.day())

    # protects: Rule
    def test_the_daily_read_stamps_no_review_and_moves_no_cursor_of_a_run(self):
        self.lead_session()
        before = {key: self.state().get(key) for key in ("last_review", "messages_cursor", "messages_at", "deep_read_at")}
        self.day()
        self.assertEqual({key: self.state().get(key) for key in before}, before)

    # protects: Rule
    def test_the_owners_full_stop_or_a_throwaway_folder_makes_no_call(self):
        self.lead_session()
        with mock.patch.object(retro, "autostart_stopped", return_value=True):
            self.assertIn("stopped everything", self.day())
        self.assertEqual(self.asked, [])
        self.assertNotIn(retro.OWNER_READ_DAY, self.state(), "it runs once the stop ends")
        out = io.StringIO()
        retro.daily_command(str(self.repo), out=out)
        self.assertIn("throwaway", out.getvalue())

    # protects: Rule
    def test_a_packet_is_read_again_until_it_is_answered_and_a_guessed_set_is_dropped(self):
        self.lead_session()
        self.day(self.level("medium"))
        self.assertEqual(len(self.state()[retro.PACKETS_UNREAD]), 1)
        self.day(parts=lambda text: "1 | nowhere | a.md:1 | guessed")
        self.assertEqual(self.state()[retro.PACKETS_UNREAD], [])
        self.assertNotIn("part reader", self.new_text())

    # protects: Flow
    def test_a_rule_line_named_for_a_packet_is_a_find_with_the_level_of_its_message(self):
        self.lead_session()
        self.day(self.level("low"), parts=lambda text: "1 | repo | CLAUDE.md:3 | the rule says nothing")
        self.assertIn("part reader: CLAUDE.md:3 | the rule says nothing", self.new_text())
        self.assertIn("| level: low", self.new_text())


class CausesTestCase(DailyFixture):
    # protects: Rule
    def test_a_line_gets_its_cause_once_and_a_talk_find_moves_to_the_set_that_owns_the_rule(self):
        subscription = self.tmp / "plugins" / "alpha" / subscriptions.FILE_NAME
        subscription.parent.mkdir(parents=True)
        subscription.write_text(SUBSCRIPTION.format(name="alpha", reviewer="repo"), encoding="utf-8")
        self.put("new/scan-2026-12-20-1.md", "- repo | S (12345678) | many calls | x1\n"
                                             "- repo | S (12345678) | owner correction | L3: high: he is angry; owner: «x»\n")
        self.day(matcher=self.match("alpha", "too-long"))
        self.assertIn("many calls | x1 | cause: too-long", self.new_text())
        self.assertNotIn("he is angry", self.new_text(), "it moved")
        moved = self.new_text(self.set_folder("alpha"))
        self.assertIn("he is angry; owner: «x» | cause: too-long", moved)
        self.day(matcher=self.match("repo", "other"))
        self.assertNotIn("other", self.new_text())

    # protects: Edge
    def test_an_unknown_set_or_a_broken_line_changes_nothing_else(self):
        self.put("new/scan-2026-12-20-1.md", "- repo | S (12345678) | owner correction | L3: high: a\n- repo | S (1234567a) | many calls | b\n")
        self.day(matcher=lambda text: "1 | nowhere | some-key | no\n2 | repo | Not A Key! | no\nchat")
        self.assertIn("L3: high: a | cause: some-key", self.new_text())
        self.assertTrue(self.new_text().rstrip().endswith("| b"), "no cause: matched again the next day")

    # protects: Rule
    def test_an_urgent_line_is_critical_but_a_look_back_at_a_talk_never_is(self):
        self.put("new/scan-2026-12-20-1.md", "- repo | S (12345678) | many calls | work lost\n")
        self.put("new/scan-2026-12-20-2.md", "- 2026-12-20 | from repo | talk reader: work lost | a | b\n")
        self.day(matcher=self.match("repo", "lost-work", "urgent"))
        self.assertEqual([line.split(" | ")[2] for line in self.critical()], ["many calls"])
        self.assertIn(("critical", "1 new; first: many calls: S (12345678)"),
                      [tuple(line.split(" | ")[3:5]) for line in self.project_cmd("due").splitlines()])

    # protects: Rule
    def test_one_cause_of_the_owners_finds_in_two_sessions_of_a_day_is_critical_once(self):
        self.put("new/scan-2026-12-20-1.md", "- repo | A (aaaaaaaa) | owner correction | L3: high: a\n")
        self.put("new/scan-2026-12-20-2.md", "- repo | B (bbbbbbbb) | owner correction | L4: medium: b\n")
        self.day(matcher=self.match("repo", "misread"))
        self.assertEqual(len(self.critical()), 1)
        self.put("new/scan-2026-12-20-3.md", "- repo | C (cccccccc) | owner correction | L5: high: c\n")
        self.day(matcher=self.match("repo", "misread"))
        self.assertEqual(len(self.critical()), 1)


class DueTestCase(DailyFixture):
    ONE = "- repo | A (aaaaaaaa) | many calls | x | cause: slow-tool\n"

    # protects: Rule
    def test_a_cause_seen_again_starts_a_run_after_three_days_and_not_before(self):
        self.put("new/scan-2026-12-20-1.md", self.ONE)
        past = {"last_review": ago(days=retro.FIX_GAP_DAYS)}
        self.assertEqual(self.reasons(**past), [], "seen once")
        self.put("items/slow-tool.md", "# t\n- status: waiting\n- kind: one-off\n- seen: 2026-12-12 | Z (99999999) | y\n")
        self.assertEqual(self.reasons(**past), ["seen again: repo/slow-tool"])
        self.assertEqual(self.reasons(last_review=ago(days=retro.FIX_GAP_DAYS - 1)), [])

    # protects: Rule
    def test_one_session_on_one_day_is_one_sighting_and_two_days_are_two(self):
        self.put("new/scan-2026-12-20-1.md", self.ONE + self.ONE.replace("| x |", "| z |"))
        past = {"last_review": ago(days=retro.FIX_GAP_DAYS)}
        self.assertEqual(self.reasons(**past), [])
        self.put("new/scan-2026-12-21-1.md", self.ONE)
        self.assertEqual(self.reasons(**past), ["seen again: repo/slow-tool"])

    # protects: Bug - a finding's file is of the day it was read, so one session on one day counted as two days
    def test_a_message_counts_by_its_own_day_not_by_the_day_it_was_read(self):
        self.put("new/scan-2026-12-20-1.md", self.ONE)
        self.put("new/messages-2026-12-21-1.md", self.ONE.replace("| cause", "| day: 2026-12-20 | cause"))
        self.assertEqual(self.reasons(last_review=ago(days=retro.FIX_GAP_DAYS)), [])

    # protects: Rule
    def test_a_revert_request_starts_one_run_with_no_gap_and_then_waits_for_it(self):
        self.put("items/k.md", "# t\n- status: fixed\n")
        retro.fixes.request(fixes.Item(self.folder / "items" / "k.md", "repo"), self.retro)
        self.assertEqual(self.reasons(last_review=ago(hours=1)), ["revert request repo/k"])
        self.assertEqual(self.reasons(last_review=ago(minutes=-1)), [], "a run could not carry it out")

    # protects: Rule
    def test_weak_routine_and_settled_finds_never_start_a_run(self):
        self.put("new/scan-2026-12-20-1.md",
                 "- repo | A (aaaaaaaa) | owner correction | L3: low: idea | cause: k\n"
                 "- repo | B (bbbbbbbb) | owner correction | L4: hint (improvement sign): q | cause: k\n"
                 "- repo | - | spend sign | the biggest consumer\n" + self.ONE + self.ONE.replace("aaaaaaaa", "cccccccc"))
        self.put("items/slow-tool.md", "# t\n- status: no-fix\n- kind: one-off\n- seen: 2026-12-12 | Z (99999999) | y\n")
        self.assertEqual(self.reasons(last_review=ago(days=30)), [])

    # protects: Rule
    def test_a_fixed_cause_counts_only_by_finds_after_its_fix(self):
        self.put("items/slow-tool.md", "# t\n- status: fixed\n- kind: no rule\n- seen: 2026-12-12 | Z (99999999) | y\n"
                                       "- fix: 2026-12-20 | repo | abcdef1 | CLAUDE.md | -\n")
        self.put("new/scan-2026-12-20-1.md", self.ONE + self.ONE.replace("aaaaaaaa", "bbbbbbbb"))
        past = {"last_review": ago(days=retro.FIX_GAP_DAYS)}
        self.assertEqual(self.reasons(**past), [], "the day of the fix")
        self.put("new/scan-2026-12-21-1.md", self.ONE + self.ONE.replace("aaaaaaaa", "bbbbbbbb"))
        self.assertEqual(self.reasons(**past), ["seen again: repo/slow-tool"])

    # protects: Rule
    def test_an_item_of_the_docs_run_waits_at_most_a_week(self):
        self.put("items/docs-x.md", f"# t\n- status: waiting\n- kind: docs run\n- seen: {retro.today()} | docs run | a.md | p\n")
        self.assertEqual(self.reasons(last_review=ago(days=retro.WAIT_DAYS - 1)), [])
        self.assertRegex(self.reasons(last_review=ago(days=retro.WAIT_DAYS))[0], "^1 finds wait since ")


class NewsRunTestCase(DailyFixture):
    # protects: Flow
    def test_facts_lines_are_the_news_runs_and_no_fixing_run_takes_or_loses_them(self):
        news = "- ClaudeDevKit | - | claude app | news docs: 2 new line(s) in x.txt\n"
        self.put("new/scan-2026-12-20-1.md", news + "- repo | A (aaaaaaaa) | many calls | x\n")
        self.assertIn(("news", "1 line(s)"), [tuple(line.split(" | ")[3:5]) for line in self.project_cmd("due").splitlines()])
        shown = self.project_cmd("items")
        self.assertIn("many calls", shown)
        self.assertNotIn("news docs", shown)
        self.project_cmd("done")
        self.assertIn("news docs", self.new_text(), "a review leaves it")
        with mock.patch.object(retro, "spawn") as spawn, mock.patch.object(claude_path, "find_claude", return_value="c"), \
                mock.patch.object(retro.slot_plugin, "command", return_value=None), mock.patch.dict(os.environ), \
                mock.patch("sys.stdout", io.StringIO()):
            os.environ.pop(retro.NO_START_ENV, None)
            self.assertEqual(retro.main(["start", "--news", "--project", str(self.repo)]), 0)
        argv = spawn.call_args.args[0]
        self.assertEqual((argv[argv.index("--name") + 1], argv[-1]), ("Retro: news repo", "/rules-kit:retro news"))
        self.assertNotIn("retro_started", self.state(), "a fixing run is not held by it")
        self.assertNotIn("| news |", self.project_cmd("due"), "started: not told again today")
        self.assertIn("news docs", self.project_cmd("facts"))
        self.put("new/scan-2026-12-21-1.md", news.replace("docs", "late"))
        self.project_cmd("facts", "--done")
        self.assertNotIn("news docs", self.new_text())
        self.assertIn("news late", self.new_text(), "it came after the list was printed")


class EditCheckTestCase(DailyFixture):
    def setUp(self):
        super().setUp()
        self.live.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.live.parent / fixes.STORE_FILE)
        conn.executescript(
            "CREATE TABLE problems (key TEXT, ts TEXT, kind TEXT, project TEXT, session_id TEXT, place_kind TEXT, place TEXT, item TEXT);"
            "CREATE TABLE sessions (session_id TEXT, project TEXT, name TEXT); CREATE TABLE session_overview (session_id TEXT, units REAL);"
            "INSERT INTO problems VALUES ('t|1', '2026-12-01T10:00:00Z', 'talk_check', 'repo', 'old', 'rule', 'repo: CLAUDE.md (Style)', NULL);"
            "INSERT INTO problems VALUES ('o|1', '2026-12-01T10:00:00Z', 'owner_correction', 'repo', 'old', NULL, NULL, NULL);")
        self.conn = conn
        self.addCleanup(conn.close)

    def edit(self, key, day, point=True):
        self.put(f"items/{key}.md", f"# {key}\n- status: fixed\n- fix: {day} | CLAUDE.md | session edit\n"
                 f"- change: {day} 10:00 | session | yes | - | Зміна {key} | чому | -\n"
                 + ("- point: talk_check | rule | repo: CLAUDE.md (Style) | key=t|1\n" if point else ""))

    def sessions(self, count):
        for number in range(count):
            self.write(f"proj/{number:08x}-0.jsonl", [owner_says("do it", ago(hours=2))])

    def status(self, key):
        return fixes.Item(self.folder / "items" / f"{key}.md", "repo").status

    # protects: Rule
    def test_an_edit_is_closed_as_worked_by_the_script_only_after_ten_sessions_with_no_return(self):
        day = (datetime.date.today() - datetime.timedelta(days=5)).isoformat()
        self.edit("edit-a", day)
        self.sessions(9)
        self.day()
        self.assertEqual(self.status("edit-a"), "fixed", "nine sessions prove nothing yet")
        self.sessions(10)
        self.day()
        self.assertEqual(self.status("edit-a"), "worked")
        window = (retro.now_utc() - datetime.timedelta(days=30), retro.now_utc() + datetime.timedelta(minutes=5))
        self.assertEqual(retro.report_changes(["repo"], window), [], "what the script closed is not in the owner's report")

    # protects: Rule
    def test_an_edit_whose_problem_came_back_goes_to_the_reviewer(self):
        day = (datetime.date.today() - datetime.timedelta(days=5)).isoformat()
        self.edit("edit-a", day)
        self.sessions(12)
        self.conn.execute("INSERT INTO problems VALUES ('t|2', ?, 'talk_check', 'repo', '00000001-0', 'rule', 'repo: CLAUDE.md (Style)', NULL)",
                          (ago(hours=1),))
        self.conn.commit()
        self.assertIn("repo | edit-a |", self.project_cmd("check"))
        self.assertEqual(self.status("edit-a"), "fixed")

    # protects: Rule
    def test_edits_with_no_recorded_problem_are_drawn_or_closed_unchecked_only_in_a_weekly_reading(self):
        old, new = ((datetime.date.today() - datetime.timedelta(days=days)).isoformat() for days in (9, 1))
        for number in range(13):
            self.edit(f"edit-{number}", old, point=False)
        self.edit("edit-new", new, point=False)
        self.project_cmd("check")
        self.assertEqual(self.status("edit-0"), "fixed", "no weekly reading")
        retro.save_project(self.pfolder, {**self.state(), retro.MESSAGES_WEEKLY: True})
        shown = set(re.findall(r"^repo \| (edit-\w+) \|", self.project_cmd("check"), re.M))
        self.assertEqual(len(shown), retro.EDIT_SAMPLE)
        self.assertEqual(shown, set(re.findall(r"^repo \| (edit-\w+) \|", self.project_cmd("check"), re.M)), "the same draw")
        left = [f"edit-{number}" for number in range(13) if f"edit-{number}" not in shown]
        self.assertEqual({self.status(key) for key in left}, {retro.UNCHECKED})
        self.assertEqual(self.status("edit-new"), "fixed")

    # protects: Rule
    def test_an_edit_takes_its_problem_from_the_store_or_says_why_not(self):
        cases = [(("t|1", "", ""), "key=t|1"), (("", "talk_check", "repo: claude.md (style)"), "key=t|1"),
                 (("o|1", "", ""), "names no place"), (("", "talk_check", "nowhere"), "no such problem")]
        for given, want in cases:
            with self.subTest(given=given):
                line, note = fixes.point_of(*given)
                self.assertIn(want, line or note)
                self.assertEqual(line is None, "key=" not in want)


if __name__ == "__main__":
    unittest.main()
