"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1). Its own live records and the records import
(docs/tech/record-store.md, "Live records"). Uses the harness of watch_servers_harness.py."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from watch_servers_harness import LEAD, LEAD_SID, STALE_LINE, WatchServersWakeHarness  # noqa: E402


class WatchServersRecordsTest(WatchServersWakeHarness):
    def records(self, kind=None):
        f = self.tmp / "records" / "live.jsonl"
        rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
        return [row for row in rows if kind is None or row["kind"] == kind]

    def stub_import(self, code=0, said=""):
        """A records.py in the copied dev-kit that counts its calls and exits with `code`."""
        stub = self.plugins / "dev-kit" / "scripts" / "records" / "records.py"
        stub.write_text("import sys, os\n"
                        "open(os.path.join(os.environ['TEST_DIR'], 'import-calls.txt'), 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
                        f"print({said!r})\n"
                        f"sys.exit({code})\n", encoding="utf-8")
        return self.bin / "import-calls.txt"

    # protects: Flow
    def test_a_wake_leaves_its_records_and_never_the_message_text(self):
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(2)
        event_id = next(re.match(rf"WAKE {LEAD} (\S+) ", line).group(1) for line in log if line.startswith(f"WAKE {LEAD} "))
        pending = [(row["action"], row.get("reason")) for row in self.records("wake_pending") if row["evt"] == event_id]
        self.assertEqual([("add", "stale"), ("drop", "taken")], pending, self.records())
        sends = self.records("send_usage")
        self.assertEqual([(LEAD, event_id, True)], [(row["name"], row["evt"], row["ok"]) for row in sends], sends)
        self.assertEqual(LEAD_SID, sends[0]["target_session"])
        self.assertNotIn("waiting 25 min", (self.tmp / "records" / "live.jsonl").read_text(encoding="utf-8"),
                         "the text of a message is never recorded")
        changed = [row for row in self.records("wake_state") if row.get("name") == LEAD]
        self.assertTrue(changed and "LastWake" in changed[0]["changes"], self.records())

    # protects: Rule
    def test_a_decision_is_written_once_per_reason_not_every_round(self):
        # The lead is idle but its transcript is fresh: the move ask waits (idle_short) in every one of the 3 rounds.
        log = self.run_watch(3)
        rows = [row for row in self.records("decision") if row["name"] == LEAD and row["decision"] == "move_ask"]
        self.assertEqual(["idle_short"], [row["reason"] for row in rows], log)
        self.assertEqual(LEAD_SID, rows[0]["session"])
        self.age_transcript(60)  # now the ask is due: a new reason is a new row
        self.run_watch(1)
        rows = [row["reason"] for row in self.records("decision") if row["name"] == LEAD and row["decision"] == "move_ask"]
        self.assertEqual(["idle_short", "asked"], rows)

    # protects: Bug
    def test_a_failing_records_import_warns_once_and_does_not_break_the_round(self):
        calls = self.stub_import(code=3, said="boom")
        (self.bin / "check.txt").write_text(STALE_LINE + "\n", encoding="utf-8")
        log = self.run_watch(3)
        self.assertEqual(["WARN records import failed (exit 3): boom"], [line for line in log if "records import" in line], log)
        self.assertEqual(1, len(self.wakes()), "the wake of the round was sent")
        self.assertEqual(["import --quiet --max-seconds 40"], calls.read_text(encoding="utf-8").splitlines(),
                         "one import in 3 rounds: at most one per 5 minutes")

    # protects: Edge
    def test_the_import_runs_every_round_while_the_log_is_near_its_rotation_size_and_never_with_once(self):
        calls = self.stub_import()
        (self.pult / "logs" / "servers.log").write_text("2026-11-20T08:00:00 X " + "x" * int(0.95 * 1024 * 1024) + "\n", encoding="utf-8")
        self.run_watch(3)
        self.assertEqual(3, len(calls.read_text(encoding="utf-8").splitlines()))
        calls.unlink()
        self.run_watch(1, "-Once")
        self.assertFalse(calls.exists())


if __name__ == "__main__":
    unittest.main()
