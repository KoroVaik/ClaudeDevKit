"""Reading a session transcript (a .jsonl file of Claude Code): pure readers, no registry, no session list, no state.
`sessions.py` imports every name here, so its callers keep using `sessions.<name>`; a test that changes CHUNK patches it here."""
import json
import re
from datetime import datetime

USAGE_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
MOVED_RE = re.compile(r"continue-work-in-another-context\b.*?\bload\b|/dev-kit:project-lead</command-name>.*?handoff:|/dev-kit:project-lead handoff:", re.S)
CHUNK = 256 * 1024  # bytes read at once from the end of a transcript


def reload_size(path, calls):
    """The context at answer number `calls` of a chat that a move began (its first message loads a handoff), else None: no
    move, fewer answers yet, or the start cannot be read. Side chains are skipped, a message of several rows counts once."""
    seen, moved = set(), False
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for raw in handle:
                if '"user"' not in raw and '"usage"' not in raw:
                    continue
                try:
                    entry = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(entry, dict) or entry.get("isSidechain"):
                    continue
                message = entry.get("message")
                if not isinstance(message, dict):
                    continue
                if entry.get("type") == "user" and not seen:
                    moved = moved or bool(MOVED_RE.search(json.dumps(message.get("content"), ensure_ascii=False)))
                usage = message.get("usage")
                if entry.get("type") != "assistant" or not isinstance(usage, dict):
                    continue
                if not moved:
                    return None
                tokens = sum(int(usage.get(field) or 0) for field in USAGE_FIELDS)
                if tokens > 0:
                    seen.add(message.get("id") or entry.get("uuid") or len(seen))
                    if len(seen) == calls:
                        return tokens
    except (OSError, TypeError, ValueError):
        return None
    return None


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


def is_error_notice(entry):
    """Whether a transcript entry is Claude Code's notice that the turn stopped on an error other than the usage limit
    (an API error, a compact that keeps refilling): a synthetic assistant message with `isApiErrorMessage` true."""
    return entry.get("type") == "assistant" and entry.get("isApiErrorMessage") is True and not is_limit_notice(entry)


def is_task_notification(entry):
    """Whether a transcript entry is a helper's (subagent's) report delivered to the session: a user entry with
    `origin.kind` task-notification. Helpers cut by the same usage limit report after the notice, with no reply."""
    origin = entry.get("origin")
    return entry.get("type") == "user" and isinstance(origin, dict) and origin.get("kind") == "task-notification"


def counts_as_end(entry):
    """Whether an assistant or user entry tells how a transcript ends: not a side chain, a meta note or a helper's
    report (task notification), which arrive after a stop and get no reply."""
    return not (entry.get("isSidechain") or entry.get("isMeta") or is_task_notification(entry))


def last_counted(path):
    """The last entry of a transcript that `counts_as_end`; None when there is none or the file cannot be read."""
    try:
        return next((entry for entry in tail_entries(path) if counts_as_end(entry)), None)
    except OSError:
        return None


LOST_TASKS = "didn't finish before the previous session ended"  # Claude Code's notice at a resume about background work that died
WAITS_FOR_OWNER = ("\\bullet}", "Lead зіллє", "Lead merges")  # a last text after which no turn of its own is due
PAUSED = ("**Пауза:**", "**Pause:**")  # the same, but also what a session asked to stop for a restart answers
OWNER_CALLS = ("AskUserQuestion", "ExitPlanMode")  # a call that waits for the owner, not work cut in its middle
CUT_MAX_AGE = 3 * 86400  # work cut longer than this before the start is left: the owner only opened an old session
ASKED_REPLY_SEC = 1800  # a last reply later than this after the ask to stop: the restart was put off and the work went on


def entry_epoch(entry):
    """The time of a transcript entry in epoch seconds, 0 when it has none."""
    try:
        return datetime.fromisoformat(str(entry.get("timestamp")).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def owner_wrote_since(entries, since):
    """Whether one of `entries` (last first) up to the epoch `since` is a message of the owner."""
    for entry in entries:
        if (entry_epoch(entry) or since) <= since:
            return False
        if not entry.get("isSidechain") and turn_kind(entry) == "owner":
            return True
    return False


def cut_by_exit(path, started, asked=0.0):
    """What work the end of a session's earlier process left undone, for a session whose process began at the epoch
    `started` and ran no turn since: `turn` (it was in the middle of one), `background` (its turn was over, but the command
    or helper it waited for died with it), `restart` (it was asked at the epoch `asked` to stop for a restart of the PC);
    `` when nothing was, it waits for the owner, or the work was cut over CUT_MAX_AGE before."""
    lost = report = False
    try:
        entries = tail_entries(path)
        for entry in entries:
            if entry.get("isSidechain"):
                continue
            message = entry.get("message") or {}
            content = message.get("content")
            parts = [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []
            text = content if isinstance(content, str) else "\n".join(str(part.get("text") or "") for part in parts if part.get("type") == "text")
            kind = turn_kind(entry)
            at = entry_epoch(entry) or started  # no time: taken as new, so nothing is sent on a guess
            if entry["type"] == "user" and LOST_TASKS in text and "<task-notification>" in text:
                lost = True  # also one of an earlier start that got no reply
                continue
            if at >= started:
                if kind in ("owner", "peer") or entry["type"] == "assistant" and message.get("model") != "<synthetic>":
                    return ""  # it works again
                continue
            if at < started - CUT_MAX_AGE:
                return ""
            if entry["type"] == "assistant":
                if message.get("model") == "<synthetic>":
                    if entry.get("isApiErrorMessage"):
                        return ""  # its own path (`limited`, `stopped`)
                    continue
                if report:
                    return "turn"  # a helper's report with no reply
                if message.get("stop_reason") == "tool_use":
                    return "" if any(part.get("name") in OWNER_CALLS for part in parts) else "turn"
                if message.get("stop_reason") is None:
                    if text.strip():
                        return "turn"  # cut while the reply was written
                    continue
                if any(mark in text for mark in WAITS_FOR_OWNER):
                    return ""
                if 0 < asked < started and at <= asked + ASKED_REPLY_SEC and not owner_wrote_since(entries, asked):
                    return "background" if lost else "restart"
                return "background" if lost and not any(mark in text for mark in PAUSED) else ""
            if is_task_notification(entry):
                report = True
                continue
            if report or kind is None:
                return "turn"  # a tool result with no reply
            if entry.get("isCompactSummary") or text.lstrip().startswith(("<command-name>", "<local-command", "[Request interrupted")):
                return ""
            if kind in ("owner", "peer"):
                return "turn"
    except OSError:
        pass
    return ""


def notice_key(entry):
    """What tells one stop notice from the next: its uuid, else its time."""
    return str(entry.get("uuid") or entry.get("timestamp") or "")


def delivers(entry, marker):
    """Whether an entry is a message to the session with `marker` in its text: an owner or peer user entry, or the
    `queued_command` attachment that a message taken mid-turn is written as. A tool result, a skill's text, a hook's
    output and the summary after a compact can quote the marker; they deliver nothing."""
    if entry.get("isSidechain") or entry.get("isCompactSummary"):
        return False
    if entry.get("type") == "attachment":
        item = entry.get("attachment")
        if not isinstance(item, dict) or item.get("type") != "queued_command" or item.get("commandMode") != "prompt":
            return False
        content = item.get("prompt")
    elif turn_kind(entry) in ("owner", "peer"):
        content = (entry.get("message") or {}).get("content")
    else:
        return False
    if isinstance(content, list):
        content = "\n".join(str(part.get("text") or "") for part in content
                            if isinstance(part, dict) and part.get("type") == "text")
    return isinstance(content, str) and marker in content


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
