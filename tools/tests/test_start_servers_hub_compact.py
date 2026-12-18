"""start-servers.ps1 (plugins/pc-kit/scripts/start-servers.ps1): only the hub server (PC Service) starts with a small
auto compact window, so Claude Code's own auto compact keeps PC Service short
(docs/features/catch-wasted-work.md, "Moving by a custom compact")."""
import re
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent.parent / "plugins" / "pc-kit" / "scripts" / "start-servers.ps1"


class HubCompactWindowTest(unittest.TestCase):
    def test_only_the_hub_server_gets_the_window(self):
        text = SCRIPT.read_text(encoding="utf-8")
        lines = [ln.strip() for ln in text.splitlines() if "CLAUDE_CODE_AUTO_COMPACT_WINDOW" in ln and not ln.strip().startswith("#")]
        self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith("if ($p.Hub) {"), lines[0])
        self.assertIn("+ $cmd", lines[0])
        window = re.search(r"^\$HubCompactWindow = (\d+)", text, re.M)
        self.assertIsNotNone(window)
        # a fresh PC Service already holds about 87000 tokens; a window near that stops it with "Autocompact is thrashing"
        self.assertGreaterEqual(int(window.group(1)), 200000)
        # set right after the server command is built and before it is started
        build = text.index('$cmd = "claude remote-control')
        self.assertLess(build, text.index(lines[0]))
        self.assertLess(text.index(lines[0]), text.index("Start-Process powershell.exe -WindowStyle Hidden -WorkingDirectory $p.Path"))


if __name__ == "__main__":
    unittest.main()
