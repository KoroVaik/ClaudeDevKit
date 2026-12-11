"""The PC Service server's own session is found for its app title (plugins/pc-kit/scripts/resume-lib.ps1,
Get-ServerBridgeId; start-servers.ps1, Sync-ServerTitle). Dot-sources resume-lib.ps1 in Windows PowerShell with
made-up process rows; starts nothing."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
LIB = ROOT / "plugins" / "pc-kit" / "scripts" / "resume-lib.ps1"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")

ROWS = r"""
function Row($id, $parent, $at, $cmd) {
    [pscustomobject]@{ ProcessId = $id; ParentProcessId = $parent; CreationDate = [datetime]$at; CommandLine = $cmd } }
$procs = @(
    (Row 10 1 '2026-12-05 00:00' 'claude.exe remote-control --continue --name "PC Service" --permission-mode bypassPermissions --remote-control-session-name-prefix "PC Service"'),
    (Row 12 10 '2026-12-05 00:05' 'claude.exe --print --sdk-url https://x/v1/code/sessions/cse_spawned --session-id cse_spawned --input-format stream-json'),
    (Row 11 10 '2026-12-05 00:01' 'claude.exe --print --sdk-url https://x/v1/code/sessions/cse_own01 --session-id cse_own01 --input-format stream-json'),
    (Row 20 1 '2026-12-05 00:00' 'claude.exe --resume x.jsonl --remote-control --name "L: X"'),
    (Row 21 20 '2026-12-05 00:01' 'claude.exe --print --session-id cse_lead')
)
"""


@unittest.skipUnless(POWERSHELL, "Windows PowerShell needed")
class ServerBridgeIdTest(unittest.TestCase):
    # protects: Rule
    def test_server_own_session_is_its_oldest_child(self):
        script = (f". '{LIB}'; {ROWS}; "
                  "'own=' + (Get-ServerBridgeId $procs 'PC Service'); "
                  "'pult=' + (Get-ServerBridgeId $procs 'Pult'); "
                  "'lead=' + (Get-ServerBridgeId $procs 'L: X')")
        out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.split(), ["own=session_own01", "pult=", "lead="])

    # protects: Rule
    def test_kept_service_session_wins_over_the_oldest_child(self):
        # A restarted spawn server brings its sessions back in any order (hooks/hub-rules.py keeps the id).
        script = (f". '{LIB}'; {ROWS}; "
                  "'kept=' + (Get-ServerBridgeId $procs 'PC Service' 'cse_spawned'); "
                  "'gone=' + (Get-ServerBridgeId $procs 'PC Service' 'cse_gone')")
        out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.split(), ["kept=session_spawned", "gone=session_own01"])


if __name__ == "__main__":
    unittest.main()
