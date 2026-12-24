"""PreToolUse hook for Bash, PowerShell, Edit, Write and SendUserFile: in a «Design:» session, the first front-end edit after an owner
message with no «Беру айтем» sent gets one reminder (`scripts/design_shots.py`, `start_missing`). It never blocks the
call; a sent item line is noted first, since the transcript gets it only when the whole message ends (`note_shot`); a helper's call, another session kind and any error give no output."""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import design_shots  # noqa: E402
import session_titles  # noqa: E402


KEEP_SHOTS = 5  # one message holds a few item shots at most
FRESH_SEC = 600  # a noted shot the transcript still lacks after this long was never written there
OLD_SEC = 2 * 24 * 3600


def shots_file(call):
    root = os.environ.get("DEV_KIT_STATE_DIR") or Path.home() / ".claude" / "dev-kit"
    return Path(root) / "design-shots" / f"{Path(str(call['session_id'])).name}.json"


def noted_shots(call):
    """[[call id, caption, epoch s]] of the last item shots of this session."""
    try:
        shots = json.loads(shots_file(call).read_text(encoding="utf-8"))
        return [shot for shot in shots if time.time() - shot[2] < FRESH_SEC]
    except (OSError, ValueError):
        return []


def note_shot(call):
    """Keeps an item line sent as a shot's caption. The host writes a message to the transcript when all of it ended, so
    an edit sent in the same message would not find the shot there."""
    caption = str((call.get("tool_input") or {}).get("caption") or "")
    if call.get("agent_id") or not design_shots.ITEM_RE.search(caption):
        return
    path = shots_file(call)
    shots = [*noted_shots(call), [call["tool_use_id"], caption, time.time()]][-KEEP_SHOTS:]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(shots, ensure_ascii=False), encoding="utf-8")
    for other in path.parent.glob("*.json"):
        if time.time() - other.stat().st_mtime > OLD_SEC:
            other.unlink(missing_ok=True)


def check(call):
    if call.get("tool_name") == "SendUserFile":
        return note_shot(call)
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
    if not session_titles.bare(title).startswith(session_titles.DESIGN_PREFIXES):
        return None
    return design_shots.start_missing(entries, call.get("tool_use_id"), noted_shots(call))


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
