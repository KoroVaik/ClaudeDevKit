import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import self_push  # noqa: E402

SPEC = importlib.util.spec_from_file_location("self_push_hook", PLUGIN / "hooks" / "self-push.py")
hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook)


class SelfPushTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.folder = self.dir / "self-push"
        self.started = []

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def transcript(self, title):
        path = self.dir / "t.jsonl"
        path.write_text(json.dumps({"type": "custom-title", "customTitle": title}) + "\n", encoding="utf-8")
        return str(path)

    def call(self, event, title="Discuss: Меню", prompt="так"):
        payload = {"hook_event_name": event, "session_id": "abc-1", "transcript_path": self.transcript(title),
                   "prompt": prompt}
        return hook.handle(payload, self.folder, lambda folder, sid: self.started.append(sid))

    def test_stop_in_discussion_arms_and_starts_one_waiter(self):
        # Flow: a Discuss reply arms the wait with no tool call of the model; one waiter per session.
        self.assertEqual(self.call("Stop"), "armed+waiter")
        self.assertEqual(self_push.load(self.folder, "abc-1")["name"], "Discuss: Меню")
        self_push.set_waiter(self.folder, "abc-1", self_push.os.getpid())  # a live waiter
        self.assertEqual(self.call("Stop"), "armed")
        self.assertEqual(self.started, ["abc-1"])

    def test_other_sessions_are_not_armed(self):
        # Rule: only discussion sessions push the owner.
        for title in ("L: Proj", "M: Task", ""):
            self.assertEqual(self.call("Stop", title=title), "skip", title)
        self.assertIsNone(self_push.load(self.folder, "abc-1"))

    def test_owner_message_cancels_but_peer_and_wake_do_not(self):
        # Rule: only the owner's message cancels; the wake and a Lead message are not his.
        self.call("Stop")
        for prompt in (self_push.wake_text("Discuss: Меню"), "Another Claude session sent a message:\nВКАЗІВКА"):
            self.assertEqual(self.call("UserPromptSubmit", prompt=prompt), "skip")
        self.assertEqual(self.call("UserPromptSubmit"), "cleared")
        self.assertIsNone(self_push.load(self.folder, "abc-1"))

    def test_due_and_not_due(self):
        # Rule: the push is due 40 minutes after the last reply, not before.
        record = {"since": 1000.0, "pushed": False}
        self.assertEqual(self_push.state(record, 1000.0 + self_push.WAIT_SEC - 5), ("wait", 5.0))
        self.assertEqual(self_push.state(record, 1000.0 + self_push.WAIT_SEC)[0], "due")
        self.assertEqual(self_push.state(None, 0)[0], "gone")

    def test_waiter_sends_once_then_no_rearm(self):
        # Bug: the push turn's own Stop must not arm a new push every 40 minutes.
        self.call("Stop")
        since = self_push.load(self.folder, "abc-1")["since"]
        sent = []
        clock = iter([since + 10, since + self_push.WAIT_SEC + 1])
        result = self_push.wait(self.folder, "abc-1", sleep=lambda s: None, clock=lambda: next(clock),
                                sender=lambda name, text, folder: sent.append((name, text)) or True)
        self.assertEqual(result, "sent")
        self.assertEqual(len(sent), 1)
        self.assertIn("`чекаю на тебе`", sent[0][1])
        self.assertNotIn("Меню: чекаю", sent[0][1])
        self.assertEqual(self.call("Stop"), "armed")
        self.assertTrue(self_push.load(self.folder, "abc-1")["pushed"])

    def test_waiter_ends_when_owner_wrote(self):
        # Flow: an owner message before 40 minutes means no push.
        self.call("Stop")
        self.call("UserPromptSubmit")
        self.assertEqual(self_push.wait(self.folder, "abc-1", sleep=lambda s: None, clock=lambda: 0,
                                        sender=lambda *a: self.fail("sent")), "gone")


if __name__ == "__main__":
    unittest.main()
