"""PreToolUse hook (Bash, PowerShell): a raw `claude --bg` that starts a new session asks `scripts/pc_memory.py` first.

The Leads start sessions with `pc-memory session`, which queues a start that does not fit; this is the net for a command
typed the old way (docs/features/share-pc-memory-between-projects.md). In the super saving mode none starts this way. Enough memory: the command runs and its size is
reserved, so several starts at once do not all pass. Too little: it is refused with the command to use. `--resume` and
`--continue` carry a session's own memory over and are never held. Any error lets the command run (exit 0, no output)."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pc_memory.py"
WAIT, SUPER = 75, 76
START = re.compile(r"(?:^|[;&|({\n])\s*(?:&\s*)?(?:\S*[\\/])?claude(?:\.exe|\.cmd|\.ps1)?[\"']?\s(?P<flags>[^;|\n]*)", re.IGNORECASE)
NAME = re.compile(r"--name[=\s]+(\"[^\"]*\"|'[^']*'|\S+)")
QUOTED = re.compile(r"@'.*?'@|@\".*?\"@|<<-?\s*(['\"]?)(\w+)\1.*?\n\2\b", re.DOTALL)
FIX = ("Too little memory is free on the PC for one more session. Do not retry this command: start it with `pc-memory session "
       "--name \"<name>\" --cwd <folder> --model <model> --effort <level> --prompt-file <file>` (Bash tool; more: "
       "`pc-memory session --help`). It waits in the queue and starts by itself.")


def start_of(command):
    """The name (or '') of a new background session the command starts, None when it starts none."""
    for found in START.finditer(QUOTED.sub("''", command)):
        flags = re.split(r"\s--\s", found.group("flags") + " ")[0] + " "
        if re.search(r"(?:^|\s)--bg\s", flags) and not re.search(r"(?:^|\s)(?:--resume|--continue|-r|-c)[\s=]", flags):
            name = NAME.search(flags)
            return name.group(1).strip("\"'") if name else ""
    return None


def main():
    call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    command = (call.get("tool_input") or {}).get("command")
    if not isinstance(command, str) or "--bg" not in command:
        return
    name = start_of(command)
    if name is None:
        return
    done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), "raw", "--name=" + name], capture_output=True, timeout=15,
                          creationflags=0x08000000 if os.name == "nt" else 0)
    if done.returncode in (WAIT, SUPER):  # SUPER: the super saving mode, `pc_memory.py` says what to do
        why = FIX if done.returncode == WAIT else done.stdout.decode("utf-8", "replace").strip()
        json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                          "permissionDecisionReason": why}}, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # a broken hook blocks no command
        pass
    sys.exit(0)
