"""spend-kit: the size of the weekly limit while Claude counts usage lower (an offer), and the shares counted with it."""
import datetime
import json
import os
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_spend  # noqa: E402  the modules: an imported test class would run here too
import test_spend_stats  # noqa: E402
from test_spend import assistant, spend  # noqa: E402


def utc(day, hour=0):
    return datetime.datetime(2026, 11, day, hour, tzinfo=datetime.timezone.utc)


OFFER = ((utc(20), utc(27), 2),)
KEY = "2026-11-20"


def millions(name, stamp, units):
    return assistant(name, "claude-sonnet-5-5", {"input_tokens": units * 1_000_000}, stamp)


class OfferTestCase(test_spend.SpendFixture):
    log = test_spend_stats.StatsFixture.log
    NOW = utc(25, 12)

    def setUp(self):
        super().setUp()
        for patcher in (mock.patch.object(spend, "OFFERS", OFFER), mock.patch.object(spend, "WEEKLY_LIMIT_UNITS", 100e6),
                        mock.patch.object(spend, "now_utc", return_value=self.NOW)):
            patcher.start()
            self.addCleanup(patcher.stop)
        oldest = self.write("ancient/oldest.jsonl", [])  # every window of a test lies inside the kept transcripts
        os.utime(oldest, (utc(1).timestamp(),) * 2)

    # protects: Bug
    def test_a_session_over_an_offers_edges_counts_each_message_at_the_size_of_its_day(self):
        self.write("proj/s1.jsonl", [millions("a", "2026-11-18T12:00:00Z", 5), millions("b", "2026-11-23T12:00:00Z", 10)])
        self.write("proj/s1/subagents/agent-a.jsonl", [millions("c", "2026-11-29T12:00:00Z", 5)])
        out = self.run_code("session", "--id", "s1")[1].splitlines()
        self.assertEqual(out[0], "~15.0% of the weekly limit, estimate")  # 5 of 100, 10 of 200, 5 of 100
        self.assertIn("main 10.0%, subagents 5.0% (1 run); 20.0M units; limit 133M units", out[1])
        self.run_code("write-session", "--id", "s1")
        written = json.loads((self.data / "sessions" / "s1.json").read_text(encoding="utf-8"))
        self.assertEqual((written["share_pct"], written["main"]["share_pct"], written["subagents"]["share_pct"]), (15, 10, 5))
        self.assertEqual(written["limit_units"], 133_333_333)

    # protects: Bug
    def test_the_fit_cuts_a_window_at_the_offer_and_keeps_both_sizes(self):
        end = utc(24)
        self.log(("2026-11-17T01:00:00Z", 0, end), ("2026-11-19T20:00:00Z", 20, end),  # 10M units: a limit of 50M
                 ("2026-11-20T04:00:00Z", 21, end), ("2026-11-23T04:00:00Z", 41, end))  # 30M units: 150M
        self.write("proj/a.jsonl", [millions("a", "2026-11-18T12:00:00Z", 10), millions("b", "2026-11-22T12:00:00Z", 30),
                                    millions("gap", "2026-11-20T01:00:00Z", 70)])  # between the spans: in no fit
        self.assertEqual(self.run_code("calibrate")[1].splitlines(), [
            "weekly limit fitted: 50.0M units from 20.0 points in 1 window(s)",
            f"during the offer of {KEY} fitted: 150.0M units from 20.0 points in 1 window(s)"])
        sizes = [self.run_code("limit", "--day", day)[1].strip() for day in ("2026-11-18", "2026-11-23", "2026-11-28")]
        self.assertEqual(sizes, ["50000000", "150000000", "50000000"])
        self.assertEqual(self.run_code("limit")[1].strip(), "150000000")  # now
        self.assertEqual(self.run_code("limit", "--since", "2026-11-24T00:00:00+00:00")[1].strip(), "150000000")

    # protects: Edge
    def test_a_mean_size_over_an_edge_weighs_the_time_on_each_side(self):
        size = spend.Limits({}).between(utc(19), utc(21))
        self.assertAlmostEqual(size, 2 / (1 / 100e6 + 1 / 200e6))

    # protects: Bug
    def test_a_fit_made_before_offers_were_known_is_refitted_without_a_new_reading(self):
        end = utc(24)
        self.log(("2026-11-17T01:00:00Z", 0, end), ("2026-11-19T20:00:00Z", 20, end))
        self.write("proj/a.jsonl", [millions("a", "2026-11-18T12:00:00Z", 10)])
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / "state.json").write_text(json.dumps(
            {"fit": {"units": 99, "date": "2026-11-19"}, "fit_checked": "2026-11-19T20:00:00+00:00"}), encoding="utf-8")
        self.run_code("scan", "--force")
        self.assertEqual(self.state()["fit"]["units"], 50_000_000)

    # protects: Rule
    def test_stats_split_a_week_over_an_edge_by_the_limit_used_not_by_units(self):
        self.write("C--Users-korov-MyRepositories-Alpha/s.jsonl", [millions("a", "2026-11-19T12:00:00Z", 10)])
        self.write("C--Users-korov-MyRepositories-Beta/s.jsonl", [millions("b", "2026-11-22T12:00:00Z", 20)])
        self.log(("2026-11-18T00:00:00Z", 1, utc(25)), ("2026-11-24T00:00:00Z", 20, utc(25)))
        self.run_code("stats")  # archives the closed week
        report = json.loads(self.run_code("stats", "--json", "--week", "-1")[1])
        self.assertEqual([(row["name"], row["share"]) for row in report["projects"]], [("Beta", 10), ("Alpha", 10)])
        self.assertEqual(spend.read_weekly()[0]["limit_units"], 150_000_000)  # 30M units were 20%
        report = json.loads(self.run_code("stats", "--json", "--days", "10")[1])
        self.assertEqual((report["share"], report["limit_units"]), (20, 150_000_000))

    # protects: Rule
    def test_a_day_is_a_problem_by_the_size_of_the_limit_on_that_day(self):
        row = {"units": 3e6, "idle": 0, "cold": 0, "bloat": 0, "wakes": 0}
        state = {"daily": {"2026-11-18": {"proj/a": dict(row)}, "2026-11-23": {"proj/a": dict(row)}}}
        lines = [line for _, line in spend.priority_lines(state, "2026-11-25")]
        self.assertEqual([line.split(": ", 1)[1] for line in lines],
                         ["spent 3.0% of the weekly limit (3.0M units); critical",
                          "spent 1.5% of the weekly limit (3.0M units)"])
