"""The mark at the start of a session's title in the Claude app: «(2) L: ClaudeDevKit».

What the owner gets and the table of the marks: docs/features/session-titles-show-state.md. The number comes from the dot
lines of a reply («● **Виріши:** ...») or the count line that ends it, «**Чекаю на тебе (2):** ...» or «**Працюю далі, коли зможеш (2):** ...», or, in a reply with none, from the questions it shows
(agent-kit's `scripts/question_count.py`); this script adds `>` (works), `Z` (neither works nor waits), `?` (it cannot
read the session) and `!?` (the session broke). The number is computed from the end of the session's transcript plus the
count stored before, by the same code in the hook and in the regular check. Only a real question counts, in a talk too.
What a talk waits for besides the owner: `talk_state.py`, which calls `compute`.

- `hooks/title-count.py` (SessionStart, see `on_start`; Stop, UserPromptSubmit, PreToolUse and PostToolUse of AskUserQuestion) adds its own event to
  what the transcript holds (the transcript may lag behind the hook), stores the count and, when the title differs from
  the last one set, starts a detached sender. A prompt starts a sender that sets `>` once the turn lasts WORK_SEC.
- `send --bridge <id> [--turn <epoch>]`: the sender. It sets the title (PUT), reading the wanted mark and the login token
  again before each call, and retries with growing pauses.
- A message of the owner hides a number above 0 ("hidden") until a reply speaks of questions or the session stands (its
  turn ended, nothing of it runs); so the title shows `>` at once. Stopped by an error of Claude, it stays hidden.
- `sweep`: the regular check, run by the watcher. It recomputes the mark of every job that has a state file, is live or
  crashed, sets a title that differs, every CHECK_SEC reads the real title back and repairs it, and removes the state
  file of an archived or gone session. `>` is repaired from the status of the session's process entry and its job's
  running tasks. It also titles the sessions the owner started himself (a process entry with no job) «(M) <name>»,
  once. Env DEV_KIT_HOLD=1 (the watcher's): no session is brought back now, so one that is down is not broken.
  Lines: `TITLE <old> -> <new> <bridge id>`, `TITLE-FAILED <name> <bridge id>: <reason>`;
  nothing when all is right. Exit 1 on a failure. One sweep at a time, ended by its own bound (HARD_SEC).
  After it the command takes old chats off the desktop app's list (`old_chats.tick`, at most once in 10 minutes; a chat a custom compact left: at the next run).

Only a session whose job (`~/.claude/jobs/*/state.json`) has a `bridgeSessionId` has a counted mark. The name is the
job's `name` without a mark (`bare`), never the app's title, so a mark is never doubled.
Every mark the app got, from the sender or the check, is one line with its reason in `changes.log` there (`title_log.py`).
State: `<root>/title-count/<bridge id>.json` = {"name", "job", "mark" (what stands in the brackets), "n", "urgent",
"advice", "buttons", "hidden" (see `fold`), "waits", "state" (see `talk_state.read`), "shown" (when the hidden number last came back), "work", "broken", "lost"
(`>`, `!?`, `?`), "turn" (when the running turn began), "held" (since when it stands on a permission prompt: one urgent
thing more waits on the owner and it does not work; `held_prompt.py`), "freed" (when that ended),
"error" (the Claude error the transcript ends with), "down" (since when no process of it was seen),
"woken" (when the session last woke), "set" (the last title set, null when unknown), "event" (digest of the last event handled), "at" (its time, epoch s),
"was" (the last title known to stand, while "set" is null), "woke" (the mark before a wake), "last", "prompt", "runs" (for the reason: `title_log.py`),
"transcript", "seen" (the transcript's path, size and time at the last check), "checked" (the last GET), "tried"};
`since` (when the check first ran), `own/marked.json` (the owner's sessions already titled), `own/awake.json`
(`turned_on`), `own/gone.json` (`load_gone`). `<root>` is env
DEV_KIT_STATE_DIR if set, else `~/.claude/dev-kit`.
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
import agent_kit_path  # noqa: E402
import held_prompt  # noqa: E402
import session_titles  # noqa: E402
import standing_runs  # noqa: E402
import title_log  # noqa: E402
import unchanged_line  # noqa: E402

question_count = agent_kit_path.load(Path("scripts") / "question_count.py", "question_count")  # the reader of replies
if question_count is None:
    raise ImportError("agent-kit is missing: dev-kit reads the questions of a reply with its scripts/question_count.py")

READ_LIMIT = 8 * 1024 * 1024  # bytes read back from the end of a transcript at most
CHUNK = 256 * 1024
LAG_SEC = 120  # the transcript may miss an event the hook handled this long; after that the transcript wins
FRESH_SEC = 5  # a reply this new may still be being written, and its own hook is about to run
CHECK_SEC = 600  # how often the sweep reads the real title back
SOFT_SEC = 30  # no new API call starts after this many seconds of a sweep
HARD_SEC = 43  # the sweep's process ends itself here, whatever hangs (the watcher allows 50)
WORK_SEC = 10  # a turn this long shows `>`
BROKEN_SEC = 600  # a crash or an error of Claude this long shows `!?`
WAKE_SEC = 15  # no mark is set this long after a wake: the session takes over the title it finds
AWAY_SEC = 300  # a pause this long between two checks: the PC was off
OWN_NAME_SEC = 600  # how long a session of the owner may wait for its real name
BUSY = ("busy", "shell")  # a process entry's status while the session, or its background command, works
CRASHED = ("crashed", "failed")  # a job's state when its process ended by itself
NO_WORK = standing_runs.NO_WORK
PAUSES = (2, 5, 15, 45, 120)  # seconds between the sender's attempts
MARK_RE, bare = session_titles.MARK_RE, session_titles.bare
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,100}$")

# --- What a reply asks -------------------------------------------------------------------------------------------

def asked(message):
    """(what a reply asks the owner, one text per question; N of the old line «і ще N питань»). The reader of the push
    text (`self_push.question_of`) and of a reply with no count line."""
    return question_count.shown(message)


def says_nothing(event, line):
    """Whether a reply leaves the count as it is: it says nothing of questions, or it is the text after a hook's
    send-back, which counts only with a question or a count line of its own («(0)» too)."""
    return line is None or bool(event.get("again") and not line.n and not question_count.count_line(event["text"]))


def verdict(reply, lead=False):
    """What a reply does to the count: a `question_count.Line` (how many questions wait, urgent or not, how many a bare
    yes answers), or None when it says nothing about them (no text, a forced line, only service lines). A Lead's lone
    «**Відкрий:** ...» is 0: with a question open its window stands under that line (project-lead/discuss.md).
    The number is the one of its dot lines or its count line; with neither, the questions it shows."""
    text = unchanged_line.LAUNCH_RE.sub("", str(reply or "")).strip()
    if not text:
        return None
    # The whole reply first: a grey launch line under a dot line says that the session works on.
    line = question_count.count_line(reply) or question_count.count_line(text)
    if line:
        return line
    if unchanged_line.is_forced(text):
        return None
    if question_count.is_service(text):
        opens = all(unchanged_line.OPEN_RE.match(row.strip()) for row in question_count.visible_lines(text))
        return question_count.Line(0, False, 0) if lead and opens else None
    count = question_count.asks(text)
    if count and lead:
        count += question_count.shown(text)[1]
    return question_count.Line(count, False, count)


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


def is_bare(text):
    """Whether the message is only a yes or a no to everything: no numbers, which answer a part."""
    words = [word.lower() for word in TOKEN_RE.findall(own_words(text))]
    answers = [word for word in words if word not in JOINERS]
    return bool(answers) and all(word in YES_NO or word in BARE_EXTRA for word in answers)


# --- The mark ----------------------------------------------------------------------------------------------------

NOTHING = {"n": 0, "urgent": False, "advice": 0, "buttons": False, "hidden": False}
FIELDS = tuple(NOTHING)


def count_of(record):
    """The count fields of a stored record; one written before the count line held only "mark"."""
    if record.get("implied"):  # an older version's 1 of a talk that asked nothing
        return dict(NOTHING)
    if "n" in record:
        return {key: record.get(key, NOTHING[key]) for key in FIELDS}
    mark = str(record.get("mark") or "0")
    count = int(mark) if mark.isdigit() else 0
    return dict(NOTHING, n=count, advice=count)


def fold(events, start=None, lead=False, shown=0):
    """The count after the events, oldest first: n = the questions that wait, advice = how many of them a bare yes or no
    answers, buttons = a question with buttons is open now, hidden = the owner wrote and no reply set the number since,
    shown = when a hidden number last came back: his messages up to then hide nothing."""
    now = dict(NOTHING, **(start or {}))
    for event in events:
        kind = event["k"]
        if kind == "ask":
            now = dict(NOTHING, n=event["n"], buttons=True)
        elif kind == "answered":
            now = dict(NOTHING)
        elif kind == "unanswered":
            now["buttons"] = False
        elif kind == "owner":
            now["buttons"] = False
            # Any other words, and every answer to a Lead (its queue moves up), take no question off.
            if not lead and is_bare(event["text"]):
                now.update(n=now["n"] - now["advice"], advice=0)
                now["urgent"] = now["urgent"] and now["n"] > 0
            now["hidden"] = now["n"] > 0 and (now["hidden"] or not shown or event["at"] > shown)
        elif kind == "reply":
            line = verdict(event["text"], lead)
            if says_nothing(event, line):
                continue
            now = dict(NOTHING, n=line.n, urgent=line.urgent, advice=line.advice)
    return now


def mark_of(record):
    """What stands in the brackets (the table of the feature file)."""
    if record.get("broken"):
        return "!?"
    if record.get("lost"):
        return "?"
    count, held = count_of(record), bool(record.get("held"))
    shown = (0 if count["hidden"] else count["n"]) + held
    number = f"{shown}{'!' if held or count['urgent'] else ''}" if shown else ""
    return number + (">" if record.get("work") and not held else "") or "Z"


def show(record, now):
    """Bring a hidden number back; the regular check must not hide it again for the same message."""
    if record["hidden"]:
        record.update(hidden=False, shown=now)


def title_of(record):
    return f"({mark_of(record)}) {record['name']}"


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


def _results(content):
    return [part for part in content if isinstance(part, dict) and part.get("type") == "tool_result"] if isinstance(
        content, list) else []


def owner_message(entry):
    """The owner's message a transcript entry holds, as a prompt or typed while the session worked, else None."""
    if entry.get("type") == "attachment":
        queued = entry.get("attachment") or {}
        if (queued.get("type") == "queued_command" and queued.get("commandMode") == "prompt"
                and (queued.get("origin") or {}).get("kind") == "human"):
            return owner_text(_texts(queued.get("prompt")))
        return None
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary"):
        return None
    content = entry["message"].get("content") if isinstance(entry.get("message"), dict) else None
    origin = entry.get("origin") if isinstance(entry.get("origin"), dict) else {}
    text = _texts(content)
    if not _results(content) and (origin.get("kind") == "human" or (
            not origin and text.strip() and not text.lstrip().startswith("<command-"))):
        return owner_text(text)
    return None


def result_kind(content):
    """What the result of an AskUserQuestion call says: 'answered', 'unanswered', 'message' (he wrote a message
    instead) or 'unseen' (the call failed before he saw it)."""
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
    if "did not answer the questions" in text:
        return "unanswered"
    if "sent a message instead" in text or "user doesn't want to" in text:
        return "message"
    return "answered"


def error_kind(entry, text):
    if entry.get("error") == "rate_limit" and (entry.get("quotaLimits") or "hit your" in text):
        return "limit"  # the watcher wakes the session after the reset
    return "safeguards" if entry.get("error") == "invalid_request" and "safeguards" in text else "other"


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
    """(events oldest first, decided, error, parsed): back to the last event that sets the count whatever stood before it
    (a reply that says something about the questions, an AskUserQuestion call); decided = there is one. error = the
    Claude error the transcript ends with, {"kind": "limit" | "safeguards" | "other", "at"}, or None. parsed = whether
    any message was understood."""
    events, results, reply_id = [], {}, None  # newest first while reading
    sets_mark, error, newest, parsed = False, None, True, False

    def finished():  # a reply is complete once an older entry of another message follows
        if sets_mark or not events or events[-1]["k"] != "reply":
            return sets_mark
        return not says_nothing(events[-1], verdict(events[-1]["text"], lead))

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
            parsed = parsed or kind in ("user", "assistant")
            if (newest and kind in ("user", "assistant") and not entry.get("isMeta")
                    and not _texts(content).lstrip().startswith("<task-notification")):
                newest = False  # the last message: after an error, any later one means the session went on
                if entry.get("isApiErrorMessage"):
                    error = {"kind": error_kind(entry, _texts(content)), "at": at}
            if kind == "user" and entry.get("isMeta") and _texts(content).startswith("Stop hook feedback"):
                if events and events[-1]["k"] == "reply":  # the reply after it is only what the hook asked for
                    events[-1]["again"] = True
                reply_id = None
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
                if kind == "user" and not entry.get("isMeta") and not entry.get("isCompactSummary"):
                    for part in _results(content):
                        answer = part.get("content")
                        results[part.get("tool_use_id")] = {"kind": result_kind(answer), "index": len(events), "at": at,
                                                            "failed": bool(part.get("is_error"))}
                found = owner_message(entry)
                if found is not None:
                    if finished():
                        break
                    events.append({"k": "owner", "text": found, "at": at})
                    reply_id = None
        if sets_mark:
            break
        if first:
            break
    return events[::-1], bool(finished()), error, parsed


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
    """{the count fields, "error", "lost", "event", "at"} of a session now. `record` is the state stored before ({} for
    none), `extra` the event of the hook that calls. With no reply or question in the transcript the stored count
    goes on (a move to a new transcript keeps its questions open). Callers use `talk_state.read`, which adds the waits."""
    try:
        events, decided, error, parsed = read_events(path, lead)
        lost = not parsed and os.path.getsize(path) > CHUNK  # full, and not one message understood: a new format
    except (OSError, TypeError):
        events, decided, error, lost = [], False, None, True
    if extra:
        add_event(events, extra)
        error = None
    start = None if decided else count_of(record)
    out = dict(fold(events, start, lead, record.get("shown")), error=error, lost=lost)
    if events:
        out.update(event=digest(events[-1]), at=extra["at"] if extra else events[-1]["at"], kind=events[-1]["k"],
                   last={"k": events[-1]["k"], "text": title_log.short(own_words(events[-1]["text"]))
                         if events[-1]["k"] == "owner" else ""})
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


def _tasks(data):
    """The number of tasks of a job in flight, 0 when none of them is work: a scheduled timer only waits for its time
    and a monitor may run for days. `tasks` counts those too; `kinds` names each kind once, so it tells them apart."""
    flying = data.get("inFlight")
    if not isinstance(flying, dict):
        return 0
    tasks, kinds = flying.get("tasks"), flying.get("kinds")
    if isinstance(kinds, list) and kinds and all(kind in NO_WORK for kind in kinds):
        return 0
    return tasks if isinstance(tasks, int) else 0


def read_jobs():
    """(jobs with a bridge id, whether every job file could be read). A job: {"job", "name", "bridge", "ids",
    "transcript", "updated", "created", "state", "tasks", "data"}; one per bridge id, the newest."""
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
        if not (isinstance(name, str) and bare(name) and isinstance(bridge, str) and SAFE_ID.match(bridge)):
            continue
        job = {"job": path.parent.name, "name": bare(name), "bridge": bridge, "transcript": data.get("linkScanPath"),
               "ids": [sid for sid in (data.get("resumeSessionId"), data.get("sessionId")) if sid],
               "updated": str(data.get("updatedAt") or ""), "created": _epoch(data.get("createdAt")),
               "state": data.get("state"), "tasks": _tasks(data),
               "data": {key: data.get(key) for key in ("inFlight", "fan", "updatedAt")}}
        if bridge not in jobs or job["updated"] > jobs[bridge]["updated"]:
            jobs[bridge] = job
    return list(jobs.values()), complete


def live_sessions():
    """(job folder name -> its process entry, the entries of the sessions with no job): the sessions that run now
    (`~/.claude/sessions/<pid>.json`)."""
    import self_push
    jobs, others = {}, []
    for path in (jobs_dir().parent / "sessions").glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or not self_push.pid_alive(data.get("pid")):
            continue
        if data.get("jobId"):
            jobs[str(data["jobId"])] = data
        else:
            others.append(data)
    return jobs, others


def registered():
    """The ids of the active sessions in the registries of the project leads (`sessions.py`)."""
    ids = set()
    for path in root().parent.glob("*/sessions.json"):
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
            ids |= {str(item["id"]).strip() for item in records
                    if item.get("status") == "active" and item.get("id") and not item.get("owner")}
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    return ids


def open_line(session, path=None):
    """The count line of the questions a session has open now, for the end of its pause («» with none): the one its last
    reply had. A reply without one (older rules, a part answered since) gives a line that names the question or says only
    that it waits. `path` is the transcript of a session that has no job here."""
    import self_push  # here: they import this module
    import talk_state
    jobs = [job for job in read_jobs()[0] if session in job["ids"]]
    if jobs:
        job = max(jobs, key=lambda found: found["updated"])
        record = load(root(), job["bridge"]) or earlier(root(), job)
        name, path = job["name"], transcript_of(job, record) or path
    else:
        name, record = bare(self_push.session_title(str(path or ""))), {}
    if not path:
        return ""
    count = talk_state.read(str(path), record, name)
    if count["lost"] or not count["n"]:
        return ""
    what, how = "питання без відповіді", "відповідай словами."
    for event in reversed(read_events(str(path), is_lead(name))[0]):
        said = verdict(event["text"], is_lead(name)) if event["k"] == "reply" else None
        if said is None or said.n != count["n"]:
            continue
        made = unchanged_line.made_count_line(event["text"])
        if made:
            return question_count.dot(made)
        lines = [line.strip() for line in question_count.visible_lines(question_count.old_form(event["text"]))]
        own = [line for line in lines if question_count.parse_line(line)]
        if own and question_count.count_line(event["text"]):
            # it stands now
            return question_count.dot(unchanged_line.waiting_label(unchanged_line.TIME_END_RE.sub("", own[-1])))
        asked_for = self_push.question_of(event["text"])
        if said.n == 1 and asked_for:
            what, how = asked_for, "так чи ні?" if count["advice"] == 1 else how
        break
    urgent = "!" if count["urgent"] else ""
    return question_count.dot(f"**Чекаю на тебе ({count['n']}{urgent}):** {what} - {how}")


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
            kept = (*FIELDS, "waits", "state", "shown", "mark", "event", "at", "transcript")
            return {key: old[key] for key in kept if key in old}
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


def log_change(folder, bridge, record, stood, repaired=False):
    """The log line of the title the app got in place of `stood`; repaired = something else had changed ours."""
    old, new, woke = title_log.mark_in(stood), mark_of(record), record.get("woke")
    if repaired:
        why = "у застосунку стояла інша назва, її виправлено"
    elif not old and woke:  # the bare name of `on_start` stood since
        why = "сесія прокинулась" + (", позначка повернулась" if woke == new else "; " + title_log.reason(woke, new, record))
    else:
        why = title_log.reason(old, new, record)
    title_log.add(folder, record["name"], old, new, why)
    if woke:
        change(folder, bridge, woke=None)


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
        old = ours = record.get("set")
        if verify:
            data = call("GET", bridge, timeout=timeout)
            data = data.get("response_shape") or data
            if data.get("status") == "archived":
                raise Gone("archived")
            old = data.get("title")
            record = change(folder, bridge, set=old, checked=time.time())
            if record is None:
                return None
        if time.time() - (record.get("woken") or 0) < WAKE_SEC:
            raise Busy("the session is just waking")
        new = title_of(record)
        if old == new:
            if ours is None and "was" in record:  # an earlier call did set it, though it seemed to fail
                log_change(folder, bridge, record, record["was"])
                change(folder, bridge, was=new)
            return None
        # Unknown until the call succeeds: a call that timed out may still have set it.
        stood = record.get("was", "") if old is None else old  # neither: its first mark
        if change(folder, bridge, set=None, was=stood) is None:
            return None
        call("PUT", bridge, {"title": new}, timeout)
        change(folder, bridge, set=new)
        log_change(folder, bridge, record, stood, ours == new)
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


def start_sender(folder, bridge, turn=None):
    """Start the sender; with `turn`, the one that first waits whether that turn lasts (`mark_work`)."""
    import self_push
    self_push.detached([sys.executable, "-I", "-X", "utf8", str(Path(__file__).resolve()), "send", "--bridge", bridge,
                        "--folder", str(folder)] + ([] if turn is None else ["--turn", repr(turn)]))


def mark_work(folder, bridge, turn, sleep=time.sleep):
    """After WORK_SEC set `>` when the turn that began at `turn` still runs, so short turns change no title. Returns
    whether there is a title to send."""
    sleep(WORK_SEC)
    with state_lock(folder, bridge) as taken:
        record = load(folder, bridge) if taken else None
        if record is None or record.get("turn") != turn:
            return False
        record["work"] = True
        record["mark"] = mark_of(record)
        save(folder, bridge, record)
    return record.get("set") != title_of(record)


# --- The hook ----------------------------------------------------------------------------------------------------

def event_of(hook_call, now):
    """The event a hook call brings, or None when it says nothing about a question."""
    name = hook_call.get("hook_event_name")
    if name == "UserPromptSubmit":
        text = owner_text(hook_call.get("prompt"))
        return None if text is None else {"k": "owner", "text": text, "at": now}
    if name == "Stop":
        text = str(hook_call.get("last_assistant_message") or "").strip()
        again = {"again": True} if hook_call.get("stop_hook_active") else {}
        return {"k": "reply", "text": text, "at": now, **again} if text else None
    if hook_call.get("tool_name") != "AskUserQuestion":
        return None
    if name == "PreToolUse":
        asks = (hook_call.get("tool_input") or {}).get("questions")
        return {"k": "ask", "n": len(asks) if isinstance(asks, list) and asks else 1, "at": now}
    if name == "PostToolUse":
        kind = result_kind(hook_call.get("tool_response"))
        return {"k": "owner", "text": "", "at": now} if kind == "message" else {"k": kind, "at": now}
    return None


def call_works(hook_call):
    """Whether a Stop call names a helper or command that still works."""
    tasks = hook_call.get("background_tasks")
    return any(isinstance(task, dict) and task.get("status") == "running" and task.get("type") != "monitor"
               and not standing_runs.task_stands(task) for task in (tasks if isinstance(tasks, list) else ()))


def goes_on(hook_call, job, path):
    """Whether a helper or command of the session still works at a Stop call: the call names it, or the job file does. The
    job file may not list a new one yet. A monitor may run for days and a server only stands (`standing_runs.py`), so
    neither is a sign."""
    tasks = hook_call.get("background_tasks")
    runs = [task for task in (tasks if isinstance(tasks, list) else ())
            if isinstance(task, dict) and task.get("status") == "running" and task.get("type") != "monitor"]
    if call_works(hook_call):
        return True
    if not job["tasks"] > 0:
        return False
    kinds = (job["data"].get("inFlight") or {}).get("kinds")
    if runs and isinstance(kinds, list) and not set(kinds) - {*NO_WORK, "local_bash"}:
        return False  # the commands the job file counts are the standing ones the call names
    return not standing_runs.only_stands(job["data"], path)


def on_start(hook_call, folder=None, now=None):
    """A session that wakes takes the app's title over as its own name, mark included, when it connects. So the title
    is made bare here, before that; the mark returns after WAKE_SEC. Returns whether the title was set."""
    session = str(hook_call.get("session_id") or "")
    if hook_call.get("source") != "resume" or not SAFE_ID.match(session):
        return False
    jobs = [job for job in read_jobs()[0] if session in job["ids"]]
    if not jobs:
        return False
    job = max(jobs, key=lambda found: found["updated"])
    folder, bridge = folder or root(), job["bridge"]
    record = load(folder, bridge) or {}
    stood = record.get("was", "") if record.get("set") is None else record["set"]
    if change(folder, bridge, woken=time.time() if now is None else now, set=None, was=stood,
              woke=title_log.mark_in(stood) or record.get("woke")) is None:
        return False  # it never had a mark
    call("PUT", bridge, {"title": job["name"]}, timeout=5)
    change(folder, bridge, set=job["name"])
    title_log.add(folder, job["name"], title_log.mark_in(stood), "", "сесія прокидається, позначка зараз повернеться")
    return True


def own_name(hook_call):
    """The bare name for a session that did take a marked title over, for the hook of a prompt to set; else None."""
    name = str(hook_call.get("session_title") or "").strip()
    return bare(name) or None if MARK_RE.match(name) and not name.startswith("(M) ") else None


def handle(hook_call, folder=None, start=start_sender, now=None):
    """Act on one hook call; returns what now stands in the brackets, or None when the call changes nothing."""
    import talk_state  # here: it imports this module
    session = str(hook_call.get("session_id") or "")
    if not SAFE_ID.match(session) or hook_call.get("agent_id"):  # a helper's own tool call
        return None
    now = time.time() if now is None else now
    name, event = hook_call.get("hook_event_name"), event_of(hook_call, now)
    if event is None and name not in ("UserPromptSubmit", "Stop"):
        return None
    jobs = [job for job in read_jobs()[0] if session in job["ids"]]
    if not jobs:
        return None
    job = max(jobs, key=lambda found: found["updated"])
    folder, bridge = folder or root(), job["bridge"]
    path = str(hook_call.get("transcript_path") or "") or transcript_of(job, {})
    turn = None
    with state_lock(folder, bridge) as taken:
        if not taken:
            return None
        record = load(folder, bridge) or earlier(folder, job)
        before = count_of(record)
        if event:
            if event["k"] == "owner":  # a new message hides, whatever time the transcript gives it
                record["shown"] = 0
            result = talk_state.read(path, record, job["name"], event)
            result.pop("kind", None)
            if result["lost"]:  # a hook may run before the transcript exists: only the regular check sets this sign
                result.pop("lost")
            record.update(result, transcript=str(path), seen=None)
        record.update(count_of(record), name=job["name"], job=job["job"])
        record.pop("implied", None)
        if record.get("held") and not held_prompt.stands(session, now):
            record.update(held=None, freed=now)
        changed = count_of(record) != before
        if name == "UserPromptSubmit":  # any prompt, another session's letter too, starts a turn
            record["turn"] = turn = now
            own, record["runs"] = event["text"] if event else None, []
            record["prompt"] = title_log.prompt_words(hook_call.get("prompt"), None if own is None else own_words(own))
            if changed and (record["hidden"] or not record["n"]):
                record["work"], turn = True, None  # the title changes now anyway: one change, not two
        elif name == "Stop":
            record.update(turn=None, work=goes_on(hook_call, job, path), broken=False)
            tasks = hook_call.get("background_tasks")
            record["runs"] = record["work"] and (title_log.named_runs(tasks if isinstance(tasks, list) else ())
                                                 or title_log.job_runs(job["data"])) or []
            if not record["work"]:
                show(record, now)
        else:  # a question with buttons: the session stands while it is open
            # His message typed in place of a button: the first seconds of the work, as after a prompt.
            record.update(turn=now if record["hidden"] else None, work=not record["buttons"])
        record["mark"] = mark_of(record)
        record.setdefault("set", None)
        save(folder, bridge, record)
    if record["set"] != title_of(record) and (name != "UserPromptSubmit" or changed):
        start(folder, bridge)
    if turn is not None and not record.get("work"):
        start(folder, bridge, turn)
    return record["mark"]


# --- The regular check -------------------------------------------------------------------------------------------

def is_broken(job, record, process, known, hold, now, awake=0.0):
    """Whether the session itself broke and cannot go on without the owner (the feature file, "When `(!?)` shows").
    awake = when the checks last began again: the time the PC was off does not count."""
    if process:
        error = record.get("error") or {}
        return error.get("kind") == "safeguards" or (
            error.get("kind") == "other" and process.get("status") not in BUSY and now - error["at"] >= BROKEN_SEC)
    if hold or job["state"] == "stopped":
        return False
    if job["state"] in CRASHED:
        return now - max(_epoch(job["updated"]), awake) >= BROKEN_SEC
    # A registered session is brought back by itself; one still down after BROKEN_SEC was not.
    return known and now - max(record["down"], awake) >= BROKEN_SEC


def is_working(job, record, process, now, young=False):
    """young = the turn just began or its reply is being written: the process entry may lag, so the sign stays."""
    if not process or record.get("buttons") or record.get("error") or record.get("held"):
        return False
    since = now - (process.get("statusUpdatedAt") or 0) / 1000
    if young or process.get("status") in BUSY and since < WORK_SEC:
        return bool(record.get("work") or record.get("hidden"))  # with a hidden number `>` does not wait
    return process.get("status") in BUSY or job["tasks"] > 0


def refresh(folder, job, now, process=None, known=False, hold=False, awake=0.0):
    """Recompute one session's stored count from its transcript alone, and its signs of work or a breakage; returns the
    record, or None when it is busy. process = its entry of `live_sessions`, None when it does not run; known = an
    active session of a lead's registry; hold = the watcher brings no session back now."""
    import talk_state  # here: it imports this module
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
        young = now - (record.get("turn") or 0) < WORK_SEC
        if not path:
            record["lost"] = bool(process) and now - job["created"] >= LAG_SEC  # a new session has none yet
        elif record.get("seen") != seen or "waits" not in record or "implied" in record or record.get("name") != job["name"]:
            # Also a record of an older version, and a session that got another name, so maybe another kind.
            result = talk_state.read(path, record, job["name"])
            at, kind = result.get("at", 0.0), result.pop("kind", None)
            hook_ahead = (record.get("event") and record["event"] != result.get("event")
                          and at <= record.get("at", 0) and now - record.get("at", 0) < LAG_SEC)
            being_written = kind == "reply" and now - at < FRESH_SEC
            young = young or being_written or kind == "owner" and now - at < WORK_SEC
            if not hook_ahead and not being_written:
                record.update(result, seen=None if result["lost"] else seen, transcript=path)  # lost: read again next time
        record.update(count_of(record), name=job["name"], job=job["job"])
        record.pop("implied", None)
        record.setdefault("set", None)
        start = held_prompt.since(process)  # before a standing server makes the entry idle below
        if (process and process.get("status") != "busy" and job["tasks"] > 0
                and standing_runs.only_stands(job["data"], path, now)):
            # Only a server or the like runs, so the session stands: its status is "shell" for that alone.
            job, process = dict(job, tasks=0), dict(process, status="idle")
        record["down"] = None if process or hold else record.get("down") or now
        held = start if start and now - start >= held_prompt.TITLE_SEC and not record.get("buttons") else None
        if held or record.get("held"):
            record.update(held=held, freed=None if held else now)
        record["work"] = is_working(job, record, process, now, young)
        # It stands with no word of questions. After an error of Claude the owner's answer is given: it stays hidden.
        if not (record["work"] or young or record.get("error") or record.get("held")):
            show(record, now)
        if not record["work"]:
            record["runs"] = []
        elif not record.get("runs") and not young and process.get("status") != "busy":
            record["runs"] = title_log.job_runs(job["data"], path)
        record["broken"] = is_broken(job, record, process, known, hold, now, awake)
        record["mark"] = mark_of(record)
        if json.dumps(record, sort_keys=True) != before:
            save(folder, job["bridge"], record)
        return record


def installed(folder, now):
    """When this check first ran here: a job that crashed before that is old news."""
    path = Path(folder) / "since"
    try:
        return float(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        path.write_text(str(now), encoding="utf-8")
        return now


def turned_on(folder, now):
    """When the checks last began again after a pause longer than AWAY_SEC (the PC or the watcher was off)."""
    path = Path(folder) / "own" / "awake.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
        last, awake = float(found["last"]), float(found["awake"])
    except (OSError, ValueError, KeyError, TypeError):
        last, awake = now, 0.0
    awake = now if now - last > AWAY_SEC else awake
    save(path.parent, path.stem, {"last": now, "awake": awake})
    return awake


def load_gone(folder):
    """{bridge id: its job's `updatedAt`} of the sessions the app has no longer or holds archived, so a crashed job
    with no state file is not asked about at every check."""
    try:
        found = json.loads((Path(folder) / "own" / "gone.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def mark_own(folder, others, jobs, now, left, out):
    """Title the sessions the owner started himself «(M) <name>», once each; a failed call is tried again at the next
    check. After that nothing here touches them. Returns the exit code."""
    path, code = Path(folder) / "own" / "marked.json", 0
    try:
        marked = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        marked = {}
    taken = {job["bridge"].split("_")[-1] for job in jobs}
    for data in others:
        bridge, name = str(data.get("bridgeSessionId") or ""), bare(data.get("name"))
        key = bridge.split("_")[-1]
        if not SAFE_ID.match(bridge) or not name or key in marked or key in taken or data.get("kind") == "bg":
            continue
        home = os.path.normcase(os.path.normpath(str(data.get("cwd") or ""))) == os.path.normcase(str(Path.home()))
        if home and data.get("entrypoint") == "sdk-cli":  # PC Service and what its server opened
            continue
        if data.get("nameSource") == "derived" and now - (data.get("startedAt") or 0) / 1000 < OWN_NAME_SEC:
            continue  # its real name may still come
        if left() <= 0:
            break
        try:
            real = call("GET", bridge, timeout=min(10, max(left(), 1)))
            old = (real.get("response_shape") or real).get("title") or ""
            new = "(M) " + (bare(old) or name)
            if new != old:
                call("PUT", bridge, {"title": new}, timeout=min(10, max(left(), 1)))
                out(f"TITLE {old or name} -> {new} {bridge}")
                title_log.add(folder, bare(new), title_log.mark_in(old), "M", "цю сесію відкрито вручну")
        except Gone:
            pass
        except Exception as exc:
            code = 1
            out(f"TITLE-FAILED {name} {bridge}: {type(exc).__name__}: {' '.join(str(exc).split())}")
            if stops_all(exc):
                break
            continue
        marked[key] = now
        path.parent.mkdir(parents=True, exist_ok=True)
        save(path.parent, path.stem, marked)
    return code


def sweep(folder=None, out=print):
    """The regular check (see the module doc). Returns the exit code."""
    started = time.monotonic()
    folder = Path(folder or root())

    def left():
        return SOFT_SEC - (time.monotonic() - started)

    with locked(folder, "sweep.lock") as taken:
        if not taken:
            return 0
        now, code, due = time.time(), 0, []
        since, hold = installed(folder, now), os.environ.get("DEV_KIT_HOLD") == "1"
        awake, gone = turned_on(folder, now), load_gone(folder)
        jobs, complete = read_jobs()
        live, others = live_sessions()
        known, names = registered(), {job["bridge"]: job["name"] for job in jobs}
        for job in jobs:
            bridge, process = job["bridge"], live.get(job["job"])
            stored = (folder / f"{bridge}.json").exists()
            if not process and not stored and not (job["state"] in CRASHED and _epoch(job["updated"]) >= since):
                continue
            if not stored and gone.get(bridge) == job["updated"]:  # nothing happened in it since the app lost it
                continue
            try:
                record = refresh(folder, job, now, process, any(sid in known for sid in job["ids"]), hold, awake)
            except OSError:  # a file that moved meanwhile: the next check
                record = None
            if record is None:
                continue
            right = record["set"] == title_of(record)
            # The title of an ended session is read first: an archived one must not be changed.
            verify = record["set"] is None or now - (record.get("checked") or 0) >= CHECK_SEC or not (right or process)
            if verify or not right:
                due.append((right, record.get("tried") or 0, bridge, verify))
        if complete:
            bridges = {job["bridge"] for job in jobs}
            for path in folder.glob("*.json"):
                try:
                    fresh = now - path.stat().st_mtime < 60  # its job may be newer than the list read above
                except OSError:
                    continue
                if path.stem not in bridges and not fresh:
                    remove(folder, path.stem)
        # Wrong titles first, then the one tried longest ago, so one that keeps failing does not hold up the others.
        for _right, _tried, bridge, verify in sorted(due):
            if left() <= 0:
                break
            try:
                if change(folder, bridge, tried=time.time()) is None:
                    continue
                done = put_title(folder, bridge, verify, wait=0.5, timeout=min(10, max(left(), 1)))
                if done:
                    out(f"TITLE {done[0]} -> {done[1]} {bridge}")
            except Gone:
                remove(folder, bridge)
                updated = {job["bridge"]: job["updated"] for job in jobs}
                gone = {key: at for key, at in {**gone, bridge: updated[bridge]}.items() if key in updated}
                save(folder / "own", "gone", gone)
            except Busy:  # its sender sets the newest title itself
                continue
            except Exception as exc:
                code = 1
                out(f"TITLE-FAILED {names[bridge]} {bridge}: {type(exc).__name__}: {' '.join(str(exc).split())}")
                if stops_all(exc):
                    return code
        if complete:  # else a session that looks like the owner's own may have a job
            code = mark_own(folder, others, jobs, now, left, out) or code
        return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sweep", help="recompute every mark and repair the titles that differ")
    sender = sub.add_parser("send", help="set the wanted title of one session, with retries")
    sender.add_argument("--bridge", required=True)
    sender.add_argument("--folder", default=None)
    sender.add_argument("--turn", type=float, default=None, help="first wait whether the turn that began then lasts")
    args = parser.parse_args(argv)
    if args.command == "send":
        if not SAFE_ID.match(args.bridge):
            return 2
        folder = Path(args.folder) if args.folder else root()
        if args.turn is not None and not mark_work(folder, args.bridge, args.turn):
            return 0
        return 0 if send(folder, args.bridge) else 1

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
        with contextlib.suppress(Exception):  # it must not fail the titles; its own result stands in its state file
            import old_chats
            old_chats.tick()
        guard.cancel()


if __name__ == "__main__":
    sys.exit(main())
