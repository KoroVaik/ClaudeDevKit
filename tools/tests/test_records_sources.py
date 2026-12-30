"""The store of records: the importer of the sources that are not transcripts (sources.py, serverlog.py, usage.py). Synthetic
files in a temp folder through env RECORDS_CLAUDE_DIR, RECORDS_DIR and RECORDS_TOKENTRACKER_DIR."""
import datetime
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
sys.path.insert(0, str(PLUGINS / "dev-kit" / "scripts" / "records"))
sys.path.insert(0, str(PLUGINS / "spend-kit" / "scripts"))

import db  # noqa: E402
import serverlog  # noqa: E402
import sources  # noqa: E402
import spend  # noqa: E402
import usage  # noqa: E402

A = "aaaaaaaa-1111-2222-3333-444444444444"
B = "bbbbbbbb-1111-2222-3333-444444444444"
C = "cccccccc-1111-2222-3333-444444444444"
SECRET = "SECRET-TEXT"


def utc_of(stamp):
    return db.utc(datetime.datetime.fromisoformat(stamp).astimezone(datetime.timezone.utc).isoformat())


class SourcesFixture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "claude"
        self.records = Path(folder.name) / "records"
        self.tracker = Path(folder.name) / "tracker"
        patch = mock.patch.dict(os.environ, {"RECORDS_CLAUDE_DIR": str(self.root), "RECORDS_DIR": str(self.records),
                                             "RECORDS_TOKENTRACKER_DIR": str(self.tracker)})
        patch.start()
        self.addCleanup(patch.stop)
        self.conn = db.connect()
        self.addCleanup(self.conn.close)
        self.log = self.root / "pc-kit" / "logs" / "servers.log"

    def write(self, path, text, mode="w"):
        path = Path(path)
        path = path if path.is_absolute() else self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, mode, encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        return path

    def lines(self, path, *records, mode="w"):
        return self.write(path, "".join((r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)) + "\n" for r in records),
                          mode)

    def run_import(self, errors=0):
        count, found = sources.import_all(self.conn)
        self.assertEqual(len(found), errors, found)
        return count

    def all(self, sql, *args):
        return [tuple(row) for row in self.conn.execute(sql, args)]

    def registry(self, *records, folder="alpha-0123456789"):
        base = {"worktree": "C:/r/Alpha/.claude/worktrees/x", "task": "plans/x.md", "parent": None, "predecessor": None,
                "status": "done", "started": "2026-11-20T10:00:00+00:00", "ended": "2026-11-20T12:00:00+00:00"}
        self.write(f"dev-kit/{folder}/sessions.json", json.dumps([{**base, **record} for record in records]))


class ServerLogTests(SourcesFixture):
    def test_rotation_and_equal_lines(self):  # Edge: the log rotates between two imports
        self.lines(self.log, "2026-11-20T10:00:00 HOLD off", "2026-11-20T10:00:00 HOLD off")
        self.assertEqual(self.run_import(), 2)
        self.lines(self.log, "2026-11-20T10:01:00 HOLD off", mode="a")
        self.assertEqual(self.run_import(), 1)
        self.lines(self.log, "2026-11-20T10:02:00 HOLD off", mode="a")
        self.log.replace(self.log.with_name("servers.log.old"))
        self.lines(self.log, "2026-11-20T10:03:00 HOLD off", "2026-11-20T10:03:00 HOLD off")
        self.assertEqual(self.run_import(), 3)
        self.assertEqual(self.run_import(), 0)
        self.assertEqual(self.all("SELECT count(*), count(DISTINCT line_hash) FROM log_events"), [(6, 6)])

    def test_local_time_summer_and_winter(self):  # Edge: the offset is the one of the line's own date
        self.lines(self.log, "2026-07-01T12:00:00 HOLD off", "2026-12-01T12:00:00 HOLD off")
        self.run_import()
        self.assertEqual([row[0] for row in self.all("SELECT ts FROM log_events ORDER BY pos")],
                         [utc_of("2026-07-01T12:00:00"), utc_of("2026-12-01T12:00:00")])

    def test_forms(self):  # Rule: per kind, where the name ends
        cases = {
            "STATE L: Alpha: up, pid 5": ("STATE", "L: Alpha", None),
            "UP PC Service, pid 5": ("UP", "PC Service", None),
            "HANDOFF-FALLBACK PC Service why": ("HANDOFF-FALLBACK", "PC Service", None),
            "WAKE PC Service 1120223325-e489 cause=note kinds=note": ("WAKE", "PC Service", None),
            "DOWN L: Alpha (was pid 5, seen up at x)": ("DOWN", "L: Alpha", None),
            f"SIZE Discuss: Два слова {A} 120 owner=1 peer=2 notify=3 units=4": ("SIZE", "Discuss: Два слова", A),
            f"MOVE M: Docs 2 {A} f.md": ("MOVE", "M: Docs 2", A),
            f"WAKE L: Alpha 1120223325-e489 cause=note kinds=note [{B}]": ("WAKE", "L: Alpha", B),
            f"WAKE L: Alpha [{B}] 1120223325-e489 cause=note": ("WAKE", "L: Alpha", B),
            f"WAKE-FAILED L: Alpha 1120223325-e489 failed: no agent {B}": ("WAKE-FAILED", "L: Alpha", None),
            f"HANDOFF-WAIT L: Alpha {B} f.md (owner active)": ("HANDOFF-WAIT", "L: Alpha", B),
            f"HANDOFF-ASKED L: Alpha f.md (owner active) [{B}]": ("HANDOFF-ASKED", "L: Alpha", B),
            f"MOVE-WAITS M: Alpha f.md (busy, 16 min) [{B}]": ("MOVE-WAITS", "M: Alpha", B),
            "STARTED L: Alpha handoff f.md": ("STARTED", "L: Alpha", None),
            "STARTED PC Service": ("STARTED", "PC Service", None),
            f"RENAMED P: Alpha -> L: Alpha {A}": ("RENAMED", "L: Alpha", A),
            f"LIMIT-END (no longer live) {A}": ("LIMIT-END", None, A),
            f"ERROR-STOP PC Service {A} (API Error: 500)": ("ERROR-STOP", "PC Service", A),
            f"ERROR-RESUME M: Два слова {A} 1120223325-e489": ("ERROR-RESUME", "M: Два слова", A),
            f"ERROR-RESUME-FAILED M: Docs 2 {A} no answer in 60 s": ("ERROR-RESUME-FAILED", "M: Docs 2", A),
            f"ERROR-PUSH M: Docs 2 {A} (message not taken)": ("ERROR-PUSH", "M: Docs 2", A),
            f"ERROR-END M: Docs 2 {A}": ("ERROR-END", "M: Docs 2", A),
            "PUSH-DROPPED 1120223325-e489 L: Alpha: 750 тис.": ("PUSH-DROPPED", None, None),
            "MODEL L: Alpha opus/medium/auto": ("MODEL", "L: Alpha", None),
            "MODE L: Alpha auto (no bans)": ("MODE", "L: Alpha", None),
            "MOVE-FAILED M: Два слова: why": ("MOVE-FAILED", "M: Два слова", None),
            "  session 2d56121f state: stopped": ("session", None, None),
            "what is this": (None, None, None),
        }
        for body, expected in cases.items():
            found = serverlog.parse("2026-11-20T10:00:00 " + body)
            self.assertEqual((found["kind"], found.get("name"), found.get("session_id")), expected, body)
        size = serverlog.parse(f"2026-11-20T10:00:00 SIZE PC Service {A} 120 owner=1 peer=2 notify=3 units=4")
        self.assertEqual([size[key] for key in ("tokens", "owner", "peer", "notify", "units")], [120, 1, 2, 3, 4])
        self.assertEqual(serverlog.parse("2026-11-20T10:00:00 WAKE-SENT PC Service 1120223325-e489 (try 2, mode auto)")["try"], 2)

    def test_hub_name_with_a_space(self):  # Edge: the hub session is "PC Service"; its logs name it with the space
        found = serverlog.parse("2026-12-06T10:00:00 WAKE-SENT PC Service 1120223325-e489 (try 2, mode default)")
        self.assertEqual((found["name"], found["try"]), ("PC Service", 2))
        self.assertEqual(serverlog.detail_of("WAKE-FAILED", "1126232317-cf1c via PC Service no answer in 60 s"),
                         "1126232317-cf1c via PC Service | no answer in 60 s | text 17 chars")
        self.assertEqual(serverlog.project_of(None, "WAKE", "PC Service", None), "~")

    def test_cp437_repair(self):  # Bug: lines of 2026-11-29 are UTF-8 read as cp437
        broken = "Чистка планів".encode("utf-8").decode("cp437")
        self.assertEqual(serverlog.repair(f"M: {broken} x"), "M: Чистка планів x")
        self.assertEqual(serverlog.repair(f"M: {broken} «Чистка»"), "M: Чистка планів «Чистка»")
        for text in ("M: Чистка «планів»", "a ╨ b ├── c", "plain"):
            self.assertEqual(serverlog.repair(text), text)

    def test_no_helper_words(self):  # Rule: the answer of a claude run is not stored, only its error words and length
        self.lines(self.log,
                   f"2026-11-20T10:00:00 WAKE-FAILED phone 1126232317-cf1c via L: Alpha You've hit your 5-hour limit {SECRET}",
                   f"2026-11-20T10:00:01 MOVE-FAILED M: Два слова: the load resume failed: {SECRET}",
                   f"2026-11-20T10:00:02 START-FAILED L: Alpha exit 1 ({SECRET})",
                   f"2026-11-20T10:00:03 HEAL-TASK-FAILED M: x aaaaaaaa (exit 2): {SECRET}", SECRET)
        self.run_import()
        self.assertEqual([row[0] for row in self.all("SELECT detail FROM log_events ORDER BY pos")], [
            "1126232317-cf1c via L: Alpha | hit your 5-hour limit | text 40 chars", "the load resume failed | text 35 chars",
            "exit 1 | text 20 chars", "aaaaaaaa | exit 2 | text 21 chars", "text 11 chars"])

    def test_session_by_name(self):  # Rule: the latest earlier SIZE line of the name, else the registry row active then
        self.registry({"id": C, "name": "M: Два слова", "started": utc_of("2026-11-20T09:00:00"),
                       "ended": utc_of("2026-11-20T09:30:00")})
        self.lines(self.log, "2026-11-20T09:10:00 WAKE M: Два слова 1120223325-e489 cause=note kinds=note",
                   "2026-11-20T09:40:00 WAKE M: Два слова 1120223325-e490 cause=note kinds=note",
                   f"2026-11-20T10:00:00 SIZE L: Alpha {A} 1", f"2026-11-20T11:00:00 SIZE L: Alpha {B} 1",
                   "2026-11-20T10:30:00 HEAL L: Alpha (down)", "2026-11-20T11:30:00 HEAL L: Alpha (down)",
                   "2026-11-20T11:31:00 WAKE phone 1120223325-e489 cause=note kinds=note")
        self.run_import()
        self.assertEqual(self.all("SELECT session_id, session_guess, project FROM log_events ORDER BY pos"),
                         [(C, 1, "Alpha"), (None, None, "Alpha"), (A, None, "Alpha"), (B, None, "Alpha"), (A, 1, "Alpha"),
                          (B, 1, "Alpha"), (None, None, None)])


class FileTests(SourcesFixture):
    def all_sources(self):
        self.registry({"id": A, "name": "M: x", "owner": True, "task_id": "plans/x.md", "reason": "plan", "extra": 1})
        self.lines("dev-kit/alpha-0123456789/refusals.jsonl",
                   {"time": "2026-11-20T10:00:00+01:00", "session": A, "name": "M: x", "reason": SECRET})
        self.lines(self.log, "2026-11-20T10:00:00 HOLD off")
        self.lines(self.log.with_name("servers.old-repo.log"), "2026-11-15T10:00:00 HOLD off")
        self.lines("spend-kit/usage-log.jsonl", {"ts": "2026-11-20T10:00:00Z", "week_pct": 4, "week_resets": 1795618800,
                                                 "five_hour_pct": None, "five_only": True}, "{broken", "[]")
        self.lines("spend-kit/weekly.jsonl", {"v": 1, "start": "2026-11-18T15:00:00Z", "end": "2026-11-25T15:00:00Z", "pct": 99,
                                              "units": 7, "limit_units": 8, "projects": {"Alpha": 7}})
        self.lines("spend-kit/experiments.jsonl", {"time": "2026-11-20T10:00:00Z", "session": A, "type": "manager",
                                                   "variant": "v", "model": "opus", "effort": "low", "tool_use_id": "t"})
        self.write("spend-kit/credits.md", "# log\n\n- 2026-11-29 | balance $1,000.50 purchased, $6.23 promotional | x: $6.23 left"
                   f" of $100, expires 2026-12-05 | {SECRET} | spent 30d $161.85 by K one, K two | reconciled 30d Console/log:"
                   " K one $144.22/$62.23 gap; K two $17.65/- not logged\n")
        self.write(f"spend-kit/sessions/{A}.json", json.dumps({"session": A, "cwd": "C:\\r\\Alpha", "units": 5, "turns": 2}))
        self.write("spend-kit/state.json", json.dumps({"daily": {"2026-11-20": {"k": {"units": 1}}}, "other": 1}))
        self.write("jobs/aaaaaaaa/state.json", json.dumps({"sessionId": A, "state": "done", "detail": SECRET, "intent": SECRET,
                   "createdAt": "2026-11-20T10:00:00.000Z", "updatedAt": "2026-11-20T10:05:00.000Z", "template": "bg",
                   "cliVersion": "2", "respawnFlags": ["--name", "M: x", "long " * 50]}))
        self.lines("jobs/aaaaaaaa/timeline.jsonl", {"at": "2026-11-20T10:00:00.000Z", "state": "working", "detail": SECRET,
                                                    "text": SECRET})
        self.lines("daemon.log", "[2026-11-20T10:00:00.000Z] [bg] bg spawned aaaaaaaa (fleet)",
                   "[2026-11-20T10:00:01.000Z] [supervisor] workers=3", "a line with no time")
        self.lines("rules-kit/done.jsonl", {"date": "2026-11-24", "set": "Alpha", "key": "k", "action": "handed", "text": SECRET})
        self.lines(self.tracker / "queue.jsonl",
                   {"source": "claude", "model": "m", "hour_start": "2026-11-20T10:00:00.000Z", "total_tokens": 1},
                   {"source": "claude", "model": "m", "hour_start": "2026-11-20T10:00:00.000Z", "total_tokens": 5})
        self.lines(self.tracker / "project.queue.jsonl", "", {"project_key": "Me/Alpha", "source": "claude",
                                                              "hour_start": "2026-11-20T10:00:00.000Z", "total_tokens": 5})
        self.lines(self.records / db.LIVE_NAME, {"ts": "2026-11-20T10:00:00Z", "kind": "wake_state", "source": "w", "session": A,
                                                 "extra": 1})

    def test_each_source_and_no_texts(self):  # Flow: every source gives its rows; Rule: no texts in the store
        self.all_sources()
        self.assertGreater(self.run_import(), 0)
        self.assertEqual(self.all("SELECT project, project_dir, owner, task_id, reason, started, data FROM registry"),
                         [("Alpha", "alpha-0123456789", 1, "plans/x.md", "plan", "2026-11-20T10:00:00Z", '{"extra": 1}')])
        self.assertEqual(self.all("SELECT session_id, project FROM refusals"), [(A, "Alpha")])
        self.assertEqual(self.all("SELECT count(*) FROM log_events"), [(2,)])
        self.assertEqual(self.all("SELECT source, week_pct, five_hour_pct, five_only FROM usage_readings"), [("log", 4, None, 1)])
        self.assertEqual(self.all("SELECT start, pct, units, limit_units FROM weekly"), [("2026-11-18T15:00:00Z", 99, 7, 8)])
        self.assertEqual(self.all("SELECT session_id, type, data FROM experiments"), [(A, "manager", '{"tool_use_id": "t"}')])
        date, data = self.all("SELECT date, data FROM credits")[0]
        data = json.loads(data)
        self.assertEqual((date, data["balance_usd"], data["promotional_usd"], data["credit_left_usd"], data["credit_expires"],
                          data["spent_30d_usd"], data["spent_by"]),
                         ("2026-11-29", 1000.5, 6.23, 6.23, "2026-12-05", 161.85, ["K one", "K two"]))
        self.assertEqual([(r["key"], r["console_usd"], r["log_usd"], r["gap"]) for r in data["reconciled"]],
                         [("K one", 144.22, 62.23, True), ("K two", 17.65, None, False)])
        self.assertEqual(self.all("SELECT session_id, project, units FROM spend_sessions"), [(A, "Alpha", 5)])
        self.assertEqual(self.all("SELECT day, key, data FROM daily_units"), [("2026-11-20", "k", '{"units": 1}')])
        self.assertEqual(self.all("SELECT job_id, session_id, state, respawn_flags FROM job_states"),
                         [("aaaaaaaa", A, "done", '["--name", "M: x"]')])
        self.assertEqual(self.all("SELECT job_id, session_id, state FROM job_timeline"), [("aaaaaaaa", A, "working")])
        self.assertEqual(self.all("SELECT area, event, job_id, detail FROM daemon_events ORDER BY ts"),
                         [("bg", "spawned", "aaaaaaaa", "(fleet)"), ("supervisor", "workers", None, "workers=3")])
        self.assertEqual(self.all("SELECT rule_set, key, action FROM retro_done"), [("Alpha", "k", "handed")])
        self.assertEqual(self.all("SELECT project, json_extract(data, '$.total_tokens') FROM usage_history ORDER BY key"),
                         [("Alpha", 5), (None, 5)])
        self.assertEqual(self.all("SELECT kind, project, session_id, data FROM live_events"),
                         [("wake_state", "Alpha", A, '{"extra": 1}')])
        for (table,) in self.all("SELECT name FROM sqlite_master WHERE type='table'"):
            self.assertNotIn(SECRET, repr(self.all(f"SELECT * FROM {table}")), table)

    def test_reimport_adds_nothing(self):  # Rule: a re-import adds nothing, also when every file is read again
        self.all_sources()
        self.run_import()
        tables = [name for (name,) in self.all("SELECT name FROM sqlite_master WHERE type='table'") if name != "files"]
        before = {name: self.all(f"SELECT * FROM {name}") for name in tables}
        self.assertEqual(self.run_import(), 0)
        self.conn.execute("UPDATE files SET pos=0, size=NULL, mtime=NULL, head=NULL")
        self.run_import()
        counts = {name: len(rows) for name, rows in before.items()}
        self.assertEqual({name: self.all(f"SELECT count(*) FROM {name}")[0][0] for name in tables}, counts)

    def test_missing_files(self):  # Edge: a fresh PC
        self.assertEqual(self.run_import(), 0)

    def test_deadline_stops_between_files(self):  # Rule: past the deadline nothing more is read, with no error
        self.all_sources()
        self.assertEqual(sources.import_all(self.conn, time.monotonic() - 1), (0, []))
        self.assertGreater(self.run_import(), 0)

    def test_failing_files_do_not_stop_the_rest(self):  # Rule: a failing file is rolled back, marked, reported
        self.all_sources()
        self.write("dev-kit/alpha-0123456789/sessions.json", "[broken")
        (self.root / "spend-kit" / "weekly.jsonl").unlink()
        (self.root / "spend-kit" / "weekly.jsonl").mkdir()  # cannot be opened, like a locked file
        self.run_import(errors=2)
        self.assertEqual(self.all("SELECT count(*) FROM experiments"), [(1,)])
        marked = {Path(path).name for path, in self.all("SELECT path FROM files WHERE error IS NOT NULL")}
        self.assertEqual(marked, {"sessions.json", "weekly.jsonl"})
        self.registry({"id": A, "name": "M: x"})
        self.run_import(errors=1)
        self.assertEqual(self.all("SELECT count(*) FROM registry"), [(1,)])

    def test_failure_in_the_middle_is_rolled_back(self):  # Rule: no half-imported file; the next import reads all of it
        self.lines("spend-kit/experiments.jsonl", {"time": "2026-11-20T10:00:00Z"}, {"time": "2026-11-20T10:00:01Z"})
        real, calls = sources.add, []

        def fail_second(*args, **cols):
            calls.append(1)
            if len(calls) == 2:
                raise OSError("disk")
            return real(*args, **cols)
        with mock.patch.object(sources, "add", fail_second):
            self.run_import(errors=1)
        self.assertEqual(self.all("SELECT count(*) FROM experiments"), [(0,)])
        self.run_import()
        self.assertEqual(self.all("SELECT count(*) FROM experiments"), [(2,)])

    def test_job_state_row_per_change(self):  # Rule: a row per change, not per write
        state = {"sessionId": A, "state": "working", "updatedAt": "2026-11-20T10:00:00.000Z"}
        for number, (name, minute) in enumerate((("working", 0), ("working", 1), ("idle", 2), ("working", 3))):
            path = self.write("jobs/aaaaaaaa/state.json",
                              json.dumps({**state, "state": name, "updatedAt": f"2026-11-20T10:0{minute}:00.000Z"}))
            os.utime(path, (1_790_000_000 + number, 1_790_000_000 + number))
            self.run_import()
        self.assertEqual([row[0] for row in self.all("SELECT state FROM job_states ORDER BY rowid")], ["working", "idle", "working"])


class ApiTests(SourcesFixture):
    def call(self, request, **given):
        return {"v": 1, "ts": "2026-11-21T14:03:05Z", "project": "Alpha", "key": "K", "model": "claude-opus-5-5", "batch": False,
                "input": 1000, "output": 100, "cache_write_5m": 0, "cache_write_1h": 0, "cache_read": 0, "cost_usd": None,
                "request_id": request, **given}

    def test_dedupe_and_price(self):  # Rule: the copied log counts once; a batch id may repeat; no price, no cost
        batch = self.call("custom-1", batch=True)
        self.lines("dev-kit/api-calls.jsonl", self.call("msg_1"), self.call("msg_2", model="unknown"), batch,
                   {**batch, "ts": "2026-11-21T14:03:08Z", "output": 50})
        self.lines("spend-kit/api-calls.jsonl", self.call("msg_1"), batch, self.call("msg_3", cost_usd=9))
        self.run_import()
        prices = usage.load_prices()
        rate = prices["models"]["claude-opus-5-5"]
        usd = (1000 * rate["input"] + 100 * rate["output"]) / 1e6
        self.assertEqual(self.all("SELECT request_id, cost_usd FROM api_calls WHERE batch=0 ORDER BY request_id"),
                         [("msg_1", round(usd, 6)), ("msg_2", None), ("msg_3", 9)])
        self.assertEqual(self.all("SELECT count(*) FROM api_calls WHERE batch=1"), [(2,)])
        self.assertEqual(self.all("SELECT cost_usd FROM api_calls WHERE batch=1 AND output=100"),
                         [(round(usd * prices["batch"], 6),)])
        self.conn.execute("UPDATE api_calls SET cost_usd=5 WHERE request_id='msg_1'")
        self.run_import()
        self.assertEqual(self.all("SELECT cost_usd FROM api_calls WHERE request_id='msg_1'"), [(5,)])

    def test_cost_matches_api_client(self):  # Rule: one price rule, the long-prompt prices included
        import api_client
        prices = usage.load_prices()
        for model in prices["models"]:
            for tokens in (1000, 500_000):
                line = self.call("x", model=model, input=tokens, cache_write_1h=3, cache_write_5m=5, cache_read=7)
                self.assertEqual(usage.cost_usd(line, prices), api_client.cost_usd(line, prices))

    def test_unit_weights_match_spend_kit(self):  # Rule: the units are spend-kit's
        spend_names = {"cache_write_5m": "cache_5m", "cache_write_1h": "cache_1h"}
        self.assertEqual({spend_names.get(key, key): value for key, value in usage.UNIT_WEIGHTS.items()}, spend.WEIGHTS)
        self.assertEqual(usage.MODEL_WEIGHTS, spend.MODEL_WEIGHTS)
        self.run_import()
        self.assertEqual(self.all("SELECT weight FROM model_weights WHERE kind='units' AND model_match IN ('opus', '')"
                                  " ORDER BY weight"), [(1,), (1.5,)])


class LiveTests(SourcesFixture):
    def test_kinds_with_a_table(self):  # Flow: live lines reach their tables; a refused line stays a live event
        self.registry({"id": A, "name": "M: x"})
        at = {"ts": "2026-11-20T10:00:00.500Z", "session": A}
        problem = {**at, "kind": "problem", "source": "lead", "problem_kind": "task_redone", "key": "k1", "place_kind": "file",
                   "place": "a.py", "cost_units": 5, "reason": "r", "agent": "ag", "task": "plans/x.md"}
        self.lines(self.records / db.LIVE_NAME,
                   {**at, "kind": "usage_reading", "week_pct": 5, "week_resets": 1795618800, "five_hour_pct": 1},
                   {**at, "kind": "outcome", "name": "M: x", "outcome": "redone", "task_id": "plans/x.md", "reason": "r"},
                   {**at, "kind": "outcome", "outcome": "unknown word"},
                   problem, {**problem, "place": "b.py"}, {**at, "kind": "problem", "key": "no-kind"},
                   {**at, "kind": "problem_update", "key": "k1", "cause": "c", "status": "fixed"},
                   {**at, "kind": "other", "data": {"a": 1}}, "broken")
        self.run_import(errors=1)  # the line with no problem kind is an import problem line
        self.assertEqual(self.all("SELECT count(*), min(project) FROM live_events"), [(8, "Alpha")])
        self.assertEqual(self.all("SELECT source, week_pct FROM usage_readings"), [("live", 5)])
        self.assertEqual(self.all("SELECT project, session_id, name, outcome, task_id FROM task_outcomes"),
                         [("Alpha", A, "M: x", "redone", "plans/x.md")])
        self.assertEqual(self.all("SELECT key, kind, project, agent_id, place, reason, cause, fix, status FROM problems"),
                         [("k1", "task_redone", "Alpha", "ag", "a.py", "r", "c", None, "fixed")])

    # protects: Bug
    def test_the_kinds_the_retros_message_finds_write_reach_the_problems_table(self):
        # 2026-12-18: the store refused both words, so every find of `rules-kit message-finds` was lost.
        kinds = ("owner_correction", "needless_message")
        self.lines(self.records / db.LIVE_NAME, *(
            {"ts": "2026-11-20T10:00:00.500Z", "session": A, "kind": "problem", "source": "retro", "problem_kind": kind,
             "key": kind} for kind in kinds))
        self.run_import()
        self.assertEqual(self.all("SELECT kind FROM problems ORDER BY kind DESC"), [(kind,) for kind in kinds])

    def test_estimates_reach_their_table_and_the_view_flags_a_2x_miss(self):
        # Rule: owner, 2026-12-13 (docs/features/task-time-left.md, "Estimates"): each estimate is kept beside the real active
        # time, and a miss of about 2 times or more is found.
        import records as records_cli
        self.registry({"id": A, "name": "M: x"})
        at = {"session": A, "kind": "estimate", "name": "M: x"}
        self.lines(self.records / db.LIVE_NAME,
                   {**at, "ts": "2026-11-20T10:00:00.000Z", "source": "lead", "minutes": 20},
                   {**at, "ts": "2026-11-20T10:30:00.500Z", "source": "manager", "minutes": 60, "reason": "усі тести"},
                   {**at, "ts": "2026-11-20T10:31:00.000Z", "source": "someone", "minutes": 5})
        self.run_import()
        self.assertEqual(self.all("SELECT project, source, minutes, reason FROM task_estimates ORDER BY ts"),
                         [("Alpha", "lead", 20, None), ("Alpha", "manager", 60, "усі тести")])
        # The turn at 10:30:00Z ends before the report at 10:30:00.500Z, though it sorts after it as text.
        turns = (("2026-11-20T10:20:00Z", 15), ("2026-11-20T10:30:00Z", 1), ("2026-11-20T11:40:00Z", 45))
        for number, (ts, minutes) in enumerate(turns):
            self.conn.execute("INSERT INTO system_records(file_id, uuid, session_id, kind, ts, duration_ms) VALUES(1,?,?,?,?,?)",
                              (f"u{number}", A, "turn_duration", ts, minutes * 60000))
        records_cli.make_views(self.conn)
        self.assertEqual(self.all("SELECT source, minutes, real_min, miss_2x, closed FROM estimate_misses ORDER BY ts"),
                         [("lead", 20, 61, 1, 0), ("manager", 60, 45, 0, 0)])

    # protects: Rule
    def test_active_time_counts_own_runs_once_and_an_estimate_counts_only_what_is_after_it(self):
        # docs/features/task-time-left.md, "Every clock counts the Manager's own work only": its background run or helper
        # is work, and time covered twice is counted once.
        import records as records_cli

        def day(clock):
            return f"2026-11-20T{clock}:00Z"
        for number, (end, minutes) in enumerate((("10:30", 30), ("10:31", 31))):  # the second turn row covers the first
            self.conn.execute("INSERT INTO system_records(file_id, uuid, session_id, kind, ts, duration_ms) VALUES(1,?,?,?,?,?)",
                              (f"u{number}", A, "turn_duration", day(end), minutes * 60000))
        calls = (("in-turn", "Agent", "Explore", "10:05", None, None, 10 * 60000, ""),
                 ("outside", "Bash", "python", "10:25", 1, "10:41", None, ""),  # 10 minutes past the turn
                 ("async", "Agent", "coder", "11:00", None, None, None, ""),  # its end: the helper's last message, 11:05
                 ("unfinished", "Agent", "coder", "12:00", 1, None, None, ""),
                 ("no-end", "Bash", "npm", "12:00", 1, None, None, ""),
                 ("timer", "Bash", "sleep", "12:00", 1, "12:30", None, ""),
                 ("inner", "Bash", "python", "13:00", 1, "13:30", None, "ag1"))
        for call, tool, target, start, background, end, total_ms, agent in calls:
            self.conn.execute("INSERT INTO tool_calls(file_id, call_id, session_id, tool, target, ts, background, end_ts, total_ms,"
                              " agent_id) VALUES(1,?,?,?,?,?,?,?,?,?)",
                              (call, A, tool, target, day(start), background, end and day(end), total_ms, agent))
        self.conn.executemany("INSERT INTO helpers(agent_id, session_id, call_id, last_ts, finished) VALUES(?,?,?,?,?)",
                              [("ag1", A, "async", day("11:05"), 1), ("ag2", A, "unfinished", day("12:20"), None)])
        self.conn.executemany("INSERT INTO task_estimates(ts, session_id, source, minutes) VALUES(?,?,?,?)",
                              [(day("09:00"), A, "lead", 40), (day("10:21"), A, "manager", 10), (day("11:05"), A, "manager", 5)])
        records_cli.make_views(self.conn)
        self.assertEqual(self.all("SELECT substr(ts, 12, 5), substr(end_ts, 12, 5), ROUND(minutes, 1) FROM active_spans ORDER BY ts"),
                         [("10:00", "10:41", 41), ("11:00", "11:05", 5)])
        # The report at 10:21 falls inside a span, so it counts from 10:21 on; nothing follows the one at 11:05.
        self.assertEqual(self.all("SELECT real_min, miss_2x FROM estimate_misses ORDER BY ts"), [(46, 0), (25, 1), (None, None)])

    # protects: Bug
    def test_a_continued_helper_counts_only_its_active_stretches(self):
        # A helper counted from its launch to its last message, so one continued hours later added the idle hours between
        # (one Manager got 14 hours); and one with a finish notice lost the work done after it was continued.
        import records as records_cli

        def day(clock):
            return f"2026-11-20T{clock}:00.000Z"
        # ag1 has no notice, ag2 has one; both work 10 minutes, are continued hours later and work 5 more. ag3 waits 30 minutes
        # for its own background run (work), then is woken by a notice 5 hours later (idle).
        runs = (("ag1", None, ("01:00", "01:10"), (("06:00", "coordinator", "06:05"),)),
                ("ag2", "02:10", ("02:00", "02:10"), (("08:00", "coordinator", "08:05"),)),
                ("ag3", None, ("10:00", "10:05"), (("10:35", "task-notification", "10:40"), ("15:40", "task-notification", "15:45"))))
        for agent, notice, (start, first_end), wakes in runs:
            self.conn.execute("INSERT INTO tool_calls(file_id, call_id, session_id, tool, target, ts, end_ts) VALUES(1,?,?,?,?,?,?)",
                              (f"c-{agent}", A, "Agent", "coder", day(start), notice and day(notice)))
            self.conn.execute("INSERT INTO helpers(agent_id, session_id, call_id, last_ts, finished) VALUES(?,?,?,?,1)",
                              (agent, A, f"c-{agent}", day(wakes[-1][2])))
            for clock in (start, first_end, *(end for _, _, end in wakes)):
                self.conn.execute("INSERT INTO messages(file_id, message_id, session_id, agent_id, ts, last_ts) VALUES(1,?,?,?,?,?)",
                                  (f"{agent}-{clock}", A, agent, day(clock), day(clock)))
            for clock, origin, _ in wakes:
                self.conn.execute("INSERT INTO turns(file_id, uuid, session_id, agent_id, ts, origin, is_result) VALUES(1,?,?,?,?,?,0)",
                                  (f"{agent}-{clock}", A, agent, day(clock), origin))
        records_cli.make_views(self.conn)
        self.assertEqual(self.all("SELECT substr(ts, 12, 5), substr(end_ts, 12, 5) FROM active_spans ORDER BY ts"),
                         [("01:00", "01:10"), ("02:00", "02:10"), ("06:00", "06:05"), ("08:00", "08:05"), ("10:00", "10:40"),
                          ("15:40", "15:45")])

    def test_a_problem_of_an_unlisted_kind_is_no_row_and_one_import_line(self):  # Rule: the kinds are a fixed list
        at = {"ts": "2026-11-20T10:00:00.500Z", "kind": "problem", "source": "lead", "key": "k9"}
        self.lines(self.records / db.LIVE_NAME, {**at, "problem_kind": "made_up"},
                   {**at, "problem_kind": "task_redone", "key": "k10", "task": "Fix the long thing please"},
                   {**at, "problem_kind": "task_redone", "key": "k11", "task": "BACKLOG-7"})
        count, found = sources.import_all(self.conn)
        self.assertEqual(len(found), 1, found)
        self.assertIn("made_up", found[0])
        self.assertEqual(self.all("SELECT key, task FROM problems ORDER BY key"), [("k10", None), ("k11", "BACKLOG-7")])
        self.assertEqual(self.all("SELECT count(*) FROM live_events"), [(3,)])
        self.assertEqual(sources.import_all(self.conn)[1], [])  # the line is read once


class RegistryTaskTests(SourcesFixture):
    def test_a_task_is_kept_only_as_a_plan_path_and_never_in_data(self):  # Rule: no task words in the store
        self.registry({"id": A, "name": "M: a", "task": f"Fix the {SECRET} thing"},
                      {"id": B, "name": "M: b", "task": "plans/b.md (section 3)", "task_id": "plans/b.md"},
                      {"id": C, "name": "M: c", "task": "docs\\c.md"})
        self.run_import()
        self.assertEqual(self.all("SELECT session_id, task, task_id, data FROM registry ORDER BY session_id"),
                         [(A, None, None, None), (B, "plans/b.md", "plans/b.md", None), (C, "docs\\c.md", None, None)])
        for column in self.conn.execute("SELECT * FROM registry"):
            self.assertNotIn(SECRET, " ".join(str(value) for value in tuple(column)))


class UsageTests(SourcesFixture):
    WEEK = 1_795_618_800

    def message(self, stamp, usd, model="claude-opus-5-5", dup=0):
        """A message of `usd` list price (opus output tokens)."""
        rate = usage.load_prices()["models"]["claude-opus-5-5"]["output"]
        number = self.conn.execute("SELECT count(*) FROM messages").fetchone()[0]
        self.conn.execute("INSERT INTO messages(file_id, message_id, session_id, ts, model, output, dup) VALUES(1,?,?,?,?,?,?)",
                          (f"m{number}", A, stamp, model, round(usd / rate * 1e6), dup))

    def readings(self, *rows):
        self.lines("spend-kit/usage-log.jsonl", *({"ts": f"2026-11-20T{clock}Z", "week_pct": pct, "week_resets": resets,
                                                  "five_hour_pct": 1} for clock, pct, resets in rows), mode="a")

    def test_marks_only_the_unexplained_rise(self):  # Rule: gained points against local use, over a run inside 2 hours
        self.readings(("01:00:00", 10, self.WEEK), ("01:30:00", 11, self.WEEK), ("01:50:00", 12, self.WEEK),
                      ("12:00:00", 13, self.WEEK), ("12:20:00", 14, self.WEEK), ("12:40:00", 16, self.WEEK),
                      ("13:00:00", 2, self.WEEK + 604_800))
        for clock, usd in (("01:20:00", 11), ("01:40:00", 11), ("05:00:00", 11),("12:30:00", 5)):
            self.message(f"2026-11-20T{clock}.000Z", usd)
        self.message("2026-11-20T12:31:00.000Z", 500, dup=1)
        self.message("2026-11-20T12:31:00.000Z", 500, model="<synthetic>")
        self.run_import()
        rows = self.all("SELECT substr(ts, 12, 5), local_usd, unexplained FROM usage_readings ORDER BY ts")
        self.assertEqual(rows, [("01:00", None, None), ("01:30", 11, 0), ("01:50", 11, 0), ("12:00", 11, 0),("12:20", 0, 1),
                                ("12:40", 5, 1), ("13:00", None, None)])
        self.assertEqual(self.all("SELECT kind, key, detail FROM problems"),
                         [("unexplained_limit_rise", "unexplained_limit_rise:2026-11-20T12:20:00Z",
                           "points=3 local_usd=5.00 until=2026-11-20T12:40:00Z")])
        self.assertEqual(self.run_import(), 0)

    def test_old_figures_stay(self):  # Rule: a figure older than 2 hours is not computed again
        self.readings(("01:00:00", 10, self.WEEK), ("01:30:00", 11, self.WEEK))
        self.run_import()
        self.message("2026-11-20T01:20:00.000Z", 20)
        self.run_import()
        self.assertEqual(self.all("SELECT local_usd FROM usage_readings WHERE week_pct=11"), [(0,)])

    def test_a_second_pass_writes_no_reading_that_has_its_figures(self):  # Rule: not one UPDATE per stored reading
        self.readings(*((f"{hour:02d}:00:00", 10 + hour, self.WEEK) for hour in range(1, 9)))
        self.run_import()
        self.assertEqual(self.all("SELECT count(*) FROM usage_readings WHERE local_tokens IS NOT NULL"), [(7,)])
        updates = []
        self.conn.set_trace_callback(lambda text: updates.append(text) if text.startswith("UPDATE usage_readings") else None)
        self.assertEqual(usage.fill_usage(self.conn), 0)
        self.assertEqual(updates, [])
        self.message("2026-11-20T01:30:00.000Z", 20)
        self.conn.execute("UPDATE usage_readings SET local_tokens=NULL WHERE substr(ts, 12, 2)='02'")  # one figure gone
        updates.clear()
        usage.fill_usage(self.conn)
        self.assertEqual(len(updates), 1)  # only the reading that lost its figure

    def test_stale_lower_reading_adds_no_points(self):  # Edge: an idle parallel session reports an older per cent
        self.readings(("01:00:00", 10, self.WEEK), ("01:10:00", 5, self.WEEK), ("01:20:00", 10, self.WEEK),
                      ("01:25:00", 90, self.WEEK - 604_800))
        self.run_import()
        self.assertEqual(self.all("SELECT count(*) FROM usage_readings WHERE unexplained=1"), [(0,)])


class QualityTests(SourcesFixture):
    # protects: Flow - the owner's correcting messages of a scored talk reach the store under the full session id
    def test_scored_talks_give_owner_levels_of_known_sessions_only(self):
        twin = A[:8] + "-9999-2222-3333-444444444444"
        for session in (A, B, twin):
            self.conn.execute("INSERT INTO sessions(session_id, project) VALUES(?, 'Alpha')", (session,))
        self.conn.commit()
        talk = {"run": "2026-11-20T10:00:00+00:00", "kind": "lead", "messages": 9,
                "levels": {"high": 1, "medium": 2, "low": 3, "hint": 0, "none": 3}}
        self.lines("rules-kit/alpha-0123456789/talk-scores.jsonl", {**talk, "session": B[:8]}, {**talk, "session": C[:8]},
                   {**talk, "session": A[:8]}, {**talk, "session": B[:8], "messages": 0, "run": "2026-11-21T10:00:00+00:00"})
        self.run_import()
        self.run_import()
        self.assertEqual(self.all("SELECT kind, project, session_id, bad, total, place FROM quality_signals"),
                         [("owner_level", "Alpha", B, 3, 9, "lead")])  # C is unknown, A fits two sessions

    # protects: Flow - the retro's daily read leaves no transcript, so its tokens would be missing from every spend figure
    def test_a_model_call_line_counts_in_the_spend_of_its_project_once(self):
        line = {"ts": "2026-12-20T10:00:00.500Z", "session": "call-1", "kind": "model_call", "source": "rules-kit", "project": "Alpha",
                "name": "Retro: Alpha (daily read)", "model": "claude-haiku-5-5", "input": 300, "output": 60, "cache_read": 0,
                "cache_write_5m": 0, "cache_write_1h": 0}
        self.lines(self.records / db.LIVE_NAME, line)
        self.run_import()
        self.run_import()
        self.assertEqual(self.all("SELECT s.name, m.project, m.input, m.output FROM messages m JOIN sessions s"
                                  " ON s.session_id = m.session_id WHERE m.session_id = 'call-1'"),
                         [("Retro: Alpha (daily read)", "Alpha", 300, 60)])

    # protects: Flow - a bug the retro found after acceptance reaches the store once
    def test_a_live_quality_line_is_one_row(self):
        line = {"ts": "2026-11-20T10:00:00.500Z", "session": A, "kind": "quality", "signal": "bug_after_accept", "key": "k",
                "project": "Alpha", "bad": 1, "total": 1, "place": "a.py", "detail": {"fix": "abc"}}
        self.lines(self.records / db.LIVE_NAME, line, line)
        self.run_import()
        self.assertEqual(self.all("SELECT key, kind, session_id, bad, total, place FROM quality_signals"),
                         [("k", "bug_after_accept", A, 1, 1, "a.py")])


if __name__ == "__main__":
    unittest.main()
