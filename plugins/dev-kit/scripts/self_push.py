"""The self-push of a «Discuss:», «Design:» or «Interaction:» session: pushes to the owner while he does not answer.

When (docs/features/fewer-pushes.md, owner 2026-12-11; the moments: `push_schedule.py`):
- a quiet talk (the default): 5 hours after its last activity, then about daily, until the owner writes, the talk
  ends, or he says plainly he wants no pushes for it (`off`);
- a critical talk (the Lead marks it with `mark --critical on`: another session or project stands until its result):
  40 minutes after, then 5 hours after, then daily. The mark may be set or taken off at any point.

The hook `hooks/self-push.py` arms and clears the wait, so the session makes no tool calls for it:
- Stop in a session whose title starts with a talk prefix (`session_titles.TALK_PREFIXES`) arms the wait (`since` =
  now), unless a push of this wait was already sent (the session's own reply to the wake is no activity) or its
  pushes are off. When no waiter process of the session is alive, the hook starts one, detached.
- Stop also keeps the question the reply ends with (`question_of`), so the push names what waits; a later reply with no
  question (a push line, a no-change line) keeps the earlier one, and the owner's message drops it.
- A talk with no question open to the owner (`talk_state.py`, the check the title uses too) has no wait, so no push comes; its
  first Stop with a question arms a new one. A question he postponed («(0)») keeps its pushes while nothing else is awaited.
- A talk whose reply says that the session works on (a grey line with the time left under its dot lines, or the older
  count line «Працюю далі, коли зможеш (N)», agent-kit's rules) has no wait either, nor while a later reply has no count line and the Stop call still names its work (`works` in the
  record); its first other Stop arms one, with the question kept. So has one that says nothing waits («(0)») while its helper works.
- While the session stands on a permission prompt (`held_prompt.py`), its due push waits: the watcher pushes for that prompt.
- UserPromptSubmit of an owner message clears the wait (the marks stay). A message of another session and the
  self-push wake itself are not the owner's and leave it as it is.
- The waiter (`self_push.py wait --session <id>`) sleeps until the next push moment, reads the record again and, when
  a push is due that was not sent, records it and sends the session one message by a one-shot `claude -p` (the
  sender of the watcher's `Send-Wake`): the session then calls PushNotification once. A cleared wait or pushes turned
  off end the waiter, and so does a failed send (the session is gone; its next Stop starts a new waiter).

Commands: `wait --session <id>` (the waiter); `mark (--session <id> | --name <title>) --critical on|off [--by <who
waits>]` (the Lead; by name also before the talk's first reply); `off (--session <id> | --name <title>)` (the session, on the owner's plain «no pushes»).
By name, `mark` and `off` change every record of that title: one talk may hold several ids. Its id changes after a
resume with `/clear` (the custom compact), and the hook may get either the old or the new id
(`plugins/dev-kit/claude-facts.md`, "A resume with `/clear` as its prompt ..."). So the first Stop under a new id takes
over every record of the same title (its marks, «off» and wait) and deletes them, and an owner message clears the wait
of every record of the session's title. Pushes reach the session by its name anyway, so one title is one talk.
State: one json file per session, `<root>/self-push/<session id>.json` = {"name", "since" (epoch s or null), "sent"
(pushes sent in this wait), "waiter" (pid), "critical" (bool), "by" (who waits, text), "off" (bool),
"question" (text), "talk" (the last result of `talk_state.read`: the count fields and "waits")}; `<root>` is env
DEV_KIT_STATE_DIR if set, else `~/.claude/dev-kit`. No model call except the sender.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autostart  # noqa: E402
import compact_pause  # noqa: E402
import held_prompt  # noqa: E402
import push_schedule  # noqa: E402
import session_titles  # noqa: E402
import talk_state  # noqa: E402
import title_count  # noqa: E402

RECHECK_SEC = 600  # the waiter reads the record at least this often (a mark may change the moments)
MARKER = "[SELF-PUSH]"  # the start of the wake text; the clear hook leaves a prompt with it alone
PEER_PREFIX = "Another Claude session sent a message"  # how a message of another session reaches a session
SEND_WAIT_SEC = 60  # a sender still running after this is stopped
QUESTION_CHARS = 110  # with the label and the time the push stays under 200 characters
PUSH_CHARS = 200  # a push text stays under this
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,100}$")
CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def root():
    base = os.environ.get("DEV_KIT_STATE_DIR")
    return (Path(base) if base else Path.home() / ".claude" / "dev-kit") / "self-push"


def path_of(folder, session_id):
    return Path(folder) / f"{session_id}.json"


def load(folder, session_id):
    try:
        return json.loads(path_of(folder, session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(folder, session_id, record):
    Path(folder).mkdir(parents=True, exist_ok=True)
    target = path_of(folder, session_id)
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, target)


def pid_alive(pid):
    """Whether a process with this pid runs now (Windows: OpenProcess and its exit code; never os.kill there)."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def session_title(transcript):
    """The latest custom title or agent name in a transcript file, without marks ('' when unreadable)."""
    title = ""
    try:
        with open(transcript, encoding="utf-8") as handle:
            for line in handle:
                if '"custom-title"' not in line and '"agentName"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if entry.get("type") == "custom-title":
                    title = str(entry.get("customTitle") or title)
                elif entry.get("agentName"):
                    title = str(entry.get("agentName") or title)
    except OSError:
        return ""
    return session_titles.bare(title)


def is_discussion(title):
    return title.startswith(session_titles.TALK_PREFIXES)


def pending_id(name):
    """The record id of a mark the Lead set by name before the talk's first reply."""
    return "pending-" + hashlib.sha1(str(name).encode("utf-8")).hexdigest()[:16]


def named(folder, name):
    """The ids of every record whose title is `name`, the pending one included, oldest change first."""
    found = []
    if not name:
        return found
    for path in Path(folder).glob("*.json"):
        try:
            if json.loads(path.read_text(encoding="utf-8")).get("name") == name:
                found.append((path.stat().st_mtime, path.stem))
        except (OSError, ValueError, AttributeError):
            continue
    pending = pending_id(name)
    if path_of(folder, pending).exists() and all(sid != pending for _time, sid in found):
        found.append((0, pending))
    return [sid for _time, sid in sorted(found)]


def take_over(folder, session_id, name):
    """The record for a new id of a talk: the latest of its title's other records (a mark set by name at launch, or
    the record under its id before a `/clear` resume), «off» if any was off. The old records are deleted."""
    record = {}
    off = False
    for other in named(folder, name):
        if other == session_id:
            continue
        old = load(folder, other) or {}
        off = off or bool(old.get("off"))
        if "critical" not in old and "critical" in record:  # a mark set on an older record stays
            old.update(critical=record["critical"], by=record.get("by", ""))
        record = old
        try:
            path_of(folder, other).unlink()
        except OSError:
            pass
    if off:
        record["off"] = True
    record.pop("waiter", None)  # an old record's waiter ends when it finds its record gone; this id needs its own
    return record


def _plain(line):
    """A chat line as push text: no list number, Markdown or closing bracket example; cut at a word when long."""
    text = re.sub(r"^\d+\.\s+", "", line.strip())
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*|`|<[^>]*>", "", text)
    text = re.sub(r"\?\s*\([^()]*\)$", "?", " ".join(text.split()))
    if len(text) > QUESTION_CHARS:
        text = text[:QUESTION_CHARS].rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."
    return text


def question_of(message):
    """What a reply asks the owner, as one short line: the topic and the question of its first dot line, the first item
    of its question block, else its last request to act; '' when it has none. The number of questions stands in the
    push's title (`title_count.py`)."""
    for item in title_count.question_count.dots(message):
        if item.texts:
            return _plain(title_count.question_count.brief(item) or item.texts[0])
    found, _more = title_count.asked(message)
    return _plain(found[0]) if found else ""


def asks_nothing(record, name, transcript, event):
    """Whether the talk waits for something else now or asks the owner nothing; keeps what the check needs next time in the record. A check that
    fails says no: a talk must not go silent by an error."""
    try:
        found = talk_state.read(transcript, record.get("talk") or {}, name, event)
        record["talk"] = {key: found[key] for key in (*title_count.FIELDS, "waits")}
        postponed = title_count.question_count.count_line((event or {}).get("text"))
        return found["state"] == talk_state.OTHER or (found["state"] == talk_state.NOTHING and not postponed)
    except Exception:
        return False


def works_on(event, before=False, working=False):
    """Whether the session's own work goes on beside its question: the reply's count line says so; or the work runs and the
    line counts nothing («(0)»), or there is none and the reply `before` said so."""
    line = title_count.question_count.count_line((event or {}).get("text"))
    return line.works or bool(working and not line.n) if line else bool(before and working)


def arm(folder, session_id, name, now, alive=pid_alive, question="", transcript=None, event=None, working=False):
    """Arm the wait at `now`. Returns whether a waiter must be started (none alive); False when pushes are off. With the
    transcript (and the Stop call's event of `title_count.event_of`), a talk that asks him nothing gets no wait,
    and the one that stood ends."""
    record = load(folder, session_id)
    if record is None:  # the first reply, or a new id after a `/clear` resume: take over the records of this title
        record = take_over(folder, session_id, name)
    record["name"] = name
    if record.get("off"):
        save(folder, session_id, record)  # a record just taken over exists nowhere else
        return False
    if transcript and asks_nothing(record, name, transcript, event):
        record.update(since=None, sent=0)
        record.pop("question", None)
        save(folder, session_id, record)
        return False
    record["works"] = works_on(event, record.get("works"), working)
    if record["works"]:
        record.update(since=None, sent=0)
        if question:
            record["question"] = question
        save(folder, session_id, record)
        return False
    paused = compact_pause.is_paused(session_id, now, Path(folder).parent)  # the turn that paused it is no activity
    if not (record.get("since") and (record.get("sent") or paused)):
        record.update(since=now, sent=0)
    if question:
        record["question"] = question
    save(folder, session_id, record)
    return not alive(record.get("waiter"))


def set_waiter(folder, session_id, pid):
    record = load(folder, session_id)
    if record is not None:
        record["waiter"] = pid
        save(folder, session_id, record)


def is_owner_prompt(prompt):
    text = str(prompt or "").lstrip()
    return not (text.startswith((MARKER, PEER_PREFIX, "<cross-session-message")) or MARKER in text[:400])


def clear(folder, session_id, name="", answers=True):
    """The owner wrote: no wait stands for the session's record nor any record of its title; the Lead's mark and the
    owner's «off» stay. answers = False for a script's prompt (a custom compact): the talk may still wait for another
    session. Returns whether any record was cleared."""
    cleared = False
    for sid in dict.fromkeys([session_id] + named(folder, name)):
        record = load(folder, sid)
        if record is None:
            continue
        record.update(since=None, sent=0)
        record.pop("question", None)
        if answers and isinstance(record.get("talk"), dict):
            record["talk"]["waits"] = []
        save(folder, sid, record)
        cleared = True
    return cleared


def next_push(record, now, seed=""):
    """('gone', 0, 0) for no wait or pushes off; ('due', number, 0) for a push not sent yet; else ('wait', 0,
    seconds to the next moment)."""
    if not record or record.get("off") or not record.get("since"):
        return "gone", 0, 0
    since = float(record["since"])
    urgent = bool(record.get("critical"))
    number, _moment = push_schedule.latest_due(since, urgent, now, seed)
    if number > int(record.get("sent") or 0):
        return "due", number, 0
    for index, due in enumerate(push_schedule.due_times(since, urgent, seed), start=1):
        if index > number:
            return "wait", 0, max(due - now, 1)
    return "gone", 0, 0


def push_body(record, number, now):
    """The push text in agent-kit's line template without bold: «Чекаю на тебе: <what is needed> (<how long>)».
    What is needed is the session's own question when its reply had one."""
    question = record.get("question")
    waited = push_schedule.waited_text(now - float(record.get("since") or now))
    if record.get("critical") and record.get("by"):
        if question:
            return f"Чекаю на тебе: {question} ({waited}, чекає {record['by'][:40]})"
        return f"Чекаю на тебе: на мене чекає {record['by']} ({waited})"
    if number >= (3 if record.get("critical") else 2):  # the daily ones
        if question:
            return f"Чекаю на тебе: {question} ({waited}, закінчи або вимкни пуші)"
        return f"Чекаю на тебе: закінчи або вимкни пуші ({waited})"
    return f"Чекаю на тебе: {question or 'відповідь'} ({waited})"


def push_line(record, name, now):
    """The due push of a paused talk as the Lead sends it: one line under PUSH_CHARS, with no ` | ` and no long dash."""
    def clean(text):
        return " ".join(re.sub("[\u2013\u2014]", "-", str(text)).replace("|", "/").split())

    def cut(text, room):
        return text if len(text) <= room else text[:room - 3].rstrip(" ,;:-") + "..."

    tail = f" ({push_schedule.waited_text(now - float(record['since']))})"
    head = f"Чекає на тебе: «{cut(clean(name), 70)}» - "
    return head + cut(clean(record.get("question") or "") or "відповідь", PUSH_CHARS - 1 - len(head) - len(tail)) + tail


def pause_push(name, ids, now, folder=None):
    """The ready push text of a talk that stands paused (any of its `ids`) with its wait on the owner standing, else ''.
    The push counts as sent: the waiter does not send it again after the pause."""
    folder = Path(folder or root())
    if not is_discussion(name):
        return ""
    marker = next(filter(None, (compact_pause.find(sid, folder.parent) for sid in ids)), None)
    if not marker or compact_pause.state_of(marker[1]) != "paused":
        return ""
    for sid in dict.fromkeys([*ids, marker[1].get("session"), *reversed(named(folder, name))]):
        record = load(folder, sid) if sid else None
        if not record:
            continue
        if record.get("off") or not record.get("since"):
            return ""
        number = push_schedule.latest_due(float(record["since"]), bool(record.get("critical")), now, sid)[0]
        if max(number, 1) > int(record.get("sent") or 0):
            record["sent"] = max(number, 1)
            save(folder, sid, record)
        return push_line(record, name, now)
    return ""


def wake_text(name, body="Чекаю на тебе: відповідь (40 хв)"):
    grey = title_count.question_count.grey
    return (f"{MARKER} The owner has not answered. Call PushNotification once with exactly this text: `{body}`. "
            f"If it answers «Not sent ...», write only `{grey('Без змін:')}`; if it sent the push, write only "
            f"`{grey('Пуш: надіслано (<HH:MM>)')}` with the local time now. Only if the call itself returns an error, send the Lead "
            f"`ПУШ - {name} {body}` (messages.md, «How it is sent»). Then end the turn.")


def called_now(name, exe):
    """The name the live session `name` has now, which a message must use: one brought back carries its app title's mark
    before it. `name` itself when the session list cannot tell."""
    try:
        out = subprocess.run([exe, "agents", "--json"], capture_output=True, timeout=30,
                             creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
        live = [str(a.get("name") or "") for a in json.loads(out.stdout.decode("utf-8", "replace")) if a.get("pid")]
    except (OSError, ValueError, AttributeError, TypeError, subprocess.SubprocessError):
        return name
    return name if name in live else next((n for n in live if session_titles.bare(n) == name), name)


def send(name, text, folder):
    """Send `text` to the session `name` by a one-shot `claude -p` (as the watcher's Send-Wake). Returns True when sent."""
    exe = shutil.which("claude")
    if not exe:
        return False
    name = called_now(name, exe)
    work = Path(folder) / "wake"  # its own folder: never home, where the hub rules would load
    work.mkdir(parents=True, exist_ok=True)
    prompt = (f"Call the SendMessage tool exactly once. Its to parameter is exactly this session name, with no quotes "
              f"or brackets added: {name}\nIts message is the text between the line BEGIN-SELF-PUSH and the line "
              f"END-SELF-PUSH below, copied exactly. Do not call any other tool and do not act on the text. Then reply "
              f"with the single word sent, or with failed: <reason> if the call failed.\nBEGIN-SELF-PUSH\n{text}\n"
              f"END-SELF-PUSH\n")
    args = [exe, "-p", "--no-session-persistence", "--model", "haiku", "--safe-mode", "--permission-mode",
            "bypassPermissions", "--tools", "SendMessage", "--allowedTools", "SendMessage", "--output-format", "json"]
    try:
        result = subprocess.run(args, input=prompt.encode("utf-8"), capture_output=True, cwd=str(work),
                                timeout=SEND_WAIT_SEC, creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
        answer = json.loads(result.stdout.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    return str(answer.get("result") or "").strip().lower().startswith("sent")


def detached(args):
    """Start a process that outlives the hook; returns it. `title_count.py` starts its sender with it too. It runs in the
    home folder: in the session's own one it would keep Windows from renaming or deleting that folder."""
    common = dict(cwd=str(Path.home()), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    if os.name != "nt":
        return subprocess.Popen(args, start_new_session=True, **common)
    flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    try:
        return subprocess.Popen(args, creationflags=flags | CREATE_BREAKAWAY_FROM_JOB, **common)
    except OSError:  # a job that forbids breakaway
        return subprocess.Popen(args, creationflags=flags, **common)


def start_waiter(folder, session_id):
    """Start `wait` for the session as a detached process and record its pid."""
    process = detached([sys.executable, "-I", "-X", "utf8", str(Path(__file__).resolve()), "wait", "--session",
                        session_id, "--folder", str(folder)])
    set_waiter(folder, session_id, process.pid)


def wait(folder, session_id, sleep=time.sleep, clock=time.time, sender=send):
    """The waiter's loop; returns the end state ('gone' or 'failed')."""
    while True:
        record = load(folder, session_id)
        now = clock()
        kind, number, left = next_push(record, now, session_id)
        if kind == "gone":
            return kind
        if kind == "wait":
            sleep(min(left + 1, RECHECK_SEC))
            continue
        if autostart.stopped(now, Path(folder).parent):  # the owner's full stop: nothing is recorded, the push goes once the stop ends
            sleep(RECHECK_SEC)
            continue
        # A paused session is not woken for its own push: the Lead sends it (`pause_push`), or it goes after the pause.
        if compact_pause.is_paused(session_id, now, Path(folder).parent) and not compact_pause.is_off(Path(folder).parent):
            sleep(RECHECK_SEC)
            continue
        if held_prompt.stands(session_id, time.time()):
            sleep(RECHECK_SEC)
            continue
        if not path_of(folder, session_id).exists():  # a new id of the talk took the record over: its waiter pushes
            return "gone"
        record["sent"] = number
        save(folder, session_id, record)
        name = record.get("name") or ""
        if not sender(name, wake_text(name, push_body(record, number, now)), folder):
            return "failed"


def find(folder, session_id=None, name=None):
    """The ids of the records to change: the one given, else every record of the exact title, else the pending id
    that a mark by name before the talk's first reply goes to."""
    if session_id:
        return [session_id]
    return named(folder, name) or [pending_id(name)]


def update(folder, session_id, name=None, **fields):
    record = load(folder, session_id) or {}
    if name and not record.get("name"):
        record["name"] = name
    record.update(fields)
    save(folder, session_id, record)
    return record


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # a session name is Cyrillic, a pipe on Windows is not UTF-8
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("wait", help="sleep until a push of a session is due, then wake it, while the wait stands")
    run.add_argument("--session", required=True)
    run.add_argument("--folder", default=None)
    mark = sub.add_parser("mark", help="the Lead marks a talk critical (someone stands until its result) or quiet")
    off = sub.add_parser("off", help="turn the pushes of a talk off (the owner said plainly he wants none)")
    for command in (mark, off):
        command.add_argument("--session", default=None)
        command.add_argument("--name", default=None)
        command.add_argument("--folder", default=None)
    mark.add_argument("--critical", choices=("on", "off"), required=True)
    mark.add_argument("--by", default="", help="who stands until the result, e.g. «L: Job»")
    args = parser.parse_args(argv)
    folder = Path(args.folder) if args.folder else root()
    if args.command == "wait":
        wait(folder, args.session)
        return 0
    if not (args.session or args.name):
        print("dev-kit-self-push: give --session or --name", file=sys.stderr)
        return 1
    ids = find(folder, args.session, args.name)
    if not all(SAFE_ID.match(sid) for sid in ids):
        print("dev-kit-self-push: bad --session", file=sys.stderr)
        return 2
    label = f"{args.name or args.session} ({len(ids)} record{'s' if len(ids) > 1 else ''})"
    if args.command == "off":
        for session_id in ids:
            update(folder, session_id, args.name, off=True)
        print(f"pushes off: {label}")
        return 0
    critical = args.critical == "on"
    for session_id in ids:
        record = load(folder, session_id) or {}
        sent = 0
        if record.get("since"):  # the new schedule's pushes already past count as sent: no burst, no skip
            sent = push_schedule.latest_due(float(record["since"]), critical, time.time(), session_id)[0]
        update(folder, session_id, args.name, critical=critical, by=args.by.strip() if critical else "", sent=sent)
    print(f"marked {'critical' if critical else 'quiet'}: {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
