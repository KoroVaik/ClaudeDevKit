"""The PreToolUse hook that wants a line of text over a single picture (plugins/agent-kit/hooks/picture-text.py), run as
the host runs it."""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "picture-text.py"
NOTICE = {"type": "user", "message": {"content": "<task-notification> done"}}
GREY = "$\\color{5F6875}{\\small\\textsf{Перевірка (1 хв)}}$"


def row(part, message="m1"):
    part = {"type": "text", "text": part} if isinstance(part, str) else part
    return {"type": "assistant", "message": {"id": message, "content": [part]}}


def send(call_id="own", caption="*[Кадр (похмуро)]*", name="a.png"):
    return {"type": "tool_use", "id": call_id, "name": "SendUserFile", "input": {"files": [name], "caption": caption}}


def result(text="ok", error=False):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "content": text, "is_error": error}]}}


class PictureTextTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = self.tmp / "t.jsonl"

    def write(self, *entries):
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.writelines(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries)

    def reason(self, *entries, call=None, **extra):
        self.write(*entries)
        call = call or send()
        payload = {"tool_name": call["name"], "tool_input": call["input"], "tool_use_id": call["id"],
                   "transcript_path": str(self.path), "cwd": str(self.tmp), **extra}
        done = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload).encode(), capture_output=True, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if done.stdout else ""

    def test_a_lone_picture_with_no_text_is_refused_once(self):
        first = self.reason(row("Стара відповідь."), NOTICE, row({"type": "tool_use", "id": "x", "name": "Bash", "input": {}}),
                            result(), row(GREY), row(send()))
        self.assertIn("at most 90 characters", first)
        again = send("again")
        self.assertEqual(self.reason(result(first, True), row(again, "m2"), call=again), "")

    def test_a_text_over_the_picture_lets_it_go(self):
        summary = {"type": "user", "isCompactSummary": True, "message": {"content": "Summary"}}  # a compact in mid-turn
        self.assertEqual(self.reason(NOTICE, row("**Раджу:** Shutter Island."), summary, row(send())), "")

    def test_a_set_needs_no_text_also_when_its_second_call_is_written_later(self):
        self.write(NOTICE, row(send()))

        def later():
            time.sleep(1.2)
            self.write(row(send("two")))
        thread = threading.Thread(target=later)
        thread.start()
        self.assertEqual(self.reason(), "")
        thread.join()

    def test_a_numbered_caption_a_helper_and_another_file_go(self):
        numbered, page = send(caption="*[2. Варіант]*"), send(name="a.html")
        self.assertEqual(self.reason(NOTICE, row(numbered), call=numbered), "")
        self.assertEqual(self.reason(call=page), "")
        self.assertEqual(self.reason(agent_id="h"), "")

    def test_a_call_not_yet_in_the_transcript_goes(self):
        self.assertEqual(self.reason(NOTICE), "")


if __name__ == "__main__":
    unittest.main()
