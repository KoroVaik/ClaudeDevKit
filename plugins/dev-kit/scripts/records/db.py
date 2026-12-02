"""The store of records: its folder, connections, lock, stored read offsets and shared value helpers.

Folder: env RECORDS_DIR, else `~/.claude/records` (local, outside any repository). It holds `records.sqlite` (WAL),
`live.jsonl` (append-only live records, see `events.py`), `backups/` and the importer's lock file.

    connect()            read-write connection with the schema in place
    connect_read()       read-only connection (the store must exist)
    import_lock(wait)    one importer at a time; yields False when another one holds it
    note_rotation(...)   hand the stored offset of a rotated log to the file it was renamed to
    read_new(...)        the new complete lines of an append-only file since the stored offset
    changed(...)         a whole-file source that changed since its last import
"""
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import time
from pathlib import Path

DIR_ENV = "RECORDS_DIR"
CLAUDE_ENV = "RECORDS_CLAUDE_DIR"  # the .claude folder the sources are read from (tests use a copy)
DB_NAME = "records.sqlite"
LIVE_NAME = "live.jsonl"
SCHEMA = Path(__file__).with_name("schema.sql")
BUSY_MS = 5000
LOCK_STALE = 900  # s; an importer that hangs keeps its lock at most this long
LOCK_EMPTY_STALE = 5  # s; a lock with no pid yet is its maker's moment between creating and writing, never longer
HEAD_BYTES = 256


def claude_dir():
    return Path(os.environ[CLAUDE_ENV]) if os.environ.get(CLAUDE_ENV) else Path.home() / ".claude"


def data_dir():
    return Path(os.environ[DIR_ENV]) if os.environ.get(DIR_ENV) else claude_dir() / "records"


def db_path():
    return data_dir() / DB_NAME


def connect():
    data_dir().mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path(), timeout=BUSY_MS / 1000)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    add_columns(conn)
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    return conn


def add_columns(conn):
    """Add the columns schema.sql gained since this store was made: the store is kept forever, never rebuilt."""
    with contextlib.closing(sqlite3.connect(":memory:")) as model:
        model.executescript(SCHEMA.read_text(encoding="utf-8"))
        for (table,) in model.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            have = {row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')}
            for _, name, kind, notnull, default, _ in model.execute(f'PRAGMA table_info("{table}")').fetchall() if have else ():
                if name not in have:
                    rule = f" NOT NULL DEFAULT {default}" if notnull and default is not None else ""
                    conn.execute(f'ALTER TABLE "{table}" ADD COLUMN "{name}" {kind}{rule}')


def connect_read():
    """A read-only connection; raises sqlite3.OperationalError when there is no store."""
    conn = sqlite3.connect(f"{db_path().resolve().as_uri()}?mode=ro", uri=True, timeout=BUSY_MS / 1000)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=1")
    return conn


def alive(pid):
    """Whether a process with this id runs (`os.kill(pid, 0)` would end it on Windows)."""
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            pass
        return True
    import ctypes
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    code = ctypes.c_ulong()
    kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
    kernel.CloseHandle(ctypes.c_void_p(handle))
    return code.value == 259  # STILL_ACTIVE


def lock_is_stale(path):
    """A lock whose process is gone (the watchdog kills an import that runs too long), that is too old, or that stayed
    empty (its maker died between making the file and writing its pid)."""
    try:
        age = time.time() - path.stat().st_mtime
        text = path.read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return False
    if age > LOCK_STALE or (not text and age > LOCK_EMPTY_STALE):
        return True
    return text.isdigit() and int(text) > 0 and not alive(int(text))


def take_over(path):
    """Remove a stale lock by renaming it to a name only this process uses, so of several importers that all found it stale
    only one wins the rename (a plain unlink could remove the fresh lock another one made just after). The renamed file is
    checked again; a fresh lock that was caught by mistake is put back. True when a stale lock was removed."""
    mine = path.with_name(f"{path.name}.stale-{os.getpid()}-{time.time_ns()}")
    try:
        os.rename(path, mine)
    except OSError:  # gone already, or still open on Windows
        return False
    try:
        if lock_is_stale(mine):
            return True
        with contextlib.suppress(OSError):
            os.link(mine, path)
        return False
    finally:
        with contextlib.suppress(OSError):
            mine.unlink()


@contextlib.contextmanager
def import_lock(wait=30.0):
    """Hold the importer's lock file (made with O_EXCL; a stale one is taken over); yields False after `wait` s."""
    path = data_dir() / "import.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + wait
    while True:
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError):  # Windows: PermissionError while the other side deletes it
            if lock_is_stale(path) and take_over(path):
                continue
            if time.monotonic() >= deadline:
                yield False
                return
            time.sleep(0.1)
    try:
        os.write(handle, str(os.getpid()).encode("ascii"))
    finally:
        os.close(handle)
    try:
        yield True
    finally:
        with contextlib.suppress(OSError):  # only a lock that still holds this pid: a taken-over one is not ours to remove
            if path.read_text(encoding="ascii").strip() == str(os.getpid()):
                path.unlink()


def short_hash(data):
    if isinstance(data, str):
        data = data.encode("utf-8", "replace")
    return hashlib.sha1(data).hexdigest()[:16]


def head_hash(path):
    """The hash of the file's first line (cut at HEAD_BYTES); None while the first line is not complete."""
    with open(path, "rb") as handle:
        data = handle.read(HEAD_BYTES)
    end = data.find(b"\n")
    if end < 0 and len(data) < HEAD_BYTES:
        return None
    return short_hash(data if end < 0 else data[:end])


def file_row(conn, path, kind, project=None, session_id=None):
    """The `files` row of a source, made when missing. Paths are stored with forward slashes."""
    path = Path(path).as_posix()
    conn.execute("INSERT INTO files(path, kind, project, session_id) VALUES(?,?,?,?) ON CONFLICT(path) DO NOTHING",
                 (path, kind, project, session_id))
    return conn.execute("SELECT * FROM files WHERE path=?", (path,)).fetchone()


def mark(conn, file_id, pos=None, size=None, mtime=None, head=None, error=None):
    conn.execute("UPDATE files SET pos=COALESCE(?,pos), size=COALESCE(?,size), mtime=COALESCE(?,mtime), head=COALESCE(?,head),"
                 " imported_at=?, error=? WHERE id=?", (pos, size, mtime, head, now(), error, file_id))


def note_rotation(conn, path, rotated, kind):
    """Call before `read_new(path)`: when `path` was renamed to `rotated` since the last import, give `rotated` the stored
    offset, so `read_new(rotated)` reads the rest of it and `read_new(path)` starts at 0."""
    try:
        head, old_head = head_hash(path) if Path(path).exists() else None, head_hash(rotated)
    except OSError:
        return
    row = file_row(conn, path, kind)
    if not row["head"] or row["head"] == head or row["head"] != old_head:
        return
    old = file_row(conn, rotated, kind)
    if old["head"] != old_head:
        conn.execute("UPDATE files SET pos=?, head=?, size=NULL, mtime=NULL WHERE id=?", (row["pos"], old_head, old["id"]))


def rewritten(row, head, size):
    """Whether a file that was read up to `row['pos']` is another file now: its first line changed, or it is shorter than
    what was read. `head` is None while the first line is not complete (it then proves nothing)."""
    return bool((row["head"] and head and head != row["head"]) or size < row["pos"])


def rewritten_file(row, path):
    """`rewritten` for the file itself: True when bytes were read from it before and it has been replaced since. This holds
    also while the new content has no complete line yet (`read_new` then finds nothing and stores offset 0)."""
    try:
        return row["pos"] > 0 and rewritten(row, head_hash(path), Path(path).stat().st_size)
    except OSError:
        return False


def read_new(conn, path, kind, project=None, session_id=None):
    """(files row, [(pos, line bytes)], finish) of an append-only file: its complete lines since the stored offset, or None
    when nothing is new. A file whose first line changed is read from 0. The caller calls `finish()` after its inserts, in
    the same transaction, so an offset never passes rows that were not stored."""
    path = Path(path)
    try:
        stat = path.stat()
        row = file_row(conn, path, kind, project, session_id)
        if row["size"] == stat.st_size and row["mtime"] == stat.st_mtime and row["error"] is None:
            return None
        head = head_hash(path)
        start = 0 if rewritten(row, head, stat.st_size) else row["pos"]
        with open(path, "rb") as handle:
            handle.seek(start)
            data = handle.read()
    except OSError:
        return None
    end = data.rfind(b"\n") + 1
    lines, pos = [], start
    for line in data[:end].split(b"\n")[:-1]:
        lines.append((pos, line.rstrip(b"\r")))
        pos += len(line) + 1

    def finish():
        mark(conn, row["id"], pos=pos, size=stat.st_size, mtime=stat.st_mtime, head=head)
    return row, lines, finish


def changed(conn, path, kind, project=None, session_id=None):
    """(files row, text, finish) of a whole-file source that changed since its last import, else None."""
    path = Path(path)
    try:
        stat = path.stat()
        row = file_row(conn, path, kind, project, session_id)
        if row["size"] == stat.st_size and row["mtime"] == stat.st_mtime and row["error"] is None:
            return None
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None
    return row, text, lambda: mark(conn, row["id"], pos=stat.st_size, size=stat.st_size, mtime=stat.st_mtime)


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def utc(value):
    """A time as UTC text: ISO text with an offset or Z, epoch seconds or ms, or local ISO text with no offset (this PC's
    zone, daylight saving included); None when it is none of these."""
    try:
        if isinstance(value, (int, float)):
            stamp = dt.datetime.fromtimestamp(value / 1000 if value > 1e11 else value, dt.timezone.utc)
        else:
            stamp = dt.datetime.fromisoformat(str(value).strip())
            stamp = stamp.astimezone(dt.timezone.utc)  # a naive time is taken as local
    except (ValueError, OverflowError, OSError):
        return None
    text = stamp.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    return text.replace(".000Z", "Z")


WORKTREE = re.compile(r"[\\/]\.claude[\\/]worktrees[\\/].*$", re.IGNORECASE)


def project_name(cwd):
    """The project of a working directory: the main repository's folder name ('~' for the home folder)."""
    if not cwd:
        return None
    path = WORKTREE.sub("", str(cwd)).rstrip("\\/").replace("\\", "/")
    if path.lower() == Path.home().as_posix().lower():
        return "~"
    return path.rsplit("/", 1)[-1] or None


def dump(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True)
