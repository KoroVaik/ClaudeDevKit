"""The Watcher (plugins/pc-kit/scripts/watch-servers.ps1, Invoke-TitleSweep) runs dev-kit's `title_count.py sweep` at most
every -TitleSweepSec s and logs what it changed. Uses the harness of test_watch_servers_restart.py (a temp copy of the
scripts, a fake `claude`) with a fake title_count.py that plays one planned answer per call, so no real title is read or
set."""
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when run by module name, not only by discover
from test_watch_servers_restart import POWERSHELL, WatcherEnv  # noqa: E402

# answers.json: one [exit code, output] per call, the last one repeats.
FAKE_SWEEP = '''import json, os, sys
from pathlib import Path
d = Path(__file__).parent
calls = d / "title-calls.jsonl"
n = len(calls.read_text(encoding="utf-8").splitlines()) if calls.exists() else 0
with open(calls, "a", encoding="utf-8") as f:
    f.write(json.dumps([sys.argv[1:], os.environ.get("DEV_KIT_STATE_DIR")]) + "\\n")
answers = json.loads((d / "answers.json").read_text(encoding="utf-8"))
code, said = answers[min(n, len(answers) - 1)]
if said:
    print(said)
sys.exit(code)
'''


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the Pult watcher runs on Windows PowerShell")
class WatchServersTitlesTest(WatcherEnv, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.dev_scripts = self.plugins / "dev-kit" / "scripts"
        (self.dev_scripts / "title_count.py").write_text(FAKE_SWEEP, encoding="utf-8")
        self.api = "http://127.0.0.1:9"  # nothing listens there; the watcher sweeps in a test run only when it is set

    def env(self):
        env = super().env()
        env.pop("DEV_KIT_SESSIONS_API", None)
        if self.api:
            env["DEV_KIT_SESSIONS_API"] = self.api
        return env

    def answers(self, *answers):
        (self.dev_scripts / "answers.json").write_text(json.dumps(answers), encoding="utf-8")

    def sweeps(self):
        f = self.dev_scripts / "title-calls.jsonl"
        return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []

    def title_lines(self, log):
        return [line.split(" ", 1)[1] for line in log if "title" in line.lower()]

    # protects: Flow
    def test_sweep_runs_once_per_interval_and_its_changes_are_logged(self):
        self.answers([0, "TITLE (2) L: Жратва -> L: Жратва cse_1"])
        log = self.run_watch(3, "-TitleSweepSec", "600")
        self.assertEqual([[["sweep"], str(self.state)]], self.sweeps(), "one sweep in 3 rounds")
        self.assertEqual(["TITLE (2) L: Жратва -> L: Жратва cse_1"], self.title_lines(log))

    # protects: Rule
    def test_a_failure_is_logged_once_until_it_succeeds_again(self):
        # A login that expired for a night would otherwise fill the log with one line per session and minute.
        self.answers([1, "TITLE-FAILED L: X cse_1: timed out"], [1, "TITLE-FAILED L: X cse_1: HTTP 401"],
                     [1, "TITLE-FAILED L: X cse_1: HTTP 401\nTITLE-FAILED L: Y cse_2: HTTP 401"],
                     [0, ""], [1, "TITLE-FAILED L: X cse_1: HTTP 500"], [1, "Traceback: boom 1"], [1, "Traceback: boom 2"])
        log = self.run_watch(7, "-TitleSweepSec", "0")
        self.assertEqual(7, len(self.sweeps()), "a failure does not stop the rounds")
        self.assertEqual(["WARN TITLE-FAILED L: X cse_1: timed out", "WARN TITLE-FAILED L: Y cse_2: HTTP 401",
                          "WARN TITLE-FAILED L: X cse_1: HTTP 500", "WARN title sweep failed (exit 1): Traceback: boom 1"],
                         self.title_lines(log))

    # protects: Edge
    def test_an_older_dev_kit_without_the_script_is_skipped_silently(self):
        (self.dev_scripts / "title_count.py").unlink()
        self.assertEqual([], self.title_lines(self.run_watch(2, "-TitleSweepSec", "0")))

    # protects: Rule
    def test_a_test_run_with_no_api_of_its_own_never_sweeps(self):
        # The other watcher tests copy the real title_count.py; a sweep there would change the owner's real titles.
        self.api = None
        self.answers([0, ""])
        self.run_watch(2, "-TitleSweepSec", "0")
        self.assertEqual([], self.sweeps())


if __name__ == "__main__":
    unittest.main()
