"""What the store derives from its own rows after an import: the per-model rates and the per-day spend rollup the views
use, and the new kinds of `problems` (docs/features/ask-one-store-of-records.md, "Every problem in one format"). Facts only: names and numbers, no texts.

    fill_rates(conn)                 `model_rates`: what one token of each model id costs (units and list-price USD)
    fill_rollup(conn, since, ...)    `spend_rollup`: messages added up per day, project, session, helper, model, skill
    derive_problems(conn, advance)   both of the above, then INSERT OR IGNORE of the problem rows below; returns the
                                     number of problem rows added (the caller commits)

Kinds and the rule of each (`place_kind` / `place`; every row has the project, session and helper id of its source row):
- cold_cache (helper|session / helper type or session name): a message that wrote at least COLD_WRITE cache tokens, more
  than it read, and either carries a `cache_miss_reason` (not 'unavailable', which is no reason) or came after a pause
  longer than the cache lives (5 minutes; one hour when the message or the one before it wrote a 1-hour cache). The first
  message of a session or helper is never cold: its write is the context being built. Cost: the cache write minus what
  reading the same tokens would have cost. 50,000 tokens is about 0.25 USD list price on a cache write: under it a cold
  cache is noise (measured on the real history, see the counts in the task report).
- compaction (session / name): a compact_boundary record; detail: trigger, tokens before and after, duration.
- api_error (api / '<error> <http status>'): an assistant row that is an API error message, or an api_error system record
  (these hold the retries: detail has attempt / maxRetries when the record has them).
- model_refusal (model / model id): a message of a real model that stopped with `refusal` (the local '<synthetic>' notice
  of it is no second event); detail: the refusal category and the model it fell back to, from the matching
  model_refusal_fallback record (same request id) when there is one.
- tool_denied (tool / tool name): a tool call the user or a rule refused; detail: the denial kind.
- long_wait (tool / tool name, `Bash:<program>` for shells): a tool call whose result came more than LONG_WAIT_S seconds
  after it was made. The owner's own waits (AskUserQuestion, ExitPlanMode) and helper runs (Agent, Task: work, not a
  wait) are left out; a turn that waits for a message is not counted separately (the tool call it waits in is).
- wake_failed (wake / target name): a WAKE-FAILED log line.
- move_failed (move / target name): a MOVE-FAILED, HANDOFF-FAILED, HANDOFF-TIMEOUT, RESTART-LEAD-FAILED or
  RESTART-LEAD-TIMEOUT log line.
`task_redone` and `task_cancelled` come from the Lead's live lines; the other kinds from the scripts that write them.

Incremental: `derive_state` keeps, per source, the last row time (messages, system records, tool calls) or log row id it
has looked at. A run looks at rows from that time minus OVERLAP_H hours (tool calls: OVERLAP_CALL_H, a call's result may
come long after it), so a late row is still found; the stable `key` of a problem and INSERT OR IGNORE make the overlap
harmless. With `advance` False (the import was cut short, so older files may still come) the pointers stay."""
import datetime as dt
import json

import db
import events

COLD_WRITE = 50_000  # cache write tokens under which a cold cache is not a problem
PAUSE_5M = 300  # seconds a 5-minute cache lives
PAUSE_1H = 3600
LONG_WAIT_S = 600  # a tool call that waited longer than this
OVERLAP_H = 2
OVERLAP_CALL_H = 24
OWNER_WAITS = ("AskUserQuestion", "ExitPlanMode")
HELPER_TOOLS = ("Agent", "Task")
SHELLS = ("Bash", "PowerShell")
MOVE_FAILED = ("MOVE-FAILED", "HANDOFF-FAILED", "HANDOFF-TIMEOUT", "RESTART-LEAD-FAILED", "RESTART-LEAD-TIMEOUT")
SOURCE = "records"
COLUMNS = ("key", "ts", "kind", "project", "session_id", "agent_id", "task", "place_kind", "place", "cost_units", "cost_usd",
           "source", "detail")


# ---------------------------------------------------------------- model rates

def _longest(rows, model, contained):
    found = [row for row in rows if (row["model_match"] in model if contained else model.startswith(row["model_match"]))]
    return max(found, key=lambda row: len(row["model_match"]), default=None)


def rate_row(model, weights):
    """The `model_rates` values of one model id: units per token (the longest `units` match contained in the id) and the
    USD per token of the longest `usd` match the id starts with, plus its long-prompt tier."""
    units = _longest([row for row in weights if row["kind"] == "units"], model, True)
    usd = _longest([row for row in weights if row["kind"] == "usd"], model, False)
    long = next((row for row in weights if usd and row["kind"] == "usd_long" and row["model_match"] == usd["model_match"]), None)

    def per_token(row, scale=1.0):
        if row is None:
            return (None,) * 5
        return tuple(row[name] * row["weight"] * scale
                     for name in ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h"))
    return (model, *per_token(units), 1 if usd else 0, *per_token(usd), *per_token(long),
            long["above_prompt_tokens"] if long else None)


def fill_rates(conn):
    """Make `model_rates` match the models in `messages` and the weights in `model_weights`; the rows written."""
    weights = conn.execute("SELECT model_match, input, output, cache_read, cache_write_5m, cache_write_1h, weight, kind,"
                           " above_prompt_tokens FROM model_weights").fetchall()
    models = [row[0] for row in conn.execute("SELECT DISTINCT model FROM messages WHERE model IS NOT NULL")]
    wanted = {row[0]: row for row in (rate_row(model, weights) for model in models)}
    stored = {row[0]: tuple(row) for row in conn.execute("SELECT * FROM model_rates")}
    written = 0
    for model, row in wanted.items():
        if stored.get(model) != row:
            conn.execute(f"INSERT OR REPLACE INTO model_rates VALUES({','.join('?' * len(row))})", row)
            written += 1
    return written


# ---------------------------------------------------------------- spend rollup

ROLLUP_SQL = ("INSERT INTO spend_rollup(day, project, session_id, file_id, helper_run, helper, model, skill, runs, messages, tokens,"
              " units, usd, units_last, usd_last, priced) SELECT day, project, session_id, file_id, agent_id <> '', helper, model,"
              " skill, COUNT(DISTINCT agent_id), COUNT(*), SUM(tokens), SUM(units), SUM(usd), SUM(units_last), SUM(usd_last),"
              " MIN(priced) FROM message_units WHERE day = ? GROUP BY day, project, session_id, file_id, agent_id <> '', helper,"
              " model, skill")


def fill_rollup(conn, since="", changed=True):
    """Keep `spend_rollup` equal to `message_units` added up per day: a day is added up again when its message count differs
    from the rollup's (a late file, a copy that turned into a dup) or when a message of it is newer than `since` (its
    messages may still change); all days again when the model rates changed. With `changed` False (the import wrote no
    row) and a filled rollup nothing is looked at. Returns the days written."""
    rates = db.short_hash(db.dump([tuple(row) for row in conn.execute("SELECT * FROM model_rates ORDER BY model")]))
    new_rates = _state(conn, "rates_hash") != rates
    if new_rates:
        conn.execute("DELETE FROM spend_rollup")
        conn.execute("INSERT INTO derive_state(name, value) VALUES('rates_hash', ?) ON CONFLICT(name) DO UPDATE SET value=excluded.value",
                     (rates,))
    if not (changed or new_rates) and conn.execute("SELECT 1 FROM spend_rollup LIMIT 1").fetchone():
        return 0
    have = dict(conn.execute("SELECT substr(ts, 1, 10), COUNT(*) FROM messages WHERE dup = 0 AND model <> '<synthetic>'"
                             " AND ts IS NOT NULL GROUP BY 1").fetchall())
    kept = dict(conn.execute("SELECT day, SUM(messages) FROM spend_rollup GROUP BY day").fetchall())
    recent = {row[0] for row in conn.execute("SELECT DISTINCT substr(ts, 1, 10) FROM messages WHERE ts > ?", (since,))}
    stale = [day for day in set(have) | set(kept) if have.get(day) != kept.get(day) or day in recent]
    for day in stale:
        conn.execute("DELETE FROM spend_rollup WHERE day = ?", (day,))
        if day in have:
            conn.execute(ROLLUP_SQL, (day,))
    return len(stale)


# ---------------------------------------------------------------- problems

def _state(conn, name):
    row = conn.execute("SELECT value FROM derive_state WHERE name=?", (name,)).fetchone()
    return row[0] if row else None


def _since(conn, name, hours):
    """The time to look from: the stored pointer minus the overlap ('' = everything)."""
    value = _state(conn, name)
    if not value:
        return ""
    return db.utc((dt.datetime.fromisoformat(value.replace("Z", "+00:00")) - dt.timedelta(hours=hours)).isoformat()) or ""


def _load(text):
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _seconds(first, last):
    if not first or not last:
        return None
    try:
        return (dt.datetime.fromisoformat(last.replace("Z", "+00:00"))
                - dt.datetime.fromisoformat(first.replace("Z", "+00:00"))).total_seconds()
    except ValueError:
        return None


class Context:
    """Names and tasks of sessions, looked up once per run."""

    def __init__(self, conn):
        self.conn, self.names, self.tasks = conn, {}, {}

    def name(self, session):
        if session not in self.names:
            row = self.conn.execute("SELECT name FROM sessions WHERE session_id=?", (session,)).fetchone()
            self.names[session] = row[0] if row and row[0] else session
        return self.names[session]

    def task(self, session):
        """The session's plan path, else its task id, else None (a plan path only when it is one path word: a store filled
        before that rule may hold a task text; the views show the session's name when there is no task)."""
        if session not in self.tasks:
            row = self.conn.execute("SELECT task, task_id FROM registry WHERE session_id=? LIMIT 1", (session,)).fetchone()
            self.tasks[session] = (events.plan_word(row[0]) or events.task_word(row[1])) if row else None
        return self.tasks[session]


def _insert(conn, ctx, rows):
    added = 0
    for row in rows:
        row.setdefault("source", SOURCE)
        row["task"] = ctx.task(row["session_id"]) if row.get("session_id") else None
        added += conn.execute(f"INSERT OR IGNORE INTO problems({', '.join(COLUMNS)}) VALUES({','.join('?' * len(COLUMNS))})",
                              [row.get(name) for name in COLUMNS]).rowcount
    return added


def _message_key(kind, row):
    mid = row["message_id"]
    return f"{kind}:{mid}" if not mid.startswith("#") else f"{kind}:{row['file_id']}:{mid}"


def cold_cache(conn, ctx, since):
    rates = {row["model"]: row for row in conn.execute("SELECT * FROM model_rates")}
    rows = []
    for row in conn.execute(
            "SELECT m.file_id, m.message_id, m.ts, m.project, m.session_id, m.agent_id, m.helper, m.model, m.cache_write,"
            " m.cache_read, m.cache_write_5m, m.cache_write_1h, m.cache_miss_reason, m.cache_missed,"
            " (SELECT p.ts FROM messages p WHERE p.session_id=m.session_id AND p.agent_id=m.agent_id AND p.dup=0 AND p.ts<m.ts"
            "  AND p.model<>'<synthetic>' ORDER BY p.ts DESC LIMIT 1) AS prev_ts,"
            " (SELECT p.cache_write_1h FROM messages p WHERE p.session_id=m.session_id AND p.agent_id=m.agent_id AND p.dup=0"
            "  AND p.ts<m.ts AND p.model<>'<synthetic>' ORDER BY p.ts DESC LIMIT 1) AS prev_1h"
            " FROM messages m WHERE m.dup=0 AND m.ts>? AND m.model<>'<synthetic>' AND m.cache_write>=? AND m.cache_write>m.cache_read",
            (since, COLD_WRITE)).fetchall():
        if not row["prev_ts"]:
            continue
        gap = _seconds(row["prev_ts"], row["ts"]) or 0
        ttl = PAUSE_1H if (row["prev_1h"] or 0) > 0 or (row["cache_write_1h"] or 0) > 0 else PAUSE_5M
        reason = row["cache_miss_reason"] if row["cache_miss_reason"] not in (None, "unavailable") else None
        if not reason and gap <= ttl:
            continue
        rate = rates.get(row["model"])
        cost_units = cost_usd = None
        if rate and rate["u_cr"] is not None:
            five, hour, total = row["cache_write_5m"] or 0, row["cache_write_1h"] or 0, row["cache_write"] or 0
            cost_units = round(five * rate["u_c5"] + hour * rate["u_c1"] - total * rate["u_cr"])
            if rate["priced"]:
                cost_usd = round(five * rate["p_c5"] + hour * rate["p_c1"] - total * rate["p_cr"], 6)
        helper = row["agent_id"] != ""
        rows.append({
            "key": _message_key("cold_cache", row), "ts": row["ts"], "kind": "cold_cache", "project": row["project"],
            "session_id": row["session_id"], "agent_id": row["agent_id"] or None,
            "place_kind": "helper" if helper else "session",
            "place": (row["helper"] or "helper") if helper else ctx.name(row["session_id"]),
            "cost_units": cost_units, "cost_usd": cost_usd,
            "detail": db.dump({"reason": reason or "pause", "gap_s": round(gap), "cache_write": row["cache_write"],
                               "cache_read": row["cache_read"], "missed": row["cache_missed"], "model": row["model"]})})
    return _insert(conn, ctx, rows)


def message_errors(conn, ctx, since):
    rows = []
    for row in conn.execute("SELECT file_id, message_id, ts, project, session_id, agent_id, model, stop_reason, is_error,"
                            " error_status, request_id FROM messages WHERE dup=0 AND ts>? AND (is_error=1 OR"
                            " (stop_reason='refusal' AND model<>'<synthetic>'))", (since,)).fetchall():
        agent = row["agent_id"] or None
        if row["is_error"]:
            rows.append({"key": _message_key("api_error", row), "ts": row["ts"], "kind": "api_error", "project": row["project"],
                         "session_id": row["session_id"], "agent_id": agent, "place_kind": "api",
                         "place": row["error_status"] or "unknown", "detail": db.dump({"model": row["model"]})})
        if row["stop_reason"] == "refusal" and row["model"] != "<synthetic>":
            record = conn.execute("SELECT data FROM system_records WHERE dup=0 AND kind='model_refusal_fallback' AND"
                                  " json_extract(data, '$.requestId')=?", (row["request_id"],)).fetchone()
            data = _load(record[0]) if record else {}  # the category and the model it fell back to, when the log has them
            rows.append({"key": _message_key("model_refusal", row), "ts": row["ts"], "kind": "model_refusal",
                         "project": row["project"], "session_id": row["session_id"], "agent_id": agent, "place_kind": "model",
                         "place": row["model"] or "unknown",
                         "detail": db.dump({key: data[key] for key in ("apiRefusalCategory", "fallbackModel") if key in data})})
    return _insert(conn, ctx, rows)


def system_problems(conn, ctx, since):
    rows = []
    for row in conn.execute("SELECT uuid, ts, project, session_id, agent_id, kind, pre_tokens, post_tokens, duration_ms, trigger,"
                            " data FROM system_records WHERE dup=0 AND ts>? AND kind IN ('compact_boundary', 'api_error')",
                            (since,)).fetchall():
        agent = row["agent_id"] or None
        base = {"ts": row["ts"], "project": row["project"], "session_id": row["session_id"], "agent_id": agent}
        data = _load(row["data"])
        if row["kind"] == "compact_boundary":
            rows.append({**base, "key": f"compaction:{row['uuid']}", "kind": "compaction", "place_kind": "session",
                         "place": ctx.name(row["session_id"]),
                         "detail": db.dump({"trigger": row["trigger"], "pre_tokens": row["pre_tokens"],
                                            "post_tokens": row["post_tokens"], "duration_ms": row["duration_ms"]})})
        else:
            status = data.get("error.status")
            wanted = ("retryAttempt", "maxRetries", "retryInMs", "error.isNetworkDown", "error.status")
            rows.append({**base, "key": f"api_error:{row['uuid']}", "kind": "api_error", "place_kind": "api",
                         "place": f"http {status}" if status else ("network down" if data.get("error.isNetworkDown") else "unknown"),
                         "detail": db.dump({key: data[key] for key in wanted if key in data})})
    return _insert(conn, ctx, rows)


def tool_problems(conn, ctx, since):
    rows = []
    skipped = OWNER_WAITS + HELPER_TOOLS
    for row in conn.execute(
            "SELECT call_id, file_id, ts, result_ts, project, session_id, agent_id, tool, target, denial,"
            " (julianday(result_ts) - julianday(ts)) * 86400 AS waited FROM tool_calls WHERE dup=0 AND ts>? AND"
            " (denial IS NOT NULL OR (result_ts IS NOT NULL AND (julianday(result_ts) - julianday(ts)) * 86400 > ?))",
            (since, LONG_WAIT_S)).fetchall():
        base = {"ts": row["ts"], "project": row["project"], "session_id": row["session_id"],
                "agent_id": row["agent_id"] or None, "place_kind": "tool"}
        key = row["call_id"]
        if row["denial"]:
            rows.append({**base, "key": f"tool_denied:{key}", "kind": "tool_denied", "place": row["tool"],
                         "detail": db.dump({"denial": row["denial"], "target": row["target"] if row["tool"] in SHELLS else None})})
        elif row["tool"] not in skipped and (row["waited"] or 0) > LONG_WAIT_S:
            place = f"{row['tool']}:{row['target']}" if row["tool"] in SHELLS and row["target"] else row["tool"]
            rows.append({**base, "key": f"long_wait:{key}", "kind": "long_wait", "place": place,
                         "detail": db.dump({"seconds": round(row["waited"])})})
    return _insert(conn, ctx, rows)


def log_problems(conn, ctx, last_id):
    """Failed wakes and moves from the log rows after `last_id`; returns (rows added, the last id seen)."""
    rows, top = [], last_id
    marks = ",".join("?" * len(MOVE_FAILED))
    for row in conn.execute(f"SELECT id, ts, kind, name, session_id, project, try, detail, line_hash FROM log_events"
                            f" WHERE id>? AND kind IN ('WAKE-FAILED', {marks})", (last_id, *MOVE_FAILED)):
        wake = row["kind"] == "WAKE-FAILED"
        rows.append({"key": f"{'wake' if wake else 'move'}_failed:{row['line_hash']}", "ts": row["ts"],
                     "kind": "wake_failed" if wake else "move_failed", "project": row["project"],
                     "session_id": row["session_id"], "place_kind": "wake" if wake else "move",
                     "place": row["name"] or "unknown",
                     "detail": db.dump({"log_kind": row["kind"], "try": row["try"], "note": row["detail"]})})
    for (seen,) in conn.execute("SELECT MAX(id) FROM log_events"):
        top = seen or last_id
    return _insert(conn, ctx, rows), top


def derive_problems(conn, advance=True, changed=True):
    """Fill `model_rates` and `spend_rollup`, then add the new problem rows; returns the number of problem rows added. The
    caller commits. `changed`: the import wrote rows (False: the rollup is left alone when it is filled)."""
    fill_rates(conn)
    fill_rollup(conn, _since(conn, "ts:messages", OVERLAP_H), changed)
    ctx = Context(conn)
    pointers = {"messages": "SELECT MAX(ts) FROM messages", "system": "SELECT MAX(ts) FROM system_records",
                "calls": "SELECT MAX(ts) FROM tool_calls"}
    top = {name: conn.execute(sql).fetchone()[0] for name, sql in pointers.items()}
    added = 0
    added += cold_cache(conn, ctx, _since(conn, "ts:messages", OVERLAP_H))
    added += message_errors(conn, ctx, _since(conn, "ts:messages", OVERLAP_H))
    added += system_problems(conn, ctx, _since(conn, "ts:system", OVERLAP_H))
    added += tool_problems(conn, ctx, _since(conn, "ts:calls", OVERLAP_CALL_H))
    count, last = log_problems(conn, ctx, int(_state(conn, "log_id") or 0))
    added += count
    if advance:
        marks = {f"ts:{name}": value for name, value in top.items() if value}
        marks["log_id"] = str(last)
        conn.executemany("INSERT INTO derive_state(name, value) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value",
                         marks.items())
    return added
