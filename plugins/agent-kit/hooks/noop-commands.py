"""PreToolUse hook for the Bash and PowerShell tools: refuses a command that does nothing, such as `:`, `true` or a
bare `echo`, which an agent runs only to make a turn non-empty, and one that only waits in the foreground.

An agent told to end a step with no text may run `:` or `true` over and over: every such call is a model turn spent
for nothing. The refusal says how to end a turn: no text and no tool call. A command made only of the no-op words below, joined by `;`, `&&`, `||` or new lines, is
refused; any other word in it lets it run.

A foreground command made only of a short wait (`sleep 20`, `Start-Sleep 5`), alone or with a fixed text printed
(`sleep 15; echo ok`), or of an echo that says it waits (`echo waiting`), is refused too: sessions waited for
background work with a row of such calls, each a model turn, under the 60 s limit of long-commands.py. A wait in the
same command as the check it waits for passes, and so does one with run_in_background. Any error lets the command run, so a hook bug never stops the shell.
"""
import json
import re
import sys

# One no-op piece: `:`, `true`, `exit 0`, `echo`/`Write-Output`/`Write-Host` with nothing or only empty quotes, `$null`.
NOOP = re.compile(r"""^(?::|true|exit(?:\s+0)?|\$null|(?:echo|echo\.exe|Write-Output|Write-Host)(?:\s+(?:''|""|-n))*)$""",
                  re.IGNORECASE)
# A wait, and an echo of a fixed text (no variable, substitution or redirect).
WAIT = re.compile(r"^(?:sleep(?:\s+\d*\.?\d+[smhd]?)+|Start-Sleep(?:\s+-\w+)?\s+\d*\.?\d+)$", re.IGNORECASE)
ECHO = re.compile(r"""^(?:echo|Write-Output|Write-Host)(?:\s+(?:'[^']*'|"[^"$`]*"|[^\s'"$`<>|&()]+))+$""", re.IGNORECASE)
WAITING = re.compile(r"""^\S+\s+['"]?(?:still\s+)?(?:wait|waiting|чекаю|очікую)(?!\w)""", re.IGNORECASE)
SPLIT = re.compile(r"\s*(?:;|&&|\|\||\n)\s*")

REASON = ("A command that does nothing (`%s`) is refused: it only spends a turn. Do not run commands that do nothing; "
          "if you have nothing to report, finish your reply.")
WAIT_REASON = ("A command that only waits (`%s`) is refused: each one spends a turn. For background work or a helper end the "
               "turn, its notification wakes you; for a condition use Monitor with an until-loop; a short pause goes in "
               "the same command as the check after it; a timer runs with run_in_background: true.")


def pieces_of(command):
    return [p.strip() for p in SPLIT.split(command) if p.strip()]


def is_noop(command):
    """True when every piece of the command is a no-op and there is at least one piece."""
    pieces = pieces_of(command)
    return bool(pieces) and all(NOOP.match(p) for p in pieces)


def is_bare_wait(command):
    """True when the command only waits or says that it waits: nothing in it checks or changes anything."""
    pieces = pieces_of(command)
    return (all(NOOP.match(p) or WAIT.match(p) or ECHO.match(p) for p in pieces)
            and any(WAIT.match(p) or (ECHO.match(p) and WAITING.match(p)) for p in pieces))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        tool_input = call.get("tool_input") or {}
        command = tool_input.get("command")
        if not isinstance(command, str):
            return
        if is_noop(command):
            reason = REASON
        elif tool_input.get("run_in_background") is not True and is_bare_wait(command):
            reason = WAIT_REASON
        else:
            return
    except Exception:
        return
    json.dump({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason % command.strip()[:40]}}, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
    sys.exit(0)
