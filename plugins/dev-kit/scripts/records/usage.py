"""Prices, unit weights (`model_weights`) and the local use behind each limit reading (`usage_readings`).

The price file is spend-kit's `api-prices.json`, read by path (the plugin folder next to this one, or the newest cached
version); the cost rule is in the docstring of `plugins/spend-kit/scripts/api_client.py`. With no price file there are no USD
figures and nothing fails."""
import datetime as dt
import json
from pathlib import Path

import db

TOKEN_FIELDS = ("input", "output", "cache_write_5m", "cache_write_1h", "cache_read")
# spend-kit's unit weights (spend.py WEIGHTS, MODEL_WEIGHTS); a test compares them
UNIT_WEIGHTS = {"input": 1, "output": 5, "cache_read": 0.1, "cache_write_5m": 1.25, "cache_write_1h": 2}
MODEL_WEIGHTS = {"opus": 1.5, "sonnet": 1, "haiku": 1 / 3}
USD_PER_POINT = 11  # list-price USD of local use per weekly 1%, measured (see fill_usage)
RUN_HOURS = 2
MIN_EXCESS = 1.5
SAME_WEEK_S = 3600  # reset times under this far apart are one week (as in spend-kit's statusline.py)
PROBLEM = "unexplained_limit_rise"


def price_file():
    plugin = Path(__file__).resolve().parents[2]
    direct = plugin.parent / "spend-kit" / "api-prices.json"
    if direct.is_file():
        return direct
    cached = plugin.parent.parent / "spend-kit"  # cache layout: <marketplace>/<plugin>/<version>
    files = [p / "api-prices.json" for p in cached.iterdir()] if cached.is_dir() else []
    return max((p for p in files if p.is_file()), key=lambda p: p.stat().st_mtime, default=None)


def load_prices():
    path = price_file()
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path else None
    except (OSError, ValueError):
        return None


def cost_usd(line, prices):
    """The cost of one call's tokens by the table, or None when its model has no price. The model id may carry a suffix
    (a date, `[1m]`): the longest listed id it starts with counts."""
    model = str(line.get("model") or "")
    listed = [name for name in (prices or {}).get("models", {}) if model.startswith(name)]
    if not listed:
        return None
    rates = prices["models"][max(listed, key=len)]
    tokens = {field: int(line.get(field) or 0) for field in TOKEN_FIELDS}
    long_rates = rates.get("long")
    if long_rates and sum(tokens.values()) - tokens["output"] > long_rates["above_prompt_tokens"]:
        rates = long_rates
    usd = (tokens["input"] * rates["input"] + tokens["output"] * rates["output"]
           + tokens["cache_write_5m"] * rates["input"] * prices["cache_write_5m"]
           + tokens["cache_write_1h"] * rates["input"] * prices["cache_write_1h"]
           + tokens["cache_read"] * rates["cache_read"]) / 1_000_000
    return round(usd * (prices["batch"] if line.get("batch") else 1), 6)


def weight_rows(prices):
    columns = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")
    rows = [(name, *(UNIT_WEIGHTS[c] for c in columns), weight, "units", None)
            for name, weight in {**MODEL_WEIGHTS, "": 1}.items()]
    for name, model in (prices or {}).get("models", {}).items():
        for kind, rates in (("usd", model), ("usd_long", model.get("long"))):
            if rates:
                rows.append((name, rates["input"], rates["output"], rates["cache_read"],
                             rates["input"] * prices["cache_write_5m"], rates["input"] * prices["cache_write_1h"], 1e-6, kind,
                             rates.get("above_prompt_tokens")))
    return rows


def fill_weights(conn, prices):
    rows = weight_rows(prices)
    stored = conn.execute("SELECT model_match, input, output, cache_read, cache_write_5m, cache_write_1h, weight, kind,"
                          " above_prompt_tokens FROM model_weights").fetchall()
    if {tuple(row) for row in stored} == set(rows) or (stored and not prices):  # a missing price file erases nothing
        return 0
    conn.execute("DELETE FROM model_weights")
    conn.executemany("INSERT INTO model_weights VALUES(?,?,?,?,?,?,?,?,?)", rows)
    return len(rows)


def _seconds(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _chain(conn):
    """The readings in time order, each with `prev` (the reading before it in its week, None: the week just began) and `gain`
    (the points above the week's highest reading so far, so a stale lower reading adds nothing). A stale reading of an older
    week is left out."""
    chain, last, top = [], None, None
    for row in conn.execute("SELECT rowid AS id, ts, week_pct, week_resets, local_tokens, local_usd, unexplained"
                            " FROM usage_readings WHERE ts IS NOT NULL ORDER BY ts, rowid"):
        resets = _seconds(row["week_resets"])
        pct = _seconds(row["week_pct"])
        if resets is None or (last and resets < last["resets"] - SAME_WEEK_S):
            continue
        same = last is not None and abs(resets - last["resets"]) <= SAME_WEEK_S
        item = dict(row, resets=resets, prev=last if same else None, gain=0)
        if not same:
            top = pct
        elif pct is not None:
            item["gain"] = max(0, pct - top) if top is not None else 0
            top = pct if top is None else max(top, pct)
        chain.append(item)
        last = item
    return chain


def fill_usage(conn):
    """Fill `local_tokens` and `local_usd` (list price) of every reading from the messages since the reading before it, log
    and live readings in one chain, and mark the unexplained rises; returns the rows written. A reading that starts a week
    stays empty. Only readings with no figure yet or of the last RUN_HOURS are computed (their messages may come late).

    The mark: the per cent is an integer, so one reading says little. For every reading that rose, each run of readings
    that ends at it and starts at most RUN_HOURS before it is summed: points gained and local_usd / USD_PER_POINT (the
    points the local use explains; measured by api-prices.json: 10.8 USD per 1% in the week that ended 2026-11-25, 9.9 in the
    next one, 11.3 in the first hours of the one after). When gained - explained > max(MIN_EXCESS, 1.5 * explained), the rising readings of
    that run get `unexplained` 1. Marked readings within RUN_HOURS of each other are one `problems` row. A single gap
    between readings longer than RUN_HOURS is never judged."""
    prices = load_prices()
    chain = _chain(conn)
    now = dt.datetime.now(dt.timezone.utc)
    cutoff = db.utc((now - dt.timedelta(hours=RUN_HOURS)).isoformat())
    stored = {item["id"]: (item["local_tokens"], item["local_usd"], item["unexplained"]) for item in chain}
    fresh = set()
    for place, item in enumerate(chain):
        if item["prev"] is None or (item["local_tokens"] is not None and item["ts"] < cutoff):
            continue
        tokens, usd = 0, 0.0
        for row in conn.execute("SELECT model, input, output, cache_write_5m, cache_write_1h, cache_read FROM messages"
                                " WHERE dup=0 AND model<>'<synthetic>' AND ts>? AND ts<=?", (item["prev"]["ts"], item["ts"])):
            line = dict(row)
            tokens += sum(line[field] or 0 for field in TOKEN_FIELDS)
            usd += cost_usd(line, prices) or 0
        item.update(local_tokens=tokens, local_usd=round(usd, 4), unexplained=0)
        fresh.add(place)
    for place in sorted(fresh):
        _mark_run(chain, place)
    changes = [(item["local_tokens"], item["local_usd"], item["unexplained"], item["id"]) for item in chain
               if item["prev"] is not None and item["local_tokens"] is not None
               and (item["local_tokens"], item["local_usd"], item["unexplained"]) != stored[item["id"]]]
    conn.executemany("UPDATE usage_readings SET local_tokens=?, local_usd=?, unexplained=? WHERE rowid=?", changes)
    return len(changes) + _problems(conn, chain)


def _hours(first, last):
    return (dt.datetime.fromisoformat(last) - dt.datetime.fromisoformat(first)).total_seconds() / 3600


def _mark_run(chain, place):
    end = chain[place]
    if end["gain"] <= 0:
        return
    gained, explained = 0, 0.0
    for start in range(place, -1, -1):
        item = chain[start]
        if item["prev"] is None or _hours(item["prev"]["ts"], end["ts"]) > RUN_HOURS:
            return
        gained += item["gain"]
        explained += (item["local_usd"] or 0) / USD_PER_POINT
        if gained - explained > max(MIN_EXCESS, 1.5 * explained):
            for marked in chain[start:place + 1]:
                if marked["gain"] > 0:
                    marked["unexplained"] = 1


def _problems(conn, chain):
    """One `problems` row per run of marked readings; a run that grew updates the row it already has."""
    runs = []
    for item in (item for item in chain if item["unexplained"]):
        if runs and _hours(runs[-1][-1]["ts"], item["ts"]) <= RUN_HOURS:
            runs[-1].append(item)
        else:
            runs.append([item])
    changed = 0
    for run in runs:
        first, last = run[0]["ts"], run[-1]["ts"]
        local = sum(item["local_usd"] or 0 for item in run)
        detail = f"points={sum(item['gain'] for item in run):g} local_usd={local:.2f} until={last}"
        known = conn.execute("SELECT id, detail FROM problems WHERE kind=? AND ts BETWEEN ? AND ?",
                             (PROBLEM, first, last)).fetchone()
        if not known:
            changed += conn.execute("INSERT OR IGNORE INTO problems(key, ts, kind, place_kind, place, source, detail)"
                                    " VALUES(?,?,?,'limit','week','records',?)",
                                    (f"{PROBLEM}:{first}", first, PROBLEM, detail)).rowcount
        elif known["detail"] != detail:
            changed += conn.execute("UPDATE problems SET detail=? WHERE id=?", (detail, known["id"])).rowcount
    return changed


def price_calls(conn, prices):
    """Cost of the key-paid calls that have none yet; a call already priced keeps its price."""
    rows = conn.execute("SELECT key, model, batch, input, output, cache_write_5m, cache_write_1h, cache_read FROM api_calls"
                        " WHERE cost_usd IS NULL").fetchall()
    priced = [(cost_usd(dict(row), prices), row["key"]) for row in rows]
    conn.executemany("UPDATE api_calls SET cost_usd=? WHERE key=?", [pair for pair in priced if pair[0] is not None])
