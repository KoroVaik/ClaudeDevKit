"""The transcript importer of the store of records: one-shot equals split import, re-import, copies of resumed sessions,
helper files, bad lines, failing files, the same token numbers as spend-kit, and no text in any column. Synthetic
transcripts in temp folders (env RECORDS_DIR and RECORDS_CLAUDE_DIR)."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGINS = Path(__file__).resolve().parent.parent.parent / "plugins"
sys.path.insert(0, str(PLUGINS / "dev-kit" / "scripts" / "records"))
sys.path.insert(0, str(PLUGINS / "spend-kit" / "scripts"))
import db  # noqa: E402
import records  # noqa: E402
import spend  # noqa: E402
import transcripts  # noqa: E402

FOLDER = "C--Users-korov-MyRepositories-Alpha"
BETA = "C--Users-korov-MyRepositories-Beta"
CWD = "C:\\Users\\korov\\MyRepositories\\Alpha"
SECRET = "SECRETMARK"
TABLES = ("sessions", "session_names", "messages", "tool_calls", "turns", "system_records", "context_loads", "helpers",
          "cost_states", "api_requests")


def row(kind, stamp, session, **fields):
    return {"type": kind, "timestamp": stamp, "uuid": f"u-{stamp}-{kind}", "sessionId": session, "cwd": CWD,
            "version": "2.1.334", "gitBranch": "main", "entrypoint": "cli", "isSidechain": False, **fields}


def assistant(session, mid, stamp, output=1, blocks=(), model="claude-sonnet-5-5", usage=None, **fields):
    usage = {"input_tokens": 3, "output_tokens": output, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 40,
             "cache_creation": {"ephemeral_5m_input_tokens": 10, "ephemeral_1h_input_tokens": 30}} if usage is None else usage
    message = {"id": mid, "model": model, "content": list(blocks), "stop_reason": None}
    if usage:
        message["usage"] = usage
    entry = row("assistant", stamp, session, message=message, requestId=f"req-{mid}", effort="medium", **fields)
    entry["uuid"] = f"u-{mid}-{stamp}"
    return entry


def tool_use(call_id, name, **given):
    return {"type": "tool_use", "id": call_id, "name": name, "input": given}


def user(session, stamp, content, **fields):
    return row("user", stamp, session, message={"role": "user", "content": content}, **fields)


def result(session, stamp, call_id, text, error=False, **fields):
    block = {"type": "tool_result", "tool_use_id": call_id, "content": text, "is_error": error}
    return user(session, stamp, [block], **fields)


def lines(*entries):
    return "".join(json.dumps(entry, separators=(",", ":"), ensure_ascii=False) + "\n" for entry in entries)


class RecordsTestCase(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.tmp = tmp
        self.claude = tmp / "claude"
        self.projects = self.claude / "projects"
        patcher = mock.patch.dict(os.environ, {db.CLAUDE_ENV: str(self.claude), db.DIR_ENV: str(tmp / "records")})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.conn = db.connect()
        self.addCleanup(self.conn.close)

    def write(self, name, text, folder=FOLDER, append=False):
        path = self.projects / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a" if append else "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        return path

    def run_import(self, conn=None):
        rows, errors = transcripts.import_all(conn or self.conn)
        (conn or self.conn).commit()
        return rows, errors

    def dump(self, conn=None):
        """Every row of the transcript tables, for comparing two stores."""
        conn = conn or self.conn
        return {table: [tuple(r) for r in conn.execute(f"SELECT * FROM {table} ORDER BY 1, 2, 3")] for table in TABLES}

    def scalar(self, sql, *args):
        return self.conn.execute(sql, args).fetchone()[0]


class ImportTestCase(RecordsTestCase):
    def conversation(self):
        """A session with a message of three rows (one is a tool call) and its tool result."""
        s = "s1"
        call = tool_use("call1", "Bash", command=f"git status {SECRET}", description="x")
        return [
            user(s, "2026-12-01T10:00:00.000Z", "go", origin={"kind": "human"}),
            assistant(s, "m1", "2026-12-01T10:00:01.000Z", output=2, blocks=[{"type": "thinking", "thinking": ""}]),
            assistant(s, "m1", "2026-12-01T10:00:02.000Z", output=9, blocks=[{"type": "text", "text": " hello "}]),
            assistant(s, "m1", "2026-12-01T10:00:03.000Z", output=20, blocks=[call]),
            result(s, "2026-12-01T10:00:05.000Z", "call1", "ok\nfine"),
            assistant(s, "m2", "2026-12-01T10:00:06.000Z", output=5),
        ]

    # protects: Flow
    def test_a_split_import_equals_a_one_shot_import(self):
        entries = self.conversation()
        whole = self.write("s1.jsonl", lines(*entries))
        self.run_import()
        expected = self.dump()
        self.assertEqual(self.scalar("SELECT count(*) FROM messages"), 2)
        self.assertEqual(self.scalar("SELECT count(*) FROM tool_calls"), 1)
        for cut in (2, 3, 4):  # the message m1 is split between rounds, the result comes in a later one
            tmp = Path(tempfile.mkdtemp())
            self.addCleanup(shutil.rmtree, tmp, True)
            with mock.patch.dict(os.environ, {db.DIR_ENV: str(tmp)}):
                conn = db.connect()
                part = self.projects / FOLDER / "s1.jsonl"
                whole_text = whole.read_text(encoding="utf-8")
                part.write_text(lines(*entries[:cut]), encoding="utf-8", newline="\n")
                transcripts.import_all(conn)
                conn.commit()
                with open(part, "a", encoding="utf-8", newline="\n") as handle:
                    handle.write(lines(*entries[cut:]))
                transcripts.import_all(conn)
                conn.commit()
                self.assertEqual(part.read_text(encoding="utf-8"), whole_text)
                self.assertEqual(self.dump(conn), expected, f"cut after {cut} rows")
                conn.close()

    # protects: Rule
    def test_the_first_row_with_usage_wins_and_blocks_are_counted_once(self):
        self.write("s1.jsonl", lines(*self.conversation()))
        self.run_import()
        message = self.conn.execute("SELECT * FROM messages WHERE message_id='m1'").fetchone()
        self.assertEqual((message["output"], message["output_last"], message["n_text"], message["n_thinking"],
                          message["n_tools"], message["text_chars"]), (2, 20, 1, 1, 1, 5))
        self.assertEqual((message["cache_write"], message["cache_write_5m"], message["cache_write_1h"], message["cache_cc"]),
                         (40, 10, 30, 1))
        call = self.conn.execute("SELECT * FROM tool_calls").fetchone()
        self.assertEqual((call["tool"], call["target"], call["result_chars"], call["is_error"], call["message_id"]),
                         ("Bash", "git", len("ok\nfine"), 0, "m1"))

    # protects: Rule
    def test_a_creation_total_without_the_dict_counts_as_five_minutes(self):
        usage = {"input_tokens": 1, "output_tokens": 1, "cache_creation_input_tokens": 7}
        self.write("s1.jsonl", lines(assistant("s1", "m1", "2026-12-01T10:00:00Z", usage=usage)))
        self.run_import()
        message = self.conn.execute("SELECT * FROM messages").fetchone()
        self.assertEqual((message["cache_write_5m"], message["cache_write_1h"], message["cache_cc"]), (7, 0, 0))

    # protects: Flow
    def test_a_second_import_adds_nothing_and_a_reread_from_zero_gives_equal_rows(self):
        path = self.write("s1.jsonl", lines(*self.conversation()))
        self.assertGreater(self.run_import()[0], 0)
        expected = self.dump()
        self.assertEqual(self.run_import(), (0, []))
        self.conn.execute("UPDATE files SET pos=0, size=NULL, mtime=NULL")
        self.run_import()
        self.assertEqual(self.dump(), expected)

    # protects: Rule
    def test_a_rewritten_file_keeps_its_old_rows_and_its_repeats_are_copies(self):
        path = self.write("s1.jsonl", lines(*self.conversation()))
        self.run_import()
        before = self.dump()
        path.write_text(lines(*self.conversation()[:3]), encoding="utf-8", newline="\n")  # truncated, first line changed
        self.conn.execute("UPDATE files SET head='ab12'")
        self.assertEqual(self.run_import()[1], [])
        old = self.conn.execute("SELECT * FROM files WHERE path LIKE '%s1.jsonl#%'").fetchone()
        self.assertRegex(old["path"], r"s1\.jsonl#ab12-\d{4}-")
        new = self.conn.execute("SELECT * FROM files WHERE path LIKE '%/s1.jsonl'").fetchone()
        self.assertEqual(new["pos"], path.stat().st_size)
        for table in ("messages", "tool_calls", "turns"):  # nothing deleted: every old row is still there
            kept = [tuple(r) for r in self.conn.execute(
                f"SELECT * FROM {table} WHERE file_id=? ORDER BY 1, 2, 3", (old["id"],))]
            self.assertEqual(kept, [r for r in before[table] if r[0] == old["id"]])
        self.assertEqual(self.scalar("SELECT count(*) FROM tool_calls"), 1)  # the new content has none
        copies = self.conn.execute("SELECT file_id, dup FROM messages WHERE message_id='m1' ORDER BY file_id").fetchall()
        self.assertEqual([(r[0] == old["id"], r[1]) for r in copies], [(True, 0), (False, 1)])
        self.assertEqual(self.scalar("SELECT count(DISTINCT message_id) FROM messages WHERE dup=0"), 2)
        self.assertEqual(self.scalar("SELECT count(*) FROM messages WHERE dup=0"), 2)
        self.assertEqual(self.scalar("SELECT count(*) FROM turns WHERE dup=0"),
                         self.scalar("SELECT count(DISTINCT uuid) FROM turns"))
        self.assertEqual(self.scalar("SELECT n_text FROM messages WHERE message_id='m1' AND file_id=?", new["id"]), 1)

    # protects: Bug
    def test_a_file_cut_to_a_partial_line_is_rehomed_at_once_not_when_it_grows_again(self):
        path = self.write("s1.jsonl", lines(*self.conversation()))
        self.run_import()
        path.write_text(lines(*self.conversation()[:3])[:40], encoding="utf-8", newline="\n")  # no complete line yet
        self.assertEqual(self.run_import()[1], [])
        self.assertEqual(self.scalar("SELECT count(*) FROM files WHERE path LIKE '%s1.jsonl#%'"), 1)  # old rows kept apart
        path.write_text(lines(*self.conversation()[:3]), encoding="utf-8", newline="\n")
        self.run_import()
        old = self.conn.execute("SELECT id FROM files WHERE path LIKE '%s1.jsonl#%'").fetchone()[0]
        copies = self.conn.execute("SELECT file_id, dup FROM messages WHERE message_id='m1' ORDER BY file_id").fetchall()
        self.assertEqual([(r[0] == old, r[1]) for r in copies], [(True, 0), (False, 1)])
        self.assertEqual(self.scalar("SELECT count(*) FROM files WHERE path LIKE '%s1.jsonl#%'"), 1)

    # protects: Rule
    def test_a_system_record_and_a_context_load_in_a_resumed_copy_are_duplicates(self):
        def entries(session):
            return [row("system", "2026-12-01T10:03:01Z", session, subtype="compact_boundary",
                        compactMetadata={"trigger": "auto", "preTokens": 9, "postTokens": 3, "durationMs": 5}),
                    row("attachment", "2026-12-01T10:03:02Z", session,
                        attachment={"type": "instructions", "files": [{"path": "C:/x/a.md", "content": "aa"},
                                                                      {"path": "C:/x/b.md", "content": "bbb"}]}),
                    assistant(session, f"m-{session}", "2026-12-01T10:03:03Z")]
        self.write("a.jsonl", lines(*entries("a")), folder=FOLDER)
        self.write("b.jsonl", lines(*entries("b")), folder=BETA)
        self.run_import()
        for table in ("system_records", "context_loads"):  # every name of a load goes with its file
            flags = self.conn.execute(f"SELECT session_id, dup, count(*) FROM {table} GROUP BY session_id, dup ORDER BY 1")
            self.assertEqual([tuple(r) for r in flags], [("a", 0, 1 if table == "system_records" else 2),
                                                          ("b", 1, 1 if table == "system_records" else 2)], table)
        records.make_views(self.conn)
        self.assertEqual(self.scalar("SELECT loads FROM context_cost WHERE name='C:/x/a.md'"), 1)
        self.assertEqual(self.scalar("SELECT sum(compactions) FROM session_overview"), 1)
        self.assertEqual(self.run_import(), (0, []))
        self.assertEqual(self.scalar("SELECT count(*) FROM context_loads WHERE dup=0"), 2)

    # protects: Rule
    def test_a_resumed_copy_is_a_duplicate_in_the_later_file_in_any_import_order(self):
        first = [assistant("s1", "m1", "2026-12-01T10:00:00Z", output=5), assistant("s1", "m2", "2026-12-01T10:01:00Z")]
        copy = [assistant("s2", "m1", "2026-12-01T10:00:00Z", output=5), assistant("s2", "m3", "2026-12-01T10:02:00Z")]
        self.write("a.jsonl", lines(*first), folder=FOLDER)
        self.write("b.jsonl", lines(*copy), folder=BETA)
        self.run_import()
        expected = self.dump()
        flags = dict(((r["message_id"], r["session_id"]), r["dup"]) for r in self.conn.execute("SELECT * FROM messages"))
        self.assertEqual(flags, {("m1", "a"): 0, ("m1", "b"): 1, ("m2", "a"): 0, ("m3", "b"): 0})
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        with mock.patch.dict(os.environ, {db.DIR_ENV: str(tmp)}):  # the later-sorted file arrives first
            conn = db.connect()
            for name, folder, session in (("a.jsonl", FOLDER, "a"), ("b.jsonl", BETA, "b")):  # the same file ids
                db.file_row(conn, self.projects / folder / name, "transcript", folder, session)
            (self.projects / FOLDER / "a.jsonl").rename(self.tmp / "hold.jsonl")
            transcripts.import_all(conn)
            (self.tmp / "hold.jsonl").rename(self.projects / FOLDER / "a.jsonl")
            transcripts.import_all(conn)
            conn.commit()
            self.assertEqual(self.dump(conn), expected)
            conn.close()

    # protects: Rule
    def test_the_store_gives_the_token_numbers_spend_kit_reads(self):
        """A message id once, the first row's usage, copies across files, a no-id row each, synthetic left out."""
        spec = [
            ("a.jsonl", [assistant("s1", "m1", "2026-12-01T10:00:00Z", output=5),
                         assistant("s1", "m1", "2026-12-01T10:00:01Z", output=50),
                         assistant("s1", None, "2026-12-01T10:00:02Z", output=7),
                         assistant("s1", None, "2026-12-01T10:00:03Z", output=7, model="<synthetic>"),
                         assistant("s1", "m2", "2026-12-01T10:00:04Z", output=11, model="claude-opus-5-5")]),
            ("b.jsonl", [assistant("s2", "m1", "2026-12-01T10:00:00Z", output=5),
                         assistant("s2", "m3", "2026-12-01T10:00:09Z", output=13, model="claude-haiku-5-5")]),
        ]
        reference, seen = 0.0, set()
        for name, entries in spec:
            path = self.write(name, lines(*entries))
            for _, mid, units in spend.usage_messages(path):
                if mid and mid in seen:
                    continue
                seen.add(mid)
                reference += units
        self.run_import()
        total = 0.0
        for r in self.conn.execute("SELECT * FROM messages WHERE dup=0 AND model<>'<synthetic>'"):
            usage = {"input_tokens": r["input"], "output_tokens": r["output"], "cache_read_input_tokens": r["cache_read"],
                     "cache_creation_input_tokens": r["cache_write"]}
            if r["cache_cc"]:
                usage["cache_creation"] = {"ephemeral_5m_input_tokens": r["cache_write_5m"],
                                           "ephemeral_1h_input_tokens": r["cache_write_1h"]}
            total += spend.units_of(usage, r["model"])
        self.assertGreater(reference, 0)
        self.assertAlmostEqual(total, reference)

    # protects: Flow
    def test_a_helper_file_gets_its_parent_session_and_its_meta(self):
        session = "11111111-1111-1111-1111-111111111111"
        self.write(f"{session}.jsonl", lines(assistant(session, "m1", "2026-12-01T10:00:00Z")))
        sub = f"{session}/subagents/agent-abc123.jsonl"
        self.write(sub, lines(assistant(session, "h1", "2026-12-01T10:00:10Z", agentId="abc123", isSidechain=True),
                              assistant(session, "h1", "2026-12-01T10:00:20Z", agentId="abc123", isSidechain=True)))
        meta = {"agentType": "dev-kit:coder", "toolUseId": "toolu_9", "spawnDepth": 1, "model": "sonnet", "finished": True,
                "description": f"{SECRET} task", "pickedEffortModel": "claude-opus-5-5", "isBuiltIn": False}
        self.write(f"{session}/subagents/agent-abc123.meta.json", json.dumps(meta))
        self.assertEqual(self.run_import()[1], [])
        helper = self.conn.execute("SELECT * FROM helpers").fetchone()
        self.assertEqual((helper["agent_id"], helper["session_id"], helper["type"], helper["call_id"], helper["model"],
                          helper["depth"], helper["finished"], helper["first_ts"], helper["last_ts"]),
                         ("abc123", session, "dev-kit:coder", "toolu_9", "sonnet", 1, 1, "2026-12-01T10:00:10Z",
                          "2026-12-01T10:00:20Z"))
        self.assertEqual(helper["description_chars"], len(f"{SECRET} task"))
        message = self.conn.execute("SELECT * FROM messages WHERE message_id='h1'").fetchone()
        self.assertEqual((message["session_id"], message["agent_id"], message["sidechain"]), (session, "abc123", 1))
        self.assertEqual(self.scalar("SELECT count(*) FROM sessions"), 1)  # a helper is no session of its own
        self.assertEqual(self.scalar("SELECT kind FROM files WHERE path LIKE '%agent-abc123.jsonl'"), "subagent")

    # protects: Edge
    def test_a_bad_line_is_skipped_and_counted_and_the_rest_is_read(self):
        text = lines(assistant("s1", "m1", "2026-12-01T10:00:00Z")) + "{not json\n[1, 2]\n" + lines(
            assistant("s1", "m2", "2026-12-01T10:00:01Z"))
        self.write("s1.jsonl", text)
        self.assertEqual(self.run_import()[1], [])
        self.assertEqual(self.scalar("SELECT count(*) FROM messages"), 2)
        self.assertEqual(self.scalar("SELECT bad_lines FROM files"), 2)

    # protects: Rule
    def test_a_failing_file_is_rolled_back_marked_and_reported_and_the_others_are_read(self):
        self.write("a.jsonl", lines(assistant("s1", "m1", "2026-12-01T10:00:00Z")))
        self.write("b.jsonl", lines(assistant("s2", "m2", "2026-12-01T10:00:00Z")))
        real = transcripts.write

        def broken(conn, found, keys):
            count = real(conn, found, keys)
            if found.session == "a":
                raise RuntimeError("disk is full")
            return count
        with mock.patch.object(transcripts, "write", broken):
            rows, errors = self.run_import()
        self.assertEqual(len(errors), 1)
        self.assertIn("a.jsonl", errors[0])
        self.assertEqual(self.scalar("SELECT count(*) FROM messages"), 1)
        self.assertEqual(self.scalar("SELECT session_id FROM messages"), "b")  # the file's session, not the row's
        self.assertIn("disk is full", self.scalar("SELECT error FROM files WHERE path LIKE '%/a.jsonl'"))
        self.assertEqual(self.scalar("SELECT pos FROM files WHERE path LIKE '%/a.jsonl'"), 0)
        self.assertEqual(self.run_import()[1], [])  # the marked file is read again
        self.assertEqual(self.scalar("SELECT count(*) FROM messages"), 2)
        self.assertIsNone(self.scalar("SELECT error FROM files WHERE path LIKE '%/a.jsonl'"))

    # protects: Rule
    def test_import_stops_between_files_past_the_deadline(self):
        self.write("a.jsonl", lines(assistant("s1", "m1", "2026-12-01T10:00:00Z")))
        self.assertEqual(transcripts.import_all(self.conn, deadline=0.0), (0, []))
        self.assertEqual(self.scalar("SELECT count(*) FROM messages"), 0)
        self.assertGreater(self.run_import()[0], 0)

    # protects: Rule
    def test_turns_flags_and_the_sender_of_a_cross_session_message(self):
        s = "s1"
        peer = ('Another Claude session sent a message:\n<cross-session-message from="uds:x" from-name="M: task" '
                f'from-mode="bypass">\nГОТОВО - {SECRET} done\n</cross-session-message>')
        self.write("s1.jsonl", lines(
            user(s, "2026-12-01T10:00:00Z", "<command-name>/dev-kit:manager</command-name> args", origin={"kind": "human"}),
            user(s, "2026-12-01T10:00:01Z", peer, isMeta=True, origin={"kind": "peer"}),
            user(s, "2026-12-01T10:00:02Z", "<task-notification><summary>Agent x</summary></task-notification>",
                 origin={"kind": "task-notification"}),
            user(s, "2026-12-01T10:00:03Z", [{"type": "text", "text": "<summary>Agent done</summary>"}]),
            assistant(s, "m1", "2026-12-01T10:00:04Z", blocks=[tool_use("c1", "Skill", skill="x")]),
            result(s, "2026-12-01T10:00:05Z", "c1", "r")))
        self.run_import()
        turns = {r["ts"]: r for r in self.conn.execute("SELECT * FROM turns")}
        self.assertEqual(turns["2026-12-01T10:00:00Z"]["command"], "dev-kit:manager")
        peer_turn = turns["2026-12-01T10:00:01Z"]
        self.assertEqual((peer_turn["from_name"], peer_turn["from_kind"], peer_turn["is_meta"], peer_turn["origin"]),
                         ("M: task", "ГОТОВО", 1, "peer"))
        self.assertEqual(turns["2026-12-01T10:00:02Z"]["is_task_notification"], 1)
        self.assertEqual(turns["2026-12-01T10:00:03Z"]["has_agent_summary"], 1)
        self.assertEqual([r["is_result"] for r in self.conn.execute("SELECT * FROM turns ORDER BY ts")], [0, 0, 0, 0, 1])
        self.assertEqual(self.scalar("SELECT target FROM tool_calls"), "x")

    # protects: Rule
    def test_a_mail_send_letter_keeps_its_receiver_and_a_failed_send_its_program(self):
        s = "s1"
        self.write("s1.jsonl", lines(
            assistant(s, "m1", "2026-12-01T10:00:00Z", blocks=[tool_use("c1", "SendMessage", to="L: repo", message=SECRET)]),
            result(s, "2026-12-01T10:00:01Z", "c1", '{"success": true}'),
            assistant(s, "m2", "2026-12-01T10:00:02Z",
                      blocks=[tool_use("c2", "Bash", command=f"dev-kit-sessions mail send --to 'M: task' {SECRET}")]),
            result(s, "2026-12-01T10:00:03Z", "c2", f"mail sent | to=M: task | id=1204-ab | kind=ГОТОВО | wait=-\n{SECRET}"),
            assistant(s, "m3", "2026-12-01T10:00:04Z",
                      blocks=[tool_use("c3", "PowerShell", command="dev-kit-sessions mail send --to nobody")]),
            result(s, "2026-12-01T10:00:05Z", "c3", "Exit code 2\nno session named nobody", error=True)))
        self.run_import()
        rows = {r["call_id"]: (r["target"], r["sub"]) for r in self.conn.execute("SELECT * FROM tool_calls")}
        self.assertEqual(rows, {"c1": ("L: repo", None), "c2": ("M: task", "mail"), "c3": ("dev-kit-sessions", "mail")})


class ServerRunTestCase(RecordsTestCase):
    SPANS = [("10:00", "10:01"), ("10:05", "10:15"), ("11:00", "11:10")]  # the turn, the tests, the helper

    def write_session(self):
        """A 1-minute turn that leaves a server running for 5 hours, then a test run and a helper of 10 minutes each."""
        s = "s1"

        def notice(call, stamp):
            return user(s, stamp, f"<task-notification><tool-use-id>{call}</tool-use-id><status>completed</status>"
                                  "</task-notification>", origin={"kind": "task-notification"})
        self.write("s1.jsonl", lines(
            user(s, "2026-12-01T10:00:00.000Z", "go"),
            assistant(s, "m1", "2026-12-01T10:00:30.000Z", blocks=[
                tool_use("server", "Bash", command="npm run dev", description="Start the dev server", run_in_background=True)]),
            row("system", "2026-12-01T10:01:00.000Z", s, subtype="turn_duration", durationMs=60000),
            assistant(s, "m2", "2026-12-01T10:05:00.000Z", blocks=[
                tool_use("tests", "Bash", command="npm test", description="Run the tests", run_in_background=True)]),
            notice("tests", "2026-12-01T10:15:00.000Z"),
            assistant(s, "m3", "2026-12-01T11:00:00.000Z", blocks=[tool_use("helper", "Agent", subagent_type="coder")]),
            notice("helper", "2026-12-01T11:10:00.000Z"),
            notice("server", "2026-12-01T15:00:00.000Z")))

    def spans(self):
        records.make_views(self.conn)
        return [tuple(found) for found in self.conn.execute(
            "SELECT substr(ts, 12, 5), substr(end_ts, 12, 5) FROM active_spans ORDER BY ts")]

    # protects: Bug
    def test_a_server_left_running_is_no_active_time_and_a_test_run_is(self):
        # 2026-12-24: the view counted a dev server left in the background as work (docs/features/task-time-left.md).
        self.write_session()
        self.assertEqual(self.run_import()[1], [])
        self.assertEqual(self.spans(), self.SPANS)

    # protects: Bug
    def test_calls_stored_before_the_column_are_judged_once_from_their_lines(self):
        # 2026-12-24: the past tasks make the median, so the calls already stored need the mark too.
        self.write_session()
        self.run_import()
        self.conn.execute("UPDATE tool_calls SET stands=NULL")
        self.conn.execute("DELETE FROM derive_state")
        self.conn.execute("INSERT INTO files(id, path, kind) VALUES(99, 'gone.jsonl', 'session')")
        self.conn.execute("INSERT INTO tool_calls(file_id, call_id, session_id, tool, background, pos)"
                          " VALUES(99, 'lost', 's9', 'Bash', 1, 0)")
        self.conn.commit()
        self.assertEqual(self.run_import()[1], [])
        self.assertEqual(self.spans(), self.SPANS)
        self.assertEqual([tuple(found) for found in self.conn.execute("SELECT call_id, stands FROM tool_calls ORDER BY call_id")],
                         [("helper", None), ("lost", 0), ("server", 1), ("tests", 0)])


class ToolTargetTestCase(unittest.TestCase):
    # protects: Rule
    def test_a_shell_command_keeps_only_the_program_and_a_known_subcommand(self):
        cases = {
            "git status --short": ("git", "status"),
            "cd /x/y && FOO=bar npm run build": ("npm", "run"),
            "export TOKEN=abc; git log": ("git", "log"),
            "& 'C:\\Tools\\gh.exe' pr view 12": ("gh", "pr"),
            "timeout 170 python -I -X utf8 -m unittest discover": ("python", "unittest"),
            "python -I -X utf8 script.py --token abc": ("python", None),
            "dev-kit-records sql \"select 1\"": ("dev-kit-records", "sql"),
            "curl -H 'Authorization: abc' http://x": ("curl", None),
            "git -C repo log": ("git", None),
            "$token = 'abc'; Invoke-X": (None, None),
            "x" * 41: (None, None),
            "": (None, None),
            "FOO=$(cat ~/.secret) git status": (None, None),  # an assigned value that runs a command
            "TOKEN=`cat key` git log": (None, None),
            "export KEY=$(cat key); git log": (None, None),
            "FOO=\"a $(b)\" git log": (None, None),
            "\"my private words\" go": (None, None),  # a quoted word with no path and no program file is a text
            "'hello' x": (None, None),
            "\"run.sh\" x": ("run", None),
            "'C:\\Tools\\x y\\gh.exe' pr": ("gh", "pr"),
            "./deploy.sh now": ("deploy", None),
            "sk-ant-api03-abcdefghij-0123456789": (None, None),  # a bare word that is a key: a digit run of 6+
            "tool1234567 x": (None, None),
            "a" * 25: (None, None),
            "a" * 24: ("a" * 24, None),
            "tool12345 x": ("tool12345", None),
        }
        for command, expected in cases.items():
            self.assertEqual(transcripts.program_of(command), expected, command)

    # protects: Rule
    def test_other_tools_keep_a_path_a_name_or_a_host_never_a_pattern(self):
        describe = transcripts.describe
        self.assertEqual(describe("Grep", {"pattern": SECRET, "path": "/src"}), ("/src", None))
        self.assertEqual(describe("Grep", {"pattern": SECRET}), (None, None))
        self.assertEqual(describe("Write", {"file_path": "/a/b.md", "content": SECRET}), ("/a/b.md", None))
        self.assertEqual(describe("WebFetch", {"url": f"https://example.com/{SECRET}?q=1"}), ("example.com", None))
        self.assertEqual(describe("SendMessage", {"to": "P: Alpha", "message": SECRET}), ("P: Alpha", None))
        target, sub = describe("Agent", {"subagent_type": "dev-kit:coder", "model": "sonnet", "prompt": SECRET})
        self.assertEqual((target, sub), ("dev-kit:coder", '{"model": "sonnet"}'))
        self.assertEqual(describe("mcp__x__y", {"a": SECRET}), (None, None))


class NoTextTestCase(RecordsTestCase):
    # protects: Rule
    def test_no_text_of_any_row_reaches_any_column(self):
        s = "s1"
        quota = {"status": "rejected", "rateLimitType": "five_hour"}
        attachments = [
            {"type": "instructions", "files": [{"path": "C:/x/CLAUDE.md", "type": "User", "content": SECRET * 5}]},
            {"type": "skill_listing", "content": SECRET * 3, "skillCount": 2, "names": [SECRET]},
            {"type": "hook_additional_context", "content": [SECRET], "hookName": "UserPromptSubmit"},
            {"type": "queued_command", "prompt": SECRET},
        ]
        entries = [
            user(s, "2026-12-01T10:00:00Z", f"{SECRET} prompt", origin={"kind": "human"}),
            *[row("attachment", f"2026-12-01T10:00:0{n}Z", s, attachment=a) for n, a in enumerate(attachments, 1)],
            assistant(s, "m1", "2026-12-01T10:01:00Z", blocks=[
                {"type": "text", "text": SECRET}, {"type": "thinking", "thinking": SECRET, "signature": SECRET},
                tool_use("c1", "Bash", command=f"{SECRET}=1 echo {SECRET}"),
                tool_use("c2", "Write", file_path="/a/b.md", content=SECRET),
                tool_use("c3", "Grep", pattern=SECRET),
                tool_use("c4", "Agent", subagent_type="coder", prompt=SECRET, description=SECRET),
                tool_use("c5", "mcp__x__y", query=SECRET),
                tool_use("c6", "WebFetch", url=f"https://h.example/{SECRET}")]),
            result(s, "2026-12-01T10:01:05Z", "c1", SECRET, error=True, toolUseResult=f"Error: {SECRET}"),
            result(s, "2026-12-01T10:01:06Z", "c4", [{"type": "text", "text": SECRET}],
                   toolUseResult={"totalTokens": 5, "prompt": SECRET, "content": [{"text": SECRET}]}),
            assistant(s, "m2", "2026-12-01T10:02:00Z", blocks=[{"type": "text", "text": SECRET}], isApiErrorMessage=True,
                      error="rate_limit", apiErrorStatus=429, quotaLimits=quota),
            row("system", "2026-12-01T10:03:00Z", s, subtype="api_error", content=SECRET,
                error={"message": SECRET, "formatted": SECRET, "status": 401}, retryAttempt=1),
            row("system", "2026-12-01T10:03:01Z", s, subtype="compact_boundary", content=SECRET,
                compactMetadata={"trigger": "auto", "preTokens": 9, "postTokens": 3, "durationMs": 5,
                                 "preCompactDiscoveredTools": [SECRET]}),
            row("system", "2026-12-01T10:03:02Z", s, subtype="stop_hook_summary", hookInfos=[{"command": SECRET}]),
            row("system", "2026-12-01T10:03:03Z", s, subtype="local_command", content=SECRET,
                commandRun={"command": "clear", "args": SECRET}),
            {"type": "api-request-blob", "sessionId": s, "message": {"content": SECRET}},
            {"type": "queue-operation", "operation": "enqueue", "content": SECRET, "sessionId": s},
            {"type": "last-prompt", "lastPrompt": SECRET, "sessionId": s},
            {"type": "api-request", "sessionId": s, "id": "r1", "timestamp": "2026-12-01T10:04:00Z",
             "querySource": "repl", "params": {"model": "claude-x", "system": SECRET}},
            {"type": "cost-state", "sessionId": s, "totalCostUSD": 1.5, "modelUsage": {"claude-x": {"inputTokens": 3}}},
            {"type": "custom-title", "customTitle": "Title ok", "sessionId": s},
        ]
        self.write("s1.jsonl", lines(*entries))
        rows, errors = self.run_import()
        self.assertEqual(errors, [])
        for table in (*TABLES, "files"):
            for found in self.conn.execute(f"SELECT * FROM {table}"):
                self.assertNotIn(SECRET, " ".join(str(value) for value in tuple(found)), table)
        self.assertEqual(self.scalar("SELECT count(*) FROM system_records"), 3)  # the stop hook summary is no record
        self.assertEqual(self.scalar("SELECT count(*) FROM context_loads"), 3)  # the file, the listing, the hook
        self.assertEqual(self.scalar("SELECT is_error FROM messages WHERE message_id='m2'"), 1)
        self.assertEqual(self.scalar("SELECT name FROM sessions"), "Title ok")
        self.assertEqual(self.scalar("SELECT total_tokens FROM tool_calls WHERE call_id='c4'"), 5)


if __name__ == "__main__":
    unittest.main()
