import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "plugins" / "spend-kit" / "scripts"))
import api_client  # noqa: E402

PRICES = api_client.load_prices()
UTC = datetime.timezone.utc


class FakeResponse:
    def __init__(self, body):
        self.body = json.dumps(body).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def response(model="claude-sonnet-5-5", usage=None, stop="end_turn"):
    return {
        "id": "msg_1", "model": model, "stop_reason": stop,
        "content": [{"type": "text", "text": "hi"}],
        "usage": usage or {"input_tokens": 1000, "output_tokens": 500},
    }


class LogTestCase(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.log = self.dir / "sub" / "api-calls.jsonl"
        patcher = mock.patch.dict(os.environ, {"DEV_KIT_API_LOG": str(self.log), "DEV_KIT_API_KEY": "k"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def lines(self):
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()]


class CostTest(unittest.TestCase):
    def line(self, **kw):
        base = {"model": "claude-sonnet-5-5", "batch": False, "input": 0, "output": 0,
                "cache_write_5m": 0, "cache_write_1h": 0, "cache_read": 0}
        base.update(kw)
        return base

    def test_plain_tokens(self):
        # 1M input at $2 + 1M output at $10
        self.assertAlmostEqual(api_client.cost_usd(self.line(input=10**6, output=10**6), PRICES), 12.0)

    def test_cache_writes_and_reads(self):
        line = self.line(cache_write_5m=10**6, cache_write_1h=10**6, cache_read=10**6)
        # 1.25 * 2 + 2.0 * 2 + 0.10
        self.assertAlmostEqual(api_client.cost_usd(line, PRICES), 6.6)

    def test_batch_is_half(self):
        self.assertAlmostEqual(api_client.cost_usd(self.line(input=10**6, batch=True), PRICES), 1.0)

    def test_haiku_long_prompt_prices(self):
        short = self.line(model="claude-haiku-5-5", input=100000, output=10**6)
        long = self.line(model="claude-haiku-5-5", input=100001, output=10**6)
        self.assertAlmostEqual(api_client.cost_usd(short, PRICES), 0.01 + 0.5)
        self.assertAlmostEqual(api_client.cost_usd(long, PRICES), round(100001 * 0.5 / 10**6 + 2.5, 6))

    def test_unknown_model_has_no_cost(self):
        self.assertIsNone(api_client.cost_usd(self.line(model="claude-new-9"), PRICES))


class UsageMapTest(unittest.TestCase):
    def test_split_by_ttl(self):
        usage = {"input_tokens": 5, "output_tokens": 6, "cache_read_input_tokens": 7,
                 "cache_creation_input_tokens": 30,
                 "cache_creation": {"ephemeral_5m_input_tokens": 10, "ephemeral_1h_input_tokens": 20}}
        self.assertEqual(api_client.tokens_from_usage(usage), {
            "input": 5, "output": 6, "cache_write_5m": 10, "cache_write_1h": 20, "cache_read": 7})

    def test_no_split_counts_as_5m(self):
        t = api_client.tokens_from_usage({"input_tokens": 1, "cache_creation_input_tokens": 9})
        self.assertEqual((t["cache_write_5m"], t["cache_write_1h"], t["output"]), (9, 0, 0))


class CallTest(LogTestCase):
    def test_call_writes_one_line_with_cost(self):
        sent = []

        def opener(request, timeout):
            sent.append(request)
            return FakeResponse(response())

        result = api_client.call({"model": "claude-sonnet-5-5", "max_tokens": 10, "messages": []},
                                 "Proj", "Proj key", opener=opener)
        self.assertEqual(result["id"], "msg_1")
        self.assertEqual(sent[0].get_header("X-api-key"), "k")
        [line] = self.lines()
        self.assertEqual((line["project"], line["key"], line["model"], line["batch"]),
                         ("Proj", "Proj key", "claude-sonnet-5-5", False))
        self.assertAlmostEqual(line["cost_usd"], (1000 * 2 + 500 * 10) / 10**6)
        self.assertEqual(line["request_id"], "msg_1")
        api_client.parse_ts(line["ts"])

    def test_retry_then_success_writes_one_line(self):
        calls = []

        def opener(request, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError(request.full_url, 529, "overloaded", {}, io.BytesIO(b"{}"))
            return FakeResponse(response())

        api_client.call({"model": "m", "messages": []}, "P", "K", opener=opener, sleep=lambda s: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(self.lines()), 1)

    def test_bad_request_writes_nothing(self):
        def opener(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 400, "bad", {}, io.BytesIO(b"{\"error\":1}"))

        with self.assertRaises(api_client.ApiError):
            api_client.call({"model": "m", "messages": []}, "P", "K", opener=opener)
        self.assertFalse(self.log.exists())

    def test_key_name_required(self):
        with self.assertRaises(api_client.UsageError):
            api_client.call({"model": "m"}, "P", "", opener=lambda r, timeout: FakeResponse(response()))

    def test_refusal_exit_3_and_line_written(self):
        with mock.patch.object(api_client, "post", return_value=response(stop="refusal")), \
                redirect_stderr(io.StringIO()):
            code = api_client.main(["call", "--model", "claude-sonnet-5-5", "--key-name", "K", "--project", "P",
                                    "--prompt", "x"], out=io.StringIO())
        self.assertEqual(code, 3)
        self.assertEqual(len(self.lines()), 1)

    def test_cli_prints_text(self):
        out = io.StringIO()
        with mock.patch.object(api_client, "post", return_value=response()):
            code = api_client.main(["call", "--model", "claude-sonnet-5-5", "--key-name", "K", "--project", "P",
                                    "--prompt", "x"], out=out)
        self.assertEqual((code, out.getvalue().strip()), (0, "hi"))


class ReportTest(LogTestCase):
    def write(self, key, model, inp, days_ago, batch=False, cost=None):
        ts = datetime.datetime.now(UTC) - datetime.timedelta(days=days_ago)
        line = api_client.make_line("P", key, model, {"input_tokens": inp}, batch=batch, prices=PRICES, ts=ts)
        line["cost_usd"] = cost  # a writer that computes no dollars; report computes it from tokens
        api_client.append_line(line)

    def test_report_sums_per_key_in_window(self):
        self.write("A", "claude-sonnet-5-5", 10**6, 1)
        self.write("A", "claude-sonnet-5-5", 10**6, 40)  # outside 30 days
        self.write("B", "claude-opus-5-5", 10**6, 2, batch=True)
        self.write("B", "claude-new-9", 10**6, 2)
        with open(self.log, "a", encoding="utf-8") as f:
            f.write("not json\n")
        out = io.StringIO()
        self.assertEqual(api_client.main(["report"], out=out), 0)
        text = out.getvalue()
        self.assertRegex(text, r"A\s+2\.00 USD  1 calls")
        self.assertRegex(text, r"B\s+2\.00 USD  2 calls")
        self.assertIn("no price for model claude-new-9: 1 lines", text)
        self.assertIn("1 broken lines skipped", text)

    def test_reconcile(self):
        self.write("A", "claude-sonnet-5-5", 10**6, 1)  # $2.00
        self.write("C", "claude-sonnet-5-5", 10**6, 1)  # $2.00, not in Console
        out = io.StringIO()
        code = api_client.main(["reconcile", "--console", "A=$2.30", "--console", "Zhratva test=5"], out=out)
        text = out.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("A: Console $2.30, log $2.00: ok", text)
        self.assertIn("C: Console -, log $2.00: not in Console", text)
        self.assertIn("Zhratva test: Console $5.00, log -: not logged", text)
        self.assertIn("line: reconciled 30d Console/log:", text)

    def test_reconcile_gap(self):
        rows, gap = api_client.reconcile({"A": 10.0}, {"A": 8.0})
        self.assertEqual((rows[0][3], gap), ("gap", True))
        rows, gap = api_client.reconcile({"A": 10.0}, {"A": 9.1})
        self.assertEqual((rows[0][3], gap), ("ok", False))

    def test_reconcile_status_suffix(self):
        # The Console names an expired key "<name> Expired"; the log keeps "<name>".
        rows, gap = api_client.reconcile({"Zhratva test Expired": 95.08}, {"Zhratva test": 95.0})
        self.assertEqual(rows, [("Zhratva test", 95.08, 95.0, "ok")])
        self.assertFalse(gap)
        rows, _ = api_client.reconcile({"Zhratva test Expired": 95.08}, {"Zhratva test": 64.14})
        self.assertEqual(rows[0][3], "gap")

    def test_bad_console_arg(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(api_client.main(["reconcile", "--console", "A"], out=io.StringIO()), 2)


class OldFolderTest(unittest.TestCase):
    """The log moved from ~/.claude/dev-kit to ~/.claude/spend-kit; other projects' programs still append to the old one."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.new, self.old = self.dir / "spend-kit", self.dir / "dev-kit"
        self.old.mkdir()
        patcher = mock.patch.dict(os.environ, {"SPEND_KIT_DIR": str(self.new), "SPEND_KIT_OLD_DIR": str(self.old)})
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("DEV_KIT_API_LOG", None)  # restored with the patch

    def old_call(self, key, days_ago=1):
        """A line a program of another project appends to the old log by its own code."""
        ts = datetime.datetime.now(UTC) - datetime.timedelta(days=days_ago)
        line = api_client.make_line("Other", key, "claude-sonnet-5-5", {"input_tokens": 10**6}, prices=PRICES, ts=ts)
        api_client.append_line(line, self.old / "api-calls.jsonl")

    def report(self):
        out = io.StringIO()
        self.assertEqual(api_client.main(["report", "--days", "30"], out=out), 0)
        return out.getvalue()

    # protects: Flow
    def test_first_use_copies_the_log_and_the_credit_log_once_and_keeps_the_old_files(self):
        self.old_call("A")
        (self.old / "credits.md").write_text("- 2026-11-17 | balance $10\n", encoding="utf-8")
        self.assertEqual(self.new / "api-calls.jsonl", api_client.log_path())
        self.assertEqual(self.old.joinpath("api-calls.jsonl").read_bytes(), (self.new / "api-calls.jsonl").read_bytes())
        self.assertEqual("- 2026-11-17 | balance $10\n", (self.new / "credits.md").read_text(encoding="utf-8"))
        (self.new / "credits.md").write_text("- 2026-11-24 | balance $9\n", encoding="utf-8")
        api_client.log_path()
        self.assertEqual("- 2026-11-24 | balance $9\n", (self.new / "credits.md").read_text(encoding="utf-8"),
                         "a second use must not overwrite the new file")
        self.assertTrue((self.old / "api-calls.jsonl").exists() and (self.old / "credits.md").exists())

    # protects: Bug
    def test_report_counts_a_copied_line_once_and_a_line_added_to_the_old_log_later(self):
        self.old_call("A")
        self.old_call("A")  # an identical-looking second call: two lines, both copied
        api_client.log_path()  # the copy
        self.old_call("B")  # another project's program appends to the old path after the copy
        api_client.append_line(api_client.make_line("P", "C", "claude-sonnet-5-5", {"input_tokens": 10**6},
                                                    prices=PRICES), api_client.log_path())
        text = self.report()
        self.assertRegex(text, r"A\s+4\.00 USD  2 calls")
        self.assertRegex(text, r"B\s+2\.00 USD  1 calls")
        self.assertRegex(text, r"C\s+2.00 USD  1 calls")
        self.assertIn("and the old log", text)
        out = io.StringIO()
        api_client.main(["reconcile", "--console", "B=2"], out=out)
        self.assertIn("B: Console $2.00, log $2.00: ok", out.getvalue())

    # protects: Edge
    def test_report_reads_the_new_log_alone_when_the_old_folder_is_gone(self):
        self.old_call("A")
        api_client.log_path()  # the copy
        shutil.rmtree(self.old)
        text = self.report()
        self.assertRegex(text, r"A\s+2\.00 USD  1 calls")
        self.assertNotIn("and the old log", text)


class RobustnessTest(LogTestCase):
    def test_bad_since_is_usage_error(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(api_client.main(["report", "--since", "2026/11/01"], out=io.StringIO()), 2)

    def test_stream_refused(self):
        with self.assertRaises(api_client.UsageError):
            api_client.call({"model": "m", "stream": True}, "P", "K", opener=lambda r, timeout: None)

    def test_non_json_answer_is_api_error(self):
        class Raw(FakeResponse):
            def __init__(self):
                self.body = b"event: message_start"

        with self.assertRaises(api_client.ApiError):
            api_client.call({"model": "m"}, "P", "K", opener=lambda r, timeout: Raw())

    def test_retry_after_not_a_number(self):
        self.assertEqual(api_client.retry_delay("soon", 1), 2.0)
        self.assertEqual(api_client.retry_delay("3", 0), 3.0)

    def test_ts_with_fraction_and_offset(self):
        a = api_client.parse_ts("2026-11-21T14:03:05.1234567Z"[:26] + "Z")
        b = api_client.parse_ts("2026-11-21T16:03:05+02:00")
        self.assertEqual((a.hour, b.hour), (14, 14))
        with self.assertRaises(ValueError):
            api_client.parse_ts("2026-11-21T14:03:05")


class ProjectNameTest(unittest.TestCase):
    def test_worktree_gives_main_repo_name(self):
        here = Path(__file__).resolve().parent
        name = api_client.default_project(here)
        self.assertNotEqual(name, "tests")
        self.assertNotEqual(name, ".git")



class BalanceTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.credits = self.dir / "credits.md"
        self.credits.write_text(
            "# Credits\n"
            "- 2026-11-20 | balance $89.95 | API credit (Max): about $89.95 left of $100, expires 2026-12-05\n"
            "- 2026-11-29 | balance $3.00 purchased, $6.23 promotional | API credit (Max): $6.23 left of $100, "
            "expires 2026-12-05 | spent 30d $161.85 by A\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def line(self, day, inp):
        ts = datetime.datetime(2026, 11, day, 9, tzinfo=UTC)
        return api_client.make_line("P", "A", "claude-sonnet-5-5", {"input_tokens": inp}, prices=PRICES, ts=ts)

    def test_last_read_minus_spend_from_its_day(self):
        lines = [self.line(28, 10**6), self.line(29, 10**6)]  # the day before the read is not counted
        got = api_client.balance(datetime.datetime(2026, 12, 1, tzinfo=UTC), self.credits, lines, PRICES)
        self.assertEqual((got["read_date"], got["age_days"]), ("2026-11-29", 2))
        self.assertAlmostEqual(got["read_usd"], 9.23)
        self.assertAlmostEqual(got["left_usd"], 9.23 - got["spent_since_usd"])
        self.assertGreater(got["spent_since_usd"], 0)

    def test_expired_credit_is_not_left(self):
        got = api_client.balance(datetime.datetime(2026, 12, 6, tzinfo=UTC), self.credits, [], PRICES)
        self.assertAlmostEqual(got["left_usd"], 3.00)

    def test_bonus_credit_against_an_even_spend(self):
        """Protects: work goes to the API while more bonus credit is left than an even spend up to its expiry."""
        self.credits.write_text(
            "- 2026-11-29 | balance $0.00 purchased, $6.23 promotional | API credit (Max): $6.23 left of $100, expires 2026-12-05\n"
            "- 2026-12-06 | balance $0.00 purchased, $100.00 promotional | API credit (Max): $100.00 left, expires 2027-01-02\n"
            "- 2026-12-23 | balance $0.00 purchased, $98.41 promotional | API credit (Max): $98.41 left, expires 2027-01-02"
            " | spent 30d $64.86 by A\n", encoding="utf-8")
        day = datetime.datetime(2026, 12, 24, tzinfo=UTC)
        got = api_client.bonus_credit(day, self.credits)
        self.assertAlmostEqual(got["even_usd"], 100 * 9 / 27)
        self.assertEqual((got["days_left"], got["left_usd"], got["use_api"]), (9, 98.41, True))
        self.assertFalse(api_client.bonus_credit(day, self.credits, spent=70)["use_api"])
        self.assertTrue(api_client.bonus_credit(datetime.datetime(2027, 1, 2, tzinfo=UTC), self.credits)["use_api"])
        self.assertIsNone(api_client.bonus_credit(datetime.datetime(2027, 1, 3, tzinfo=UTC), self.credits))

    def test_bonus_credit_reads_a_line_that_names_the_full_sum(self):
        """Protects: a credits.md line written as «$6.23 left of $100, expires ...» is still read."""
        got = api_client.bonus_credit(datetime.datetime(2026, 11, 30, tzinfo=UTC), self.credits)
        self.assertEqual((got["expires"], got["left_usd"]), ("2026-12-05", 6.23))
        self.assertAlmostEqual(got["even_usd"], 89.95 * 5 / 15)

    def test_two_credits_on_one_line_keep_their_own_dates(self):
        """Protects: the credit that expires first is judged by its own sum, also when one log part names two credits."""
        self.credits.write_text("- 2026-12-23 | balance $0.00 purchased, $105.00 promotional | A: $5.00 left, expires "
                                "2027-01-02; B: $100.00 left, expires 2027-02-01\n", encoding="utf-8")
        got = api_client.bonus_credit(datetime.datetime(2026, 12, 24, tzinfo=UTC), self.credits)
        self.assertEqual((got["expires"], got["left_usd"]), ("2027-01-02", 5.0))

    def test_min_exit_code_and_no_read(self):
        with mock.patch.object(api_client, "credits_path", return_value=self.credits), \
                mock.patch.object(api_client, "read_all_lines", return_value=([], 0)):
            self.assertEqual(api_client.main(["balance", "--min", "1"], out=io.StringIO()), 0)
            self.assertEqual(api_client.main(["balance", "--min", "100"], out=io.StringIO()), 3)
        with mock.patch.object(api_client, "credits_path", return_value=self.dir / "none.md"), \
                redirect_stderr(io.StringIO()):
            self.assertEqual(api_client.main(["balance"], out=io.StringIO()), 1)


if __name__ == "__main__":
    unittest.main()
