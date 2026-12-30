"""The session mailbox (docs/tech/project-lead.md, "Mailbox"): the letters a session
leaves for another one instead of a SendMessage, which the watcher delivers when the receiver is not in a talk
with the owner. The commands are `dev-kit-sessions mail ...` (sessions.py); this module holds the storage and the pure
logic, with the time passed in.

Storage: `<project state folder>/mail/<receiver session id>/<letter id>.json`, one file per letter, so two senders
never clash. Letter id `<UTC yyyymmddHHMMSS>-<4 hex>`. Fields: id, sent (ISO local time with offset), from, from_id,
to, to_id, kind, text, wait_min (null: until the talk ends), why, and quiet (true: a script's letter that wakes nobody). A read or delivered letter moves to
`mail/<id>/done/` with a `done` time and is deleted KEEP_DAYS after it. `<project state folder>/mail-late.json` keeps
the reason last shown to each sender whose ГОТОВО is not merged (`mail late`)."""
import json
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

import message_kinds
import session_titles

MAIL = "mail"
DONE = "done"
REGISTRY = "sessions.json"
HANDOFF = "handoff.json"
KEEP_DAYS = 14  # a done letter is kept this long, so readers (the retro, the answers relay) can find it
SIZE_CAP = 1400  # characters of the delivery text; above it the letters are listed and read with `mail read`
SHORT_WAIT = 3  # minutes: a letter that can wait no longer goes during a talk too
TALK_OWNER_MINUTES = 30  # an owner message older than this, with no reply after it, is no talk any more
TALK_AFTER_REPLY = 20  # seconds a talk stays on after the session's reply to the owner
READY = "ГОТОВО"  # a finished-work letter: never held by a talk
PROGRESS = message_kinds.PROGRESS
LATE_MIN = 5  # minutes after a ГОТОВО with its sender still active before the watcher tells the sender why
LATE = "mail-late.json"  # {sender session id: "<letter id>|<reason key>"} of the reason last shown (`mail late`)
LATE_HEAD = "PC Service, причина затримки злиття - покажи власнику один рядок: "
NOT_MERGING = re.compile(r"^\s*ВКАЗІВКА\b")  # the Lead's answer to a ГОТОВО it does not merge (or a send-back)
PREVIEW = 80  # characters of a letter in the list form
LETTER_ID = re.compile(r"^\d{14}-[0-9a-f]{4}$")
FOLDER_ID = re.compile(r"^[0-9A-Za-z-]+$")
INTERRUPTED = "[Request interrupted by user"  # the app's own row for a turn he stopped, not his words
PICTURE = "[a picture with no text]"
READ_HINT = "Read them whole: dev-kit-sessions mail read"


def letter_id(at, token=None):
    """`<UTC yyyymmddHHMMSS>-<4 hex>` of epoch `at`."""
    stamp = datetime.fromtimestamp(at, timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"{stamp}-{token or secrets.token_hex(2)}"


def iso(at):
    return datetime.fromtimestamp(at).astimezone().isoformat(timespec="seconds")


def epoch(value):
    """Epoch seconds of an ISO time (`Z` allowed), else None."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def mail_dir(state_dir):
    return Path(state_dir) / MAIL


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temp, path)


def _read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("id") else None


def registry(state_dir):
    """The registry records of the state folder; [] when the file is missing. ValueError/OSError when unreadable."""
    path = Path(state_dir) / REGISTRY
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list):
        raise ValueError(f"{path} is not a list of records")
    return [record for record in data if isinstance(record, dict)]


def registry_session(name, records):
    """The active non-owner registry record with this name (a mark before it aside), else None."""
    name = session_titles.bare(name)
    return next((record for record in records if record.get("name") == name and record.get("status") == "active"
                 and not record.get("owner")), None)


def is_lead(name):
    return isinstance(name, str) and session_titles.bare(name).startswith(session_titles.LEAD_PREFIXES)


def wakeable(name, state_dir):
    """Whether the watcher can wake the receiver, so its letters go through the mailbox: a lead title, or the name
    of an active non-owner record of the registry of the state folder. Raises when the registry cannot be read."""
    if is_lead(name):
        return True
    return registry_session(name, registry(state_dir)) is not None


def new_letter(at, sender, sender_id, to, to_id, kind, text, wait_min=None, why=None, token=None):
    return {"id": letter_id(at, token), "sent": iso(at), "from": sender, "from_id": sender_id, "to": to,
            "to_id": to_id, "kind": kind, "text": text, "wait_min": wait_min, "why": why}


def store(state_dir, letter):
    """Write a letter into its receiver's folder; the path."""
    path = mail_dir(state_dir) / letter["to_id"] / f"{letter['id']}.json"
    _write(path, letter)
    return path


def folders(state_dir):
    """{receiver id: [letters, oldest first]} of the letters still waiting."""
    found = {}
    root = mail_dir(state_dir)
    if not root.is_dir():
        return found
    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or not FOLDER_ID.match(folder.name):
            continue
        letters = [letter for letter in (_read(path) for path in sorted(folder.glob("*.json"))) if letter]
        if letters:
            found[folder.name] = sorted(letters, key=lambda letter: letter["id"])
    return found


def pending_ids(state_dir):
    return [letter["id"] for letters in folders(state_dir).values() for letter in letters]


def done(state_dir, ids, at):
    """Move the letters with these ids to their folder's `done/` with a `done` time; missing ones are ignored. The
    ids moved."""
    wanted, moved = set(ids), []
    root = mail_dir(state_dir)
    if not root.is_dir() or not wanted:
        return moved
    for folder in root.iterdir():
        if not folder.is_dir():
            continue
        for path in folder.glob("*.json"):
            if path.stem not in wanted:
                continue
            letter = _read(path)
            if letter is None:
                continue
            letter["done"] = iso(at)
            _write(folder / DONE / path.name, letter)
            try:
                path.unlink()
            except OSError:
                continue
            moved.append(letter["id"])
    return moved


def cleanup(state_dir, at):
    """Delete done letters older than KEEP_DAYS (by their `done` time, else the file time) and empty folders."""
    root = mail_dir(state_dir)
    if not root.is_dir():
        return
    limit = at - KEEP_DAYS * 86400
    for folder in root.iterdir():
        if not folder.is_dir():
            continue
        for path in (folder / DONE).glob("*.json"):
            letter = _read(path)
            stamp = epoch(letter.get("done")) if letter else None
            try:
                if (stamp if stamp is not None else path.stat().st_mtime) < limit:
                    path.unlink()
            except OSError:
                pass
        for empty in (folder / DONE, folder):
            try:
                empty.rmdir()  # only when empty
            except OSError:
                pass


def rekeys(waiting, live):
    """{old id: new id} for letter folders whose receiver id is no longer live but whose letters name a receiver that is
    live under one other id. waiting: {id: [letters]}; live: [(name, session id)] of the live leads and registry
    sessions. A name live more than once is not guessed."""
    live_ids = {session_id for _, session_id in live}
    by_name = {}
    for name, session_id in live:
        by_name.setdefault(name, set()).add(session_id)
    moves = {}
    for old, letters in waiting.items():
        if old in live_ids:
            continue
        names = {letter.get("to") for letter in letters}
        if len(names) != 1:
            continue
        ids = by_name.get(names.pop(), set())
        if len(ids) == 1:
            moves[old] = next(iter(ids))
    return moves


def rekey(state_dir, old, new):
    """Move the waiting letters of folder `old` to folder `new` (their to_id follows)."""
    source = mail_dir(state_dir) / old
    for path in sorted(source.glob("*.json")):
        letter = _read(path)
        if letter is None:
            continue
        letter["to_id"] = new
        _write(mail_dir(state_dir) / new / path.name, letter)
        path.unlink()


def handoff_saved(state_dir, name, ids, paused=False):
    """Whether a handoff marker (saved or go) stands for the receiver: the lead's `handoff.json` for a lead title, else
    `handoff-<id>.json` for any of its ids. An unreadable marker counts as none, and so does a paused one
    (compact_pause.py: a letter must wake that session) unless `paused` is given."""
    files = [HANDOFF] if is_lead(name) else [f"handoff-{i}.json" for i in ids if i and FOLDER_ID.match(i)]
    for file in files:
        try:
            data = json.loads((Path(state_dir) / file).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("file"), str) and (paused or data.get("paused") is not True):
            return True
    return False


def _content_text(content):
    """The text of a message's content (a string or a list of parts), PICTURE for one of only pictures."""
    if isinstance(content, list):
        parts = [part for part in content if isinstance(part, dict)]
        text = "\n".join(str(part.get("text") or "") for part in parts if part.get("type") == "text").strip()
        return text or (PICTURE if any(part.get("type") == "image" for part in parts) else "")
    return content.strip() if isinstance(content, str) else ""


def _owner_text(entry):
    """The text of an owner message (not a peer, meta note, tool result or bare slash command), else ''. An owner
    message typed while the session is mid-turn is only an `attachment` entry of type `queued_command`, mode `prompt`,
    origin kind `human`, with the text in `attachment.prompt`: a string, or a list of parts as in a usual message."""
    if entry.get("type") == "attachment":
        item = entry.get("attachment") or {}
        origin = item.get("origin") or entry.get("origin") or {}
        if (item.get("type") != "queued_command" or item.get("commandMode") != "prompt"
                or origin.get("kind") != "human"):
            return ""
        return _content_text(item.get("prompt"))
    if entry.get("type") != "user" or entry.get("isMeta"):
        return ""
    if (entry.get("origin") or {}).get("kind") not in (None, "human"):
        return ""
    content = _content_text((entry.get("message") or {}).get("content"))
    if content.startswith(INTERRUPTED):
        return ""
    if content.startswith("<"):
        found = re.search(r"<command-args>(.*?)</command-args>", content, re.S)
        content = found.group(1).strip() if found else ""
    return content


def _has(entry, kind):
    content = (entry.get("message") or {}).get("content")
    return isinstance(content, list) and any(isinstance(part, dict) and part.get("type") == kind for part in content)


def _reply_text(entry):
    message = entry.get("message") or {}
    if message.get("model") == "<synthetic>":
        return ""
    content = message.get("content")
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content
                            if isinstance(part, dict) and part.get("type") == "text")
    return content.strip() if isinstance(content, str) else ""


def _entries(source, limit):
    """Transcript entries newest first: a path is read whole, an iterable is taken as already newest first."""
    if isinstance(source, (str, Path)):
        rows = []
        with open(source, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if isinstance(entry, dict) and entry.get("type") in ("assistant", "user", "attachment"):
                    rows.append(entry)
        source = reversed(rows)
    for scanned, entry in enumerate(source):
        if scanned >= limit:
            return
        yield entry


def owner_last(source, limit=2000):
    """(sent, first_final) of the owner's last message: its epoch and the epoch of the first final reply after it (None
    when the turn answering it has not ended); (None, None) when no owner message is found. A final reply is an
    assistant text entry not followed by a tool call or a tool result (the end of a turn). `source` is a transcript
    path or its entries newest first."""
    first_final = None  # epoch of the oldest final reply seen after the owner's message (the walk goes back in time)
    later = None  # the entry that comes after the current one in time
    for entry in _entries(source, limit):
        if entry.get("isSidechain") or (entry.get("type") == "attachment" and not _owner_text(entry)):
            continue  # other attachments are not turn boundaries
        if entry.get("type") == "assistant":
            ends_turn = later is None or (later.get("type") == "user" and not _has(later, "tool_result"))
            if ends_turn and _reply_text(entry) and not _has(entry, "tool_use"):
                first_final = epoch(entry.get("timestamp"))
        elif _owner_text(entry):
            return epoch(entry.get("timestamp")), first_final
        later = entry
    return None, None


def talk_end(source, at, limit=2000):
    """When the talk with the owner ends (epoch, later than `at`), else None (no talk): the owner's last message is
    younger than TALK_OWNER_MINUTES and has no final reply after it (ends TALK_OWNER_MINUTES after it, unless the reply
    comes first), or the first final reply after it is younger than TALK_AFTER_REPLY seconds."""
    sent, first_final = owner_last(source, limit)
    if sent is None or at - sent >= TALK_OWNER_MINUTES * 60:
        return None
    end = sent + TALK_OWNER_MINUTES * 60 if first_final is None else first_final + TALK_AFTER_REPLY
    return end if end > at else None


def talk(source, at, limit=2000):
    """Whether the session is in a talk with the owner (see talk_end)."""
    return talk_end(source, at, limit) is not None


def answering_owner(source, at, limit=2000):
    """The epoch of the owner's last message when the turn answering it still runs (no final reply after it yet) and it
    is younger than TALK_OWNER_MINUTES, else None."""
    sent, first_final = owner_last(source, limit)
    if sent is None or first_final is not None or at - sent >= TALK_OWNER_MINUTES * 60:
        return None
    return sent


def turn_start(source, limit=2000):
    """The epoch of the message that started the session's current turn: its last user entry that is no tool result
    (an owner or a peer message), else None."""
    for entry in _entries(source, limit):
        if entry.get("isSidechain"):
            continue
        if entry.get("type") == "user" and not _has(entry, "tool_result"):
            return epoch(entry.get("timestamp"))
        if entry.get("type") == "attachment" and _owner_text(entry):
            return epoch(entry.get("timestamp"))
    return None


def answered(source, names, after, limit=2000):
    """Whether the session sent a `ВКАЗІВКА` to one of `names` (session names or ids) after epoch `after`: a SendMessage
    call, or a Bash/PowerShell call whose command holds `mail send` and one of the names. The Lead's «Не зливаю: ...»
    or a send-back; the Manager shows it itself."""
    names = {name for name in names if name}
    for entry in _entries(source, limit):
        stamp = epoch(entry.get("timestamp"))
        if stamp is not None and stamp < after:
            return False
        if entry.get("type") != "assistant" or entry.get("isSidechain"):
            continue
        content = (entry.get("message") or {}).get("content")
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict) or part.get("type") != "tool_use":
                continue
            given = part.get("input") or {}
            if part.get("name") == "SendMessage":
                if str(given.get("to") or "").strip() in names and NOT_MERGING.match(str(given.get("message") or "")):
                    return True
            elif part.get("name") in ("Bash", "PowerShell"):
                command = str(given.get("command") or "")
                if "mail send" in command and "ВКАЗІВКА" in command and any(name in command for name in names):
                    return True
    return False


def only_quiet(letters):
    """Whether every letter is quiet: one marked so by `mail post --quiet`, or a ПРОГРЕС whose time left did not grow (a
    grown one is stored with the wait 0). Such letters wake nobody, they come with the next other letter."""
    return all(letter.get("quiet") is True or (letter.get("kind") == PROGRESS and letter.get("wait_min") is None)
               for letter in letters)


def due_ids(letters, in_talk, at):
    """The ids of a receiver's letters (oldest first) to deliver now: none when all are quiet (only_quiet); else all
    when no talk goes on; during a talk every ГОТОВО letter and the oldest other letter whose wait is SHORT_WAIT minutes
    or less or has run out."""
    if only_quiet(letters):
        return []
    if not in_talk:
        return [letter["id"] for letter in letters]
    short = None
    for letter in letters:
        wait = letter.get("wait_min")
        if letter.get("kind") == READY or wait is None:
            continue
        sent = epoch(letter.get("sent"))
        if wait <= SHORT_WAIT or sent is None or at - sent >= wait * 60:
            short = letter["id"]
            break
    return [letter["id"] for letter in letters if letter.get("kind") == READY or letter["id"] == short]


def next_due(letters, due, end, at):
    """The earliest epoch at which a letter of `letters` not in `due` becomes due: its wait runs out, or the talk ends
    (`end`, from talk_end); when the talk waits on an owner message with no reply yet, a look TALK_AFTER_REPLY seconds
    from `at` (the reply may come any time). None when nothing is held, or only quiet letters are."""
    held = [letter for letter in letters if letter["id"] not in due]
    if not held or only_quiet(held):
        return None
    times = [] if end is None else [min(end, at + TALK_AFTER_REPLY)]
    for letter in held:
        sent, wait = epoch(letter.get("sent")), letter.get("wait_min")
        if sent is not None and wait is not None:
            times.append(sent + wait * 60)
    return min(times) if times else None


def ready_letters(state_dir):
    """The newest ГОТОВО letter of each sender id, waiting or done: {sender id: (letter, waiting)}."""
    found = {}
    root = mail_dir(state_dir)
    if not root.is_dir():
        return found
    for folder in root.iterdir():
        if not folder.is_dir() or not FOLDER_ID.match(folder.name):
            continue
        for waiting, sub in ((True, folder), (False, folder / DONE)):
            for path in sub.glob("*.json"):
                letter = _read(path)
                sender = letter and letter.get("from_id")
                if not sender or letter.get("kind") != READY:
                    continue
                if sender not in found or found[sender][0]["id"] < letter["id"]:
                    found[sender] = (letter, waiting)
    return found


def clock(at):
    return datetime.fromtimestamp(at).strftime("%H:%M")


def late_reason(letter, waiting, at, busy, owner_since=None, busy_since=None, answered_it=False, down_since=None,
                merged=False):
    """(key, line) of a ГОТОВО not merged LATE_MIN minutes after it was sent; line None: nothing to show. `waiting`: the
    letter is not read yet; `busy`: the Lead's turn runs; `owner_since`: that turn answers an owner message sent then;
    `busy_since`: when the turn began; `answered_it`: the Lead sent the sender a ВКАЗІВКА after the letter; `down_since`:
    the last wake send to the Lead failed, failing since then; `merged`: the sender's work is on main (a merged part of a
    task that goes on keeps its session open)."""
    sent = epoch(letter.get("sent")) or at
    deadline = clock(at + LATE_MIN * 60)
    if merged:
        return "merged", None
    if answered_it:
        return "answered", None
    if down_since is not None:
        return "down", f"**Не злито:** Лід - не відповідає, PC Service пробує ще (з {clock(down_since)})"
    if busy and owner_since is not None:
        return "owner", f"**Не злито:** Лід - відповідає тобі з {clock(owner_since)} (новий строк {deadline})"
    if busy and waiting:
        return "busy", f"**Не злито:** Лід - зайнятий іншою роботою з {clock(busy_since or sent)} (новий строк {deadline})"
    return "unknown", f"**Не злито:** Лід - лист у нього, причина невідома (з {clock(sent)})"


def late_state(state_dir):
    try:
        data = json.loads((Path(state_dir) / LATE).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_late_state(state_dir, data):
    _write(Path(state_dir) / LATE, data)


def _hhmm(letter):
    sent = epoch(letter.get("sent"))
    return clock(sent) if sent is not None else "?"


def body(letter):
    """The letter text without its leading kind word and dash (the line already names the kind)."""
    text, kind = str(letter.get("text", "")).strip(), str(letter.get("kind") or "")
    if kind and text.startswith(kind):
        text = text[len(kind):].lstrip().lstrip("-:").lstrip()
    return text


def head(count):
    return f"Mailbox: {count} letter{'s' if count != 1 else ''} (read them like messages from those sessions)."


def full_block(letters):
    """The delivery text with every letter whole."""
    lines = [head(len(letters))]
    for letter in letters:
        lines.append(f"{letter.get('kind')} from «{letter.get('from') or '?'}» ({_hhmm(letter)}): {body(letter)}")
    return "\n".join(lines)


def delivery_text(letters):
    """The message the watcher sends: the full block, or above SIZE_CAP one line per letter and the read hint."""
    text = full_block(letters)
    if len(text) <= SIZE_CAP:
        return text
    lines = [head(len(letters))]
    for letter in letters:
        short = " ".join(body(letter).split())
        wait = letter.get("wait_min")
        lines.append(f"{letter.get('kind')} from «{letter.get('from') or '?'}»: {short[:PREVIEW]}... "
                     f"({f'wait {wait:g} min' if wait is not None else 'no wait'})")
    lines.append(READ_HINT)
    return "\n".join(lines)
