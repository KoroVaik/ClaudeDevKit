"""The pc-kit state folder (plugins/pc-kit/scripts/state-lib.ps1, Get-PcKitStateDir): the old ~/.claude/pult of the
plugin's former name is moved to ~/.claude/pc-kit once, so no log, hold file or wake state is lost; a move that fails
keeps the old folder in use. Dot-sources state-lib.ps1 in Windows PowerShell with a throwaway home folder."""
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
        self.old = self.home / ".claude" / "pult"
        self.new = self.home / ".claude" / "pc-kit"

    def state_dir(self):
        out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                              f". '{LIB}'; Get-PcKitStateDir '{self.home}'"],
                             check=True, capture_output=True, text=True, timeout=60)
        return Path(out.stdout.strip())

    # protects: Flow (the change-over keeps the watcher's state)
    def test_old_folder_is_moved_once_with_its_files(self):
        (self.old / "logs").mkdir(parents=True)
        (self.old / "logs" / "servers.log").write_text("old line\n", encoding="utf-8")
        self.assertEqual(self.new, self.state_dir())
        self.assertFalse(self.old.exists())
        self.assertEqual("old line\n", (self.new / "logs" / "servers.log").read_text(encoding="utf-8"))
        self.old.mkdir()  # an old folder made again later is left alone
        self.assertEqual(self.new, self.state_dir())
        self.assertTrue(self.old.exists())

    # protects: Edge (the old watcher still holds its log open)
    def test_failed_move_keeps_the_old_folder_and_tries_again(self):
        self.old.mkdir(parents=True)
        held = open(self.old / "servers.log", "w", encoding="utf-8")
        try:
            self.assertEqual(self.old, self.state_dir())
            self.assertFalse(self.new.exists())
        finally:
            held.close()
        self.assertEqual(self.new, self.state_dir())
        self.assertTrue((self.new / "servers.log").exists())


if __name__ == "__main__":
    unittest.main()
