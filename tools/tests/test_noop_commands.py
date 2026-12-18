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
        for command in ("", "echo hi", "true || rm x", "git status", ": > file.txt", "echo $X",
                        "python x.py && true", "Write-Output 'done'"):
            self.assertFalse(nc.is_noop(command), command)

    def test_a_bare_wait_is_refused(self):
        # Retro 2026-12-18: sessions polled with rows of these calls under the 60 s limit.
        for command in ("sleep 20", "sleep 45; echo", "sleep 15; echo ok", "sleep 1m", "Start-Sleep -Seconds 5",
                        "Start-Sleep 5; Write-Output 'still running'", "echo waiting", 'echo "waiting for the build"',
                        "echo чекаю", "sleep 1; true"):
            self.assertTrue(nc.is_bare_wait(command), command)

    def test_a_wait_with_a_check_passes(self):
        for command in ("", "echo hi", "sleep 5; git status", "sleep 5; cat out.txt", "sleep 5 && echo $X",
                        "echo waiting > state.txt", "echo waiters", "until test -f x; do sleep 2; done",
                        "sleep 2; echo $(date)"):
            self.assertFalse(nc.is_bare_wait(command), command)

    def test_hook_refuses_a_wait_only_in_the_foreground(self):
        out = json.loads(self.run_hook({"tool_name": "Bash", "tool_input": {"command": "sleep 20; echo ok"}}))
        self.assertIn("Monitor", out["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertEqual("", self.run_hook({"tool_name": "Bash", "tool_input": {"command": "sleep 60",
                                                                                 "run_in_background": True}}))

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
