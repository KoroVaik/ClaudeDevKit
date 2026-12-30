"""The importer of every source that is not a transcript: logs, registries, spend and limit files, jobs, live records.

    import_all(conn, deadline=None)   (rows added or changed, errors): one transaction per source file; a file that fails is
                                      rolled back, marked in `files.error` and reported, and the rest still imports

Read only; a missing file is fine, a bad line is skipped, a re-import adds nothing. Formats: the programs that write the
files. The watchdog's log is in serverlog.py, prices and limit readings in usage.py. `deadline`: a time.monotonic() value;
the import stops between two files once past it."""
import json
import os
import re
import sqlite3
import time
from pathlib import Path

import db
import events
import serverlog
import usage
from kinds import PROBLEM_KINDS
from usage import slot_plugin  # dev-kit's scripts/slot_plugin.py (usage.py puts its folder on the path)

TRACKER_ENV = "RECORDS_TOKENTRACKER_DIR"
FLAG_CHARS = 200  # a longer job flag is a text (a prompt), not a setting
DETAIL_CHARS = 200
LINE_ERRORS = (ValueError, TypeError, KeyError, AttributeError, OverflowError)  # what a bad line raises
BAD_VALUE = (sqlite3.IntegrityError, sqlite3.InterfaceError, sqlite3.ProgrammingError)
notes = []  # import problem lines that are no failure of a file (a live line the store refuses); import_all reports them


# ---------------------------------------------------------------- writing

def scalar(value):
    return db.dump(value) if isinstance(value, (dict, list)) else value


def add(conn, table, **cols):
    """1 when the row is new, 0 when it is there already (or the table's checks refuse it)."""
    return conn.execute(f"INSERT OR IGNORE INTO {table}({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
                        [scalar(value) for value in cols.values()]).rowcount


def upsert(conn, table, keys, **cols):
    """1 when the row is new or differs from the stored one."""
    rest = [name for name in cols if name not in keys]
    changes = ", ".join(f"{name}=excluded.{name}" for name in rest)
    differs = " OR ".join(f"{table}.{name} IS NOT excluded.{name}" for name in rest)
    return conn.execute(f"INSERT INTO {table}({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})"
                        f" ON CONFLICT({', '.join(keys)}) DO UPDATE SET {changes} WHERE {differs}",
                        [scalar(value) for value in cols.values()]).rowcount


def rest_of(record, *known):
    left = {key: value for key, value in record.items() if key not in known}
    return db.dump(left) if left else None


def each_line(conn, path, kind, handle, project=None):
    """Run `handle(object, row)` on every new JSON line; `row` holds file_id and pos."""
    got = db.read_new(conn, path, kind, project)
    if not got:
        return 0
    row, lines, finish = got
    added = 0
    for pos, line in lines:
        try:
            record = json.loads(line.decode("utf-8-sig", "replace"))
            if isinstance(record, dict):
                added += handle(record, {"file_id": row["id"], "pos": pos})
        except (*LINE_ERRORS, *BAD_VALUE):
            continue
    finish()
    return added


def whole(conn, path, kind, handle, project=None):
    """Run `handle(parsed JSON, file id)` on a changed whole-file source."""
    got = db.changed(conn, path, kind, project)
    if not got:
        return 0
    row, text, finish = got
    added = handle(json.loads(text), row["id"])
    finish()
    return added


# ---------------------------------------------------------------- dev-kit

def registry_project(folder, records):
    """The project of a registry folder (`<lower-case name>-<hash>`): the spelling its own worktrees use, else the folder's."""
    slug = re.sub(r"-[0-9a-f]{10}$", "", folder)
    names = (db.project_name(record.get("worktree")) for record in records if isinstance(record, dict))
    return next((name for name in names if name and name.lower() == slug.lower()), slug)


def registry(conn, path):
    known = ("name", "worktree", "task", "task_id", "reason", "owner", "parent", "predecessor", "status")

    def handle(records, file_id):
        if not isinstance(records, list):
            raise ValueError("not a list of sessions")
        project = registry_project(path.parent.name, records)
        added = 0
        for record in records:
            if not isinstance(record, dict) or not record.get("id"):
                continue
            cols = {key: record.get(key) for key in known}
            cols["task"] = events.plan_word(cols["task"])  # a task given as words is a text: not stored (nor in `data`)
            added += upsert(conn, "registry", ("session_id", "project_dir"), session_id=record["id"], project=project,
                            project_dir=path.parent.name, **cols,
                            started=db.utc(record.get("started")), ended=db.utc(record.get("ended")),
                            data=rest_of(record, "id", "started", "ended", *known), file_id=file_id)
        return added
    return whole(conn, path, "registry", handle)


def refusals(conn, path):
    """Without the reason itself (an agent's text): its length, and the pointer to the line."""
    row = conn.execute("SELECT project FROM registry WHERE project_dir=? LIMIT 1", (path.parent.name,)).fetchone()
    project = row[0] if row else registry_project(path.parent.name, [])

    def handle(record, at):
        return add(conn, "refusals", ts=db.utc(record.get("time")), session_id=record.get("session"), name=record.get("name"),
                   project=project, data=db.dump({"reason_chars": len(record.get("reason") or "")}), **at)
    return each_line(conn, path, "refusals", handle, project)


# ---------------------------------------------------------------- the paid-api and retro slots' plugins

def usage_log(conn, path):
    return each_line(conn, path, "usage-log", lambda record, at: reading(conn, record, "log", at))


def reading(conn, record, source, at):
    ts = db.utc(record["ts"])
    if conn.execute("SELECT 1 FROM usage_readings WHERE ts=? AND source=? AND week_pct IS ? AND five_hour_pct IS ?",
                    (ts, source, record.get("week_pct"), record.get("five_hour_pct"))).fetchone():
        return 0  # UNIQUE takes two NULLs for different values
    return add(conn, "usage_readings", ts=ts, source=source,
               **{key: record.get(key) for key in ("week_pct", "week_resets", "five_hour_pct", "five_hour_resets", "five_only")},
               **at)


def weekly(conn, path):
    def handle(record, at):
        return add(conn, "weekly", start=db.utc(record["start"]), end=db.utc(record.get("end")), pct=record.get("pct"),
                   units=record.get("units"), limit_units=record.get("limit_units"),
                   data=rest_of(record, "start", "end", "pct", "units", "limit_units"), file_id=at["file_id"])
    return each_line(conn, path, "weekly", handle)


def experiments(conn, path):
    def handle(record, at):
        return add(conn, "experiments", ts=db.utc(record.get("time")), session_id=record.get("session"),
                   **{key: record.get(key) for key in ("type", "variant", "model", "effort", "task")},
                   data=rest_of(record, "time", "session", "type", "variant", "model", "effort", "task"), **at)
    return each_line(conn, path, "experiments", handle)


def api_calls(conn, path, prices):
    """A line copied from the old log to the new one is one call. The id of a batch call is the caller's own and repeats
    across batches, so it counts with its time and tokens."""
    def handle(record, at):
        request = record.get("request_id")
        tokens = {field: int(record.get(field) or 0) for field in usage.TOKEN_FIELDS}
        key = request
        if not request or record.get("batch"):
            key = f"{request or ''}:" + db.short_hash(db.dump([record.get("ts"), record.get("model"), record.get("key"), tokens]))
        cost = record.get("cost_usd")
        return add(conn, "api_calls", key=key, ts=db.utc(record.get("ts")), project=record.get("project"),
                   api_key_name=record.get("key"), model=record.get("model"), batch=1 if record.get("batch") else 0, **tokens,
                   cost_usd=usage.cost_usd(record, prices) if cost is None else cost, source=record.get("source"),
                   request_id=request, **at)
    return each_line(conn, path, "api-calls", handle)


def dollars(text):
    return float(text.replace(",", ""))


def credit_line(text):
    """(date, the numbers and key names) of one `- <date> | ...` line of credits.md, or None; free text is left out."""
    match = re.match(r"- (\d{4}-\d\d-\d\d) \| (.*)", text)
    if not match:
        return None
    body, data = match[2], {"date": match[1]}
    money = r"\$([\d,]+(?:\.\d+)?)"
    for key, pattern in (("balance_usd", rf"balance {money}"), ("promotional_usd", rf"{money} promotional"),
                         ("credit_left_usd", rf"{money} left of"), ("credit_usd", rf"left of {money}"),
                         ("spent_30d_usd", rf"spent 30d {money}")):
        found = re.search(pattern, body)
        if found:
            data[key] = dollars(found[1])
    expires = re.search(r"expires (\d{4}-\d\d-\d\d)", body)
    if expires:
        data["credit_expires"] = expires[1]
    by = re.search(r"spent 30d \S+ by ([^|]+)", body)
    if by:
        data["spent_by"] = [name.strip() for name in by[1].split(",")]
    pairs = re.search(r"reconciled 30d Console/log: ([^|]+)", body)
    if pairs:
        data["reconciled"] = [{"key": name.strip(), "console_usd": dollars(console),
                               "log_usd": dollars(log) if log else None, "gap": bool(gap)}
                              for name, console, log, gap in
                              re.findall(rf"([^;$]+?) {money}/(?:{money}|-)( gap)?", pairs[1])]
    return match[1], data


def credits(conn, path):
    got = db.changed(conn, path, "credits")
    if not got:
        return 0
    row, text, finish = got
    added = 0
    for line in text.splitlines():
        parsed = credit_line(line)
        if parsed:
            added += add(conn, "credits", date=parsed[0], data=db.dump(parsed[1]), file_id=row["id"])
    finish()
    return added


def spend_session(conn, path):
    def handle(record, file_id):
        return upsert(conn, "spend_sessions", ("session_id",), session_id=record.get("session") or path.stem,
                      project=db.project_name(record.get("cwd")), units=record.get("units"),
                      data=rest_of(record, "session", "cwd", "units"), file_id=file_id)
    return whole(conn, path, "spend-session", handle)


def daily(conn, path):
    def handle(state, _):
        return sum(upsert(conn, "daily_units", ("day", "key"), day=day, key=key, data=db.dump(row))
                   for day, rows in (state.get("daily") or {}).items() for key, row in rows.items())
    return whole(conn, path, "spend-state", handle)


def retro_done(conn, path):
    def handle(record, at):
        return add(conn, "retro_done", date=record.get("date"), rule_set=record.get("set"), key=record.get("key"),
                   action=record.get("action"), **at)
    return each_line(conn, path, "retro-done", handle)


def talk_scores(conn, path):
    """The scored conversations: how many of the owner's messages were a correction (levels high and medium). The file names
    a session by its first 8 characters; a line whose session is not known, or fits two, is left out."""
    def handle(record, at):
        short, levels = str(record.get("session") or ""), record.get("levels") or {}
        total = int(record.get("messages") or 0)
        if not re.fullmatch(r"[0-9a-f]{8}", short) or not total:
            return 0
        rows = conn.execute("SELECT session_id, project FROM sessions WHERE session_id >= ? AND session_id < ? LIMIT 2",
                            (short, short + "g")).fetchall()
        if len(rows) != 1:
            return 0
        return add(conn, "quality_signals", key=f"owner_level:{short}:{record['run']}", ts=db.utc(record["run"]),
                   kind="owner_level", project=rows[0]["project"], session_id=rows[0]["session_id"],
                   bad=int(levels.get("high") or 0) + int(levels.get("medium") or 0), total=total, place=record.get("kind"),
                   detail={key: levels[key] for key in ("high", "medium", "low", "hint", "none") if key in levels}, **at)
    return each_line(conn, path, "talk-scores", handle)


# ---------------------------------------------------------------- jobs

def job_state(conn, path):
    job = path.parent.name

    def handle(state, file_id):
        flags = [flag for flag in state.get("respawnFlags") or [] if isinstance(flag, str) and len(flag) <= FLAG_CHARS]
        cols = {"session_id": state.get("sessionId"), "state": state.get("state"), "created": db.utc(state.get("createdAt")),
                "template": state.get("template"), "cli_version": state.get("cliVersion"), "respawn_flags": db.dump(flags)}
        last = conn.execute(f"SELECT {', '.join(cols)} FROM job_states WHERE job_id=? ORDER BY rowid DESC LIMIT 1", (job,)).fetchone()
        if last and dict(last) == cols:
            return 0
        ts = db.utc(state.get("updatedAt"))
        return add(conn, "job_states", job_id=job, ts=ts, **cols, data_hash=db.short_hash(db.dump([ts, cols])), file_id=file_id)
    return whole(conn, path, "job-state", handle)


def job_timeline(conn, path):
    job = path.parent.name
    row = conn.execute("SELECT session_id FROM job_states WHERE job_id=? ORDER BY rowid DESC LIMIT 1", (job,)).fetchone()

    def handle(record, at):
        return add(conn, "job_timeline", job_id=job, ts=db.utc(record.get("at")), state=record.get("state"),
                   session_id=row[0] if row else None, **at)
    return each_line(conn, path, "job-timeline", handle, None)


def daemon_log(conn, path):
    if not path.exists():
        return 0
    head = db.head_hash(path)
    got = db.read_new(conn, path, "daemon.log")
    if not got:
        return 0
    row, lines, finish = got
    added = 0
    for pos, line in lines:
        match = re.match(r"\[([^\]]+)\] \[([^\]]+)\] (.*)", line.decode("utf-8-sig", "replace"))
        if not match:
            continue
        text = match[3]
        worker = re.match(r"bg (spawned|settled|retire) ([0-9a-f]{8})\b:?\s*(.*)", text)
        if worker:
            event, job, detail = worker.groups()
        else:
            event = re.match(r"(?:bg: ?|bg )?[─ ]*([^0-9(=\\─]*)", text)[1].strip(" :,-")
            job, detail = None, text
        added += add(conn, "daemon_events", ts=db.utc(match[1]), area=match[2], event=event, job_id=job,
                     detail=detail[:DETAIL_CHARS] or None, line_hash=db.short_hash(f"{head}:{pos}"), file_id=row["id"], pos=pos)
    finish()
    return added


# ---------------------------------------------------------------- the other usage tool

def tracker_dir():
    return Path(os.environ[TRACKER_ENV]) if os.environ.get(TRACKER_ENV) else Path.home() / ".tokentracker" / "tracker"


def usage_history(conn, path):
    """Cumulative rows: the last one of a key wins. queue.jsonl has a row per model, project.queue.jsonl per project."""
    def handle(record, at):
        if not record.get("hour_start"):
            return 0
        project = record.get("project_key") or record.get("project_ref")
        key = "|".join(str(part or "") for part in (record.get("source"), project, record.get("model"), record["hour_start"]))
        return upsert(conn, "usage_history", ("key",), key=key, ts=db.utc(record["hour_start"]),
                      project=project.rsplit("/", 1)[-1] if project else None, model=record.get("model"),
                      data=rest_of(record, "hour_start", "model"), file_id=at["file_id"])
    return each_line(conn, path, "usage-history", handle)


# ---------------------------------------------------------------- live records

def live(conn, path):
    common = ("ts", "kind", "source", "project", "session", "name", "reason")

    def handle(record, at):
        session = record.get("session")
        record["project"] = record.get("project") or session_project(conn, session)
        ts = db.utc(record.get("ts"))
        cursor = conn.execute(
            "INSERT OR IGNORE INTO live_events(ts, kind, source, project, session_id, name, reason, data, file_id, pos)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            [ts, *(scalar(record.get(key)) for key in common[1:]), rest_of(record, *common), at["file_id"], at["pos"]])
        if not cursor.rowcount:
            return 0
        return 1 + live_row(conn, record, ts, cursor.lastrowid, at)
    return each_line(conn, path, "live", handle)


def session_project(conn, session):
    if not session:
        return None
    for table, order in (("registry", "started"), ("sessions", "last_ts")):
        row = conn.execute(f"SELECT project FROM {table} WHERE session_id=? AND project IS NOT NULL ORDER BY {order} DESC LIMIT 1",
                           (scalar(session),)).fetchone()
        if row:
            return row[0]
    return None


def live_row(conn, record, ts, live_id, at):
    """The row of a live kind that has a table of its own; a line its table refuses stays a live event only."""
    kind, session, project = record.get("kind"), record.get("session"), record.get("project")
    try:
        if kind == "usage_reading":
            return reading(conn, record, "live", at)
        if kind == "outcome":
            return add(conn, "task_outcomes", ts=ts, project=project, session_id=session, name=record.get("name"),
                       task_id=record.get("task_id"), outcome=record.get("outcome"), reason=record.get("reason"), live_id=live_id)
        if kind == "estimate":
            return add(conn, "task_estimates", ts=ts, project=project, session_id=session, name=record.get("name"),
                       source=record.get("source"), minutes=record.get("minutes"), reason=record.get("reason"), live_id=live_id)
        if kind == "model_call":
            return model_call(conn, record, ts, at)
        if kind == "quality":
            return add(conn, "quality_signals", key=record["key"], ts=ts, kind=record.get("signal"), project=project,
                       session_id=session, bad=record["bad"], total=record["total"], place=record.get("place"),
                       detail=record.get("detail"), **at)
        if kind == "problem":
            if record.get("problem_kind") not in PROBLEM_KINDS:  # a word nobody lists: one import problem line, no row
                notes.append(f"live.jsonl: problem {str(record.get('key'))[:60]!r} has a kind that is not in the list: "
                             f"{str(record.get('problem_kind'))[:40]!r}")
                return 0
            new = add(conn, "problems", key=record.get("key"), ts=ts, kind=record.get("problem_kind"), project=project,
                       session_id=session, agent_id=record.get("agent"), source=record.get("source"),
                       task=events.task_word(record.get("task")),
                       **{key: record.get(key) for key in ("place_kind", "place", "cost_units", "cost_usd", "detail", "reason")})
            if not new and record.get("cost_units") is not None:  # a sign that grew since it was first seen
                conn.execute("UPDATE problems SET cost_units=?, detail=COALESCE(?,detail) WHERE key=? AND COALESCE(cost_units,0)<?",
                             (scalar(record["cost_units"]), scalar(record.get("detail")), scalar(record.get("key")),
                              scalar(record["cost_units"])))
            return new
        if kind == "problem_update":
            new = {key: scalar(record[key]) for key in ("cause", "fix", "status", "item") if record.get(key) is not None}
            if new:
                return conn.execute(f"UPDATE problems SET {', '.join(f'{key}=?' for key in new)}, updated=? WHERE key=?",
                                    (*new.values(), ts, scalar(record.get("key")))).rowcount
    except (*LINE_ERRORS, *BAD_VALUE):
        pass
    return 0


def model_call(conn, record, ts, at):
    """A headless call that leaves no transcript (a script's `claude -p --no-session-persistence`) as one message of a session of
    its own, so every spend view counts it. `session`: the id the call's reply names, `name`: what the views show for it."""
    session = record.get("session") or f"call-{at['file_id']}-{at['pos']}"
    tokens = {key: int(record.get(key) or 0) for key in ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")}
    written = tokens["cache_write_5m"] + tokens["cache_write_1h"]
    add(conn, "sessions", session_id=session, project=record.get("project"), name=record.get("name"), entrypoint="model_call",
        first_ts=ts, last_ts=ts)
    return add(conn, "messages", file_id=at["file_id"], message_id=f"call-{at['pos']}", session_id=session, ts=ts, last_ts=ts,
               project=record.get("project"), model=record["model"], entrypoint="model_call", cache_write=written, cache_cc=1,
               input_last=tokens["input"], output_last=tokens["output"], cache_read_last=tokens["cache_read"],
               cache_write_last=written, pos=at["pos"], last_pos=at["pos"], **tokens)


# ---------------------------------------------------------------- the import

def watcher_path(root, rel):
    """`rel` in the watcher slot's data folder under `root`; None when no plugin fills the watcher slot."""
    name = slot_plugin.data_name("watcher")
    return root / name / rel if name else None


def steps(conn, prices):
    """(path, import function) of every source, in order: the registry first, the logs and live lines read it. The
    sources of a slot no plugin fills are left out."""
    root = db.claude_dir()
    spend_name, retro_name = slot_plugin.data_name("paid-api"), slot_plugin.data_name("retro")
    spend, logs = root / spend_name if spend_name else None, watcher_path(root, "logs")
    for path in sorted(root.glob("dev-kit/*/sessions.json")):
        yield path, registry
    for path in sorted(root.glob("dev-kit/*/refusals.jsonl")):
        yield path, refusals
    if logs:
        server_log, rotated = logs / "servers.log", logs / "servers.log.old"

        def rotated_log(conn, path):
            db.note_rotation(conn, server_log, path, "servers.log")
            return serverlog.import_log(conn, path)

        yield logs / "servers.old-repo.log", serverlog.import_log
        yield rotated, rotated_log
        yield server_log, serverlog.import_log
    if spend:
        yield spend / "usage-log.jsonl", usage_log
        yield spend / "weekly.jsonl", weekly
        yield spend / "experiments.jsonl", experiments
    for folder in (spend, root / "dev-kit"):
        if folder:
            yield folder / "api-calls.jsonl", lambda conn, path: api_calls(conn, path, prices)
    if spend:
        yield spend / "credits.md", credits
        for path in sorted(spend.glob("sessions/*.json")):
            yield path, spend_session
        yield spend / "state.json", daily
    for path in sorted(root.glob("jobs/*/state.json")):
        yield path, job_state
    for path in sorted(root.glob("jobs/*/timeline.jsonl")):
        yield path, job_timeline
    yield root / "daemon.log", daemon_log
    if retro_name:
        yield root / retro_name / "done.jsonl", retro_done
        for path in sorted((root / retro_name).glob("*/talk-scores.jsonl")):
            yield path, talk_scores
    for name in ("queue.jsonl", "project.queue.jsonl"):
        yield tracker_dir() / name, usage_history
    yield db.data_dir() / db.LIVE_NAME, live


def import_file(conn, path, step, errors):
    """One source file in its own transaction; a failure is rolled back, marked and reported."""
    seen = len(notes)
    try:
        if not path.exists():
            return 0
        with open(path, "rb") as handle:  # db.read_new takes an unreadable file for an empty one
            handle.read(1)
        added = step(conn, path)
        conn.commit()
        return added
    except FileNotFoundError:  # deleted between the listing and the read
        conn.rollback()
        del notes[seen:]  # its lines are read again, so their notes come again
        return 0
    except Exception as exc:
        conn.rollback()
        del notes[seen:]
        text = f"{path.name}: {type(exc).__name__}: {exc}"
        errors.append(f"{path.as_posix()}: {type(exc).__name__}: {exc}")
        try:
            db.mark(conn, db.file_row(conn, path, "unknown")["id"], error=text)
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
        return 0


def after(conn, prices):
    usage.fill_weights(conn, prices)
    usage.price_calls(conn, prices)
    return usage.fill_usage(conn)


def import_all(conn, deadline=None):
    errors, count = [], 0
    notes.clear()

    def late():
        return deadline is not None and time.monotonic() > deadline
    conn.commit()
    prices = usage.load_prices()
    for path, step in steps(conn, prices):
        if late():
            break
        count += import_file(conn, path, step, errors)
    else:
        if not late():
            try:
                count += after(conn, prices)
                conn.commit()
            except Exception as exc:
                conn.rollback()
                errors.append(f"usage: {type(exc).__name__}: {exc}")
    errors.extend(notes)
    notes.clear()
    return count, errors
