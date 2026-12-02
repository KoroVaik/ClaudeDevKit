"""Live records for the store of records (docs/features/ask-one-store-of-records.md): one JSON line each, appended to its
`live.jsonl`. A copy of dev-kit's `scripts/records/events.py` (no plugin imports another's code); spend-kit and rules-kit
hold the same file, keep equal (tools/tests/test_records_problems.py compares them).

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


def append(kind, ts=None, **fields):
    try:
        path = live_path()
        if path is None:
            return
        line = {"ts": utc_text(ts), "kind": kind}
        line.update((key, value) for key, value in fields.items() if value is not None)
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY | getattr(os, "O_BINARY", 0))
        try:
            os.write(handle, (json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8"))  # one write: lines never mix
        finally:
            os.close(handle)
    except Exception:  # a record must never break its writer
        pass


def problem(problem_kind, key, source, ts=None, **fields):
    append("problem", ts=ts, source=source, problem_kind=problem_kind, key=key, **fields)
