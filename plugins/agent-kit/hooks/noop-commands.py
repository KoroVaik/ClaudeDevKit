"""PreToolUse hook for the Bash and PowerShell tools: refuses a command that does nothing, such as `:`, `true` or a
bare `echo`, which an agent runs only to make a turn non-empty.

An agent told to end a step with no text may run `:` or `true` over and over: every such call is a model turn spent
for nothing. The refusal says how to end a turn: no text and no tool call. A command made only of the no-op words below, joined by `;`, `&&`, `||` or new lines, is
refused; any other word in it lets it run. Any error lets the command run, so a hook bug never stops the shell.
"""
import json
import re
import sys

# One no-op piece: `:`, `true`, `exit 0`, `echo`/`Write-Output`/`Write-Host` with nothing or only empty quotes, `$null`.
NOOP = re.compile(r"""^(?::|true|exit(?:\s+0)?|\$null|(?:echo|echo\.exe|Write-Output|Write-Host)(?:\s+(?:''|""|-n))*)$""",
                  re.IGNORECASE)
SPLIT = re.compile(r"\s*(?:;|&&|\|\||\n)\s*")

REASON = ("A command that does nothing (`%s`) is refused: it only spends a turn. Do not run commands that do nothing; "
          "if you have nothing to report, finish your reply.")


def is_noop(command):
    """True when every piece of the command is a no-op and there is at least one piece."""
    pieces = [p.strip() for p in SPLIT.split(command) if p.strip()]
    return bool(pieces) and all(NOOP.match(p) for p in pieces)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        command = (call.get("tool_input") or {}).get("command")
        if not isinstance(command, str) or not is_noop(command):
            return
    except Exception:
        return
    json.dump({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": REASON % command.strip()[:40]}}, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
    sys.exit(0)
