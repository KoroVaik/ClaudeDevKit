"""Ask the store of records (dev-kit's `dev-kit-records` command) from spend-kit as a process: spend-kit never imports
dev-kit's code and never needs it; a caller that gets None reads the transcripts itself.

    command() -> list | None            the argv that runs `dev-kit-records` (add the subcommand), None when not found
    reads(projects) -> bool             whether the store may be asked about this projects folder: the one it imports
                                        from, and not in a throwaway run (`record_events.live_path`)
    rows(sql, timeout) -> list | None   the rows of one SELECT as dicts, after the store imported what is new; None when
                                        the command is not found, fails or runs over `timeout` seconds. After a timeout
                                        the process does not ask again

Where the command is looked for: env DEV_KIT_RECORDS_BIN (a path to `bin/dev-kit-records` or `scripts/records/records.py`;
set to anything else it means none), the `dev-kit-records` file on PATH (the enabled plugin's `bin` folder), then the
folder of the dev-kit plugin next to this one (the repository layout `plugins/dev-kit`, or the newest version folder in the
plugin cache `<marketplace>/dev-kit/<version>`)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import record_events

BIN_ENV = "DEV_KIT_RECORDS_BIN"
CLAUDE_ENV = "RECORDS_CLAUDE_DIR"  # the .claude folder the store imports from, when it is not the home one
TIMEOUT_S = 30  # the callers of `spend-kit stats` wait 120 s: enough is left to read the transcripts after a timeout
ALL_ROWS = "10000000"
CREATE_NO_WINDOW = 0x08000000
SCRIPT = Path("scripts") / "records" / "records.py"
_timed_out = []


def sibling_script():
    """`scripts/records/records.py` of the dev-kit plugin folder next to this plugin, or None."""
    plugin = Path(__file__).resolve().parents[1]
    direct = plugin.parent / "dev-kit" / SCRIPT
    if direct.is_file():
        return direct
    cached = plugin.parent.parent / "dev-kit"  # cache layout: <marketplace>/<plugin>/<version>
    versions = [p / SCRIPT for p in cached.iterdir()] if cached.is_dir() else []
    versions = [p for p in versions if p.is_file()]
    return max(versions, key=lambda p: p.stat().st_mtime, default=None)


def command():
    """The argv that runs `dev-kit-records` (see the module doc), or None."""
    found = os.environ.get(BIN_ENV)
    if found is None:
        for folder in os.environ.get("PATH", "").split(os.pathsep):
            if folder and (Path(folder) / "dev-kit-records").is_file():
                found = str(Path(folder) / "dev-kit-records")
                break
    if found is None:
        found = sibling_script()
    return [sys.executable, "-I", "-X", "utf8", str(found)] if found and Path(found).is_file() else None


def reads(projects):
    """Whether the store may be asked about the transcripts under `projects` (see the module doc)."""
    if record_events.live_path() is None:
        return False
    folder = os.environ.get(CLAUDE_ENV)
    own = (Path(folder) if folder else Path.home() / ".claude") / "projects"
    return os.path.normcase(os.path.abspath(own)) == os.path.normcase(os.path.abspath(projects))


def rows(sql, timeout=TIMEOUT_S):
    """The rows of one SELECT over the store, or None (see the module doc)."""
    argv = None if _timed_out else command()
    if not argv:
        return None
    try:
        done = subprocess.run([*argv, "sql", sql, "--json", "--limit", ALL_ROWS], capture_output=True, timeout=timeout,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                              creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
        found = json.loads(done.stdout) if done.returncode == 0 else None
    except subprocess.TimeoutExpired:
        _timed_out.append(True)
        return None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return found if isinstance(found, list) else None
