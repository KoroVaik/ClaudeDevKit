"""Wait times by kind (plans/wait-estimates.md): the label of a launch, matching by words, the typical time and range,
pairing a background call with its finish notice, and the PreToolUse hook's silent paths."""
import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_records_transcripts import CWD, RecordsTestCase, assistant, lines, result, row, tool_use, user  # noqa: E402
import records  # noqa: E402
import waits  # noqa: E402

HOOK = Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "hooks" / "wait-hint.py"
SPEC = importlib.util.spec_from_file_location("wait_hint", HOOK)
hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook)


def notice(call_id, status="completed"):
    return (f"<task-notification>\n<task-id>b1</task-id>\n<tool-use-id>{call_id}</tool-use-id>\n"
            f"<status>{status}</status>\n<summary>Background command \"x\" completed</summary>\n</task-notification>")


class LabelTests(unittest.TestCase):
    # protects: Rule - the label is at most 3 lower-case meaningful words, the one text the store keeps
    def test_label_keeps_three_meaningful_words(self):
        for description, label in (("Review the mockup of Home screen", "review mockup home"),
                                   ("Перевірка мокапу для головного екрана", "перевірка мокапу головного"),
                                   ("Run 2 tests", "run tests"), ("", None), (None, None), ("the of 42", None)):
            self.assertEqual(waits.make_label(description), label, description)

    # protects: Rule - a past run matches when it shares one word stem, in Ukrainian and English
    def test_words_match_by_simple_stems(self):
        self.assertTrue(waits.stems("перевірка мокапу") & waits.stems("мокапів екрана"))
        self.assertTrue(waits.stems("review mockups") & waits.stems("mockup check"))
        self.assertFalse(waits.stems("build app") & waits.stems("review mockup"))
        self.assertEqual(waits.stems("the і of"), set())


class HintTests(unittest.TestCase):
    # protects: Rule - median and range of the label's runs; the slowest is dropped from 5 runs on
    def test_median_and_range_drop_the_slowest_of_five(self):
        runs = [("review mockup", s) for s in (30, 40, 50, 60, 600)] + [("build app", 900)]
        self.assertEqual(waits.hint(runs, "mockup review"), (45, 30, 60, True))
        self.assertEqual(waits.hint(runs[:4], "mockup"), (45, 30, 60, True))

    # protects: Rule - no label match falls back to all runs of the type; no runs gives no hint
    def test_fallback_to_the_type_and_nothing_with_no_runs(self):
        runs = [("build app", 100), ("start server", 20)]
        self.assertEqual(waits.hint(runs, "review mockup"), (60, 20, 100, False))
        self.assertIsNone(waits.hint([], "review mockup"))

    # protects: Edge - only the last 10 runs count, so old slow runs fade out
    def test_only_the_last_runs_count(self):
        runs = [("x y", 10)] * 10 + [("x y", 1000)] * 5
        self.assertEqual(waits.hint(runs, "x")[0], 10)

    # protects: Flow - the line the session repeats to the owner
    def test_line_in_seconds_and_minutes(self):
        self.assertEqual(waits.hint_line((40, 30, 60, True)), "такі запуски йшли 30-60 с, зазвичай 40 с; у рядку для користувача пиши ~1 хв, не межу із запасом")
        self.assertEqual(waits.hint_line((150, 40, 400, False)), "запуски цього типу йшли 40 с - 7 хв, зазвичай 2 хв; у рядку для користувача пиши ~2 хв, не межу із запасом")


class PairingTests(RecordsTestCase):
    def conversation(self):
        s = "s1"
        shell = tool_use("b1", "Bash", command="npm run build", description="Build the app", run_in_background=True)
        agent = tool_use("a1", "Agent", subagent_type="web-kit:designer", description="Review mockup home",
                         prompt="SECRET", run_in_background=True)
        quoted = tool_use("q1", "Bash", command="cat x", description="Show notes")
        queue = {"type": "queue-operation", "operation": "enqueue", "timestamp": "2026-12-01T10:01:40.000Z",
                 "sessionId": s, "content": notice("b1")}
        return [
            user(s, "2026-12-01T10:00:00.000Z", "go", origin={"kind": "human"}),
            assistant(s, "m1", "2026-12-01T10:00:10.000Z", blocks=[shell, agent, quoted]),
            result(s, "2026-12-01T10:00:11.000Z", "b1", "running"),
            result(s, "2026-12-01T10:00:11.000Z", "q1", notice("a1")),  # a notice inside a tool result is no end
            queue,
            user(s, "2026-12-01T10:01:40.100Z", notice("b1"), origin={"kind": "task-notification"}),
            row("attachment", "2026-12-01T10:00:55.000Z", s,
                attachment={"type": "queued_command", "prompt": notice("a1", "completed")}),
        ]

    # protects: Flow - a background call gets its finish time from the notice, the earliest one wins
    def test_background_calls_are_paired_with_their_finish_notice(self):
        self.write("s1.jsonl", lines(*self.conversation()))
        self.run_import()
        found = {r[0]: r[1:] for r in self.conn.execute(
            "SELECT call_id, label, end_ts, end_status FROM tool_calls ORDER BY call_id")}
        self.assertEqual(found["b1"], ("build app", "2026-12-01T10:01:40Z", "completed"))
        self.assertEqual(found["a1"], ("review mockup home", "2026-12-01T10:00:55Z", "completed"))
        self.assertEqual(found["q1"], (None, None, None))
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM tool_calls WHERE label LIKE '%SECRET%'"), 0)

    # protects: Flow - a helper launched with no run_in_background field still gets its finish time; a foreground one keeps its own
    def test_a_helper_call_without_the_field_is_paired_too(self):
        s = "s2"
        calls = [tool_use(call, "Agent", subagent_type="web-kit:designer", description="Review mockup", prompt="p")
                 for call in ("n1", "f1")]
        done = result(s, "2026-12-01T10:00:20.000Z", "f1", "done")
        done["toolUseResult"] = {"status": "completed", "totalDurationMs": 9000}
        self.write("s2.jsonl", lines(
            user(s, "2026-12-01T10:00:00.000Z", "go", origin={"kind": "human"}),
            assistant(s, "m1", "2026-12-01T10:00:10.000Z", blocks=calls),
            result(s, "2026-12-01T10:00:11.000Z", "n1", "Async agent launched"), done,
            user(s, "2026-12-01T10:00:50.000Z", notice("n1"), origin={"kind": "task-notification"}),
            user(s, "2026-12-01T10:09:00.000Z", notice("f1"), origin={"kind": "task-notification"})))
        self.run_import()
        found = dict(self.conn.execute("SELECT call_id, end_ts FROM tool_calls"))
        self.assertEqual(found, {"n1": "2026-12-01T10:00:50Z", "f1": None})

    # protects: Flow - the store command answers from the stored runs of the kind in the project
    def test_wait_hint_reads_the_runs_of_the_project(self):
        self.write("s1.jsonl", lines(*self.conversation()))
        self.run_import()
        self.assertEqual(records.wait_hint(CWD, "shell", "build"), "такі запуски йшли 90 с, зазвичай 90 с; у рядку для користувача пиши ~2 хв, "
                         "не межу із запасом")
        self.assertEqual(records.wait_hint(CWD, "web-kit:designer", "other"), "запуски цього типу йшли 45 с, зазвичай 45 с; у рядку для користувача "
                         "пиши ~1 хв, не межу із запасом")
        self.assertIsNone(records.wait_hint(CWD, "dev-kit:coder", "build"))
        self.assertIsNone(records.wait_hint("C:\\elsewhere\\Beta", "shell", "build"))


class HookTests(unittest.TestCase):
    def run_hook(self, payload):
        out = io.StringIO()
        stdin = mock.Mock()
        stdin.buffer.read.return_value = (payload if isinstance(payload, str) else json.dumps(payload)).encode()
        with mock.patch.object(sys, "stdin", stdin), contextlib.redirect_stdout(out), \
                mock.patch.object(hook, "start_import") as started, \
                mock.patch.object(hook, "hint_for", return_value=None) as asked:
            hook.main()
        return out.getvalue(), started.called, asked.called

    # protects: Rule - a foreground call or another tool gets no hint and starts no import
    def test_foreground_and_other_tools_stay_silent(self):
        for payload in ({"tool_name": "Bash", "tool_input": {"command": "ls", "description": "list"}},
                        {"tool_name": "Read", "tool_input": {"file_path": "x", "run_in_background": True}},
                        "not json", []):
            self.assertEqual(self.run_hook(payload), ("", False, False), payload)

    # protects: Rule - with no past run the hook adds nothing but still refreshes the store
    def test_no_runs_gives_no_output(self):
        payload = {"tool_name": "Agent", "cwd": CWD,
                   "tool_input": {"subagent_type": "x", "description": "d", "run_in_background": True}}
        self.assertEqual(self.run_hook(payload), ("", True, True))

    # protects: Rule - a helper launch with no run_in_background field asks for a hint, one that says false does not
    def test_a_helper_runs_in_the_background_unless_it_says_false(self):
        given = {"subagent_type": "x", "description": "d"}
        self.assertEqual(self.run_hook({"tool_name": "Agent", "cwd": CWD, "tool_input": given}), ("", True, True))
        given = {**given, "run_in_background": False}
        self.assertEqual(self.run_hook({"tool_name": "Agent", "cwd": CWD, "tool_input": given}), ("", False, False))

    # protects: Edge - a store that does not answer within the limit gives no output and never holds the call
    def test_slow_store_gives_nothing(self):
        def slow(*_):
            import time
            time.sleep(5)
        with mock.patch.object(hook, "LIMIT_SECONDS", 0.2), mock.patch.object(records, "wait_hint", side_effect=slow):
            self.assertIsNone(hook.hint_for(CWD, "shell", "build"))

    # protects: Flow - a found hint is one additionalContext line that allows the call
    def test_hint_is_additional_context(self):
        out = io.StringIO()
        stdin = mock.Mock()
        stdin.buffer.read.return_value = json.dumps(
            {"tool_name": "PowerShell", "cwd": CWD,
             "tool_input": {"command": "x", "description": "build", "run_in_background": True}}).encode()
        with mock.patch.object(sys, "stdin", stdin), contextlib.redirect_stdout(out), \
                mock.patch.object(hook, "start_import"), mock.patch.object(hook, "hint_for", return_value="рядок"):
            hook.main()
        self.assertEqual(json.loads(out.getvalue()),
                         {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "рядок"}})


if __name__ == "__main__":
    unittest.main()
