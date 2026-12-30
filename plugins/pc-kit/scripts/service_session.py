"""Which conversation is PC Service: ~/.claude/pc-kit/service-session.json (written by hooks/hub-rules.py and this file).

{"session": "cse_<id>", "id": "<local session id>", "at": <epoch>, "earlier": ["cse_<id>", ...],
 "empty": [{"session": "cse_<id>", "id": "<local session id>", "at": <epoch>, "tries": <n>, "after": <epoch>}],
 "plus": ["cse_<id>", ...]}
- session, id, at: the PC Service conversation now, and since when.
- earlier: the ones before it that may hold an owner message. After a long time off the server starts a fresh session, and
  the old conversation comes back only when the owner writes in it; `earlier` lets the hook know it again (a «+» session is
  there only if it was PC Service once).
- empty: former PC Service sessions with no owner message, and the spare one the server may open beside the kept one at its
  start, to leave the phone's list; a row with `after` is looked at only from then on.
- plus: the sessions the owner opened with «+»: one brought back at a server start is never taken for the spare one.

`service_session.py tidy --dev-kit <folder> [--state-dir <folder>]` (the watcher, when `empty` has rows) archives each of
them with dev-kit's `sessions.py archive --bridge`, but never the kept one and never one that may hold an owner message
(that one only leaves `empty`). Prints one line per row: SERVICE-EMPTY-ARCHIVED, SERVICE-EMPTY-KEPT or
SERVICE-EMPTY-FAILED (exit 1; tried again, at most TRIES_MAX times)."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

EARLIER_MAX = 5
PLUS_MAX = 50
SPARE_START_SEC = 15  # a session this soon after its server's start was opened by the server: no «+» can be pressed yet
SPARE_WAIT_SEC = 300  # the owner has this long to write in the spare session
TRIES_MAX = 10
ARCHIVE_SEC = 20
NO_TRANSCRIPT_DAYS = 20  # a missing transcript means "nobody wrote" only this long: Claude deletes old transcripts
NOT_OWNER = {"peer", "task-notification"}  # `origin.kind` of an entry another session or the host wrote


def default_state_dir():
    return Path.home() / ".claude" / "pc-kit"


def load(state_dir):
    try:
        data = json.loads((state_dir / "service-session.json").read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(state_dir, data):
    state_dir.mkdir(parents=True, exist_ok=True)
    target = state_dir / "service-session.json"
    temp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    for wait in (0.05, 0.2, 0.5, None):
        try:
            return os.replace(temp, target)
        except PermissionError:  # the watcher reads the file right now
            if wait is None:
                raise
            time.sleep(wait)


def keep(state_dir, cse, session_id):
    """Make `cse` (local session id `session_id`, None when unknown) the PC Service conversation. The one kept until now goes
    to `empty` when it holds no owner message, else to `earlier`."""
    data = load(state_dir)
    old = str(data.get("session") or "")
    earlier = [x for x in data.get("earlier") or [] if x not in (cse, old)]
    empty = [x for x in data.get("empty") or [] if x.get("session") not in (cse, old)]
    if old and old != cse:
        if not may_hold_owner_message(data.get("id"), data.get("at")):
            empty.append({"session": old, "id": data["id"], "at": data["at"]})
        else:
            earlier.append(old)
    save(state_dir, {**data, "session": cse, "id": session_id, "at": time.time(), "earlier": earlier[-EARLIER_MAX:], "empty": empty})


def note_other(state_dir, cse, session_id, after_server_start):
    """A session of the PC Service server that is not PC Service started `after_server_start` seconds after the server (None:
    unknown): the server's spare one goes to `empty`, one the owner opened with «+» to `plus`."""
    data = load(state_dir)
    plus, empty = data.get("plus") or [], data.get("empty") or []
    if cse in plus or any(x.get("session") == cse for x in empty):
        return
    if session_id and after_server_start is not None and 0 <= after_server_start <= SPARE_START_SEC:
        now = time.time()
        data["empty"] = [*empty, {"session": cse, "id": session_id, "at": now, "after": now + SPARE_WAIT_SEC}]
    else:
        data["plus"] = [*plus, cse][-PLUS_MAX:]
    save(state_dir, data)


def local_id(pid, cse):
    """The local session id of the live process `pid` that serves `cse`, or None."""
    try:
        data = json.loads((Path.home() / ".claude" / "sessions" / f"{pid}.json").read_text(encoding="utf-8-sig"))
        if str(data.get("bridgeSessionId") or "").split("_", 1)[-1] == cse.split("_", 1)[-1]:
            return str(data["sessionId"])
    except (OSError, ValueError, KeyError):
        pass
    return None


def has_text(entry):
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return bool(content.strip())
    return any(isinstance(b, dict) and b.get("type") != "tool_result" for b in content or [])


def may_hold_owner_message(session_id, since):
    """False only when the transcript was read whole with no owner message in it, or is missing for a session kept (`since`,
    epoch) not long ago: nobody wrote in it."""
    if not session_id or not since:
        return True
    try:
        paths = list((Path.home() / ".claude" / "projects").glob(f"*/{session_id}.jsonl"))
        # The host's own copy of a Remote Control talk: 0 bytes while nothing was written in it.
        if not paths and any(x.stat().st_size for x in (Path.home() / ".claude" / "projects").glob(
                f"*/{session_id}/remote-control/{session_id}.jsonl")):
            return True
        if not paths and time.time() - float(since) > NO_TRANSCRIPT_DAYS * 86400:
            return True
        for path in paths:
            with open(path, encoding="utf-8") as lines:
                for line in lines:
                    if not line.strip():
                        continue
                    entry = json.loads(line)
                    if entry.get("type") == "queue-operation":  # a message that waited for its turn
                        text = str(entry.get("content") or "").lstrip()
                        if text and not text.startswith("<task-notification"):
                            return True
                        continue
                    if entry.get("type") != "user" or entry.get("isSidechain") or not has_text(entry):
                        continue
                    kind = (entry.get("origin") or {}).get("kind")
                    if kind not in NOT_OWNER and not (kind is None and entry.get("isMeta")):
                        return True
    except (OSError, ValueError, AttributeError, TypeError):
        return True
    return False


def archive(dev_kit, cse):
    """Archive the session with dev-kit's command: None when done, else why not."""
    try:
        run = subprocess.run([sys.executable, "-I", "-X", "utf8", str(dev_kit / "scripts" / "sessions.py"), "archive",
                              "--bridge", "session_" + cse.split("_", 1)[-1]], capture_output=True, timeout=ARCHIVE_SEC)
    except subprocess.TimeoutExpired:
        return f"no answer in {ARCHIVE_SEC} s"
    return " ".join((run.stdout + run.stderr).decode("utf-8", "replace").split()) or "?" if run.returncode else None


def tidy(state_dir, dev_kit):
    code = 0
    for row in load(state_dir).get("empty") or []:
        if float(row.get("after") or 0) > time.time():
            continue
        cse, tries = str(row.get("session") or ""), int(row.get("tries") or 0) + 1
        if cse == load(state_dir).get("session") or may_hold_owner_message(row.get("id"), row.get("at")):
            print(f"SERVICE-EMPTY-KEPT {cse} (it may hold a message of the owner)")
        else:
            failed = archive(dev_kit, cse)
            if failed is None:
                print(f"SERVICE-EMPTY-ARCHIVED {cse}")
            else:
                print(f"SERVICE-EMPTY-FAILED {cse} (try {tries} of {TRIES_MAX}): {failed[:200]}")
                code = 1
                if tries < TRIES_MAX:
                    data = load(state_dir)
                    for x in data.get("empty") or []:
                        if x.get("session") == cse:
                            x["tries"] = tries
                    save(state_dir, data)
                    continue
        data = load(state_dir)  # the hook may have written meanwhile
        data["empty"] = [x for x in data.get("empty") or [] if x.get("session") != cse]
        save(state_dir, data)
    return code


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["tidy"])
    parser.add_argument("--dev-kit", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, default=None)
    args = parser.parse_args()
    return tidy(args.state_dir or default_state_dir(), args.dev_kit)


if __name__ == "__main__":
    sys.exit(main())
