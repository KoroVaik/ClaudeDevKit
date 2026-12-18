"""The count of open questions at the start of a session's title in the Claude app: «(2) L: ClaudeDevKit».

What the owner gets: docs/features/session-titles-show-state.md. The mark of a session is `0` (bare name), a number, or
`?` when the script cannot tell whether a question is still open (better unknown than wrong). It is computed from the
end of the session's transcript plus the mark stored before, by the same code in the hook and in the regular check.

- `hooks/title-count.py` (Stop, UserPromptSubmit, PreToolUse and PostToolUse of AskUserQuestion) adds its own event to
  what the transcript holds (the transcript may lag behind the hook), stores the mark and, when the title differs from
  the last one set, starts a detached sender.
- `send --bridge <id>`: the sender. It sets the title (PUT), reading the wanted mark and the login token again before
  each call, and retries with growing pauses.
- `sweep`: the regular check, run by the watcher. It recomputes the mark of every job that has a state file or is live,
  sets a title that differs, every CHECK_SEC reads the real title back and repairs it, and removes the state file of an
  archived or gone session. Lines: `TITLE <old> -> <new> <bridge id>`, `TITLE-FAILED <name> <bridge id>: <reason>`;
  nothing when all is right. Exit 1 on a failure. One sweep at a time, ended by its own bound (HARD_SEC).

Only a session whose job (`~/.claude/jobs/*/state.json`) has a `bridgeSessionId` has a mark. The name is the job's
`name`, never the app's title, so a count is never doubled.
State: `<root>/title-count/<bridge id>.json` = {"name", "job", "mark", "pending" (the owner's unanswered message),
"count" (the number asked last, kept under `?`),
"set" (the last title set, null when unknown), "event" (digest of the last event handled), "at" (its time, epoch s),
"transcript", "seen" (the transcript's path, size and time at the last check), "checked" (the last GET), "tried"}.
Env overrides: DEV_KIT_STATE_DIR, DEV_KIT_JOBS_DIR (the `sessions` folder is looked for beside it),
DEV_KIT_PROJECTS_DIR, DEV_KIT_CREDENTIALS_FILE, DEV_KIT_SESSIONS_API. No model call.
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session_titles  # noqa: E402
import unchanged_line  # noqa: E402

READ_LIMIT = 8 * 1024 * 1024  # bytes read back from the end of a transcript at most
CHUNK = 256 * 1024
LAG_SEC = 120  # the transcript may miss an event the hook handled this long; after that the transcript wins
FRESH_SEC = 5  # a reply this new may still be being written, and its own hook is about to run
CHECK_SEC = 600  # how often the sweep reads the real title back
SOFT_SEC = 30  # no new API call starts after this many seconds of a sweep
HARD_SEC = 43  # the sweep's process ends itself here, whatever hangs (the watcher allows 50)
PAUSES = (2, 5, 15, 45, 120)  # seconds between the sender's attempts
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,100}$")

# --- What a reply asks -------------------------------------------------------------------------------------------

_ASK = r"(?:Питання|Відкриті питання|Questions?|Open questions)"
_TIME = r"(?:на \d{2}:\d{2}|\([^()]*\))"
TITLE_RES = (
    re.compile(rf"^\*\*{_ASK}(?: \d+/\d+)?:\*\*\s*(?:{_TIME}\s*$)?(?P<rest>.*)$"),  # the question may follow in the line
    re.compile(rf"^\*\*{_ASK}(?: \d+/\d+)?\*\*\s*{_TIME}?:?$"),
    re.compile(r"^\*\*(?:Питання|Questions?): [^*]+\*\*$"),  # the topic form
    re.compile(rf"^\*\*(?:Раджу погодитись|Recommend agreeing)(?::\*\*|\*\*:?)\s*{_TIME}?:?$"),
)
ITEM_RE = re.compile(r"^ {0,2}(?:\*\*)?\d+[.)]\s+(.*)$")  # deeper ones are options inside an item
# A bold title alone in its line; the labels of a rule proposal stand inside its question block.
OTHER_TITLE_RE = re.compile(rf"^\*\*(?!Чому\b|Як буде\b|Why\b|How it will be\b)[^*?]+(?::\*\*|\*\*:)\s*{_TIME}?$")
QUESTION_END_RE = re.compile(r"\?[\s*_»\"']*(?:\([^()]*\)[\s*_.]*)?$")  # «?», or «?» and an example in brackets
MORE_RE = re.compile(r"^\**(?:і ще|and) (\d+) (?:питан|more)")  # the Lead's queue under its window
ACT_RE = re.compile(r"^\*\*(?:Чекаю на тебе|Зроби|Тест пушу|Waiting on you|Do):\*\*\s*(.+)$")
NOTHING_RE = re.compile(r"^(?:нічого|немає|нема|nothing|none)\b[^?]*$", re.I)
PUSH_RE = re.compile(r"^\*\*(?:Пуш|Push):\*\*")
NEWS_RE = re.compile(  # a helper's or session's news: who it is stands before the hyphen, as a type or a «session»
    r"^\*\*(?:Готово|Проблема|Done|Problem):\*\* (?:[a-z][a-z0-9:-]*(?: \([^()]*\))?|Lead|«[^»]+») - ")
SETTLED_RE = re.compile(
    r"^\*\*(?:Працює|Готово|(?:Сесію|Обговорення|Дизайн) закрито|Working|Done|Session closed)[:.]\*\*")


def visible_lines(message):
    """The lines of a message without Markdown quotes and code fences: those hold samples, not questions."""
    lines, fence = [], ""
    for raw in str(message or "").splitlines():
        text = raw.strip()
        if fence:
            if text.startswith(fence):
                fence = ""
        elif text[:3] in ("```", "~~~"):
            fence = text[:3]
        elif text and not text.startswith(">"):
            lines.append(raw.rstrip())
    return lines


def _block_start(line):
    """None when the line opens no question block, else the question text that stands in the same line ('' for none)."""
    for pattern in TITLE_RES:
        match = pattern.match(line.strip())
        if match:
            return (match.groupdict().get("rest") or "").strip()
    return None


def asked(message):
    """(what a reply asks the owner, one text per question; N of the line «і ще N питань»). The questions are the
    numbered items of its question blocks, 1 for a block with text and no number, or for one question with numbered
    options under it; with no block, the last request to act. The one reader of both the title's count and the push
    text (`self_push.question_of`)."""
    lines = visible_lines(message)
    blocks, more = [], 0  # a block: [items, first other text, the question before the items]
    current = None
    for line in lines:
        rest = _block_start(line)
        if rest is not None:
            current = [[], rest, rest if QUESTION_END_RE.search(rest) else ""]
            blocks.append(current)
            continue
        # «Статуси сесій», «Що далі» and so on end the block; before its first text such a title is the block's own.
        if unchanged_line.block_title(line) or (current and (current[0] or current[1]) and OTHER_TITLE_RE.match(line.strip())):
            current = None
        if current is None:
            continue
        queue, item = MORE_RE.match(line.strip()), ITEM_RE.match(line)
        if queue:
            more = int(queue.group(1))
        elif item:
            current[0].append(item.group(1))
        elif re.search(r"\w", line):
            current[1] = current[1] or line.strip()
            if not current[0] and QUESTION_END_RE.search(line.strip()):
                current[2] = line.strip()
    found = []
    for items, text, question in blocks:
        if question and items and not any("?" in item for item in items):  # the numbers are its options
            items = [question]
        found += items or ([text] if text and not NOTHING_RE.match(text) else [])
    if not found:
        acts = [match.group(1) for match in (ACT_RE.match(line.strip()) for line in lines) if match]
        found = [text for text in acts if not NOTHING_RE.match(text)][-1:]
    return found, more


def verdict(reply, lead=False):
    """What a reply does to the mark: a number of questions, 'open' (it ends with a question outside the question
    forms, so how many wait is unknown), 'leave' (a service line: it changes nothing), 'settled' (no question, and work
    started or the session closed) or 'none' (no question)."""
    text = unchanged_line.LAUNCH_RE.sub("", str(reply or "")).strip()
    if not text or unchanged_line.is_forced(text):
        return "leave"
    found, more = asked(text)
    if found:
        return len(found) + (more if lead else 0)
    lines = [line.strip() for line in visible_lines(text)]
    said = [line for line in lines if re.search(r"\w|\?", line) and not unchanged_line.ADVICE_RE.match(line)
            and not re.match(r"^\(.*\)$", line)]
    if said and QUESTION_END_RE.search(said[-1]):
        return "open"
    if lines and (PUSH_RE.match(lines[0]) or NEWS_RE.match(lines[0])):
        return "leave"
    if any(SETTLED_RE.match(line) and not NEWS_RE.match(line) for line in lines):
        return "settled"
    if any(ACT_RE.match(line) for line in lines):  # «Чекаю на тебе: нічого ...»
        return "settled"
    return "none"


# --- What the owner wrote ----------------------------------------------------------------------------------------

YES_NO = {"так", "ні", "ага", "угу", "да", "ок", "окей", "yes", "yeah", "yep", "no", "nope", "ok", "okay"}
BARE_EXTRA = {"добре", "згоден", "згодна", "sure", "y", "n", "+", "-", "👍"}
JOINERS = {"та", "і", "й", "and"}
TOKEN_RE = re.compile(r"\w+|[+-]|👍")
NOT_OWNER = ("<task-notification", "<system-reminder", "<agent-message", "<cross-session-message", "<local-command",
             "[SYSTEM NOTIFICATION", "[Request interrupted", "Stop hook feedback")
# The first prompt of a moved or restarted session, sent by a script (pc-kit/scripts/resume-lib.ps1).
RELOAD_RE = re.compile(r"^/\S+\s+(?:load\b|handoff:|restart:)")


def owner_text(prompt):
    """The owner's message, or None when the prompt is not his (a host notice, another session, the self-push wake)."""
    import self_push  # here: it imports this module
    text = str(prompt or "").strip()
    if text.startswith("<command-"):
        name = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        text = f"{name.group(1).strip() if name else ''} {args.group(1).strip() if args else ''}".strip()
    if text.startswith(NOT_OWNER) or not self_push.is_owner_prompt(text) or RELOAD_RE.match(text) or text == "/clear":
        return None
    return text


def own_words(text):
    """His words without the quoted question the app puts above an answer."""
    text = re.sub(r"<!--.*?-->|<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
    return "\n".join(line for line in text.splitlines() if not line.strip().startswith(">")).strip()


def ends_with_question(text):
    return own_words(text).rstrip(" \t\r\n»\"')").endswith("?")


def is_bare(text):
    """Whether the message is only an answer: yes or no words, «+», «-», numbers."""
    words = [word.lower() for word in TOKEN_RE.findall(own_words(text))]
    answers = [word for word in words if word not in JOINERS]
    return bool(answers) and all(word.isdigit() or word in YES_NO or word in BARE_EXTRA for word in answers)


def starts_with_yes_no(text):
    words = TOKEN_RE.findall(own_words(text))
    return bool(words) and (words[0].lower() in YES_NO or words[0] in "+-")


# --- The mark ----------------------------------------------------------------------------------------------------

def fold(events, mark="0", pending=None, lead=False, count=None):
    """(mark, pending, count) after the events, oldest first. pending = the owner wrote while questions were open and
    no reply settled it yet: {"old" the mark before, "yes" he began with yes or no, "asks" he only asked back}.
    count = how many questions were asked last, kept while the mark is `?`; None when that was never known."""
    for event in events:
        kind = event["k"]
        if kind == "ask":
            mark, pending, count = str(event["n"]), None, event["n"]
        elif kind == "answered":
            mark, pending, count = "0", None, None
        elif kind == "unanswered":
            mark, pending = "?", None
        elif kind == "owner" and mark != "0":
            asks = ends_with_question(event["text"])
            if not lead and not asks and is_bare(event["text"]):
                mark, pending, count = "0", None, None
                continue
            pending = dict(pending or {"old": mark, "yes": False, "asks": True})
            if not asks:
                pending["asks"] = False
                pending["yes"] = pending["yes"] or starts_with_yes_no(event["text"])
                mark = "?"
        elif kind == "reply":
            result = verdict(event["text"], lead)
            if result == "leave":
                continue
            if isinstance(result, int):
                mark, count = str(result), result
            elif result == "open":
                mark, count = "?", None
            elif pending:
                if result == "settled" or (count == 1 and pending["yes"]):
                    mark, count = "0", None
                else:
                    mark = pending["old"] if pending["asks"] else "?"
            pending = None
    return mark, pending, count


def title_of(record):
    mark = record.get("mark") or "0"
    return record["name"] if mark == "0" else f"({mark}) {record['name']}"


# --- The transcript ----------------------------------------------------------------------------------------------

def _epoch(stamp):
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _texts(content):
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text") or "" for part in content or []
                     if isinstance(part, dict) and part.get("type") == "text")


def result_kind(content):
    """What the result of an AskUserQuestion call says: 'answered', 'unanswered', 'message' (he wrote a message
    instead) or 'unseen' (the call failed before he saw it)."""
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
    if "did not answer the questions" in text:
        return "unanswered"
    if "sent a message instead" in text or "user doesn't want to" in text:
        return "message"
    return "answered"


def _lines_back(path, limit):
    """(line, whether it is the file's first) of a file from its end, reading at most about `limit` bytes."""
    with open(path, "rb") as handle:
        start = handle.seek(0, os.SEEK_END)
        done, tail = 0, b""
        while start > 0 and done < limit:
            size = min(CHUNK, start)
            start -= size
            done += size
            handle.seek(start)
            parts = (handle.read(size) + tail).split(b"\n")
            tail = parts[0]
            for index in range(len(parts) - 1, 0, -1):
                yield parts[index], False
        if start == 0:
            yield tail, True


def read_events(path, lead=False, limit=READ_LIMIT):
    """(events oldest first, whole): back to the last event that sets the mark whatever stood before it (a reply with
    questions, an AskUserQuestion call). whole = such an event or the file's start was reached."""
    events, results, reply_id = [], {}, None  # newest first while reading
    sets_mark = False

    def finished():  # a reply is complete once an older entry of another message follows
        if sets_mark or not events or events[-1]["k"] != "reply":
            return sets_mark
        result = verdict(events[-1]["text"], lead)
        return isinstance(result, int) or result == "open"

    for raw, first in _lines_back(path, limit):
        entry = None
        if (b'"user"' in raw or b'"assistant"' in raw or b'"queued_command"' in raw) and b'"api-request' not in raw[:40]:
            try:
                entry = json.loads(raw.decode("utf-8"))
            except ValueError:  # includes UnicodeDecodeError
                entry = None
        if isinstance(entry, dict) and not entry.get("isSidechain"):
            message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
            content, at = message.get("content"), _epoch(entry.get("timestamp"))
            kind = entry.get("type")
            if kind == "assistant" and message.get("model") != "<synthetic>" and not entry.get("isApiErrorMessage"):
                text = _texts(content).strip()
                # A text before a tool call is a step note; only the text that ends a turn is the reply.
                if text and message.get("stop_reason") not in ("tool_use", None):
                    if events and reply_id and reply_id == message.get("id"):
                        events[-1]["text"] = text + "\n" + events[-1]["text"]
                    else:
                        if finished():
                            break
                        events.append({"k": "reply", "text": text, "at": at})
                        reply_id = message.get("id")
                for part in content if isinstance(content, list) else []:
                    if not (isinstance(part, dict) and part.get("type") == "tool_use"
                            and part.get("name") == "AskUserQuestion"):
                        continue
                    if finished():
                        break
                    answer = results.get(part.get("id"))
                    if answer and answer["failed"] and answer["kind"] != "message":
                        continue  # a hook or the host refused the call: the owner never saw it
                    if answer:
                        ended = ({"k": "owner", "text": ""} if answer["kind"] == "message" else {"k": answer["kind"]})
                        events.insert(answer["index"], dict(ended, at=answer["at"]))
                    asks = (part.get("input") or {}).get("questions")
                    events.append({"k": "ask", "n": len(asks) if isinstance(asks, list) and asks else 1, "at": at})
                    reply_id, sets_mark = None, True
            else:
                found = None
                if kind == "user" and not entry.get("isMeta") and not entry.get("isCompactSummary"):
                    parts = [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []
                    done = [part for part in parts if part.get("type") == "tool_result"]
                    for part in done:
                        answer = part.get("content")
                        results[part.get("tool_use_id")] = {"kind": result_kind(answer), "index": len(events), "at": at,
                                                            "failed": bool(part.get("is_error"))}
                    origin = entry.get("origin") if isinstance(entry.get("origin"), dict) else {}
                    text = _texts(content)
                    human = origin.get("kind") == "human"
                    if not done and (human or (not origin and text.strip()
                                               and not text.lstrip().startswith("<command-"))):
                        found = owner_text(text)
                elif kind == "attachment":  # the owner's message typed while the session worked
                    queued = entry.get("attachment") or {}
                    if (queued.get("type") == "queued_command" and queued.get("commandMode") == "prompt"
                            and (queued.get("origin") or {}).get("kind") == "human"):
                        found = owner_text(_texts(queued.get("prompt")))
                if found is not None:
                    if finished():
                        break
                    events.append({"k": "owner", "text": found, "at": at})
                    reply_id = None
        if sets_mark:
            break
        if first:
            return events[::-1], True
    return events[::-1], bool(finished())


def _flat(event):
    return " ".join(str(event.get("text", event.get("n", ""))).split())


def digest(event):
    return hashlib.sha1(f"{event['k']}:{_flat(event)}".encode("utf-8", "replace")).hexdigest()[:16]


def add_event(events, extra):
    """Put the hook's own event after the transcript's, unless the transcript already holds it."""
    last = events[-1] if events else None
    if extra["k"] == "reply":
        for event in events[-4:]:
            if event["k"] == "reply" and extra["at"] - event["at"] < 30 and _flat(event).endswith(_flat(extra)):
                return
    elif last and last["k"] == extra["k"] and _flat(last) == _flat(extra):
        return
    events.append(extra)


def compute(path, record, lead, extra=None):
    """{"mark", "pending", "count", "event", "at"} of a session now. `record` is the state stored before ({} for none),
    `extra` the event of the hook that calls."""
    before = record.get("mark") or "0"
    try:
        events, whole = read_events(path, lead)
    except (OSError, TypeError):
        events, whole = [], True
    mark, pending = ("0" if before == "0" else "?"), None
    if not whole:  # the last question is further back than we read: go on from the stored mark
        if record.get("at") and record.get("transcript") == str(path):
            events = [event for event in events if event["at"] > record["at"]]
            mark, pending = before, record.get("pending")
        else:
            mark = "?"
    if extra:
        add_event(events, extra)
    mark, pending, count = fold(events, mark, pending, lead, None if mark == "0" else record.get("count"))
    out = {"mark": mark, "pending": pending, "count": count}
    if events:
        out.update(event=digest(events[-1]), at=extra["at"] if extra else events[-1]["at"], kind=events[-1]["k"])
    return out


# --- The state files and the jobs --------------------------------------------------------------------------------

def root():
    base = os.environ.get("DEV_KIT_STATE_DIR")
    return (Path(base) if base else Path.home() / ".claude" / "dev-kit") / "title-count"


def jobs_dir():
    base = os.environ.get("DEV_KIT_JOBS_DIR")
    return Path(base) if base else Path.home() / ".claude" / "jobs"


def load(folder, bridge):
    try:
        record = json.loads((Path(folder) / f"{bridge}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) and record.get("name") else None


def save(folder, bridge, record):
    target = Path(folder) / f"{bridge}.json"
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, target)


@contextlib.contextmanager
def locked(folder, name, wait=0.0):
    """Hold the lock file `name`; yields whether it was taken within `wait` seconds. The system frees it when its
    process dies, so a killed sender never leaves one behind."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    end, taken = time.monotonic() + wait, False
    with open(Path(folder) / name, "a+b") as handle:
        while True:
            try:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                taken = True
                break
            except OSError:
                if time.monotonic() >= end:
                    break
                time.sleep(0.05)
        try:
            yield taken
        finally:
            if taken and os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def state_lock(folder, bridge, wait=3.0):
    return locked(folder, f"{bridge}.lock", wait)


def change(folder, bridge, **fields):
    """Set fields of a stored record; returns the record, or None when it is gone or busy."""
    with state_lock(folder, bridge) as taken:
        record = load(folder, bridge) if taken else None
        if record is not None:
            record.update(fields)
            save(folder, bridge, record)
        return record


def remove(folder, bridge):
    for name in (f"{bridge}.json", f"{bridge}.lock", f"{bridge}.send.lock"):
        try:
            (Path(folder) / name).unlink()
        except OSError:  # not there, or a lock in use
            pass


def read_jobs():
    """(jobs with a bridge id, whether every job file could be read). A job: {"job", "name", "bridge", "ids",
    "transcript", "updated"}; one per bridge id, the newest."""
    jobs, complete = {}, jobs_dir().is_dir()
    for path in jobs_dir().glob("*/state.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            complete = False
            continue
        if not isinstance(data, dict):
            continue
        name, bridge = data.get("name"), data.get("bridgeSessionId")
        if not (isinstance(name, str) and name.strip() and isinstance(bridge, str) and SAFE_ID.match(bridge)):
            continue
        job = {"job": path.parent.name, "name": name.strip(), "bridge": bridge, "transcript": data.get("linkScanPath"),
               "ids": [sid for sid in (data.get("resumeSessionId"), data.get("sessionId")) if sid],
               "updated": str(data.get("updatedAt") or "")}
        if bridge not in jobs or job["updated"] > jobs[bridge]["updated"]:
            jobs[bridge] = job
    return list(jobs.values()), complete


def live_jobs():
    """The job folder names of the sessions that run now (`~/.claude/sessions/<pid>.json`)."""
    import self_push
    live = set()
    for path in (jobs_dir().parent / "sessions").glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("jobId") and self_push.pid_alive(data.get("pid")):
            live.add(str(data["jobId"]))
    return live


def transcript_of(job, record):
    """The session's newest transcript: the one the job names or the one a hook named last, else by its ids."""
    found = [path for path in (job["transcript"], record.get("transcript")) if path and os.path.isfile(path)]
    if not found:
        base = os.environ.get("DEV_KIT_PROJECTS_DIR")
        projects = Path(base) if base else Path.home() / ".claude" / "projects"
        found = [str(path) for sid in job["ids"] if SAFE_ID.match(str(sid)) for path in projects.glob(f"*/{sid}.jsonl")]
    return max(found, key=os.path.getmtime) if found else None


def earlier(folder, job):
    """The record to start a new one from: the same job's under an earlier bridge id, else the same title's of a job
    that is gone. Its title and times belong to the other app entry and are left out."""
    for path in sorted(Path(folder).glob("*.json")):
        old = load(folder, path.stem) or {}
        if path.stem != job["bridge"] and (old.get("job") == job["job"] or (
                old.get("name") == job["name"] and not (jobs_dir() / str(old.get("job"))).exists())):
            return {key: old[key] for key in ("mark", "pending", "count", "event", "at", "transcript") if key in old}
    return {}


def is_lead(name):
    return name.startswith(session_titles.LEAD_PREFIXES)


# --- The app's title ---------------------------------------------------------------------------------------------

class Gone(Exception):
    """The app has no such session any more, or it is archived."""


class Busy(Exception):
    """Another sender is setting this title."""


class NoLogin(Exception):
    """The login token cannot be read."""


def token():
    path = os.environ.get("DEV_KIT_CREDENTIALS_FILE") or Path.home() / ".claude" / ".credentials.json"
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))["claudeAiOauth"]["accessToken"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise NoLogin(type(exc).__name__) from exc


def stops_all(exc):
    """Whether every other call would fail the same way, and slowly: no login or no network. A state file that cannot
    be written is an OSError too, but of that one session only."""
    import urllib.error
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in (401, 403)
    return isinstance(exc, (NoLogin, urllib.error.URLError, TimeoutError, ConnectionError))


def call(method, bridge, body=None, timeout=15):
    """One call of the sessions API, as `pc-kit/scripts/sync-app-titles.py` makes it."""
    import urllib.error
    import urllib.request
    api = (os.environ.get("DEV_KIT_SESSIONS_API") or "https://api.anthropic.com").rstrip("/")
    request = urllib.request.Request(f"{api}/v1/code/sessions/{bridge}", method=method,
                                     data=None if body is None else json.dumps(body).encode("utf-8"), headers={
        "Authorization": "Bearer " + token(), "anthropic-version": "2023-06-01", "Content-Type": "application/json",
        "anthropic-beta": "ccr-byoc-2025-07-29,oauth-2025-04-20", "User-Agent": "claude-cli (dev-kit)"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise Gone("404") from exc
        raise


def put_title(folder, bridge, verify=False, wait=60.0, timeout=15):
    """Make the app show the wanted title. Returns (old, new) when it was set, None when nothing was to do.
    One caller at a time per bridge id, and the wanted title is read after the lock is taken: so of two senders the
    one that calls last always sends the newest title. verify: read the real title first."""
    with locked(folder, f"{bridge}.send.lock", wait) as taken:
        if not taken:
            raise Busy("another sender holds the title")
        record = load(folder, bridge)
        if record is None:
            return None
        old = record.get("set")
        if verify:
            data = call("GET", bridge, timeout=timeout)
            data = data.get("response_shape") or data
            if data.get("status") == "archived":
                raise Gone("archived")
            old = data.get("title")
            record = change(folder, bridge, set=old, checked=time.time())
            if record is None:
                return None
        new = title_of(record)
        if old == new:
            return None
        # Unknown until the call succeeds: a call that timed out may still have set it.
        if change(folder, bridge, set=None) is None:
            return None
        call("PUT", bridge, {"title": new}, timeout)
        change(folder, bridge, set=new)
        return old, new


def send(folder, bridge, sleep=time.sleep):
    """The sender: set the wanted title, again after each pause of PAUSES while it fails. Returns whether it is set."""
    for pause in PAUSES + (None,):
        try:
            for _ in range(20):  # the wanted title may change during the call
                if put_title(folder, bridge) is None:
                    return True
        except Gone:
            return False  # the sweep removes the record
        except Exception:  # network, HTTP status, an expired token: read again at the next attempt
            pass
        if pause is None:
            return False
        sleep(pause)


def start_sender(folder, bridge):
    import self_push
    self_push.detached([sys.executable, "-I", "-X", "utf8", str(Path(__file__).resolve()), "send", "--bridge", bridge,
                        "--folder", str(folder)])


# --- The hook ----------------------------------------------------------------------------------------------------

def event_of(hook_call, now):
    """The event a hook call brings, or None when it says nothing about a question."""
    name = hook_call.get("hook_event_name")
    if name == "UserPromptSubmit":
        text = owner_text(hook_call.get("prompt"))
        return None if text is None else {"k": "owner", "text": text, "at": now}
    if name == "Stop":
        text = str(hook_call.get("last_assistant_message") or "").strip()
        return {"k": "reply", "text": text, "at": now} if text else None
    if hook_call.get("tool_name") != "AskUserQuestion":
        return None
    if name == "PreToolUse":
        asks = (hook_call.get("tool_input") or {}).get("questions")
        return {"k": "ask", "n": len(asks) if isinstance(asks, list) and asks else 1, "at": now}
    if name == "PostToolUse":
        kind = result_kind(hook_call.get("tool_response"))
        return {"k": "owner", "text": "", "at": now} if kind == "message" else {"k": kind, "at": now}
    return None


def handle(hook_call, folder=None, start=start_sender, now=None):
    """Act on one hook call; returns the mark, or None when the call changes nothing."""
    session = str(hook_call.get("session_id") or "")
    if not SAFE_ID.match(session) or hook_call.get("agent_id"):  # a helper's own tool call
        return None
    event = event_of(hook_call, time.time() if now is None else now)
    if event is None:
        return None
    jobs = [job for job in read_jobs()[0] if session in job["ids"]]
    if not jobs:
        return None
    job = max(jobs, key=lambda found: found["updated"])
    folder, bridge = folder or root(), job["bridge"]
    path = str(hook_call.get("transcript_path") or "") or transcript_of(job, {})
    with state_lock(folder, bridge) as taken:
        if not taken:
            return None
        record = load(folder, bridge) or earlier(folder, job)
        result = compute(path, record, is_lead(job["name"]), event)
        result.pop("kind", None)
        record.update(result, name=job["name"], job=job["job"], transcript=str(path), seen=None)
        record.setdefault("set", None)
        save(folder, bridge, record)
    if record["set"] != title_of(record):
        start(folder, bridge)
    return record["mark"]


# --- The regular check -------------------------------------------------------------------------------------------

def refresh(folder, job, now):
    """Recompute one session's stored mark from its transcript alone; returns the record, or None when it is busy."""
    with state_lock(folder, job["bridge"], 1.0) as taken:
        if not taken:
            return None
        record = load(folder, job["bridge"]) or earlier(folder, job)
        path = transcript_of(job, record)
        seen = None
        if path:
            stat = os.stat(path)
            seen = [path, stat.st_size, stat.st_mtime]
        before = json.dumps(record, sort_keys=True)
        if record.get("seen") != seen or "mark" not in record or not seen:
            result = compute(path, record, is_lead(job["name"]))
            at, kind = result.get("at", 0.0), result.pop("kind", None)
            hook_ahead = (record.get("event") and record["event"] != result.get("event")
                          and at <= record.get("at", 0) and now - record.get("at", 0) < LAG_SEC)
            being_written = kind == "reply" and now - at < FRESH_SEC
            if not hook_ahead and not being_written:
                record.update(result, seen=seen)
                if path:
                    record["transcript"] = path
        record.setdefault("mark", "0")
        record.setdefault("set", None)
        record.update(name=job["name"], job=job["job"])
        if json.dumps(record, sort_keys=True) != before:
            save(folder, job["bridge"], record)
        return record


def sweep(folder=None, out=print):
    """The regular check (see the module doc). Returns the exit code."""
    started = time.monotonic()
    folder = Path(folder or root())
    with locked(folder, "sweep.lock") as taken:
        if not taken:
            return 0
        now, code, due = time.time(), 0, []
        jobs, complete = read_jobs()
        live, names = live_jobs(), {job["bridge"]: job["name"] for job in jobs}
        for job in jobs:
            bridge = job["bridge"]
            if job["job"] not in live and not (folder / f"{bridge}.json").exists():
                continue
            try:
                record = refresh(folder, job, now)
            except OSError:  # a file that moved meanwhile: the next check
                record = None
            if record is None:
                continue
            verify = record["set"] is None or now - (record.get("checked") or 0) >= CHECK_SEC
            if verify or record["set"] != title_of(record):
                due.append((record["set"] == title_of(record), record.get("tried") or 0, bridge, verify))
        if complete:
            known = {job["bridge"] for job in jobs}
            for path in folder.glob("*.json"):
                try:
                    fresh = now - path.stat().st_mtime < 60  # its job may be newer than the list read above
                except OSError:
                    continue
                if path.stem not in known and not fresh:
                    remove(folder, path.stem)
        # Wrong titles first, then the one tried longest ago, so one that keeps failing does not hold up the others.
        for _right, _tried, bridge, verify in sorted(due):
            left = SOFT_SEC - (time.monotonic() - started)
            if left <= 0:
                break
            try:
                if change(folder, bridge, tried=time.time()) is None:
                    continue
                done = put_title(folder, bridge, verify, wait=0.5, timeout=min(10, max(left, 1)))
                if done:
                    out(f"TITLE {done[0]} -> {done[1]} {bridge}")
            except Gone:
                remove(folder, bridge)
            except Busy:  # its sender sets the newest title itself
                continue
            except Exception as exc:
                code = 1
                out(f"TITLE-FAILED {names[bridge]} {bridge}: {type(exc).__name__}: {' '.join(str(exc).split())}")
                if stops_all(exc):
                    break
        return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sweep", help="recompute every mark and repair the titles that differ")
    sender = sub.add_parser("send", help="set the wanted title of one session, with retries")
    sender.add_argument("--bridge", required=True)
    sender.add_argument("--folder", default=None)
    args = parser.parse_args(argv)
    if args.command == "send":
        if not SAFE_ID.match(args.bridge):
            return 2
        return 0 if send(Path(args.folder) if args.folder else root(), args.bridge) else 1

    def stop():
        sys.stdout.flush()
        os._exit(1)
    guard = threading.Timer(HARD_SEC, stop)
    guard.daemon = True
    guard.start()
    try:
        return sweep()
    except Exception as exc:
        print(f"TITLE-FAILED * -: {type(exc).__name__}: {exc}")
        return 1
    finally:
        guard.cancel()


if __name__ == "__main__":
    sys.exit(main())
