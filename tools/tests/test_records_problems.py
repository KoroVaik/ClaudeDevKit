"""The problem records and live usage readings spend-kit and rules-kit append to the store's live file: kind, key and place of
each, the same key on a second scan, no text. Synthetic transcripts in temp folders, env RECORDS_DIR a temp folder."""
import datetime
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
PLUGINS = TESTS.parent.parent / "plugins"
sys.path.insert(0, str(TESTS))
import test_retro  # noqa: E402
import test_spend_experiments  # noqa: E402
import test_spend_signals  # noqa: E402
from test_parts import command, done, line, owner as owner_says, plugins_with_demo, said, use  # noqa: E402
from test_retro import RetroFixture, result, send_result  # noqa: E402
from test_spend_signals import SignalsFixture, at, owner, reply  # noqa: E402

import record_events  # noqa: E402
import retro  # noqa: E402
import spend  # noqa: E402
import statusline  # noqa: E402

SECRET = "SECRETMARK"
RECENT = datetime.datetime.now(datetime.timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0) \
    - datetime.timedelta(days=2)


def stamp(minutes):
    return (RECENT + datetime.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Records:
    """Mixed into a fixture: RECORDS_DIR on a temp folder, and what was written there."""

    def setUp(self):
        super().setUp()
        self.live = self.tmp / "records" / "live.jsonl"
        os.environ[record_events.DIR_ENV] = str(self.live.parent)  # restored by the fixture's patch
        self.addCleanup(os.environ.pop, record_events.DIR_ENV, None)

    def text(self):
        return self.live.read_text(encoding="utf-8") if self.live.exists() else ""

    def records(self, *kinds):
        found = [json.loads(raw) for raw in self.text().splitlines()]
        return [row for row in found if not kinds or row.get("problem_kind") in kinds]

    def keys(self, *kinds):
        return [row["key"] for row in self.records(*kinds)]


class SpendProblemsTestCase(Records, SignalsFixture):
    def busy_session(self):
        """A session with a re-ask, a helper above its agent file, a redone cheap step, shared and repeated reads and a
        repeated launch."""
        main = self.write("proj/sess1.jsonl", [
            owner(0, "build the parser"),
            reply("m1", 1, ("Agent", "tu1", "dev-kit:coder", "build parser"), ("Agent", "tu2", "dev-kit:reader", "read it")),
            test_spend_signals.result(6, "tu1"), test_spend_signals.result(7, "tu2"),
            reply("m2", 8, ("Read", "r1", "/w/a.py"), ("Bash", "b1", f"curl {SECRET}")),
            test_spend_signals.result(9, "r1", "x" * 400), test_spend_signals.result(9, "b1", SECRET, error=True),
            owner(20, f"не так, {SECRET}"),
            reply("m3", 21, ("Agent", "tu3", "dev-kit:coder", "build parser")), test_spend_signals.result(25, "tu3")])
        self.agent_file("dev-kit", "coder", model="haiku", effort="low")
        for name, kind, call, minute in (("agent-a", "coder", "tu1", 2), ("agent-b", "reader", "tu2", 3),
                                         ("agent-c", "coder", "tu3", 22)):
            self.helper("sess1", name, f"dev-kit:{kind}", call,
                        [reply(f"h{name}", minute, (("Read", f"x{name}", "/w/a.py") if name != "agent-c" else
                                                    ("Read", "xc", "/w/c.py"))),
                         test_spend_signals.result(minute + 1, f"x{name}", "y" * 400)], description="build parser")
        return main

    # protects: Flow
    def test_each_new_signal_event_is_one_problem_line_with_its_key_and_place_and_no_text(self):
        self.busy_session()
        self.run_cmd("scan", "--force")
        rows = {row["key"]: row for row in self.records()}
        self.assertEqual(len(rows), len(self.records()))
        # the owner's message is line 8 of the file
        self.assertEqual((rows["reask|sess1|8"]["problem_kind"], rows["reask|sess1|8"]["detail"]), ("reask", "strong"))
        self.assertEqual(rows["reask|sess1|8"]["ts"], at(20)[:-1] + ".000Z")
        mismatch = rows["proj/sess1|mismatch|agent-a"]
        self.assertEqual((mismatch["place_kind"], mismatch["place"], mismatch["agent"], mismatch["source"],
                          mismatch["session"]), ("helper", "dev-kit:coder", "a", "spend-kit", "sess1"))
        self.assertGreater(mismatch["cost_units"], 0)
        self.assertEqual(rows["proj/sess1|redone|agent-a"]["problem_kind"], "redone")
        shared = self.records("dup_shared")[0]
        self.assertTrue(shared["place_kind"] == "file" and shared["place"].endswith("/w/a.py"), shared)
        self.assertEqual(len(self.records("dup_reread")), 1)
        launch = rows["proj/sess1|launch|tu3"]
        self.assertEqual((launch["problem_kind"], launch["place"]), ("dup_launch", "dev-kit:coder"))
        self.assertNotIn(SECRET, self.text())

    # protects: Rule
    def test_a_second_scan_of_a_grown_session_writes_no_event_again(self):
        path = self.busy_session()
        self.run_cmd("scan", "--force")
        before = self.keys()
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(reply("m9", 40)) + "\n")
        self.run_cmd("scan", "--force")
        self.assertEqual(self.keys(), before)

    # protects: Flow
    def test_a_long_session_an_opus_coder_and_a_finished_days_spend_and_waste_are_problem_lines(self):
        entries = []
        for number in range(100):
            entries += [owner(0, f"go {number} {SECRET}"), reply(f"m{number}", 1, model="claude-opus-5-5")]
        self.write("proj/sess2.jsonl", entries)
        self.helper("sess2", "agent-a", "dev-kit:coder", "tu1", [reply("h1", 2, model="claude-opus-5-5")])
        bloat = {**reply("m100", 3), "message": {"id": "m100", "model": "claude-opus-5-5", "content": [],
                                                 "usage": {"cache_read_input_tokens": 900_000}}}
        self.write("proj/sess2.jsonl", [bloat], mode="a")
        with mock.patch.object(spend, "WEEKLY_LIMIT_UNITS", 1_000_000):
            self.run_cmd("scan", "--force")
        day = at(0)[:10]
        rows = {row["key"]: row for row in self.records()}
        self.assertIn("100 main turns so far", rows["proj/sess2|long_session"]["detail"])
        self.assertEqual((rows["proj/sess2|opus_coder|agent-a"]["place"], rows["proj/sess2|opus_coder|agent-a"]["agent"]),
                         ("dev-kit:coder", "a"))
        spent = rows[f"proj/sess2|token_spend|{day}"]
        self.assertEqual(spent["problem_kind"], "token_spend")
        self.assertGreater(spent["cost_units"], rows[f"proj/sess2|token_waste|{day}"]["cost_units"])
        self.assertNotIn(SECRET, self.text())

    # protects: Rule
    def test_a_throwaway_run_and_a_folder_that_cannot_be_made_write_nothing_and_change_no_output(self):
        self.busy_session()
        os.environ[record_events.DIR_ENV] = str(self.tmp / "file" / "x")
        (self.tmp / "file").write_text("", encoding="utf-8")
        self.assertIn("scanned", self.run_cmd("scan", "--force"))
        del os.environ[record_events.DIR_ENV]
        with mock.patch.object(Path, "home", return_value=self.tmp / "home"):
            self.assertIsNone(record_events.live_path())
            record_events.problem("reask", "k", "spend-kit")
            self.assertFalse((self.tmp / "home").exists())


class AlarmProblemTestCase(Records, test_spend_experiments.ExperimentFixture):
    runs = test_spend_experiments.CountTestCase.runs
    lines = test_spend_experiments.CountTestCase.lines

    # protects: Flow
    def test_an_experiment_alarm_is_one_problem_line_of_its_variant(self):
        self.runs([("sonnet-high", False)] * 3 + [("opus-low", True)] * 3)
        self.lines("experiment alarm")
        self.lines("experiment alarm")
        row, = self.records("experiment_alarm")
        self.assertEqual((row["key"], row["place"]), ("experiment_alarm|dev-kit:coder|opus-low", "dev-kit:coder"))


class StatuslineReadingTestCase(Records, SignalsFixture):
    def line(self, pct, session="s1"):
        data = {"session_id": session, "rate_limits": {"seven_day": {"used_percentage": pct, "resets_at": 1000},
                                                       "five_hour": {"used_percentage": 10, "resets_at": 900}}}
        out = io.StringIO()
        statusline.main(io.BytesIO(json.dumps(data).encode("utf-8")), out)
        return out.getvalue()

    # protects: Rule
    def test_a_reading_the_log_skips_is_recorded_once_a_minute_per_session(self):
        self.line(30)  # logged, so not recorded
        self.assertEqual(self.records(), [])
        for session in ("s1", "s1", "s2", "s1"):
            self.assertEqual(self.line(30, session), "тиждень: 30%\n")
        self.line(25)  # a stale reading differs: recorded
        rows = self.records()
        self.assertEqual([(row["kind"], row["session"], row["week_pct"], row["five_hour_pct"]) for row in rows],
                         [("usage_reading", "s1", 30, 10), ("usage_reading", "s2", 30, 10), ("usage_reading", "s1", 25, 10)])
        self.line(25)
        self.assertEqual(len(self.records()), 3)
        old = [{**row, "ts": "2026-01-01T00:00:00.000Z"} for row in rows]
        self.live.write_text("".join(json.dumps(row) + "\n" for row in old), encoding="utf-8")
        self.line(25)  # the same reading, over a minute later
        self.assertEqual(len(self.records()), 4)

    # protects: Edge
    def test_a_records_folder_that_cannot_be_made_does_not_change_the_status_line(self):
        (self.tmp / "file").write_text("", encoding="utf-8")
        os.environ[record_events.DIR_ENV] = str(self.tmp / "file" / "x")
        self.line(30)
        self.assertEqual(self.line(30), "тиждень: 30%\n")


class ScanProblemsTestCase(Records, RetroFixture):
    def setUp(self):
        super().setUp()
        plugins_with_demo(self.tmp / "plugins")
        patcher = mock.patch.dict(os.environ, {"SPEND_KIT_BIN": str(PLUGINS / "spend-kit" / "scripts" / "spend.py")})
        patcher.start()  # this repository's spend-kit, not an installed release on PATH
        self.addCleanup(patcher.stop)

    def timed(self, entries):
        return [{**entry, "timestamp": stamp(number)} for number, entry in enumerate(entries)]

    def session(self):
        refusal = f"PreToolUse:Bash hook error: Deploy guard (docs/deploy.md): {SECRET} ask the owner first"
        entries = [owner_says("зроби"), said("ок")]                                                     # 1-2
        entries += [use(f"r{n}", "Bash", {"command": f"echo {SECRET} and a long enough command"}) for n in range(3)]  # 3-5
        entries += [done(f"r{n}", refusal, True) for n in range(3)]                                     # 6-8
        entries += [owner_says(f"не так, {SECRET}"), said("Добре, так.")]                              # 9-10
        entries += [use("sm", "SendMessage", {"to": "x"})]                                              # 11
        timed = self.timed(entries)
        timed.append(send_result("sm", stamp(12), False, f"no agent {SECRET}"))                         # 12
        timed.append({**use("sl", "Read", {"file_path": "a"}), "timestamp": stamp(13)})                 # 13
        timed.append(result("sl", stamp(33)))                                                           # 14
        timed.append({**said(f"Готово {chr(0x2014)} {SECRET}."), "timestamp": stamp(43)})               # 15: a dash
        return timed

    # protects: Flow
    def test_the_scan_findings_are_problem_lines_by_transcript_kind_and_line_with_no_text(self):
        self.write("proj/s1.jsonl", self.session())
        self.run_cmd("scan", "--force")
        rows = {row["key"]: row for row in self.records()}
        self.assertEqual({(key, rows[key]["problem_kind"], rows[key].get("place")) for key in (
            "s1|repeated_call|3", "s1|failed_calls|6", "s1|hook_refusal|6", "s1|claude_app|12", "s1|slow_call|14",
            "s1|long_pause|15")}, {
            ("s1|repeated_call|3", "repeated_call", "Bash"), ("s1|failed_calls|6", "failed_calls", "Bash"),
            ("s1|hook_refusal|6", "hook_refusal", "PreToolUse:Bash"), ("s1|claude_app|12", "claude_app", "SendMessage"),
            ("s1|slow_call|14", "slow_call", "Read"), ("s1|long_pause|15", "long_pause", None)})
        self.assertEqual((rows["s1|failed_calls|6"]["ts"], rows["s1|failed_calls|6"]["project"]),
                         (stamp(5)[:-1] + ".000Z", "repo"))
        talk = rows["s1|talk_check|15|dash"]
        self.assertEqual((talk["problem_kind"], talk["place_kind"], talk["detail"]), ("talk_check", "rule", "dash"))
        self.assertNotIn(SECRET, self.text())

    # protects: Rule
    def test_a_re_ask_seen_by_both_plugins_has_one_key_and_a_second_scan_gives_the_same_keys(self):
        self.write("proj/s1.jsonl", self.session())
        self.run_cmd("scan", "--force")  # runs the real `spend-kit findings` too
        self.assertEqual(self.keys("reask"), ["reask|s1|9"] * 2)  # one key, so one row in the store
        first = set(self.keys())
        (self.retro / "state.json").unlink()  # the offsets are lost: everything is read again
        self.run_cmd("scan", "--force")
        self.assertEqual(set(self.keys()), first)

    # protects: Flow
    def test_many_calls_in_a_helper_and_a_command_of_three_sessions_are_problem_lines(self):
        self.write("proj/s1.jsonl", self.timed([owner_says("go")]))
        path = self.write("proj/s1/subagents/agent-a1.jsonl",
                          self.timed([use(f"c{n}", "Read", {"file_path": f"f{n}"}) for n in range(150)]))
        path.with_suffix(".meta.json").write_text('{"agentType": "demo:coder"}', encoding="utf-8")
        for name in ("t1", "t2", "t3"):
            self.write(f"proj/{name}.jsonl", self.timed([use("b", "Bash", {"command": f"deploy --token {SECRET} --all now"})]))
        self.run_cmd("scan", "--force")
        row, = self.records("many_calls")
        self.assertEqual((row["key"], row["session"], row["agent"]), ("agent-a1|many_calls", "s1", "a1"))
        script, = self.records("script_candidate")
        self.assertRegex(script["key"], r"^script_candidate\|[0-9a-f]{12}$")
        self.assertEqual((script["detail"], script["project"]), ("3 sessions, 1 project(s)", "repo"))
        self.assertNotIn(SECRET, self.text())

    # protects: Flow
    def test_a_packet_and_an_agents_report_are_problem_lines(self):
        self.write("proj/abcdef12-0.jsonl", [command("demo:lead"), owner_says(f"я ж казав не так {SECRET}"), said("ok")])
        for _ in range(2):
            self.run_cmd("parts", "--since", "2000-01-01")
            self.project_cmd("add", "--from", "x", "--text", f"move refusal | {SECRET}")
        self.assertEqual(self.keys("packet"), ["abcdef12-0|packet|1"] * 2)
        row = self.records("packet")[0]
        self.assertEqual((row["place"], row["detail"], row["session"]),
                         ("demo, global, repo", "owner correction", "abcdef12-0"))
        reports = self.records("agent_report")
        self.assertEqual((len({row["key"] for row in reports}), reports[0]["place"], reports[0]["project"]),
                         (1, "repo", "repo"))
        self.assertNotIn(SECRET, self.text())

    # protects: Rule
    def test_a_throwaway_scan_writes_nothing(self):
        del os.environ[record_events.DIR_ENV]
        self.write("proj/s1.jsonl", self.session())
        with mock.patch.object(Path, "home", return_value=self.tmp / "home"):
            self.run_cmd("scan", "--force")
            self.assertFalse((self.tmp / "home" / ".claude" / "records").exists())
        self.assertFalse(self.live.exists())

    # protects: Rule
    def test_both_plugins_hold_the_same_writer(self):
        one, two = ((PLUGINS / name / "scripts" / "record_events.py").read_text(encoding="utf-8")
                    for name in ("spend-kit", "rules-kit"))
        self.assertEqual(one, two)


class NoResultProblemTestCase(Records, RetroFixture):
    managers = test_retro.SessionRecordsTestCase.managers

    # protects: Flow
    def test_a_session_without_result_is_one_problem_line_per_mark_without_its_task_text(self):
        self.managers()
        for _ in range(2):
            self.run_cmd("scan", "--force")
        self.assertEqual(sorted(self.keys("no_result")), ["no_result|repeat:ffff6666x", "no_result|stopped:aaaa1111x",
                                                          "no_result|stopped:iiii9999x"])
        self.assertNotIn("plans/a.md", self.text())


class SignalProblemsTestCase(Records, RetroFixture):
    commit = test_retro.SignalsTestCase.commit
    signals = test_retro.SignalsTestCase.signals

    # protects: Flow
    def test_a_weak_code_spot_and_each_spend_sign_are_problem_lines_once_per_mark(self):
        for number in range(3):
            self.commit(f"fix: {SECRET} {number}", "src/a.py")
        stats = {"units": 100, "limit_units": 1000, "share": 5.0, "previous": {"share": 1.0},
                 "helpers": [{"type": "coder", "model": "Opus", "runs": 4, "per_run": 30,
                              "before": {"runs": 4, "per_run": 10}}],
                 "biggest": {"kind": "skill", "name": "manager", "share": 2.5}}
        for _ in range(2):
            self.signals(stats)
        weak, = self.records("weak_code")
        self.assertRegex(weak["key"], r"^repo\|weak:src/a\.py@[0-9a-f]{7}$")
        self.assertEqual((weak["place_kind"], weak["place"], weak["detail"]),
                         ("file", "src/a.py", "x3 bug-fix commits in 30 days"))
        mark = f"repo|spend:{retro.today()}:3|"
        self.assertEqual([(row["key"], row.get("place_kind"), row.get("place")) for row in self.records("spend_sign")], [
            (mark + "share rose", None, None), (mark + "helper coder · Opus", "helper", "coder"),
            (mark + "biggest consumer", "skill", "manager")])
        self.assertNotIn(SECRET, self.text())


if __name__ == "__main__":
    unittest.main()
