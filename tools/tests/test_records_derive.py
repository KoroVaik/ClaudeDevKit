"""What the store derives from its own rows (plugins/dev-kit/scripts/records/derive.py): the new kinds of problems with their
thresholds, the incremental run, the model rates and the spend rollup. Synthetic transcripts and logs in temp folders."""
import contextlib
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
PLUGINS = TESTS.parent.parent / "plugins"
sys.path.insert(0, str(PLUGINS / "dev-kit" / "scripts" / "records"))
sys.path.insert(0, str(TESTS))
import db  # noqa: E402
import derive  # noqa: E402
import records  # noqa: E402
from test_records_transcripts import assistant, lines, result, row, tool_use  # noqa: E402

FOLDER = "C--Users-korov-MyRepositories-Alpha"
S = "s1"
BASE = dt.datetime(2026, 12, 1, 10, 0, 0, tzinfo=dt.timezone.utc)


def at(seconds):
    return (BASE + dt.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def usage(five=0, hour=0, read=0):
    """A usage block that wrote `five` 5-minute and `hour` 1-hour cache tokens."""
    return {"input_tokens": 3, "output_tokens": 1, "cache_read_input_tokens": read,
            "cache_creation_input_tokens": five + hour,
            "cache_creation": {"ephemeral_5m_input_tokens": five, "ephemeral_1h_input_tokens": hour}}


class DeriveCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        self.tmp = Path(folder)
        patch = mock.patch.dict(os.environ, {"RECORDS_CLAUDE_DIR": str(self.tmp / "claude"), "RECORDS_DIR": str(self.tmp / "records"),
                                             "RECORDS_TOKENTRACKER_DIR": str(self.tmp / "tracker")})
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, name, *entries, mode="w"):
        path = self.tmp / "claude" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, mode, encoding="utf-8", newline="\n") as handle:
            handle.write(lines(*entries) if entries and not isinstance(entries[0], str) else "".join(entries))
        return path

    def transcript(self, *entries, mode="w"):
        return self.write(f"projects/{FOLDER}/{S}.jsonl", *entries, mode=mode)

    def imported(self):
        self.assertEqual(records.run_import(), [])

    def problems(self, *kinds):
        with contextlib.closing(db.connect_read()) as conn:
            found = conn.execute(f"SELECT key, kind, place_kind, place, cost_units, detail FROM problems WHERE kind IN"
                                 f" ({','.join('?' * len(kinds))}) ORDER BY ts, key", kinds).fetchall()
        return [tuple(item) for item in found]

    def keys(self, kind):
        return [item[0] for item in self.problems(kind)]


class ColdCacheTests(DeriveCase):
    def messages(self):
        """Seven messages after a first one: which of them is a cold cache is the test."""
        miss = assistant(S, "m5", at(730), usage=usage(five=60_000))
        miss["message"]["diagnostics"] = {"cache_miss_reason": {"type": "messages_changed", "cache_missed_input_tokens": 5}}
        return [assistant(S, "m1", at(0), usage=usage(five=60_000)),                    # the first: building the context
                assistant(S, "m2", at(10), usage=usage(five=60_000, read=1000)),         # no pause
                assistant(S, "m3", at(700), usage=usage(five=60_000)),                   # 690 s after a 5-minute write
                assistant(S, "m4", at(720), usage=usage(five=100, read=90_000)),         # small write
                miss,                                                                    # a miss reason, no pause
                assistant(S, "m6", at(1730), usage=usage(hour=60_000)),                  # 1000 s, but a 1-hour cache
                assistant(S, "m7", at(5000), usage=usage(five=49_999)),                  # a pause, but under the threshold
                assistant(S, "m8", at(9000), usage=usage(hour=70_000))]                  # 4000 s after a 1-hour write

    # protects: Rule
    def test_a_pause_longer_than_the_cache_lives_or_a_miss_reason_with_a_large_write_is_cold(self):
        self.transcript(*self.messages())
        self.imported()
        self.assertEqual(self.keys("cold_cache"), ["cold_cache:m3", "cold_cache:m5", "cold_cache:m8"])
        first = self.problems("cold_cache")[0]
        self.assertEqual(first[2:5], ("session", S, round(60_000 * 1.25 - 60_000 * 0.1)))  # a Sonnet message: weight 1
        self.assertIn('"reason": "pause"', first[5])
        self.assertIn('"reason": "messages_changed"', self.problems("cold_cache")[1][5])

    # protects: Rule
    def test_a_helper_cold_cache_is_placed_at_its_type_and_a_first_message_is_never_cold(self):
        self.write(f"projects/{FOLDER}/{S}/subagents/agent-a1.jsonl", *[
            assistant(S, "h1", at(0), usage=usage(five=90_000), agentId="a1", isSidechain=True, attributionAgent="dev-kit:coder"),
            assistant(S, "h2", at(900), usage=usage(five=90_000), agentId="a1", isSidechain=True, attributionAgent="dev-kit:coder")])
        self.imported()
        self.assertEqual([item[:4] for item in self.problems("cold_cache")],
                         [("cold_cache:h2", "cold_cache", "helper", "dev-kit:coder")])

    # protects: Rule
    def test_a_second_run_adds_nothing_and_a_late_row_inside_the_overlap_is_found(self):
        self.transcript(*self.messages())
        self.imported()
        before = self.keys("cold_cache")
        self.imported()
        self.assertEqual(self.keys("cold_cache"), before)
        # a row written late with an older time (a stalled writer): an hour behind the newest message, inside the overlap
        self.transcript(assistant(S, "late", at(8000), usage=usage(five=80_000)), mode="a")
        self.imported()
        self.assertEqual(self.keys("cold_cache"), ["cold_cache:m3", "cold_cache:m5", "cold_cache:late", "cold_cache:m8"])
        with contextlib.closing(db.connect_read()) as conn:
            self.assertEqual(conn.execute("SELECT value FROM derive_state WHERE name = 'ts:messages'").fetchone()[0], at(9000))


class OtherKindTests(DeriveCase):
    # protects: Rule
    def test_denied_tools_long_waits_errors_compactions_and_refusals(self):
        refused = assistant(S, "r1", at(11))
        refused["message"]["stop_reason"] = "refusal"
        notice = assistant(S, "r2", at(12), model="<synthetic>")
        notice["message"]["stop_reason"] = "refusal"
        self.transcript(
            assistant(S, "a1", at(0), blocks=[tool_use("t1", "Bash", command="python run.py"), tool_use("t2", "Bash", command="ls"),
                                              tool_use("t3", "AskUserQuestion", question="x"), tool_use("t4", "Agent", subagent_type="x"),
                                              tool_use("t5", "Bash", command="rm -rf x")]),
            result(S, at(601), "t1", "ok"), result(S, at(599), "t2", "ok"), result(S, at(5000), "t3", "ok"),
            result(S, at(5000), "t4", "ok"), result(S, at(2), "t5", "no", toolDenialKind="permission-rule"),
            assistant(S, "e1", at(10), isApiErrorMessage=True, error="rate_limit", apiErrorStatus=429),
            refused, notice,
            row("system", at(20), S, subtype="compact_boundary", compactMetadata={"trigger": "auto", "preTokens": 9, "postTokens": 3,
                                                                                   "durationMs": 5}),
            row("system", at(21), S, subtype="api_error", retryAttempt=2, maxRetries=10, error={"status": 529}),
            row("system", at(22), S, subtype="model_refusal_fallback", apiRefusalCategory="cyber", direction="retry",
                fallbackModel="claude-opus-4-8", requestId="req-r1"))
        self.imported()
        self.assertEqual(self.problems("long_wait"), [("long_wait:t1", "long_wait", "tool", "Bash:python", None, '{"seconds": 601}')])
        self.assertEqual([item[:4] for item in self.problems("tool_denied")],
                         [("tool_denied:t5", "tool_denied", "tool", "Bash")])
        self.assertEqual([(item[3], item[5]) for item in self.problems("api_error")],
                         [("rate_limit 429", '{"model": "claude-sonnet-5-5"}'),
                          ("http 529", '{"error.status": 529, "maxRetries": 10, "retryAttempt": 2}')])
        self.assertEqual([item[3] for item in self.problems("compaction")], [S])
        self.assertIn('"trigger": "auto"', self.problems("compaction")[0][5])
        self.assertEqual([(item[3], item[5]) for item in self.problems("model_refusal")],
                         [("claude-sonnet-5-5", '{"apiRefusalCategory": "cyber", "fallbackModel": "claude-opus-4-8"}')])

    # protects: Rule
    def test_failed_wakes_and_moves_come_from_the_log_once_each(self):
        self.write("pc-kit/logs/servers.log", "2026-12-01T10:00:00 WAKE-FAILED L: Alpha 1201100000-abcd no agent named x\n"
                   "2026-12-01T10:01:00 MOVE-FAILED M: task: the load resume failed\n"
                   "2026-12-01T10:02:00 HANDOFF-TIMEOUT L: Alpha (no answer in 300 s)\n"
                   "2026-12-01T10:03:00 WAKE L: Alpha 1201100300-abcd cause=ping kinds=ping\n")
        self.imported()
        self.assertEqual([item[1:4] for item in self.problems("wake_failed", "move_failed")],
                         [("wake_failed", "wake", "L: Alpha"), ("move_failed", "move", "M: task"),
                          ("move_failed", "move", "L: Alpha")])
        self.write("pc-kit/logs/servers.log", "2026-12-01T10:04:00 WAKE-FAILED L: Alpha 1201100400-beef not taken after 3 sends\n",
                   mode="a")
        self.imported()
        self.assertEqual(len(self.problems("wake_failed")), 2)
        self.imported()
        self.assertEqual(len(self.problems("wake_failed", "move_failed")), 4)


class RateAndRollupTests(DeriveCase):
    def one(self, sql):
        with contextlib.closing(db.connect_read()) as conn:
            return tuple(conn.execute(sql).fetchone())

    # protects: Rule
    def test_the_rollup_follows_late_files_and_new_prices(self):
        total = "SELECT SUM(messages), SUM(units) FROM spend_rollup"
        self.transcript(assistant(S, "m1", at(0)), assistant(S, "m2", at(60)))
        self.imported()
        self.assertEqual(self.one(total), (2, 181.0))
        old = BASE - dt.timedelta(days=30)  # a file that arrives late, for a day long past
        self.write(f"projects/{FOLDER}/old.jsonl", assistant("s0", "o1", old.strftime("%Y-%m-%dT%H:%M:%SZ")))
        self.imported()
        self.assertEqual(self.one(total), (3, 271.5))
        with contextlib.closing(db.connect()) as conn:  # a changed weight: every day is added up again
            conn.execute("UPDATE model_weights SET weight = 2 WHERE kind = 'units' AND model_match = 'sonnet'")
            conn.commit()
            derive.derive_problems(conn, changed=False)
            conn.commit()
        self.assertEqual(self.one(total), (3, 181.0 * 2 + 90.5 * 2))

    # protects: Edge
    def test_a_model_the_price_file_does_not_list_has_units_and_no_usd(self):
        self.transcript(assistant(S, "m1", at(0), model="claude-opus-4-8"))
        self.imported()
        self.assertEqual(self.one("SELECT priced, units, usd FROM message_cost"), (0, 90.5 * 1.5, None))


if __name__ == "__main__":
    unittest.main()
