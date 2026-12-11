import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "noop-commands.py"
SPEC = importlib.util.spec_from_file_location("noop_commands", SCRIPT)
nc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nc)


class NoopTests(unittest.TestCase):
    def test_noops_are_refused(self):
        for command in (":", "true", "echo", "echo ''", 'echo ""', ": ; true", "true && :", "  :\n", "Write-Output ''",
                        "$null", "exit 0", "TRUE"):
            self.assertTrue(nc.is_noop(command), command)

    def test_real_commands_pass(self):
        for command in ("", "echo hi", "true || rm x", "git status", ": > file.txt", "echo $X", "sleep 1; true",
                        "python x.py && true", "Write-Output 'done'"):
            self.assertFalse(nc.is_noop(command), command)

    def run_hook(self, payload):
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(payload).encode("utf-8"),
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0)
        return result.stdout.decode("utf-8")

    def test_hook_denies_noop(self):
        out = json.loads(self.run_hook({"tool_name": "Bash", "tool_input": {"command": ":"}}))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("finish your reply", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_hook_passes_real_and_broken_input(self):
        self.assertEqual(self.run_hook({"tool_name": "Bash", "tool_input": {"command": "git log"}}), "")
        self.assertEqual(self.run_hook({"tool_name": "Bash"}), "")


if __name__ == "__main__":
    unittest.main()
