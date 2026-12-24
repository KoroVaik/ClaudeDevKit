"""PostToolUse hook on Agent: after a background helper launch, says which line may end the turn, so the user never reads
about the same helper twice (agent-kit's rules, "Launch line").

The host refuses an empty turn after the launch («no visible output»), and the session then writes a status line about
the helper whose launch line already stands. A Stop check comes too late: the second line is on the screen by then, and
a send-back would add a third. So the note comes with the launch result, before that text is written. It never blocks,
so it cannot loop with the host's demand. A role's own line for a turn with no news (such as a project lead's dated
one) stays allowed. Nothing for a launch that returned its result at once, or for a launch made by a helper. Any error
ends it with exit code 0 and no output."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agent_kit_values  # noqa: E402

NOTE = ("Launch line hook: the user reads one line about this helper. If its launch line is not in this turn yet, write it "
        "now, with the time your rules' \"Waits\" sets. If it is, never write a status line (such as «{status}») about this helper; "
        "when the host asks for visible output and you have nothing new, your whole reply is «{no_change}», or the "
        "line your role's rules give for a turn with no news.")


def note(call):
    result = call.get("tool_response")
    if call.get("agent_id") or not isinstance(result, dict) or result.get("status") != "async_launched":
        return None
    templates = agent_kit_values.load(call.get("cwd")).get("templates") or {}
    return NOTE.format(status=templates.get("status") or "**Working:** ...",
                       no_change=templates.get("no_change") or "**No change:**")


def main():
    try:
        text = note(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
        if text:
            sys.stdout.reconfigure(encoding="utf-8")
            json.dump({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}, sys.stdout,
                      ensure_ascii=False)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
