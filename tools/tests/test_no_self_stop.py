"""stop-servers.ps1 never stops the session that runs it (plugins/pc-kit/rules/hub.md, "Servers"): a background session or a Remote
Control server in the caller's process chain makes it refuse, -Force included; -Restart never skips the busy check.
Uses a fake `claude` on PATH and a temp USERPROFILE; never stops, starts or restarts a real server or session."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS = ROOT / "plugins" / "pc-kit" / "scripts"
LIB = SCRIPTS / "self-stop-lib.ps1"
STOP = SCRIPTS / "stop-servers.ps1"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")


def ps(script):
    out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                          f". '{LIB}'; {script}"], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise AssertionError(out.stderr)
    return out.stdout.strip()


def chain(*rows):
    return "@(" + ",".join(f"[pscustomobject]@{{ ProcessId = {p}; CommandLine = '{c}' }}" for p, c in rows) + ")"


def sessions(*rows):
    return "@(" + ",".join(f"[pscustomobject]@{{ kind = '{k}'; pid = {p}; name = '{n}' }}" for k, p, n in rows) + ")"


@unittest.skipUnless(POWERSHELL, "Windows PowerShell needed")
class SelfStopHitsTest(unittest.TestCase):
    def test_background_session_in_chain_is_a_hit(self):
        got = ps(f"Get-SelfStopHits {chain((10, 'pwsh'), (20, 'claude.exe --bg'))} "
                 f"{sessions(('background', 20, 'L: X'), ('background', 99, 'L: Y'))}")
        self.assertIn("L: X", got)
        self.assertNotIn("L: Y", got)

    def test_remote_control_server_in_chain_is_a_hit(self):
        got = ps(f"Get-SelfStopHits {chain((10, 'pwsh'), (30, 'claude.exe remote-control --name PC'))} @()")
        self.assertIn("Remote Control server (pid 30)", got)

    def test_lead_flag_alone_and_interactive_session_are_not_hits(self):
        got = ps(f"Get-SelfStopHits {chain((10, 'pwsh'), (20, 'claude.exe --remote-control'))} "
                 f"{sessions(('interactive', 20, 'M: Talk'))}")
        self.assertEqual(got, "")


@unittest.skipUnless(POWERSHELL, "Windows PowerShell needed")
class StopScriptRefusesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        # The test process is an ancestor of the powershell that runs the script: list it as a background lead.
        (self.tmp / "agents.json").write_text(json.dumps(
            [{"kind": "background", "pid": os.getpid(), "name": "L: Fake", "status": "busy", "cwd": str(self.tmp)}]))
        (self.tmp / "fake_claude.py").write_text(
            "import pathlib, sys\nprint((pathlib.Path(__file__).parent / 'agents.json').read_text())\n")
        (self.tmp / "claude.cmd").write_text(f'@"{shutil.which("python") or "python"}" "%~dp0fake_claude.py" %*\n')

    def run_stop(self, *args):
        env = dict(os.environ, PATH=f"{self.tmp};{os.environ['PATH']}", USERPROFILE=str(self.tmp))
        return subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(STOP), *args],
                              capture_output=True, text=True, timeout=120, env=env)

    def assert_refused(self, out):
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("Refused", out.stdout)
        self.assertIn("L: Fake", out.stdout)
        self.assertFalse((self.tmp / ".claude" / "pc-kit" / "hold").exists())

    def test_refused(self):
        self.assert_refused(self.run_stop())

    def test_refused_with_force(self):
        self.assert_refused(self.run_stop("-Force"))

    def test_restart_with_force_refused(self):
        out = self.run_stop("-Restart", "-Force")
        self.assertEqual(out.returncode, 1)
        self.assertIn("never skips the busy check", out.stdout)


if __name__ == "__main__":
    unittest.main()
