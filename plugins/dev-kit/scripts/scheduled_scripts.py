"""The script lines of a project's `## schedule` section (docs/features/scheduled-wakes.md, "A script decides whether to
wake"): a project command runs every N minutes with no model call, and the named session is woken only when it printed something.

A line: `- <session name> | every <N> min | run <command> | <wake text>` (N from 5). The command holds no `|`; it runs with
no shell in the project's main folder, its program looked up there first, at most RUN_S seconds.

`due(project, state, now, run)` runs what is due and returns the lines for the watcher:
- ("wake", session, slot, "<wake text> <output>"): the command printed something. The output is kept, and the command not
  run again, until the caller's state (see scheduled_wakes) says the slot was woken: a command may mark what it printed as
  told, so a wake that waits for a busy session must not lose it. The slot is the local minute of the run.
- ("failed", session, slot, reason): the last runs failed (an exit code other than 0, a time-out, no such program); the slot is
  the first failed run of the row, so the caller tells it once. The next run comes at its usual time.
With `run` False (everything automatic is stopped) no command runs and nothing is returned.

Own state: `schedule-scripts.json` in the project's dev-kit state folder: {"<session>|<command>": {"ran": epoch of the last
run, "slot": slot of kept output, "out": the kept output, "failed": slot of the first failed run, "why": its reason}}."""
import os
import re
import shlex
import shutil
import subprocess
from collections import namedtuple
from pathlib import Path

import dev_kit_state
import report_clock
import scheduled_wakes

Script = namedtuple("Script", "session minutes command text")
EVERY = re.compile(r"^every\s+(\d+)\s*min$")
RUN = re.compile(r"^run\s+(\S.*)$")
MIN_MINUTES = 5
RUN_S = 20  # the watcher's round waits for the command
OUT_CHARS = 700  # the watcher sends one line of at most 1000 characters
FILE = "schedule-scripts.json"
CREATE_NO_WINDOW = 0x08000000


def parse_line(line):
    """The Script of a schedule line, None when it is no good script line."""
    match = re.match(r"^\s*-\s+(.*\S)\s*$", line)
    fields = [part.strip() for part in match.group(1).split("|", 3)] if match else []
    every = EVERY.match(fields[1]) if len(fields) == 4 else None
    command = RUN.match(fields[2]) if every else None
    if not command or not fields[0] or not fields[3] or int(every.group(1)) < MIN_MINUTES:
        return None
    return Script(fields[0], int(every.group(1)), command.group(1).strip(), fields[3])


def argv_of(command, project):
    """The command as a list, its program an existing file of the project (`.venv/Scripts/python`) or one on PATH."""
    words = shlex.split(command)
    found = shutil.which(str(Path(project) / words[0])) if re.search(r"[\\/]", words[0]) else None
    return [found or shutil.which(words[0]) or words[0], *words[1:]]


def run_command(command, project):
    """(output on one line, why it failed or '')."""
    try:
        done = subprocess.run(argv_of(command, project), cwd=str(project), stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=RUN_S, env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"),
                              creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    except subprocess.TimeoutExpired:
        return "", f"no end in {RUN_S} s"
    except (OSError, ValueError, IndexError) as exc:
        return "", type(exc).__name__
    if done.returncode:
        return "", f"exit {done.returncode}"
    lines = [line.strip() for line in done.stdout.decode("utf-8", errors="replace").splitlines() if line.strip()]
    return " / ".join(lines)[:OUT_CHARS], ""


def due(project, state, now, run=True):
    """Run what is due and return the watcher's lines (module doc)."""
    scripts = [found for found in map(parse_line, scheduled_wakes.section_lines(scheduled_wakes.read_profile(project))) if found]
    if not scripts or not run:
        return []
    path = Path(dev_kit_state.project_state_dir(project)) / FILE
    before, kept, out = report_clock.read(path), {}, []
    at, slot = scheduled_wakes.aware(now).timestamp(), scheduled_wakes.slot_key(scheduled_wakes.local(now))
    for script in scripts:
        key = f"{script.session}|{script.command}"
        entry = dict(before.get(key) or {})
        if entry.get("out") and (state.get(f"{script.session}|{entry.get('slot')}") or {}).get("woke"):
            entry.pop("out")
        if not entry.get("out") and not 0 <= at - float(entry.get("ran") or 0) < script.minutes * 60:
            entry["ran"] = at
            text, why = run_command(script.command, project)
            if why:
                entry.update(failed=entry.get("failed") or slot, why=why)
            else:
                entry.pop("failed", None)
                entry.pop("why", None)
                if text:
                    entry.update(slot=slot, out=text)
        kept[key] = entry
        if entry.get("out"):
            out.append(("wake", script.session, entry["slot"], f"{script.text} {entry['out']}"))
        if entry.get("failed"):
            out.append(("failed", script.session, entry["failed"], entry["why"]))
    if kept != before:
        report_clock.write(path, kept)
    return out
