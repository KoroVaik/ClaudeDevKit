import io
import datetime
import json
import os
import re
import shutil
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
            self.assertIsNone(retro.spend_client.command())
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
        scan = [retro.sys.executable, "-X", "utf8", str(Path(retro.__file__).resolve()), "scan"]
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

    def retro_start(self, claude="fake-claude"):
        """`rules-kit start` with the spawn recorded; `(exit code, recorded commands, output)`."""
        spawned = []
        out = io.StringIO()
        with mock.patch.object(retro, "spawn", lambda argv, cwd=None: spawned.append((argv, cwd))), \
                mock.patch.object(claude_path, "find_claude", return_value=claude), \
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
        self.findings(retro.RETRO_ENOUGH)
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

    # protects: Flow
    def test_the_run_file_tells_the_docs_session_what_the_retro_did(self):
        self.scanned_today()
        hours = lambda value: (retro.now_utc() - datetime.timedelta(hours=value)).isoformat()  # noqa: E731
        run_file = self.retro / retro.RUNS_FOLDER / f"{folder_naming.folder_name(self.repo)}.json"
        self.start()  # nothing waits: the file still says so
        self.assertEqual(json.loads(run_file.read_text(encoding="utf-8")),
                         {"root": str(self.repo), "retro_started": None, "last_review": None, "retro_branch": None,
                          "retro_due": False})
        self.findings(retro.RETRO_ENOUGH)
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
        self.findings(retro.RETRO_ENOUGH, "new/b.md")
        self.retro_state(last_review=hours(retro.REVIEW_HOURS - 1))
        self.start()
        self.assertFalse(json.loads(run_file.read_text(encoding="utf-8"))["retro_due"])  # reviewed lately

    # protects: Rule
    def test_a_retro_is_due_for_enough_records_a_revert_request_a_reverted_item_and_new_sessions_after_a_fix(self):
        # With no new finding the retro would never start to carry out the last three.
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True, text=True).stdout.strip()
        self.retro_state()
        self.assertEqual(self.due_reasons(), [], "nothing waits")
        self.findings(retro.RETRO_ENOUGH - 1)
        self.assertEqual(self.due_reasons(), [], "too few records for a retro run")
        self.findings(1, "new/b.md")
        self.assertEqual(self.due()[0], ("retro", f"{retro.RETRO_ENOUGH} new records"))
        for path in self.new_files():
            path.unlink()
        self.put("items/stuck.md", "# t\n- status: reverted\n")
        self.assertEqual(self.due()[0], ("retro", "second try waits repo/stuck"))
        (self.folder / "items" / "stuck.md").unlink()
        self.put("items/bad.md", f"# t\n- status: fixed\n- fix: {retro.today()} | repo | {head} | CLAUDE.md | -\n")
        self.assertEqual(self.due_reasons(), [], "a fixed item with no session after it has nothing to check")
        later = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat()
        self.write("proj/cccc3333-0.jsonl", [{"type": "user", "timestamp": later, "message": {"content": "y"}}])
        self.assertEqual(self.due()[0], ("retro", "check waits repo/bad"))
        self.retro_state(last_review=(retro.now_utc() - datetime.timedelta(hours=1)).isoformat())
        self.assertEqual(self.due_reasons(), [], "reviewed lately")
        self.retro_state()
        retro.fixes.request(retro.fixes.Item(self.folder / "items" / "bad.md", "repo"), self.retro)
        (self.folder / "items" / "bad.md").write_text("# t\n- status: worked\n", encoding="utf-8")  # no check left
        self.assertEqual(self.due()[0], ("retro", "revert request repo/bad"))
        self.retro_state(retro_started=retro.now_utc().isoformat())
        self.assertEqual(self.due_reasons(), [], "a retro that runs is not due again")

    # protects: Rule
    def test_no_retro_is_due_or_started_while_the_docs_session_may_still_run(self):
        self.retro_state()
        self.findings(retro.RETRO_ENOUGH)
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
        self.retro_state()
        self.assertEqual(self.due(), [("report", "never"), ("signals", "never")])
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
        many = "".join(f"- line {n}\n" for n in range(retro.RETRO_ENOUGH))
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
        self.assertEqual(self.devkit_due()[0], ("critical", "2 new; first: experiment alarm: L: Zhratva (abcd1234)"))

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

    # protects: Bug - a session on dev-kit before 2026-12-05 still files its move refusal with `--set pult`
    def test_add_to_the_old_set_name_pult_lands_in_pc_kit(self):
        self.plugin_set("pc-kit")
        self.with_devkit(last_review=self.hours(1))
        self.spawned_by("add", "--critical", "--set", "pult", "--from", "L: Zhratva", "--text", "a refusal")
        self.assertEqual(self.devkit_due()[0], ("critical", "1 new; first: a refusal: from L: Zhratva"))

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

    def weekly_item(self, set_name, key, status, title, *details, days_ago=1):
        """An item file; a detail is the text of one `- seen:` line after the session column, the n-th dated
        `days_ago` + n days before today (inside the week of `weekly_report` by default)."""
        path = self.set_folder(set_name) / "items" / f"{key}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        today = datetime.date.today()
        path.write_text(f"# {title}\n- status: {status}\n" + "".join(
            f"- seen: {today - datetime.timedelta(days=days_ago + n)} | S | {detail}\n"
            for n, detail in enumerate(details)), encoding="utf-8")

    def window_stamps(self):
        """`(start, end)` of the stats window of `project_stats`: the three days before today, at noon UTC."""
        today = datetime.date.today()
        return tuple(f"{today - datetime.timedelta(days=days)}T12:00:00Z" for days in (3, 0))

    def project_stats(self, **changes):
        """The `spend-kit stats --days 3 --project NAME --compare --json` object of a project."""
        start, end = self.window_stamps()
        stats = {"v": 1, "project": "repo", "days": 3.0, "compare": True, "start": start, "end": end,
                 "limit_units": 1000, "units": 120, "share": 12.04,
                 "helpers": [{"type": "coder", "model": "Opus", "units": 60, "share": 6.0, "runs": 3, "per_run": 20,
                              "before": {"units": 15, "runs": 1, "per_run": 15}, "grew": True},
                             {"type": "dev-kit:reviewer", "model": "Sonnet", "units": 10, "share": 1.0, "runs": 2,
                              "per_run": 5, "before": None, "grew": False},
                             {"type": "mystery", "model": "Sonnet", "units": 1, "share": 0.1, "runs": 1, "per_run": 1,
                              "before": {"units": 2, "runs": 1, "per_run": 2}, "grew": False}],
                 "skills": [{"name": "manager", "units": 40, "share": 4.0, "runs": 2}],
                 "biggest": {"kind": "helper", "name": "coder · Opus", "units": 60, "share": 6.0},
                 "previous": {"start": start, "end": end, "units": 90, "share": 9.0}}
        stats.update(changes)
        return stats

    def local_date(self, stamp):
        return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().strftime("%d.%m")

    def report(self, *args):
        """`rules-kit report --out <file> ARGS`: `(printed lines, the file's text)`."""
        path = self.tmp / "out" / "report.md"
        printed = self.run_cmd("report", "--out", str(path), *args).strip().splitlines()
        return printed, path.read_text(encoding="utf-8")

    # protects: Flow
    def test_the_report_of_a_project_shows_a_summary_its_problems_and_where_the_limit_went(self):
        today = datetime.date.today()
        old = today - datetime.timedelta(days=10)
        spend = "rework {}% of the weekly limit"
        self.weekly_item("repo", "fixed-ok", "worked", "Ціна A", spend.format(2.0))
        self.weekly_item("repo", "fixed-open", "fixed", "Ціна B", spend.format(5.0))
        self.weekly_item("repo", "long-ago", "fixed", "Давня", spend.format(9.0))
        self.weekly_item("alpha", "wait-a", "waiting", "Чекає A", spend.format(1.0))
        self.weekly_item("alpha", "wait-b", "second-try", "Чекає B", spend.format(1.5), spend.format(1.5))
        self.weekly_item("alpha", "work-two", "waiting", "Хук хибно блокує", "x", "y")
        self.weekly_item("repo", "parked-one", "parked", "Відкладена", spend.format(8.0))
        record = retro.fixes.record
        record(self.retro, "repo", "fixed-ok", "fixed", "Виправлено: Ціна A", today)
        record(self.retro, "repo", "fixed-ok", "worked", "Перевірено: Ціна A", today)
        record(self.retro, "repo", "fixed-open", "fixed", "Виправлено: Ціна B", today)
        record(self.retro, "repo", "long-ago", "fixed", "Виправлено: Давня", old)
        record(self.retro, "repo", "parked-one", "parked", "Відкладено: Відкладена", today)
        self.fake(stats=self.project_stats(), experiments=[
            {"type": "dev-kit:coder", "old": "sonnet-high", "stopped": {}, "decided": None, "reason": "", "variants": [
                {"variant": "sonnet-high", "runs": 2, "units_per_run": 5, "signs_per_run": 0.0},
                {"variant": "opus-low", "runs": 1, "units_per_run": 5, "signs_per_run": 2.0}]},
            {"type": "manager", "old": "opus-medium", "stopped": {}, "decided": None, "reason": "", "variants": [
                {"variant": "opus-medium", "runs": 0, "units_per_run": 0, "signs_per_run": 0.0}]}])
        first, last = map(self.local_date, self.window_stamps())
        printed, text = self.report("--project", str(self.repo))
        self.assertEqual(printed, [str((self.tmp / "out" / "report.md").resolve()),
                                   "offer: Показати звіт ретро? 12% ліміту, 2 цікаві випадки"])
        coder = "помічник «пише код», Opus, 3 запуски"
        self.assertEqual(text, "\n".join([
            f"# Ретро repo, {first} - {last}", "Витрачено 12% тижневого ліміту (попередні 3 дні: 9%)", "",
            f"- Найдорожче: {coder} (6%) і інструкція «ведення задачі» (4%)",
            f"- Запуск дорожчий: {coder}",
            "- Виправлено, не перевірено: Ціна B", "",
            "## Проблеми", "| Проблема | Разів | Ліміту | Стан |", "|---|---|---|---|",
            "| Ціна B | 1 | 5% | виправлено, не перевірено |", "",  # the set `alpha` is not the project's
            "## Куди пішов ліміт", "| Що | Ліміту | Порівняно з минулими 3 днями |", "|---|---|---|",
            f"| {coder} | 6% | запуск дорожчий |", "| інструкція «ведення задачі» | 4% | новий |",
            "| помічник «перевіряє зміну», Sonnet, 2 запуски | 1% | новий |",
            "| помічник «mystery», Sonnet, 1 запуск | 0.1% |  |",
            "| Решта роботи | 0.9% |  |"]) + "\n")  # 120 units less 111 shown, of 1000
        printed, text = self.report("--all", "--days", "7")
        self.assertEqual(printed[1], "offer: Показати звіт ретро? 12% ліміту, 3 цікаві випадки")
        self.assertTrue(text.startswith(f"# Усі проєкти, {first} - {last}\n"))
        self.assertIn("- Найчастіше: Чекає B (2 рази)\n", text)  # 2 sightings and the larger share beat «Хук»
        self.assertIn("| Чекає B | 2 | 3% | ще не виправлено |", text)  # every set
        self.assertIn("| Хук хибно блокує | 2 | - | ще не виправлено |", text)
        self.assertTrue(text.endswith("## Перевірка дешевших моделей\n| Помічник і варіант | Запусків | Ознак на запуск |\n"
                                      "|---|---|---|\n| пише код, sonnet-high | 2 | 0.0 |\n| пише код, opus-low | 1 | 2.0 |\n"))

    # protects: Edge
    def test_a_report_with_no_units_no_period_before_and_no_case_is_two_lines_and_not_offered(self):
        self.fake(stats=self.project_stats(units=0, share=0, helpers=[], skills=[], biggest=None, previous=None))
        printed, text = self.report("--project", str(self.repo), "--days", "1")
        first, last = map(self.local_date, self.window_stamps())
        self.assertEqual(text, f"# Ретро repo, {first} - {last}\nВитрачено 0% тижневого ліміту\n")
        self.assertEqual(printed[1], "offer: none")
        self.assertEqual(self.exit_code("report", "--project", str(self.repo), "--out", "x.md", "--days", "0"), 2)
        self.assertEqual(self.exit_code("report", "--project", str(self.tmp), "--out", "x.md"), 2)  # no retro project

    # protects: Rule
    def test_the_rest_row_makes_the_rows_add_up_and_the_comparison_column_needs_the_days_before(self):
        stats = self.project_stats(previous=None)
        rows = retro.limit_rows(stats)
        self.assertEqual(rows[-1][0], "Решта роботи")
        self.assertAlmostEqual(sum(share for _, share, _ in rows), 12.0)
        self.assertEqual({trend for _, _, trend in rows}, {""})
        lines, _ = retro.report_lines("Ретро repo", 1, self.project_stats(), [], (None, None))
        self.assertIn("Витрачено 12% тижневого ліміту (попередній 1 день: 9%)", lines)
        self.assertIn("| Що | Ліміту | Порівняно з минулим днем |", lines)
        lines, _ = retro.report_lines("Ретро repo", 21, self.project_stats(), [], (None, None))
        self.assertIn("Витрачено 12% тижневого ліміту (попередній 21 день: 9%)", lines)
        empty = self.project_stats(previous={"start": "x", "end": "y", "units": 0, "share": 0})  # transcripts deleted
        lines, _ = retro.report_lines("Ретро repo", 3, empty, [], (None, None))
        self.assertIn("Витрачено 12% тижневого ліміту", lines)
        self.assertIn("| Що | Ліміту |", lines)
        self.assertEqual([retro.days_word(days) for days in (1, 3, 5, 11, 21, 1.5)],
                         ["1 день", "3 дні", "5 днів", "11 днів", "21 день", "1.5 дня"])
        self.assertEqual([retro.share_text(share) for share in (12.04, 0.01, 0, 3.25)], ["12%", "<0.1%", "0%", "3.2%"])

    def exit_code(self, *args):
        with mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
            return retro.main(list(args))

    # protects: Rule
    def test_a_problems_count_and_share_take_only_the_windows_sightings(self):
        cost = "rework {}% of the weekly limit"
        self.weekly_item("alpha", "both", "waiting", "Нинішня ціна", cost.format(1.0))
        path = self.set_folder("alpha") / "items" / "both.md"
        path.write_text(path.read_text(encoding="utf-8") + f"- seen: 2026-01-05 | S | {cost.format(3.0)}\n",
                        encoding="utf-8")
        self.weekly_item("alpha", "old", "waiting", "Давня ціна", cost.format(2.0), days_ago=20)
        self.weekly_item("alpha", "none", "waiting", "Дорогий помічник", "x")
        today = datetime.date.today()
        window = (today - datetime.timedelta(days=7), today)
        rows = retro.weekly_items(self.retro, self.retro / retro.SETS_FOLDER, window)
        self.assertEqual([row[:3] for row in rows], [
            ("Нинішня ціна", 1, 1.0), ("Дорогий помічник", 1, None), ("Давня ціна", 0, 0.0)])

    # protects: Rule
    def test_a_fix_counts_from_the_first_day_of_the_window_to_today_so_a_late_report_loses_none(self):
        today = datetime.date.today()
        for key, days in (("before", 12), ("in", 5), ("after", 1)):
            self.weekly_item("alpha", key, "fixed", f"Пункт {key}")
            retro.fixes.record(self.retro, "alpha", key, "fixed", f"Виправлено {key}", today - datetime.timedelta(days=days))
        window = (today - datetime.timedelta(days=9), today - datetime.timedelta(days=2))  # a week that closed 2 days ago
        rows = retro.weekly_items(self.retro, self.retro / retro.SETS_FOLDER, window)
        self.assertEqual(sorted(row[0] for row in rows), ["Пункт after", "Пункт in"])

    # protects: Edge
    def test_the_report_without_spend_kit_says_the_spend_is_unknown_and_still_lists_the_problems(self):
        self.weekly_item("alpha", "work-two", "waiting", "Хук хибно блокує", "x", "y")
        self.fake()  # stats and experiments exit 2, as an older spend-kit without `--days` does
        first, end = retro.report_window(3)
        expected = "\n".join([
            f"# Усі проєкти, {first:%d.%m} - {end - datetime.timedelta(days=1):%d.%m}", "Витрати невідомі", "",
            "- Найчастіше: Хук хибно блокує (2 рази)", "",
            "## Проблеми", "| Проблема | Разів | Стан |", "|---|---|---|",
            "| Хук хибно блокує | 2 | ще не виправлено |"]) + "\n"
        printed, text = self.report("--all")
        self.assertEqual((printed[1], text), ("offer: Показати звіт ретро? 1 цікавий випадок", expected))
        with mock.patch.dict(os.environ, {"SPEND_KIT_BIN": str(self.tmp / "none")}):  # a path that is no file
            self.assertEqual(self.report("--all")[1], expected)

    # protects: Rule
    def test_problems_come_fixed_first_then_by_sightings_then_by_share(self):
        cost = "rework {}% of the weekly limit"
        self.weekly_item("alpha", "few", "waiting", "Рідко", "x")
        self.weekly_item("alpha", "cheap", "waiting", "Часто дешево", cost.format(0.1), cost.format(0.1))
        self.weekly_item("alpha", "dear", "waiting", "Часто дорого", cost.format(1.0), cost.format(1.0))
        self.weekly_item("alpha", "done", "fixed", "Виправлене")
        retro.fixes.record(self.retro, "alpha", "done", "fixed", "Виправлено", datetime.date.today())
        rows = retro.weekly_items(self.retro, self.retro / retro.SETS_FOLDER)
        self.assertEqual([row[0] for row in rows], ["Виправлене", "Часто дорого", "Часто дешево", "Рідко"])

    # protects: Rule
    def test_an_item_fixed_in_the_week_stays_unconfirmed_until_a_later_worked_line_and_a_reverted_one_is_dropped(self):
        today = datetime.date.today()
        for key, status in (("a", "fixed"), ("b", "fixed"), ("c", "reverted")):
            self.weekly_item("alpha", key, status, f"Пункт {key}", "x")
            retro.fixes.record(self.retro, "alpha", key, "fixed", f"Виправлено {key}", today - datetime.timedelta(days=2))
        retro.fixes.record(self.retro, "alpha", "b", "worked", "Перевірено b", today - datetime.timedelta(days=1))
        rows = retro.weekly_items(self.retro, self.retro / retro.SETS_FOLDER)
        self.assertEqual([(row[0], row[3]) for row in rows], [("Пункт a", "виправлено, не перевірено")])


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
        with mock.patch.object(retro.spend_client, "run", return_value=done) as stub:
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
        self.assertEqual(stub.call_args.args[0], ["stats", "--days", "3", "--project", "repo", "--compare", "--json"])
        lines = [line for line in self.new_text().splitlines() if "spend sign" in line]
        self.assertEqual(lines, [
            "- repo | - | spend sign | share rose: 12.0% of the weekly limit in the last 3 days, before 6.0%",
            "- repo | - | spend sign | helper coder · Opus costs more per run: 1.00% -> 2.00% of the weekly limit per "
            "run (x2.0), runs 4 -> 4",
            "- repo | - | spend sign | biggest consumer: helper coder · Opus, 8.0% of the weekly limit in the last 3 "
            "days; look for one saving here, test with a two-variant experiment",
        ])
        self.assertIn("added 3 record(s)", text)
        again, _ = self.signals(self.STATS)  # the same window the same day: never twice
        self.assertEqual(again.strip(), "no new records")

    # protects: Edge
    def test_a_missing_or_quiet_spend_kit_leaves_only_the_history_records(self):
        for number in range(3):
            self.commit(f"fix: crash {number}", "src/a.py")
        self.signals(None)  # spend-kit not found
        self.signals({**self.STATS, "units": 0})  # nothing spent: no biggest consumer to name
        text = self.new_text()
        self.assertEqual(text.count("weak code spot"), 1)
        self.assertNotIn("spend sign", text)


if __name__ == "__main__":
    unittest.main()
