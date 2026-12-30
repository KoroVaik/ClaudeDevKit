"""The report clock of a Manager's progress reports (docs/features/task-time-left.md, "Progress reports"): how much work time is
left before its next `ПРОГРЕС` letter is due. Pure logic with the time passed in; `dev-kit-sessions` reads and writes the
file.

File `report-clock.json` next to the registry: {registry session id: {"left_s": work seconds left to the due report,
"at": epoch of the last update, "estimate_min": the latest estimate of the time left (the Lead's at `add --estimate`,
then each report's), "next_s": the interval the due counts from, "worked_s": work seconds since the last report,
"due_key": the key of the current due, "quiet": misses in a row passed over (below), "set": epoch when `add` or a report last set it}}. `check` re-reads the file
before it writes and keeps an entry set again meanwhile (merge), so a report sent during its run is not lost.

- `add --estimate <min>` starts it: the first report is due after FIRST_S of work (point 3: minute 10), key `start:<add
  time>`.
- Each `ПРОГРЕС` sent by `mail send` sets the next due to max(MIN_S, SHARE of the time left, `--next`) of work, key the
  letter id. A time left of GROWTH times the previous estimate or more is a growth (the letter comes at once).
- `check` runs `left_s` down only while the session works (see sessions.session_works); a step longer than MAX_STEP_S
  (the watcher was down) counts as MAX_STEP_S. At 0 the due is missed. While the session shows activity
  (sessions.shows_activity) the first QUIET_MISSES misses in a row wake nobody: the clock is armed again and the entry
  counts them in `quiet`. With no activity, or at the next miss, it prints `missed`; once that is marked delivered the
  count starts anew. Arming again: `next_s` more work, the key `<due_key>#m<n>`."""
import json
import os
import time

FILE = "report-clock.json"
FIRST_S = 600       # the first report: 10 minutes of work (owner's point 3)
MIN_S = 600         # reports no more often than once in 10 minutes of work (point 5)
SHARE = 0.3         # the next report after 30% of the time left (point 4)
GROWTH = 1.5        # an estimate that grew to this many times the previous one goes to the owner at once (point 8)
MIN_NEXT = 10       # minutes: the least `--next` a Manager may give
QUIET_MISSES = 2    # misses in a row of a session that shows activity which wake nobody; the next one wakes the Lead
MAX_STEP_S = 300    # one run-down step counts at most this much work


def read(path):
    """The clock map of the file, {} when it is absent, unreadable or not an object."""
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return {key: value for key, value in data.items() if isinstance(value, dict)} if isinstance(data, dict) else {}


def write(path, data):
    """Write the file through a temp file of this process; on Windows a reader holding the file open makes the replace
    fail for a moment, so it is tried again (as sessions.save). Raises OSError when it still fails."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temp = f"{path}.{os.getpid()}.tmp"
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1)
    for attempt in range(6):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            if attempt == 5:
                try:
                    os.remove(temp)
                except OSError:
                    pass
                raise
            time.sleep(0.05 * (attempt + 1))


def merge(read_before, mine, now_on_disk):
    """The map to write after a slow run-down: `mine` is `read_before` changed by `check`. An entry that `add` or a
    report set again meanwhile (its `set` differs from the one read) keeps the version on disk; an id that appeared on
    disk meanwhile is kept; an id `check` dropped is dropped only when it is unchanged on disk."""
    result = {}
    for key, entry in now_on_disk.items():
        before = read_before.get(key)
        if before is None or entry.get("set") != before.get("set"):
            result[key] = entry
        elif key in mine:
            result[key] = mine[key]
    return result


def start(clock, session_id, estimate_min, at, key):
    """Start the clock of a new task session (the Lead's first estimate)."""
    clock[session_id] = {"left_s": FIRST_S, "at": at, "estimate_min": estimate_min, "next_s": FIRST_S, "worked_s": 0,
                         "due_key": key, "set": at}


def interval(left_min, next_min=None):
    """Work seconds to the next report: max(MIN_S, SHARE of the time left, `--next`)."""
    return max(MIN_S, SHARE * left_min * 60, (next_min or 0) * 60)


def grew(clock, session_id, left_min):
    """Whether the time left is GROWTH times the session's previous estimate or more (False with no previous one)."""
    previous = (clock.get(session_id) or {}).get("estimate_min")
    return isinstance(previous, (int, float)) and previous > 0 and left_min >= GROWTH * previous


def report(clock, session_id, left_min, at, key, next_min=None):
    """A progress report came: the next due counts from now."""
    seconds = interval(left_min, next_min)
    clock[session_id] = {"left_s": seconds, "at": at, "estimate_min": left_min, "next_s": seconds, "worked_s": 0,
                         "due_key": key, "set": at}
    return seconds


def run_down(entry, at, working):
    """Count the time since the entry's last update as work when `working` (at most MAX_STEP_S); the entry's `at`
    becomes `at` either way."""
    step = min(max(0.0, at - float(entry.get("at") or at)), MAX_STEP_S)
    if working:
        entry["left_s"] = float(entry.get("left_s") or 0) - step
        entry["worked_s"] = float(entry.get("worked_s") or 0) + step
    entry["at"] = at


def overdue(entry):
    return float(entry.get("left_s") or 0) <= 0


def pass_quietly(entry):
    """Pass over a miss of a session that shows activity: True, with the clock armed again, for the first QUIET_MISSES
    misses in a row; False when this one is to be reported."""
    quiet = int(entry.get("quiet") or 0)
    if quiet >= QUIET_MISSES:
        return False
    rearm(entry)
    entry["quiet"] = quiet + 1
    return True


def rearm(entry):
    """Arm the clock again after a miss: another `next_s` of work, key `<base>#m<n>`; the count of quiet misses starts
    anew."""
    entry.pop("quiet", None)
    key = str(entry.get("due_key") or "")
    base, _, number = key.partition("#m")
    entry["due_key"] = f"{base}#m{int(number) + 1 if number.isdigit() else 2}"
    entry["left_s"] = float(entry.get("next_s") or MIN_S)


def missed_detail(entry, acts):
    """The detail of a `missed` line: `no report for N min of work (last estimate ~M min), no activity` or `..., active, miss 3 in a
    row` (`acts`: the session shows activity)."""
    worked = int(float(entry.get("worked_s") or 0) // 60)
    estimate = entry.get("estimate_min")
    shown = f"~{estimate:g} min" if isinstance(estimate, (int, float)) else "none"
    state = f"active, miss {QUIET_MISSES + 1} in a row" if acts else "no activity"
    return f"no report for {worked} min of work (last estimate {shown}), {state}"
