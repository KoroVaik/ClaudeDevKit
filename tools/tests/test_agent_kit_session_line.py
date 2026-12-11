import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit"
SCRIPT = PLUGIN / "hooks" / "session-line.py"
SPEC = importlib.util.spec_from_file_location("agent_kit_settings", PLUGIN / "scripts" / "agent_kit_settings.py")
settings = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(settings)


class AgentKitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.project = Path(tmp.name) / "project"
        (self.home / ".claude").mkdir(parents=True)
        (self.project / ".claude").mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        self.env.update({"USERPROFILE": str(self.home), "HOME": str(self.home)})

    def write(self, folder, data):
        text = data if isinstance(data, str) else json.dumps(data)
        (folder / ".claude" / "agent-kit.json").write_text(text, encoding="utf-8")

    def run_hook(self, event, source=None):
        call = {"hook_event_name": event, "cwd": str(self.project)}
        if source:
            call["source"] = source
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call).encode("utf-8"),
                                capture_output=True, timeout=30, env=self.env)
        self.assertEqual(0, result.returncode)
        out = result.stdout.decode("utf-8")
        if not out:
            return ""
        hook = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(event, hook["hookEventName"])
        return hook["additionalContext"]

    def load(self):
        code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import agent_kit_settings as s; "
                "print(json.dumps(s.load(sys.argv[2])))")
        result = subprocess.run([sys.executable, "-c", code, str(PLUGIN / "scripts"), str(self.project)],
                                capture_output=True, timeout=30, env=self.env)
        return json.loads(result.stdout.decode("utf-8"))

    def test_project_file_wins_over_user_file_over_defaults(self):  # Rule
        self.write(self.home, {"commit": "ask", "push": "ask", "scripts_folder": "~/Run"})
        self.write(self.project, {"commit": "self"})
        self.assertEqual({"commit": "self", "push": "ask", "scripts_folder": "~/Run", "process_mistakes_doc": None,
                          "skip_title_prefixes": [], "long_commands": [], "dated_quotes_check": False}, self.load())

    def values(self):
        code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import agent_kit_values as v; "
                "print(json.dumps(v.load(sys.argv[2])['caps']))")
        env = {k: v for k, v in self.env.items() if k != "DEV_KIT_OVERRIDES"}
        result = subprocess.run([sys.executable, "-c", code, str(PLUGIN / "scripts"), str(self.project)],
                                capture_output=True, timeout=30, env=env)
        return json.loads(result.stdout.decode("utf-8"))

    def test_values_fall_back_to_dev_kit_overrides_until_the_user_file_has_values(self):  # Rule
        # The owner's caps lived in dev-kit's overrides.json before the move: they hold until agent-kit.json has values.
        (self.home / ".claude" / "dev-kit").mkdir()
        (self.home / ".claude" / "dev-kit" / "overrides.json").write_text(
            json.dumps({"caps": {"item_words": 15}}), encoding="utf-8")
        self.assertEqual((15, 7), (self.values()["item_words"], self.values()["list_items"]))
        self.write(self.home, {"values": {"caps": {"item_words": 12}}})
        self.assertEqual(12, self.values()["item_words"])
        self.write(self.project, {"values": {"caps": {"list_items": 3}}})
        self.assertEqual((12, 3), (self.values()["item_words"], self.values()["list_items"]))

    def test_bad_json_or_values_leave_that_file_out(self):  # Edge
        self.write(self.home, {"commit": "rules", "push": "never"})
        self.write(self.project, "{not json")
        merged = self.load()
        self.assertEqual(("rules", None, "~/Desktop/Claude"),
                         (merged["commit"], merged["push"], merged["scripts_folder"]))

    def test_unset_asks_the_setup_on_every_session_source(self):  # Flow
        self.write(self.home, {"commit": "self"})
        for source in ("startup", "resume", "clear", "compact"):
            text = self.run_hook("SessionStart", source)
            self.assertIn("ask the user once", text, source)
            self.assertIn(".claude/agent-kit.json", text)
            self.assertFalse(text.startswith("agent-kit: commit by yourself"), source)

    def test_set_values_give_the_resolved_line(self):  # Flow
        self.write(self.project, {"commit": "self", "push": "rules"})
        text = self.run_hook("SessionStart", "compact")
        self.assertIn("commit by yourself", text)
        self.assertIn("push as your git rules say", text)
        self.assertNotIn("ask the user once", text)
        self.assertEqual(sys.platform == "win32", "script files in" in text)

    def test_helper_never_gets_the_setup_question(self):  # Rule
        self.write(self.project, {"commit": "ask"})
        text = self.run_hook("SubagentStart")
        self.assertIn("ask the user before a commit", text)
        self.assertNotIn("ask the user once", text)
        self.write(self.project, {})
        self.write(self.home, {"scripts_folder": ""})
        text = self.run_hook("SubagentStart")
        self.assertNotIn("ask the user once", text)

    def test_resolved_line_without_folder_off_windows(self):  # Edge
        hook = importlib.util.spec_from_file_location("session_line", SCRIPT)
        module = importlib.util.module_from_spec(hook)
        hook.loader.exec_module(module)
        values = dict(settings.DEFAULTS)
        self.assertEqual("", module.line(values, "SubagentStart", False))
        values.update(commit="self", push="ask")
        self.assertEqual("agent-kit: commit by yourself; ask the user before a push.",
                         module.line(values, "SessionStart", False))

    def test_broken_input_is_silent(self):  # Edge
        result = subprocess.run([sys.executable, str(SCRIPT)], input=b"not json", capture_output=True, timeout=30,
                                env=self.env)
        self.assertEqual((0, b""), (result.returncode, result.stdout))


if __name__ == "__main__":
    unittest.main()
