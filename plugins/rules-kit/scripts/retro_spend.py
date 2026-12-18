"""The retro's spend and report stage: the table of the spend no session reads as talk (`rules-kit spend-table`) and
the per-project report of changes (`rules-kit report`). A stage of `retro.py`: it binds these functions and constants
to its own names (the stage loop there), so the shared helpers come from `retro.py`."""

# Spend table (module doc, "Spend table")

HOOK_CONTEXT = "hook_additional_context"  # the attachment type of a hook's added context in a transcript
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
    messages (by id) after it, over CHARS_PER_TOKEN."""
    chars, total, seen = 0, 0, set()
    for _, entry in entries:
        attachment = entry.get("attachment") if entry.get("type") == "attachment" else None
        if isinstance(attachment, dict) and attachment.get("type") == HOOK_CONTEXT:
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


def spend_table_command(directory=None, days=None, out=None):
    """`rules-kit spend-table`: the token table of the spend no session reads as talk (module doc, "Spend table")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    state = load_project(project_folder(project))
    since = now_utc() - datetime.timedelta(days=days) if days else (
        parse_time(state.get("last_review") or "") or now_utc() - datetime.timedelta(days=DUE_DAYS))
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

    def share_of(tokens):
        return tokens / WEEKLY_LIMIT_UNITS * 100

    # (source, tokens text, share or None, USD text, note); a share None with no other figure is «невідомо»
    rows = [(f"пробудження: {UNKNOWN}", UNKNOWN, None, "-", "the spend plugin does not separate `claude -p` runs and watcher "
                                                            "resumes"),
            ("контекст хуків", str(hooks), share_of(hooks), "-", "chars per turn x turns / 4"),
            ("кастомний компакт, переїзди", str(moves), share_of(moves), "-", "first-turn input of resumed sessions"),
            ("сесії Retro: і Docs:", "-", background if background_known else None, "-", "spend plugin session share"),
            ("платні виклики API", "-", None, UNKNOWN if usd is None else f"{usd:.2f}", "USD, not in the limit")]
    rows.sort(key=lambda row: (row[2] is None, -(row[2] or 0)))
    print(f"spend-table | {project.name} | since {since.astimezone().date().isoformat()} | source | tokens | share of "
          f"the weekly limit | USD | note", file=out)
    for source, tokens, share, money, note in rows:
        print(f"{source} | {tokens} | {UNKNOWN if share is None and money == '-' else '-' if share is None else f'~{share:.2g}%'}"
              f" | {money} | {note}", file=out)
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
    (`report_window`), oldest first. A `retro` change counts while its item is `fixed`, `worked` or `needless`, by the
    moment of its line. A change of any other source counts once its item is `worked`, by the moment of that verdict
    (its `mark:` line; none: the change's own moment), so a verdict that comes after the next offer still shows. A line
    with no time counts from the start of its day. A fixed item with a `fix:` line in the window and no `change:` line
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
            if change.at is None:
                continue
            checked = worked.date() if worked and worked.date() >= change.at.date() else None  # older: of another change
            verdicts[fixes.change_key(change)] += ((status, checked),)
            if change.source == "retro":
                if status in ("fixed", "worked", fixes.NEEDLESS):
                    add(change, change.at)
            elif status == "worked":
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
    `window` (`report_window`) spent (the spend plugin's `session --id`, as `fixes.budget`); 0 for none, None when one
    is unknown."""
    start, until = window
    names = {f"{prefix} {project.name}".lower() for prefix in session_titles.RETRO_PREFIXES}
    total = 0.0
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
