"""The retro's spend and report stage: the table of the spend outside the talks with the owner (`rules-kit spend-table`) and
the per-project report of changes (`rules-kit report`). A stage of `retro.py`: it binds these functions and constants
to its own names (the stage loop there), so the shared helpers come from `retro.py`.

Session moves (`session_moves`): a custom compact clears a session's chat and loads its handoff file in a new session
id. All figures come from dev-kit's store of records (read only, `fixes.open_store`), in its units (the tokens by the
model weights, helpers included). A move is a `MOVE` or `HANDOFF-CLEAR` line of the Watcher's log; its new session is the
one whose load prompt near that line names the same handoff file (read in the transcript: the store keeps no text).
- automatic: a `MOVE idle` ask to the old session before the move, with no message of the owner after the ask;
- handoff: the old session's units from that ask to the move (None for a move the owner asked for);
- before: the new session's units from its load prompt to the first message of the owner, another session, a timer or
  the Watcher, or to the next idle ask or move when none came; 0 when the load itself carried a message
  (`parts.carries_message`);
- gap: the minutes from the load prompt to that message, None when none came.
`move_records` gives `rules-kit signals` one `spend sign` line per automatic move whose `before` is at least
MOVE_WASTE_UNITS and whose first message came later than MOVE_WOKEN_MIN: a letter that wakes a paused session is sent
right after the load, so that move had something to answer. A move the owner asked for goes on with his work: no waste.

Units with no owner message (`unattended_actions`): each message of the project's sessions counts for what opened its
turn. A first prompt a schedule gives to a new session is marked as the owner's in the transcript: `scheduled_start`
knows it by the command or the session's title. In a turn of the owner, a helper of a type only a rule's own step
launches (`rule_helper`) counts as started by a rule; any other helper, and the first prompt of a session another session
started, stay in the owner's turns and are not counted."""
import collections  # the module: a function imported by name would be bound to `retro.py`'s names too

# Session moves and units with no owner message (module doc)

MOVE_WASTE_UNITS = 100_000  # under the cheapest whole load seen (162K, December 2026): less means a message came during it
MOVE_WOKEN_MIN = 10  # a first message this soon after the load is what started the move of a paused session
MOVE_DAYS = 7  # at least this far back: `signals` runs every 3 days, a late run must not miss a move (marks: once each)
MOVE_SETTLED_H = 24  # a move with no message yet is judged after this many hours
LOAD_BEFORE_S, LOAD_AFTER_S = 300, 120  # the load prompt lies this near the move's log line (a Lead's line comes later)
WAKE_SENDER = "wake-"  # the Watcher's messages come from a throwaway session named `wake-<xx>`
Move = collections.namedtuple("Move", "name new at automatic handoff before gap settled")
CAUSES = ("сторож", "таймери", "листи інших сесій", "кінець помічників і фонових команд", "запуски зі скриптів",
          "автоматичні переїзди", "запуски за розкладом", "помічники за правилом")
(WATCHER_CAUSE, TIMER_CAUSE, LETTER_CAUSE, END_CAUSE, PRINT_CAUSE, MOVE_CAUSE, SCHEDULE_CAUSE,
 RULE_HELPER_CAUSE) = CAUSES
BACKGROUND_CAUSE = "сесії Retro: і Docs:"  # a row of its own in the table, no cause of the project's other sessions
SCHEDULED_TITLE, SCHEDULED_COMMAND = "Scheduled:", "scheduled-"  # the title and the first command of a scheduled run
RULE_HELPERS = ("dev-kit:question-reader", "dev-kit:overlap-checker", "dev-kit:rules-checker", "dev-kit:facts-keeper")
RULE_HELPER_PLUGINS = ("rules-kit:", "spend-kit:")  # every helper of these is launched by a step of their skills


def turn_cause(origin, turn_origin, from_name, is_meta):
    """What opened a turn: one of CAUSES, "owner", or None for a row that opens none (a loaded skill text, `/clear`)."""
    if turn_origin == "scheduled":
        return TIMER_CAUSE
    if origin == "peer" or turn_origin == "peer":
        return WATCHER_CAUSE if str(from_name or "").startswith(WAKE_SENDER) else LETTER_CAUSE
    if origin == "task-notification" or turn_origin == "task_notification":
        return END_CAUSE
    if turn_origin == "sdk":
        return PRINT_CAUSE
    return "owner" if (origin == "human" or turn_origin == "human") and not is_meta else None


def rule_helper(kind):
    """Whether only a rule's own step launches this helper type."""
    return str(kind or "") in RULE_HELPERS or str(kind or "").startswith(RULE_HELPER_PLUGINS)


def scheduled_start(conn, session, name):
    """Whether a schedule gave the session its first prompt: a scheduled command, or a plain prompt under a scheduled
    title (another command there is the load of a custom compact)."""
    first = conn.execute("SELECT command FROM turns WHERE session_id = ? AND agent_id = '' AND is_result = 0 AND dup = 0"
                         " AND origin = 'human' ORDER BY ts, pos LIMIT 1", (session,)).fetchone()
    command = str(first[0] or "") if first else ""
    return command.startswith(SCHEDULED_COMMAND) or not command and str(name or "").startswith(SCHEDULED_TITLE)


def turns_of(conn, session):
    """`[(ts, cause)]` of the rows that open a turn of a session's main transcript, oldest first."""
    rows = conn.execute("SELECT ts, origin, turn_origin, from_name, is_meta FROM turns WHERE session_id = ? AND agent_id = ''"
                        " AND is_result = 0 AND dup = 0 AND ts IS NOT NULL ORDER BY ts, pos", (session,))
    return [(ts, cause) for ts, *row in rows if (cause := turn_cause(*row))]


def units_between(conn, session, start, end=None):
    """The units of a session and its helpers from the store time `start` to before `end` (None: to its last message)."""
    return conn.execute("SELECT COALESCE(SUM(units), 0) FROM message_units WHERE session_id = ? AND ts >= ?"
                        " AND ts < ?", (session, start, end or "9999")).fetchone()[0]


def load_prompt(conn, moved_at, old, file):
    """`(new session, load time, transcript path)` of the load prompt nearest to the move's log line that names the handoff
    `file`, or None. Leads of several projects may give their files one name: the nearest one is the move's."""
    start = fixes.store_time(moved_at - datetime.timedelta(seconds=LOAD_BEFORE_S))
    end = fixes.store_time(moved_at + datetime.timedelta(seconds=LOAD_AFTER_S))
    rows = conn.execute("SELECT t.session_id, t.ts, t.pos, f.path FROM turns t JOIN files f ON f.id = t.file_id"
                        " WHERE t.ts BETWEEN ? AND ? AND t.agent_id = '' AND t.origin = 'human' AND t.is_meta = 0"
                        " AND t.command IS NOT NULL AND t.dup = 0 AND t.session_id <> ?", (start, end, old)).fetchall()
    for session, ts, pos, path in sorted(rows, key=lambda row: abs(parse_time(row[1]) - moved_at)):
        with contextlib.suppress(OSError):
            with open(path, "rb") as handle:
                handle.seek(pos or 0)
                if file.encode("utf-8") in handle.readline():
                    return session, ts, path
    return None


def load_carries_message(path):
    """Whether a message came with the load: a line up to the transcript's first assistant message brings one."""
    with contextlib.suppress(OSError):
        with open(path, "rb") as handle:
            for raw in handle:
                for _, entry in parts.read_entries([raw]):
                    if entry.get("type") == "assistant":
                        return False
                    if parts.carries_message(entry):
                        return True
    return False


def session_moves(conn, project, since):
    """The session moves of a project since `since` as `[Move]`, oldest first (module doc, "Session moves"); one whose load
    prompt is not found is left out."""
    found = []
    moved = conn.execute("SELECT l.ts, l.name, l.session_id, l.detail FROM log_events l"
                         " LEFT JOIN sessions s ON s.session_id = l.session_id"
                         " WHERE l.kind IN ('MOVE', 'HANDOFF-CLEAR') AND l.ts >= ? AND l.detail IS NOT NULL"
                         " AND lower(COALESCE(l.project, s.project)) = ? ORDER BY l.ts",  # an unregistered session: no l.project
                         (fixes.store_time(since), project.name.lower())).fetchall()
    for ts, name, old, file in moved:
        at = parse_time(ts)
        load = load_prompt(conn, at, old, file)
        if not load:
            continue
        new, loaded, path = load
        ask, = conn.execute("SELECT MAX(ts) FROM log_events WHERE kind = 'MOVE-ASKED' AND session_id = ? AND ts <= ?",
                            (old, ts)).fetchone()
        automatic = bool(ask) and not any(cause == "owner" and ask[:19] <= when < ts for when, cause in turns_of(conn, old))
        closed, = conn.execute("SELECT MIN(ts) FROM log_events WHERE kind IN ('MOVE-ASKED', 'MOVE', 'HANDOFF-CLEAR')"
                               " AND session_id = ? AND ts > ?", (new, loaded)).fetchone()
        closed = closed and closed[:19]  # the log has whole seconds: compared as the start of that second
        first = next((when for when, cause in turns_of(conn, new)
                      if when > loaded and cause not in (END_CAUSE, PRINT_CAUSE)), None)
        if first and closed and first >= closed:
            first = None  # the idle ask itself, or what came after it
        carried = load_carries_message(path)
        found.append(Move(
            name, new, at, automatic,
            units_between(conn, old, ask[:19], ts) if automatic else None,
            0 if carried else units_between(conn, new, loaded, first or closed),
            0 if carried else (parse_time(first) - parse_time(loaded)).total_seconds() / 60 if first else None,
            bool(carried or first or closed) or now_utc() - at > datetime.timedelta(hours=MOVE_SETTLED_H)))
    return found


def move_records(project, days):
    """`(mark, lines)` per automatic move whose cost before any message is waste (module doc, "Session moves")."""
    conn = fixes.open_store()
    if conn is None:
        return []
    since = now_utc() - datetime.timedelta(days=max(days, MOVE_DAYS))
    try:
        with contextlib.closing(conn):
            moves = session_moves(conn, project, since)
    except sqlite3.Error as error:
        print(f"the store of records gave no session moves: {error}", file=sys.stderr)
        return []
    return [(f"move:{move.new}",
             [f"- {project.name} | {record_signs.clean(move.name)} ({move.new[:8]}) | spend sign | automatic session move "
              f"with no message to answer: {move.before / 1000:.0f}K units before the first message, "
              f"{move.handoff / 1000:.0f}K for the handoff; first message: "
              + ("none" if move.gap is None else f"after {move.gap:.0f} min")])
            for move in moves if move.automatic and move.settled and move.before >= MOVE_WASTE_UNITS
            and (move.gap is None or move.gap > MOVE_WOKEN_MIN)]


def unattended_actions(conn, project, since, moves):
    """The project's units since `since` by what opened their turn: `{cause: Counter {(session, turn time, agent id of a
    rule's helper or ""): units}}` with CAUSES and "owner" (module doc, "Units with no owner message"). Its «Retro:» and «Docs:» sessions are left out: they have their own row. `moves`: its
    `session_moves`; the load turn of an automatic one is a cause of its own."""
    start = fixes.store_time(since)
    rows = conn.execute("SELECT m.session_id, m.ts, m.units, s.name, m.agent_id, m.helper FROM message_units m"
                        " LEFT JOIN sessions s ON s.session_id = m.session_id"
                        " WHERE m.ts >= ? AND lower(m.project) = ?", (start, project.name.lower())).fetchall()
    automatic = {move.new for move in moves if move.automatic and move.gap != 0}
    openers, total = {}, defaultdict(Counter)
    for session, ts, units, name, agent, helper in rows:
        if str(name or "").startswith(SKIP_TITLES):
            continue
        if session not in openers:
            turns = turns_of(conn, session)
            if session in automatic and turns:
                turns[0] = (turns[0][0], MOVE_CAUSE)  # the load prompt is the new session's first turn
            elif turns and turns[0][1] == "owner" and scheduled_start(conn, session, name):
                turns[0] = (turns[0][0], SCHEDULE_CAUSE)
            openers[session] = turns[::-1]
        when, cause = next((turn for turn in openers[session] if turn[0] <= ts), (None, None))
        if cause == "owner" and agent and rule_helper(helper):
            total[RULE_HELPER_CAUSE][(session, "", agent)] += units or 0
        elif cause:
            total[cause][(session, when, "")] += units or 0
    return total


def unattended_units(conn, project, since, moves):
    """`unattended_actions` summed per cause, a `Counter`."""
    return Counter({cause: sum(actions.values()) for cause, actions
                    in unattended_actions(conn, project, since, moves).items()})


def spend_since(project, days=None):
    """The start of the window of `spend-table` and `auto-picks`: `days` back, else the last weekly reading, else DUE_DAYS."""
    return now_utc() - datetime.timedelta(days=days) if days else (
        weekly_at(load_project(project_folder(project)))
        or now_utc() - datetime.timedelta(days=DUE_DAYS))


# Spend table (module doc of `retro.py`, "Spend table")

UNKNOWN = "невідомо"


def api_log_paths():
    """The spend plugin's API spend logs, read as files (its `api_client.py` module doc): env DEV_KIT_API_LOG alone, else
    the one in its data folder (the paid-api slot's Data folder, `slot_plugin.data_dir`) and the old one in
    `~/.claude/dev-kit/`."""
    if os.environ.get("DEV_KIT_API_LOG"):
        return [Path(os.environ["DEV_KIT_API_LOG"])]
    found = slot_plugin.data_dir("paid-api")
    old = Path.home() / ".claude" / "dev-kit" / "api-calls.jsonl"
    return [Path(found) / "api-calls.jsonl", old] if found else [old]


def api_usd(project, since):
    """The USD of the project's paid API calls since `since`, or None when no line has a price; each line once."""
    total, priced, seen = 0.0, False, set()
    for path in api_log_paths():
        for row in read_history(path):
            key = json.dumps(row, sort_keys=True)
            stamp = parse_time(str(row.get("ts") or ""))
            if key in seen or str(row.get("project") or "").lower() != project.name.lower() or not stamp or stamp < since:
                continue
            seen.add(key)
            if isinstance(row.get("cost_usd"), (int, float)):
                total += row["cost_usd"]
                priced = True
    return total if priced else None


def first_turn_input(entries):
    """The prompt tokens (input + cache read + cache write) of a transcript's first assistant message, or 0."""
    for _, entry in entries:
        usage = (entry.get("message") or {}).get("usage") if entry.get("type") == "assistant" else None
        if isinstance(usage, dict):
            return sum(int(usage.get(key) or 0) for key in ("input_tokens", "cache_read_input_tokens",
                                                             "cache_creation_input_tokens"))
    return 0


def hook_context_tokens(entries):
    """The tokens of hook-added context carried by the turns after it: per hook context its chars times the assistant
    messages (by id) after it, over CHARS_PER_TOKEN. A compaction drops the context given before it."""
    chars, total, seen = 0, 0, set()
    for _, entry in entries:
        attachment = entry.get("attachment") if entry.get("type") == "attachment" else None
        if entry.get("type") == "system" and entry.get("subtype") == "compact_boundary":
            chars = 0
        elif isinstance(attachment, dict) and attachment.get("type") == parts.HOOK_CONTEXT:
            content = attachment.get("content")
            chars += sum(len(str(part)) for part in content) if isinstance(content, list) else len(str(content or ""))
        elif entry.get("type") == "assistant":
            message_id = (entry.get("message") or {}).get("id") or id(entry)
            if message_id not in seen:
                seen.add(message_id)
                total += chars
    return total // CHARS_PER_TOKEN


def context_move(entries):
    """Whether a session resumes earlier work from a handoff (a custom compact or a context move): its first prompt is
    a slash command and it has no owner prompt before it (`fixes.real_work` is false)."""
    first = next((parts.prompt_kind(entry) for _, entry in entries if parts.prompt_kind(entry)), None)
    return first == "command" and not fixes.real_work(entries)


def stored_spend(project, since):
    """`(units of the session moves, unattended_units)` of a project since `since`; None with no store."""
    conn = fixes.open_store()
    if conn is None:
        return None
    try:
        with contextlib.closing(conn):
            moves = session_moves(conn, project, since)
            return sum((move.handoff or 0) + move.before for move in moves), unattended_units(conn, project, since, moves)
    except sqlite3.Error as error:
        print(f"the store of records gave no spend: {error}", file=sys.stderr)
        return None


def spend_table_command(directory=None, days=None, out=None):
    """`rules-kit spend-table`: the token table of the spend outside the talks with the owner (module doc, "Spend table")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    since = spend_since(project, days)
    hooks = moves = 0
    background, background_known = 0.0, True
    names = {f"{prefix} {project.name}".lower() for prefix in SKIP_TITLES}
    for path in project_transcripts(project, Mapper(), since.timestamp() - MTIME_MARGIN_S):
        entries = parts.read_file(path)
        if parts.title_of(entries).strip().lower() in names:
            _, share, _ = fixes.budget(path.stem)
            if share is None:
                background_known = False
            else:
                background += share
            continue
        hooks += hook_context_tokens(entries)
        if context_move(entries):
            moves += first_turn_input(entries)
    usd = api_usd(project, since)

    limit = limit_units("--since", since.isoformat())

    def share_of(tokens):
        return tokens / limit * 100

    # (source, tokens text, share or None, USD text, note); a share None with no other figure is «невідомо»
    rows = [(f"пробудження: {UNKNOWN}", UNKNOWN, None, "-", "the spend plugin does not separate `claude -p` runs and watcher "
                                                            "resumes"),
            ("контекст хуків", str(hooks), share_of(hooks), "-", "chars per turn x turns / 4"),
            ("кастомний компакт, переїзди", str(moves), share_of(moves), "-", "first-turn input of resumed sessions"),
            (BACKGROUND_CAUSE, "-", background if background_known else None, "-", "spend plugin session share"),
            ("платні виклики API", "-", None, UNKNOWN if usd is None else f"{usd:.2f}", "USD, not in the limit")]
    stored = stored_spend(project, since)
    if stored:
        moved, causes = stored
        wakes = causes[WATCHER_CAUSE] + causes[TIMER_CAUSE]
        rows[0] = ("пробудження", f"{wakes:.0f}", share_of(wakes), "-", "units of the turns the Watcher or a timer opened")
        rows[2] = ("кастомний компакт, переїзди", f"{moved:.0f}", share_of(moved), "-",
                   "units of the handoff and of the new session before its first message")
    rows.sort(key=lambda row: (row[2] is None, -(row[2] or 0)))
    print(f"spend-table | {project.name} | since {since.astimezone().date().isoformat()} | source | tokens | share of "
          f"the weekly limit | USD | note", file=out)
    for source, tokens, share, money, note in rows:
        print(f"{source} | {tokens} | {UNKNOWN if share is None and money == '-' else '-' if share is None else f'~{share:.2g}%'}"
              f" | {money} | {note}", file=out)
    if stored:
        alone = sum(causes[cause] for cause in CAUSES)
        named = ", ".join(f"{cause} ~{share_of(causes[cause]):.2g}%"
                          for cause in sorted(CAUSES, key=lambda cause: -causes[cause]) if causes[cause])
        print(f"без повідомлення власника | {alone:.0f} | ~{share_of(alone):.2g}% | "
              f"{alone / (alone + causes['owner'] or 1) * 100:.0f}% of the units with a known cause | {named or '-'}", file=out)
    top = next((row for row in rows if row[2] is not None), None)
    print(f"top | {top[0]} | ~{top[2]:.2g}%" if top else f"top | {UNKNOWN}", file=out)
    return 0


def share_text(share):
    """A share of the weekly limit with at most one decimal (a few days of one project are often under 1%): `8.7%`,
    `20%`, `<0.1%` for a share above 0 that rounds to 0."""
    value = float(share or 0)
    if 0 < value < 0.05:
        return "<0.1%"
    text = f"{value:.1f}"
    return f"{text[:-2] if text.endswith('.0') else text}%"


def count_word(number, one, few, many):
    """`number` with the Ukrainian form of its noun: `one` (1, 21), `few` (2-4, 22-24) or `many` (the rest)."""
    if number % 10 == 1 and number % 100 != 11:
        return f"{number} {one}"
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return f"{number} {few}"
    return f"{number} {many}"


def days_word(days):
    """`N день`, `N дні` or `N днів` (a fraction: `N дня`)."""
    if days != int(days):
        return f"{days:g} дня"
    return count_word(int(days), "день", "дні", "днів")


def whole_minute(stamp):
    """`stamp` at the start of its minute: item lines carry minutes, so a window must not end inside one."""
    return stamp.replace(second=0, microsecond=0)


def report_window(state, days=None):
    """`(since, until)` of the report, local aware datetimes, `since` in and `until` out (module doc, "Report")."""
    now = now_utc()
    week = datetime.timedelta(days=REPORT_WEEK_DAYS)
    offered = parse_time(state.get(REPORT_OFFERED, ""))
    start = parse_time(state.get(REPORT_FROM, ""))
    if days:
        since, until = now - datetime.timedelta(days=days), now
    elif not offered:
        since, until = start or now - week, whole_minute(now)
    else:
        last_end = parse_time(state.get(REPORT_TO, "")) or whole_minute(offered)
        if older(state, REPORT_OFFERED, REPORT_WEEK_DAYS * 24):  # the next offer's window is open
            since, until = last_end, whole_minute(now)
        else:
            since, until = start or last_end - week, last_end
    return since.astimezone(), until.astimezone()


def mark_report(state):
    """Stamp the offer (`due --mark report`): keep the window it covers, so a report built later shows it too. The
    window ends where a report already built for this offer ended. A second mark within the week changes nothing."""
    if not older(state, REPORT_OFFERED, REPORT_WEEK_DAYS * 24):
        return
    since, until = report_window(state)
    built = parse_time(state.pop(REPORT_BUILT, ""))
    state[REPORT_FROM] = since.isoformat()
    state[REPORT_TO] = (built if built and built > since else until).isoformat()
    state[REPORT_OFFERED] = now_utc().isoformat()


def filled(text):
    """Whether a recorded text says something: an item line holds `-` for none."""
    return plain(text) not in ("", "-")


def same_change(first, second):
    """One change recorded on two items: the first one, with the larger saving, the texts the first lacks and the
    verdicts of both."""
    texts = {name: getattr(first if filled(getattr(first, name)) else second, name)
             for name in ("why", "effect", *fixes.TEXTS)}
    return first._replace(interesting=first.interesting or second.interesting,
                          saves=max((saves for saves in (first.saves, second.saves) if saves is not None), default=None),
                          verdicts=first.verdicts + second.verdicts, **texts)


def report_changes(names, window):
    """The changes of the report (module doc, "Report"): `[fixes.Change]` of the items of the sets `names` in `window`
    (`report_window`), oldest first. A `retro` change counts while its item is `fixed`, `worked`, `settled` or `needless`, by the
    moment of its line. A change of any other source counts once its item is `worked` or `settled`, by the moment of that verdict
    (its `mark:` line; none: the change's own moment), so a verdict that comes after the next offer still shows; one the script
    gave by itself (`retro_checks.py`) never shows. A line
    with no time counts from the start of its day. A change the owner asked for himself (source `fixes.OWNER`) never counts. A fixed item with a `fix:` line in the window and no `change:` line
    (a fix recorded without `--change`) is one small hidden change.
    One change recorded on several items (same text and moment) counts once, when the first of them counts, so a later
    verdict on another item does not show it again; the same text twice in one window is one change too. Its `verdicts`
    are of all the items that hold it, also of those where it does not count yet."""
    since, until = window
    recorded = {}  # `fixes.change_key` -> (the moment it counts by, change)
    verdicts = defaultdict(tuple)  # `fixes.change_key` -> `Change.verdicts`

    def add(change, counts_at):
        key = fixes.change_key(change)
        if key in recorded:
            first_at, first = recorded[key]
            counts_at, change = min(first_at, counts_at), same_change(first, change)
        recorded[key] = counts_at, change

    for item in fixes.items_of(retro_dir(create=False) / SETS_FOLDER, names):
        status = item.status.lower()
        changes = item.changes()
        worked = item.worked_at() if status == "worked" else None
        for change in changes:
            if change.at is None or change.source == fixes.OWNER:
                continue
            checked = worked.date() if worked and worked.date() >= change.at.date() else None  # older: of another change
            verdicts[fixes.change_key(change)] += ((status, checked),)
            if change.source == "retro":
                if status in (*REPORT_RETRO_STATUSES, fixes.NEEDLESS):
                    add(change, change.at)
            elif status in ("worked", fixes.SETTLED) and not item.closed_by_script():
                add(change, worked or change.at)
        dates = [when for when in item.fix_dates() if when and since <= fixes.moment(when.isoformat()) < until]
        if not changes and dates and status in REPORT_RETRO_STATUSES:
            at = fixes.moment(max(dates).isoformat())
            add(fixes.Change(max(dates), "retro", False, None, item.title, "", "", at), at)
    found = {}
    for counts_at, change in sorted(recorded.values(), key=lambda entry: entry[1].at):
        if since <= counts_at < until:
            change = change._replace(verdicts=verdicts[fixes.change_key(change)])
            text = plain(change.change).casefold()
            found[text] = same_change(found[text], change) if text in found else change
    return list(found.values())


def report_period(days):
    """`за тиждень`, or `за N днів` for `--days` other than REPORT_WEEK_DAYS."""
    return "за тиждень" if not days or days == REPORT_WEEK_DAYS else f"за {days_word(days)}"


def plain(text):
    """A text with no closing dot, for a sentence the report ends itself."""
    return " ".join(str(text).split()).rstrip(".")


MONTHS = ("січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада",
          "грудня")


def helped(verdicts):
    """`Чи допомогло` of a change from its `verdicts`: `так` with the latest date when every item that holds it is
    `worked`, `ще перевіряється` while one is `fixed`, else "" (no line)."""
    statuses = {status for status, _ in verdicts}
    dates = [when for _, when in verdicts if when]
    if statuses == {"worked"} and dates:
        return f"так, перевірено {max(dates).day} {MONTHS[max(dates).month - 1]}."
    return "ще перевіряється." if "fixed" in statuses else ""


def ended(text):
    """A recorded text as the page shows it: with a closing mark; "" for none."""
    text = str(text).strip()
    return "" if not filled(text) else text if text.endswith((".", "!", "?", "…")) else f"{text}."


def report_point(change):
    """One interesting change as `report_page.page` takes it (module doc, "Report")."""
    point = {name: ended(getattr(change, name)) for name in ("why", "change", "case", "details", "what_fixed")}
    return {**point, "title": plain(change.title), "where": plain(change.where), "helped": helped(change.verdicts),
            "saving": f"~{share_text(change.saves)} ліміту на тиждень." if change.saves else ""}


def retro_cost(project, window):
    """The share of the weekly limit the project's «Retro: <project>» sessions (the old title too) started in
    `window` (`report_window`) spent (the spend plugin's `session --id`, as `fixes.budget`), its news runs and daily reads included; 0 for none, None when one
    is unknown."""
    start, until = window
    names = {f"{prefix} {what}{project.name}".lower() for prefix in session_titles.RETRO_PREFIXES for what in ("", "news ")}
    daily = daily_units(project, window)
    total = daily * 100 / limit_units("--since", start.isoformat()) if daily else 0.0
    for _, main in fixes.main_transcripts(projects_dir(), start.timestamp()):
        try:
            raw = main.read_bytes()
        except OSError:
            continue
        if not any(prefix.encode("utf-8") in raw or json.dumps(prefix).encode("ascii") in raw
                   for prefix in session_titles.RETRO_PREFIXES):
            continue  # most transcripts are no retro: not parsed
        entries = parts.read_entries(raw.splitlines())
        if parts.title_of(entries).strip().lower() not in names:
            continue
        begin = fixes.started(entries)
        if begin and not start <= begin < until:
            continue
        _, share, _ = fixes.budget(main.stem)
        if share is None:
            return None
        total += share
    return total


def report_html(name, days, changes, cost):
    """The page of `rules-kit report` (module doc, "Report")."""
    shown = [report_point(change) for change in changes if change.interesting]
    small = [change for change in changes if not change.interesting]
    lines = []
    if small:
        saved = sum(change.saves or 0 for change in small)
        lines.append(f"Ще {count_word(len(small), 'дрібна зміна', 'дрібні зміни', 'дрібних змін')}"
                     + (f", разом ~{share_text(saved)} ліміту." if saved > 0 else "."))
    if not changes:
        lines.append("Змін немає.")
    lines.append("Ціна ретро: невідомо." if cost is None else
                 f"Ціна ретро: {'~' if cost > 0 else ''}{share_text(cost)} ліміту.")
    return report_page.page(f"Ретро {name} {report_period(days)}", shown, lines)


def report_offer(name, days, changes):
    """The Lead's question for the report (module doc, "Report"), or `none` with no interesting change."""
    shown = [change for change in changes if change.interesting]
    if not shown:
        return "none"
    count = count_word(len(shown), "зміна", "зміни", "змін")
    saved = sum(change.saves or 0 for change in shown)
    effect = f"{count}, ~{share_text(saved)} ліміту на тиждень менше" if saved > 0 else f"{count} у роботі сесій"
    return f"Ретро {name} {report_period(days)}: {effect}. Показати?"


def report_command(directory=None, days=None, out_path=None, out=None):
    """`rules-kit report`: write the project's report of the changes in its window (or of the last `days` days)
    as an HTML page to `out_path`, print that path and the line `offer: <the Lead's question or none>` (module doc,
    "Report"). Exit 2 for bad arguments or no retro project."""
    out = out or sys.stdout
    if days is not None and days <= 0:
        print("--days needs a number above 0", file=sys.stderr)
        return 2
    if not out_path:
        print("--out names the report file", file=sys.stderr)
        return 2
    if Path(out_path).suffix.lower() != ".html":
        print(f"--out must end in .html, the report is an HTML page: {out_path}", file=sys.stderr)
        return 2
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    folder = project_folder(project)
    window = report_window(load_project(folder), days)
    changes = report_changes(reviewed_sets(registry, project), window)
    offer = report_offer(project.name, days, changes)
    page = report_html(project.name, days, changes, retro_cost(project, window))
    path = Path(out_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
    if not days and offer != "none":  # built before its mark: the mark ends the window here (`mark_report`)
        with project_lock(folder) as held:
            state = load_project(folder)
            if held and older(state, REPORT_OFFERED, REPORT_WEEK_DAYS * 24):
                state[REPORT_BUILT] = window[1].isoformat()
                save_project(folder, state)
    print(path, file=out)
    print(f"offer: {offer}", file=out)
    return 0
