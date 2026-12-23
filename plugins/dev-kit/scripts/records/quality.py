"""Signs of how good the work was, one format for all (`quality_signals`; docs/features/ask-one-store-of-records.md).

    fill_tests(conn, deadline=None)   the test runs in the shell results imported since the last call; the rows added

Kinds (`bad` out of `total`; `detail`: numbers and names only):
- test_run (here): one summary line a test runner printed; bad 1 when a test failed. detail: tests, failed (when known).
  A run with no summary line (a build error, output sent elsewhere and never shown) gives no row: its result is unknown.
  So does a unittest run where every test is an error and none took time: a wrong module name or folder, not a failed
  test.
- owner_level (sources.py): one scored conversation of the retro slot's plugin (`talk-scores.jsonl`); bad: the owner's
  messages of level high or medium, total: his messages.
- bug_after_accept (a live line `quality` of the retro slot's plugin): an accepted task whose lines a later bug-fix commit
  had to change; session_id is the session of that task.

What counts as a test run. A summary line has the runner's own fixed form (SUMMARIES) and stands in the result of a shell
call that either starts a runner (RUNNER) or reads a log of its own session (`own_log`): a log of another session, a
document or a transcript may quote such a line. The same run is often shown twice (the run, then the tail of its log): a
line whose time is a second or more names one run of its session, and so do a scenario line (it holds its measured numbers)
and every line read from a log. A shorter run is told apart by its call, and so is a dotnet
or vitest run, whose time is not read: shown and then read from its log, it counts twice (about 1 in 100 of them).

Each transcript is looked at from `files.quality_pos` on, so a store filled before this table existed gets its old runs too,
at most BUDGET_S per import; a result's text is read from the transcript at `tool_calls.result_pos`, the store keeps none."""
import json
import re
import time

import db

BUDGET_S = 20  # seconds one import may spend here; the next import goes on
COMMIT_FILES = 100
SHELLS = ("Bash", "PowerShell")
# Bytes every line with a summary holds: the other results are not parsed. No \b before a word: the raw line has `\\nRan`.
HINT = re.compile(rb"Ran \d+ test|\d files in \d+s - |(?:Passed|Failed)!\s+- Failed:|Tests\b.{0,80}\(\d+\)"
                  rb"|(?:PASS|FAIL) [\w-]+ #\d+: ")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
RUNNER = re.compile(r"\bunittest\b|\brun-tests\.py\b|\bdotnet(?:\.exe)?[\"']?\s+(?:test|vstest)\b|\bvitest\b"
                    r"|\b(?:npm|npx|pnpm|yarn)(?:\.cmd)?\b[^\n;&|]*\btest\b"
                    r"|\btest[\w-]*\.(?:ps1|py|sh)\b|\btests?[\\/]|\.py\b[^\n;&|]* (?:run|check)\b")
# runner -> its summary line; groups: `tests`, `failed` (counts), `bad` (the word that says it failed), `time` (seconds)
SUMMARIES = (
    ("run-tests", re.compile(r"^(?P<tests>\d+) files in (?P<time>\d+)s - (?:OK|(?P<bad>FAILED): [^\n]*)[ \t]*$", re.M)),
    ("unittest", re.compile(r"^Ran (?P<tests>\d+) tests? in (?P<time>[\d.]+)s[ \t]*\n\s*(?:OK|(?P<bad>FAILED))"
                            r"(?: \([^)\n]*\))?[ \t]*$", re.M)),
    ("dotnet", re.compile(r"^[^\n]{0,40}?(?:Passed|(?P<bad>Failed))!\s+- Failed:\s*(?P<failed>\d+), Passed:\s*\d+,"
                          r" Skipped:\s*\d+, Total:\s*(?P<tests>\d+)[^\n]*$", re.M)),
    ("vitest", re.compile(r"^\s*Tests\s+(?:(?P<failed>\d+) failed[ |]*)?(?:\d+ passed[ |]*)?(?:\d+ (?:skipped|todo)[ |]*)*"
                          r"\((?P<tests>\d+)\)[ \t]*$", re.M)),
    ("scenario", re.compile(r"\b(?:PASS|(?P<bad>FAIL)) [\w-]+ #\d+: [^\n|]*")),
)
NO_TIME_S = 0.01  # a unittest run of errors only that took less than this never reached a test
NAMED_CHARS = 60  # a scenario line this long holds measured numbers, so it names its run
UNIT_FAILS = re.compile(r"\b(?:failures|errors)=(\d+)")


def runs_in(text):
    """The test runs whose summary lines stand in `text`: `[(runner, tests, failed or None, bad, line, named)]`; `named`:
    the line alone tells this run from others (module doc). The output of `run-tests` quotes the failed files' own summaries, so
    with its line there no unittest line counts."""
    text = ANSI.sub("", text).replace("\r", "")
    found = []
    for runner, pattern in SUMMARIES:
        if runner == "unittest" and found:
            continue
        for match in pattern.finditer(text):
            groups = match.groupdict()
            tests = int(groups.get("tests") or 1)
            if groups.get("tests") and not int(groups["tests"]):
                continue  # an empty selection is no run
            failed = int(groups.get("failed") or 0) or None
            if runner == "unittest" and groups["bad"]:
                failed = sum(int(count) for count in UNIT_FAILS.findall(match.group(0))) or None
                if failed == tests and "failures=" not in match.group(0) and float(groups["time"]) < NO_TIME_S:
                    continue
            line = " ".join(match.group(0).split())
            named = float(groups.get("time") or 0) >= 1 or (runner == "scenario" and len(line) >= NAMED_CHARS)
            found.append((runner, tests, failed, bool(groups.get("bad") or failed), line, named))
    return found


def own_log(command, session):
    """Whether a command reads files of its own session: the job folder, or a path that names the session."""
    return "CLAUDE_JOB_DIR" in command or session in command or f"jobs/{session[:8]}" in command.replace("\\", "/")


def blocks_at(handle, pos, wanted=None):
    """The content blocks of the transcript line at `pos`; [] when the line has not the bytes `wanted`, or is no message."""
    handle.seek(pos)
    raw = handle.readline()
    if wanted is not None and not wanted.search(raw):
        return []
    try:
        content = json.loads(raw)["message"]["content"]
    except (ValueError, KeyError, TypeError):
        return []
    return [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []


def result_text(blocks, call_id):
    for block in blocks:
        if block.get("type") == "tool_result" and block.get("tool_use_id") == call_id:
            content = block.get("content")
            if isinstance(content, str):
                return content
            return "\n".join(str(part.get("text") or "") for part in content or () if isinstance(part, dict))
    return ""


def command_of(blocks, call_id):
    for block in blocks:
        if block.get("type") == "tool_use" and block.get("id") == call_id and isinstance(block.get("input"), dict):
            return str(block["input"].get("command") or "")
    return ""


def file_rows(handle, calls):
    """The `quality_signals` rows of the shell calls of one open transcript."""
    rows = []
    for call in calls:
        found = runs_in(result_text(blocks_at(handle, call["result_pos"], HINT), call["call_id"]))
        if not found:
            continue
        command = command_of(blocks_at(handle, call["pos"]), call["call_id"])
        starts = bool(RUNNER.search(command))
        if not starts and not own_log(command, call["session_id"]):
            continue
        for index, (runner, tests, failed, bad, line, named) in enumerate(found):
            key = (f"test_run:{call['session_id']}:{db.short_hash(line)}" if named or not starts
                   else f"test_run:{call['call_id']}:{index}")
            detail = {"tests": tests, **({"failed": failed} if failed else {})}
            rows.append((key, call["result_ts"] or call["ts"], "test_run", call["project"], call["session_id"],
                         call["agent_id"] or None, int(bad), 1, runner, db.dump(detail), call["file_id"], call["result_pos"]))
    return rows


def fill_tests(conn, deadline=None):
    """Add the test runs of every transcript that grew since it was last looked at; stops between two files at `deadline`
    or after BUDGET_S. Commits as it goes."""
    end = time.monotonic() + BUDGET_S
    end = min(end, deadline) if deadline else end
    added = 0
    files = conn.execute("SELECT id, path, pos, quality_pos FROM files WHERE kind IN ('transcript', 'subagent')"
                         " AND pos > quality_pos ORDER BY mtime DESC").fetchall()
    for number, file in enumerate(files, 1):
        if time.monotonic() > end:
            break
        calls = conn.execute(
            "SELECT t.file_id, t.call_id, t.session_id, t.agent_id, COALESCE(s.project, t.project) AS project, t.ts,"
            " t.result_ts, t.pos, t.result_pos FROM tool_calls t LEFT JOIN sessions s ON s.session_id = t.session_id"
            f" WHERE t.file_id=? AND t.result_pos >= ? AND t.dup=0 AND t.result_chars > 0"
            f" AND t.tool IN ({','.join('?' * len(SHELLS))})"
            " ORDER BY t.result_pos", (file["id"], file["quality_pos"], *SHELLS)).fetchall()
        if calls:
            try:
                with open(file["path"], "rb") as handle:
                    rows = file_rows(handle, calls)
            except FileNotFoundError:  # a deleted transcript, or the old rows of a rewritten one: nothing left to read
                rows = []
            except OSError:  # locked for a moment: the next import tries again
                continue
            for row in rows:
                added += conn.execute(
                    "INSERT OR IGNORE INTO quality_signals(key, ts, kind, project, session_id, agent_id, bad, total, place,"
                    " detail, file_id, pos) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", row).rowcount
        conn.execute("UPDATE files SET quality_pos=? WHERE id=?", (file["pos"], file["id"]))
        if number % COMMIT_FILES == 0:
            conn.commit()
    conn.commit()
    return added
