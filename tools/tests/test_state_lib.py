"""The pc-kit state folder (plugins/pc-kit/scripts/state-lib.ps1, Get-PcKitStateDir). Dot-sources state-lib.ps1 in
Windows PowerShell with a throwaway home folder."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
LIB = ROOT / "plugins" / "pc-kit" / "scripts" / "state-lib.ps1"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "the pc-kit scripts run on Windows PowerShell")
class StateDirTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, True)

    def state_dir(self):
        out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                              f". '{LIB}'; Get-PcKitStateDir '{self.home}'"],
                             check=True, capture_output=True, text=True, timeout=60)
        return Path(out.stdout.strip())

    # protects: Rule (the watcher's logs, hold file and state have one home, whatever older folder lies beside it)
    def test_the_state_folder_is_pc_kit_and_nothing_is_moved(self):
        old = self.home / ".claude" / "pult"
        old.mkdir(parents=True)
        self.assertEqual(self.home / ".claude" / "pc-kit", self.state_dir())
        self.assertTrue(old.exists())


if __name__ == "__main__":
    unittest.main()
