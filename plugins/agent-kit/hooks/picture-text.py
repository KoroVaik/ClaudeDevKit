"""PreToolUse hook for SendUserFile: refuses, once per turn, a single picture with no text over it, before it reaches the user
(agent-kit's rules, "Order with pictures"; docs/tech/hooks.md, "Text over a picture"). The session writes one line and sends again.

Passed: a text the user sees stands earlier in the turn (grey lines do not count), another picture went or goes in the same
turn (a set to compare needs no line), a caption that opens with a number (a set to choose from), a second try after the
refusal, a helper's send, a session the user does not talk with.

The transcript gets the message about 0.1-0.4 s after the hook starts, and calls sent side by side come one by one, so the
hook waits for its own call and then, only when it would refuse, up to `SIBLING_WAIT` s more for a second picture. Its own
call not found in `OWN_WAIT` s, or any error: the picture goes."""
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import question_count  # noqa: E402
import session_kind  # noqa: E402

_spec = importlib.util.spec_from_file_location("agent_kit_step_notes", HERE / "step-notes.py")
step_notes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(step_notes)

OWN_WAIT = 2.0
SIBLING_WAIT = 2.5  # calls of one message were written up to 1.4 s apart
STEP = 0.2
NUMBERED = re.compile(r"^\W*\d+\.\s")
MARK = "Picture text hook:"
REASON = (MARK + " this picture has no text over it, and the user wants a picture right under the text it belongs to. Not sent yet. "
          "Write one line of at most 90 characters that says what the answer is or what the picture is about (not a step note, not "
          "the caption again), and send the picture again right after it, in the same message. A longer line is lost; the rest goes "
          "in the last text and does not repeat the line. One of several pictures to compare: send it again as it is.")


def seen_by_user(text):
    return any(line.strip() and not question_count.is_grey(line) for line in question_count.visible_lines(text))


def look(entries, call_id):
    """None: the call is not in the transcript yet; True: it is a lone picture with no text over it; False: it may go."""
    passes, own, lone = False, None, None
    for entry in entries:
        kind, parts = entry.get("type"), step_notes.parts(entry)
        if kind == "user":
            if any(part.get("type") == "tool_result" for part in parts):
                passes = passes or any(part.get("is_error") and MARK in json.dumps(part.get("content")) for part in parts)
            elif not (entry.get("isMeta") or entry.get("isCompactSummary")) and own is None:
                passes = False  # a new turn
        elif kind == "assistant":
            message = (entry.get("message") or {}).get("id")
            for part in parts:
                if part.get("type") == "text" and own is None:
                    passes = passes or seen_by_user(str(part.get("text") or ""))
                elif part.get("type") == "tool_use":
                    if part.get("id") == call_id:
                        own, lone = message, not passes
                    elif step_notes.sends_picture(part):
                        if own is None:
                            passes = True
                        elif message == own:
                            lone = False
    return lone


def is_lone(path, call_id):
    start, found_at = time.monotonic(), None
    while True:
        lone, now = look(step_notes.read_tail(path), call_id), time.monotonic()
        if lone is False:
            return False
        if lone:
            found_at = found_at or now
            if now - found_at >= SIBLING_WAIT:
                return True
        elif now - start >= OWN_WAIT:
            return False
        time.sleep(STEP)


def refuses(call):
    tool_input = call.get("tool_input") or {}
    if call.get("agent_id") or not call.get("tool_use_id") \
            or not step_notes.sends_picture({"name": call.get("tool_name"), "input": tool_input}):
        return False
    pictures = [name for name in tool_input["files"] if str(name).lower().endswith(step_notes.PICTURE)]
    if len(pictures) != 1 or NUMBERED.match(str(tool_input.get("caption") or "")) or session_kind.asks_nobody(call):
        return False
    return is_lone(call["transcript_path"], call["tool_use_id"])


def main():
    try:
        if refuses(json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))):
            json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": REASON}}, sys.stdout)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
