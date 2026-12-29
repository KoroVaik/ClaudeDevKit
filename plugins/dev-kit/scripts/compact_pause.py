"""The pause of a session after an idle handoff (docs/features/catch-wasted-work.md, "A paused session").

`dev-kit-sessions handoff save --pause` leaves a marker (`<root>/<project>/handoff*.json`) with `paused`, `paused_at` and
`session`. The session then costs nothing until its next message: the hook `hooks/autostart-gate.py` keeps that message and
wakes the marker (`go`, `woken`), the Watcher moves the session, and the load prompt gets the kept text. States of a marker:
- "paused": waits for a message;
- "woken": a message came and the Watcher moves the session;
- "": any other handoff marker, not this module's business.
`<root>` is env DEV_KIT_STATE_DIR if set, else `~/.claude/dev-kit`. The file OFF_FILE there (any content) switches pauses off.
For tests: env AUTOSTART_CLAUDE_DIR in place of `~/.claude`, its folder `temp` in place of the app's Temp folder.
Standard library only: hooks import this at every prompt."""
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's own folder out
import session_titles  # noqa: E402

OFF_FILE = "compact-pause-off"
WARNED_S = 30  # the Watcher waits this long after `go_at` for the owner to read a warning; a wake has none
MOVE_S = 300  # a move not done this long after the wake has failed: messages pass again
SILENT_S = 600  # the Watcher writes its `heartbeat` file each round, about once a minute
GUARD_FILE, HOLD_FILE = "guard-state.json", "hold"  # of pc-kit's state folder; the guard's file is not the Watcher's
PAUSE_LINE = "**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)"
# The prompts that load a handoff (pc-kit/scripts/resume-lib.ps1).
LOAD_RE = re.compile(r"\s*/(?:\S*continue-work-in-another-context\s+load\b(?:\s+(\S+\.md)\b)?|\S+\s+handoff:\s*(\S+\.md)\b)")
FRESH_BYTES = 2_000_000  # the transcript of a chat just cleared holds only what the start hooks printed
FILE_LINE = "Attached file: "
EMPTY = "(an empty message: no text and no file reached the hook)"


def root():
    base = os.environ.get("DEV_KIT_STATE_DIR")
    return Path(base) if base else Path.home() / ".claude" / "dev-kit"


def claude_home():
    return Path(os.environ.get("AUTOSTART_CLAUDE_DIR") or Path.home() / ".claude")


def claude_temp():
    """Where the desktop app writes the pictures sent from the PC; in a test, the folder `temp` of its `~/.claude`."""
    if os.environ.get("AUTOSTART_CLAUDE_DIR"):
        return claude_home() / "temp"
    local = os.environ.get("LOCALAPPDATA")
    return (Path(local) / "Temp" if local else Path(tempfile.gettempdir())) / "claude"


def is_off(folder=None):
    return (Path(folder or root()) / OFF_FILE).exists()


def is_load(prompt):
    return bool(LOAD_RE.match(str(prompt or "")))


# --- The marker ------------------------------------------------------------------------------------------------------

def read(path):
    """The marker's data, or None when it is missing, unreadable or no handoff marker."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("file"), str) else None


def number(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0


def state_of(data):
    """'paused', 'woken' or ''."""
    if not data:
        return ""
    if data.get("paused") is True:
        return "paused"
    return "woken" if number(data.get("woken")) else ""


def find(session, folder=None):
    """(path, data) of the marker in a pause of this session (its `session`, or the id in the file name), else None.
    The latest pause wins when an old marker was left behind."""
    if not session:
        return None
    return latest(folder, lambda path, data: state_of(data) and (data.get("session") == session
                                                                 or path.stem == f"handoff-{session}"))


def latest(folder, wanted):
    """(path, data) of the marker of the latest pause that `wanted(path, data)` picks, else None."""
    found = []
    for path in Path(folder or root()).glob("*/handoff*.json"):
        data = read(path)
        if data and wanted(path, data):
            found.append((number(data.get("paused_at")), str(path), data))
    if not found:
        return None
    _at, path, data = max(found, key=lambda item: item[:2])
    return Path(path), data


def of_load(prompt, session, folder=None):
    """The marker a load prompt belongs to: the session's own, else (a `/clear` gave the session a new id) the one that names
    the prompt's handoff file, also when an earlier load prompt already took it out of its pause."""
    match = LOAD_RE.match(prompt)
    file = match and (match[1] or match[2])
    return find(session, folder) or (latest(folder, lambda _path, data: number(data.get("paused_at"))
                                            and data["file"] == file) if file else None)


def of_cleared(name, transcript, now, folder=None):
    """The marker of a move that already emptied this chat but did not load the handoff yet (a message in that gap has the
    new id): one that moves now, with this session's name, while the transcript has no reply of the model."""
    if not latest(folder, lambda _path, data: moving(data, now)):
        return None
    own = session_titles.bare(name)
    found = latest(folder, lambda _path, data: own and moving(data, now) and data.get("name") == own)
    if not found:
        return None
    try:
        path = Path(transcript)
        if path.stat().st_size > FRESH_BYTES or b'"type":"assistant"' in path.read_bytes():
            return None
    except OSError:
        return None
    return found


def drop_stray(name, now, folder=None):
    """Remove the markers of this session's name whose pause belongs to a chat it no longer has (the owner's own `/clear`, a
    Lead started afresh): a later wake would load that old handoff over the chat of now. Only for a session with no marker
    of its own; one that moves now is left alone."""
    def ended(data):
        return state_of(data) and not moving(data, now)
    if not latest(folder, lambda _path, data: ended(data)):
        return
    own = session_titles.bare(name)
    while own:
        found = latest(folder, lambda _path, data: ended(data) and data.get("name") == own)
        if not found:
            return
        clear(found[0])
        if found[0].exists():
            return


def standing(paused_at, folder=None):
    """Whether the marker of this very pause is still there: its move is not finished."""
    return latest(folder, lambda _path, data: number(data.get("paused_at")) == paused_at) is not None


def moving(data, now):
    """Whether a woken marker's move may still come."""
    return state_of(data) == "woken" and now - number(data.get("woken")) < MOVE_S


def is_paused(session, now=None, folder=None):
    """Whether the session stands paused or moves out of its pause now."""
    marker = find(session, folder)
    return bool(marker) and (state_of(marker[1]) == "paused" or moving(marker[1], time.time() if now is None else now))


def retry(action):
    """On Windows a reader that has the file open makes a replace or a delete fail for a moment."""
    for attempt in range(6):
        try:
            return action()
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.05 * (attempt + 1))


def write(path, data):
    temp = Path(path).with_name(f"{Path(path).name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        retry(lambda: os.replace(temp, path))
    except OSError:
        temp.unlink(missing_ok=True)
        raise


def woken(data, now):
    """The marker's data after a wake: the Watcher moves it at its next look."""
    out = {key: value for key, value in data.items() if key != "paused"}
    out.update(go=True, go_at=now - WARNED_S, woken=now)
    return out


def wake(path, now=None):
    """Turn a paused marker into a go. True when the move will come (also when it was woken before), False when the
    marker is gone, is in no pause any more or cannot be written."""
    data = read(path)
    if state_of(data) != "paused":
        return state_of(data) == "woken"
    try:
        write(path, woken(data, time.time() if now is None else now))
    except OSError:
        return False
    return True


def clear(path):
    """Remove a marker that is in a pause: the session goes on in its old chat."""
    if state_of(read(path)):
        try:
            retry(lambda: Path(path).unlink(missing_ok=True))
        except OSError:
            pass


def end(path):
    """The load prompt came. A paused marker is removed; a woken one stays the Watcher's go, only out of the pause
    (`paused_at` stays: the kept messages belong to it until the Watcher clears the marker)."""
    data = read(path)
    if state_of(data) == "paused":
        clear(path)
    elif data and Path(path).exists():  # the Watcher may have cleared it meanwhile: a write would bring the go back
        try:
            write(path, {key: value for key, value in data.items() if key != "woken"})
        except OSError:
            pass


# --- The Watcher and the hook's decision -------------------------------------------------------------------------------

def watcher_ready(now=None):
    """Whether pc-kit's Watcher works and may move sessions: its state folder was written to lately and no hold file stands."""
    folder = claude_home() / "pc-kit"
    if (folder / HOLD_FILE).exists():
        return False
    newest = 0.0
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.is_file() and entry.name != GUARD_FILE:
                    newest = max(newest, entry.stat().st_mtime)
    except OSError:
        return False
    return (time.time() if now is None else now) - newest <= SILENT_S


def keeps(data, now=None):
    """Whether a message (not a load prompt) to a session with this marker is held; else it goes to the old chat."""
    now = time.time() if now is None else now
    return (state_of(data) == "paused" or moving(data, now)) and not is_off() and watcher_ready(now)


def holds(session, prompt, now=None):
    """Whether the gate hook holds this prompt because of a pause."""
    marker = None if is_load(prompt) else find(session)
    return bool(marker) and keeps(marker[1], now)


# --- Attached files ----------------------------------------------------------------------------------------------------

def lasting_copy(source, info, folder):
    """The path of a copy of a picture in `folder`: the Temp folder gets cleaned. The same picture gives the same path."""
    target = folder / f"pc-{int(info.st_ctime * 1000)}-{source.name}"
    if target.exists() and target.stat().st_size == info.st_size:
        return target
    folder.mkdir(parents=True, exist_ok=True)
    part = folder.parent / f"{folder.name}-{os.getpid()}.tmp"  # outside `folder`: a part of a copy is never listed
    try:
        shutil.copy2(source, part)
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)
    return target


def pc_pictures(session, since, named):
    """The pictures sent from the PC in this session after `since`, as {path to name: time}: a copy, or the picture itself
    when the copy fails. They lie in `<temp>/<folder>/<session>/images`; only these folders are looked into."""
    found = {}
    try:
        folders = [entry.path for entry in os.scandir(claude_temp())]
    except OSError:
        return found
    for folder in folders:
        try:
            pictures = [Path(entry.path) for entry in os.scandir(os.path.join(folder, session, "images"))]
        except OSError:
            continue
        for path in pictures:
            try:
                info = path.stat()
                if not path.is_file() or max(info.st_mtime, info.st_ctime) <= since or FILE_LINE + str(path) in named:
                    continue
            except OSError:
                continue
            try:
                found[str(lasting_copy(path, info, claude_home() / "uploads" / session))] = info.st_mtime
            except OSError:
                found[str(path)] = info.st_mtime
    return found


def uploads(ids, since, texts):
    """The files the app saved for these session ids after `since` that no text in `texts` names yet, oldest first."""
    named = {line for text in texts for line in str(text).splitlines()}
    found = {}
    for session in dict.fromkeys(ids):
        if not re.fullmatch(r"[0-9A-Za-z-]+", str(session or "")):
            continue
        found.update(pc_pictures(session, since, named))
        for path in (claude_home() / "uploads" / session).rglob("*"):
            try:
                info = path.stat()
                if path.is_file() and max(info.st_mtime, info.st_ctime) > since:
                    found[str(path)] = info.st_mtime
            except OSError:
                continue
    return sorted((path for path in found if FILE_LINE + path not in named), key=lambda path: (found[path], path))


def with_uploads(text, session, path, data, texts):
    """The message's text with a line for each file attached to it."""
    ids = (session, data.get("session"), Path(path).stem.partition("-")[2])
    files = [FILE_LINE + name for name in uploads(ids, number(data.get("paused_at")), texts)]
    return "\n".join(([text] if text.strip() else []) + files) or EMPTY


def with_late_files(rows, session, path, data):
    """The held rows for a load prompt, with the files that came after their message was held: the app writes a picture at
    about the moment the hook runs. Such a file goes to the owner's message with nothing in it, else to his last one."""
    paused_at = number(data.get("paused_at"))
    his = [row for row in rows if paused_at and row.get("pause") == paused_at and row.get("kind") == "owner"]
    if not his:
        return rows
    ids = (*(row.get("session") for row in his), session, data.get("session"), Path(path).stem.partition("-")[2])
    files = [FILE_LINE + name for name in uploads(ids, paused_at, [row.get("text") for row in rows])]
    if not files:
        return rows
    target = next((row for row in his if row.get("text") == EMPTY), his[-1])
    text = "\n".join(([] if target.get("text") == EMPTY else [str(target.get("text"))]) + files)
    return [{**row, "text": text} if row is target else row for row in rows]
