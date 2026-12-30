"""The script lines of a project's `## schedule` section (docs/features/scheduled-wakes.md, "A script decides whether to
wake"): a project command runs every N minutes with no model call, and the named session is woken only when it printed something.

A line: `- <session name> | every <N> min | run <command> | <wake text>` (N from 5). The command holds no `|`; it runs with
no shell in the project's main folder, its program looked up there first, at most RUN_S seconds.

`due(project, state, now, run)` runs what is due and returns the lines for the watcher:
- ("wake", session, slot, "<wake text> <output>"): the command printed something. The output is kept, and the command not
  run again, until the caller's state (see scheduled_wakes) says the slot was woken: a command may mark what it printed as
  told, so a wake that waits for a busy session must not lose it. A long output comes in several wakes. The slot is the
  local minute of the run and a mark of the line.
- ("failed", session, slot, reason): the last runs failed (an exit code other than 0, a time-out, no such program); the slot is
  the first failed run of the row, so the caller tells it once. The next run comes at its usual time.
With `run` False (everything automatic is stopped) no command runs and nothing is returned.

Own state: `schedule-scripts.json` in the project's dev-kit state folder: {"<session>|<command>": {"ran": epoch of the last
run, "slot": slot of kept output, "out": the kept output, "resent": its wake went a second time, "failed": slot of the first failed run, "why": its reason}}."""
import hashlib
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from collections import namedtuple
from datetime import timedelta
from pathlib import Path

import dev_kit_state
import report_clock
import scheduled_wakes
import session_titles

Script = namedtuple("Script", "session minutes command text")
EVERY = re.compile(r"^every\s+(\d+)\s*min$")
RUN = re.compile(r"^run\s+(\S.*)$")
MIN_MINUTES = 5
RUN_S = 20  # the watcher's round waits for the command
LINE_CHARS = 900  # wake text and output of one wake: the watcher sends one line of at most 1000 characters
RESEND_S = 120  # a wake with no trace in the session this long after it was sent is sent once more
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
    """(output on one line, why it failed or ''). The output goes to a file, not a pipe: a grandchild that holds a pipe
    open would keep the watcher waiting past the time limit."""
    with tempfile.TemporaryFile() as out:
        try:
            child = subprocess.Popen(argv_of(command, project), cwd=str(project), stdin=subprocess.DEVNULL, stdout=out,
                                     stderr=subprocess.DEVNULL, env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"),
                                     creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
        except (OSError, ValueError, IndexError) as exc:
            return "", type(exc).__name__
        try:
            code = child.wait(RUN_S)
        except subprocess.TimeoutExpired:
            if os.name == "nt":  # its children too
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(child.pid)], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            child.kill()
            return "", f"no end in {RUN_S} s"
        if code:
            return "", f"exit {code}"
        out.seek(0)
        lines = [line.strip() for line in out.read().decode("utf-8", errors="replace").splitlines() if line.strip()]
    return " / ".join(lines), ""


def scripts_of(project):
    return [found for found in map(parse_line, scheduled_wakes.section_lines(scheduled_wakes.read_profile(project))) if found]


def slot_of(script, now):
    """The slot of a run now: `YYYY-MM-DDTHH:MM#<4 hex of the line>`, so two lines of one minute never share a record."""
    mark = hashlib.sha256(f"{script.session}|{script.command}".encode()).hexdigest()[:4]
    return f"{scheduled_wakes.slot_key(scheduled_wakes.local(now))}#{mark}"


def after_wake(entry, script, woke, now, taken):
    """The wake of the kept output was sent at `woke`: whether nothing is to be sent now. Its part of the output is dropped once
    the session shows the wake, and what did not fit gets a slot of its own. With no trace of it RESEND_S later it is sent
    once more (`resent` holds the time of the first try, so a busy session still gets the second)."""
    if entry.get("resent") == woke:
        return False
    if not entry.get("resent") and not taken(script.session, entry["slot"]):
        if scheduled_wakes.aware(now) - scheduled_wakes.aware(scheduled_wakes.parse_time(woke)) < timedelta(seconds=RESEND_S):
            return True
        entry["resent"] = woke
        return False
    entry.pop("resent", None)
    entry["out"] = entry["out"][room(script):]
    entry["slot"] = slot_of(script, now)
    if not entry["out"]:
        entry.pop("out")
    return False


def room(script):
    return max(200, LINE_CHARS - len(script.text))


def due(project, state, now, run=True, taken=lambda session, slot: True):
    """Run what is due and return the watcher's lines (module doc). `taken(session, slot)`: the wake of that slot shows in
    the session's transcript (True too when that cannot be told)."""
    scripts = scripts_of(project)
    if not scripts or not run:
        return []
    path = Path(dev_kit_state.project_state_dir(project)) / FILE
    kept, out, at = report_clock.read(path), [], scheduled_wakes.aware(now).timestamp()
    keys = {f"{script.session}|{script.command}" for script in scripts}
    kept = {key: entry for key, entry in kept.items() if key in keys}
    for script in scripts:
        key = f"{script.session}|{script.command}"
        entry = dict(kept.get(key) or {})
        before = dict(entry)
        woke = (state.get(f"{script.session}|{entry.get('slot')}") or {}).get("woke") if entry.get("out") else None
        waits = bool(woke) and after_wake(entry, script, woke, now, taken)
        if not entry.get("out") and not 0 <= at - float(entry.get("ran") or 0) < script.minutes * 60:
            entry["ran"] = at
            text, why = run_command(script.command, project)
            if why:
                entry.update(failed=entry.get("failed") or slot_of(script, now), why=why)
            else:
                entry.pop("failed", None)
                entry.pop("why", None)
                if text:
                    entry.update(slot=slot_of(script, now), out=text)
        if entry != before:  # at once: a command that marks its lines as told prints them only here
            kept[key] = entry
            report_clock.write(path, kept)
        if entry.get("out") and not waits:
            out.append(("wake", script.session, entry["slot"], f"{script.text} {entry['out'][:room(script)]}"))
        if entry.get("failed"):
            out.append(("failed", script.session, entry["failed"], entry["why"]))
    return out


def movable(project, daily):
    """[(session, "yes" | "no")] for the watcher's idle move of the sessions only script lines name (no lead: it moves by
    itself); "no" while a wake waits for the session. `daily`: the sessions with a line of a time."""
    kept, ok = report_clock.read(Path(dev_kit_state.project_state_dir(project)) / FILE), {}
    for script in scripts_of(project):
        if script.session not in daily and not session_titles.bare(script.session).startswith(session_titles.LEAD_PREFIXES):
            waits = bool((kept.get(f"{script.session}|{script.command}") or {}).get("out"))
            ok[script.session] = ok.get(script.session, True) and not waits
    return [(session, "yes" if fine else "no") for session, fine in ok.items()]
