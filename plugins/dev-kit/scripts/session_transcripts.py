"""Reading a session transcript (a .jsonl file of Claude Code): pure readers, no registry, no session list, no state.
`sessions.py` imports every name here, so its callers keep using `sessions.<name>`; a test that changes CHUNK patches it here."""
import json
import re

USAGE_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
CHUNK = 256 * 1024  # bytes read at once from the end of a transcript


def last_usage(path):
    """(tokens, model) of the last assistant message with non-zero usage, reading the file from the end; None if
    none. Messages whose usage sums to 0 (synthetic or interrupted) and side-chain messages (a subagent's, with its
    own small context) are skipped."""
    size = path.stat().st_size
    window = CHUNK
    with open(path, "rb") as handle:
        while True:
            start = max(0, size - window)
            handle.seek(start)
            lines = handle.read(size - start).split(b"\n")
            if start > 0:
                lines = lines[1:]  # the first line may be cut; the next, larger read covers it whole
            for line in reversed(lines):
                if b'"usage"' not in line:
                    continue
                try:
                    entry = json.loads(line.decode("utf-8"))
                except ValueError:  # includes UnicodeDecodeError
                    continue
                if not isinstance(entry, dict) or entry.get("isSidechain"):
                    continue
                message = entry.get("message") or {}
                usage = message.get("usage")
                if message.get("role", "assistant") == "assistant" and isinstance(usage, dict):
                    tokens = sum(int(usage.get(field) or 0) for field in USAGE_FIELDS)
                    if tokens > 0:
                        return tokens, message.get("model") or ""
            if start == 0:
                return None
            window *= 4


def message_text(entry):
    """The task text of a transcript entry written by the owner or sent by a peer session, else None."""
    if entry.get("type") != "user":
        return None
    origin = entry.get("origin") or {}
    if origin.get("kind") == "peer":
        return str(origin.get("body") or "").strip() or None
    if entry.get("isMeta") or origin.get("kind") not in (None, "human"):
        return None
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content
                            if isinstance(part, dict) and part.get("type") == "text")
    if not isinstance(content, str):
        return None
    content = content.strip()
    if content.startswith("<"):  # a slash command keeps its arguments; caveats and reminders carry no task
        args = re.search(r"<command-args>(.*?)</command-args>", content, re.S)
        content = args.group(1).strip() if args else ""
    return content or None


def assistant_text(entry):
    """The text parts of an assistant transcript entry joined, else ''."""
    message = entry.get("message") or {}
    if entry.get("isSidechain") or message.get("model") == "<synthetic>":
        return ""
    content = message.get("content")
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content
                            if isinstance(part, dict) and part.get("type") == "text")
    return content.strip() if isinstance(content, str) else ""


def last_reply(path):
    """(text, pending): the last assistant text message of a transcript, read from the end of the file, and whether
    an owner or peer message came after it (the session was asked again and has not answered yet). ('', pending)
    when the transcript has no assistant text."""
    size = path.stat().st_size
    window = CHUNK
    with open(path, "rb") as handle:
        while True:
            start = max(0, size - window)
            handle.seek(start)
            lines = handle.read(size - start).split(b"\n")
            if start > 0:
                lines = lines[1:]  # the first line may be cut; the next, larger read covers it whole
            pending = False
            for line in reversed(lines):
                if b'"assistant"' not in line and b'"user"' not in line:
                    continue
                try:
                    entry = json.loads(line.decode("utf-8"))
                except ValueError:  # includes UnicodeDecodeError
                    continue
                if not isinstance(entry, dict):
                    continue
                if entry.get("type") == "assistant":
                    text = assistant_text(entry)
                    if text:
                        return text, pending
                elif entry.get("type") == "user" and message_text(entry):
                    pending = True
            if start == 0:
                return "", pending
            window *= 4


def tail_entries(path, attachments=False):
    """The parsed assistant and user entries of a transcript, last first, read from the end of the file in growing
    windows (a window's first line may be cut; the next, larger read covers it whole). `attachments=True` also keeps
    `attachment` entries (an owner message typed mid-turn is written only as one; the mailbox talk check needs it);
    the other readers never see them."""
    kept = ("assistant", "user", "attachment") if attachments else ("assistant", "user")
    size = path.stat().st_size
    window, seen = CHUNK, 0
    with open(path, "rb") as handle:
        while True:
            start = max(0, size - window)
            handle.seek(start)
            lines = handle.read(size - start).split(b"\n")
            if start > 0:
                lines = lines[1:]
            entries = []
            for line in reversed(lines):
                if b'"assistant"' not in line and b'"user"' not in line and not (attachments and b'"attachment"' in line):
                    continue
                try:
                    entry = json.loads(line.decode("utf-8"))
                except ValueError:  # includes UnicodeDecodeError
                    continue
                if isinstance(entry, dict) and entry.get("type") in kept:
                    entries.append(entry)
            yield from entries[seen:]
            seen = len(entries)
            if start == 0:
                return
            window *= 4


def is_limit_notice(entry):
    """Whether a transcript entry is Claude Code's notice that the account hit its usage limit (5-hour or weekly):
    a synthetic assistant message with `apiError` usage_limit_reached (older: `error` rate_limit)."""
    return entry.get("type") == "assistant" and (entry.get("apiError") == "usage_limit_reached"
                                                 or (entry.get("isApiErrorMessage") and entry.get("error") == "rate_limit"))


def is_task_notification(entry):
    """Whether a transcript entry is a helper's (subagent's) report delivered to the session: a user entry with
    `origin.kind` task-notification. Helpers cut by the same usage limit report after the notice, with no reply."""
    origin = entry.get("origin")
    return entry.get("type") == "user" and isinstance(origin, dict) and origin.get("kind") == "task-notification"


def last_timestamp(path):
    """The `timestamp` of the last transcript entry that has one (any entry type), read from the end of the file;
    None when there is none or the file cannot be read."""
    try:
        size = path.stat().st_size
        window = CHUNK
        with open(path, "rb") as handle:
            while True:
                start = max(0, size - window)
                handle.seek(start)
                lines = handle.read(size - start).split(b"\n")
                if start > 0:
                    lines = lines[1:]
                for line in reversed(lines):
                    if b'"timestamp"' not in line:
                        continue
                    try:
                        entry = json.loads(line.decode("utf-8"))
                    except ValueError:
                        continue
                    if isinstance(entry, dict) and isinstance(entry.get("timestamp"), str):
                        return entry["timestamp"]
                if start == 0:
                    return None
                window *= 4
    except OSError:
        return None


def last_reply_timestamp(path):
    """The `timestamp` of the last assistant text message of a transcript (see last_reply), else None."""
    try:
        for entry in tail_entries(path):
            if entry.get("type") == "assistant" and assistant_text(entry):
                stamp = entry.get("timestamp")
                return stamp if isinstance(stamp, str) else None
    except OSError:
        return None
    return None


def complete_end(path):
    """The byte offset after the last complete line of a file (the whole size when its tail has no line end)."""
    size = path.stat().st_size
    start = max(0, size - CHUNK)
    with open(path, "rb") as handle:
        handle.seek(start)
        found = handle.read(size - start).rfind(b"\n")
    return start + found + 1 if found >= 0 else (0 if start == 0 else size)


def turn_kind(entry):
    """How a transcript entry starts a turn: owner (a user entry with text, no `origin` or a human one), peer
    (`origin.kind` peer), notify (any other user entry with text: a task notification, a meta note); else None (an
    assistant entry, a tool result, a side chain)."""
    if entry.get("type") != "user" or entry.get("isSidechain"):
        return None
    origin = entry.get("origin") if isinstance(entry.get("origin"), dict) else {}
    if origin.get("kind") == "peer":
        return "peer"
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content
                            if isinstance(part, dict) and part.get("type") == "text")
    text = content.strip() if isinstance(content, str) else ""
    if not text:
        return None
    if entry.get("isMeta") or origin.get("kind") not in (None, "human") or text.startswith("<task-notification"):
        return "notify"
    return "owner"


def read_new_lines(path, offset):
    """The complete lines appended after `offset`, and the offset after the last complete line."""
    try:
        with open(path, "rb") as handle:
            handle.seek(offset)
            data = handle.read()
    except OSError:
        return [], offset
    end = data.rfind(b"\n")
    if end < 0:
        return [], offset
    return data[:end + 1].splitlines(), offset + end + 1
