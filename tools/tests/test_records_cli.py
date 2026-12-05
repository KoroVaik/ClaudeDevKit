"""The command of the store of records (`dev-kit-records`): sql, schema, import, the live-record commands and backup, the ready
views and the acceptance criteria of docs/features/ask-one-store-of-records.md that a fixture can check. Synthetic sources in
temp folders (env RECORDS_CLAUDE_DIR, RECORDS_DIR, RECORDS_TOKENTRACKER_DIR); nothing under the real ~/.claude."""
import contextlib
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
PLUGINS = TESTS.parent.parent / "plugins"
sys.path.insert(0, str(PLUGINS / "dev-kit" / "scripts" / "records"))
sys.path.insert(0, str(TESTS))
import db  # noqa: E402
import records  # noqa: E402
import usage  # noqa: E402
from test_records_transcripts import assistant, lines, result, tool_use, user  # noqa: E402

LEAD = "11111111-1111-1111-1111-111111111111"
BETA_SESSION = "22222222-2222-2222-2222-222222222222"
LEAD_FOLDER = "C--Users-korov-MyRepositories-ClaudeDevKit"
BETA_FOLDER = "C--Users-korov-MyRepositories-Beta"
LEAD_CWD = "C:\\Users\\korov\\MyRepositories\\ClaudeDevKit"
BETA_CWD = "C:\\Users\\korov\\MyRepositories\\Beta"
SECRET = "SECRETMARK"
NOON = dt.datetime.now(dt.timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0) - dt.timedelta(days=1)
YESTERDAY = NOON.strftime("%Y-%m-%d")
MESSAGE_UNITS = 90.5  # one default message of the transcript builders on a Sonnet model: 3 + 5 + 10 + 12.5 + 60


def at(seconds):
    """UTC text of a time `seconds` after yesterday noon."""
    return (NOON + dt.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def local(seconds):
    """The watchdog's log time (local, no zone) of the same moment."""
    return (NOON + dt.timedelta(seconds=seconds)).astimezone().replace(tzinfo=None).isoformat(timespec="seconds")


class CliCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        self.tmp = Path(folder)
        self.root, self.store = self.tmp / "claude", self.tmp / "records"
        patch = mock.patch.dict(os.environ, {"RECORDS_CLAUDE_DIR": str(self.root), "RECORDS_DIR": str(self.store),
                                             "RECORDS_TOKENTRACKER_DIR": str(self.tmp / "tracker")})
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, path, text):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def ask(self, *argv):
        """(exit code, stdout, stderr) of one command."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = records.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def rows(self, sql, *args):
        with contextlib.closing(db.connect_read()) as conn:
            return [tuple(row) for row in conn.execute(sql, args)]

    def import_now(self):
        self.assertEqual(records.run_import(), [])

    def experiment(self):
        self.write("spend-kit/experiments.jsonl", json.dumps({"time": "2026-11-20T10:00:00Z", "session": LEAD, "type": "manager"}) + "\n")


class OlderStoreTestCase(CliCase):
    # protects: Edge
    def test_a_store_made_by_an_older_schema_gains_the_new_columns_and_keeps_its_rows(self):
        with contextlib.closing(db.connect()) as conn:
            conn.execute("DROP TABLE retro_done")
            conn.execute("CREATE TABLE retro_done (date TEXT, key TEXT)")
            conn.execute("INSERT INTO retro_done VALUES('2026-11-29', 'old')")
            conn.commit()
        with contextlib.closing(db.connect()) as conn:
            row = conn.execute("SELECT * FROM retro_done").fetchone()
        self.assertEqual((row["key"], row["action"], row["pos"]), ("old", None, None))


class FixtureCase(CliCase):
    """A day of a Lead (woken once), its two helpers, and a second project."""

    def build(self):
        self.write("dev-kit/claudedevkit-0123456789/sessions.json", json.dumps([{
            "id": LEAD, "name": "L: ClaudeDevKit", "worktree": "C:/r/ClaudeDevKit/.claude/worktrees/x", "task": "plans/x.md",
            "task_id": "plans/x.md", "status": "active", "started": at(-3600).replace("Z", "+00:00")}]))
        peer = ('Another Claude session sent a message:\n<cross-session-message from="uds:x" from-name="wake-1" '
                f'from-mode="bypass">\nГОТОВО - {SECRET}\n</cross-session-message>')
        launch = tool_use("toolu_1", "Agent", subagent_type="dev-kit:coder", description=SECRET, model="sonnet")

        def mine(mid, seconds, **fields):
            return assistant(LEAD, mid, at(seconds), cwd=LEAD_CWD, **fields)
        main = [{"type": "custom-title", "customTitle": "L: ClaudeDevKit", "sessionId": LEAD},
                user(LEAD, at(0), f"hello {SECRET}", cwd=LEAD_CWD, origin={"kind": "human"}),
                mine("m0", 10),
                user(LEAD, at(3609), peer, cwd=LEAD_CWD, isMeta=True, origin={"kind": "peer"}),
                mine("w1", 3610, blocks=[{"type": "text", "text": SECRET}, launch,
                                         tool_use("c2", "Bash", command=f"git status {SECRET}")]),
                result(LEAD, at(3611), "c2", f"output {SECRET}", cwd=LEAD_CWD),
                mine("w2", 3620),
                user(LEAD, at(3900), "next", cwd=LEAD_CWD, origin={"kind": "human"}),
                mine("w3", 3910)]
        self.write(f"projects/{LEAD_FOLDER}/{LEAD}.jsonl", lines(*main))
        for agent, kind, seconds in (("a1", "dev-kit:coder", 3615), ("a2", "dev-kit:reviewer", 3616)):
            self.write(f"projects/{LEAD_FOLDER}/{LEAD}/subagents/agent-{agent}.jsonl", lines(
                assistant(LEAD, f"h-{agent}", at(seconds), cwd=LEAD_CWD, agentId=agent, isSidechain=True, attributionAgent=kind)))
            self.write(f"projects/{LEAD_FOLDER}/{LEAD}/subagents/agent-{agent}.meta.json", json.dumps({
                "agentType": kind, "toolUseId": "toolu_1" if agent == "a1" else "toolu_2", "spawnDepth": 1, "model": "sonnet",
                "finished": True}))
        self.write(f"projects/{BETA_FOLDER}/{BETA_SESSION}.jsonl", lines(
            assistant(BETA_SESSION, "b1", at(100), cwd=BETA_CWD),
            assistant(BETA_SESSION, "bh", at(110), cwd=BETA_CWD, agentId="b9", isSidechain=True, attributionAgent="dev-kit:coder")))
        log = self.root / "pc-kit" / "logs" / "servers.log"
        self.write(log.relative_to(self.root), "\n".join([
            f"{local(3600)} WAKE L: ClaudeDevKit 1201130000-abcd cause=event kinds=stale",
            f"{local(3604)} WAKE-SENT L: ClaudeDevKit 1201130000-abcd (try 1, mode bypassPermissions)",
            f"{local(3608)} WAKE-TAKEN L: ClaudeDevKit 1201130000-abcd (4 s)",
            f"{local(7000)} WAKE-FAILED L: ClaudeDevKit 1201140000-beef no agent named {SECRET}", ""]))
        self.import_now()

    def cost(self, count=1):
        return round(MESSAGE_UNITS * count, 6)


class SqlTests(CliCase):
    def test_sql_imports_first_and_then_answers(self):  # Flow: one command fills the store and answers
        self.experiment()
        code, out, _ = self.ask("sql", "SELECT type, session_id FROM experiments")
        self.assertEqual((code, out.splitlines()), (0, ["type\tsession_id", f"manager\t{LEAD}"]))
        code, out, _ = self.ask("sql", "SELECT 1 AS one WHERE 0", "--no-import")
        self.assertEqual((code, out.strip()), (0, "one\n(no rows)"))

    def test_sql_refuses_everything_but_a_read(self):  # Rule: a session asking cannot change the store
        self.experiment()
        self.import_now()
        other = self.tmp / "other.sqlite"
        for query in ("INSERT INTO problems(key, kind) VALUES('k', 'gap')", "DROP TABLE problems", "DELETE FROM problems",
                      "UPDATE problems SET status='x'", f"ATTACH '{other.as_posix()}' AS other", "PRAGMA user_version=7",
                      "CREATE TABLE t(a)", "CREATE VIEW v AS SELECT 1", "DROP VIEW message_cost"):
            code, out, err = self.ask("sql", query, "--no-import")
            self.assertEqual((code, out), (2, ""), query)
            self.assertIn("dev-kit-records:", err, query)
        self.assertFalse(other.exists())
        self.assertEqual(self.rows("SELECT count(*) FROM problems"), [(0,)])
        self.assertEqual(self.ask("sql", "SELECT count(*) AS n FROM message_cost", "--no-import")[:2], (0, "n\n0\n"))

    def test_an_import_failure_is_shown_and_the_answer_still_comes(self):  # Rule: a broken source never stops an answer
        self.experiment()
        self.write("dev-kit/alpha-0123456789/sessions.json", "[broken")
        code, out, _ = self.ask("sql", "SELECT count(*) AS n FROM experiments")
        self.assertEqual(code, 0)
        self.assertIn("import problem:", out)
        self.assertIn("sessions.json", out)
        self.assertTrue(out.endswith("n\n1\n"), out)
        self.assertEqual(self.ask("sql", "SELECT item FROM import_state WHERE item = 'file_error'", "--no-import")[1],
                         "item\nfile_error\n")

    def test_a_lock_held_by_a_live_process_gives_a_note_and_an_answer(self):  # Edge: the watchdog is importing
        self.experiment()
        self.import_now()
        lock = self.store / "import.lock"
        lock.write_text(str(os.getpid()), encoding="ascii")
        code, out, _ = self.ask("sql", "SELECT count(*) AS n FROM experiments", "--wait", "0.3")
        self.assertEqual(code, 0)
        self.assertIn("another import is running", out)
        self.assertTrue(out.endswith("n\n1\n"), out)
        self.assertTrue(lock.exists())  # the live holder's lock is left alone

    def test_a_lock_of_a_dead_process_is_taken_over(self):  # Edge: the watchdog killed an import that ran too long
        self.experiment()
        dead = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True,
                              check=True).stdout.strip()
        self.store.mkdir(parents=True)
        (self.store / "import.lock").write_text(dead, encoding="ascii")
        code, out, _ = self.ask("sql", "SELECT count(*) AS n FROM experiments", "--wait", "0.3")
        self.assertEqual((code, out), (0, "n\n1\n"))
        self.assertFalse((self.store / "import.lock").exists())


    def test_an_empty_lock_older_than_five_seconds_is_taken_over(self):  # Edge: its maker died before writing its pid
        self.experiment()
        self.store.mkdir(parents=True)
        lock = self.store / "import.lock"
        lock.write_text("", encoding="ascii")
        old = time.time() - 10
        os.utime(lock, (old, old))
        code, out, _ = self.ask("sql", "SELECT count(*) AS n FROM experiments", "--wait", "0.3")
        self.assertEqual((code, out), (0, "n\n1\n"))
        self.assertFalse(lock.exists())
        self.assertEqual([p.name for p in self.store.glob("import.lock*")], [])  # no renamed leftover either
        lock.write_text("", encoding="ascii")  # a lock made just now is its maker's moment, not stale
        code, out, _ = self.ask("sql", "SELECT count(*) AS n FROM experiments", "--wait", "0.3")
        self.assertIn("another import is running", out)
        self.assertTrue(lock.exists())

    def test_a_lock_taken_over_by_another_importer_is_not_removed_by_the_first_one(self):  # Edge: a slow importer ends late
        lock = self.store / "import.lock"
        with db.import_lock(1) as held:
            self.assertTrue(held)
            self.assertEqual(lock.read_text(encoding="ascii"), str(os.getpid()))
            lock.write_text("999999999", encoding="ascii")  # another importer took over and wrote its own pid
        self.assertEqual(lock.read_text(encoding="ascii"), "999999999")
        lock.unlink()
        with db.import_lock(1):
            pass
        self.assertFalse(lock.exists())  # its own lock is removed


class LiveLineTests(CliCase):
    def test_outcome_problem_and_event_lines_land_in_their_tables(self):  # Flow: the commands other scripts call
        self.assertEqual(self.ask("outcome", "--session", "s9", "--outcome", "redone", "--project", "ClaudeDevKit", "--name",
                                  "M: x", "--task-id", "plans/x.md", "--reason", "wrong file")[0], 0)
        self.assertEqual(self.ask("outcome", "--session", "s8", "--outcome", "accepted", "--project", "ClaudeDevKit")[0], 0)
        for key, place in (("k1", "Bash"), ("k2", "Bash"), ("k3", "Edit")):
            self.ask("problem", "--kind", "gap", "--key", key, "--place-kind", "tool", "--place", place, "--cost-units", "5",
                     "--session", "s9", "--project", "ClaudeDevKit")
        self.ask("problem-update", "--key", "k1", "--cause", "no-store", "--fix", "added", "--status", "known")
        self.ask("event", "--kind", "wake_state", "--session", "s9", "--data", '{"changes": {"a": 1}}')
        self.assertEqual(self.ask("event", "--kind", "x", "--data", "[1]")[0], 2)
        self.import_now()
        self.assertEqual(self.rows("SELECT session_id, outcome, task_id, reason FROM task_outcomes ORDER BY id"),
                         [("s9", "redone", "plans/x.md", "wrong file"), ("s8", "accepted", None, None)])
        self.assertEqual(self.rows("SELECT key, kind, project, place_kind, place, cost_units, cause, fix, status FROM problems"
                                   " ORDER BY id"),
                         [("task_redone:s9", "task_redone", "ClaudeDevKit", None, None, None, None, None, "new"),
                          ("k1", "gap", "ClaudeDevKit", "tool", "Bash", 5, "no-store", "added", "known"),
                          ("k2", "gap", "ClaudeDevKit", "tool", "Bash", 5, None, None, "new"),
                          ("k3", "gap", "ClaudeDevKit", "tool", "Edit", 5, None, None, "new")])
        self.assertEqual(self.rows("SELECT kind, count(*) FROM live_events GROUP BY kind ORDER BY kind"),
                         [("outcome", 2), ("problem", 4), ("problem_update", 1), ("wake_state", 1)])

    def test_repeats_are_counted_by_kind_and_place_in_one_query(self):  # Rule: one accident is not a pattern
        for key, place in (("k1", "Bash"), ("k2", "Bash"), ("k3", "Edit")):
            self.ask("problem", "--kind", "gap", "--key", key, "--place-kind", "tool", "--place", place, "--cost-units", "5")
        self.ask("problem", "--kind", "long_wait", "--key", "w1", "--place-kind", "tool", "--place", "Bash")
        self.import_now()
        self.assertEqual(self.rows("SELECT kind, place, n, cost_units FROM problem_repeats"), [("gap", "Bash", 2, 10)])
        self.assertEqual(self.rows("SELECT count(*) FROM problems_open"), [(4,)])


class BackupTests(CliCase):
    def test_a_backup_keeps_the_last_four(self):  # Rule: a copy once a week, the last 4 kept
        with contextlib.closing(db.connect()) as conn:
            conn.execute("INSERT INTO experiments(ts, type) VALUES('2026-01-01T00:00:00Z', 'manager')")
            conn.commit()
        for day in range(1, 7):
            with mock.patch.object(db, "now", return_value=f"2026-01-0{day}T00:00:00.000Z"):
                records.backup()
        self.assertEqual([path.name for path in records.backups()], [f"records-2026-01-0{day}.sqlite" for day in (3, 4, 5, 6)])
        with contextlib.closing(db.sqlite3.connect(records.backups()[-1])) as copy:
            self.assertEqual(copy.execute("SELECT count(*) FROM experiments").fetchone(), (1,))

    def test_the_import_makes_a_copy_once_a_week(self):  # Rule: not at every import
        self.experiment()
        self.import_now()
        self.assertEqual(len(records.backups()), 1)
        self.import_now()
        self.assertEqual(len(records.backups()), 1)
        old = records.backups()[0]
        week_ago = old.stat().st_mtime - 8 * 86400
        os.utime(old, (week_ago, week_ago))
        records.backup_if_due()
        self.assertEqual(len(records.backups()), 1)  # the same day: the copy is replaced, not added
        self.assertLess(time.time() - records.backups()[0].stat().st_mtime, 60)


class SchemaTests(FixtureCase):
    def test_schema_prints_every_view_with_its_example_and_columns(self):  # Flow: how a session finds out what to ask
        self.build()
        code, out, _ = self.ask("schema")
        self.assertEqual(code, 0)
        docs = records.view_docs()
        self.assertGreaterEqual(len(docs), 20)
        for name, what, example in docs:
            self.assertIn(f"-- VIEW {name}: {what}", out)
            self.assertIsNotNone(example, name)
            self.assertIn(f"-- example: {example}", out)
            self.assertRegex(out, rf"CREATE VIEW {name} AS")
        self.assertEqual(out.count("-- columns:"), len(docs))
        self.assertIn("CREATE TABLE IF NOT EXISTS problems", out)
        with contextlib.closing(db.connect_read()) as conn:
            stored = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='view'")}
        self.assertEqual(stored, {name for name, _, _ in docs})  # no view without its documentation

    def test_schema_with_names_prints_only_those(self):  # Rule
        code, out, _ = self.ask("schema", "wakes", "problems")
        self.assertEqual(code, 0)
        self.assertIn("CREATE VIEW wakes AS", out)
        self.assertIn("-- columns: ts, source, wake_id", out)
        self.assertIn("CREATE TABLE IF NOT EXISTS problems", out)
        self.assertNotIn("CREATE VIEW moves", out)
        code, out, err = self.ask("schema", "nope")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("nope", err)

    def test_every_example_runs_on_an_empty_and_on_a_filled_store(self):  # Rule: an example that fails is a lie in the docs
        with contextlib.closing(db.connect()) as conn:
            records.make_views(conn)
        for store in ("empty", "filled"):
            if store == "filled":
                self.build()
            with contextlib.closing(db.connect_read()) as conn:
                conn.set_authorizer(records.read_only)
                for name, _, example in records.view_docs():
                    try:
                        conn.execute(example).fetchall()
                    except Exception as exc:  # the failing view named in the message
                        self.fail(f"{store} store, example of {name}: {exc}")
        self.assertEqual(self.rows("SELECT count(*) FROM message_cost"), [(8,)])


class AcceptanceTests(FixtureCase):
    def test_who_woke_a_lead_yesterday_and_what_it_cost_in_one_query(self):  # Flow: the owner's first question
        self.build()
        name, what, example = next(doc for doc in records.view_docs() if doc[0] == "wakes")
        code, out, _ = self.ask("sql", example, "--no-import", "--json")
        found = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(len(found), 1)
        wake = found[0]
        self.assertEqual((wake["name"], wake["cause"], wake["kinds"], wake["taken"], wake["from_name"]),
                         ("L: ClaudeDevKit", "event", "stale", 1, "wake-1"))
        self.assertEqual(wake["turn_units"], self.cost(4))  # w1, w2 and the two helpers; w3 is the next turn's
        priced = usage.cost_usd({"model": "claude-sonnet-5-5", "input": 3, "output": 1, "cache_read": 100, "cache_write_5m": 10,
                                 "cache_write_1h": 30}, usage.load_prices())
        self.assertAlmostEqual(self.rows("SELECT turn_usd FROM wakes WHERE source = 'log'")[0][0], 4 * priced, places=9)
        row = self.rows("SELECT sends, failures, turn_messages, session_guess, project FROM wakes WHERE source = 'log'")
        self.assertEqual(row, [(1, 0, 4, 1, "ClaudeDevKit")])

    def test_three_filters_at_once_need_no_new_script(self):  # Flow: project, day and helper type in one query
        self.build()
        sql = ("SELECT SUM(units) FROM spend_by_helper WHERE project = ? AND day = ? AND helper = ?")
        self.assertEqual(self.rows(sql, "ClaudeDevKit", YESTERDAY, "dev-kit:coder"), [(self.cost(),)])
        self.assertEqual(self.rows(sql, "ClaudeDevKit", YESTERDAY, "dev-kit:reviewer"), [(self.cost(),)])
        self.assertEqual(self.rows(sql, "Beta", YESTERDAY, "dev-kit:coder"), [(self.cost(),)])
        self.assertEqual(self.rows(sql, "ClaudeDevKit", "2020-01-01", "dev-kit:coder"), [(None,)])
        self.assertEqual(self.rows("SELECT SUM(units) FROM spend_daily WHERE project = 'ClaudeDevKit' AND name = 'L: ClaudeDevKit'"),
                         [(self.cost(6),)])  # m0, w1, w2, w3 and the two helpers: every filter is a column

    def test_spend_views_add_up_the_same_messages(self):  # Rule: one number whichever view asks
        self.build()
        totals = [self.rows(f"SELECT SUM(units), ROUND(SUM(usd), 6) FROM {view}")[0]
                  for view in ("message_cost", "message_units", "spend_daily", "spend_by_project")]
        self.assertEqual(len(set(totals)), 1, totals)
        self.assertEqual(totals[0][0], self.cost(8))
        self.assertEqual(self.rows("SELECT repo, SUM(units) FROM spend_by_project GROUP BY repo ORDER BY repo"),
                         [("Beta", self.cost(2)), ("ClaudeDevKit", self.cost(6))])
        self.assertEqual(self.rows("SELECT task, SUM(units) FROM spend_by_task WHERE task IS NOT NULL GROUP BY task"),
                         [("plans/x.md", self.cost(6))])

    def test_helper_runs_tie_a_helper_to_the_call_that_launched_it(self):  # Flow: cost, model asked and model used per helper
        self.build()
        found = self.rows("SELECT type, launch_call, launch_type, model_asked, messages, units FROM helper_runs"
                          " WHERE session_id = ? ORDER BY type", LEAD)
        self.assertEqual(found, [("dev-kit:coder", "toolu_1", "dev-kit:coder", "sonnet", 1, MESSAGE_UNITS),
                                 ("dev-kit:reviewer", None, None, "sonnet", 1, MESSAGE_UNITS)])

    def test_old_log_lines_are_kept_after_a_rotation(self):  # Edge: the watchdog's log rotates at 1 MB
        self.build()
        log = self.root / "pc-kit" / "logs" / "servers.log"
        before = self.rows("SELECT count(*) FROM log_events")[0][0]
        os.replace(log, log.with_name("servers.log.old"))
        log.write_text(f"{local(9000)} WAKE L: ClaudeDevKit 1201150000-cafe cause=ping kinds=ping\n", encoding="utf-8")
        self.import_now()
        self.assertEqual(self.rows("SELECT count(*) FROM log_events"), [(before + 1,)])
        self.assertEqual(self.rows("SELECT count(*) FROM wakes WHERE source = 'log'"), [(2,)])
        log.with_name("servers.log.old").unlink()  # the old copy is erased by the next rotation: the rows stay
        self.import_now()
        self.assertEqual(self.rows("SELECT count(*) FROM log_events"), [(before + 1,)])

    def test_no_conversation_text_and_no_command_in_any_column(self):  # Rule: facts only
        self.build()
        with contextlib.closing(db.connect_read()) as conn:
            tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for table in tables:
                for found in conn.execute(f"SELECT * FROM {table}"):
                    self.assertNotIn(SECRET, " ".join(str(value) for value in tuple(found)), table)
            for view in (name for name, _, _ in records.view_docs()):
                for found in conn.execute(f"SELECT * FROM {view}"):
                    self.assertNotIn(SECRET, " ".join(str(value) for value in tuple(found)), view)
        self.assertEqual(self.rows("SELECT target FROM tool_calls WHERE tool = 'Bash'"), [("git",)])


if __name__ == "__main__":
    unittest.main()
