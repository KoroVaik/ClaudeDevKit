"""Hides the old chats of background sessions from the desktop Claude app's list.

    old_chats.py [--dry-run]    mark now; --dry-run writes nothing and lists the chats it would mark and the ones it keeps

The app lists every chat file written in the last 48 hours that no session of its own holds, so each custom compact and each closed
background session leaves a row (`claude-facts.md`, "The desktop app lists every chat file of the last 48 hours"). The
app's own mark of an archived row takes it away: `<projects>/<dir>/<session id>/archived.json`. The chat file is only
read. A chat written again after its mark shows again by itself, so a wrong mark on a chat that wakes up does no harm.

The app rereads the mark at every look at its list and needs no restart (`claude-facts.md`, the same section).

Marked is a chat file `<projects>/<dir>/<session id>.jsonl` that was written in the last WINDOW_SEC and not in the last
QUIET_SEC, whose first and last message rows are of a background session (`"sessionKind":"bg"`; a chat the owner went on with
in a terminal ends with other rows), that is not the current chat of a job or a session process, and that has no mark
newer than its last write (one that says `"archived":false` counts too: he took the row back).
The current chat of a job (`<jobs>/*/state.json`) is its `resumeSessionId`, which a custom compact sets, else its
`sessionId`; the file of `linkScanPath` counts too. Every file of `<sessions>/*.json` counts, also of a dead process.
When one of those files cannot be read, nothing is marked.

The chat a custom compact left does not wait QUIET_SEC: the Watcher writes `MOVE <name> <old session id> <file>` (a lead: one of
MOVED's other kinds) to `<pc-kit>/logs/servers.log` once the new chat is live. Such a chat, not written since that line, is marked
at the next `tick`. A failed move has no such line; after a failed `/clear` the line stands but the old chat is still the job's
current one, so it is kept.

A current chat is marked too when it shows as a second row: the app joins a chat with its Remote Control row by the
`bridgeSessionId` of the session's `<sessions>/<pid>.json`, and skips that file once its `updatedAt` is LINK_SEC old. The
Remote Control row stays: the app takes no archived state from the chat (read from the app's code).

`tick` is the regular run, called by `title_count.py sweep` (the Watcher, each minute), at most once in EVERY_SEC,
save for the chats of a compact in the last MOVED_SEC, looked at each time; it starts no turn, so it runs during the owner's stop too. The last result of the full run stands in `<state>/old-chats.json`:
{"at", "marked": [ids], "failed": [texts]}.

Folders: jobs = env DEV_KIT_JOBS_DIR, else `~/.claude/jobs`; projects = env DEV_KIT_PROJECTS_DIR, else `projects`
beside jobs; sessions = `sessions` and pc-kit = `pc-kit` beside jobs; state = env DEV_KIT_STATE_DIR, else `~/.claude/dev-kit`.
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

WINDOW_SEC = 48 * 3600  # the app lists the chats written this lately
LINK_SEC = 24 * 3600  # the app joins no chat with its Remote Control row by a session record this old
QUIET_SEC = 600  # a chat written later than this may be in the middle of a move
EVERY_SEC = 600
MOVED_SEC = QUIET_SEC + 2 * EVERY_SEC  # after it the full run has taken the chat a compact left
LOG_BYTES = 256 * 1024  # the end of the Watcher's log that is read for its moves
MOVED = re.compile(rb"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d) (?:MOVE|HANDOFF|HANDOFF-CLEAR|HANDOFF-RECOVERED) .*"
                   rb" ([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}) \S+\.md\r?$", re.M)
HEAD_BYTES = 1024 * 1024  # where the first message row is looked for
TAIL_BYTES = 4 * 1024 * 1024  # and the last one: a row with a picture is long


def jobs_dir():
    base = os.environ.get("DEV_KIT_JOBS_DIR")
    return Path(base) if base else Path.home() / ".claude" / "jobs"


def projects_dir():
    base = os.environ.get("DEV_KIT_PROJECTS_DIR")
    return Path(base) if base else jobs_dir().parent / "projects"


def state_file():
    base = os.environ.get("DEV_KIT_STATE_DIR")
    return (Path(base) if base else Path.home() / ".claude" / "dev-kit") / "old-chats.json"


def write(target, text):
    temp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    try:
        temp.write_text(text, encoding="utf-8", newline="")
        os.replace(temp, target)
    except OSError:
        temp.unlink(missing_ok=True)
        raise


def current_ids():
    """The session ids of the current chats. Raises OSError or ValueError when a file cannot be read."""
    ids = set()
    os.scandir(jobs_dir()).close()  # glob is silent about a missing folder
    os.scandir(jobs_dir().parent / "sessions").close()
    for path in jobs_dir().glob("*/state.json"):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        own = isinstance(data, dict) and (data.get("resumeSessionId") or data.get("sessionId"))
        if not own:
            raise ValueError(f"no session id in {path}")
        ids.add(str(own))
        if data.get("linkScanPath"):
            ids.add(Path(str(data["linkScanPath"]).replace("\\", "/")).stem)
    for path in (jobs_dir().parent / "sessions").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or not data.get("sessionId"):
            raise ValueError(f"no session id in {path}")
        ids.add(str(data["sessionId"]))
    return ids


def doubled_ids(now):
    """The current chats the app lists beside their Remote Control row (see the module doc). Raises as current_ids."""
    old, joined = set(), set()
    for path in (jobs_dir().parent / "sessions").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        updated = data.get("updatedAt") or data.get("startedAt")
        linked = data.get("bridgeSessionId") and isinstance(updated, (int, float))
        (old if linked and now - updated / 1000 >= LINK_SEC else joined).add(str(data["sessionId"]))
    return old - joined


def moved_ids(now):
    """{session id a custom compact left in the last MOVED_SEC: when}, from the Watcher's log; {} with no log."""
    try:
        with open(jobs_dir().parent / "pc-kit" / "logs" / "servers.log", "rb") as handle:
            handle.seek(max(0, os.fstat(handle.fileno()).st_size - LOG_BYTES))
            text = handle.read()
    except OSError:
        return {}
    found = {}
    for at, sid in MOVED.findall(text):
        when = datetime.fromisoformat(at.decode()).timestamp()  # local time, as the Watcher writes it
        if now - when <= MOVED_SEC:
            found[sid.decode()] = when
    return found


def lately_written(now):
    """(path, last write) of each chat file in the app's window; one that cannot be looked at is left out."""
    found = []
    with os.scandir(projects_dir()) as folders:
        for folder in folders:
            try:
                with os.scandir(folder.path) as files:
                    for item in files:
                        if item.name.endswith(".jsonl"):
                            # Not item.stat(): on Windows the folder's copy of the time lags behind an open file.
                            written = os.stat(item.path).st_mtime
                            if now - written <= WINDOW_SEC:
                                found.append((Path(item.path), written))
            except OSError:
                continue
    return sorted(found)


def is_marked(path, written):
    try:
        mark = json.loads((path.with_suffix("") / "archived.json").read_text(encoding="utf-8-sig"))
        return datetime.fromisoformat(mark["at"].replace("Z", "+00:00")).timestamp() >= written
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def _rows(data):
    for line in data.split(b"\n"):
        try:
            row = json.loads(line)
        except ValueError:  # empty, or cut by the read
            continue
        if isinstance(row, dict):
            yield row


def read_chat(path):
    """(whether the first and the last message row are of a background session, the chat's title)."""
    with open(path, "rb") as handle:
        head = list(_rows(handle.read(HEAD_BYTES)))
        handle.seek(max(0, os.path.getsize(path) - TAIL_BYTES))
        tail = list(_rows(handle.read()))
    first = next((row for row in head if row.get("uuid")), {})
    last = next((row for row in reversed(tail) if row.get("uuid")), {})
    titles = [row["customTitle"] for row in head + tail if row.get("customTitle")]
    return first.get("sessionKind") == last.get("sessionKind") == "bg", titles[-1] if titles else "(no title)"


def judge(now, moved, only_moved=False):
    """[(path, last write, why it is kept or "" when it is to be marked, title)] of the chats in the window; `moved` as
    `moved_ids` gives it, with `only_moved` no other chat is looked at."""
    current, out = current_ids(), []
    current -= doubled_ids(now)
    for path, written in lately_written(now):
        if only_moved and path.stem not in moved:
            continue
        title = ""
        try:
            if path.stem in current:
                why = "current"
            elif now - written < QUIET_SEC and written >= moved.get(path.stem, 0) + 1:  # the log has whole seconds
                why = "written just now"
            elif is_marked(path, written):
                why = "marked already"
            else:
                background, title = read_chat(path)
                why = "" if background else "not a background chat"
        except OSError as exc:
            why = f"cannot be read: {exc}"
        out.append((path, written, why, title))
    return out


def mark(path, written):
    """Write the mark in the app's own form; False when the chat was written meanwhile."""
    if os.stat(path).st_mtime != written:
        return False
    folder = path.with_suffix("")
    folder.mkdir(exist_ok=True)
    at = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    write(folder / "archived.json", json.dumps({"archived": True, "at": at, "by": "sdk"}, separators=(",", ":")))
    return True


def run(now=None, only_moved=False):
    """Mark the old chats, or only those a compact left lately; returns (the ids marked, what failed)."""
    marked, failed = [], []
    now = time.time() if now is None else now
    moved = moved_ids(now)
    if only_moved and not moved:
        return marked, failed
    try:
        chats = judge(now, moved, only_moved)
    except (OSError, ValueError) as exc:
        return marked, [f"nothing marked: {type(exc).__name__}: {exc}"]
    for path, written, why, _title in chats:
        if why:
            continue
        try:
            if mark(path, written):
                marked.append(path.stem)
        except OSError as exc:
            failed.append(f"{path.stem}: {exc}")
    return marked, failed


def tick(now=None):
    """The regular run (see the module doc)."""
    now = time.time() if now is None else now
    try:
        if 0 <= now - json.loads(state_file().read_text(encoding="utf-8"))["at"] < EVERY_SEC:
            run(now, only_moved=True)
            return
    except (OSError, ValueError, KeyError, TypeError):
        pass
    marked, failed = run(now)
    state_file().parent.mkdir(parents=True, exist_ok=True)
    write(state_file(), json.dumps({"at": now, "marked": marked, "failed": failed}, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="write nothing, list the chats")
    if parser.parse_args(argv).dry_run:
        try:
            chats = judge(time.time(), moved_ids(time.time()))
        except (OSError, ValueError) as exc:
            print(f"nothing would be marked: {type(exc).__name__}: {exc}")
            return 1
        for path, _written, why, title in chats:
            if why and not title:
                try:
                    title = read_chat(path)[1]
                except OSError:
                    title = "?"
            print(f"{'KEEP (' + why + ')' if why else 'MARK'} {title} | {path.parent.name}/{path.stem}")
        print(f"to mark: {sum(not why for _p, _w, why, _t in chats)} of {len(chats)}")
        return 0
    marked, failed = run()
    for line in [f"marked {sid}" for sid in marked] + [f"failed {text}" for text in failed]:
        print(line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
