"""Live records: facts no other file keeps, appended as one JSON line each to the store's `live.jsonl`.

    append(kind, **fields)   {"ts", "kind", ...fields}; never raises (a lost record must not break its writer)
    outcome(session, outcome, ...)   the Lead's task outcome line, and a problem line when it was not accepted

Common fields: source (the writing script), project, session, name, reason; any other key goes to the `data` column of
`live_events`. Facts only: no conversation text, no full command. Other plugins write the same line themselves (a plugin
never imports another's code): the folder is env RECORDS_DIR, else `.claude/records` in the home folder."""
import datetime as dt
import json
import os
from pathlib import Path


def live_path():
    """The live file, or None in a throwaway run: a state folder set by env with no RECORDS_DIR (tests never write to the
    real store)."""
    folder = os.environ.get("RECORDS_DIR")
    if not folder and os.environ.get("DEV_KIT_STATE_DIR"):
        return None
    return (Path(folder) if folder else Path.home() / ".claude" / "records") / "live.jsonl"


def append(kind, **fields):
    try:
        path = live_path()
        if path is None:
            return
        line = {"ts": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z", "kind": kind}
        line.update((key, value) for key, value in fields.items() if value is not None)
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY | getattr(os, "O_BINARY", 0))
        try:
            os.write(handle, (json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8"))  # one write: lines never mix
        finally:
            os.close(handle)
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
