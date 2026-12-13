"""Live records: facts no other file keeps, appended as one JSON line each to the store's `live.jsonl`.

    append(kind, **fields)   {"ts", "kind", ...fields}; never raises (a lost record must not break its writer)
    outcome(session, outcome, ...)   the Lead's task outcome line, and a problem line when it was not accepted
    write_line(path, data)   append bytes in one write that never mixes with another process's write
    plan_word(text)          a task text kept only when it is one plan or BACKLOG path (else None)
    task_word(text)          the same, or one id word with no spaces

Common fields: source (the writing script), project, session, name, reason; any other key goes to the `data` column of
`live_events`. Facts only: no conversation text, no full command. Other plugins write the same line themselves (a plugin
never imports another's code): the folder is env RECORDS_DIR, else `.claude/records` in the home folder."""
import datetime as dt
import json
import os
import re
import time
from pathlib import Path

PLAN_WORD = re.compile(r"[\w./\\-]+\.md\Z")
SECTION_TAIL = re.compile(r"\s+\(section\b[^)]*\)\s*\Z")
ID_WORD = re.compile(r"[\w.:-]{1,60}\Z")
PLAN_CHARS = 200


def plan_word(text):
    """`text` when it is one plan or BACKLOG path (`plans/x.md`; a tail ` (section 3)` is cut), else None: a task given as
    words is a text, and the store keeps no texts."""
    if not isinstance(text, str):
        return None
    word = SECTION_TAIL.sub("", text.strip())
    return word if len(word) <= PLAN_CHARS and PLAN_WORD.match(word) else None


def task_word(text):
    """`plan_word(text)`, or `text` itself when it is one id word with no spaces (`BACKLOG-7`): what a `problem` line's
    `task` may hold. Anything else is None."""
    if not isinstance(text, str):
        return None
    return plan_word(text) or (text if ID_WORD.match(text) else None)


def live_path():
    """The live file, or None in a throwaway run: a state folder set by env with no RECORDS_DIR (tests never write to the
    real store)."""
    folder = os.environ.get("RECORDS_DIR")
    if not folder and os.environ.get("DEV_KIT_STATE_DIR"):
        return None
    return (Path(folder) if folder else Path.home() / ".claude" / "records") / "live.jsonl"


def write_line(path, data):
    """Append `data` (bytes) to `path` in one write. POSIX: O_APPEND. Windows: the C runtime's O_APPEND seeks to the end and
    then writes (two steps, so two processes can mix their lines), so the file is opened with CreateFileW for FILE_APPEND_DATA
    only: every WriteFile then lands at the end of the file in one step. Kept equal in the
    record_events.py of the add-ons that write records."""
    if os.name != "nt":
        handle = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY)
        try:
            os.write(handle, data)
        finally:
            os.close(handle)
        return
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                   wintypes.DWORD, ctypes.c_void_p]
    kernel.WriteFile.restype = wintypes.BOOL
    kernel.WriteFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    invalid = ctypes.c_void_p(-1).value
    for attempt in range(5):  # a sharing violation (32) is another program holding the file for a moment
        handle = kernel.CreateFileW(str(path), 0x0004, 0x7, None, 4, 0x80, None)  # FILE_APPEND_DATA, share all, OPEN_ALWAYS
        if handle not in (None, invalid):
            break
        error = ctypes.get_last_error()
        if error != 32 or attempt == 4:
            raise OSError(None, "CreateFileW failed", None, error)
        time.sleep(0.02)
    try:
        written = wintypes.DWORD(0)
        if not kernel.WriteFile(handle, data, len(data), ctypes.byref(written), None) or written.value != len(data):
            raise OSError(None, "WriteFile failed", None, ctypes.get_last_error())
    finally:
        kernel.CloseHandle(handle)


def append(kind, **fields):
    try:
        path = live_path()
        if path is None:
            return
        line = {"ts": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z", "kind": kind}
        line.update((key, value) for key, value in fields.items() if value is not None)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_line(path, (json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8"))  # one write: lines never mix
    except (OSError, TypeError, ValueError):
        pass


def outcome(session, outcome, project=None, name=None, task_id=None, reason=None, source="lead"):
    """The Lead's record when it closes a Manager's task: an `outcome` line (accepted, redone or cancelled) and, when the
    task was not accepted, a `problem` line (kind task_redone / task_cancelled, key `task_<outcome>:<session>`)."""
    append("outcome", source=source, session=session, project=project, name=name, outcome=outcome, task_id=task_id,
           reason=reason)
    if outcome != "accepted":
        append("problem", source=source, session=session, project=project, problem_kind=f"task_{outcome}",
               key=f"task_{outcome}:{session}", task=task_id, reason=reason)
