"""Live records for the store of records (docs/features/ask-one-store-of-records.md): one JSON line each, appended to its
`live.jsonl`. A copy of dev-kit's `scripts/records/events.py` (no plugin imports another's code); the retro and paid-api
slots' plugins hold the same file, keep equal (tools/tests/test_records_problems.py compares them).

    append(kind, **fields)                          {"ts", "kind", ...fields}; a field that is None is left out
    problem(problem_kind, key, source, **fields)    a line of kind `problem`: project, session, place_kind (file, rule,
                                                    skill, helper, tool), place, cost_units, detail, agent

Both never raise: a lost record must not break its writer. `ts` (a datetime or an ISO text) is the event's own time, now
when it is not known. `key` is stable: the same sign found twice has the same key. Facts only, names and numbers: no
conversation text, no command. Folder: env RECORDS_DIR, else `.claude/records` in the home folder; nothing is written in
a throwaway run (THROWAWAY set with no RECORDS_DIR)."""
import datetime
import json
import os
import time
from pathlib import Path

DIR_ENV = "RECORDS_DIR"
# The folders that tests set; any of them counts, so a test process that loaded the other plugin's copy writes nothing too.
THROWAWAY = ("SPEND_KIT_DIR", "RULES_KIT_DIR", "DEV_KIT_STATE_DIR", "DEV_KIT_USAGE_LOG")


def live_path():
    """The live file, or None in a throwaway run."""
    folder = os.environ.get(DIR_ENV)
    if not folder and any(os.environ.get(name) for name in THROWAWAY):
        return None
    return (Path(folder) if folder else Path.home() / ".claude" / "records") / "live.jsonl"


def utc_text(value=None):
    """A datetime or an ISO text as UTC text with milliseconds; now for None or a text that is no time."""
    if isinstance(value, str):
        try:
            value = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            value = None
    if value is None:
        value = datetime.datetime.now(datetime.timezone.utc)
    return value.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def write_line(path, data):
    """Append `data` (bytes) to `path` in one write. POSIX: O_APPEND. Windows: the C runtime's O_APPEND seeks to the end and
    then writes (two steps, so two processes can mix their lines), so the file is opened with CreateFileW for FILE_APPEND_DATA
    only: every WriteFile then lands at the end of the file in one step. Kept equal in dev-kit's records/events.py."""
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


def append(kind, ts=None, **fields):
    try:
        path = live_path()
        if path is None:
            return
        line = {"ts": utc_text(ts), "kind": kind}
        line.update((key, value) for key, value in fields.items() if value is not None)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_line(path, (json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8"))  # one write: lines never mix
    except Exception:  # a record must never break its writer
        pass


def problem(problem_kind, key, source, ts=None, **fields):
    append("problem", ts=ts, source=source, problem_kind=problem_kind, key=key, **fields)
