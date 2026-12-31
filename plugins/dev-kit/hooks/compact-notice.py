"""Stop and UserPromptSubmit hook: from the moment a session decides to compact until it happens, every reply ends with the
notice of it (`scripts/compact_talk.py`; docs/features/catch-wasted-work.md, "A compact in a talk").

UserPromptSubmit tells the session the line before it answers. Stop sends back a reply whose last line is not the notice:
at most MAX_BACK times in a row, never for an empty reply. Any error ends it with exit code 0 and no output."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

MAX_BACK = 2
TAIL_BYTES = 60_000
MARK = "Compact notice hook:"
BACK = (MARK + " this chat is about to be cleared by the custom compact, and your reply does not end with the notice as it must be now. The owner "
        "already saw the reply: do not repeat it. Send only this line (and what another hook asks for now, above it): {line}")
END_NOTE = ("A reply that asks only whether the talk ends, or says it is closed or handed in, goes without the line: no compact comes then (but one the owner asked for), "
            "and no handoff is saved for it.")
SOON_NOTE = ("The custom compact of this chat comes by itself once this message is answered and read. Answer it here as usual{keep}. Work of more than about "
             "a minute is not started here: say in one line that you do it right after the compact. The very last line of the reply, "
             "below the count line and grey lines: {line}. " + END_NOTE)
KEPT = "; the new chat gets the message and your reply word for word, so do not write the handoff again"
OTHER_KEPT = (", then add what it says, what you did and what is left to do to the saved handoff file: the Watcher brings only the "
              "owner's own messages into the new chat")
# The start of a prompt that the owner did not type: a letter of a session or the Watcher, the end of running work, the app's note.
NOT_HIS = ("<cross-session-message", "Another Claude session sent a message", "[EVT-", "[SELF-PUSH]", "Scheduled wake ",
           "<task-notification", "<system-reminder", "<agent-message", "[SYSTEM NOTIFICATION")
LATER_NOTE = ("Until the custom compact asked for by the `FILL self:` line happens, the very last line of every reply, below the count "
              "line and grey lines, is: {line} (after `handoff save --go`: {soon}). " + END_NOTE)


def named(lines):
    return f"{lines[0]} (in an English chat: {lines[1]})"


def kept(prompt):
    """What brings this message into the new chat: the Watcher's carry-over for the owner's, the handoff file for the rest."""
    return OTHER_KEPT if prompt.lstrip().startswith(NOT_HIS) else KEPT


def sent_back(transcript):
    """How many times in a row this hook has just sent the reply back."""
    try:
        with open(transcript, "rb") as handle:
            handle.seek(0, 2)
            handle.seek(max(0, handle.tell() - TAIL_BYTES))
            rows = handle.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return 0
    count = 0
    for row in rows:
        try:
            entry = json.loads(row)
        except ValueError:
            continue
        if entry.get("type") != "user":
            continue
        text = json.dumps(entry.get("message"), ensure_ascii=False)
        if '"tool_result"' in text:
            continue
        if MARK in text:
            count += 1
        elif "Stop hook feedback" not in text and not entry.get("isMeta"):
            count = 0
    return count


def handle(call):
    """The hook's output (a dict) or None."""
    import compact_pause
    import compact_talk
    session, transcript = str(call.get("session_id") or ""), str(call.get("transcript_path") or "")
    if call.get("hook_event_name") == "UserPromptSubmit":
        prompt = str(call.get("prompt") or "")
        if compact_pause.is_load(prompt):
            return None
        lines = compact_talk.due(session, transcript)
        if not lines and compact_talk.FILL.decode() in prompt and compact_talk.FILL_GO.decode() in prompt and "Watcher:" in prompt:
            lines = compact_talk.LATER  # the line itself: not in the transcript yet
        if not lines:
            return None
        size = compact_talk.size(transcript)
        line, soon = named(compact_talk.sized(lines, size)), named(compact_talk.sized(compact_talk.SOON, size))
        note = SOON_NOTE.format(line=line, keep=kept(prompt)) if lines is compact_talk.SOON else LATER_NOTE.format(line=line, soon=soon)
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}}
    text = call.get("last_assistant_message")
    if not isinstance(text, str) or not text.strip() or text.strip() == "No response requested.":
        return None
    if compact_talk.text_end(text) in ("asked", "closed"):
        return None  # the end of the talk: the compact is dropped
    lines = compact_talk.due(session, transcript)
    if not lines:
        return None
    size = compact_talk.size(transcript)
    if compact_talk.is_notice(compact_talk.last_line(text), lines, size) or sent_back(transcript) >= MAX_BACK:
        return None
    return {"decision": "block", "reason": BACK.format(line=named(compact_talk.sized(lines, size)))}


def main():
    try:
        out = handle(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except Exception:
        return
    if out:
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump(out, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
    sys.exit(0)
