"""The first front-end edit of an item with no «Беру айтем» gets one reminder (hooks/design-start.py)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "hooks" / "design-start.py"
OWNER = {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "Прибери рамку"}}
LEAD = {"type": "user", "origin": {"kind": "peer"}, "message": {"role": "user", "content": "ВКАЗІВКА - далі"}}
HEREDOC = "python -I - <<'E'\np='src/a.css'; s=open(p).read()\nopen(p,'w').write(s)\nE"


def tool(name, data, call_id="t0"):
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": call_id, "name": name, "input": data}]}}


def label(caption):
    return tool("SendUserFile", {"files": ["a.png"], "caption": caption})


EDIT = tool("Edit", {"file_path": "C:/p/src/a.css"})
TAKEN, FIXED = label("Беру айтем: рамка зайва. Приберу"), label("Пофіксив: рамки немає")


class DesignStart(unittest.TestCase):
    def run_hook(self, *entries, title="Design: Екрани", name="Edit", data=None, raw=None, **call):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.jsonl"
            lines = [{"type": "custom-title", "customTitle": title}, *entries]
            path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in lines), encoding="utf-8")
            call = {"transcript_path": str(path), "tool_name": name, "tool_use_id": "now",
                    "tool_input": data or {"file_path": "C:/p/src/a.css"}, **call}
            done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], capture_output=True, timeout=30,
                                  input=raw if raw is not None else json.dumps(call).encode("utf-8"))
        self.assertEqual(done.returncode, 0, done.stderr)
        if not done.stdout.strip():
            return None
        out = json.loads(done.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", out)  # never blocks
        return out["additionalContext"]

    def test_first_edit_without_a_start_message(self):
        self.assertIn("«Беру айтем»", self.run_hook(OWNER))
        self.assertIsNotNone(self.run_hook(OWNER, tool("Edit", {"file_path": "a.css"}, "now")))  # the call itself is in
        self.assertIsNotNone(self.run_hook(OWNER, tool("Edit", {"file_path": "a.css"}, "now"), EDIT))  # two at once
        self.assertIsNotNone(self.run_hook(OWNER, TAKEN, EDIT, FIXED, OWNER))  # the next item
        self.assertIsNotNone(self.run_hook(OWNER, TAKEN, EDIT, FIXED))  # the next item in the same turn
        self.assertIsNotNone(self.run_hook(label("Наступний айтем: плаский екран"), OWNER))

    def test_taken_item_gets_none(self):
        self.assertIsNone(self.run_hook(OWNER, TAKEN))
        self.assertIsNone(self.run_hook(OWNER, TAKEN, EDIT, OWNER, OWNER))

    def test_one_reminder_per_item(self):
        self.assertIsNone(self.run_hook(OWNER, EDIT))
        self.assertIsNone(self.run_hook(OWNER, EDIT, LEAD))
        self.assertIsNone(self.run_hook(OWNER, EDIT, OWNER))  # he tunes what was just changed
        self.assertIsNotNone(self.run_hook(OWNER, EDIT, OWNER, OWNER))  # a talk with no edit between: a new item

    def test_what_counts_as_an_edit(self):
        for command in (HEREDOC, "sed -i 's/a;b/c/' src/App.tsx", "cat > src/a.ts <<'E'\nx\nE"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.run_hook(OWNER, name="Bash", data={"command": command}))
        for command in ("sed -n 1,9p src/App.tsx", "git commit -qam x", "sed -i 's/a/b/' shot.json; sed -n 1,9p App.tsx",
                        "npx vitest run a.test.ts 2>&1 | tail", "cat > notes.md <<'E'\nx\nE"):
            with self.subTest(command=command):
                self.assertIsNone(self.run_hook(OWNER, name="Bash", data={"command": command}))
        self.assertIsNotNone(self.run_hook(OWNER, name="Write", data={"file_path": "C:/t/fix.py", "content": HEREDOC}))
        self.assertIsNotNone(self.run_hook(OWNER, data={"file_path": "C:/p/.claude/worktrees/d/src/a.css"}))
        for path in ("C:/p/notes.md", "C:/u/.claude/jobs/1/tmp/a.css"):
            self.assertIsNone(self.run_hook(OWNER, data={"file_path": path}))

    def test_others_and_errors_pass(self):
        for title in ("L: Zhratva", "M: Design", "Discuss: Design: екрани", ""):
            self.assertIsNone(self.run_hook(OWNER, title=title))
        self.assertIsNone(self.run_hook(OWNER, agent_id="a1"))
        self.assertIsNone(self.run_hook(raw=b"not json"))
        self.assertIsNone(self.run_hook(OWNER, transcript_path="missing.jsonl"))


if __name__ == "__main__":
    unittest.main()
