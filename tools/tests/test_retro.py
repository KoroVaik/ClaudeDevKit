import io
import datetime
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent.parent / "plugins" / "rules-kit"
sys.path.insert(0, str(PLUGIN / "scripts"))
import claude_path  # noqa: E402
import folder_naming  # noqa: E402
import parts  # noqa: E402
import retro  # noqa: E402
import rules_dir  # noqa: E402
import subscriptions  # noqa: E402

SPEND_DIR_ENV = "SPEND_KIT_DIR"  # spend-kit's data folder: the retro runs its command, so the tests point it at a temp folder


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                   capture_output=True)


def make_repo(path, retro_project=True):
    """A git repository; a retro project has the `## project-lead` line in its dev-kit profile."""
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "commit", "-q", "--allow-empty", "-m", "i")
    if retro_project:
        (path / ".claude").mkdir()
        (path / ".claude" / "dev-kit.md").write_text("# dev-kit profile\n\n## project-lead\n\n| a | b |\n",
                                                     encoding="utf-8")
    return path


def call(tool_id, name, tool_input, stamp):
    return {"type": "assistant", "timestamp": stamp,
            "message": {"content": [{"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]}}


def result(tool_id, stamp, error=False):
    return {"type": "user", "timestamp": stamp,
            "message": {"content": [{"type": "tool_result", "tool_use_id": tool_id, "is_error": error}]}}


def app_result(tool_id, stamp, content, error=None):
    """A tool result with content; `error` None leaves `is_error` out, as the host does for a failed SendMessage."""
    block = {"type": "tool_result", "tool_use_id": tool_id, "content": content}
    if error is not None:
        block["is_error"] = error
    return {"type": "user", "timestamp": stamp, "message": {"content": [block]}}


def send_result(tool_id, stamp, success, message):
    """The host's SendMessage result: a JSON text with `success`."""
    return app_result(tool_id, stamp, [{"type": "text", "text": json.dumps({"success": success, "message": message})}])


def assistant(message_id, model, usage, stamp):
    return {"type": "assistant", "timestamp": stamp,
            "message": {"id": message_id, "model": model, "usage": usage, "content": []}}


def wake(stamp, summary="Background command finished"):
    return {"type": "user", "timestamp": stamp, "origin": {"kind": "task-notification"},
            "message": {"content": f"<task-notification><summary>{summary}</summary></task-notification>"}}


def reply(message_id, usage, stamp, *blocks):
    """A Sonnet message; a block is `("text", "words")` or `(tool name, run in background)`."""
    content = [{"type": "text", "text": arg} if name == "text" else
               {"type": "tool_use", "id": f"{message_id}{n}", "name": name,
                "input": {"command": "x", "run_in_background": True} if arg else {"command": "x"}}
               for n, (name, arg) in enumerate(blocks)]
    return {"type": "assistant", "timestamp": stamp,
            "message": {"id": message_id, "model": "claude-sonnet-5-5", "usage": usage, "content": content}}


class RetroFixture(unittest.TestCase):
    """Temp retro, projects and usage folders, one retro project `repo`; helpers for the tests that follow."""

    def setUp(self):
        tmp = Path(os.path.realpath(tempfile.mkdtemp()))  # git and the script report real paths
        self.addCleanup(shutil.rmtree, tmp, True)
        self.tmp = tmp
        (tmp / "agents.json").write_text("[]", encoding="utf-8")
        self.retro = tmp / "retro"
        self.projects = tmp / "projects"
        (self.projects / "proj").mkdir(parents=True)
        self.repo = make_repo(tmp / "repo")
        self.pfolder = self.retro / folder_naming.folder_name(self.repo)  # the state folder of the retro project
        self.folder = self.set_folder("repo")  # the own set of the retro project: its findings and items
        patcher = mock.patch.dict(os.environ, {retro.RETRO_ENV: str(self.retro),
                                               retro.PROJECTS_ENV: str(self.projects),
                                               subscriptions.PLUGINS_ENV: str(tmp / "plugins"),  # no plugin sets
                                               subscriptions.GLOBAL_ENV: str(tmp / "global"),  # never the real `~/.claude`
                                               retro.NO_START_ENV: "1",
                                               retro.AGENTS_ENV: str(tmp / "agents.json"),  # no live sessions
                                               retro.STATE_ENV: str(tmp / "devkit"),  # never the real dev-kit registry
                                               SPEND_DIR_ENV: str(tmp / "spend"),
                                               "DEV_KIT_USAGE_LOG": str(tmp / "usage")})
        patcher.start()
        os.environ.pop("SPEND_KIT_OLD_DIR", None)  # restored with the patch: never the real `~/.claude/dev-kit`
        os.environ.pop(rules_dir.OLD_ENV, None)  # the same for the retro folder of dev-kit
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        self.addCleanup(patcher.stop)

    def set_folder(self, name):
        """The folder of the rule set `name` (a project's own set is named by its repository folder)."""
        return self.retro / retro.SETS_FOLDER / name

    def devkit_project(self):
        """The retro project named ClaudeDevKit, with its state folder `state.json` (what makes it a known project);
        returns it and its own set's folder."""
        path = make_repo(self.tmp / "ClaudeDevKit")
        retro.write_json(self.retro / folder_naming.folder_name(path) / "state.json", {"root": str(path)})
        return path, self.set_folder("ClaudeDevKit")

    def write(self, rel, entries, mode="w", cwd=None):
        """A transcript file; every line gets the `cwd` that maps it to a project (default: the retro project)."""
        path = self.projects / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, mode, encoding="utf-8") as handle:
            for entry in entries:
                handle.write(json.dumps({"cwd": str(cwd or self.repo), **entry}) + "\n")
        return path

    def run_cmd(self, *args):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            retro.main(list(args))
        return out.getvalue()

    def project_cmd(self, *args, project=None):
        """A command of the retro project (never the current folder, which is the plugin's own repository)."""
        return self.run_cmd(*args, "--project", str(project or self.repo))

    def new_files(self, folder=None):
        new = (folder or self.folder) / "new"
        return sorted(new.glob("*.md")) if new.is_dir() else []

    def new_text(self, folder=None):
        return "".join(path.read_text(encoding="utf-8") for path in self.new_files(folder))

    def global_state(self):
        return json.loads((self.retro / "state.json").read_text(encoding="utf-8"))


class RetroTestCase(RetroFixture):
    def session(self):
        entries = [{"type": "custom-title", "customTitle": "C: Task"}]
        for n in range(3):
            entries.append(call(f"r{n}", "Read", {"file_path": "a.py"}, f"2026-11-19T10:0{n}:00Z"))
            entries.append(result(f"r{n}", f"2026-11-19T10:0{n}:10Z", error=True))
        entries.append(call("s", "Bash", {"command": "make"}, "2026-11-19T10:10:00Z"))
        entries.append(result("s", "2026-11-19T10:25:00Z"))
        entries.append(call("w", "Bash", {"command": "watch", "run_in_background": True}, "2026-11-19T10:31:00Z"))
        entries.append(call("w2", "Bash", {"command": "watch", "run_in_background": True}, "2026-11-19T10:32:00Z"))
        entries.append(call("w3", "Bash", {"command": "watch", "run_in_background": True}, "2026-11-19T10:33:00Z"))
        return entries

    def test_scan_finds_repeats_errors_slow_calls_and_pauses(self):
        self.write("proj/abcdef1234.jsonl", self.session())
        self.run_cmd("scan")
        self.assertEqual(sum(len(retro.read_lines(path)) for path in self.new_files()), 4)
        self.assertRegex(self.new_files()[0].name, rf"^scan-{retro.today()}-\d{{6}}\.md$")
        listing = self.project_cmd("items")
        self.assertIn("C: Task (abcdef12) | repeated call | Read x3", listing)
        self.assertIn("failed calls | 3 (Read x3)", listing)
        self.assertIn("slow call | Bash took 15 min", listing)
        self.assertIn("long pause | 2 pause(s)", listing)
        self.assertNotIn("watch", listing)  # background re-arms are by design

    def test_second_scan_reads_only_new_lines_and_once_a_day(self):
        path = self.write("proj/s1.jsonl", self.session())
        retro.write_json(self.retro / "state.json", {"facts_recheck": retro.today()})  # the weekly line is not this test's
        self.run_cmd("scan")
        self.project_cmd("items")
        self.project_cmd("done")
        self.assertEqual(self.new_files(), [])
        self.write("proj/s1.jsonl", [call("x", "Grep", {"pattern": "a"}, "2026-11-19T11:00:00Z")], mode="a")
        self.assertIn("already scanned today", self.run_cmd("scan"))
        self.assertIn("scanned 1 transcript(s), 0 finding(s)", self.run_cmd("scan", "--force"))
        self.assertEqual(self.new_files(), [])
        self.assertEqual(self.global_state()["offsets"][str(path)], path.stat().st_size)

    def test_partial_last_line_waits(self):
        path = self.projects / "proj" / "s.jsonl"
        path.write_text(json.dumps({"cwd": str(self.repo), **call("a", "Read", {}, "2026-11-19T10:00:00Z")})
                        + "\n{\"type\": \"assi", encoding="utf-8")
        self.run_cmd("scan")
        self.assertEqual(self.global_state()["offsets"][str(path)], path.read_bytes().index(b"\n") + 1)

    # protects: Flow
    def test_a_script_candidate_counts_the_sessions_of_one_command(self):
        for name in ("s1", "s2", "s3"):
            self.write(f"proj/{name}.jsonl", [call("b", "Bash", {"command": "npm  run build -- --mode production"}, "2026-11-19T10:00:00Z")])
        self.run_cmd("scan")
        self.assertIn("3 sessions | script candidate | npm run build -- --mode production", self.project_cmd("items"))

    # protects: Flow
    def test_a_helper_writing_the_same_kind_of_file_in_three_sessions_is_a_rebuilt_artifact(self):
        # Zhratva, 2026-12: the screenshot helper wrote a scenario from scratch in every session (Write or heredoc).
        stamp = "2026-11-19T10:00:00Z"
        specs = [call("w", "Write", {"file_path": "C:/work/a/spec.json",
                                     "content": '{\n  "size": "375x812",\n  "scale": 3,\n  "setup": []}'}, stamp),
                 call("w", "Write", {"file_path": "C:/work/b/shots.json",
                                     "content": '{"size":"2194x1234","scale":2,"setup":[{"goto":"x"}]}'}, stamp),
                 call("w", "Bash", {"command": "D=work/c; cat > $D/probe.json <<'E'\n{\"size\":\"1100x700\","
                                               "\"scale\":1,\n\"setup\":[]}\nE\nweb-kit-shot --spec $D/probe.json"},
                      stamp)]
        for n, entry in enumerate(specs):
            self.write(f"proj/s{n}/subagents/agent-0.jsonl", [entry])
            (self.projects / f"proj/s{n}/subagents/agent-0.meta.json").write_text('{"agentType": "shot-taker"}')
        self.write("proj/s9/subagents/agent-0.jsonl", [call("w", "Write", {"file_path": "C:/work/r.md",
                                                                           "content": "# Report " * 9}, stamp)])
        (self.projects / "proj/s9/subagents/agent-0.meta.json").write_text('{"agentType": "shot-taker"}')
        self.run_cmd("scan")
        listing = self.project_cmd("items")
        self.assertIn("3 sessions | rebuilt artifact | shot-taker writes .json from scratch: {size:0x0,scale:0,setup:",
                      listing)
        self.assertNotIn(".md from scratch", listing)

    # protects: Bug
    # Broke: the scan summed all runs of one subagent type, so short runs read as one repeated call or one huge run
    def test_two_runs_of_one_subagent_type_count_as_two_not_as_one_summed_run(self):
        # Each coder run below stays under the thresholds (2 repeats, 2 errors, 80 calls); summed they would read as
        # "Glob x4", "4 failed calls" and "160 tool calls". One run over a threshold still gets its own line.
        stamp = "2026-11-19T10:00:00Z"
        entries = [call(f"g{n}", "Glob", {"pattern": "*"}, stamp) for n in range(2)]
        entries += [result(f"g{n}", stamp, error=True) for n in range(2)]
        entries += [call(f"w{n}", "Write", {"n": n}, stamp) for n in range(78)]
        for n in range(2):
            self.write(f"proj/s1/subagents/agent-{n}.jsonl", entries)
            (self.projects / f"proj/s1/subagents/agent-{n}.meta.json").write_text('{"agentType": "dev-kit:coder"}')
        self.write("proj/s1/subagents/agent-2.jsonl", [call(f"c{n}", "Glob", {"pattern": "*"}, stamp) for n in range(3)])
        (self.projects / "proj/s1/subagents/agent-2.meta.json").write_text('{"agentType": "dev-kit:coder"}')
        self.assertIn("scanned 3 transcript(s)", self.run_cmd("scan"))  # one window per run
        listing = self.project_cmd("items")
        self.assertEqual(listing.count("s1 / subagent dev-kit:coder |"), 1, listing)
        self.assertIn("s1 / subagent dev-kit:coder | repeated call | Glob x3", listing)
        self.assertNotIn("failed calls", listing)
        self.assertNotIn("many calls", listing)

    # protects: Rule
    def test_a_script_candidate_over_several_projects_goes_to_the_plugins_own_project(self):
        other = make_repo(self.tmp / "other")
        command = {"command": "npm  run build -- --mode production"}
        self.write("proj/s1.jsonl", [call("b", "Bash", command, "2026-11-19T10:00:00Z")])
        self.write("proj2/s2.jsonl", [call("b", "Bash", command, "2026-11-19T10:00:00Z")], cwd=other)
        self.write("proj2/s3.jsonl", [call("b", "Bash", command, "2026-11-19T10:00:00Z")], cwd=other)
        self.run_cmd("scan")
        root = folder_naming.main_checkout(Path(retro.__file__).resolve().parents[3])
        plugin = self.set_folder(subscriptions.default_project(root).name)
        self.assertIn("2 project(s) | 3 sessions | script candidate", self.new_text(plugin))
        self.assertNotIn("script candidate", self.new_text())
        self.assertNotIn("script candidate", self.new_text(self.set_folder("other")))

    # protects: Rule
    def test_owner_notes_are_sorted_by_their_project_field_once(self):
        other = make_repo(self.tmp / "Other")
        self.write("proj/s1.jsonl", [call("a", "Read", {}, "2026-11-19T10:00:00Z")])
        self.write("proj/s2.jsonl", [call("a", "Read", {}, "2026-11-19T10:00:00Z")], cwd=other)
        notes = self.retro / "notes.md"
        self.retro.mkdir(parents=True, exist_ok=True)
        notes.write_text("﻿- 2026-11-19 | repo | C: X | correction | for repo\n"
                         "- 2026-11-19 | OTHER | C: Y | wrong order | for other, case ignored\n"
                         "- 2026-11-19 | stranger | C: Z | correction | no such project: dropped\n", encoding="utf-8")
        self.run_cmd("scan")
        self.assertIn("for repo", self.new_text())
        self.assertNotIn("for other", self.new_text())
        self.assertIn("for other, case ignored", self.new_text(self.set_folder("Other")))
        self.assertNotIn("no such project", self.new_text() + self.new_text(self.set_folder("Other")))
        with open(notes, "a", encoding="utf-8") as handle:
            handle.write("- 2026-11-20 | repo | C: X | correction | later line\n")
        self.run_cmd("scan", "--force")
        text = self.new_text()
        self.assertEqual(text.count("for repo"), 1)  # the first line is not sorted again
        self.assertIn("later line", text)

    # protects: Bug
    def test_notes_written_to_the_old_dev_kit_path_are_read_too_and_the_copied_ones_once(self):
        # The owner's global docs still tell agents to write ~/.claude/dev-kit/retro/notes.md.
        old = self.tmp / "old-retro"
        old.mkdir()
        self.write("proj/s1.jsonl", [call("a", "Read", {}, "2026-11-19T10:00:00Z")])
        first = "- 2026-11-19 | repo | C: X | correction | before the copy\n"
        (old / "notes.md").write_text(first, encoding="utf-8")
        with mock.patch.dict(os.environ, {rules_dir.OLD_ENV: str(old)}):
            self.run_cmd("scan")  # the first run copies the old folder: the line is in both files
            self.assertEqual(self.new_text().count("before the copy"), 1, "a copied line is read once")
            with open(old / "notes.md", "a", encoding="utf-8") as handle:
                handle.write("- 2026-11-20 | repo | C: X | correction | from the old path\n")
            with open(self.retro / "notes.md", "a", encoding="utf-8") as handle:
                handle.write("- 2026-11-20 | repo | C: Y | correction | from the new path\n")
            self.run_cmd("scan", "--force")
            text = self.new_text()
            self.assertEqual(text.count("from the old path"), 1)
            self.assertEqual(text.count("from the new path"), 1)
            self.assertLess(text.index("from the new path"), text.index("from the old path"), "the new file is read first")
            self.assertEqual(text.count("before the copy"), 1)
            self.run_cmd("scan", "--force")
            self.assertEqual(self.new_text().count("from the old path"), 1, "the old line is not read again")

    # protects: Flow
    def test_token_findings_come_from_spend_kit_and_go_to_the_project_of_their_cwd(self):
        plain = make_repo(self.tmp / "plain", retro_project=False)
        coder = {"type": "custom-title", "customTitle": "C: Long"}
        for session, cwd in (("long1234", self.repo), ("other567", plain)):
            self.write(f"proj/{session}.jsonl", [coder, assistant(f"{session}m", "claude-sonnet-5-5", {"output_tokens": 10},
                                                                 "2026-11-19T10:00:00Z")], cwd=cwd)
            self.write(f"proj/{session}/subagents/agent-0.jsonl",
                       [assistant(f"{session}a", "claude-opus-5-5", {"output_tokens": 1000}, "2026-11-19T10:00:00Z")], cwd=cwd)
            (self.projects / f"proj/{session}/subagents/agent-0.meta.json").write_text('{"agentType": "dev-kit:coder"}')
        self.write("proj/retro123.jsonl", [{"type": "custom-title", "customTitle": "Retro: repo"},
                                           assistant("rm", "claude-sonnet-5-5", {"output_tokens": 10}, "2026-11-19T10:00:00Z")])
        self.write("proj/retro123/subagents/agent-0.jsonl",
                   [assistant("ra", "claude-opus-5-5", {"output_tokens": 1000}, "2026-11-19T10:00:00Z")])
        (self.projects / "proj/retro123/subagents/agent-0.meta.json").write_text('{"agentType": "dev-kit:coder"}')
        self.run_cmd("scan")
        listing = self.project_cmd("items")
        self.assertIn("C: Long (long1234) / subagent dev-kit:coder | opus coder | 7.5k units\n", listing)  # under 10 Sonnet runs: no ratio
        self.assertNotIn("other567", listing)  # a project with no lead: the log only
        self.assertNotIn("retro123", listing)  # a retro session's own findings are dropped
        log = (self.retro / f"scan-{retro.today()}.md").read_text(encoding="utf-8")
        self.assertIn("(other567) / subagent dev-kit:coder | opus coder", log)
        self.assertNotIn("(retro123) / subagent", log)
        self.assertIn("## Spend", log)  # the table is evidence, not a finding
        self.assertNotIn("## Spend", listing)
        self.assertIn("| dev-kit:coder | opus | 3 | ", log)  # the retro session's run counts in the spend table
        self.assertLess(listing.index("## Priority"), listing.index("## New findings"))

    # protects: Edge
    def test_a_scan_without_spend_kit_still_finds_the_rest(self):
        self.write("proj/abcdef1234.jsonl", self.session())
        with mock.patch.dict(os.environ, {"SPEND_KIT_BIN": str(self.tmp / "none")}):  # a path that is no file
            self.assertIsNone(retro.slot_plugin.command("paid-api"))
            self.assertIn("scanned 1 transcript(s)", self.run_cmd("scan"))
        self.assertEqual(sum(len(retro.read_lines(path)) for path in self.new_files()), 4)

    def test_first_scan_skips_old_files(self):
        path = self.write("proj/old.jsonl", self.session())
        os.utime(path, (0, 0))
        self.assertIn("scanned 0 transcript(s)", self.run_cmd("scan"))

    # protects: Rule
    def test_a_folder_belongs_to_the_retro_project_of_its_checkout_even_when_its_worktree_is_gone(self):
        worktree = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", str(worktree), "-b", "side")
        plain = make_repo(self.tmp / "plain", retro_project=False)
        mapper = retro.Mapper()
        project = mapper.project_of_cwd(str(self.repo))
        self.assertEqual((project.name, project.folder), ("repo", folder_naming.folder_name(self.repo)))
        gone = str(self.repo / ".claude" / "worktrees" / "gone")
        for cwd in (str(worktree), str(self.repo / ".claude"), gone, gone + "\\sub", gone.replace("\\", "/"),
                    str(self.repo) + "\\.CLAUDE\\worktrees\\gone"):
            self.assertEqual(mapper.project_of_cwd(cwd), project, cwd)
        folder = self.tmp / "no-git"
        folder.mkdir()
        for cwd in (str(plain), str(plain / ".claude" / "worktrees" / "gone"), str(folder), str(self.tmp / "missing"),
                    "", None):
            self.assertIsNone(mapper.project_of_cwd(cwd), cwd)

    # protects: Rule
    def test_findings_of_other_projects_are_not_routed_but_stay_in_the_log(self):
        plain = make_repo(self.tmp / "plain", retro_project=False)
        other = self.write("proj/abcdef01.jsonl", self.session(), cwd=plain)
        self.write("proj/12345678.jsonl", self.session())
        self.run_cmd("scan")
        text = self.new_text()
        self.assertIn("(12345678)", text)
        self.assertNotIn("(abcdef01)", text)
        log = (self.retro / f"scan-{retro.today()}.md").read_text(encoding="utf-8")
        self.assertIn("(abcdef01)", log)  # the human log keeps it
        state = self.global_state()
        self.assertEqual(state["offsets"][str(other)], other.stat().st_size)
        self.write("proj/abcdef01.jsonl", self.session(), mode="a", cwd=plain)
        self.run_cmd("scan", "--force")
        self.assertEqual(self.new_text(), text)

    # protects: Flow
    def test_claude_app_failures_of_any_transcript_go_to_claudedevkit_not_to_their_own_project(self):
        _, devkit = self.devkit_project()
        plain = make_repo(self.tmp / "plain", retro_project=False)
        stamp = "2026-11-19T10:00:00Z"
        failure = [call("m", "SendMessage", {"to": "x"}, stamp),
                   send_result("m", stamp, False, "No agent named 'x' is reachable. Use ListAgents")]
        self.write("proj/lead1234.jsonl", failure)  # a project with a lead
        self.write("proj/home1234.jsonl", self.session() + failure, cwd=plain)  # a folder with no lead
        self.run_cmd("scan")
        text = self.new_text(devkit)
        self.assertIn("- proj | lead1234 | claude app | SendMessage: No agent named 'x' is reachable.", text)
        self.assertIn("- proj | C: Task (home1234) | claude app | SendMessage: No agent named 'x' is reachable.", text)
        self.assertNotIn("failed calls", text)  # the other findings of a no-lead project keep their routing
        self.assertNotIn("claude app", self.new_text())  # not the lead project that the transcript belongs to
        log = (self.retro / f"scan-{retro.today()}.md").read_text(encoding="utf-8")
        self.assertEqual(log.count("claude app | SendMessage"), 2)
        self.assertIn("C: Task (home1234) | failed calls", log)

    # protects: Rule
    def test_a_tool_use_and_tool_result_written_twice_count_once(self):
        stamp = "2026-11-19T10:00:00Z"
        entries = []
        for n in range(2):  # two failed calls: below the failed-calls and repeat thresholds when counted once
            entries += [call(f"t{n}", "Bash", {"command": "ls"}, stamp), result(f"t{n}", stamp, error=True)]
        doubled = []
        for entry in entries:
            doubled += [entry, entry]
        once, twice = (retro.analyse([json.dumps(e) for e in lines]) for lines in (entries, doubled))
        self.assertEqual((twice["calls"], twice["errors"], twice["repeats"]), (once["calls"], once["errors"], once["repeats"]))
        self.assertEqual(retro.findings_of(twice), retro.findings_of(once))
        self.assertEqual((once["errors"], sum(once["repeats"].values())), (2, 2))

    # protects: Bug
    # Broke: the same plan sent again with update_plan read as a repeated call; a plan update is progress, not a loop
    def test_plan_updates_are_no_repeated_call(self):
        stamp = "2026-11-19T10:00:00Z"
        plan = {"items": [{"content": "Write the fix", "status": "in_progress"}]}
        entries = []
        for n in range(4):
            entries += [call(f"p{n}", "mcp__ccd_turn__update_plan", plan, stamp), result(f"p{n}", stamp)]
        self.assertEqual(sum(retro.analyse([json.dumps(e) for e in entries])["repeats"].values()), 0)

    # protects: Bug
    # Broke: a tester's same clicks and snapshots in the headless browser read as a repeated call
    def test_headless_browser_steps_are_no_repeated_call_but_other_repeats_are(self):
        stamp = "2026-11-19T10:00:00Z"
        entries = []
        for n in range(4):
            entries += [call(f"b{n}", "mcp__plugin_web-kit_headless__browser_click", {"ref": "e5"}, stamp),
                        call(f"r{n}", "Read", {"file_path": "a.md"}, stamp)]
        found = retro.findings_of(retro.analyse([json.dumps(e) for e in entries]))
        self.assertEqual([(kind, detail.split(":")[0]) for kind, detail in found], [("repeated call", "Read x4")])

    # protects: Rule
    def test_claude_app_failures_are_found_by_the_tool_not_by_the_words(self):
        stamp = "2026-11-19T10:00:00Z"
        entries = []
        for n in range(3):  # the same failure with another session id each time is one line
            entries += [call(f"s{n}", "SendMessage", {}, stamp),
                        send_result(f"s{n}", stamp, False, f"Failed to send to cse_0{n}ab: HTTP 409 - not active")]
        entries += [call("a", "Agent", {}, stamp),
                    app_result("a", stamp, "<tool_use_error>Concurrent subagent limit reached.</tool_use_error>", True)]
        not_found = [
            call("ok", "SendMessage", {}, stamp), send_result("ok", stamp, True, "Sent"),
            call("b", "Bash", {}, stamp), app_result("b", stamp, '{"success": false, "message": "No agent named"}'),
            call("h", "Agent", {}, stamp),
            app_result("h", stamp, "PreToolUse:Agent hook error: subagent type 'x' is not a narrow agent", True),
            call("r", "SendMessage", {}, stamp), send_result("r", stamp, False, "2 agents are named 'x'. Re-send with the ref"),
            call("p", "Agent", {}, stamp), app_result("p", stamp, "Concurrent subagent limit reached.")]  # no is_error
        found = [f for f in retro.findings_of(retro.analyse([json.dumps(e) for e in entries + not_found]))
                 if f[0] == "claude app"]
        self.assertEqual(found, [("claude app", "SendMessage x3: Failed to send to cse_<id>: HTTP 409 - not active"),
                                 ("claude app", "Agent: Concurrent subagent limit reached.")])

    # protects: Edge
    def test_claude_app_failures_stay_in_the_log_when_claudedevkit_is_not_a_known_project(self):
        stamp = "2026-11-19T10:00:00Z"
        self.write("proj/lead1234.jsonl", [call("s", "SendMessage", {}, stamp), send_result("s", stamp, False, "gone")])
        self.run_cmd("scan")
        self.assertEqual(self.new_files(), [])
        self.assertIn("| claude app | SendMessage: gone", (self.retro / f"scan-{retro.today()}.md").read_text(encoding="utf-8"))

    # protects: Flow
    def test_a_higher_claude_code_version_makes_one_line_and_the_first_run_none(self):
        path, devkit = self.devkit_project()

        def scan_with(version):
            self.write("proj/s1.jsonl", [{"type": "system", "version": version}], mode="a")
            self.run_cmd("scan", "--force")
            return self.new_text(devkit).count("claude app | updated")

        self.assertEqual(scan_with("2.1.330"), 0)  # the first run stores it silently
        self.assertEqual(self.global_state()["claude_version"], "2.1.330")
        self.assertEqual(scan_with("2.1.331"), 1)
        self.assertIn("- ClaudeDevKit | - | claude app | updated 2.1.330 -> 2.1.331", self.new_text(devkit))
        self.assertEqual(scan_with("2.1.331"), 1)  # not again
        self.assertEqual(scan_with("2.1.99"), 1)  # a resumed old session lowers nothing
        self.assertEqual(self.global_state()["claude_version"], "2.1.331")
        self.assertIn("claude code: 2.1.331\n", self.project_cmd("items", project=path))

    # protects: Flow
    def test_the_weekly_recheck_line_goes_to_claudedevkit_once_in_seven_days(self):
        _, devkit = self.devkit_project()
        self.write("proj/s1.jsonl", [{"type": "system", "version": "2.1.330"}])

        def scan_on(day):
            with mock.patch.object(retro, "today", return_value=day):
                self.run_cmd("scan", "--force")
            return self.new_text(devkit).count("- ClaudeDevKit | - | claude app | weekly re-check due")

        self.assertEqual(scan_on("2099-01-01"), 1)  # the first full scan asks for the re-check
        self.assertEqual(scan_on("2099-01-01"), 1)  # not again on the same day
        self.assertEqual(scan_on("2099-01-07"), 1)  # nor on day 6
        self.assertEqual(self.global_state()["facts_recheck"], "2099-01-01")
        self.assertEqual(scan_on("2099-01-08"), 2)  # day 7: due again
        self.assertEqual(self.global_state()["facts_recheck"], "2099-01-08")

    # protects: Bug
    def retro_session(self, title="Retro: repo", session="abcdef1234"):
        """The transcript of a retro session with findings of its own and of a subagent."""
        entries = [{"type": "custom-title", "customTitle": title}] + self.session()[1:]  # [0] is another title
        entries.append(assistant("a", "claude-sonnet-5-5", {"output_tokens": 500}, "2026-11-19T10:40:00Z"))
        self.write(f"proj/{session}/subagents/agent-0.jsonl", [call(f"c{n}", "Glob", {"pattern": "*"},
                                                                    "2026-11-19T10:00:00Z") for n in range(3)])
        return self.write(f"proj/{session}.jsonl", entries)

    # protects: Bug
    def test_the_findings_of_a_retro_session_and_its_subagents_are_dropped_by_the_full_scan(self):
        self.retro_session()
        self.write("proj/12345678.jsonl", [{"type": "custom-title", "customTitle": "C: Task"}] + self.session())
        self.run_cmd("scan")
        text = self.new_text()
        self.assertIn("(12345678)", text)  # an ordinary session still counts
        self.assertNotIn("abcdef12", text)
        log = (self.retro / f"scan-{retro.today()}.md").read_text(encoding="utf-8")
        self.assertEqual([line for line in log.splitlines() if line.startswith("- ") and "abcdef12" in line], [])
        self.assertIn("| Retro: repo (abcdef12) |", log)  # the spend table is not a finding; its tokens still count

    # protects: Bug
    def test_the_findings_of_a_retro_session_are_dropped_by_the_transcript_scan_too(self):
        main = self.retro_session()
        self.run_cmd("scan", "--transcript", str(main))
        self.assertEqual(self.new_files(), [])

    # protects: Edge
    def test_a_docs_session_and_sessions_under_the_old_titles_are_dropped_too(self):
        for index, title in enumerate(("Docs: repo", "Ретро: repo", "Документація: repo")):
            with self.subTest(title=title):
                main = self.retro_session(title, f"abcdef{index}0")
                self.run_cmd("scan", "--transcript", str(main))
                self.assertEqual(self.new_files(), [])

    # protects: Edge
    def test_a_transcript_with_no_cwd_yet_is_read_unrouted_and_its_later_lines_are_routed(self):
        path = self.projects / "proj" / "abcdef01.jsonl"
        path.write_text(json.dumps({"type": "custom-title", "customTitle": "C: Task"}) + "\n", encoding="utf-8")
        self.run_cmd("scan")
        self.assertEqual(self.new_files(), [])
        self.write("proj/abcdef01.jsonl", self.session(), mode="a")
        self.run_cmd("scan", "--force")
        self.assertIn("failed calls | 3 (Read x3)", self.new_text())

    # protects: Flow
    def test_a_full_scan_writes_one_new_file_per_project_with_only_its_own_findings(self):
        other = make_repo(self.tmp / "other")
        self.write("proj/abcdef01.jsonl", self.session())
        self.write("proj2/12345678.jsonl", self.session(), cwd=other)
        self.run_cmd("scan")
        mine, theirs = self.new_files(), self.new_files(self.set_folder("other"))
        self.assertEqual((len(mine), len(theirs)), (1, 1))
        self.assertIn("(abcdef01)", mine[0].read_text(encoding="utf-8"))
        self.assertNotIn("(12345678)", mine[0].read_text(encoding="utf-8"))
        self.assertIn("(12345678)", theirs[0].read_text(encoding="utf-8"))
        everything = (self.retro / f"scan-{retro.today()}.md").read_text(encoding="utf-8")
        self.assertIn("(abcdef01)", everything)  # the human log keeps all lines
        self.assertIn("(12345678)", everything)
        self.assertEqual(json.loads((self.pfolder / "state.json").read_text(encoding="utf-8"))["root"], str(self.repo))

    # protects: Flow
    def test_a_transcript_scan_reads_only_that_session_into_its_own_file(self):
        stamp = "2026-11-19T10:00:00Z"
        main = self.write("proj/abcdef1234.jsonl", self.session())
        agent = self.write("proj/abcdef1234/subagents/agent-0.jsonl", [call(f"c{n}", "Glob", {"pattern": "*"}, stamp) for n in range(3)])
        (self.projects / "proj/abcdef1234/subagents/agent-0.meta.json").write_text('{"agentType": "dev-kit:coder"}')
        other = self.write("proj/99999999.jsonl", self.session())
        self.run_cmd("scan", "--transcript", str(main))
        files = self.new_files()
        self.assertEqual(len(files), 1)
        self.assertRegex(files[0].name, rf"^{retro.today()}-abcdef12-\d{{6}}\.md$")
        text = files[0].read_text(encoding="utf-8")
        self.assertIn("C: Task (abcdef12) | repeated call | Read x3", text)
        self.assertIn("(abcdef12) / subagent dev-kit:coder | repeated call | Glob x3", text)
        state = self.global_state()
        self.assertEqual((state["offsets"][str(main)], state["offsets"][str(agent)]),
                         (main.stat().st_size, agent.stat().st_size))
        self.assertNotIn(str(other), state["offsets"])  # another session is the full scan's
        self.assertEqual(state["last_scan"], "")  # and the day's full scan is still to come
        self.run_cmd("scan", "--transcript", str(main))
        self.assertEqual(len(self.new_files()), 1)  # nothing new: no file
        self.run_cmd("scan")
        self.assertEqual(len(self.new_files()), 2)
        self.assertEqual(self.new_text().count("(abcdef12)"), 4 + 1)  # the main findings once, plus the subagent's

    # protects: Edge
    def test_a_transcript_scan_with_nothing_found_writes_no_file(self):
        path = self.write("proj/abcdef1234.jsonl", [call("a", "Read", {}, "2026-11-19T10:00:00Z")])
        self.run_cmd("scan", "--transcript", str(path))
        self.assertEqual(self.new_files(), [])
        self.assertEqual(self.global_state()["offsets"][str(path)], path.stat().st_size)

    # protects: Rule
    def test_a_held_lock_stops_a_transcript_scan_and_a_stale_lock_is_taken(self):
        main = self.write("proj/abcdef1234.jsonl", self.session())
        lock = self.retro / retro.LOCK_NAME
        self.retro.mkdir(parents=True)
        lock.write_text("1", encoding="ascii")
        with mock.patch.object(retro, "LOCK_WAIT_TRANSCRIPT_S", 0.2), mock.patch.object(retro, "LOCK_WAIT_FULL_S", 0.2):
            self.assertEqual(self.run_cmd("scan", "--transcript", str(main)), "")  # quiet, nothing changed
            self.assertIn("scan busy", self.run_cmd("scan"))
        self.assertEqual(self.new_files(), [])
        self.assertFalse((self.retro / "state.json").exists())
        self.assertTrue(lock.exists())
        old = time.time() - retro.LOCK_STALE_S - 5
        os.utime(lock, (old, old))
        self.run_cmd("scan", "--transcript", str(main))
        self.assertEqual(len(self.new_files()), 1)
        self.assertFalse(lock.exists())  # released

class RetroCommandsTestCase(RetroFixture):
    """`items`, `done`, `add` and the two hooks, on item folders written by hand."""

    def put(self, rel, text):
        """A file of the project's own set (`new/...`, `items/...`), or of its state folder (`state.*`)."""
        path = (self.pfolder if rel.startswith("state.") else self.folder) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def project_state(self):
        return json.loads((self.pfolder / "state.json").read_text(encoding="utf-8"))

    def exit_code(self, *args):
        err = io.StringIO()
        with mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", err):
            return retro.main(list(args)), err.getvalue()

    # protects: Flow
    def test_items_shows_the_folder_new_findings_priority_first_items_and_the_landed_fix_count(self):
        day = datetime.date.today()
        self.put("new/scan-a.md", "- repo | S (12345678) | repeated call | Read x3\n"
                                  "- repo | S (12345678) | token spend | 2026-11-19: spent 1%\n")
        self.put("items/stale-doc.md", "# stale doc\n- status: fixed\n- kind: rule gap\n"
                                       "- seen: 2026-11-19 | s1\n- seen: 2026-11-20 | s2\n"
                                       f"- fix: {day} | repo | abc1234 | CLAUDE.md | -\n"
                                       f"- fix: {day - datetime.timedelta(days=6)} | older | trivial\n"
                                       f"- fix: {day - datetime.timedelta(days=7)} | too old | trivial\n")
        self.put("items/other.md", "- status: open\n")
        # The cap counts the fixes the retro landed (the done list), not the hand-written `fix:` lines above of
        # `check-<slug>` items that record other sessions' plugin commits.
        self.put("items/check-x.md", f"# plugin commit\n- status: fixed\n- fix: {day} | repo | abc9999 | CLAUDE.md | plugin commit\n")
        self.retro.mkdir(parents=True, exist_ok=True)
        retro.fixes.record(self.retro, "repo", "stale-doc", "fixed", "t", day)
        retro.fixes.record(self.retro, "repo", "stale-doc", "sign added", "t", day - datetime.timedelta(days=6))
        retro.fixes.record(self.retro, "repo", "stale-doc", "fixed", "t", day - datetime.timedelta(days=7))  # too old
        retro.fixes.record(self.retro, "alpha", "stale-doc", "fixed", "t", day)  # another set
        out = self.project_cmd("items")
        self.assertEqual(out.splitlines()[:3], [str(self.retro / retro.SETS_FOLDER), "sets: repo", "last review: never"])
        self.assertLess(out.index("token spend"), out.index("## New findings"))
        self.assertLess(out.index("## New findings"), out.index("repeated call"))
        self.assertIn("\nstale-doc | fixed | rule gap | sightings 2 | cost 0%\n", out)
        self.assertIn("\nother | open | ? | sightings 0 | cost 0%\n", out)
        self.assertTrue(out.rstrip().endswith(f"landed fixes in the last 7 days (repo): 2 of {retro.FIXES_PER_WEEK}"), out)
        self.assertIn(f"### repo ({self.folder / 'items'})\n", out)
        self.assertEqual(self.project_state()["shown"], ["repo/scan-a.md"])

    # protects: Rule
    def test_a_folder_of_another_project_gets_exit_code_2(self):
        plain = make_repo(self.tmp / "plain", retro_project=False)
        for command in (("items",), ("done",), ("add", "--text", "x"), ("check",)):
            code, err = self.exit_code(*command, "--project", str(plain))
            self.assertEqual(code, 2, command)
            self.assertIn("no retro project", err)

    # protects: Flow
    def test_done_moves_what_items_showed_and_leaves_later_findings_and_prunes_old_seen_files(self):
        self.put("new/a.md", "- one\n")
        self.put("seen/a.md", "- earlier file of the same name\n")
        old = self.put("seen/old.md", "- old\n")
        long_ago = time.time() - (retro.SEEN_DAYS + 1) * 86400
        os.utime(old, (long_ago, long_ago))
        self.put("seen/recent.md", "- recent\n")
        self.project_cmd("items")
        self.put("new/b.md", "- came after items\n")
        self.assertIn("1 file(s)", self.project_cmd("done"))
        self.assertEqual([path.name for path in self.new_files()], ["b.md"])
        seen = sorted(path.name for path in (self.folder / "seen").iterdir())
        self.assertEqual(len(seen), 3)  # the earlier a.md kept, the moved one beside it, recent.md; old.md deleted
        self.assertIn("recent.md", seen)
        self.assertNotIn("old.md", seen)
        state = self.project_state()
        self.assertNotIn("shown", state)
        self.assertIsNotNone(retro.parse_time(state["last_review"]))
        self.assertIn("0 file(s)", self.project_cmd("done"))  # nothing shown since: b.md stays new
        self.assertEqual([path.name for path in self.new_files()], ["b.md"])
        self.assertRegex(self.project_cmd("items").splitlines()[2], r"^last review: \d{4}-\d\d-\d\d \d\d:\d\d$")

    # protects: Flow
    def test_add_writes_a_file_of_its_own_marked_with_the_sender(self):
        self.project_cmd("add", "--text", "agents open the\nwrong file", "--from", "Zhratva")
        self.project_cmd("add", "--text", "second", "--from", "Zhratva")
        files = self.new_files()
        self.assertEqual(len(files), 2)  # two adds in one second do not share a file
        for path in files:
            self.assertRegex(path.name, r"^add-\d{4}-\d\d-\d\d-\d{6}-[0-9a-f]{6}\.md$")
        self.assertIn(f"- {datetime.date.today()} | from Zhratva | agents open the wrong file\n", self.new_text())
        start = Path.cwd()
        self.addCleanup(os.chdir, start)
        os.chdir(make_repo(self.tmp / "Prishch", retro_project=False))
        self.project_cmd("add", "--text", "from cwd")
        self.assertIn(" | from Prishch | from cwd\n", self.new_text())

    # protects: Flow
    def test_project_accepts_the_repository_folder_name_of_a_known_project_in_any_case(self):
        retro.save_project(self.pfolder, {"root": str(self.repo)})  # recorded by the scan or a session start
        start = Path.cwd()
        self.addCleanup(os.chdir, start)
        os.chdir(make_repo(self.tmp / "Prishch", retro_project=False))  # another project's session
        self.run_cmd("add", "--text", "agents open the wrong file", "--project", "REPO", "--from", "Prishch")
        self.assertIn("from Prishch | agents open the wrong file", self.new_text())
        self.assertEqual(self.run_cmd("items", "--project", "Repo").splitlines()[1], "sets: repo")
        code, err = self.exit_code("add", "--text", "x", "--project", "stranger")  # no such name: a folder, not a project
        self.assertEqual(code, 2)
        self.assertIn("no retro project", err)

    # protects: Rule
    def test_a_locked_project_state_is_not_changed_by_commands_and_a_stale_lock_is_taken(self):
        self.scanned_today()
        self.put("new/a.md", "- finding\n")
        lock = self.put("state.lock", "1")
        with mock.patch.object(retro, "PROJECT_LOCK_WAIT_S", 0.2):
            for command in (("items",), ("done",)):
                code, err = self.exit_code(*command, "--project", str(self.repo))
                self.assertEqual(code, 1, command)
                self.assertIn("locked", err)
            self.assertEqual(self.retro_start()[:2], (1, []))  # `start` cannot stamp: it starts nothing
        self.assertFalse((self.pfolder / "state.json").exists())
        old = time.time() - retro.PROJECT_LOCK_STALE_S - 5
        os.utime(lock, (old, old))
        self.assertEqual(len(self.retro_start()[1]), 1)  # a stale lock is taken: the retro session starts
        self.assertFalse(lock.exists())  # released
        self.assertIn("retro_started", self.project_state())

    # protects: Flow
    def test_the_detached_start_on_windows_hides_the_window_and_retries_without_breakaway(self):
        calls = []

        def popen(argv, **options):
            calls.append(options.get("creationflags"))
            if len(calls) == 1:
                raise PermissionError("the job forbids breakaway")

        flags = retro.CREATE_NO_WINDOW | retro.CREATE_NEW_PROCESS_GROUP
        with mock.patch.object(retro, "WINDOWS", True), mock.patch.object(retro.subprocess, "Popen", popen):
            retro.spawn(["x"])
        self.assertEqual(calls, [flags | retro.CREATE_BREAKAWAY_FROM_JOB, flags])
        self.assertEqual(flags & 0x00000008, 0)  # no DETACHED_PROCESS: it would cancel CREATE_NO_WINDOW
        calls.clear()
        with mock.patch.object(retro, "WINDOWS", False), mock.patch.object(retro.subprocess, "Popen") as other:
            retro.spawn(["x"], cwd="somewhere")
        self.assertTrue(other.call_args.kwargs["start_new_session"])
        self.assertEqual(other.call_args.kwargs["cwd"], "somewhere")

    def retro_state(self, **values):
        retro.save_project(self.pfolder, {"root": str(self.repo), **values})

    def start(self, title="C: task", cwd=None, session_id="s-1", claude="fake-claude"):
        """hook_start with the spawn recorded; returns the recorded commands."""
        spawned = []
        with mock.patch.object(retro, "spawn", lambda argv, cwd=None: spawned.append((argv, cwd))), \
                mock.patch.object(claude_path, "find_claude", return_value=claude), \
                mock.patch.dict(os.environ):
            os.environ.pop(retro.NO_START_ENV, None)
            retro.hook_start({"cwd": str(cwd or self.repo), "session_id": session_id, "session_title": title})
        return spawned

    def scanned_today(self):
        self.retro.mkdir(parents=True, exist_ok=True)
        (self.retro / "state.json").write_text(json.dumps({"offsets": {}, "last_scan": retro.today()}), encoding="utf-8")

    # protects: Rule
    def test_a_retro_session_start_does_nothing_so_the_retro_never_starts_itself(self):
        self.put("new/a.md", "- finding\n")
        for title in ("Retro: repo", "Docs: repo", "Ретро: repo", "Документація: repo"):  # the old titles too
            self.assertEqual(self.start(title=title, session_id="retro-1"), [], title)
        self.assertFalse((self.pfolder / "state.json").exists())  # not even a root record

    # protects: Rule
    def test_a_session_of_another_project_starts_nothing_and_leaves_no_folder(self):
        plain = make_repo(self.tmp / "plain", retro_project=False)
        self.assertEqual(self.start(cwd=plain), [])
        self.assertFalse(self.retro.exists())

    # protects: Flow
    def test_the_daily_full_scan_starts_once_when_the_lock_is_free(self):
        scan = [retro.sys.executable, "-X", "utf8", str(Path(retro.__file__).resolve()), "scan", "--then-daily"]
        self.assertEqual([argv for argv, _ in self.start()], [scan])
        self.scanned_today()
        self.assertEqual(self.start(), [])
        (self.retro / "state.json").write_text(json.dumps({"offsets": {}, "last_scan": "2000-01-01"}), encoding="utf-8")
        lock = self.retro / retro.LOCK_NAME
        lock.write_text("1", encoding="ascii")
        self.assertEqual(self.start(), [])  # a scan is running
        old = time.time() - retro.LOCK_STALE_S - 5
        os.utime(lock, (old, old))
        self.assertEqual([argv for argv, _ in self.start()], [scan])  # a stale lock does not hold it

    def findings(self, count, name="new/a.md"):
        self.put(name, "".join(f"- repo | S (1234567{n}) | many calls | x{n}\n" for n in range(count)))

    def retro_start(self, claude="fake-claude", memory=None):
        """`rules-kit start` with the spawn recorded; `(exit code, recorded commands, output)`. `memory`: the pc-memory argv."""
        spawned = []
        out = io.StringIO()
        with mock.patch.object(retro, "spawn", lambda argv, cwd=None: spawned.append((argv, cwd))), \
                mock.patch.object(claude_path, "find_claude", return_value=claude), \
                mock.patch.object(retro.slot_plugin, "command", return_value=memory), \
                mock.patch.dict(os.environ), mock.patch("sys.stdout", out), mock.patch("sys.stderr", io.StringIO()):
            os.environ.pop(retro.NO_START_ENV, None)
            code = retro.main(["start", "--project", str(self.repo)])
        return code, spawned, out.getvalue()

    def due(self, *args):
        """The `due` lines of the retro project as `(reason, detail)`."""
        return [tuple(line.split(" | ")[3:5]) for line in self.project_cmd("due", *args).splitlines()]

    def due_reasons(self):
        return [reason for reason, _ in self.due() if reason not in ("report", "signals")]

    # protects: Flow
    def test_the_hook_starts_no_retro_and_the_lead_starts_it_with_start_until_its_review(self):
        self.scanned_today()
        command = ["fake-claude", "--bg", "--name", "Retro: repo", "--settings", str(retro.NO_REMOTE_CONTROL), "--model", "sonnet", "--effort", "medium",
                   "--permission-mode", "bypassPermissions", "--", "/rules-kit:retro"]  # sonnet: the approver (opus) is another model
        self.findings(5)
        self.assertEqual(self.start(), [])  # the SessionStart hook never starts a retro now
        self.assertNotIn("retro_started", self.project_state())
        code, spawned, out = self.retro_start(claude=None)
        self.assertEqual((code, spawned), (1, []))  # no claude command: no stamp
        self.assertIn("no claude command", out)
        self.assertNotIn("retro_started", self.project_state())
        self.assertEqual(self.retro_start(), (0, [(command, str(self.repo))], "started: Retro: repo\n"))
        self.assertIsNotNone(retro.parse_time(self.project_state()["retro_started"]))
        code, spawned, out = self.retro_start()
        self.assertEqual((code, spawned), (1, []))  # started a moment ago and not reviewed: it still runs
        self.assertIn("still runs", out)
        hours = lambda value: (retro.now_utc() - datetime.timedelta(hours=value)).isoformat()  # noqa: E731
        self.retro_state(retro_started=hours(retro.START_GUARD_HOURS + 1))
        self.assertEqual(len(self.retro_start()[1]), 1)  # a start that long ago is dead
        self.retro_state(retro_started=hours(2), last_review=hours(1))
        self.assertEqual(len(self.retro_start()[1]), 1)  # reviewed after its start: finished

    # protects: Flow
    def test_the_retro_goes_through_the_queue_for_the_pcs_memory(self):
        argv, folder = self.retro_start(memory=["py", "pc_memory.py"])[1][0]
        self.assertEqual((argv, folder), (["py", "pc_memory.py", "session", "--name", "Retro: repo", "--cwd", str(self.repo), "--arg=--settings",
                                           f"--arg={retro.NO_REMOTE_CONTROL}", "--model", "sonnet", "--effort", "medium",
                                           "--prompt", "/rules-kit:retro"], str(self.repo)))

    # protects: Rule
    def test_a_stamp_with_no_retro_session_does_not_block_a_start(self):
        stamp = (retro.now_utc() - datetime.timedelta(minutes=retro.START_GRACE_MINUTES + 5)).isoformat()
        self.retro_state(retro_started=stamp)
        self.assertEqual(len(self.retro_start()[1]), 1)  # cut off before its spawn: no session, so it starts
        self.retro_state(retro_started=stamp)
        name = f"{retro.RETRO_TITLE} {self.repo.name}"
        (self.tmp / "agents.json").write_text(json.dumps([{"name": name, "state": "busy"}]), encoding="utf-8")
        code, spawned, out = self.retro_start()
        self.assertEqual((code, spawned), (1, []))  # its session is live: it still runs
        self.assertIn("still runs", out)
        self.retro_state(retro_started=(retro.now_utc() - datetime.timedelta(hours=retro.START_GUARD_HOURS + 1)).isoformat())
        code, spawned, out = self.retro_start()
        self.assertEqual((code, spawned), (1, []))  # it waited long for memory: no second one beside it
        self.assertIn("is open", out)

    # protects: Flow
    def test_the_run_file_tells_the_docs_session_what_the_retro_did(self):
        self.scanned_today()
        hours = lambda value: (retro.now_utc() - datetime.timedelta(hours=value)).isoformat()  # noqa: E731
        run_file = self.retro / retro.RUNS_FOLDER / f"{folder_naming.folder_name(self.repo)}.json"
        self.start()  # nothing waits: the file still says so
        self.assertEqual(json.loads(run_file.read_text(encoding="utf-8")),
                         {"root": str(self.repo), "retro_started": None, "last_review": None, "retro_branch": None,
                          "retro_due": False})
        self.findings(5)
        self.retro_start()
        run = json.loads(run_file.read_text(encoding="utf-8"))
        self.assertTrue(run["retro_due"])
        self.assertEqual(retro.parse_time(run["retro_started"]), retro.parse_time(self.project_state()["retro_started"]))
        self.project_cmd("items")
        self.project_cmd("done", "--branch", "retro-x")
        run = json.loads(run_file.read_text(encoding="utf-8"))
        self.assertEqual((run["retro_branch"], run["retro_due"]), ("retro-x", False))  # reviewed: nothing is due
        self.assertIsNotNone(retro.parse_time(run["last_review"]))
        self.project_cmd("done")
        self.assertIsNone(json.loads(run_file.read_text(encoding="utf-8"))["retro_branch"])  # nothing left to merge
        self.findings(5, "new/b.md")
        self.retro_state(last_review=hours(24 * retro.FIX_GAP_DAYS - 1))
        self.start()
        self.assertFalse(json.loads(run_file.read_text(encoding="utf-8"))["retro_due"])  # reviewed lately

    # protects: Rule
    def test_a_retro_is_due_for_enough_records_a_revert_request_and_a_reverted_item_never_for_a_waiting_check_alone(self):
        # With no new finding the retro would never start to carry out the last two; a check alone was a needless wake.
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True, text=True).stdout.strip()
        self.retro_state()
        self.assertEqual(self.due_reasons(), [], "nothing waits")
        days = lambda value: (retro.now_utc() - datetime.timedelta(days=value)).isoformat()  # noqa: E731
        self.findings(5)
        self.retro_state(last_review=days(retro.WAIT_DAYS - 1))
        self.assertEqual(self.due_reasons(), [], "finds seen once wait")
        self.retro_state(last_review=days(retro.WAIT_DAYS))
        self.assertTrue(self.due()[0][1].startswith("5 finds wait since "))
        self.retro_state(last_review=days(retro.FIX_GAP_DAYS))
        for path in self.new_files():
            path.unlink()
        self.put("items/stuck.md", "# t\n- status: reverted\n")
        self.assertEqual(self.due()[0], ("retro", "second try waits repo/stuck"))
        (self.folder / "items" / "stuck.md").unlink()
        self.put("items/bad.md", f"# t\n- status: fixed\n- fix: {retro.today()} | repo | {head} | CLAUDE.md | -\n")
        self.assertEqual(self.due_reasons(), [], "a fixed item with no session after it has nothing to check")
        later = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat()
        self.write("proj/cccc3333-0.jsonl", [{"type": "user", "timestamp": later, "message": {"content": "y"}}])
        self.assertEqual(self.due_reasons(), [], "an unread check alone wakes no Lead")
        self.assertIn("repo | bad |", self.project_cmd("check"))  # not lost: any run reads it
        self.findings(2)
        self.retro_state(last_review=days(retro.WAIT_DAYS))
        self.assertRegex(self.due()[0][1], "^2 finds wait since .*; check waits repo/bad$")
        for path in self.new_files():
            path.unlink()
        self.retro_state(last_review=(retro.now_utc() - datetime.timedelta(hours=1)).isoformat())
        self.assertEqual(self.due_reasons(), [], "reviewed lately")
        retro.fixes.request(retro.fixes.Item(self.folder / "items" / "bad.md", "repo"), self.retro)
        (self.folder / "items" / "bad.md").write_text("# t\n- status: worked\n", encoding="utf-8")  # no check left
        self.assertEqual(self.due()[0], ("retro", "revert request repo/bad"), "the owner's word waits for no gap")
        self.retro_state(retro_started=retro.now_utc().isoformat())
        self.assertEqual(self.due_reasons(), [], "a retro that runs is not due again")

    # protects: Rule
    def test_no_retro_is_due_or_started_while_the_docs_session_may_still_run(self):
        self.retro_state()
        self.findings(5)
        hours = lambda value: (retro.now_utc() - datetime.timedelta(hours=value)).isoformat()  # noqa: E731
        state_root = self.tmp / "dev-kit-state"
        docs = state_root / folder_naming.folder_name(self.repo) / "docs.json"
        docs.parent.mkdir(parents=True)
        with mock.patch.dict(os.environ, {retro.STATE_ENV: str(state_root)}):
            docs.write_text(json.dumps({"docs_started": hours(1)}), encoding="utf-8")
            self.assertEqual(self.due_reasons(), [])  # started an hour ago, not ended
            code, spawned, out = self.retro_start()
            self.assertEqual((code, spawned), (1, []))
            self.assertIn("docs session", out)
            self.assertNotIn("retro_started", self.project_state())
            docs.write_text(json.dumps({"docs_started": hours(2), "docs_done": hours(1)}), encoding="utf-8")
            self.assertEqual(self.due_reasons(), ["retro"])  # ended
            docs.write_text(json.dumps({"docs_started": hours(retro.START_GUARD_HOURS + 1)}), encoding="utf-8")
            self.assertEqual(self.due_reasons(), ["retro"])  # ended with no stamp long ago: it does not hold the retro
            docs.write_text("{nope", encoding="utf-8")
            self.assertEqual(len(self.retro_start()[1]), 1)  # an unreadable file holds nothing

    # protects: Flow
    def test_due_tells_a_critical_line_a_question_the_report_and_signals_once_each_until_marked(self):
        self.retro_state(last_review=retro.now_utc().isoformat())
        self.put("items/big.md", f"# t\n- status: fixed\n- change: {retro.today()} | retro | yes | 4 | Кодер | x | -\n")
        self.assertEqual(self.due(), [("report", "1 interesting change(s); last offer never"), ("signals", "never")])
        flag = self.retro / retro.DUE_FOLDER / f"{folder_naming.folder_name(self.repo)}.json"
        self.assertEqual([entry["reason"] for entry in json.loads(flag.read_text(encoding="utf-8"))["reasons"]],
                         ["report", "signals"])  # what a Lead reads at its start
        self.project_cmd("add", "--critical", "--from", "L: repo", "--text", "move refusal | the build would be lost")
        self.project_cmd("add", "--from", "L: repo", "--text", "a plain line")
        self.assertEqual(self.due()[0], ("critical", "1 new; first: move refusal: from L: repo"))
        self.project_cmd("due", "--mark", "critical")
        self.project_cmd("due", "--mark", "report")
        self.assertEqual([reason for reason, _ in self.due()], ["signals"])  # each told once
        self.put("new/scan-x.md", "- repo | S (12345678) | experiment alarm | coder: 3 re-asks\n")
        self.assertEqual(self.due()[0][0], "critical")  # a new critical line is told again
        self.project_cmd("due", "--mark", "critical")
        state = self.project_state()
        state["questions"] = [{"item": "repo/k", "why": "двічі не спрацювала", "date": retro.today()}]
        retro.save_project(self.pfolder, state)
        self.assertEqual(self.due()[0], ("question", "repo/k: двічі не спрацювала"))
        self.project_cmd("due", "--mark", "question")
        with mock.patch.object(retro, "signals_command", return_value=0) as signals:
            self.assertEqual(self.due("--run-signals"), [])  # signals ran instead of a line
        signals.assert_called_once()
        self.assertEqual(json.loads(flag.read_text(encoding="utf-8"))["reasons"], [])
        rows = json.loads(self.project_cmd("due", "--json"))
        self.assertEqual([row["reason"] for row in rows], ["signals"])  # the stub stamped nothing
        self.assertEqual(rows[0]["root"], str(self.repo))

    # protects: Flow
    def test_the_old_retro_folder_of_dev_kit_is_copied_once_on_the_first_run_and_stays(self):
        old = self.tmp / "old-retro"
        (old / "repo-x" / "items").mkdir(parents=True)
        (old / "repo-x" / "items" / "k.md").write_text("- status: waiting\n", encoding="utf-8")
        (old / "repo-x" / "state.lock").write_text("1", encoding="ascii")
        (old / "notes.md").write_text("- one\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {rules_dir.OLD_ENV: str(old)}):
            self.assertEqual(self.run_cmd("scan"), "scanned 0 transcript(s), 0 finding(s)\n")
            self.assertEqual((self.retro / "repo-x" / "items" / "k.md").read_text(encoding="utf-8"), "- status: waiting\n")
            self.assertEqual((self.retro / "notes.md").read_text(encoding="utf-8"), "- one\n")
            self.assertFalse((self.retro / "repo-x" / "state.lock").exists())  # a lock is not state
            (self.retro / "repo-x" / "items" / "k.md").write_text("- status: fixed\n", encoding="utf-8")
            (old / "notes.md").write_text("- two\n", encoding="utf-8")
            self.run_cmd("scan", "--force")
        self.assertEqual((self.retro / "repo-x" / "items" / "k.md").read_text(encoding="utf-8"), "- status: fixed\n")
        self.assertEqual((self.retro / "notes.md").read_text(encoding="utf-8"), "- one\n")  # copied once, not again
        self.assertEqual((old / "notes.md").read_text(encoding="utf-8"), "- two\n")  # the old folder stays as it was

    # protects: Rule
    def test_no_start_env_stamps_but_does_not_spawn(self):
        with mock.patch.object(retro, "spawn") as spawn, mock.patch.object(claude_path, "find_claude", return_value="c"):
            out = self.project_cmd("start")  # env set by setUp
        spawn.assert_not_called()
        self.assertEqual(out, "not started: RULES_KIT_NO_START=1 (stamped)\n")
        self.assertIn("retro_started", self.project_state())

    # protects: Flow
    def test_session_end_scans_the_transcript_of_a_retro_project_only_when_it_exists(self):
        transcript = self.projects / "proj" / "abcdef01.jsonl"
        plain = make_repo(self.tmp / "plain", retro_project=False)
        spawned = []
        with mock.patch.object(retro, "spawn", lambda argv, cwd=None: spawned.append(argv)):
            retro.hook_end({"cwd": str(self.repo), "transcript_path": str(transcript)})  # missing file
            retro.hook_end({"cwd": str(self.repo)})
            retro.hook_end({"cwd": str(self.repo), "transcript_path": 5})
            self.assertEqual(spawned, [])
            transcript.write_text("{}\n", encoding="utf-8")
            retro.hook_end({"cwd": str(plain), "transcript_path": str(transcript)})  # not a retro project
            self.assertEqual(spawned, [])
            retro.hook_end({"cwd": str(self.repo), "transcript_path": str(transcript)})
        self.assertEqual(spawned, [[retro.sys.executable, "-X", "utf8", str(Path(retro.__file__).resolve()),
                                    "scan", "--transcript", str(transcript)]])

    # protects: Edge
    def test_hook_scripts_exit_0_with_no_output_on_bad_input_and_record_the_root(self):
        self.scanned_today()
        fake = self.tmp / "bin"
        fake.mkdir()
        name = "claude.cmd" if os.name == "nt" else "claude"
        (fake / name).write_text("@exit 0\n" if os.name == "nt" else "#!/bin/sh\nexit 0\n", encoding="utf-8")
        (fake / name).chmod(0o755)
        env = {**os.environ, "PATH": str(fake) + os.pathsep + os.environ.get("PATH", "")}
        self.put("new/a.md", "- finding\n")
        payload = json.dumps({"cwd": str(self.repo), "session_id": "lead-9", "session_title": "L: repo"}).encode()
        for script in ("retro-start.py", "retro-end.py"):
            for data in (b"not json", b"", b"[1]", b"\xff\xfe", payload if script == "retro-end.py" else b"{}"):
                result = subprocess.run([sys.executable, str(PLUGIN / "hooks" / script)], input=data, env=env,
                                        capture_output=True)
                self.assertEqual((result.returncode, result.stdout), (0, b""), (script, data))
        result = subprocess.run([sys.executable, str(PLUGIN / "hooks" / "retro-start.py")], input=payload, env=env,
                                capture_output=True)
        self.assertEqual((result.returncode, result.stdout), (0, b""))
        state = self.project_state()
        self.assertEqual(state["root"], str(self.repo))
        self.assertNotIn("retro_started", state)  # the hook starts no retro: the Lead does (`rules-kit start`)


SUBSCRIPTION = """# Rules subscription: {name}

| Setting | Value |
|---|---|
| set | {name} |
| reviewed by | {reviewer} |
| lands by | merged |

## Files

| Path | Type | Part kinds |
|---|---|---|
| skills/*/SKILL.md | process | skill {name}:x |
"""


class RetroSetsTestCase(RetroFixture):
    """Rule sets: findings and items per set, the sets a project's retro handles, the first-run work."""

    def plugin_set(self, name, reviewer="repo"):
        path = self.tmp / "plugins" / name / subscriptions.FILE_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SUBSCRIPTION.format(name=name, reviewer=reviewer), encoding="utf-8")

    def put(self, folder, rel, text):
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def files(self, folder, kind):
        return sorted(path.name for path in (folder / kind).glob("*.md")) if (folder / kind).is_dir() else []

    # protects: Rule
    def test_a_project_retro_handles_only_the_sets_that_name_it_as_reviewer(self):
        self.plugin_set("alpha", reviewer="REPO")
        self.plugin_set("beta", reviewer="somebody")
        mine, theirs = self.set_folder("alpha"), self.set_folder("beta")
        self.put(mine, "new/a.md", "- in alpha\n")
        self.put(theirs, "new/b.md", "- in beta\n")
        self.put(self.folder, "new/c.md", "- in the project\n")
        self.put(mine, "items/key.md", "- status: waiting\n")
        self.put(theirs, "items/other.md", "- status: urgent\n")
        listing = self.project_cmd("items")
        self.assertIn("sets: alpha, repo\n", listing)
        self.assertIn("### alpha\n- in alpha", listing)
        self.assertIn("- in the project", listing)
        self.assertNotIn("in beta", listing)
        self.assertIn("key | waiting |", listing)
        self.assertNotIn("other | urgent", listing)
        self.assertEqual(sorted(retro.load_project(self.pfolder)["shown"]), ["alpha/a.md", "repo/c.md"])
        self.project_cmd("done")
        self.assertEqual((self.files(mine, "new"), self.files(mine, "seen"), self.files(theirs, "new")), ([], ["a.md"], ["b.md"]))

    # protects: Rule
    def test_findings_in_a_set_of_another_project_do_not_make_this_retro_due(self):
        self.plugin_set("beta", reviewer="somebody")
        many = "".join(f"- line {n}\n" for n in range(5))
        self.put(self.set_folder("beta"), "new/b.md", many)
        self.retro.mkdir(parents=True, exist_ok=True)
        (self.retro / "state.json").write_text(json.dumps({"offsets": {}, "last_scan": retro.today()}), encoding="utf-8")
        with mock.patch.object(retro, "spawn") as spawn, mock.patch.object(claude_path, "find_claude", return_value="c"):
            retro.hook_start({"cwd": str(self.repo), "session_id": "s", "session_title": "C: x"})
        spawn.assert_not_called()
        run = json.loads((self.retro / retro.RUNS_FOLDER / f"{folder_naming.folder_name(self.repo)}.json").read_text(encoding="utf-8"))
        self.assertFalse(run["retro_due"])
        self.put(self.folder, "new/a.md", many)
        retro.hook_start({"cwd": str(self.repo), "session_id": "s", "session_title": "C: x"})
        run = json.loads((self.retro / retro.RUNS_FOLDER / f"{folder_naming.folder_name(self.repo)}.json").read_text(encoding="utf-8"))
        self.assertTrue(run["retro_due"])

    # protects: Flow
    def test_add_with_a_project_goes_to_the_sets_it_reviews_that_the_text_names_else_to_its_own_set(self):
        self.plugin_set("alpha")
        self.plugin_set("gamma", reviewer="somebody")
        mine = self.set_folder("alpha")
        self.project_cmd("add", "--text", "plugins/alpha/skills/x/SKILL.md:12 is unclear", "--from", "Zhratva")
        self.project_cmd("add", "--text", "the skill alpha:x sends agents to a missing file", "--from", "Zhratva")
        self.project_cmd("add", "--text", "agents do something odd", "--from", "Zhratva")
        self.project_cmd("add", "--text", "plugins/gamma/skills/x/SKILL.md names a gone file", "--from", "Zhratva")  # not reviewed here
        self.assertEqual(len(self.files(mine, "new")), 2)
        self.assertIn("SKILL.md:12 is unclear", "".join(path.read_text(encoding="utf-8") for path in (mine / "new").glob("*.md")))
        self.assertEqual(len(self.files(self.folder, "new")), 2)  # the plain one and the one for a set it does not review
        self.assertEqual(self.files(self.set_folder("gamma"), "new"), [])

    # protects: Rule
    def test_an_added_line_about_a_claude_app_fact_goes_to_the_facts_set_when_the_project_reviews_it(self):
        self.plugin_set("dev-kit")
        self.project_cmd("add", "--text", "claude app: SendMessage fails to a background session", "--from", "Zhratva")
        self.project_cmd("add", "--text", "Owner check 2026-11-24: does the push show", "--from", "Zhratva")
        self.assertEqual(len(self.files(self.set_folder("dev-kit"), "new")), 2)
        self.assertEqual(self.files(self.folder, "new"), [])

    # protects: Flow
    def test_add_with_a_set_name_goes_to_that_set_and_an_unknown_set_is_refused(self):
        self.plugin_set("alpha", reviewer="somebody")
        self.run_cmd("add", "--set", "alpha", "--text", "finding", "--from", "Zhratva")
        self.assertEqual(len(self.files(self.set_folder("alpha"), "new")), 1)
        err = io.StringIO()
        with mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", err):
            self.assertEqual(retro.main(["add", "--set", "nope", "--text", "x"]), 2)
        self.assertIn("no rule set named nope (known: alpha", err.getvalue())

    # protects: Rule
    def test_claude_app_findings_go_to_the_facts_set_when_it_is_known(self):
        self.plugin_set("dev-kit", reviewer="ClaudeDevKit")
        _, own = self.devkit_project()
        stamp = "2026-11-19T10:00:00Z"
        self.write("proj/lead1234.jsonl", [call("s", "SendMessage", {"to": "x"}, stamp), send_result("s", stamp, False, "gone")])
        self.run_cmd("scan")
        self.assertIn("claude app | SendMessage: gone", self.new_text(self.set_folder("dev-kit")))
        self.assertEqual(self.new_files(own), [])

    # protects: Flow
    def test_the_first_run_writes_the_global_subscription_from_the_template(self):
        global_file = self.tmp / "global" / subscriptions.FILE_NAME
        self.assertFalse(global_file.exists())
        self.assertIn("global | reviewed by ClaudeDevKit | ", self.run_cmd("sets"))
        self.assertEqual(global_file.read_text(encoding="utf-8"), subscriptions.TEMPLATE.read_text(encoding="utf-8"))
        global_file.write_text(global_file.read_text(encoding="utf-8") + "\n<!-- edited -->\n", encoding="utf-8")
        self.run_cmd("sets")
        self.assertIn("<!-- edited -->", global_file.read_text(encoding="utf-8"))  # never written over

    # protects: Flow
    def test_a_project_with_its_own_subscription_file_and_no_dev_kit_profile_is_a_retro_project(self):
        plain = make_repo(self.tmp / "plain", retro_project=False)
        self.assertFalse(retro.is_retro_project(plain))
        (plain / ".claude").mkdir()
        (plain / ".claude" / subscriptions.FILE_NAME).write_text(SUBSCRIPTION.format(name="plain-rules", reviewer="plain"),
                                                                 encoding="utf-8")
        self.assertTrue(retro.is_retro_project(plain))
        self.assertIn("sets: plain-rules\n", self.project_cmd("items", project=plain))

    # protects: Rule
    def test_the_sets_command_lists_every_set_and_the_files_that_fail(self):
        self.plugin_set("alpha")
        bad = self.tmp / "plugins" / "bad" / subscriptions.FILE_NAME
        bad.parent.mkdir(parents=True)
        bad.write_text("# nope\n", encoding="utf-8")
        retro.write_json(self.pfolder / "state.json", {"root": str(self.repo)})
        listing = self.run_cmd("sets")
        self.assertIn("alpha | reviewed by repo | ", listing)
        self.assertIn("repo | reviewed by repo | ", listing)
        self.assertIn("error: ", listing)
        self.assertIn("Files table is missing", listing)

    # protects: Rule
    def test_the_sets_a_text_names_come_from_its_files_first_then_from_its_skills_and_agents(self):
        self.plugin_set("alpha")
        self.plugin_set("beta")
        registry = retro.prepare(out=io.StringIO())
        roots = retro.text_roots(self.repo)
        alpha = "plugins/alpha/skills/x/SKILL.md"
        beta = str(self.tmp / "plugins" / "beta" / "skills" / "x" / "SKILL.md").replace("\\", "/")
        self.assertEqual(retro.sets_of_text(f"{alpha}:12 and {alpha}, also {beta}", registry, roots), ["alpha", "beta"])
        self.assertEqual(retro.sets_of_text(f"{alpha} then {beta}, {beta}.", registry, roots), ["beta", "alpha"])
        self.assertEqual(retro.sets_of_text("see beta:x and alpha:x", registry, roots), ["beta", "alpha"])
        self.assertEqual(retro.sets_of_text("a file plugins/alpha/skills/x/SKILL.md and the skill beta:x", registry, roots), ["alpha"])
        self.assertEqual(retro.sets_of_text("nothing here, 12:30 or src/main.py", registry, roots), [])

    def old_item(self, folder, key, text):
        return self.put(folder, f"items/{key}.md", text)

    # protects: Flow
    def test_old_items_move_once_to_the_set_of_the_files_they_name_else_to_the_project_set_and_the_old_files_stay(self):
        self.plugin_set("alpha", reviewer="ClaudeDevKit")
        other = make_repo(self.tmp / "other")
        old, old_other = self.pfolder, self.retro / folder_naming.folder_name(other)
        retro.write_json(old / "state.json", {"root": str(self.repo)})
        retro.write_json(old_other / "state.json", {"root": str(other)})
        gdoc = str(self.tmp / "global" / "docs" / "a.md")
        self.old_item(old, "by-fix", "# t\n- status: waiting\n- seen: 2026-11-20 | s | plugins/beta/skills/x/SKILL.md\n"
                                     "- fix: 2026-11-21 | plugins/alpha/skills/x/SKILL.md | trivial\n")
        self.old_item(old, "by-text", "# t\n- status: waiting\n- seen: 2026-11-20 | s | agents ignore alpha:x\n")
        self.old_item(old, "by-global", f"# t\n- status: fixed\n- fix: 2026-11-21 | {gdoc} | trivial\n")
        self.old_item(old, "plain", "# t\n- status: waiting\n- seen: 2026-11-20 | s | nothing named\n")
        self.old_item(old_other, "plain", "# other project\n- status: waiting\n")
        self.old_item(old_other, "by-fix", "# t\n- fix: 2026-11-21 | plugins/alpha/skills/x/SKILL.md | trivial\n")
        self.put(old, "new/f.md", "- a finding nobody reviewed\n")
        self.put(old, "seen/s.md", "- reviewed already\n")
        out = io.StringIO()
        retro.prepare(out=out)
        sets = lambda name: self.set_folder(name)  # noqa: E731
        self.assertEqual(self.files(sets("alpha"), "items"), ["by-fix-repo.md", "by-fix.md", "by-text.md"])  # a name clash keeps both
        self.assertEqual(self.files(sets("global"), "items"), ["by-global.md"])
        self.assertEqual(self.files(sets("repo"), "items"), ["plain.md"])
        self.assertEqual(self.files(sets("other"), "items"), ["plain.md"])
        self.assertEqual(self.files(sets("repo"), "new"), ["f.md"])
        self.assertEqual(self.files(sets("repo"), "seen"), [])  # a reviewed finding is not carried over
        self.assertEqual(sorted(self.files(old, "items")), ["by-fix.md", "by-global.md", "by-text.md", "plain.md"])  # old files stay
        self.assertEqual(self.files(old, "seen"), ["s.md"])
        for line in (f"moved {old.name}/items/by-fix.md -> sets/alpha/items/", f"moved {old.name}/items/by-global.md -> sets/global/items/",
                     f"moved {old.name}/new/f.md -> sets/repo/new/"):
            self.assertIn(line, out.getvalue())
        marker = json.loads((self.retro / retro.SETS_FOLDER / retro.MIGRATED_FILE).read_text(encoding="utf-8"))
        self.assertEqual(sorted(marker["folders"]), sorted([old.name, old_other.name]))
        again = io.StringIO()
        (sets("alpha") / "items" / "by-text.md").write_text("# edited since\n", encoding="utf-8")
        retro.prepare(out=again)
        self.assertEqual(again.getvalue(), "")  # once
        self.assertEqual((sets("alpha") / "items" / "by-text.md").read_text(encoding="utf-8"), "# edited since\n")

    # protects: Rule
    def test_old_statuses_are_read_as_the_new_ones_in_the_copy_and_the_old_file_stays_as_it_was(self):
        retro.write_json(self.pfolder / "state.json", {"root": str(self.repo)})
        seen = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()  # Bug: a fixed date expired after EXPIRE_DAYS
        self.old_item(self.pfolder, "dis", f"# t\n- status: disputed\n- seen: {seen} | s | x\n")
        self.old_item(self.pfolder, "triv", "# t\n- status: trivial-fixed\n- fix: 2026-11-21 | CLAUDE.md | nothing | trivial\n")
        retro.prepare(out=io.StringIO())
        items = self.folder / "items"
        self.assertIn("- status: waiting\n", (items / "dis.md").read_text(encoding="utf-8"))  # the loop reviews it again
        self.assertIn("- status: fixed\n", (items / "triv.md").read_text(encoding="utf-8"))
        self.assertIn("- status: disputed", (self.pfolder / "items" / "dis.md").read_text(encoding="utf-8"))
        out = self.project_cmd("items")
        self.assertIn("dis | waiting |", out)
        self.assertIn("triv | fixed |", out)

    # protects: Edge
    def test_an_old_folder_with_no_recorded_root_waits_and_a_copy_that_already_exists_is_not_repeated(self):
        old = self.pfolder
        self.old_item(old, "k", "# t\n- status: waiting\n")
        retro.prepare(out=io.StringIO())
        self.assertEqual(self.files(self.folder, "items"), [])  # no `root` in its state yet: no way to tell its project
        retro.write_json(old / "state.json", {"root": str(self.repo)})
        out = io.StringIO()
        retro.prepare(out=out)
        self.assertEqual(self.files(self.folder, "items"), ["k.md"])
        marker = self.retro / retro.SETS_FOLDER / retro.MIGRATED_FILE
        marker.unlink()  # a lost marker: the same files are found again and not copied twice
        again = io.StringIO()
        retro.prepare(out=again)
        self.assertEqual((self.files(self.folder, "items"), again.getvalue()), (["k.md"], ""))

    # protects: Flow
    def test_a_scan_takes_over_the_old_items_and_routes_its_findings_to_the_set(self):
        retro.write_json(self.pfolder / "state.json", {"root": str(self.repo)})
        self.old_item(self.pfolder, "old-key", "# t\n- status: waiting\n")
        failures = [{"type": "custom-title", "customTitle": "C: Task"}]
        for n in range(3):
            failures += [call(f"r{n}", "Read", {"file_path": "a.py"}, f"2026-11-19T10:0{n}:00Z"),
                         result(f"r{n}", f"2026-11-19T10:0{n}:10Z", error=True)]
        self.write("proj/abcdef1234.jsonl", failures)
        out = self.run_cmd("scan")
        self.assertIn("moved " + self.pfolder.name + "/items/old-key.md -> sets/repo/items/", out)
        self.assertEqual(self.files(self.folder, "items"), ["old-key.md"])
        self.assertEqual(len(self.new_files()), 1)
        self.assertEqual(self.new_files()[0].parent.parent, self.folder)
        self.assertIn("old-key | waiting |", self.project_cmd("items"))


FAKE_SPEND = """import json
import sys
from pathlib import Path

data = json.loads(Path(__file__).with_name("fake.json").read_text(encoding="utf-8"))
command = sys.argv[1] if len(sys.argv) > 1 else ""
if command == "findings":
    print(json.dumps({"findings": data.get("findings", []), "table": []}, ensure_ascii=False))
elif command == "session" and sys.argv[3] in data.get("sessions", {}):
    print(f"~{data['sessions'][sys.argv[3]]}% of the weekly limit, estimate")
elif command == "limit":
    print(data.get("limit", "no answer"))
elif command in ("stats", "experiments") and "--json" in sys.argv:
    key = "stats_closed" if "-1" in sys.argv else command
    if data.get(key) is None:
        sys.exit(2)
    print(json.dumps(data[key], ensure_ascii=False))
else:
    sys.exit(2)
"""  # a spend-kit that prints what the test put in fake.json as JSON (`stats_closed`: `stats --week -1`); exit 2 when left out
CRITICAL_TOKEN = ("- Zhratva | L: Zhratva (abcd1234) | token spend | 2026-11-27: spent 12% of the weekly limit; "
                  "critical (shown in Pult's status)")


class LimitSpendTestCase(RetroFixture):
    """A critical line is told to the Lead and starts no retro, items are ordered by cost, the report and the spend signs
    (docs/features/catch-wasted-work.md), with a fake spend-kit."""

    def setUp(self):
        super().setUp()
        bin_dir = self.tmp / "fakebin"
        bin_dir.mkdir()
        (bin_dir / "fake_spend.py").write_text(FAKE_SPEND, encoding="utf-8")
        patcher = mock.patch.dict(os.environ, {"SPEND_KIT_BIN": str(bin_dir / "fake_spend.py")})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.fake_json = bin_dir / "fake.json"
        self.fake()
        self.devkit = None
        # A full scan counts the repository that holds the plugin as a project too (script candidates): here that is
        # the real ClaudeDevKit checkout, a second project of the same name beside the temp one.
        patcher = mock.patch.object(retro, "plugin_project", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake(self, **data):
        self.fake_json.write_text(json.dumps(data), encoding="utf-8")

    # protects: Rule
    def test_the_weekly_limit_is_the_spend_plugins_and_its_seed_without_an_answer(self):
        self.fake(limit=1_100_000_000)
        self.assertEqual(retro.limit_units("--day", "2026-12-22"), 1_100_000_000)
        self.fake()
        self.assertEqual(retro.limit_units("--since", "2026-12-22"), retro.WEEKLY_LIMIT_UNITS)

    def with_devkit(self, **state):
        """The retro project ClaudeDevKit, known by its state folder; `state`: more keys of that state."""
        self.devkit, self.devkit_set = self.devkit_project()
        self.devkit_folder = self.retro / folder_naming.folder_name(self.devkit)
        self.devkit_state(**state)

    def devkit_state(self, **values):
        retro.save_project(self.devkit_folder, {"root": str(self.devkit), **values})

    def devkit_stamps(self):
        return retro.load_project(self.devkit_folder)

    def plugin_set(self, name, reviewer="ClaudeDevKit"):
        path = self.tmp / "plugins" / name / subscriptions.FILE_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SUBSCRIPTION.format(name=name, reviewer=reviewer), encoding="utf-8")

    def hours(self, value):
        return (retro.now_utc() - datetime.timedelta(hours=value)).isoformat()

    def spawned_by(self, *args, hook=None):
        """Run a command (or `hook_start` with the payload `hook`) with the start enabled and `claude` faked; returns the
        recorded `(argv, cwd)` of every spawn and the output."""
        spawned = []
        out = io.StringIO()
        with mock.patch.object(retro, "spawn", lambda argv, cwd=None: spawned.append((argv, cwd))), \
                mock.patch.object(claude_path, "find_claude", return_value="fake-claude"), \
                mock.patch.dict(os.environ), mock.patch("sys.stdout", out):
            os.environ.pop(retro.NO_START_ENV, None)
            if hook is not None:
                retro.hook_start(hook)
            else:
                retro.main(list(args))
        return spawned, out.getvalue()

    def scanned_today(self):
        self.retro.mkdir(parents=True, exist_ok=True)
        (self.retro / "state.json").write_text(json.dumps({"offsets": {}, "last_scan": retro.today()}), encoding="utf-8")

    def devkit_due(self):
        """`(reason, detail)` of the `due` lines of ClaudeDevKit."""
        return [tuple(line.split(" | ")[3:5])
                for line in self.run_cmd("due", "--project", str(self.devkit)).splitlines()]

    # protects: Flow
    def test_a_critical_token_line_is_told_to_the_reviewers_lead_and_starts_no_retro(self):
        self.plugin_set("spend-kit")
        plain = make_repo(self.tmp / "plain", retro_project=False)
        self.with_devkit(last_review=self.hours(1))
        self.fake(findings=[{"session": "p/s", "title": "L: Zhratva", "cwd": str(plain), "line": CRITICAL_TOKEN}])
        spawned, out = self.spawned_by("scan", "--force")
        self.assertEqual(spawned, [])  # no retro out of turn any more
        self.assertIn("critical line in spend-kit", out)
        self.assertIn(CRITICAL_TOKEN, self.new_text(self.set_folder("spend-kit")))  # the project has no own set here
        self.assertEqual(self.devkit_due()[0], ("critical", "1 new; first: token spend: L: Zhratva (abcd1234)"))
        self.assertEqual(retro.fixes.read_done(self.retro), [])

    # protects: Rule
    def test_experiment_lines_go_to_the_spend_kit_set_whatever_their_cwd_and_only_an_alarm_or_a_critical_token_is_critical(self):
        self.plugin_set("spend-kit")
        self.with_devkit()
        cwd = str(self.repo)
        detail = "- Zhratva | L: Zhratva (abcd1234) | "
        result = f"{detail}experiment result | dev-kit:coder: 10 runs per variant, keep Sonnet high"
        plain = f"{detail}token spend | 2026-11-27: 1.2% of the weekly limit"
        rework = f"{detail}rework | 0.4% of the weekly limit"
        alarm = f"{detail}experiment alarm | dev-kit:coder opus-low: 3 re-asks in 3 runs"
        self.fake(findings=[{"title": "L: Zhratva", "cwd": cwd, "line": line} for line in (result, plain, rework)])
        self.run_cmd("scan", "--force")
        self.assertNotIn("critical", [reason for reason, _ in self.devkit_due()])  # a result, a plain token line, a rework
        self.fake(findings=[{"title": "L: Zhratva", "cwd": cwd, "line": line} for line in (alarm, CRITICAL_TOKEN)])
        self.run_cmd("scan", "--force")
        spend, own = self.new_text(self.set_folder("spend-kit")), self.new_text()
        for line in (result, alarm, CRITICAL_TOKEN):
            self.assertIn(line, spend)
        for line in (plain, rework):
            self.assertNotIn(line, spend)
        self.assertIn(CRITICAL_TOKEN, own)  # a critical token line is in its project's set too
        for line in (plain, rework):
            self.assertIn(line, own)
        for line in (result, alarm):
            self.assertNotIn(line, own)
        self.assertIn(("critical", "2 new; first: experiment alarm: L: Zhratva (abcd1234)"), self.devkit_due())

    # protects: Flow
    def test_add_critical_is_told_to_the_lead_of_the_sets_reviewer_whatever_it_says_and_a_plain_add_is_not(self):
        self.plugin_set("pc-kit")
        self.with_devkit(last_review=self.hours(1))
        line = ("--set", "pc-kit", "--from", "L: Zhratva", "--text", "the watcher lost a message")
        spawned, _ = self.spawned_by("add", *line)
        self.assertEqual(spawned, [])
        self.assertNotIn("critical", [reason for reason, _ in self.devkit_due()])
        spawned, _ = self.spawned_by("add", "--critical", *line)
        self.assertEqual(spawned, [])  # no retro out of turn any more
        self.assertEqual(self.devkit_due()[0],
                         ("critical", "1 new; first: the watcher lost a message: from L: Zhratva"))
        self.assertNotIn("retro_started", self.devkit_stamps())

    # protects: Rule
    def test_items_are_listed_costliest_first_then_most_seen_then_by_key(self):
        def item(key, *details):
            text = "# t\n- status: waiting\n- kind: no rule\n" + "".join(
                f"- seen: 2026-11-2{n} | S | {detail}\n" for n, detail in enumerate(details))
            path = self.folder / "items" / f"{key}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        share = "- repo | S | rework | {} of the weekly limit"
        item("a-cheap", "x", "y")
        item("b-costly", share.format("1.5%"), share.format("~3.0%"))
        item("c-costlier-seen-more", share.format("1.5%"), share.format("1.5%"), share.format("1.5%"))
        item("d-free", "x", "y", "z")
        item("e-free", "x", "y", "z")
        rows = [row for row in self.project_cmd("items").splitlines() if " | waiting | " in row]
        self.assertEqual(rows, ["c-costlier-seen-more | waiting | no rule | sightings 3 | cost 4.5%",
                                "b-costly | waiting | no rule | sightings 2 | cost 4.5%",
                                "d-free | waiting | no rule | sightings 3 | cost 0%",
                                "e-free | waiting | no rule | sightings 3 | cost 0%",
                                "a-cheap | waiting | no rule | sightings 2 | cost 0%"])

    def change_item(self, key, status, *changes, set_name="repo", fix_days_ago=None):
        """An item file of the set `set_name` with `change:` lines; a change is `(days ago, source, change, why,
        effect, saves, visible[, texts])`; `fix_days_ago`: a `fix:` line that many days back too."""
        path = self.set_folder(set_name) / "items" / f"{key}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        today = datetime.date.today()
        lines = [f"# {key}", f"- status: {status}"]
        if fix_days_ago is not None:
            lines.append(f"- fix: {today - datetime.timedelta(days=fix_days_ago)} | {set_name} | abcdef12 | a.md | -")
        lines += [retro.fixes.change_line(today - datetime.timedelta(days=ago), *rest) for ago, *rest in changes]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def retro_session(self, session_id, days_ago=1, name="Retro: repo"):
        stamp = (retro.now_utc() - datetime.timedelta(days=days_ago)).isoformat()
        self.write(f"proj/{session_id}.jsonl", [{"type": "custom-title", "customTitle": name},
                                                {"type": "user", "timestamp": stamp, "message": {"content": "x"}}])

    def report(self, *args):
        """`rules-kit report --out <file> ARGS`: `(printed lines, the file's text)`."""
        path = self.tmp / "out" / "report.html"
        printed = self.run_cmd("report", "--out", str(path), *args).strip().splitlines()
        return printed, path.read_text(encoding="utf-8")

    def report_body(self):
        """The page of the project's report after its heading."""
        return self.report("--project", str(self.repo))[1].split("</h1>\n")[1].split("\n</main>")[0]

    # protects: Flow
    def test_the_report_lists_interesting_changes_sums_the_small_ones_and_ends_with_the_retros_cost(self):
        coder = (2, "retro", "Кодер тепер на Sonnet замість Опус", "коштував утричі дорожче", "", 3.0, False)
        ask = (1, "retro", "Сесія більше не перепитує після твого «так»", "питала двічі", "розмову з Lead", None, True)
        self.change_item("coder", "fixed", coder)
        self.change_item("ask", "worked", ask)
        self.change_item("dot", "fixed", (1, "retro", "Крапка в правилі", "-", "", 1.5, False))
        self.change_item("bare", "fixed", fix_days_ago=1)  # recorded without --change: small, no saving
        self.change_item("unchecked", "fixed", (1, "session", "Правка іншої сесії", "x", "", 9.0, True))  # not worked yet
        self.change_item("undone", "reverted", (1, "retro", "Повернута", "x", "", 9.0, True))
        self.change_item("old", "worked", (10, "retro", "Давня", "x", "", 9.0, True))  # before the window
        self.change_item("theirs", "fixed", (1, "retro", "Чужий набір", "x", "", 9.0, True), set_name="alpha")
        self.retro_session("aaaa1111")
        self.retro_session("bbbb2222")
        self.retro_session("cccc3333", name="Retro: other")
        self.fake(sessions={"aaaa1111": 0.2, "bbbb2222": 0.1, "cccc3333": 5.0})
        printed, text = self.report("--project", str(self.repo))
        self.assertEqual(printed, [str((self.tmp / "out" / "report.html").resolve()),
                                   "offer: Ретро repo за тиждень: 2 зміни, ~3% ліміту на тиждень менше. Показати?"])
        self.assertTrue(text.startswith("<!DOCTYPE html>"))
        self.assertIn("<h1>Ретро repo за тиждень</h1>", text)
        self.assertEqual(self.report_body(), "\n".join([  # items with no new texts: no title, no spoiler, no effect
            "<ol>",
            "<li><p>1. <b>Причина:</b> коштував утричі дорожче.</p>",
            "<p><b>Рішення:</b> Кодер тепер на Sonnet замість Опус.</p>",
            "<p><b>Економія:</b> ~3% ліміту на тиждень.</p></li>",
            "<li><p>2. <b>Причина:</b> питала двічі.</p>",
            "<p><b>Рішення:</b> Сесія більше не перепитує після твого «так».</p></li>",
            "</ol>",
            "<footer>Ще 2 дрібні зміни, разом ~1.5% ліміту.<br>Ціна ретро: ~0.3% ліміту.</footer>"]))
        self.assertIn("<h1>Ретро repo за 3 дні</h1>", self.report("--project", str(self.repo), "--days", "3")[1])
        self.fake()  # spend-kit gives no share for the retro sessions
        self.assertTrue(self.report_body().endswith("<br>Ціна ретро: невідомо.</footer>"))

    # protects: Flow
    def test_a_change_with_all_its_texts_shows_a_title_a_place_and_a_closed_spoiler_all_escaped(self):
        texts = {"title": "Питання <b> & \"лапки\"", "where": "сесії «Discuss:»", "case": "13 грудня: a | b\nти: 'ні'!",
                 "details": "довше", "what_fixed": "скіл dev-kit:manager"}
        self.change_item("full", "fixed", (1, "retro", "x < y", "-", "механіка", None, True, texts))
        self.assertEqual(self.report_body(), "\n".join([
            "<ol>",
            "<li><h2>1. Питання &lt;b&gt; &amp; &quot;лапки&quot; <span>(сесії «Discuss:»)</span></h2>",
            "<p><b>Рішення:</b> x &lt; y.</p>",
            "<details><summary>Детальніше</summary>",
            "<p><b>Випадок:</b> 13 грудня: a | b<br>ти: &#x27;ні&#x27;!</p>",
            "<p><b>Що змінилось:</b> довше.</p>",
            "<p><b>Що поправили:</b> скіл dev-kit:manager.</p>",
            "<p><b>Чи допомогло:</b> ще перевіряється.</p>",
            "</details></li>",
            "</ol>",
            "<footer>Ціна ретро: 0% ліміту.</footer>"]))

    # protects: Rule
    def test_whether_a_change_helped_comes_from_the_verdicts_of_every_item_that_holds_it(self):
        def date(day):
            return datetime.date(2026, 12, day)

        cases = (((("worked", date(15)),), "так, перевірено 15 грудня."), ((("fixed", None),), "ще перевіряється."),
                 ((("needless", None),), ""), ((("worked", None),), ""),
                 ((("worked", date(15)), ("worked", date(16))), "так, перевірено 16 грудня."),
                 ((("worked", date(15)), ("fixed", None)), "ще перевіряється."),
                 ((("worked", date(15)), ("reverted", None)), ""))
        for verdicts, want in cases:
            with self.subTest(verdicts=verdicts):
                self.assertEqual(retro.helped(verdicts), want)
        # a session's change counts only once worked, yet its copy still being checked holds the «так» back
        same = (1, "session", "Спільна", "x", "", None, True, {"details": "довше"})
        for key in ("a", "b"):
            self.change_item(key, "fixed", same)
        self.run_cmd("mark", "--item", "a", "--status", "worked")
        with self.later(minutes=2):
            self.assertIn("ще перевіряється.", self.report_body())
            self.run_cmd("mark", "--item", "b", "--status", "worked")
            today = datetime.date.today()
            self.assertIn(f"так, перевірено {today.day} {retro.MONTHS[today.month - 1]}.", self.report_body())

    # protects: Edge - the standing item of `deep-cost` is `worked` for good: an old verdict is not of a newer change
    def test_a_verdict_older_than_the_change_does_not_say_it_helped(self):
        self.change_item("standing", "worked", (1, "retro", "Нова", "x", "", None, True, {"details": "довше"}))
        path = self.set_folder("repo") / "items" / "standing.md"
        old = datetime.date.today() - datetime.timedelta(days=3)
        path.write_text(path.read_text(encoding="utf-8") + f"- mark: {old} | worked | -\n", encoding="utf-8")
        body = self.report_body()
        self.assertIn("Що змінилось", body)
        self.assertNotIn("Чи допомогло", body)

    # protects: Edge
    def test_a_report_with_no_change_says_so_and_a_name_that_is_not_html_is_refused(self):
        self.assertEqual(self.report_body(), "<footer>Змін немає.<br>Ціна ретро: 0% ліміту.</footer>")
        path = self.tmp / "report.md"
        err = io.StringIO()
        with mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", err):
            self.assertEqual(retro.main(["report", "--project", str(self.repo), "--out", str(path)]), 2)
        self.assertIn(".html", err.getvalue())
        self.assertFalse(path.exists())

    # protects: Rule
    def test_a_change_of_another_session_shows_once_worked_and_the_window_starts_at_the_last_offer(self):
        self.change_item("theirs", "fixed", (1, "session", "Правка сесії", "x", "", None, True))
        self.change_item("small", "fixed", (1, "retro", "Слово в правилі", "x", "", 1.0, False))
        self.assertEqual(self.report("--project", str(self.repo))[0][1], "offer: none")  # only a small change counts so far
        self.assertEqual(self.report_body(),
                         "<footer>Ще 1 дрібна зміна, разом ~1% ліміту.<br>Ціна ретро: 0% ліміту.</footer>")
        offered = retro.now_utc() - datetime.timedelta(minutes=2)  # lines carry minutes: a verdict a minute later is after it
        retro.save_project(self.pfolder, {"root": str(self.repo), retro.REPORT_OFFERED: offered.isoformat()})
        with self.later(days=8):
            self.assertEqual(self.report("--project", str(self.repo))[0][1], "offer: none")  # changes before the offer
        # Bug - a session's change whose `worked` verdict came after the offer was never listed
        self.run_cmd("mark", "--item", "theirs", "--status", "worked")
        with self.later(days=8):  # the next offer's window
            self.assertEqual(self.report("--project", str(self.repo))[0][1],
                             "offer: Ретро repo за тиждень: 1 зміна у роботі сесій. Показати?")
        # Bug - a change made earlier on the offer's day was listed again after the offer
        earlier = (datetime.datetime.now() - datetime.timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
        path = self.set_folder("repo") / "items" / "early.md"
        path.write_text(f"# early\n- status: fixed\n- change: {earlier} | retro | yes | 5 | Рання | x | -\n", encoding="utf-8")
        later = retro.now_utc() + datetime.timedelta(seconds=1)
        retro.save_project(self.pfolder, {"root": str(self.repo), retro.REPORT_OFFERED: later.isoformat()})
        (self.set_folder("repo") / "items" / "theirs.md").unlink()
        with self.later(days=8):
            self.assertEqual(self.report("--project", str(self.repo))[0][1], "offer: none")
        self.assertEqual(self.exit_code("report", "--project", str(self.repo), "--out", "x.html", "--days", "0"), 2)
        self.assertEqual(self.exit_code("report", "--project", str(self.tmp), "--out", "x.html"), 2)  # no retro project

    # protects: Rule
    def test_a_change_the_owner_asked_for_is_in_neither_the_offer_nor_the_page(self):
        self.change_item("his", "worked", (1, "session", "Його правка", "x", "", None, True))
        self.assertIn("1 зміна", self.offer())  # not marked: a session's own change
        self.run_cmd("describe", "--item", "his", "--asked")
        self.assertEqual(self.offer(), "none")
        self.assertIn("Змін немає.", self.report_body())
        self.assertNotIn("report", [reason for reason, _ in self.due()])
        self.change_item("own", "worked", (1, "session", "Сама виправила", "x", "", None, True))
        self.change_item("found", "fixed", (1, "retro", "Знайшло ретро", "x", "", None, True))
        self.assertIn("2 зміни", self.offer())
        self.assertNotIn("Його правка", self.report_body())
        self.assertEqual(self.exit_code("describe", "--item", "found", "--asked"), 2)  # the retro found it: it stays

    # protects: Rule
    def test_the_report_is_due_a_week_after_the_last_offer_and_only_with_an_interesting_change(self):
        def due():
            return [line.split(" | ")[3] for line in self.run_cmd("due", "--project", str(self.repo)).splitlines()]

        retro.save_project(self.pfolder, {"root": str(self.repo)})
        self.assertNotIn("report", due())  # never offered, but nothing to show
        self.change_item("small", "fixed", (1, "retro", "Слово", "x", "", 1.0, False))
        self.assertNotIn("report", due())  # only a small change
        self.change_item("big", "fixed", (1, "retro", "Кодер на Sonnet", "x", "", 4.0, False))
        self.assertIn("report", due())
        offered = lambda days: (retro.now_utc() - datetime.timedelta(days=days)).isoformat()  # noqa: E731
        retro.save_project(self.pfolder, {"root": str(self.repo), retro.REPORT_OFFERED: offered(3)})
        self.assertNotIn("report", due())  # offered 3 days ago: not within the week
        retro.save_project(self.pfolder, {"root": str(self.repo), retro.REPORT_OFFERED: offered(8)})
        self.assertIn("report", due())  # a week passed and the change came after the offer
        self.change_item("big", "fixed", (9, "retro", "Кодер на Sonnet", "x", "", 4.0, False))
        self.assertNotIn("report", due())  # a week passed, but the interesting change is older than the offer

    def later(self, **delta):
        """The retro's clock moved forward by `delta`."""
        now = retro.now_utc() + datetime.timedelta(**delta)
        return mock.patch.object(retro, "now_utc", lambda: now)

    def due(self):
        """The `due` lines of the project as `(reason, detail)`."""
        return [tuple(line.split(" | ")[3:5]) for line in self.run_cmd("due", "--project", str(self.repo)).splitlines()]

    def offer(self):
        return self.report("--project", str(self.repo))[0][1].removeprefix("offer: ")

    # protects: Bug
    # Broke: the offer was stamped before the report was built, so the report came out empty
    def test_a_report_built_after_the_mark_shows_the_announced_changes_until_the_next_offer(self):
        week = "Ретро repo за тиждень: {} у роботі сесій. Показати?"
        self.change_item("one", "fixed", (2, "retro", "Перша", "x", "", None, True))
        self.change_item("two", "fixed", (1, "retro", "Друга", "x", "", None, True))
        self.change_item("edge", "fixed", (6, "retro", "На краю", "x", "", None, True))
        self.assertIn(("report", "3 interesting change(s); last offer never"), self.due())
        with self.later(days=1, hours=12):  # marked late: the oldest announced change is over a week old by then
            self.project_cmd("due", "--mark", "report")
        with self.later(days=2):
            self.assertEqual(self.offer(), week.format("3 зміни"))
            self.change_item("new", "fixed", (-3, "retro", "Нова", "x", "", None, True))  # after the offer
            self.project_cmd("due", "--mark", "report")  # a second mark moves nothing
            first = self.report("--project", str(self.repo))
        with self.later(days=5):
            self.assertEqual(self.report("--project", str(self.repo)), first)
            self.assertEqual(self.offer(), week.format("3 зміни"))
            self.assertNotIn("report", [reason for reason, _ in self.due()])
        with self.later(days=9):
            self.assertEqual([row[1][:23] for row in self.due() if row[0] == "report"], ["1 interesting change(s)"])
            self.project_cmd("due", "--mark", "report")
            self.assertEqual(self.offer(), week.format("1 зміна"))  # only what came after the last offer

    # protects: Bug
    # Broke: a change that landed between the report and its mark was in no report
    def test_a_report_built_before_the_mark_ends_the_window_and_the_next_one_goes_on_from_there(self):
        self.change_item("one", "fixed", (1, "retro", "Перша", "x", "", None, True))
        before = self.report("--project", str(self.repo))
        stamp = (datetime.datetime.now() + datetime.timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M")
        (self.set_folder("repo") / "items" / "between.md").write_text(
            f"# between\n- status: fixed\n- change: {stamp} | retro | yes | - | Між | x | -\n", encoding="utf-8")
        with self.later(minutes=10):
            self.project_cmd("due", "--mark", "report")
            self.assertEqual(self.report("--project", str(self.repo)), before)
        with self.later(days=8):
            text = self.report("--project", str(self.repo))[1]
        self.assertIn("<li><p>1. <b>Причина:</b> x.</p>\n<p><b>Рішення:</b> Між.</p></li>", text)
        self.assertNotIn("Перша", text)

    # protects: Bug
    # Broke: a state written before the window was kept must still give the offered week
    def test_an_old_state_with_only_the_offer_stamp_shows_the_week_before_it(self):
        self.change_item("one", "fixed", (2, "retro", "Перша", "x", "", None, True))
        offered = retro.now_utc() - datetime.timedelta(minutes=2)
        retro.save_project(self.pfolder, {"root": str(self.repo), retro.REPORT_OFFERED: offered.isoformat()})
        self.assertEqual(self.offer(), "Ретро repo за тиждень: 1 зміна у роботі сесій. Показати?")

    # protects: Bug
    # Broke: one change recorded on two items was two points and counted twice
    def test_one_change_recorded_on_two_items_is_one_point_with_one_saving(self):
        same = (1, "retro", "Та сама", "x", "", 4.0, True)
        self.change_item("a", "fixed", same)
        self.change_item("b", "worked", same)
        self.change_item("small-a", "fixed", (1, "retro", "Дрібна", "-", "", 1.0, False))
        self.change_item("small-b", "fixed", (1, "retro", "Дрібна.", "-", "", 1.0, False))
        printed, text = self.report("--project", str(self.repo))
        self.assertEqual(printed[1], "offer: Ретро repo за тиждень: 1 зміна, ~4% ліміту на тиждень менше. Показати?")
        self.assertEqual(text.count("Та сама"), 1)
        self.assertIn("Ще 1 дрібна зміна, разом ~1% ліміту.", text)
        self.assertIn(("report", "1 interesting change(s); last offer never"), self.due())

    # protects: Bug
    # Broke: the second item's later verdict would show the change again in the next report
    def test_a_change_on_two_items_is_not_shown_again_when_the_second_one_is_confirmed_later(self):
        for key in ("a", "b"):
            self.change_item(key, "fixed", (2, "session", "Спільна", "x", "", None, True))
        self.run_cmd("mark", "--item", "a", "--status", "worked")
        with self.later(minutes=2):
            self.assertIn("1 зміна", self.offer())
            self.project_cmd("due", "--mark", "report")
        path = self.set_folder("repo") / "items" / "b.md"
        stamp = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
        path.write_text(path.read_text(encoding="utf-8").replace("status: fixed", "status: worked")
                        + f"- mark: {stamp} | worked | -\n", encoding="utf-8")
        with self.later(days=8):
            self.assertEqual(self.offer(), "none")

    def exit_code(self, *args):
        with mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
            return retro.main(list(args))


def owner_says(text, stamp="2026-11-19T10:00:00Z"):
    return {"type": "user", "timestamp": stamp, "origin": {"kind": "human"}, "message": {"content": text}}


class SessionRecordsTestCase(RetroFixture):
    """The scan's records of the owner's corrections and of Managers that ended without a result."""

    # protects: Flow
    def test_owner_corrections_are_recorded_with_his_words_and_a_managers_brief_is_left_out(self):
        self.write("proj/abcdef1234.jsonl", [{"type": "custom-title", "customTitle": "M: Task"},
                                             owner_says("Do the task, check it!!!"),  # the brief: never a re-ask
                                             owner_says("add a button"),
                                             owner_says("не так, я ж казав | ще кнопку")])
        self.run_cmd("scan", "--transcript", str(self.projects / "proj" / "abcdef1234.jsonl"))
        text = self.new_text()
        self.assertIn("- proj | M: Task (abcdef12) | owner correction | x1; L4: не так, я ж казав / ще кнопку\n", text)
        self.assertEqual(text.count("owner correction"), 1)

    def managers(self):
        """A repo with worktrees: `c/open` has an unmerged commit, `c/merged` is in main; the registry of its Managers."""
        open_tree, merged_tree = self.tmp / "w-open", self.tmp / "w-merged"
        git(self.repo, "worktree", "add", "-q", "-b", "c/open", str(open_tree))
        git(open_tree, "commit", "-q", "--allow-empty", "-m", "work")
        git(self.repo, "worktree", "add", "-q", "-b", "c/merged", str(merged_tree))
        record = {"parent": None, "predecessor": None, "status": "stopped", "task": "plans/a.md"}
        records = [
            {**record, "id": "aaaa1111x", "name": "M: open", "worktree": str(open_tree)},  # counted
            {**record, "id": "bbbb2222x", "name": "M: merged", "worktree": str(merged_tree), "task": "plans/b.md"},
            {**record, "id": "cccc3333x", "name": "M: gone", "worktree": str(self.tmp / "gone"), "task": "plans/c.md"},
            {**record, "id": "dddd4444x", "name": "M: handed", "worktree": str(open_tree), "status": "replaced",
             "task": "plans/d.md"},
            {**record, "id": "eeee5555x", "name": "M: next", "worktree": str(open_tree), "status": "active",
             "task": "plans/d.md", "predecessor": "dddd4444x"},  # a handoff: no repeat, the old one has a successor
            {**record, "id": "ffff6666x", "name": "M: again", "worktree": str(merged_tree), "status": "done"},  # repeat of a.md
            {**record, "id": "gggg7777x", "name": "L: lead", "worktree": str(open_tree)},  # not a Manager
            {**record, "id": "hhhh8888x", "name": "M: b again", "worktree": str(merged_tree), "status": "done",
             "task": "plans/b.md"},  # the first b.md one was merged: a later one is no repeat
            {**record, "id": "iiii9999x", "name": "M: no task", "worktree": str(open_tree), "task": "none"},
            {**record, "id": "jjjj0000x", "name": "M: no task 2", "worktree": str(merged_tree), "status": "done",
             "task": "none"},  # a placeholder task is never a repeat
        ]
        retro.write_json(self.tmp / "devkit" / folder_naming.folder_name(self.repo) / retro.SESSIONS_FILE, records)
        retro.write_json(self.pfolder / "state.json", {"root": str(self.repo)})  # a known retro project

    # protects: Rule
    def test_a_stopped_manager_without_merge_or_successor_and_a_repeated_task_are_recorded_once(self):
        self.managers()
        self.run_cmd("scan")
        lines = sorted(line for line in self.new_text().splitlines() if retro.NO_RESULT_KIND in line)
        self.assertEqual(lines, [
            "- repo | M: again (ffff6666) | session without result | task started again (first: M: open (aaaa1111)); "
            "task: plans/a.md",
            "- repo | M: no task (iiii9999) | session without result | stopped, branch c/open not merged into main, "
            "no successor; task: none",
            "- repo | M: open (aaaa1111) | session without result | stopped, branch c/open not merged into main, "
            "no successor; task: plans/a.md",
        ])
        before = self.new_text()
        self.run_cmd("scan", "--force")
        self.assertEqual(self.new_text(), before)  # the marks in the project state: never again

    # protects: Bug
    # Broke: the branch name `main` was fixed here, so a stopped Manager of a `master` repo was never recorded
    def test_a_stopped_manager_of_a_master_repo_is_recorded(self):
        self.managers()
        git(self.repo, "branch", "-q", "-m", "main", "master")
        self.run_cmd("scan")
        self.assertIn("M: open (aaaa1111) | session without result | stopped, branch c/open not merged into master",
                      self.new_text())


class SignalsTestCase(RetroFixture):
    """`rules-kit signals`: the weak code spot and spend sign records of a project (scripts/record_signs.py)."""

    def commit(self, subject, *files, days_ago=0):
        """A commit of the retro project that changes each of `files` (the whole text differs each time)."""
        for name in files:
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(f"{subject}\n")
        stamp = (datetime.datetime.now() - datetime.timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S")
        env = {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A"], cwd=self.repo, check=True,
                       capture_output=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", subject],
                       cwd=self.repo, check=True, capture_output=True, env=env)

    def signals(self, stats=None):
        """Run `signals`; `stats`: the object the stubbed `spend-kit stats` prints (None: spend-kit is not found)."""
        done = mock.Mock(returncode=0, stdout=json.dumps(stats)) if stats is not None else None
        with mock.patch.object(retro.slot_plugin, "run", return_value=done) as stub:
            text = self.project_cmd("signals")
        return text, stub

    # protects: Rule
    def test_a_weak_code_spot_needs_three_real_bug_fix_commits_in_30_days(self):
        self.commit("fix: old", "src/c.py", days_ago=40)  # outside the window (the oldest commit: git stops at it)
        for number in range(3):
            self.commit(f"fix: crash {number}", "src/a.py", "docs/a.md", "plugin.json")
        for number in range(3):
            self.commit(f"retro-fix: dev-kit key{number}", "src/retro.py")  # the retro's own commits
        for number in range(3):
            self.commit(f"dev-kit 0.1.{number}: release mark for the fix", "plugin.json", "releases.json")  # bump only
        for number in range(3):
            self.commit(f"fix: docs {number}", "notes.md")  # not code
        for number in range(3):
            self.commit(f"fix: sweep {number}", *[f"sweep/f{n}.py" for n in range(13)])  # more than a place
        for number in range(2):
            self.commit(f"fix: late {number}", "src/c.py")
        self.commit("review fixes before the merge", "src/c.py")  # no shipped defect
        self.commit("fix: second", "src/a.py")  # a.py now has four
        text, _ = self.signals()
        records = [line for line in self.new_text().splitlines() if "weak code spot" in line]
        self.assertEqual(len(records), 1, records)
        self.assertTrue(records[0].startswith("- repo | - | weak code spot | src/a.py: x4 bug-fix commits in 30 days, "
                                              "maybe weak code structure here; "), records[0])
        self.assertIn("fix: second", records[0])
        self.assertIn(records[0], text)
        self.assertEqual(len(list((self.folder / "new").glob("signals-*.md"))), 1)  # in the project's own set

    # protects: Bug - any subject with the word "fix" counted: 16 of 26 in six files were no bug fix (2026-12-23)
    def test_a_bug_fix_subject_says_it_fixes_not_only_has_the_word(self):
        for subject in ("fix: crash", "Fix four small defects of the retro; dev-kit 0.1.305", "fix(api): crash",
                        "logging 1-4: move idle sessions once; fix lost handoff markers", "Hotfix: login",
                        "rules-kit 0.1.30: retro scan defects - mail letter from its command", "Bug 12: crash",
                        "Fixed the undo time line", "Виправлено падіння", "Меню: баг з прокруткою"):
            self.assertTrue(retro.record_signs.is_bug_fix(subject), subject)
        for subject in ("rules-kit: the retro fixes rules itself, behind two gates",
                        "rules-kit: every reader of the main branch asks fixes.main_branch",
                        "One look for service lines: every fixed chat line is a bold label",
                        "In-app feedback: look fixes after the mockup check", "feedback: fixes after the checks",
                        "Title marks: the session keeps its bare name, fixes of both reviews",
                        "Docs items 2026-12-13: fix feature sections and names", "Backlog: four defects from the retro",
                        "Ideas batch: 12 rules built, move-ask defect to backlog", "prefix: rename"):
            self.assertFalse(retro.record_signs.is_bug_fix(subject), subject)

    # protects: Rule
    def test_a_weak_code_spot_is_recorded_once_until_a_new_fix_touches_the_file(self):
        for number in range(3):
            self.commit(f"fix: crash {number}", "src/a.py")
        self.signals()
        text, _ = self.signals()
        self.assertEqual(text.strip(), "no new records")
        self.assertEqual(self.new_text().count("weak code spot"), 1)
        self.commit("fix: again", "src/a.py")
        self.signals()
        self.assertEqual(self.new_text().count("weak code spot"), 2)  # a new fix, a new record
        state = json.loads((self.pfolder / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(len(state[retro.SIGNALS_SEEN]), 2)

    STATS = {"v": 1, "project": "repo", "days": 3.0, "compare": True, "limit_units": 1000, "units": 120, "share": 12.0,
             "helpers": [{"type": "coder", "model": "Opus", "units": 80, "share": 8.0, "runs": 4, "per_run": 20,
                          "before": {"units": 40, "runs": 4, "per_run": 10}, "grew": True},
                         {"type": "tester", "model": "Opus", "units": 20, "share": 2.0, "runs": 2, "per_run": 10,
                          "before": {"units": 20, "runs": 5, "per_run": 4}, "grew": True},  # 2 runs: noise
                         {"type": "docs", "model": "Sonnet", "units": 20, "share": 2.0, "runs": 5, "per_run": 4,
                          "before": {"units": 20, "runs": 5, "per_run": 4}, "grew": False}],
             "skills": [], "biggest": {"kind": "helper", "name": "coder · Opus", "units": 80, "share": 8.0},
             "previous": {"units": 60, "share": 6.0}}

    # protects: Flow
    def test_spend_signs_name_the_share_the_costlier_helper_and_the_biggest_consumer(self):
        text, stub = self.signals(self.STATS)
        self.assertEqual(stub.call_args.args[:2], ("paid-api", ["stats", "--days", "3", "--project", "repo", "--compare", "--json"]))
        lines =[line for line in self.new_text().splitlines() if "spend sign" in line]
        self.assertEqual(lines, [
            "- repo | - | spend sign | share rose: 12.0% of the weekly limit in the last 3 days, before 6.0%",
            "- repo | - | spend sign | helper coder · Opus costs more per run: 1.00% -> 2.00% of the weekly limit per "
            "run at its size now (x2.0), runs 4 -> 4",
            "- repo | - | spend sign | biggest consumer: helper coder · Opus, 8.0% of the weekly limit in the last 3 "
            "days; look for one saving here, test with a two-variant experiment",
        ])
        self.assertIn("added 3 record(s)", text)
        again, _ = self.signals(self.STATS)  # the same window the same day: never twice
        self.assertEqual(again.strip(), "no new records")

    # protects: Bug
    def test_the_same_work_under_a_smaller_limit_is_no_risen_share(self):
        self.signals({**self.STATS, "helpers": [], "previous": {"units": 119, "share": 6.0}})  # an offer has ended
        self.assertNotIn("share rose", self.new_text())

    # protects: Edge
    def test_a_missing_or_quiet_spend_kit_leaves_only_the_history_records(self):
        for number in range(3):
            self.commit(f"fix: crash {number}", "src/a.py")
        self.signals(None)  # spend-kit not found
        self.signals({**self.STATS, "units": 0})  # nothing spent: no biggest consumer to name
        text = self.new_text()
        self.assertEqual(text.count("weak code spot"), 1)
        self.assertNotIn("spend sign", text)


class SessionMovesTestCase(RetroFixture):
    """The session moves and the units with no owner message (`retro_spend.py`), on a store built from dev-kit's schema."""

    RECORDS = PLUGIN.parent / "dev-kit" / "scripts" / "records"
    FILE = "2026-12-20-1815-lead.md"
    LOAD = {"type": "user", "origin": {"kind": "human"}, "message": {
        "content": f"<command-name>/dev-kit:project-lead</command-name><command-args>handoff: {FILE}</command-args>"}}

    def setUp(self):
        super().setUp()
        folder = self.tmp / "records"
        folder.mkdir()
        self.conn = sqlite3.connect(folder / retro.fixes.STORE_FILE)
        self.addCleanup(self.conn.close)
        for name in ("schema.sql", "views.sql"):
            self.conn.executescript((self.RECORDS / name).read_text(encoding="utf-8"))
        self.conn.execute("INSERT INTO model_rates (model, u_in, u_out, u_cr, u_c5, u_c1) VALUES ('m', 1, 1, 1, 1, 1)")
        patcher = mock.patch.dict(os.environ, {"RECORDS_DIR": str(folder)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.start = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=2)

    def at(self, minute, form="%Y-%m-%dT%H:%M:%S.000Z"):
        return (self.start + datetime.timedelta(minutes=minute)).strftime(form)

    def log(self, minute, kind, session, detail):
        self.conn.execute("INSERT INTO log_events (ts, kind, name, session_id, project, detail, line_hash) VALUES"
                          " (?, ?, 'L: repo', ?, 'repo', ?, ?)",
                          (self.at(minute, "%Y-%m-%dT%H:%M:%SZ"), kind, session, detail, f"{minute}{kind}{session}"))

    def session(self, session, *rows, lines=()):
        """A session with its rows `(minute, units)` (a message) or `(minute, origin, sender)` (an opened turn; the sender
        "command" makes it a slash command), and its transcript `lines`."""
        path = self.write(f"proj/{session}.jsonl", lines)
        file = self.conn.execute("INSERT INTO files (path, kind) VALUES (?, 'main')", (str(path),)).lastrowid
        self.conn.execute("INSERT INTO sessions (session_id, project, name) VALUES (?, 'repo', 'L: repo')", (session,))
        for number, (minute, what, *sender) in enumerate(rows):
            if sender:
                command = sender[0] == "command"
                self.conn.execute(
                    "INSERT INTO turns (file_id, uuid, session_id, ts, origin, is_meta, is_result, command, from_name, pos)"
                    " VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, 0)", (file, str(number), session, self.at(minute), what,
                                                              int(what != "human"), "x" if command else None, sender[0]))
            else:
                self.conn.execute("INSERT INTO messages (file_id, message_id, session_id, ts, project, model, input) VALUES"
                                  " (?, ?, ?, ?, 'repo', 'm', ?)", (file, str(number), session, self.at(minute), what))

    def move(self, old, new, minute, lines=(), asked=True, before=300_000, gap=100):
        """A move at `minute`: the idle ask 2 minutes earlier, the handoff, the load and a message `gap` minutes later."""
        rows = [(minute - 60, "human", ""), (minute - 59, 70_000), (minute - 1, 200_000)]
        if asked:
            self.log(minute - 2, "MOVE-ASKED", old, "idle 50 min")
            rows.append((minute - 2, "peer", "wake-1f"))
        self.session(old, *rows)
        self.session(new, (minute, "human", "command"), (minute + 1, before), (minute + gap, "human", ""),
                     (minute + gap + 1, 900_000), lines=[self.LOAD, *lines])
        self.log(minute, "HANDOFF-CLEAR", old, self.FILE)

    def moves(self):
        """The `(session, detail)` of each move line `signals` adds."""
        self.conn.commit()
        with mock.patch.object(retro.slot_plugin, "run", return_value=None):
            text = self.project_cmd("signals")
        return [tuple(line.split(" | ")[1::2]) for line in text.splitlines() if "automatic session move" in line]

    # protects: Bug - 53 automatic moves of 2026-12-10..23, a median of 407K units before any message, gave no sign
    def test_an_automatic_move_with_no_message_to_answer_is_one_sign_with_its_cost(self):
        self.move("old00001", "new00001", 0)
        self.move("old00002", "new00002", 300, asked=False)  # the owner asked for it: no waste
        self.move("old00003", "new00003", 600, before=20_000)  # its message came while the load ran
        self.move("old00004", "new00004", 900, gap=3)  # a letter woke the paused session and was sent after the load
        self.session("other001", (-2, "human", "command"), lines=[self.LOAD])  # another Lead's load of the same file name
        self.assertEqual(self.moves(), [(
            "L: repo (new00001)", "automatic session move with no message to answer: 300K units before the first message, "
                                  "200K for the handoff; first message: after 100 min")])
        self.assertEqual(self.moves(), [], "one sign per move")

    # protects: Rule
    def test_a_move_whose_load_carries_the_held_message_is_no_sign_and_is_real_work(self):
        held = {"type": "attachment", "attachment": {"type": "hook_additional_context", "content": [
            f"{parts.PAUSE_HEADING}; answer it now:\n\n[owner] go on"]}}
        self.move("old00001", "new00001", 0, lines=[held])
        self.assertEqual(self.moves(), [])
        self.assertTrue(retro.fixes.real_work([(1, self.LOAD), (2, held)]))
        self.assertFalse(retro.fixes.real_work([(1, self.LOAD)]))
        gate = PLUGIN.parent / "dev-kit" / "hooks" / "autostart-gate.py"
        self.assertIn(parts.PAUSE_HEADING, gate.read_text(encoding="utf-8"), "the hook writes the heading the retro looks for")

    # protects: Rule
    def test_a_move_with_no_message_yet_waits_a_day_for_its_sign(self):
        self.start = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)
        self.move("old00001", "new00001", 0)
        self.conn.execute("DELETE FROM turns WHERE session_id = 'new00001' AND from_name = ''")
        self.assertEqual(self.moves(), [])

    # protects: Flow
    def test_spend_table_sums_the_units_with_no_owner_message_per_cause(self):
        self.move("old00001", "new00001", 0)
        self.conn.commit()
        lines = self.project_cmd("spend-table", "--days", "3").splitlines()
        self.assertIn("пробудження | 200000 | ", "\n".join(lines))
        self.assertIn("кастомний компакт, переїзди | 500000 | ", "\n".join(lines))
        alone = next(line for line in lines if line.startswith("без повідомлення власника | "))
        self.assertRegex(alone, r"\| 500000 \| ~[\d.]+% \| 34% of .* \| автоматичні переїзди ~[\d.]+%, сторож ~[\d.]+%$")
        self.assertTrue(lines[-1].startswith("top | "))


RULES_KIT_SUBSCRIPTION = """| Setting | Value |
|---|---|
| set | rules-kit |
| reviewed by | ClaudeDevKit |
| lands by | merged |

## Files

| Path | Type | Part kinds |
|---|---|---|
| skills/retro/SKILL.md | process | skill rules-kit:retro |
"""


def human(text, stamp="2026-12-10T10:00:00Z"):
    return {"type": "user", "timestamp": stamp, "origin": {"kind": "human"}, "message": {"role": "user", "content": text}}


def text_reply(text, stamp="2026-12-10T10:00:05Z"):
    return {"type": "assistant", "timestamp": stamp, "message": {"content": [{"type": "text", "text": text}]}}


class DeepTestCase(RetroFixture):
    """«Retro:» / «Docs:» sessions read by the reviewing project, `pick`, `deep-cost` and `spend-table`."""

    def setUp(self):
        super().setUp()
        plugin = self.tmp / "plugins" / "rules-kit"
        (plugin / "skills" / "retro").mkdir(parents=True)
        (plugin / "rules-subscription.md").write_text(RULES_KIT_SUBSCRIPTION, encoding="utf-8")
        (plugin / "skills" / "retro" / "SKILL.md").write_text("# Retro\n\nRead the packets.\n", encoding="utf-8")
        (self.repo / "CLAUDE.md").write_text("# Rules\n\nAsk before you deploy.\n", encoding="utf-8")

    def retro_transcript(self, session, title="Retro: repo", age_s=1800):
        """A retro session of the project `repo` with a repeated failing call (a finding and a part sign)."""
        entries = [{"type": "custom-title", "customTitle": title}]
        for n in range(3):
            entries.append(call(f"r{n}", "Read", {"file_path": "a.py"}, f"2026-12-10T10:0{n}:00Z"))
            entries.append(result(f"r{n}", f"2026-12-10T10:0{n}:10Z", error=True))
        path = self.write(f"proj/{session}.jsonl", entries)
        os.utime(path, (time.time() - age_s, time.time() - age_s))
        return path

    # protects: Rule
    def test_a_retro_sessions_findings_go_to_the_rules_kit_set_not_the_projects_own(self):
        self.retro_transcript("abcdef1234")
        self.run_cmd("scan", "--force")
        self.assertIn("abcdef12", self.new_text(self.set_folder("rules-kit")))
        self.assertNotIn("abcdef12", self.new_text())

    # protects: Rule
    def test_parts_of_the_reviewing_project_take_an_ended_retro_session_of_another_project_not_a_running_one(self):
        devkit, _ = self.devkit_project()
        self.retro_transcript("abcdef1234")
        self.retro_transcript("fedcba9876", age_s=0)  # still running
        since = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
        text = self.run_cmd("parts", "--since", since, "--project", str(devkit))
        self.assertIn("abcdef12", text)
        self.assertNotIn("fedcba98", text)
        self.assertNotIn("abcdef12", self.run_cmd("parts", "--since", since, "--project", str(self.repo)))

    def talk(self, session, owner_texts, extra=(), reply="ok"):
        """A main session of `repo`: owner messages, each answered by `reply` (None: no text), and `extra` lines."""
        entries = [{"type": "custom-title", "customTitle": f"Work {session}"}]  # no task title: no brief left out
        for text in owner_texts:
            entries.append(human(text))
            if reply is not None:
                entries.append(text_reply(reply))
        entries += list(extra)
        return self.write(f"proj/{session}.jsonl", entries)

    def picks(self, text):
        return [line.split(" | ") for line in text.splitlines() if line.startswith("pick | ")]

    # protects: Rule
    def test_pick_gives_each_kind_its_session_by_counts_and_a_session_to_one_kind_only(self):
        asks = [call(f"q{n}", "AskUserQuestion", {"questions": []}, "2026-12-10T10:01:00Z") for n in range(2)]
        launches = [call(f"a{n}", "Agent", {"subagent_type": "coder"}, "2026-12-10T10:02:00Z") for n in range(3)]
        self.talk("aaaaaaaa1", ["one", "two", "three"], asks + launches)  # most asks and most launches
        self.talk("bbbbbbbb1", ["one", "two", "three"], launches[:1], reply="a long reply " * 20)
        self.talk("cccccccc1", ["one", "two", "three"], launches[:1], reply=None)
        self.talk("dddddddd1", ["one", "two"], asks)  # under 3 owner messages: no candidate
        with mock.patch.object(retro, "PICK_PER_KIND", 1), mock.patch.object(retro, "PICK_SIGN_OWNER", 1):
            found = {kind: label for _, kind, label, *_ in self.picks(self.project_cmd("pick"))}
        self.assertEqual(found, {"ask": "Work aaaaaaaa1 (aaaaaaaa)", "write": "Work bbbbbbbb1 (bbbbbbbb)",
                                 "work": "Work cccccccc1 (cccccccc)"})

    # protects: Bug - the project that reviews the retros of every project also picked the others' ordinary sessions
    def test_pick_of_the_reviewing_project_leaves_out_other_projects_ordinary_sessions(self):
        devkit, _ = self.devkit_project()
        self.talk("aaaaaaaa1", ["one", "two", "three"], [call("a", "Agent", {}, "2026-12-10T10:02:00Z")])
        self.assertEqual(self.picks(self.run_cmd("pick", "--project", str(devkit))), [])

    # protects: Rule
    def test_pick_takes_the_part_of_a_rule_edit_and_its_packet_loads_and_marks_the_finding(self):
        edit = call("e", "Edit", {"file_path": str(self.repo / "CLAUDE.md")}, "2026-12-10T10:03:00Z")
        self.talk("eeeeeeee1", ["one", "two", "fix the rule"], [edit])
        rows = [row for row in self.picks(self.project_cmd("pick")) if row[1] == "rule-edit"]
        self.assertEqual(len(rows), 1)
        packet = rows[0][4].strip()
        self.assertIn("Kind: rule-edit", Path(packet).read_text(encoding="utf-8"))
        self.project_cmd("add", "--text", "a finding", "--packet", packet)
        self.assertIn("| deep: rule-edit", self.new_text())

    # protects: Rule
    def test_pick_keeps_its_packets_under_the_cap(self):
        for n in range(4):
            self.talk(f"{n}aaaaaaa1", ["one", "two", "three?"], reply="words " * 200 + "?")
        text = self.project_cmd("pick", "--cap", "500")
        total = int(re.search(r"pick total \| (\d+) of 500", text).group(1))
        self.assertLessEqual(total, 500)
        self.assertIn("(over the cap, not written)", text)

    # protects: Rule
    def test_pick_gives_a_kind_one_calm_session_beside_those_with_a_sign(self):
        for n in range(3):  # calm: few owner messages, no launch
            self.talk(f"{n}ccccccc1", ["one", "two", "three"])
        for n in range(4):
            self.talk(f"{n}aaaaaaa1", ["m"] * retro.PICK_SIGN_OWNER, [call("a", "Agent", {}, "2026-12-10T10:02:00Z")] * (n + 1))
        with mock.patch.object(retro, "PICK_KINDS", ("work",)):
            found = [row[2] for row in self.picks(self.project_cmd("pick"))]
        self.assertEqual(sum("ccccccc" in label for label in found), 1, found)
        self.assertEqual([label[5] for label in found if "aaaaaaa" in label], ["3", "2"], "the most launches first")

    # protects: Bug - a session kept out by the cap still took the kind's place, so the kind got fewer sessions
    def test_a_session_the_cap_keeps_out_leaves_its_place_to_the_next_one(self):
        self.talk("bbbbbbbb1", ["one", "two", "three"], reply="a long reply " * 40)
        self.talk("cccccccc1", ["one", "two", "three"], reply="a long reply " * 20)
        real = retro.pick_packet

        def fake(folder, path, *args):
            return None if path.stem.startswith("bbbbbbbb") else real(folder, path, *args)

        with mock.patch.object(retro, "PICK_PER_KIND", 1), mock.patch.object(retro, "PICK_SIGN_OWNER", 1), \
                mock.patch.object(retro, "pick_packet", fake):
            rows = self.picks(self.project_cmd("pick"))
        written = [row[2] for row in rows if row[1] == "write" and "over the cap" not in row[-1]]
        self.assertEqual(written, ["Work cccccccc1 (cccccccc)"])

    # protects: Rule
    def test_pick_runs_every_n_weekly_readings_and_writes_nothing_between(self):
        self.talk("aaaaaaaa1", ["one", "two", "three"], [call("a", "Agent", {}, "2026-12-10T10:02:00Z")])
        retro.write_json(self.pfolder / "state.json", {"root": str(self.repo), "deep_every_weeks": 2, "last_review": "2026-12-01T10:00:00+00:00"})
        self.assertTrue(self.picks(self.project_cmd("pick")))
        state = json.loads((self.pfolder / "state.json").read_text(encoding="utf-8"))
        retro.write_json(self.pfolder / "state.json", {**state, "deep_read_at": "2026-12-08T10:00:00+00:00"})
        text = self.project_cmd("pick")
        self.assertEqual(text.strip(), "pick: not this run (every 2 weekly readings, next in 1)")
        self.assertEqual(len((self.pfolder / retro.DEEP_RUNS).read_text(encoding="utf-8").splitlines()), 1)

    # protects: Flow
    def test_deep_cost_counts_the_runs_and_findings_and_every_sets_the_frequency_with_a_change_line(self):
        self.talk("aaaaaaaa1", ["one", "two", "three"], [call("a", "Agent", {}, "2026-12-10T10:02:00Z")])
        self.project_cmd("pick")
        items = self.folder / "items"
        items.mkdir(parents=True)
        (items / "x.md").write_text("# X\n- status: worked\n- seen: 2026-12-10 | a | deep: work\n", encoding="utf-8")
        # Edge: the retro writes `seen:` by hand and often without the suffix; its finding then names the session and line
        (self.folder / "seen").mkdir(parents=True, exist_ok=True)
        (self.folder / "seen" / "add-1.md").write_text(
            "- 2026-12-10 | from repo | reader: a | L7: a | Work (abcdef12) L52 | b | deep: ask\n"
            "- 2026-12-10 | from repo | reader: c | CLAUDE.md:3 | Work (abcdef12) L90 | d\n", encoding="utf-8")
        for name, line in (("y", 52), ("z", 90)):
            (items / f"{name}.md").write_text(f"# Y\n- status: fixed\n- seen: 2026-12-10 | Work (abcdef12) | L12, L{line}: a\n",
                                              encoding="utf-8")
        last = self.project_cmd("deep-cost").strip().splitlines()[-1]
        self.assertRegex(last, r"^deep-cost: ~[\d.e-]+% of the weekly limit over 1 runs, 2 findings, 2 landed; every 1 weekly readings$")
        self.project_cmd("deep-cost", "--every", "3", "--why", "few findings", "--title", "Рідший розбір")
        state = json.loads((self.pfolder / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["deep_every_weeks"], 3)
        item = (self.set_folder("rules-kit") / "items" / f"{retro.DEEP_ITEM}.md").read_text(encoding="utf-8")
        self.assertIn("- status: worked", item)
        self.assertIn('Глибокий розбір сесій тепер раз на 3 тижневих читань | few findings | - | {"title": "Рідший розбір"}', item)

    # protects: Bug
    def test_hook_context_before_a_compaction_is_not_carried_after_it(self):
        def hook(chars):
            return {"type": "attachment", "attachment": {"type": "hook_additional_context", "content": ["x" * chars]}}

        def turn(name):
            return {"type": "assistant", "message": {"id": name, "content": []}}
        compact = {"type": "system", "subtype": "compact_boundary"}
        rows = [hook(4000), turn("a"), compact, turn("b"), hook(400), turn("c")]
        self.assertEqual(retro.hook_context_tokens(list(enumerate(rows, 1))), 1000 + 0 + 100)

    # protects: Flow
    def test_spend_table_sorts_rows_by_share_and_shows_unknown_parts(self):
        hook = {"type": "attachment", "attachment": {"type": "hook_additional_context", "content": ["x" * 4000]}}
        turns = [{"type": "assistant", "message": {"id": f"m{n}", "content": []}} for n in range(3)]
        self.write("proj/hooks0001.jsonl", [hook] + turns)
        moved = {"type": "assistant", "message": {"id": "f", "usage": {"input_tokens": 10, "cache_read_input_tokens":
                                                                        999990}, "content": []}}
        self.write("proj/moved001.jsonl", [{"type": "user", "origin": {"kind": "human"}, "message": {
            "content": "<command-name>/dev-kit:project-lead</command-name>"}}, moved])
        api_log = self.tmp / "api.jsonl"
        api_log.write_text(json.dumps({"ts": "2099-01-01T00:00:00Z", "project": "repo", "cost_usd": 1.5}) + "\n",
                           encoding="utf-8")
        with mock.patch.dict(os.environ, {"DEV_KIT_API_LOG": str(api_log)}):
            rows = [line.split(" | ") for line in self.project_cmd("spend-table").splitlines()[1:]]
        self.assertEqual([row[0] for row in rows[:2]], ["кастомний компакт, переїзди", "контекст хуків"])
        self.assertEqual(rows[0][1], "1000000")
        self.assertEqual(rows[1][1], "3000")
        self.assertIn(["пробудження: невідомо", "невідомо", "невідомо"], [row[:3] for row in rows])
        self.assertIn("1.50", [row[3] for row in rows if row[0] == "платні виклики API"])
        self.assertEqual(rows[-1][:2], ["top", "кастомний компакт, переїзди"])


if __name__ == "__main__":
    unittest.main()
