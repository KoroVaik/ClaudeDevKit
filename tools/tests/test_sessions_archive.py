"""dev-kit-sessions `add`, `check` and `end` store the session's Remote Control id; `archive` archives that session (fake API server)."""
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "plugins" / "dev-kit" / "scripts"))
import dev_kit_state  # noqa: E402
import sessions  # noqa: E402


class FakeApi(BaseHTTPRequestHandler):
    status = {}  # bridge -> status
    calls = []
    rows = []  # the app's session list, the newest first

    def log_message(self, *a):
        pass

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        bridge = self.path.rsplit("/", 1)[1]
        FakeApi.calls.append(("GET", self.path, self.headers.get("Authorization")))
        if self.path.startswith("/v1/code/sessions?"):
            start = int(self.path.split("cursor=")[1]) if "cursor=" in self.path else 0
            page = [{**row, "status": FakeApi.status[row["id"]]} for row in FakeApi.rows[start:start + 2]]
            more = start + 2 < len(FakeApi.rows)
            return self.reply(200, {"data": page, "next_cursor": str(start + 2) if more else None})
        if bridge not in FakeApi.status:
            return self.reply(404, {})
        self.reply(200, {"response_shape": {"id": bridge, "status": FakeApi.status[bridge]}})

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        bridge = self.path.split("/")[-2]
        FakeApi.calls.append(("POST", self.path, self.headers.get("Authorization")))
        FakeApi.status[bridge] = "archived"
        self.reply(200, {})


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.project, self.jobs = tmp / "work", tmp / "jobs"
        self.project.mkdir()
        creds = tmp / "creds.json"
        creds.write_text(json.dumps({"claudeAiOauth": {"accessToken": "tok"}}))
        server = HTTPServer(("127.0.0.1", 0), FakeApi)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        FakeApi.status, FakeApi.calls, FakeApi.rows = {}, [], []
        env = mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": str(tmp / "state"), "DEV_KIT_JOBS_DIR": str(self.jobs),
                                           "DEV_KIT_PROJECTS_DIR": str(tmp / "projects"), "RECORDS_DIR": str(tmp / "records"),
                                           "DEV_KIT_CREDENTIALS_FILE": str(creds),
                                           "DEV_KIT_DISCONNECT_WAIT_SEC": "0",
                                           "DEV_KIT_SESSIONS_API": f"http://127.0.0.1:{server.server_port}"})
        env.start()
        self.addCleanup(env.stop)

    def run_main(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = sessions.main(["--project", str(self.project), *argv])
        return code, out.getvalue()

    def job(self, short, session_id, bridge, updated="2026-12-05T10:00:00Z"):
        (self.jobs / short).mkdir(parents=True)
        (self.jobs / short / "state.json").write_text(json.dumps(
            {"sessionId": session_id, "bridgeSessionId": bridge, "updatedAt": updated}))

    def record(self, session_id):
        rows = json.loads((dev_kit_state.project_state_dir(self.project) / "sessions.json").read_text())
        return next(r for r in rows if r["id"] == session_id)

    def add_and_end(self, session_id):
        self.run_main("add", "--id", session_id, "--name", "M: x", "--worktree", "wt", "--task", "t.md")
        return self.run_main("end", "--id", session_id)

    def test_end_stores_the_newest_bridge_and_archive_after_rm_archives_it(self):
        sid = "aaaa1111-0000-0000-0000-000000000000"
        self.job("aaaa1111", sid, "cse_old", "2026-12-04T10:00:00Z")
        self.job("bbbb2222", sid, "cse_new")
        FakeApi.status["cse_new"] = "active"
        self.assertEqual(0, self.add_and_end(sid)[0])
        self.assertEqual("cse_new", self.record(sid)["bridge"])
        shutil.rmtree(self.jobs)  # `claude rm` deletes the job folder
        code, out = self.run_main("archive", "--id", "aaaa1111")
        self.assertEqual((0, "archived"), (code, FakeApi.status["cse_new"]), out)
        self.assertIn("ARCHIVED", out)
        self.assertIn(("POST", "/v1/code/sessions/cse_new/archive", "Bearer tok"), FakeApi.calls)

    def test_already_archived_makes_no_post(self):
        sid = "cccc3333-0000-0000-0000-000000000000"
        self.job("cccc3333", sid, "cse_done")
        FakeApi.status["cse_done"] = "archived"
        self.add_and_end(sid)
        code, out = self.run_main("archive", "--id", sid)
        self.assertEqual(0, code, out)
        self.assertIn("ARCHIVE-OK", out)
        self.assertFalse([c for c in FakeApi.calls if c[0] == "POST"])

    def test_no_bridge_or_api_error_fails(self):
        sid = "dddd4444-0000-0000-0000-000000000000"
        self.add_and_end(sid)
        self.assertNotIn("bridge", self.record(sid))
        code, out = self.run_main("archive", "--id", sid)
        self.assertEqual(4, code)
        self.assertIn("ARCHIVE-SKIP", out)
        sid2 = "eeee5555-0000-0000-0000-000000000000"
        self.job("eeee5555", sid2, "cse_unknown")  # the fake server answers 404
        self.add_and_end(sid2)
        code, out = self.run_main("archive", "--id", sid2)
        self.assertEqual(1, code)
        self.assertIn("ARCHIVE-FAILED", out)

    def transcript(self, session_id, bridge):
        folder = self.project.parent / "projects" / "C--work"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{session_id}.jsonl").write_text(json.dumps({"type": "attachment", "attachment": {
            "type": "remote_session_change", "url": f"https://claude.ai/code/{bridge}"}}) + "\n")

    def test_retired_job_removed_before_end_still_archives(self):
        """The daemon retires the job, the Lead runs `claude rm` before `end`: the id stored at `add` archives it."""
        sid = "ffff6666-0000-0000-0000-000000000000"
        self.job("ffff6666", sid, "cse_retired")
        FakeApi.status["cse_retired"] = "active"
        self.run_main("add", "--id", sid, "--name", "Scheduled: x", "--worktree", "wt", "--task", "t.md")
        self.assertEqual("cse_retired", self.record(sid)["bridge"])
        shutil.rmtree(self.jobs)
        self.run_main("end", "--id", sid)
        code, out = self.run_main("archive", "--id", sid)
        self.assertEqual((0, "archived"), (code, FakeApi.status["cse_retired"]), out)

    def test_closed_discuss_without_job_archives_from_transcript(self):
        """A «Discuss:» registered before its job had a Remote Control id, its job gone at the end: the transcript has it."""
        sid = "abab7777-0000-0000-0000-000000000000"
        self.run_main("add", "--id", sid, "--name", "Discuss: x", "--worktree", "wt", "--task", "t.md")
        self.assertNotIn("bridge", self.record(sid))
        self.transcript(sid, "session_discuss")
        FakeApi.status["session_discuss"] = "active"
        self.run_main("end", "--id", sid)
        self.assertEqual("session_discuss", self.record(sid)["bridge"])
        code, out = self.run_main("archive", "--id", sid)
        self.assertEqual((0, "archived"), (code, FakeApi.status["session_discuss"]), out)
        self.assertIn(("POST", "/v1/code/sessions/session_discuss/archive", "Bearer tok"), FakeApi.calls)

    def test_respawn_archives_every_earlier_id(self):
        """The session got a new Remote Control id (respawn, move): archive closes the old line too."""
        sid = "a1a1a1a1-0000-0000-0000-000000000000"
        self.job("a1a1a1a1", sid, "cse_first")
        self.run_main("add", "--id", sid, "--name", "L: x", "--worktree", "wt", "--task", "t.md")
        shutil.rmtree(self.jobs)
        self.job("a2a2a2a2", sid, "cse_second")
        self.run_main("end", "--id", sid)
        rec = self.record(sid)
        self.assertEqual(("cse_second", ["cse_first"]), (rec["bridge"], rec["bridges"]))
        shutil.rmtree(self.jobs)
        self.transcript(sid, "session_third")
        FakeApi.status.update(cse_first="active", cse_second="active", session_third="archived")
        code, out = self.run_main("archive", "--id", sid)
        self.assertEqual(0, code, out)
        self.assertEqual("archived", FakeApi.status["cse_first"])
        self.assertEqual("archived", FakeApi.status["cse_second"])
        self.assertIn("ARCHIVE-OK", out)

    def test_bridge_option_archives_a_test_server_session(self):
        FakeApi.status["session_rctest"] = "active"
        code, out = self.run_main("archive", "--bridge", "session_rctest")
        self.assertEqual((0, "archived"), (code, FakeApi.status["session_rctest"]), out)
        self.assertEqual(1, self.run_main("archive")[0])

    def entry(self, bridge, title="M: Probe", link="disconnected", created="2026-12-24T05:00:00Z"):
        FakeApi.status[bridge] = "active"
        FakeApi.rows.append({"id": bridge, "title": title, "connection_status": link, "created_at": created,
                             "updated_at": created})

    def throwaway(self, short, session_id, bridge):
        self.job(short, session_id, bridge)
        file = self.jobs / short / "state.json"
        file.write_text(json.dumps({**json.loads(file.read_text()), "name": "M: Probe", "createdAt": "2026-12-24T04:46:00Z"}))

    def test_throwaway_session_leaves_no_entry_and_others_stay(self):  # Rule
        """Bug 2026-12-24: a killed and resumed test session left 4 dead lines, its job knew only the last id."""
        self.throwaway("b1b1b1b1", "b1b1b1b1-0000-0000-0000-000000000000", "cse_last")
        self.throwaway("c1c1c1c1", "c1c1c1c1-0000-0000-0000-000000000000", "session_paused")
        self.entry("cse_last")
        self.entry("cse_lost1", "(Z) M: Probe")
        self.entry("cse_lost2")
        self.entry("cse_paused")  # another stopped session's job holds it
        self.entry("cse_other", "M: Probe two")
        self.entry("cse_before", created="2026-12-24T04:00:00Z")
        code, out = self.run_main("archive", "--id", "b1b1b1b1")
        self.assertEqual(0, code, out)
        self.assertEqual({"cse_last", "cse_lost1", "cse_lost2"},
                         {bridge for bridge, status in FakeApi.status.items() if status == "archived"}, out)

    def test_connected_entry_with_the_same_title_stays(self):  # Rule
        self.throwaway("b2b2b2b2", "b2b2b2b2-0000-0000-0000-000000000000", "cse_last")
        self.entry("cse_last")
        self.entry("cse_live", link="connected")
        code, out = self.run_main("archive", "--id", "b2b2b2b2")
        self.assertEqual((1, "archived", "active"), (code, FakeApi.status["cse_last"], FakeApi.status["cse_live"]), out)
        self.assertIn("ARCHIVE-KEPT", out)

    def test_running_session_with_no_record_is_refused(self):  # Rule
        self.throwaway("b3b3b3b3", "b3b3b3b3-0000-0000-0000-000000000000", "cse_run")
        self.entry("cse_run", link="connected")
        code, out = self.run_main("archive", "--id", "b3b3b3b3")
        self.assertEqual((1, "active"), (code, FakeApi.status["cse_run"]), out)
        self.assertIn("ARCHIVE-REFUSED", out)

    def test_unreadable_list_is_a_failure(self):  # Edge
        self.throwaway("b4b4b4b4", "b4b4b4b4-0000-0000-0000-000000000000", "cse_x")
        FakeApi.status["cse_x"] = "active"  # the list does not hold it
        code, out = self.run_main("archive", "--id", "b4b4b4b4")
        self.assertEqual((1, "active"), (code, FakeApi.status["cse_x"]), out)
        with mock.patch.object(sessions, "remote_call", return_value={"other": []}):
            code, out = self.run_main("archive", "--id", "b4b4b4b4")
        self.assertEqual(1, code, out)
        self.assertIn("has no list", out)

    def test_live_pc_service_conversation_is_refused(self):
        """Bug: on 2026-12-11 the live PC Service conversation was archived with test entries and its server ended."""
        home = self.project.parent / "home"
        (home / ".claude" / "pc-kit").mkdir(parents=True)
        (home / ".claude" / "pc-kit" / "service-session.json").write_text('{"session": "cse_hub"}', encoding="utf-8")
        FakeApi.status["session_hub"] = "active"
        with mock.patch.object(sessions.Path, "home", return_value=home):
            code, out = self.run_main("archive", "--bridge", "session_hub")
        self.assertEqual((1, "active"), (code, FakeApi.status["session_hub"]), out)
        self.assertIn("ARCHIVE-REFUSED", out)

    def test_check_fills_a_missing_bridge_and_predecessor_keeps_its_own(self):
        old, new = "acac8888-0000-0000-0000-000000000000", "adad9999-0000-0000-0000-000000000000"
        self.run_main("add", "--id", old, "--name", "Discuss: y", "--worktree", "wt", "--task", "t.md")
        self.job("acac8888", old, "cse_first")
        with mock.patch.object(sessions, "agents_list", return_value=[]):
            self.run_main("check")
        self.assertEqual("cse_first", self.record(old)["bridge"])
        shutil.rmtree(self.jobs)
        self.run_main("add", "--id", new, "--name", "Discuss: y", "--worktree", "wt", "--task", "t.md",
                      "--predecessor", old)
        self.assertEqual(("replaced", "cse_first"), (self.record(old)["status"], self.record(old)["bridge"]))

    def test_check_refreshes_an_old_bridge_after_a_respawn(self):
        """Bug: `check` filled only a missing id, so the link of a respawned session opened its old one."""
        sid = "aeae1111-0000-0000-0000-000000000000"
        self.job("aeae1111", sid, "cse_first")
        self.run_main("add", "--id", sid, "--name", "M: y", "--worktree", "wt", "--task", "t.md")
        self.job("aeae2222", sid, "cse_second", "2026-12-06T10:00:00Z")
        with mock.patch.object(sessions, "agents_list", return_value=[]):
            self.run_main("check")
            rec = self.record(sid)
            self.assertEqual(("cse_second", ["cse_first"]), (rec["bridge"], rec["bridges"]))
            self.assertTrue(sessions.session_link(rec).endswith("/session_second"))
            self.job("aeae3333", sid, "session_second", "2026-12-07T10:00:00Z")  # the same id in its other form
            self.run_main("check")
        self.assertEqual(rec, self.record(sid))


if __name__ == "__main__":
    unittest.main()
