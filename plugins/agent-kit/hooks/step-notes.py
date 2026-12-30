"""UserPromptSubmit hook: a session that wrote the user step notes while it worked is told, with the user's next
message, to stop (agent-kit's rules, "Reply style", the bullet on service text), and then gets a short reminder with every
later message of the user until its context is compacted: told once, sessions did it again within the hour. A session with
no notes gets nothing.

A step note is a short text (at most two lines and `NOTE_CAP` characters) with a tool call after it in the same turn, once the quotes, code
fences, grey lines and lines that open with a bold label (the launch line, the status line that names the whole task, news) are
taken out. Left out: a longer text (an answer followed by late work), a text right over a picture sent with `SendUserFile` (the rules' order), a text the host asked for (`silent_turn_reminder`), a
helper's texts. Only the last `TAIL` bytes of the transcript are read. Not for a session the user does not talk with (`scripts/session_kind.py`), nor for a prompt that is not the
user's. It cannot take back a note: the Claude apps show the text before any hook sees it.

Any error ends it with exit code 0 and no output."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agent_kit_values  # noqa: E402
import question_count  # noqa: E402
import session_kind  # noqa: E402

NOTE_CAP = 400
PICTURE = (".png", ".jpg", ".jpeg", ".gif", ".webp")
TAIL = 4_000_000
LABEL_RE = re.compile(r"^\s*(?:[-*] )?\*\*[^*]+:\*\*")
HINT = ("Step notes hook: while you worked on the user's previous message you wrote step notes in the chat, for example "
        "«{note}» (agent-kit's rules, \"Reply style\"). Write no text between tool calls: work of over about a minute "
        "opens with one line on the whole task, {status}, then nothing until the result; shorter work has no line. "
        "Only a text right over the picture it belongs to is fine. "
        "Do not mention this note; answer the user's message as usual.")
AGAIN = ("Step notes hook: you wrote step notes earlier in this talk. No text between tool calls, save a helper's launch line, a text "
         "right over its picture and "
         "one line on the whole task for work of over about a minute: {status}. Do not mention this note.")


def read_tail(path):
    with open(path, "rb") as handle:
        size = handle.seek(0, 2)
        handle.seek(max(0, size - TAIL))
        rows = handle.read().decode("utf-8", errors="replace").splitlines()
    for row in rows[1:] if size > TAIL else rows:
        try:
            entry = json.loads(row)
        except ValueError:
            continue
        if isinstance(entry, dict) and not entry.get("isSidechain"):
            yield entry


def parts(entry):
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [part for part in content or [] if isinstance(part, dict)]


def is_user_message(entry):
    """Whether the user wrote this row: a prompt, or a message sent while the session worked (a `queued_command`)."""
    if entry.get("type") == "attachment":
        queued = entry.get("attachment") or {}
        origin = queued.get("origin") or entry.get("origin") or {}
        return queued.get("type") == "queued_command" and origin.get("kind") == "human"
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("turnCompanion") or entry.get("ownNote") \
            or entry.get("isCompactSummary"):
        return False
    found = parts(entry)
    if any(part.get("type") == "tool_result" for part in found):
        return False
    text = " ".join(str(part.get("text") or "") for part in found).strip()
    return bool(found) and not text.startswith(session_kind.NOT_USER)


def free_text(text):
    """The part of a text that is no fixed line, on one line; '' when nothing is left or it is too long for a note."""
    rows = [row.strip() for row in question_count.visible_lines(text)
            if not question_count.is_grey(row) and not LABEL_RE.match(question_count.old_form(row))]
    found = " ".join(rows)
    return found if len(rows) <= 2 and len(found) <= NOTE_CAP else ""


def sends_picture(part):
    """Whether a tool call sends the user a picture: the text right before it is that picture's text, no step note."""
    files = (part.get("input") or {}).get("files") or []
    return str(part.get("name") or "").endswith("SendUserFile") and any(str(name).lower().endswith(PICTURE) for name in files)


def step_notes(entries):
    """(the step notes written since the user's previous message, the oldest first; whether the context holds older ones)."""
    notes, waiting, asked, answered = [], [], False, True
    previous, slipped, slipped_before = [], False, False
    for entry in entries:
        kind = entry.get("type")
        if entry.get("isCompactSummary"):
            slipped = slipped_before = False
        if is_user_message(entry):
            # the message that runs this hook may already stand last in the transcript: keep what came before it
            slipped_before, slipped = slipped, slipped or bool(notes)
            previous, notes, waiting, asked, answered = notes, [], [], False, False
        elif kind == "user" and not any(part.get("type") == "tool_result" for part in parts(entry)):
            waiting = []  # another turn starts: the text before it was a final reply
        elif kind == "attachment":
            asked = asked or (entry.get("attachment") or {}).get("type") == "silent_turn_reminder"
        elif kind == "assistant":
            answered = True
            for part in parts(entry):
                if part.get("type") == "text" and str(part.get("text") or "").strip():
                    text = "" if asked else free_text(part["text"])
                    waiting, asked = waiting + [text] if text else waiting, False
                elif part.get("type") == "tool_use":
                    notes, waiting = notes + (waiting[:-1] if sends_picture(part) else waiting), []
    return (notes, slipped) if answered else (previous, slipped_before)


def on_prompt(call):
    prompt = str(call.get("prompt") or "").strip()
    if prompt.startswith(session_kind.NOT_USER) or session_kind.asks_nobody(call):
        return None
    notes, slipped = step_notes(read_tail(call["transcript_path"]))
    if not notes and not slipped:
        return None
    status = (agent_kit_values.load(call.get("cwd")).get("templates") or {}).get("status") or "**Working:** <what> (~N min)"
    text = AGAIN.format(status=status)
    if notes:
        note = notes[-1] if len(notes[-1]) <= 80 else notes[-1][:80].rsplit(" ", 1)[0] + " ..."
        text = HINT.format(note=note, status=status)
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}


def main():
    try:
        out = on_prompt(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
        if out:
            sys.stdout.reconfigure(encoding="utf-8")
            json.dump(out, sys.stdout, ensure_ascii=False)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
