"""The PostToolUse hook on a helper launch (plugins/agent-kit/hooks/launch-line-once.py), run as the host runs it."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit"
HOOK = PLUGIN / "hooks" / "launch-line-once.py"


class LaunchLineOnceTests(unittest.TestCase):
    def run_hook(self, raw=None, **call):
        call = {"hook_event_name": "PostToolUse", "tool_name": "Agent",
                "tool_response": {"isAsync": True, "status": "async_launched"}, **call}
        done = subprocess.run([sys.executable, "-I", str(HOOK)], input=raw or json.dumps(call).encode(),
                              capture_output=True, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        return json.loads(done.stdout) if done.stdout else None

    def test_background_launch_gets_the_note_and_never_a_block(self):
        # Flow: the host asks for visible output after the launch, and the owner read the same helper twice.
        out = self.run_hook()
        self.assertEqual(list(out), ["hookSpecificOutput"])
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIn("never write a status line", out["hookSpecificOutput"]["additionalContext"])

    def test_other_calls_get_nothing(self):
        # Edge: a finished helper's report is followed by real text; a helper has no reader of launch lines.
        self.assertIsNone(self.run_hook(tool_response={"status": "completed"}))
        self.assertIsNone(self.run_hook(tool_response="text"))
        self.assertIsNone(self.run_hook(agent_id="a1"))
        self.assertIsNone(self.run_hook(raw=b"not json"))

    def test_hook_is_registered(self):
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
        self.assertTrue(any(group["matcher"] == "Agent" and "launch-line-once.py" in hook["command"]
                            for group in hooks for hook in group["hooks"]))


if __name__ == "__main__":
    unittest.main()
