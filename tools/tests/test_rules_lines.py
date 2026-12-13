"""`rules-kit lines`: the chosen lines of a transcript, rendered as a packet shows them."""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent.parent / "plugins" / "rules-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import retro  # noqa: E402

ENTRIES = [
    {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "please fix the login"}},
    {"type": "assistant", "message": {"content": [{"type": "text", "text": "Fixing it. " + "x" * 600},
                                                  {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}},
    {"type": "user", "message": {"content": [{"type": "tool_result", "content": "a.txt", "is_error": True}]}},
    {"type": "system", "subtype": "noise"},
]


class LinesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        folder = root / "C--proj"
        folder.mkdir()
        self.path = folder / "abcd1234-0000.jsonl"
        self.path.write_text("\n".join(json.dumps(e) for e in ENTRIES) + "\nnot json\n", encoding="utf-8")
        patcher = mock.patch.dict(os.environ, {retro.PROJECTS_ENV: str(root)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def run_lines(self, name, spec, full=False):
        out = io.StringIO()
        code = retro.lines_command(name, spec, full=full, out=out)
        return code, out.getvalue()

    def test_range_and_single_by_session_id(self):
        code, text = self.run_lines("abcd1234", "1-3,5")
        self.assertEqual(code, 0)
        self.assertIn("L1 owner: please fix the login", text)
        self.assertIn("L2 agent: Fixing it.", text)
        self.assertIn('L2 call Bash: {"command": "ls"}', text)
        self.assertIn("L3 result ERROR: a.txt", text)
        self.assertIn("L5 (no entry)", text)
        self.assertNotIn("L4", text)

    def test_cut_and_full(self):
        _, cut = self.run_lines(str(self.path), "2")
        _, full = self.run_lines(str(self.path), "2", full=True)
        self.assertNotIn("x" * 600, cut)
        self.assertIn("x" * 600, full)

    def test_line_with_nothing_to_show(self):
        _, text = self.run_lines(str(self.path), "4")
        self.assertIn("L4 (system, nothing to show)", text)

    def test_bad_spec_and_unknown_session(self):
        self.assertEqual(self.run_lines("abcd1234", "5-2")[0], 2)
        self.assertEqual(self.run_lines("abcd1234", "x")[0], 2)
        self.assertEqual(self.run_lines("nosuch", "1")[0], 2)

    def test_cli(self):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(retro.main(["lines", "--transcript", "abcd", "--lines", "1"]), 0)
        self.assertIn("L1 owner:", out.getvalue())


if __name__ == "__main__":
    unittest.main()
