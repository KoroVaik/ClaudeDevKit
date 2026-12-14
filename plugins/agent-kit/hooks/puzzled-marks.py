"""UserPromptSubmit hook: a user message with puzzled or heated marks asks the session to check its last output for a
process mistake before it replies.

Marks are «!!!», «????» (three or four in a row and more), or a message that is only question marks. Marks inside pasted
text, helper reports and session letters (`<pasted_content>`, `<task-notification>`, `<cross-session-message>` blocks)
do not count. The note names the doc of the setting `process_mistakes_doc`
(scripts/agent_kit_settings.py) when it is set, else the plugin's own `docs/process-mistakes.md`. It never blocks: any error ends it with exit code 0 and no output."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import agent_kit_settings  # noqa: E402

# Blocks that are not the user's own words: pasted text, helper reports, letters from other sessions.
PASTED = re.compile(r"<(pasted_content|task-notification|cross-session-message)\b[^>]*>.*?(</\1>|$)", re.DOTALL)
MARKS = re.compile(r"!!!|\?\?\?\?")
ONLY_QUESTIONS = re.compile(r"^\s*\?+\s*$")
NEUTRAL = ("The user's marks may point to a process mistake in your last output: before responding, find what went "
           "wrong and fix it in this reply.")


def has_marks(prompt):
    text = PASTED.sub(" ", str(prompt or ""))
    return bool(MARKS.search(text) or ONLY_QUESTIONS.match(text))


PLUGIN_DOC = Path(__file__).resolve().parent.parent / "docs" / "process-mistakes.md"


def note(settings):
    doc = settings.get("process_mistakes_doc")
    path = agent_kit_settings.expand(doc) if doc else PLUGIN_DOC
    if not path.is_file() and not doc:
        return NEUTRAL
    return f"{NEUTRAL} Read {path.as_posix()} first."


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if not has_marks(call.get("prompt")):
            return
        text = note(agent_kit_settings.load(call.get("cwd")))
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}},
                  sys.stdout)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
