"""dev-kit with add-on plugin folders missing: its hooks and `bin` commands run from a temporary copy of the plugins, once
whole, once without each add-on and once without them all, and must answer as in the whole copy.

The copy, the home folder, the project and the state are temporary; the `claude` command is off PATH, the session list is
a file and the sessions API points at a closed local port, so nothing real is read, started or called."""
import contextlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
BASE = ("dev-kit", "agent-kit")
ADD_ONS = tuple(sorted(p.name for p in PLUGINS.iterdir() if p.is_dir() and p.name not in BASE))
WHOLE = "whole"
SESSION = "11111111-2222-4333-8444-555555555555"
TIME_LIMIT = 60
SKIPPED = shutil.ignore_patterns("__pycache__", "node_modules")

# The calls of each hook event: (tool name or None, the event's own fields). Every matcher of hooks.json must match one.
EVENTS = {
    "PreToolUse": [
        ("Agent", {"tool_input": {"subagent_type": "dev-kit:reviewer", "description": "Review", "prompt": "x",
                                  "run_in_background": True}}),
        *(("Agent", {"tool_input": {"subagent_type": f"{name}:any", "description": "x", "prompt": "x"},
                     "_only_without": name}) for name in ADD_ONS),
        ("Bash", {"tool_input": {"command": "git push origin main", "description": "Push"}}),
        ("PowerShell", {"tool_input": {"command": "Get-Date", "description": "Date", "run_in_background": True}}),
        ("Edit", {"tool_input": {"file_path": "src/a.css", "old_string": "a", "new_string": "b"}}),
        ("Write", {"tool_input": {"file_path": "src/a.css", "content": "a"}}),
        ("SendUserFile", {"tool_input": {"files": ["a.png"], "caption": "Беру айтем: рамка"}}),
        ("SendMessage", {"tool_input": {"to": "L: project", "message": "ВЛАСНИК ВІДПОВІВ - так"}}),
        ("AskUserQuestion", {"tool_input": {"questions": [{"question": "Так?"}]}}),
        ("CronCreate", {"tool_input": {"cron": "0 9 * * *", "prompt": "x"}}),
        ("ScheduleWakeup", {"tool_input": {"delaySeconds": 60}}),
        ("RemoteTrigger", {"tool_input": {"action": "create"}}),
        ("Workflow", {"tool_input": {"script": "export const meta = {}"}}),
    ],
    "PostToolUse": [("AskUserQuestion", {"tool_input": {"questions": [{"question": "Так?"}]}, "tool_response": {}})],
    "UserPromptSubmit": [(None, {"prompt": "Що далі?"})],
    "Stop": [(None, {"last_assistant_message": "Готово.", "stop_hook_active": False})],
    "SessionStart": [(None, {"source": "startup", "session_title": "Talk"})],
}

# bin command -> its runs; a new command must be added here. The slot readers: `handoff refuse` (retro),
# `size --wakes` (paid-api), `records import` (all three slots).
COMMANDS = {
    "dev-kit-app": [["list", "--project", "{project}"], ["start", "--project", "{project}"],
                    ["stop", "--project", "{project}"]],
    "dev-kit-autostart": [["start", "--dry-run"]],
    "dev-kit-bans": [["check", "{project}"]],
    "dev-kit-check-docs": [["--root", "{project}"]],
    "dev-kit-check-tests": [["--root", "{project}"]],
    "dev-kit-docs": [["items", "--project", "{project}"], ["done", "--project", "{project}"]],
    "dev-kit-install-check": [[], ["--mark-checked"]],
    "dev-kit-migrations": [["pending", "--project", "{project}"]],
    "dev-kit-push-approve": [["--words", "так"]],
    "dev-kit-records": [["import"], ["sql", "SELECT count(*) AS n FROM sessions", "--no-import"],
                        ["wait-hint", "--project", "{project}", "--kind", "shell", "--no-import"]],
    "dev-kit-self-push": [["off", "--session", SESSION]],
    "dev-kit-sessions": [["add", "--id", SESSION, "--name", "M: Task", "--task", "x", "--worktree", "{project}"],
                         ["list"], ["others"], ["state"], ["check"], ["fill"],
                         ["size", "--id", SESSION, "--wakes", "{home}/wakes.json"],
                         ["handoff", "refuse", "--session", SESSION, "--reason", "half-done edit"]],
    "dev-kit-worktree": [["sweep", "--dry-run"]],
}
FIGURES = "dev-kit-sessions size"  # its units come from the add-on itself: only its exit code and errors are compared
TELLS = "dev-kit-sessions handoff"  # the one run that says in a line that its slot is empty; any other line is a defect


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def remove(folder):
    """Delete the folder; the import that wait-hint leaves running may hold a file for a few seconds."""
    def writable(function, path, _):  # git's object files are read-only
        with contextlib.suppress(OSError):
            os.chmod(path, stat.S_IWRITE)
            function(path)

    for _ in range(40):
        shutil.rmtree(folder, onexc=writable)
        if not folder.exists():
            return
        time.sleep(0.25)


class Copy:
    """One temporary copy of the plugins without the folders in `missing`, with its own home and project."""

    def __init__(self, root, missing):
        self.root, self.missing = root, missing
        self.home, self.project = root / "home", root / "project"
        for name in BASE + ADD_ONS:
            if name not in missing:
                shutil.copytree(PLUGINS / name, root / "repo" / "plugins" / name, ignore=SKIPPED)
        self.plugin = root / "repo" / "plugins" / "dev-kit"
        self.env = self.environment()
        self.fill()

    def environment(self):
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("CLAUDE", "ANTHROPIC", "DEV_KIT", "RECORDS", "RULES_KIT", "SPEND_KIT", "PYTHON", "GIT_"))}
        env["PATH"] = os.pathsep.join(folder for folder in env.get("PATH", "").split(os.pathsep) if folder and not any(
            (Path(folder) / name).is_file() for name in ("claude", "claude.exe", "claude.cmd")))
        home = str(self.home)
        return {**env, "HOME": home, "USERPROFILE": home, "APPDATA": home, "LOCALAPPDATA": home,
                "CLAUDE_PLUGIN_ROOT": str(self.plugin), "CLAUDE_PROJECT_DIR": str(self.project),
                "CLAUDE_CODE_SESSION_ID": SESSION, "DEV_KIT_AGENTS_JSON": str(self.home / "agents.json"),
                "DEV_KIT_SESSIONS_API": "http://127.0.0.1:9", "DEV_KIT_DOCS_NO_START": "1",
                "GIT_AUTHOR_DATE": "2026-12-01T10:00:00Z", "GIT_COMMITTER_DATE": "2026-12-01T10:00:00Z"}

    def fill(self):
        claude = self.home / ".claude"
        enabled = {f"{name}@market": True for name in BASE + ADD_ONS}
        write(claude / "settings.json", json.dumps({"enabledPlugins": enabled}))
        write(self.home / "agents.json", "[]")
        # An empty file where docs_weekly looks for the claude command: the start is stamped, DEV_KIT_DOCS_NO_START=1 stops it.
        write(self.home / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude"), "")
        write(self.home / "wakes.json", json.dumps({SESSION: 0}))
        stamp = "2026-12-01T10:00:00.000Z"
        common = {"sessionId": SESSION, "cwd": str(self.project), "timestamp": stamp, "isSidechain": False}
        usage = {"input_tokens": 1000, "output_tokens": 500, "cache_read_input_tokens": 100,
                 "cache_creation_input_tokens": 0}
        call = {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "rules-kit list", "description": "List"}}
        lines = [{**common, "type": "user", "uuid": "u1", "message": {"role": "user", "content": "Що далі?"}},
                 {**common, "type": "assistant", "uuid": "a1", "message": {
                     "id": "m1", "role": "assistant", "model": "claude-opus-5-5", "usage": usage,
                     "content": [{"type": "text", "text": "Готово."}, call]}}]
        self.transcript = claude / "projects" / "project" / f"{SESSION}.jsonl"
        write(self.transcript, "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines))
        write(self.project / ".claude" / "dev-kit.md",
              "# Profile\n\n## project-lead\n\n| Setting | Value |\n|---|---|\n| main deploys | no |\n\n## Slots\n\n"
              "| Slot | How |\n|---|---|\n| run-app | `git --version` |\n| stop-app | `git --version` |\n")
        write(self.project / "README.md", "# Project\n")
        for args in (["init", "-q", "-b", "main"], ["add", "."],
                     ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start"]):
            subprocess.run(["git", *args], cwd=self.project, env=self.env, check=True, capture_output=True)

    def run(self, argv, payload=""):
        done = subprocess.run(argv, input=payload.encode("utf-8"), capture_output=True, cwd=self.project, env=self.env,
                              timeout=TIME_LIMIT)
        return done.returncode, self.plain(done.stdout), self.plain(done.stderr)

    def plain(self, raw):
        """The output with this copy's folder and the clock times taken out, so two copies compare."""
        text = raw.decode("utf-8", "replace").replace("\r\n", "\n")
        for form in (json.dumps(str(self.root))[1:-1], str(self.root), self.root.as_posix()):
            text = text.replace(form, "<root>")
        text = re.sub(r"\bproject-[0-9a-f]{10}\b", "<project>", text)  # the state folder's name holds a hash of the path
        return re.sub(r"\d{1,2}:\d\d(:\d\d)?", "<time>", text)

    def results(self):
        """label -> (exit code, stdout, stderr) of every hook call and command run."""
        found = {}
        hooks = json.loads((self.plugin / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event, groups in hooks.items():
            for group in groups:
                for tool, fields in EVENTS[event]:
                    fields = dict(fields)
                    only = fields.pop("_only_without", None)
                    if only and only not in self.missing:
                        continue
                    if tool and not re.fullmatch(group.get("matcher") or ".*", tool):
                        continue
                    payload = {"session_id": SESSION, "transcript_path": str(self.transcript), "cwd": str(self.project),
                               "hook_event_name": event, **({"tool_name": tool} if tool else {}), **fields}
                    agent = fields.get("tool_input", {}).get("subagent_type", "")
                    for hook in group["hooks"]:
                        script, args = re.fullmatch(r'python "\$\{CLAUDE_PLUGIN_ROOT\}/([^"]+)"(.*)',
                                                    hook["command"]).groups()
                        found[f"{event} {tool or ''} {agent} {script}"] = self.run(
                            [sys.executable, str(self.plugin / script), *args.split()], json.dumps(payload))
        self.docs_due = any("docs_started" in path.read_text(encoding="utf-8")
                            for path in (self.home / ".claude" / "dev-kit").glob("*/docs.json"))
        for name, runs in COMMANDS.items():
            for run in runs:
                args = [arg.format(project=self.project, home=self.home.as_posix()) for arg in run]
                found[" ".join([name, *args[:1]])] = self.run([sys.executable, str(self.plugin / "bin" / name), *args])
        return found


class NoAddOnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(tempfile.mkdtemp(prefix="no-addon-")).resolve()
        cls.addClassCleanup(remove, root)
        variants = {WHOLE: (), **{name: (name,) for name in ADD_ONS}, "all": ADD_ONS}
        with ThreadPoolExecutor(len(variants)) as pool:
            copies = dict(zip(variants, pool.map(lambda item: Copy(root / item[0], item[1]), variants.items())))
            cls.results = dict(zip(copies, pool.map(Copy.results, copies.values())))
        cls.docs_due = {name: copy.docs_due for name, copy in copies.items()}

    # protects: Rule - a new hook matcher or bin command cannot slip past this test
    def test_every_hook_matcher_and_command_is_run(self):
        self.assertEqual({p.name for p in (PLUGINS / "dev-kit" / "bin").iterdir() if p.is_file()}, set(COMMANDS))
        hooks = json.loads((PLUGINS / "dev-kit" / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event, groups in hooks.items():
            for group in groups:
                for matcher in (group.get("matcher") or "").split("|"):
                    self.assertTrue(any(not matcher or tool == matcher for tool, _ in EVENTS.get(event, [])),
                                    f"{event} {matcher}")

    # protects: Flow - no crash and no refused tool call, whichever add-on is missing
    def test_nothing_crashes_or_refuses_a_call(self):
        for variant, results in self.results.items():
            for label, (code, out, err) in results.items():
                with self.subTest(missing=variant, run=label):
                    self.assertNotIn("Traceback", out + err)
                    if not label.startswith("dev-kit-"):
                        self.assertEqual((0, ""), (code, err))
                        self.assertNotRegex(out, r'"(permissionDecision|decision)": *"(deny|block)"')

    # protects: Rule - a slot nobody fills is passed over or said in one line; all else is as with every add-on present
    def test_the_answers_are_those_of_the_whole_copy(self):
        whole = self.results[WHOLE]
        for variant, results in self.results.items():
            for label, (code, out, err) in results.items():
                if label not in whole:
                    continue  # a call of a missing add-on's agent: only the test above
                with self.subTest(missing=variant, run=label):
                    self.assertEqual(whole[label][0], code, err)
                    if label != FIGURES:
                        self.assertEqual(whole[label][1], out)
                    extra = [line for line in err.splitlines() if line not in whole[label][2].splitlines()]
                    self.assertLessEqual(len(extra), 1 if label == TELLS else 0, extra)

    # protects: Flow - the slot commands really ran: with the add-on they reach it, without it they go on
    def test_the_slot_readers_reach_the_add_on_only_when_it_is_there(self):
        refuse, size = "dev-kit-sessions handoff", "dev-kit-sessions size"
        self.assertEqual("", self.results[WHOLE][refuse][2])
        self.assertRegex(self.results[WHOLE][size][1], r"units=[1-9]")
        for variant in ("rules-kit", "all"):
            self.assertIn("not reported to the retro", self.results[variant][refuse][2])
        for variant in ("spend-kit", "all"):
            self.assertRegex(self.results[variant][size][1], r"units=0\b")

    # protects: Flow - docs-start.py hides its errors, so its stamp tells that it got past the retro slot's run file
    def test_the_weekly_docs_start_works_without_the_retro_add_on(self):
        self.assertEqual({name: True for name in self.results}, self.docs_due)


if __name__ == "__main__":
    unittest.main()
