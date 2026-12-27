"""A custom compact keeps the session's chat in the Claude app: the stop after the /clear waits until the session has its
app link again (plugins/pc-kit/scripts/resume-lib.ps1, Wait-LinkBack). Dot-sources it in Windows PowerShell; starts no session."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent.parent / "plugins" / "pc-kit" / "scripts" / "resume-lib.ps1"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
OLD, NEW = "0bf62d3e-513a-4a2e-8e5b-7af818d6a123", "1cf62d3e-513a-4a2e-8e5b-7af818d6a124"


@unittest.skipUnless(POWERSHELL, "Windows PowerShell needed")
class WaitLinkBackTest(unittest.TestCase):
    def run_wait(self, files, bridge="cse_1"):
        with tempfile.TemporaryDirectory() as tmp:
            job, sessions = Path(tmp, "jobs", "0bf62d3e"), Path(tmp, "sessions")
            job.mkdir(parents=True)
            sessions.mkdir()
            (job / "state.json").write_text(json.dumps(
                {"sessionId": OLD, "resumeSessionId": NEW, "linkScanPath": f"C:\\p\\{NEW}.jsonl"}), encoding="utf-8")
            for pid, data in files.items():
                (sessions / f"{pid}.json").write_text(json.dumps(data), encoding="utf-8")
            out = subprocess.run(
                [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                 f". '{LIB}'; Wait-LinkBack '{OLD}' '{bridge}' -MaxSec 1 -SettleMs 0"],
                capture_output=True, text=True, timeout=60,
                env={**os.environ, "DEV_KIT_JOBS_DIR": str(job.parent), "DEV_KIT_CLI_SESSIONS_DIR": str(sessions)})
            self.assertEqual(out.stderr, "")
            return out.stdout.strip()

    # protects: Bug
    def test_only_the_link_of_the_new_process_counts(self):
        # The process file from before the /clear still holds the link; taking it for the new one stops the session too early.
        stale = {"sessionId": OLD, "bridgeSessionId": "session_1"}
        self.assertEqual(self.run_wait({1: stale, 2: {"sessionId": NEW}}), "False")
        self.assertEqual(self.run_wait({1: stale, 2: {"sessionId": NEW, "bridgeSessionId": "session_1"}}), "True")

    # protects: Edge
    def test_a_session_with_no_link_is_not_waited_for(self):
        self.assertEqual(self.run_wait({}, bridge=""), "True")


if __name__ == "__main__":
    unittest.main()
