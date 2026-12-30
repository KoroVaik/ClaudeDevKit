import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit"
SCRIPT = PLUGIN / "hooks" / "session-line.py"
SPEC = importlib.util.spec_from_file_location("agent_kit_settings", PLUGIN / "scripts" / "agent_kit_settings.py")
settings = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(settings)


class AgentKitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.project = Path(tmp.name) / "project"
        (self.home / ".claude").mkdir(parents=True)
        (self.project / ".claude").mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "DEV_KIT_OVERRIDES")}
        self.env.update({"USERPROFILE": str(self.home), "HOME": str(self.home)})

    def write(self, folder, data):
        text = data if isinstance(data, str) else json.dumps(data)
        (folder / ".claude" / "agent-kit.json").write_text(text, encoding="utf-8")

    def run_hook(self, event, source=None):
        """The text of all five slots, joined as the host joins the hooks' contexts."""
        texts = [self.run_slot(event, source, slot) for slot in range(6)]
        for text in texts:
            self.assertLessEqual(len(text), 9500)
        return "\n\n".join(text for text in texts if text)

    def run_slot(self, event, source=None, slot=0, **extra):
        call = {"hook_event_name": event, "cwd": str(self.project), **extra}
        if source:
            call["source"] = source
        result = subprocess.run([sys.executable, str(SCRIPT), str(slot)], input=json.dumps(call).encode("utf-8"),
                                capture_output=True, timeout=30, env=self.env)
        self.assertEqual(0, result.returncode)
        out = result.stdout.decode("utf-8")
        if not out:
            return ""
        hook = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(event, hook["hookEventName"])
        return hook["additionalContext"]

    def test_a_helper_that_compacts_gets_its_own_rules_again_not_the_session_ones(self):
        # Bug: a compaction inside a helper fires SessionStart with `agent_id`; it was given all rules, 38K characters.
        def after_compact(**extra):
            return "".join(self.run_slot("SessionStart", "compact", slot, **extra) for slot in range(6))
        helper = {"agent_id": "a6940d323077f62d7", "agent_type": "dev-kit:coder"}
        started = "".join(self.run_slot("SubagentStart", None, slot, **helper) for slot in range(6))
        self.assertIn("## ", started)
        self.assertEqual(started, after_compact(**helper))
        self.assertNotIn("## ", after_compact(**{**helper, "agent_type": "dev-kit:question-reader"}))
        self.assertGreater(len(after_compact()), len(started))
        self.assertEqual(after_compact(), after_compact(agent_type="dev-kit:coder"))  # a main session under --agent

    def load(self):
        code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import agent_kit_settings as s; "
                "print(json.dumps(s.load(sys.argv[2])))")
        result = subprocess.run([sys.executable, "-c", code, str(PLUGIN / "scripts"), str(self.project)],
                                capture_output=True, timeout=30, env=self.env)
        return json.loads(result.stdout.decode("utf-8"))

    def test_project_file_wins_over_user_file_over_defaults(self):  # Rule
        self.write(self.home, {"commit": "ask", "push": "ask", "scripts_folder": "~/Run"})
        self.write(self.project, {"commit": "self"})
        self.assertEqual({"commit": "self", "push": "ask", "scripts_folder": "~/Run", "process_mistakes_doc": None,
                          "skip_title_prefixes": [], "no_user_title_prefixes": [], "long_commands": [], "dated_quotes_check": False, "rules": True,
                          "narrow_helpers": []},
                         self.load())

    def values(self):
        code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import agent_kit_values as v; "
                "print(json.dumps(v.load(sys.argv[2])['caps']))")
        env = {k: v for k, v in self.env.items() if k != "DEV_KIT_OVERRIDES"}
        result = subprocess.run([sys.executable, "-c", code, str(PLUGIN / "scripts"), str(self.project)],
                                capture_output=True, timeout=30, env=env)
        return json.loads(result.stdout.decode("utf-8"))

    def test_values_fall_back_to_dev_kit_overrides_until_the_user_file_has_values(self):  # Rule
        # The owner's caps lived in dev-kit's overrides.json before the move: they hold until agent-kit.json has values.
        (self.home / ".claude" / "dev-kit").mkdir()
        (self.home / ".claude" / "dev-kit" / "overrides.json").write_text(
            json.dumps({"caps": {"item_words": 15}}), encoding="utf-8")
        self.assertEqual((15, 7), (self.values()["item_words"], self.values()["list_items"]))
        self.write(self.home, {"values": {"caps": {"item_words": 12}}})
        self.assertEqual(12, self.values()["item_words"])
        self.write(self.project, {"values": {"caps": {"list_items": 3}}})
        self.assertEqual((12, 3), (self.values()["item_words"], self.values()["list_items"]))

    def test_bad_json_or_values_leave_that_file_out(self):  # Edge
        self.write(self.home, {"commit": "rules", "push": "never"})
        self.write(self.project, "{not json")
        merged = self.load()
        self.assertEqual(("rules", None, "~/Desktop/Claude"),
                         (merged["commit"], merged["push"], merged["scripts_folder"]))

    def test_unset_asks_the_setup_on_every_session_source(self):  # Flow
        self.write(self.home, {"commit": "self"})
        for source in ("startup", "resume", "clear", "compact"):
            text = self.run_hook("SessionStart", source)
            self.assertIn("ask the user once", text, source)
            self.assertIn(".claude/agent-kit.json", text)
            self.assertFalse(text.startswith("agent-kit: commit by yourself"), source)

    def test_set_values_give_the_resolved_line(self):  # Flow
        self.write(self.project, {"commit": "self", "push": "rules"})
        text = self.run_hook("SessionStart", "compact")
        self.assertIn("commit by yourself", text)
        self.assertIn("push as your git rules say", text)
        self.assertNotIn("ask the user once", text)
        self.assertEqual(sys.platform == "win32", "script files in" in text)

    def test_helper_never_gets_the_setup_question(self):  # Rule
        self.write(self.project, {"commit": "ask"})
        text = self.run_hook("SubagentStart")
        self.assertIn("ask the user before a commit", text)
        self.assertNotIn("ask the user once", text)
        self.write(self.project, {})
        self.write(self.home, {"scripts_folder": ""})
        text = self.run_hook("SubagentStart")
        self.assertNotIn("ask the user once", text)

    def test_resolved_line_without_folder_off_windows(self):  # Edge
        hook = importlib.util.spec_from_file_location("session_line", SCRIPT)
        module = importlib.util.module_from_spec(hook)
        hook.loader.exec_module(module)
        values = dict(settings.DEFAULTS)
        self.assertEqual("", module.line(values, "SubagentStart", False))
        values.update(commit="self", push="ask")
        self.assertEqual("agent-kit: commit by yourself; ask the user before a push.",
                         module.line(values, "SessionStart", False))

    def hook_module(self):
        spec = importlib.util.spec_from_file_location("session_line", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_rules_resolve_the_user_values_over_the_defaults(self):  # Flow
        # The user's caps and labels replace the defaults in the rules every session reads.
        self.write(self.project, {"commit": "self", "push": "self"})
        text = self.run_hook("SessionStart", "startup")
        self.assertIn("at most 8 sentences", text)
        self.assertIn("**<Topic>:** <what happened>. <question>?", text)
        self.assertNotIn("{{caps.", text)
        self.assertIn((PLUGIN / "docs").as_posix() + "/git.md", text)
        self.write(self.home, {"values": {"caps": {"reply_sentences": 5}, "labels": {"taste": "це смак"},
                                          "templates": {"question": "**Питання:**"}}})
        text = self.run_hook("SessionStart", "compact")
        self.assertIn("at most 5 sentences", text)
        self.assertIn("**Питання:**", text)
        self.assertIn("«це смак»", text)

    def test_helpers_get_only_the_sections_for_all(self):  # Rule
        self.write(self.project, {"commit": "self", "push": "self"})
        session = self.run_hook("SessionStart", "startup")
        helper = self.run_hook("SubagentStart")
        for title in ("## Verify before you claim", "## Helpers and models", "## Git"):
            self.assertIn(title, helper)
        for title in ("## Questions to the user", "## Reply style", "## Message forms"):
            self.assertIn(title, session)
            self.assertNotIn(title, helper)
        self.assertNotIn("<!--", session + helper)
        self.assertNotIn("Maintainer note", session)

    def test_every_section_for_a_session_reaches_it(self):  # Bug
        # 2026-12-24: the last sections fell out while the parts before them were half empty.
        module = self.hook_module()
        for values in ({"commit": "self", "push": "self"}, {}):  # with {} the first line is the long setup question
            self.write(self.project, values)
            session = self.run_hook("SessionStart", "startup")
            body = module.sections(module.RULES_PATH.read_text(encoding="utf-8"), False, sys.platform == "win32")
            titles = [row for row in body.splitlines() if row.startswith("## ")]
            self.assertGreater(len(titles), 20)
            self.assertEqual([], [title for title in titles if title not in session.splitlines()])
            self.assertNotIn("did not fit here", session)

    def test_a_session_that_asks_nobody_gets_one_short_section_for_the_question_ones(self):  # Bug
        # Sessions that report to a lead read about 12K characters on lines they never write. No transcript exists yet at
        # a session's start, so the title comes with the payload.
        def start(title):
            return "\n\n".join(self.run_slot("SessionStart", "startup", slot, session_title=title,
                                              transcript_path=str(self.home / "none.jsonl")) for slot in range(6))
        self.write(self.home, {"commit": "self", "push": "self", "no_user_title_prefixes": ["M:"]})
        talk, quiet = start("Discuss: menu"), start("(1) M: menu")
        for title in ("## The count line", "## News from helpers and sessions", "## Launch line"):
            self.assertIn(title, talk)
            self.assertNotIn(title, quiet)
        only = "This session reports to a lead session"
        self.assertNotIn(only, talk)
        self.assertIn(only, quiet)
        for text in (talk, quiet):
            self.assertEqual(1, text.count("## Questions to the user\n"))
            self.assertIn("## Message forms", text)
            self.assertNotIn("{{", text)
        self.assertGreater(len(talk) - len(quiet), 8000)
        self.assertNotIn(only, self.run_hook("SubagentStart"))

    def test_hooks_json_runs_every_slot(self):  # Rule
        module = self.hook_module()
        wired = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event in ("SessionStart", "SubagentStart"):
            commands = [hook["command"] for group in wired[event] for hook in group["hooks"]]
            slots = [command.split()[-1] for command in commands if "session-line.py" in command]
            self.assertEqual([str(n) for n in range(module.SLOTS)], slots)

    def test_a_section_fills_the_room_an_earlier_part_has(self):  # Bug
        module = self.hook_module()
        text = "\n\n".join(f"## S{n}\n" + "x" * size for n, size in enumerate((500, 900, 400, 300)))
        parts = module.chunks(text, budget=1000, slots=3)
        self.assertEqual([["## S0", "## S2"], ["## S1"], ["## S3"]],
                         [[row for row in part.splitlines() if row.startswith("## ")] for part in parts])

    def test_windows_sections_only_on_windows(self):  # Edge
        module = self.hook_module()
        text = "intro\n<!-- to: all, windows -->\n## W\nw\n<!-- to: session -->\n## S\ns"
        self.assertEqual("## W\nw\n## S\ns", module.sections(text, False, True))
        self.assertEqual("## S\ns", module.sections(text, False, False))
        self.assertEqual("## W\nw", module.sections(text, True, True))

    def test_rules_false_gives_only_the_line(self):  # Rule
        self.write(self.project, {"commit": "self", "push": "ask", "rules": False})
        text = self.run_hook("SessionStart", "startup")
        self.assertTrue(text.startswith("agent-kit: commit by yourself"))
        self.assertNotIn("##", text)

    def test_the_rules_text_holds_no_label_in_the_owners_language(self):  # Rule
        for name in ("rules.md", "values.json"):  # every sample is a value, so another user can change it
            text = (PLUGIN / name).read_text(encoding="utf-8")
            self.assertEqual([row for row in text.splitlines() if re.search("[\u0400-\u04ff]", row)], [], name)

    def test_unknown_placeholder_stays_and_lists_join(self):  # Edge
        module = self.hook_module()
        values = {"a": {"b": ["x", "y"]}, "n": 3}
        self.assertEqual("x, y | y | 3 | {{a.c}} | {{a}} | /d",
                         module.resolve("{{a.b}} | {{a.b.1}} | {{n}} | {{a.c}} | {{a}} | {{docs}}", values, "/d"))

    def test_broken_rules_file_still_gives_the_line(self):  # Edge
        module = self.hook_module()
        module.RULES_PATH = Path(self.home) / "missing.md"
        self.assertEqual("", module.rules_text(str(self.project), False, True))

    def test_slots_split_the_text_at_sections_in_order(self):  # Bug
        # The host cuts one hook's text over 10,000 chars to a preview: each slot stays at most 9,000.
        module = self.hook_module()
        sections = [f"## S{n}\n" + ("word " * 300).strip() for n in range(8)]  # about 1,500 chars each
        text = "agent-kit: line.\n\n" + "\n\n".join(sections)
        parts = module.chunks(text, budget=4000, slots=5)
        self.assertTrue(parts[0].startswith("agent-kit: line."))
        self.assertTrue(all(len(p) <= 4000 for p in parts))
        self.assertEqual(text, "\n\n".join(parts))  # order kept, nothing lost
        self.assertTrue(all(p.startswith("## ") for p in parts[1:]))  # cut only at section boundaries

    def test_long_section_splits_at_paragraphs_and_overflow_names_rules(self):  # Edge
        module = self.hook_module()
        big = "## Big\n" + "\n\n".join(("para %d " % n) + "x" * 900 for n in range(12))
        parts = module.chunks(big, budget=2000, slots=5, overflow_path="/p/rules.md")
        self.assertEqual(5, len(parts))
        self.assertTrue(all(len(p) <= 2000 for p in parts))
        self.assertTrue(parts[-1].endswith(module.OVERFLOW.format(path="/p/rules.md", titles="Big")))
        self.assertTrue(parts[1].startswith("para "))

    def test_overflow_names_every_section_left_out(self):  # Edge
        module = self.hook_module()
        text = "\n\n".join(f"## S{n}\n" + "x" * 900 for n in range(5))
        parts = module.chunks(text, budget=940, slots=3, overflow_path="/p")
        self.assertEqual(3, len(parts))
        self.assertTrue(all(len(p) <= 940 for p in parts))
        self.assertEqual(module.OVERFLOW.format(path="/p", titles="S2, S3, S4"), parts[-1])

    def test_slot_without_a_chunk_prints_nothing(self):  # Edge
        self.write(self.project, {"commit": "self", "push": "self", "rules": False})
        self.assertTrue(self.run_slot("SessionStart", "startup", 0).startswith("agent-kit:"))
        self.assertEqual("", self.run_slot("SessionStart", "startup", 1))

    def test_each_part_says_its_place_when_there_are_several(self):  # Bug
        texts = [self.run_slot("SessionStart", "startup", slot) for slot in range(6)]
        used = [text for text in texts if text]
        if len(used) > 1:
            for number, text in enumerate(used, 1):
                self.assertIn(f"part {number} of {len(used)}", text.splitlines()[0])

    def transcript(self, *rows):
        path = Path(self.home) / "t.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return str(path)

    def given(self, *texts):
        return {"type": "attachment", "attachment": {"type": "hook_additional_context", "hookEvent": "SessionStart",
                                                     "content": list(texts)}}

    def test_resume_prints_only_what_the_session_does_not_have(self):  # Bug
        # Retro 2026-12-18: a resumed session got all rules a second time, about 30k chars.
        self.write(self.project, {"commit": "self", "push": "self"})
        compact = {"type": "system", "subtype": "compact_boundary"}
        texts = [self.run_slot("SessionStart", "startup", slot) for slot in range(6)]
        used = [text for text in texts if text]

        def resumed(path, source="resume"):
            return [self.run_slot("SessionStart", source, slot, transcript_path=path) for slot in range(6)]
        self.assertEqual([""] * 6, resumed(self.transcript(self.given(*used, "other hook"))))
        self.assertEqual([""] * 6, resumed(self.transcript(compact, self.given(*used))))
        self.assertEqual(texts, resumed(self.transcript(self.given(*used), compact)))
        self.assertEqual([texts[0]] + [""] * 5, resumed(self.transcript(self.given("older text", *used[1:]))))
        self.assertEqual(texts, resumed(self.transcript(self.given(*used)), source="compact"))
        self.assertEqual(texts, resumed(str(self.home / "missing.jsonl")))

    def start_text(self, kind, agent_id="a0"):
        return "\n\n".join(filter(None, (self.run_slot("SubagentStart", None, slot, agent_type=kind, agent_id=agent_id)
                                         for slot in range(6))))

    def test_narrow_helper_gets_only_the_line_and_any_other_the_rules(self):  # Rule
        self.write(self.home, {"commit": "self", "push": "self"})
        for n in range(8):  # every run, whatever its agent id
            text = self.start_text("rules-kit:part-reader", f"a{n}")
            self.assertTrue(text.startswith("agent-kit: commit by yourself"))
            self.assertNotIn("## ", text)
        for kind in ("rules-kit:approver", "web-kit:shot-taker"):
            self.assertNotIn("## ", self.start_text(kind), kind)
        for kind in ("dev-kit:coder", "dev-kit:reviewer", "own-helper"):
            self.assertIn("## ", self.start_text(kind), kind)

    def test_a_project_names_its_own_narrow_helpers(self):  # Rule
        self.write(self.home, {"commit": "self", "push": "self"})
        for value, rules in ((["own-helper"], False), ([5, None, "own-helper"], False), ("own-helper", True),
                             ({"own-helper": 1}, True), (5, True), ([["own-helper"]], True)):
            self.write(self.project, {"narrow_helpers": value})
            self.assertEqual(rules, "## " in self.start_text("own-helper"), value)
        self.assertNotIn("## ", self.start_text("rules-kit:part-reader"))

    def test_broken_input_is_silent(self):  # Edge
        result = subprocess.run([sys.executable, str(SCRIPT)], input=b"not json", capture_output=True, timeout=30,
                                env=self.env)
        self.assertEqual((0, b""), (result.returncode, result.stdout))


if __name__ == "__main__":
    unittest.main()
