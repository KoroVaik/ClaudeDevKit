import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "no-dated-quotes.py"
SPEC = importlib.util.spec_from_file_location("no_dated_quotes", SCRIPT)
nq = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nq)

QUOTE = "- Keep it short.\n  Why: owner, 2026-12-11: «нащо це дублювати і забувати\n  контекст».\n"
REPO = "C:/r/Repo/"


def edit(path, old, new):
    return {"tool_name": "Edit", "tool_input": {"file_path": path, "old_string": old, "new_string": new}}


class WordsFromValuesTests(unittest.TestCase):
    # Rule: the hook is neutral; the user's own `Why:` and person words come from the values.
    UK = "- Тримай коротко.\n  Чому: власник, 2026-12-11: «нащо це дублювати і забувати».\n"
    PATH = REPO + "plugins/dev-kit/skills/manager/SKILL.md"

    def tearDown(self):
        nq.configure()

    def test_user_words_only_with_the_user_values(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import owner_values
        owner_values.use_neutral(self)
        nq.configure()
        self.assertIsNone(nq.refusal(edit(self.PATH, "", self.UK)))
        self.assertIn("commit message", nq.refusal(edit(self.PATH, "- Keep it short.\n", QUOTE)))
        owner_values.use_owner(self)
        nq.configure()
        self.assertIn("commit message", nq.refusal(edit(self.PATH, "", self.UK)))


class RefusalTests(unittest.TestCase):
    def test_a_new_quote_in_a_skill_is_refused(self):
        # Rule: a dated owner quote goes to the commit message, not into a rule file.
        reason = nq.refusal(edit(REPO + "plugins/dev-kit/skills/manager/SKILL.md", "- Keep it short.\n", QUOTE))
        self.assertIn("commit message", reason)

    def test_plans_and_feature_files_keep_quotes(self):
        # Rule: plans and feature files need the owner's words.
        for path in ("plans/discuss-x.md", "docs/features/x.md", "PROGRESS.md", "IDEAS.md"):
            self.assertIsNone(nq.refusal(edit(REPO + path, "", QUOTE)), path)

    def test_an_edit_that_keeps_an_existing_quote_passes(self):
        # Edge: rewording next to an old quote must not be refused for the quote already there.
        old = "- Keep it.\n" + QUOTE[len("- Keep it short.\n"):]
        self.assertIsNone(nq.refusal(edit(REPO + "CLAUDE.md", old, "- Keep it brief.\n" + QUOTE[len("- Keep it short.\n"):])))

    def test_rule_files_and_others(self):
        # Edge: which paths count as rule files.
        home = "C:/Users/u"
        rules = [REPO + "CLAUDE.md", REPO + ".claude/dev-kit.md", REPO + "plugins/dev-kit/agents/coder.md",
                 REPO + "plugins/dev-kit/base-rules.md", home + "/.claude/docs/plans.md", home + "/.claude/CLAUDE.md",
                 home + "/x/.claude/worktrees/w/plugins/a/skills/s/SKILL.md"]
        others = [REPO + "plugins/dev-kit/README.md", REPO + "plugins/dev-kit/claude-facts.md", REPO + "docs/tech/x.md",
                  home + "/.claude/jobs/a/tmp/brief.md", home + "/.claude/projects/p/memory/x.md",
                  home + "/x/.claude/worktrees/w/plans/p.md"]
        for path in rules:
            self.assertTrue(nq.is_rule_file(path, home), path)
        for path in others:
            self.assertFalse(nq.is_rule_file(path, home), path)


class HookTests(unittest.TestCase):
    def run_hook(self, call, setting):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".claude").mkdir()
            if setting is not None:
                (Path(tmp) / ".claude" / "agent-kit.json").write_text(json.dumps({"dated_quotes_check": setting}),
                                                                      encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
            env.update({"USERPROFILE": tmp, "HOME": tmp})
            done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=json.dumps(call).encode("utf-8"),
                                  capture_output=True, timeout=30, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.decode("utf-8")

    def test_on_only_when_the_setting_is_true(self):
        # Rule: off by default while the rule-editing convention still asks for quotes.
        call = edit(REPO + "CLAUDE.md", "", QUOTE)
        self.assertEqual(self.run_hook(call, None), "")
        self.assertEqual(self.run_hook(call, False), "")
        out = json.loads(self.run_hook(call, True))["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
