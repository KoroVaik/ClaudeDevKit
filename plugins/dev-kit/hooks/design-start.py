"""PreToolUse hook for Bash, PowerShell, Edit and Write: in a «Design:» session, the first front-end edit after an owner
message with no «Беру айтем» sent gets one reminder (`scripts/design_shots.py`, `start_missing`). It never blocks the
call; a helper's call, another session kind and any error give no output."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import design_shots  # noqa: E402
import session_titles  # noqa: E402


def check(call):
    if call.get("agent_id") or not design_shots.is_front_edit(call.get("tool_name"), call.get("tool_input")):
        return None  # before the transcript is read: most calls end here
    entries, title = [], ""
    with open(call["transcript_path"], encoding="utf-8") as handle:
        for line in handle:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            title = str(entry.get("customTitle") or entry.get("agentName") or title) if entry.get("type") in (
                "custom-title", "agent-name") else title
            entries.append(entry)
    if not title.startswith(session_titles.DESIGN_PREFIXES):
        return None
    return design_shots.start_missing(entries, call.get("tool_use_id"))


def main():
    try:
        reminder = check(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except Exception:
        return
    if reminder:
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": reminder}}, sys.stdout,
                  ensure_ascii=False)


if __name__ == "__main__":
    main()
