"""UserPromptSubmit hook: an owner message with puzzled or heated marks points the session to the process-mistakes rule.

The owner's global rules: before responding to «?», «????» or «!!!» about the agent's output, read
`~/.claude/docs/process-mistakes.md`. Marks are «!!!», «????» (three or four in a row and more), or a message that is
only question marks. Marks inside pasted text (`<pasted_content>` blocks) do not count. It never blocks: any error
ends it with exit code 0 and no output."""
import json
import re
import sys
from pathlib import Path

PASTED = re.compile(r"<pasted_content\b[^>]*>.*?(</pasted_content>|$)", re.DOTALL)
MARKS = re.compile(r"!!!|\?\?\?\?")
ONLY_QUESTIONS = re.compile(r"^\s*\?+\s*$")


def has_marks(prompt):
    text = PASTED.sub(" ", str(prompt or ""))
    return bool(MARKS.search(text) or ONLY_QUESTIONS.match(text))


def note():
    path = (Path.home() / ".claude" / "docs" / "process-mistakes.md").as_posix()
    return f"Before responding, read {path}"


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if not has_marks(call.get("prompt")):
            return
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note()}},
                  sys.stdout)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
