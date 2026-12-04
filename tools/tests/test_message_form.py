import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "hooks" / "message-form.py"
SPEC = importlib.util.spec_from_file_location("message_form", SCRIPT)
mf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mf)


def run(tool_input):
    call = {"tool_name": "SendMessage", "tool_input": tool_input}
    done = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call, ensure_ascii=False).encode("utf-8"),
                          capture_output=True, check=True)
    out = done.stdout.decode("utf-8").strip()
    return json.loads(out) if out else None


class MessageFormTests(unittest.TestCase):
    def test_kinds_come_from_messages_md(self):
        words = mf.kinds()
        for word in ("ГОТОВО", "ЗАКРИТО", "ВЛАСНИК ВІДПОВІВ", "ДОРУЧЕННЯ", "ВКАЗІВКА"):
            self.assertIn(word, words)
        self.assertLess(words.index("ВЛАСНИК ВІДПОВІВ"), words.index("ГОТОВО"))

    def test_kind_word_with_text_passes(self):
        words = mf.kinds()
        self.assertIsNone(mf.problem("ГОТОВО - зроблено\nрезультат\nнічого", words))
        self.assertIsNone(mf.problem("ВЛАСНИК ВІДПОВІВ - «так»", words))
        self.assertIsNone(mf.problem("ЧЕКАЮ - мало пам'яті, повтор о 14:30", words))
        self.assertIsNone(mf.problem("ПРОДОВЖУЮ", words))

    def test_missing_kind_word_is_refused(self):
        words = mf.kinds()
        self.assertIn("kind word", mf.problem("Редактор вільний?", words))
        self.assertIn("kind word", mf.problem("ГОТОВОСТІ немає", words))
        self.assertIn("kind word", mf.problem("готово - зроблено", words))

    def test_bare_ack_is_refused(self):
        words = mf.kinds()
        for ack in ("ВІДПОВІДЬ - ок", "ВІДПОВІДЬ - Прийняв.", "ВІДПОВІДЬ - OK!", "ВІДПОВІДЬ - +", "ВІДПОВІДЬ: дякую",
                    "ВІДПОВІДЬ — зрозумів"):
            self.assertIn("bare ack", mf.problem(ack, words), ack)
        self.assertIsNone(mf.problem("ВІДПОВІДЬ - ок, зливаю гілку після тестів", words))

    def test_only_named_sessions_are_checked(self):
        self.assertTrue(mf.checked("L: Zhratva"))
        self.assertTrue(mf.checked("M: Кошик"))
        self.assertFalse(mf.checked("a7ec54001f4388df6"))
        self.assertFalse(mf.checked("uds:/tmp/pipe"))
        self.assertFalse(mf.checked(""))

    def test_hook_denies_with_reason_and_reads_cyrillic(self):
        out = run({"to": "L: ClaudeDevKit", "message": "ВІДПОВІДЬ - прийнято"})
        self.assertEqual("deny", out["hookSpecificOutput"]["permissionDecision"])
        self.assertIn("прийнято", out["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(run({"to": "L: ClaudeDevKit", "message": "ПИТАННЯ - зливати гілку?"}))
        self.assertIsNone(run({"to": "a7ec54001f4388df6", "message": "ок"}))
        self.assertIsNone(run({"to": "L: X", "message": {"type": "shutdown_request"}}))



def _line(content, role="assistant"):
    return json.dumps({"type": role, "message": {"role": role, "content": content}}, ensure_ascii=False)


def _use(i, name, given):
    return _line([{"type": "tool_use", "id": i, "name": name, "input": given}])


def _result(i, text):
    return _line([{"type": "tool_result", "tool_use_id": i, "content": [{"type": "text", "text": text}]}], "user")


def _notice(i):
    return _line(f"<task-notification>\n<tool-use-id>{i}</tool-use-id>\n<status>completed</status></task-notification>",
                 "user")


class OwnRunWaitTests(unittest.TestCase):
    def write(self, lines):
        import tempfile
        f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
        f.write("\n".join(lines) + "\n")
        f.close()
        self.addCleanup(Path(f.name).unlink)
        return f.name

    def send(self, lines, message="ЧЕКАЮ - тести йдуть, близько 5 хвилин"):
        call = {"tool_name": "SendMessage", "transcript_path": self.write(lines),
                "tool_input": {"to": "L: ClaudeDevKit", "message": message}}
        done = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call, ensure_ascii=False).encode("utf-8"),
                              capture_output=True, check=True)
        out = done.stdout.decode("utf-8").strip()
        return json.loads(out) if out else None

    def test_wait_during_own_shell_run_is_refused(self):
        out = self.send([_use("t1", "Bash", {"command": "python -m unittest", "run_in_background": True}),
                         _result("t1", "Command running in background with ID: b1")])
        self.assertEqual("deny", out["hookSpecificOutput"]["permissionDecision"])
        self.assertIn("own background run", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_wait_during_own_async_helper_is_refused(self):
        out = self.send([_use("a1", "Agent", {"prompt": "x"}), _result("a1", "Async agent launched successfully.")])
        self.assertEqual("deny", out["hookSpecificOutput"]["permissionDecision"])

    def test_outside_wait_goes_through(self):
        lines = [_use("t1", "Bash", {"command": "npm test", "run_in_background": True}), _notice("t1"),
                 _use("a1", "Agent", {"prompt": "x"}), _result("a1", "done: the cause is X"),
                 _use("s1", "Bash", {"command": "sleep 1800", "run_in_background": True}),
                 _result("s1", "Command running in background with ID: b2")]
        self.assertIsNone(self.send(lines, "ЧЕКАЮ - мало пам'яті для запуску застосунку, повтор о 14:30"))

    def test_timeout_wrapped_run_is_refused(self):
        out = self.send([_use("t1", "Bash", {"command": "timeout 900 npm test", "run_in_background": True}),
                         _result("t1", "Command running in background with ID: b1")])
        self.assertEqual("deny", out["hookSpecificOutput"]["permissionDecision"])

    def test_timer_with_echo_and_denied_launch_pass(self):
        lines = [_use("s1", "Bash", {"command": "sleep 1800; echo wake", "run_in_background": True}),
                 _result("s1", "Command running in background with ID: b1"),
                 _use("t2", "Bash", {"command": "npm test", "run_in_background": True}),
                 _result("t2", "Permission denied")]
        self.assertIsNone(self.send(lines, "ЧЕКАЮ - мало пам'яті, повтор о 14:30"))

    def test_other_kinds_pass_during_own_run(self):
        lines = [_use("t1", "Bash", {"command": "npm test", "run_in_background": True})]
        self.assertIsNone(self.send(lines, "ПИТАННЯ - зливати гілку?"))

if __name__ == "__main__":
    unittest.main()
