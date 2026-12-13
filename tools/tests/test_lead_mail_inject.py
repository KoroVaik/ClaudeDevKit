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

    def test_bad_input_is_silent(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], input=b"not json", capture_output=True, env=self.env)
        self.assertEqual((0, b""), (result.returncode, result.stdout))


if __name__ == "__main__":
    unittest.main()
