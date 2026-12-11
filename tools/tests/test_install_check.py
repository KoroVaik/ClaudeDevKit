import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "scripts"
SCRIPT = SCRIPTS / "install_check.py"
_spec = importlib.util.spec_from_file_location("base_rules", SCRIPTS / "base_rules.py")
base_rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base_rules)


class BaseRulesTest(unittest.TestCase):
    def test_overrides_merge_deep_and_lists_replace(self):
        # Rule: a user's override of one cap keeps the other base caps; a list override replaces the base list.
        base = {"caps": {"item_words": 25, "list_items": 7}, "user_agents": ["a"]}
        merged = base_rules.merge(base, {"caps": {"item_words": 15}, "user_agents": ["b"]})
        self.assertEqual(merged, {"caps": {"item_words": 15, "list_items": 7}, "user_agents": ["b"]})

    def test_broken_overrides_fall_back_to_base(self):
        # Edge: a hand-edited overrides file with a typo must not break every hook; the base values hold.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "overrides.json"
            path.write_text("{", encoding="utf-8")
            old = os.environ.get(base_rules.OVERRIDES_ENV)
            os.environ[base_rules.OVERRIDES_ENV] = str(path)
            try:
                self.assertEqual(base_rules.load()["caps"]["item_words"], 25)
                self.assertIn("does not parse", base_rules.overrides_problem())
            finally:
                os.environ.pop(base_rules.OVERRIDES_ENV)
                if old is not None:
                    os.environ[base_rules.OVERRIDES_ENV] = old


class InstallCheckTest(unittest.TestCase):
    def run_hook(self, home, *args, call=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE_", "DEV_KIT_"))}
        env.update({"USERPROFILE": str(home), "HOME": str(home), "DEV_KIT_STATE_DIR": str(home / "state")})
        out = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT), *args],
                             input=json.dumps(call or {}).encode("utf-8"),
                             capture_output=True, timeout=30, env=env)
        return out.stdout.decode("utf-8")

    def test_missing_skill_is_named_and_check_due_until_marked(self):
        # Flow: a global rule citing a skill that does not exist is warned at session start; the model check
        # is asked once, until the session records it.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude").mkdir()
            (home / ".claude" / "CLAUDE.md").write_text("Use `dev-kit:no-such-skill` and `dev-kit:manager`.",
                                                       encoding="utf-8")
            text = json.loads(self.run_hook(home, "--hook"))["hookSpecificOutput"]["additionalContext"]
            self.assertIn("dev-kit:no-such-skill is no skill or agent", text)
            self.assertNotIn("dev-kit:manager", text)
            self.assertIn("dev-kit:rules-checker", text)
            self.run_hook(home, "--mark-checked")
            later = self.run_hook(home, "--hook")
            self.assertNotIn("rules-checker", later)
            self.assertIn("claude-facts.md", later)  # Rule: the pointer the global rules no longer carry, every session

    def test_a_change_to_the_users_agent_kit_settings_makes_the_check_due(self):
        # Rule: the user's values moved to ~/.claude/agent-kit.json; changing them asks for a rules check again.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude").mkdir()
            self.run_hook(home, "--mark-checked")
            self.assertNotIn("rules-checker", self.run_hook(home, "--hook"))
            (home / ".claude" / "agent-kit.json").write_text('{"values": {"caps": {"item_words": 15}}}',
                                                             encoding="utf-8")
            self.assertIn("rules-checker", self.run_hook(home, "--hook"))

    def test_warns_once_when_agent_kit_is_off(self):
        # Rule: dev-kit's moved hooks live in agent-kit; with agent-kit off in the merged settings the session is told.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude").mkdir()
            settings = home / ".claude" / "settings.json"
            settings.write_text(json.dumps({"enabledPlugins": {"dev-kit@korov-dev": True}}), encoding="utf-8")
            self.assertEqual(1, self.run_hook(home, "--hook").count("agent-kit plugin is not enabled"))
            settings.write_text(json.dumps({"enabledPlugins": {"agent-kit@korov-dev": True}}), encoding="utf-8")
            self.assertNotIn("agent-kit plugin is not enabled", self.run_hook(home, "--hook"))
            project = home / "project"
            (project / ".claude").mkdir(parents=True)
            (project / ".claude" / "settings.local.json").write_text(
                json.dumps({"enabledPlugins": {"agent-kit@korov-dev": False}}), encoding="utf-8")
            off = self.run_hook(home, "--hook", call={"cwd": str(project)})
            self.assertIn("agent-kit plugin is not enabled", off)


if __name__ == "__main__":
    unittest.main()
