import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "hooks" / "message-form.py"
SPEC = importlib.util.spec_from_file_location("message_form", SCRIPT)
mf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mf)


STATE = tempfile.mkdtemp()  # an empty state root: no registry, so only lead titles are wakeable
ENV = {**os.environ, "DEV_KIT_STATE_DIR": STATE}
OWN = "Own idea"  # an owner-started session: not wakeable, so mailbox kinds still go by SendMessage


def tearDownModule():
    shutil.rmtree(STATE, ignore_errors=True)


def run(tool_input, cwd=None):
    call = {"tool_name": "SendMessage", "tool_input": tool_input, **({"cwd": cwd} if cwd else {})}
    done = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call, ensure_ascii=False).encode("utf-8"),
                          capture_output=True, check=True, env=ENV)
    out = done.stdout.decode("utf-8").strip()
    return json.loads(out) if out else None


class FullStopTests(unittest.TestCase):
    # protects: Rule
    def test_sender_is_told_when_the_stop_lets_the_letter_wake_nobody(self):
        stop = Path(STATE) / "autostart-stop.json"
        stop.write_text('{"since": 1, "until": null, "keep": []}', encoding="utf-8")
        self.addCleanup(stop.unlink)
        out = run({"to": OWN, "message": "ДО ВІДОМА - x"})["hookSpecificOutput"]
        self.assertIn("starts no turn", out["additionalContext"])
        self.assertNotIn("permissionDecision", out)
        self.assertIsNone(run({"to": OWN, "message": "ВІДПОВІДЬ - зелений"}))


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
        self.assertIsNone(run({"to": OWN, "message": "ПИТАННЯ - зливати гілку?"}))
        self.assertIsNone(run({"to": "a7ec54001f4388df6", "message": "ок"}))
        self.assertIsNone(run({"to": "L: X", "message": {"type": "shutdown_request"}}))


class MailboxRouteTests(unittest.TestCase):
    def deny_reason(self, out):
        self.assertIsNotNone(out)
        self.assertEqual("deny", out["hookSpecificOutput"]["permissionDecision"])
        return out["hookSpecificOutput"]["permissionDecisionReason"]

    def test_mailbox_kind_to_a_lead_is_refused_with_the_command(self):  # Rule: docs/features/session-mailbox.md, "Every session has a mailbox"
        why = self.deny_reason(run({"to": "L: ClaudeDevKit", "message": "ГОТОВО - зроблено"}))
        self.assertIn('Цей лист іде через скриньку: dev-kit-sessions mail send --to "L: ClaudeDevKit" --text-file', why)
        self.assertNotIn("--wait", why)
        why = self.deny_reason(run({"to": "L: ClaudeDevKit", "message": "ПРОГРЕС - лишилось ~15 хв: тести"}))
        self.assertIn("dev-kit-sessions mail send", why)  # a progress report sets the report clock: mailbox only
        why = self.deny_reason(run({"to": "L: ClaudeDevKit", "message": "ПИТАННЯ - зливати гілку?"}))
        self.assertIn('--wait <хв> --why "<чому>"', why)

    # Bug: a letter was refused twice in a row, for the kind word and then for the mailbox
    def test_a_missing_kind_word_to_a_wakeable_session_names_the_mailbox_too(self):
        why = self.deny_reason(run({"to": "L: ClaudeDevKit", "message": "Гілка готова"}))
        self.assertIn("kind word", why)
        self.assertIn('dev-kit-sessions mail send --to "L: ClaudeDevKit" --text-file <file>', why)
        self.assertIn("ПИТАННЯ, ЗАСТРЯГ add --wait", why)
        self.assertNotIn("mail send", self.deny_reason(run({"to": OWN, "message": "Гілка готова"})))
        why = self.deny_reason(run({"to": "L: ClaudeDevKit", "message": "На прохання власника: «запиши»"}))
        self.assertIn("ДОРУЧЕННЯ", why.split("kind word", 1)[1])
        self.assertNotIn("--text-file", why)

    def test_registry_session_is_wakeable_from_the_call_cwd(self):  # Rule
        sys.path.insert(0, str(SCRIPT.parents[1] / "scripts"))
        import dev_kit_state
        work = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, work, True)
        with mock.patch.dict(os.environ, {"DEV_KIT_STATE_DIR": STATE}):
            state = dev_kit_state.project_state_dir(work)
        (state / "sessions.json").write_text(json.dumps([{"id": "m1", "name": "M: x", "status": "active"}]),
                                             encoding="utf-8")
        self.deny_reason(run({"to": "M: x", "message": "ЧЕКАЮ - мало пам'яті"}, cwd=work))
        self.assertIsNone(run({"to": "M: x", "message": "ЧЕКАЮ - мало пам'яті"}))  # another project: not its registry

    def test_owner_ask_as_a_letter_is_refused_toward_doruchennia(self):  # Rule: plugins/dev-kit/messages.md, «On the owner's ask»
        for to in ("L: Job", OWN):
            why = self.deny_reason(run({"to": to, "message": "ДО ВІДОМА - На прохання власника: «консоль видно»"}))
            self.assertIn("ДОРУЧЕННЯ", why)
        why = self.deny_reason(run({"to": "L: Job", "message": "ДО ВІДОМА - власник просить передати помилку"}))
        self.assertIn("SendMessage", why)
        self.assertIsNone(run({"to": "L: Job", "message": "ДОРУЧЕННЯ - На прохання власника: «консоль видно»"}))

    def test_direct_routes_pass(self):  # Rule: owner-started receivers, urgent letters and direct kinds stay direct
        self.assertIsNone(run({"to": OWN, "message": "ГОТОВО - зроблено"}))
        self.assertIsNone(run({"to": "L: ClaudeDevKit", "message": "ПИТАННЯ терміново - сервер впав, що робити?"}))
        self.assertIsNone(run({"to": "L: ClaudeDevKit", "message": "ВЛАСНИК ВІДПОВІВ - «так»"}))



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
                "tool_input": {"to": OWN, "message": message}}
        done = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call, ensure_ascii=False).encode("utf-8"),
                              capture_output=True, check=True, env=ENV)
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

    def test_run_stopped_with_taskstop_is_finished(self):  # no finish notice comes for a stopped shell run
        shell = [_use("t1", "Bash", {"command": "npm test", "run_in_background": True}),
                 _result("t1", "Command running in background with ID: bqpwgaku8. Output is being written to: x.output")]
        helper = [_use("a1", "Agent", {"prompt": "x"}),
                  _result("a1", "Async agent launched successfully. (This tool result is internal metadata - never quote or "
                                "paste any part of it, including the agentId below, into a user-facing reply.)\n"
                                "agentId: a7d74e8ee069abfce (internal ID - do not mention to user.)")]

        def stop(i, task):
            return [_use(i, "TaskStop", {"task_id": task}),
                    _line([{"type": "tool_result", "tool_use_id": i, "content": json.dumps(
                        {"message": f"Successfully stopped task: {task} (npm test)", "task_id": task,
                         "task_type": "local_bash", "command": "npm test"})}], "user")]
        failed = [_use("k3", "TaskStop", {"task_id": "bqpwgaku8"}),
                  _line([{"type": "tool_result", "tool_use_id": "k3", "is_error": True,
                          "content": "<tool_use_error>No task found with ID: bqpwgaku8.</tool_use_error>"}], "user")]
        both = shell + helper
        self.assertEqual(["t1", "a1"], mf.own_runs(both))
        self.assertEqual(["a1"], mf.own_runs(both + stop("k1", "bqpwgaku8")))
        self.assertEqual(["t1"], mf.own_runs(both + stop("k2", "a7d74e8ee069abfce")))
        self.assertEqual(["t1", "a1"], mf.own_runs(both + failed))
        self.assertIsNone(self.send(shell + stop("k1", "bqpwgaku8"), "ЧЕКАЮ - мало пам'яті, повтор о 14:30"))

    def test_a_server_is_no_own_run(self):  # Bug: a ЧЕКАЮ was refused while the session only kept a server running
        lines = [_use("t1", "Bash", {"command": "npm run dev", "run_in_background": True}),
                 _result("t1", "Command running in background with ID: b1")]
        self.assertIsNone(self.send(lines, "ЧЕКАЮ - мало пам'яті, повтор о 14:30"))

    def test_other_kinds_pass_during_own_run(self):
        lines = [_use("t1", "Bash", {"command": "npm test", "run_in_background": True})]
        self.assertIsNone(self.send(lines, "ПИТАННЯ - зливати гілку?"))

if __name__ == "__main__":
    unittest.main()
