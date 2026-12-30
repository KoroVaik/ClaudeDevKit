"""plugins/pc-kit/scripts/service_session.py `tidy` and the watcher's call of it (Invoke-ServiceTidy): the empty PC Service
session leaves the phone's list, one with an owner message never does. A fake dev-kit records the archive calls."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_watch_servers_restart import POWERSHELL, WatcherEnv  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins" / "pc-kit" / "scripts" / "service_session.py"
FAKE_ARCHIVE = '''import sys
from pathlib import Path
d = Path(__file__).parent
with open(d / "archive-calls.txt", "a", encoding="utf-8") as f:
    f.write(" ".join(sys.argv[1:]) + "\\n")
sys.exit(1 if (d / "fail").exists() else 0)
'''


class TidyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.state = self.tmp / ".claude" / "pc-kit"
        self.state.mkdir(parents=True)
        self.scripts = self.tmp / "dev-kit" / "scripts"
        self.scripts.mkdir(parents=True)
        (self.scripts / "sessions.py").write_text(FAKE_ARCHIVE, encoding="utf-8")
        self.write({"session": "cse_own", "earlier": [], "empty": [{"session": "cse_new", "id": "local-new", "at": time.time()}]})

    def write(self, data):
        (self.state / "service-session.json").write_text(json.dumps(data), encoding="utf-8")

    def empty(self):
        return json.loads((self.state / "service-session.json").read_text(encoding="utf-8"))["empty"]

    def tidy(self):
        env = {**os.environ, "USERPROFILE": str(self.tmp), "HOME": str(self.tmp)}
        run = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT), "tidy", "--dev-kit", str(self.tmp / "dev-kit")],
                             capture_output=True, env=env, timeout=60)
        calls = self.scripts / "archive-calls.txt"
        return run.returncode, run.stdout.decode("utf-8"), calls.read_text(encoding="utf-8").split("\n")[:-1] if calls.exists() else []

    def test_empty_session_is_archived_once(self):  # Flow
        code, out, calls = self.tidy()
        self.assertEqual((0, ["archive --bridge session_new"]), (code, calls))
        self.assertIn("SERVICE-EMPTY-ARCHIVED cse_new", out)
        self.assertEqual([], self.empty())
        self.assertEqual(1, len(self.tidy()[2]))

    def test_a_message_that_came_meanwhile_keeps_the_session(self):  # Rule
        folder = self.tmp / ".claude" / "projects" / "home"
        folder.mkdir(parents=True)
        (folder / "local-new.jsonl").write_text(json.dumps(
            {"type": "user", "message": {"content": [{"type": "text", "text": "Привіт"}]}}), encoding="utf-8")
        code, out, calls = self.tidy()
        self.assertEqual((0, []), (code, calls))
        self.assertIn("SERVICE-EMPTY-KEPT cse_new", out)
        self.assertEqual([], self.empty())

    def test_spare_session_waits_for_its_time(self):  # Rule
        row = {"session": "cse_new", "id": "local-new", "at": time.time(), "after": time.time() + 60}
        self.write({"session": "cse_own", "empty": [row]})
        self.assertEqual((0, "", []), self.tidy())
        self.assertEqual([row], self.empty())
        copy = self.tmp / ".claude" / "projects" / "home" / "local-new" / "remote-control" / "local-new.jsonl"
        copy.parent.mkdir(parents=True)
        copy.write_text("", encoding="utf-8")
        self.write({"session": "cse_own", "empty": [{**row, "after": time.time() - 1}]})
        self.assertEqual(["archive --bridge session_new"], self.tidy()[2])
        copy.write_text("{}", encoding="utf-8")
        self.write({"session": "cse_own", "empty": [row | {"after": 0}]})
        self.assertIn("SERVICE-EMPTY-KEPT", self.tidy()[1])

    def test_kept_session_is_never_archived(self):  # Rule
        self.write({"session": "cse_new", "empty": [{"session": "cse_new", "id": "local-new", "at": time.time()}]})
        self.assertEqual([], self.tidy()[2])

    def test_failed_archive_is_tried_again_but_not_for_ever(self):  # Edge
        (self.scripts / "fail").write_text("", encoding="utf-8")
        for n in range(1, 10):
            self.assertEqual(1, self.tidy()[0])
            self.assertEqual([n], [x["tries"] for x in self.empty()])
        self.tidy()
        self.assertEqual([], self.empty())


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the watcher runs on Windows PowerShell")
class WatcherTidyTests(WatcherEnv, unittest.TestCase):
    def env(self):
        env = super().env()
        env["DEV_KIT_SESSIONS_API"] = "http://127.0.0.1:9"  # nothing listens there
        return env

    def test_watcher_runs_tidy_only_for_an_empty_session(self):  # Flow
        (self.scripts / "service_session.py").write_text(
            "import sys\nfrom pathlib import Path\n"
            "with open(Path(__file__).with_name('tidy-calls.txt'), 'a') as f: f.write(sys.argv[1] + '\\n')\n"
            "print('SERVICE-EMPTY-ARCHIVED cse_new')\n", encoding="utf-8")
        calls = self.scripts / "tidy-calls.txt"
        kept = self.tmp / "pult" / "service-session.json"
        kept.parent.mkdir(exist_ok=True)
        kept.write_text('{"session": "cse_own"}', encoding="utf-8")
        self.run_watch(1)
        self.assertFalse(calls.exists())
        kept.write_text(json.dumps({"session": "cse_own", "empty": [{"session": "cse_new", "id": "x", "after": time.time() + 600}]}), encoding="utf-8")
        self.run_watch(1)
        self.assertFalse(calls.exists(), "a spare session is not looked at before its time")
        kept.write_text('{"session": "cse_own", "empty": [{"session": "cse_new", "id": "x"}]}', encoding="utf-8")
        log = self.run_watch(2, "-TitleSweepSec", "600")
        self.assertEqual("tidy\n", calls.read_text())
        self.assertEqual(1, sum("SERVICE-EMPTY-ARCHIVED cse_new" in line for line in log))


if __name__ == "__main__":
    unittest.main()
