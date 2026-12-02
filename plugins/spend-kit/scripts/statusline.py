"""The spend-kit status line: shows the weekly subscription use and logs it for `spend-kit` to fit the weekly limit.

    spend-kit-statusline      reads the status line JSON from stdin (Claude Code runs it on each turn)

For subscribers the JSON holds `rate_limits.seven_day.used_percentage` (0-100) and `rate_limits.seven_day.resets_at`
(Unix epoch seconds), and the same two for `five_hour` (plugins/dev-kit/claude-facts.md, "The status line JSON holds
the subscription limits"). The script prints
one line, `тиждень: 23%`, and appends one line to `usage-log.jsonl` only when the weekly per cent rose within the
window of the last log line (reset times under SAME_WINDOW_S apart) or a newer window began. A lower per cent in the
same window, and a window older than the last line's by SAME_WINDOW_S or more (a stale reading from an idle parallel
session), are not logged:

    {"ts": "<UTC ISO>", "week_pct": 23.0, "week_resets": <as given>, "five_hour_pct": 41.0 or null,
     "five_hour_resets": <as given or null>}

The 5-hour reading is also logged on its own, with `"five_only": true`, when it is FIVE_LOG_FROM per cent or more and
it rose within the 5-hour window of the last line or a newer 5-hour window began (same rules as the weekly one); the
Pult watcher's limit notices read it (`limit_notices.py notices`, docs/features/wind-down-at-weekly-limit.md). A
reader of the weekly pace (the limit fit) skips `five_only` lines: their weekly per cent did not rise.

A reading the log skips goes to the store of records as a live line of kind `usage_reading` (`record_events.py`: the
same four numbers and `session`), unless it equals this session's last such line of the last LIVE_REPEAT_S seconds
(looked up in the last LIVE_TAIL_BYTES of the live file).

Log folder: env DEV_KIT_USAGE_LOG, else the spend-kit data folder `~/.claude/spend-kit` (`spend_dir.py`; a log still in
`~/.claude/dev-kit` is copied there once, when the new one is missing). Parallel sessions may
write at once: the last line is read from the end of the file and a new line is appended in one write. Without
`rate_limits` it prints an empty line and writes nothing. It never raises: any error gives an
empty line and exit 0. It reads no transcript, so it stays fast.
"""
import datetime
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run as a file: its folder is on the path, this makes it sure
import record_events  # noqa: E402
import spend_dir  # noqa: E402

USAGE_ENV = "DEV_KIT_USAGE_LOG"  # an override of the log folder, kept under its old name for the tests and old setups
LOG_NAME = "usage-log.jsonl"
SAME_WINDOW_S = 3600  # reset times under this far apart are one weekly window
TAIL_BYTES = 4096  # a log line is about 130 bytes; this holds the last few
FIVE_LOG_FROM = 80  # a 5-hour reading alone is logged only from this per cent (the notices start at 90)
LIVE_KIND = "usage_reading"
LIVE_REPEAT_S = 60  # an equal skipped reading of one session is recorded once in this time
LIVE_TAIL_BYTES = 16384
READING = ("week_pct", "week_resets", "five_hour_pct", "five_hour_resets")


def log_file():
    if os.environ.get(USAGE_ENV):
        return Path(os.environ[USAGE_ENV]) / LOG_NAME
    path = spend_dir.data_dir() / LOG_NAME
    spend_dir.migrate_file(LOG_NAME, path)
    spend_dir.migrate_api_files()  # the API spend log and credits.md move on the first run of any spend-kit part
    return path


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def last_reading(path):
    """The last complete JSON line of the log, or None."""
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - TAIL_BYTES))
            data = handle.read()
    except OSError:
        return None
    for raw in reversed(data.splitlines()):
        try:
            entry = json.loads(raw)
        except ValueError:
            continue  # a cut first line of the tail, or a damaged line
        if isinstance(entry, dict):
            return entry
    return None


def worth_logging(before, pct, resets):
    """Whether a reading differs from the last log line enough to be logged (see the module doc)."""
    if not before:
        return True
    last_pct, last_resets = number(before.get("week_pct")), number(before.get("week_resets"))
    if number(resets) is None or last_resets is None or last_pct is None:
        return before.get("week_pct") != pct or before.get("week_resets") != resets
    if abs(resets - last_resets) < SAME_WINDOW_S:  # the same window; its reset time jitters
        return pct > last_pct
    return resets > last_resets  # a new window starts; an older one is a stale reading of an idle session


def five_worth_logging(before, pct, resets):
    """Whether a 5-hour reading is worth a `five_only` line when the weekly one is not (see the module doc)."""
    if number(pct) is None or pct < FIVE_LOG_FROM or number(resets) is None:
        return False
    last_pct = number(before.get("five_hour_pct")) if before else None
    last_resets = number(before.get("five_hour_resets")) if before else None
    if last_resets is None or last_pct is None:
        return True
    if abs(resets - last_resets) < SAME_WINDOW_S:
        return pct > last_pct
    return resets > last_resets


def recorded_lately(path, session, reading):
    """Whether this session's last `usage_reading` in the tail of the live file is equal and under LIVE_REPEAT_S old."""
    try:
        with open(path, "rb") as handle:
            handle.seek(max(0, handle.seek(0, os.SEEK_END) - LIVE_TAIL_BYTES))
            data = handle.read()
    except OSError:
        return False
    for raw in reversed(data.splitlines()):
        if LIVE_KIND.encode() not in raw:
            continue
        try:
            entry = json.loads(raw)
        except ValueError:
            continue  # a cut first line of the tail, or a damaged line
        if not isinstance(entry, dict) or entry.get("kind") != LIVE_KIND or entry.get("session") != session:
            continue
        written = datetime.datetime.fromisoformat(entry["ts"].replace("Z", "+00:00"))
        age = (datetime.datetime.now(datetime.timezone.utc) - written).total_seconds()
        return age < LIVE_REPEAT_S and all(entry.get(name) == reading[name] for name in READING)
    return False


def record_skipped(session, row):
    """Append a reading the log skips to the store of records (module doc); never raises."""
    try:
        path = record_events.live_path()
        reading = {name: row[name] for name in READING}
        if path is not None and not recorded_lately(path, session, reading):
            record_events.append(LIVE_KIND, source="statusline", session=session, **reading)
    except Exception:  # the status line must not fail for a record
        pass


def record(data):
    """Log the weekly reading of one status line JSON when it changed; return the weekly per cent or None."""
    limits = data.get("rate_limits") if isinstance(data, dict) else None
    week = limits.get("seven_day") if isinstance(limits, dict) else None
    pct = number(week.get("used_percentage")) if isinstance(week, dict) else None
    if pct is None:
        return None
    resets = week.get("resets_at")
    five = limits.get("five_hour")
    five_pct = number(five.get("used_percentage")) if isinstance(five, dict) else None
    five_resets = five.get("resets_at") if isinstance(five, dict) else None
    path = log_file()
    before = last_reading(path)
    row = {"ts": None, "week_pct": pct, "week_resets": resets, "five_hour_pct": five_pct, "five_hour_resets": five_resets}
    if not worth_logging(before, pct, resets):
        if not five_worth_logging(before, five_pct, five_resets):
            record_skipped(data.get("session_id"), row)
            return pct
        row["five_only"] = True
    path.parent.mkdir(parents=True, exist_ok=True)
    row["ts"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = json.dumps(row) + "\n"
    with open(path, "ab") as handle:
        handle.write(line.encode("utf-8"))
    return pct


def main(stdin=None, stdout=None):
    stdout = stdout or sys.stdout
    text = ""
    try:
        data = json.loads((stdin or sys.stdin.buffer).read())  # bytes: the console code page may not read the JSON
        pct = record(data)
        if pct is not None:
            text = f"тиждень: {pct:.0f}%"
    except Exception:  # a status line must never fail the session
        text = ""
    if hasattr(stdout, "reconfigure"):
        stdout.reconfigure(encoding="utf-8", errors="replace")
    print(text, file=stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
