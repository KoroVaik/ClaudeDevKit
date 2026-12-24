import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
SCRIPT = PLUGIN / "hooks" / "lead-mail-inject.py"
sys.path.insert(0, str(PLUGIN / "scripts"))
import dev_kit_state  # noqa: E402
import session_mailbox  # noqa: E402

LEAD_ID = "22222222-aaaa-bbbb-cccc-000000000002"


class LeadMailInjectTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.project = tmp / "project"
        self.project.mkdir()
        self.env = {**os.environ, "DEV_KIT_STATE_DIR": str(tmp / "state")}
        self.transcript = tmp / "t.jsonl"
        old = os.environ.get("DEV_KIT_STATE_DIR")
        os.environ["DEV_KIT_STATE_DIR"] = self.env["DEV_KIT_STATE_DIR"]
        self.addCleanup(lambda: os.environ.pop("DEV_KIT_STATE_DIR") if old is None
                        else os.environ.__setitem__("DEV_KIT_STATE_DIR", old))
        self.state = dev_kit_state.project_state_dir(str(self.project))

    def title(self, name):
        self.transcript.write_text(json.dumps({"type": "custom-title", "customTitle": name}) + "\n", encoding="utf-8")

    def letter(self, text="ГОТОВО - зроблено, гілка c/x"):
        session_mailbox.store(self.state, session_mailbox.new_letter(
            time.time(), "M: Task", "m1", "L: Proj", LEAD_ID, text.split()[0], text))

    def run_hook(self):
        payload = {"session_id": LEAD_ID, "cwd": str(self.project), "transcript_path": str(self.transcript)}
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(payload).encode("utf-8"),
                                capture_output=True, env=self.env)
        self.assertEqual(0, result.returncode, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode("utf-8")

    def test_lead_gets_waiting_letter_and_it_stays_unread(self):
        self.title("L: Proj")
        self.letter()
        data = json.loads(self.run_hook())["hookSpecificOutput"]
        self.assertEqual("UserPromptSubmit", data["hookEventName"])
        self.assertIn("ГОТОВО from «M: Task»", data["additionalContext"])
        self.assertIn("зроблено, гілка c/x", data["additionalContext"])
        self.assertEqual(1, len(session_mailbox.folders(self.state)[LEAD_ID]))  # not marked read

    def test_non_lead_gets_nothing(self):
        self.title("M: Task")
        self.letter()
        self.assertEqual("", self.run_hook())

    def test_lead_with_empty_mailbox_gets_nothing(self):
        self.title("L: Proj")
        self.assertEqual("", self.run_hook())

    def held(self, *rows, sid=LEAD_ID):
        (Path(self.state) / "limit-held.json").write_text(json.dumps({sid: list(rows)}), encoding="utf-8")

    def shown(self):
        return json.loads((Path(self.state) / "limit-shown.json").read_text(encoding="utf-8"))

    # protects: Rule
    def test_held_limit_line_is_shown_once_and_noted(self):
        self.title("L: Proj")
        row = {"id": "week|99|95", "text": "ЛІМІТ: тижневий 95%", "until": time.time() + 3600}
        self.held(row)
        text = json.loads(self.run_hook())["hookSpecificOutput"]["additionalContext"]
        self.assertIn("ЛІМІТ: тижневий 95%", text)
        self.assertNotIn("mail read", text)  # no letters: no mailbox hint
        self.assertEqual({LEAD_ID: ["week|99|95"]}, self.shown())
        self.assertEqual("", self.run_hook())
        self.held({"id": "week|99|back", "text": "ЛІМІТ: оновився", "until": 0})
        self.assertIn("оновився", self.run_hook())
        self.assertEqual({LEAD_ID: ["week|99|back"]}, self.shown())  # an id no longer held is dropped

    # protects: Regression
    def test_during_the_full_stop_a_limit_line_waits(self):
        self.title("L: Proj")
        self.held({"id": "week|99|back", "text": "x", "until": 0})
        stop = Path(self.env["DEV_KIT_STATE_DIR"]) / "autostart-stop.json"
        stop.write_text(json.dumps({"since": 1, "until": None, "keep": []}), encoding="utf-8")
        self.assertEqual("", self.run_hook())
        stop.unlink()
        self.assertIn("x", self.run_hook())

    # protects: Rule - the pause holds this prompt, so a line shown on it would be lost
    def test_on_a_prompt_held_by_the_pause_nothing_is_shown(self):
        self.title("L: Proj")
        self.letter()
        self.held({"id": "week|99|back", "text": "x", "until": 0})
        claude = self.project.parent / "claude"
        (claude / "pc-kit").mkdir(parents=True)
        (claude / "pc-kit" / "wake-state.json").write_text("{}", encoding="utf-8")
        self.env["AUTOSTART_CLAUDE_DIR"] = str(claude)
        (Path(self.state) / "handoff.json").write_text(json.dumps(
            {"file": "h.md", "paused": True, "paused_at": 1, "session": LEAD_ID}), encoding="utf-8")
        self.assertEqual("", self.run_hook())
        self.assertFalse((Path(self.state) / "limit-shown.json").exists())
        (claude / "pc-kit" / "hold").write_text("", encoding="utf-8")  # no move now: the prompt passes
        self.assertIn("ГОТОВО from", self.run_hook())

    # protects: Edge
    def test_limit_line_past_its_reset_of_another_session_or_for_a_non_lead_is_not_shown(self):
        self.title("L: Proj")
        self.held({"id": "week|9|95", "text": "old", "until": time.time() - 5})
        self.assertEqual("", self.run_hook())
        self.held({"id": "week|9|back", "text": "x", "until": 0}, sid="other")
        self.assertEqual("", self.run_hook())
        self.held({"id": "week|9|back", "text": "x", "until": 0})
        self.title("M: Task")
        self.assertEqual("", self.run_hook())

    def test_bad_input_is_silent(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], input=b"not json", capture_output=True, env=self.env)
        self.assertEqual((0, b""), (result.returncode, result.stdout))


if __name__ == "__main__":
    unittest.main()
