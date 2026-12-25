"""A renamed lead gets its Claude app title set to its name (plugins/pc-kit/scripts/sync-app-titles.py). Runs the script
against a throwaway jobs folder, credentials file and a local HTTP server standing in for the sessions API."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "plugins" / "pc-kit" / "scripts" / "sync-app-titles.py"


class Api(BaseHTTPRequestHandler):
    titles = {}  # bridge id -> title
    calls = []

    def _id(self):
        return self.path.rsplit("/", 1)[-1]

    def do_GET(self):
        Api.calls.append(("GET", self._id(), self.headers.get("Authorization")))
        if self._id() not in Api.titles:
            self.send_response(404); self.end_headers(); return
        body = json.dumps({"response_shape": {"title": Api.titles[self._id()]}}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)

    def do_PUT(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Api.calls.append(("PUT", self._id(), data))
        Api.titles[self._id()] = data["title"]
        self.send_response(200); self.end_headers(); self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


class SyncAppTitlesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "creds.json").write_text(json.dumps({"claudeAiOauth": {"accessToken": "tok"}}))
        self.server = HTTPServer(("127.0.0.1", 0), Api)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        Api.titles, Api.calls = {}, []

    def job(self, short, name, bridge, at):
        d = self.tmp / "jobs" / short
        d.mkdir(parents=True)
        s = {"name": name, "updatedAt": at}
        if bridge:
            s["bridgeSessionId"] = bridge
        (d / "state.json").write_text(json.dumps(s), encoding="utf-8")

    def run_sync(self, *names):
        env = dict(os.environ, DEV_KIT_JOBS_DIR=str(self.tmp / "jobs"), DEV_KIT_CREDENTIALS_FILE=str(self.tmp / "creds.json"),
                   DEV_KIT_SESSIONS_API=f"http://127.0.0.1:{self.server.server_port}")
        out = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT), *names], env=env,
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        return out.returncode, out.stdout.strip().splitlines()

    # protects: Rule
    def test_renamed_lead_gets_its_title_and_the_rest_is_left(self):
        self.job("old1", "L: X", "cse_old", "2026-11-20T00:00:00Z")   # an older job of the same name: not touched
        self.job("new1", "L: X", "cse_x", "2026-11-26T00:00:00Z")
        self.job("ok1", "L: Y", "cse_y", "2026-11-26T00:00:00Z")
        self.job("nolink", "L: Z", None, "2026-11-26T00:00:00Z")
        Api.titles = {"cse_x": "P: X", "cse_y": "L: Y", "cse_old": "P: X"}
        code, lines = self.run_sync("L: X", "L: Y", "L: Z", "L: W")
        self.assertEqual(code, 0)
        self.assertEqual(lines, ["TITLE P: X -> L: X new1", "TITLE-OK L: Y ok1",
                                 "TITLE-SKIP L: Z: no job with a Remote Control link",
                                 "TITLE-SKIP L: W: no job with a Remote Control link"])
        self.assertEqual(Api.titles, {"cse_x": "L: X", "cse_y": "L: Y", "cse_old": "P: X"})
        self.assertEqual([c for c in Api.calls if c[0] == "PUT"], [("PUT", "cse_x", {"title": "L: X"})])
        self.assertTrue(all(c[2] == "Bearer tok" for c in Api.calls if c[0] == "GET"))

    # protects: Rule
    def test_open_questions_mark_before_the_name_is_kept(self):
        # Without it every start of the leads would wipe the count off the phone's list.
        for mark, right in (("(2) ", True), ("(13) ", True), ("(?) ", True), ("(3!>) ", True), ("(>) ", True),
                            ("(Z) ", True), ("(!?) ", True), ("(M) ", True), ("(x) ", False), ("(2)", False), ("(2) (3) ", False)):
            with self.subTest(mark):
                Api.titles, Api.calls = {"cse_x": mark + "L: X"}, []
                code, lines = self.run_sync("--bridge", "cse_x", "L: X")
                self.assertEqual(code, 0)
                self.assertEqual(lines, ["TITLE-OK L: X cse_x" if right else f"TITLE {mark}L: X -> L: X cse_x"])
                self.assertEqual([c[0] for c in Api.calls], ["GET"] if right else ["GET", "PUT"])
        Api.titles, Api.calls = {"cse_x": "(2) P: X"}, []  # marked, but another name
        self.assertEqual(self.run_sync("--bridge", "cse_x", "L: X")[1], ["TITLE (2) P: X -> L: X cse_x"])

    # protects: Bug - a lead brought back carried a mark in its job's name and was not found
    def test_a_job_with_a_marked_name_is_found(self):
        self.job("new1", "(Z) L: X", "cse_x", "2026-11-26T00:00:00Z")
        Api.titles = {"cse_x": "(Z) L: X"}
        self.assertEqual(self.run_sync("L: X"), (0, ["TITLE-OK L: X new1"]))

    # protects: Rule
    def test_hub_session_given_by_bridge_id_gets_its_title(self):
        # The PC Service server's --continue keeps the session first titled "Pult"; it has no job.
        self.job("lead1", "L: X", "cse_x", "2026-11-26T00:00:00Z")
        Api.titles = {"session_hub": "Pult", "cse_x": "L: X"}
        code, lines = self.run_sync("--bridge", "session_hub", "PC Service", "L: X")
        self.assertEqual(code, 0)
        self.assertEqual(lines, ["TITLE Pult -> PC Service session_hub", "TITLE-OK L: X lead1"])
        self.assertEqual(Api.titles["session_hub"], "PC Service")

    # protects: Rule
    def test_failed_call_is_reported_with_exit_1(self):
        self.job("gone", "L: X", "cse_gone", "2026-11-26T00:00:00Z")
        code, lines = self.run_sync("L: X")
        self.assertEqual(code, 1)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("TITLE-FAILED L: X gone: "), lines[0])


if __name__ == "__main__":
    unittest.main()
