"""The retro's stage of what is due: which findings wait, when a run may start, and `rules-kit due` with its flag file. A stage of
`retro.py`: it binds these functions and constants to its own names (the stage loop there), so the shared helpers come from
`retro.py`.

Finds (docs/features/fix-agent-problems-in-the-retro.md, "The expensive run starts only where it is needed"). A find is a line of a
set's `new/` folder: one no fixing run has looked at (`done` moves what a run was shown to `seen/`). The daily read
(`retro_daily.py`) ends a line `| cause: <key>`: the key of an item of the set, or a new one. Left out here (`waiting_finds`):
the levels WEAK_LEVELS of the owner's messages, the kinds ROUTINE_KINDS (written with no problem behind them), the facts
lines (below), and a line whose cause is an item of QUIET_STATUSES (handed over, parked, or judged to be no problem). An item of the docs run or a repeat that waits and was
seen since the last run is a find too.

A fixing run is due (`retro_reasons`), never sooner than FIX_GAP_DAYS days after the last one, when one of these waits:
- `seen again: <set>/<key>`: a cause with a new find that was seen in two sessions or on two days, the item's `seen:` lines
  counted in (a `fixed` item: only finds after its last fix, `repeated_causes`);
- `second try waits <set>/<key>`: a fix of the retro that did not work (`reverted`);
- `weekly reading: <N> new messages`: the last weekly reading (`weekly_at`) is WEEKLY_DAYS days old and messages came since
  (the owner's plus the sends to named sessions). A fixing run due then for another reason does the weekly reading too;
- `<N> finds wait since <date>`: none of these, any find waits and the last run is WAIT_DAYS days old.
With no gap: `revert request <set>/<key>`, once: one that a run could not carry out waits for the gap like the rest. A project with no finds and no new messages is never due. The checks that wait
(`waiting_checks`) are named only beside another reason.
The new messages are counted by each `due` into the project state's `message_count` (`{transcript path: [byte offset, count,
skipped]}`, `skipped`: a «Retro:» or «Docs:» title stands in it, its count is left out; a transcript with no entry is counted
from `weekly_at`; when the project state stays locked, the count waits for the next `due`), so a `due` reads only the new
bytes; the `done` of a weekly reading sets every count to 0 and keeps the offsets.

Facts lines: the lines about the Claude app and the official Claude news (`claude app`, `owner check`) are no finds: the news run
works them (`rules-kit start --news`, the skill's "The news run"). `split_facts` puts them into files `facts-*.md` of the set's
`new/`, which `items` and `done` leave alone; `rules-kit facts` prints them, `rules-kit facts --done` moves the printed files to `seen/`.

`rules-kit due` (owner, 2026-11-29, docs/features/fix-agent-problems-in-the-retro.md): nothing on a clock runs in a Lead, so the
Watcher runs it and wakes the Lead with its lines; a Lead reads its flag file at its start, since a message to a stopped Lead
is lost. For each known retro project (its state folder records a `root` that is a retro project; `--project`: only that one)
it prints one line per reason (`--json`: a list of `{"project", "root", "reason", "detail"}`), in this order:
- `retro`: `retro_reasons` gives any, no retro still runs (`retro_running`: `retro_started` younger than START_GUARD_HOURS and
  newer than `last_review`; past START_GRACE_MINUTES only while a `Retro: <project>` session is live or the session list is
  unreadable) and no docs session may still run and no daily read works now. The Lead then runs `rules-kit start`;
- `critical`: a critical line (`is_critical`: `| experiment alarm |`, `| move refusal |`, or a `| token spend |` /
  `| token waste |` line whose detail has the spend plugin's `critical`; and every line of a file named `...-critical.md`:
  `add --critical`, or the daily read's urgent finds) waits in `new/` of a set the project reviews and its mark (`<set>#<hash of the line without its cause>`) is not in the state's `critical_announced`; detail `<N> new; first: <kind>: <session>`. No retro starts
  out of turn: the Lead hands the item to a helper. `--mark critical` puts the marks of all critical lines waiting now there;
- `news`: a facts line of the daily news check, of a new Claude Code version or of the weekly re-check waits in a set the project reviews and the last news run
  started NEWS_GAP_HOURS or more ago. The Lead then runs `rules-kit start --news`;
- `question`: one line per record in the state's `questions` (`{"item": "<set>/<key>", "why", "date"}`, left by
  `revert` when it parks an item after the second failed try, `fixes.question_why`), detail `<set>/<key>: <why>`,
  until `--mark question` empties the list;
- `report`: the state's `report_offered` is REPORT_WEEK_DAYS days old or missing and at least one interesting change
  (`retro.py`, "Report") is in the report's window (detail `<N> interesting change(s); last offer <date or never>`); the
  Lead builds the report (`rules-kit report`) and asks its `offer:` line unless it is `none`. `--mark report` (PC
  Service runs it once the line is delivered, so mostly before the report is built) keeps the window; a
  second mark within REPORT_WEEK_DAYS days changes nothing;
- `signals`: the state's `signals_run` (stamped by every `rules-kit signals` of the project) is DUE_DAYS days old or
  missing; with `--run-signals` `signals` runs now for the project (its output on stderr) and, when it succeeds, there
  is no line.
Each run also writes, per project it checked, the flag file `<retro folder>/due/<project folder>.json`: `{"root",
"checked": <ISO time>, "reasons": [{"reason", "detail"}]}` (no reasons: an empty list); `--mark` and a new question
rewrite it too. `--mark` needs `--project`; a state that stays locked: exit 1."""
import collections
import re

FIX_GAP_DAYS = 3  # no fixing run starts sooner after the last one (docs/findings/retro-parts-cost-and-yield.md: the gap is what saves)
WAIT_DAYS = 7  # a find seen once waits at most this long after the last run
WEEKLY_DAYS = 7  # the weekly reading
NEWS_GAP_HOURS = 20  # one news run a day at most: the facts are promised within a day (docs/features/claude-updates-news.md)
NEWS_STARTED = "news_started"  # project state: when `start --news` last started a news run
WEEKLY_AT = "deep_read_at"  # project state: when the last reviewed weekly reading read the messages
DUE_REASONS = ("retro", "critical", "news", "question", "report", "signals")  # the order of the `due` lines of a project
DUE_FOLDER = "due"  # in the retro folder: the due flag file of each project (module doc)
DUE_MARKS = ("critical", "report", "question")  # what `due --mark` stamps
WEAK_LEVELS = ("low", "hint")  # an owner find of these levels never starts a run
ROUTINE_KINDS = ("sign-gap", "spend sign")  # a sign's own gap and the regular look at the biggest consumer: no problem by themselves
QUIET_STATUSES = ("handed", "parked", "no-fix", "needless", "settled")  # a repeat of such a cause changes nothing now
FACTS_FILE = "facts-"  # the start of a file of facts lines in `new/`
FACTS_SHOWN = "facts_shown"  # project state: the `<set>/<file>` the last `facts` printed
FACTS_LINE = re.compile(r"^- [^|]+\| [^|]+\| (?:claude app|owner check)\b", re.IGNORECASE)
NEWS_DUE = re.compile(r"\| claude app \| (?:news |updated |weekly re-check due)")  # the facts lines that start a news run
CAUSE_END = re.compile(r" \| cause: ([a-z0-9][a-z0-9-]*)\s*$")
LEVEL_IN_LINE = re.compile(r"(?:\bL\d+: |\| level: )(high|medium|low|hint)\b")
FILE_DAY = re.compile(r"\d{4}-\d\d-\d\d")
DAY_IN_LINE = re.compile(r"(?<=\| day: )\d{4}-\d\d-\d\d\b")  # the day of the message itself: its file may be of a later day
SAMPLE_CAUSES = 3  # the causes a reason names
Find = collections.namedtuple("Find", "set path line kind level cause session day")


def find_of(set_name, path, line):
    """One finding line as a `Find`: its kind (the third field, or the start of it for an added line), the level of an owner find or
    None, the cause the daily read gave it or None, the session (its id8, else what the line names) and the day of the message, else of its file."""
    fields = [field.strip() for field in line.removeprefix("- ").split(" | ")]
    kind = fields[2] if len(fields) > 2 else ""
    level, cause = LEVEL_IN_LINE.search(line), CAUSE_END.search(line)
    session = fixes.ID8.search(line)
    day = DAY_IN_LINE.search(line) or FILE_DAY.search(path.name)
    return Find(set_name, path, line, kind.split(":")[0], level.group(1) if level else None, cause.group(1) if cause else None,
                session.group(1) if session else (fields[1] if len(fields) > 1 else line), day.group(0) if day else today())


def new_finds(names):
    """Every line of the `new/` folders of the sets `names` but the facts lines, as `Find`s."""
    return [find_of(name, path, line) for name in names for path in sorted((set_dir(name) / "new").glob("*.md"))
            if not path.name.startswith(FACTS_FILE) for line in read_lines(path) if not FACTS_LINE.match(line)]


def waiting_finds(names, items_now):
    """The finds that may start a run (module doc, "Finds"); `items_now`: the items of the sets."""
    quiet = {(item.set, item.key) for item in items_now if item.status.lower() in QUIET_STATUSES}
    return [find for find in new_finds(names) if find.level not in WEAK_LEVELS and find.kind not in ROUTINE_KINDS
            and (find.set, find.cause) not in quiet]


def repeated_causes(finds, items_now):
    """`[<set>/<key>]` of the causes with a new find that were seen in two sessions or on two days (module doc)."""
    causes = defaultdict(list)
    for find in finds:
        if find.cause and find.kind != "part reader":  # the second line of one already counted
            causes[(find.set, find.cause)].append(find)
    known = {(item.set, item.key): item for item in items_now}
    found = []
    for key, new in causes.items():
        sessions, days = {find.session for find in new}, {find.day for find in new}
        item = known.get(key)
        if item is not None and item.status.lower() in ("fixed", "worked"):
            last = max((when for when in item.fix_dates() if when), default=None)
            new = [find for find in new if last is None or find.day > last.isoformat()]
            sessions, days = {find.session for find in new}, {find.day for find in new}
        elif item is not None:
            for when, text in item.seen():
                named = fixes.ID8.search(text)
                sessions.add(named.group(1) if named else text.strip())
                days.add(when.isoformat() if when else "")
        if new and (len(sessions) > 1 or len(days) > 1):
            found.append("/".join(key))
    return found


def weekly_at(state):
    """When the last reviewed weekly reading was; before the first one, the last run (each run read everything then). None: never."""
    return next(filter(None, (parse_time(state.get(key) or "") for key in (WEEKLY_AT, MESSAGES_AT, "last_review"))), None)


def weekly_due(state):
    """Whether a run that starts now does the weekly reading too."""
    last = weekly_at(state)
    return last is None or now_utc() - last >= datetime.timedelta(days=WEEKLY_DAYS)


def retro_reasons(names, state, registry=None):
    """Why a fixing run is due, one short English text per reason (module doc); empty: not due. `names`: the sets the project reviews."""
    found = [f"revert request {name}/{key}" for name, key in fixes.requests(retro_dir(), names)
             if older(state, "last_review", FIX_GAP_DAYS * 24) or request_is_new(name, key, state)]
    if not found and not older(state, "last_review", FIX_GAP_DAYS * 24):
        return []
    items_now = list(fixes.items_of(retro_dir() / SETS_FOLDER, names))
    if older(state, "last_review", FIX_GAP_DAYS * 24):
        found += [f"second try waits {item.set}/{item.key}" for item in items_now if item.status.lower() == "reverted"]
        finds = waiting_finds(names, items_now)
        repeated = repeated_causes(finds, items_now)
        if repeated:
            more = len(repeated) - SAMPLE_CAUSES
            found.append("seen again: " + ", ".join(repeated[:SAMPLE_CAUSES]) + (f" and {more} more" if more > 0 else ""))
        messages = message_total(state)
        if messages and weekly_due(state):
            found.append(f"weekly reading: {messages} new messages")
        if not found and older(state, "last_review", WAIT_DAYS * 24):
            reviewed = parse_time(state.get("last_review") or "")
            count = len(finds) + sum(text_item_waits(item, reviewed) for item in items_now)
            if count:
                found.append(f"{count} finds wait since {f'{reviewed.astimezone():%Y-%m-%d}' if reviewed else 'the start'}")
    return found + waiting_checks(items_now, state, registry) if found else []


def request_is_new(name, key, state):
    """Whether a revert request came after the last run."""
    reviewed = parse_time(state.get("last_review") or "")
    try:
        return reviewed is None or fixes.request_path(retro_dir(), name, key).stat().st_mtime > reviewed.timestamp()
    except OSError:
        return False


def text_item_waits(item, reviewed):
    """Whether an item of the docs run or a repeat waits and was seen since the last run."""
    return item.status.lower() == "waiting" and item.text_kind is not None and (
        reviewed is None or any(when and when >= reviewed.astimezone().date() for when, _ in item.seen()))


def split_facts(names):
    """Put the facts lines of the `new/` files of the sets `names` into files of their own (module doc, "Facts lines")."""
    for name in names:
        for path in sorted((set_dir(name) / "new").glob("*.md")):
            lines = [] if path.name.startswith(FACTS_FILE) else read_lines(path)
            facts = [line for line in lines if FACTS_LINE.match(line)]
            if not facts:
                continue
            made = write_new(name, FACTS_FILE + path.name, facts)
            if not rewrite_lines(path, [line for line in lines if not FACTS_LINE.match(line)]):
                with contextlib.suppress(OSError):  # its writer still holds the file: the next look splits it
                    made.unlink()


def rewrite_lines(path, lines):
    """Replace the lines of a findings file in one step (no lines: the file goes); False when another process holds it."""
    try:
        if not lines:
            path.unlink()
            return True
        spare = path.with_name(f"{path.name}.{secrets.token_hex(3)}.tmp")
        spare.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
        try:
            os.replace(spare, path)
        except OSError:
            spare.unlink()
            return False
        return True
    except OSError:
        return False


def facts_files(names):
    return [(name, path) for name in names for path in sorted((set_dir(name) / "new").glob(FACTS_FILE + "*.md"))]


def facts_command(directory=None, finished=False, out=None):
    """`rules-kit facts`: the facts lines that wait in the sets the project reviews; with `finished` the files the last call printed go
    to `seen/`."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    names = reviewed_sets(prepare(roots=[project.root], out=sys.stderr), project)
    folder = project_folder(project)
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        if finished:
            shown = set(state.pop(FACTS_SHOWN, None) or [])
            moved = [move_to_seen(name, path) for name, path in facts_files(names) if f"{name}/{path.name}" in shown]
            print(f"facts done: {len(moved)} file(s) moved to seen", file=out)
        else:
            split_facts(names)
            files = facts_files(names)
            for _, path in files:
                print("\n".join(read_lines(path)), file=out)
            if not files:
                print("(no facts lines)", file=out)
            state[FACTS_SHOWN] = [f"{name}/{path.name}" for name, path in files]
        save_project(folder, state)
    return 0


def news_waits(names):
    """How many lines that start a news run wait in the sets `names`."""
    return sum(bool(NEWS_DUE.search(line)) for name in names for path in (set_dir(name) / "new").glob("*.md")
               for line in read_lines(path))


def waiting_checks(items_now, state, registry=None):
    """`check waits <set>/<key>` for each `fixed` item of the retro's own fixes (not `Item.others_edit`: reading every
    project's sessions for each of them made `due` slow) with sessions started since its fix and the last review that its
    check has not read yet (`registry`: to place the fix in its repository; without it none is found). No reason of its
    own: a retro started only for a check was a needless wake of the Lead."""
    since = parse_time(state.get("last_review", ""))
    mapper = Mapper()
    reads = fixes.Reads()
    found = []
    for item in items_now:
        subscription = registry.sets.get(item.set) if registry else None
        if item.status.lower() == "fixed" and not item.others_edit and fixes.has_new_sessions(
                item, subscription, projects_dir(), since, sessions_of_set(subscription, mapper), reads):
            found.append(f"check waits {item.set}/{item.key}")
    return found


def message_total(state):
    """The new messages of the project state's MESSAGE_COUNT (the transcripts of skipped sessions left out)."""
    total = 0
    for entry in (state.get(MESSAGE_COUNT) or {}).values():
        if isinstance(entry, list) and len(entry) >= 2 and isinstance(entry[1], int) and not (len(entry) > 2 and entry[2]):
            total += entry[1]
    return total


def count_messages(raw_lines, since):
    """`(count, skipped)` of raw transcript lines: the owner messages and the named sends dated at or after `since` (a
    line with no time counts), and whether a «Retro:» or «Docs:» title stands among them."""
    count, skipped, ids, mail = 0, False, set(), set()
    for raw in raw_lines:
        if b'"custom-title"' not in raw and b'"human"' not in raw and b'SendMessage' not in raw \
                and b'mail send' not in raw and b'mail sent' not in raw:
            continue  # most lines are neither: not parsed
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        if entry.get("type") == "custom-title":
            skipped = skipped or str(entry.get("customTitle") or "").strip().startswith(SKIP_TITLES)
            continue
        stamp = parse_time(entry.get("timestamp") or "")
        if stamp and stamp < since:
            continue
        if parts.prompt_kind(entry) == "owner":
            count += 1
        elif entry.get("type") == "assistant":
            for block in (entry.get("message") or {}).get("content") or []:
                if named_send(block) and block.get("id") not in ids:
                    ids.add(block.get("id"))
                    count += 1
                elif mail_call(block):
                    mail.add(block.get("id"))
        elif entry.get("type") == "user":
            for block in mail_results(entry, mail):
                mail.discard(block.get("tool_use_id"))
                count += 1
    return count, skipped


def update_message_count(project, state, mapper):
    """Add the messages written since the last `due` to the state's MESSAGE_COUNT (only the new bytes of each main
    transcript of the project are read; a transcript with no entry from the last weekly reading, else DUE_DAYS days back)."""
    since = weekly_at(state) or now_utc() - datetime.timedelta(days=DUE_DAYS)
    counted = state.get(MESSAGE_COUNT) if isinstance(state.get(MESSAGE_COUNT), dict) else {}
    paths = {str(path): path for path in project_transcripts(project, mapper, since.timestamp() - MTIME_MARGIN_S)}
    for key in list(counted):
        if key not in paths:
            if Path(key).is_file():
                paths[key] = Path(key)
            else:
                del counted[key]
    for key, path in paths.items():
        entry = counted.get(key)
        offset, count, skipped = (entry + [False])[:3] if isinstance(entry, list) and len(entry) >= 2 else (0, 0, False)
        try:
            if path.stat().st_size < offset:
                offset = 0  # rewritten: read again
        except OSError:
            continue
        lines, offset = read_new_lines(path, offset)
        found, skip = count_messages(lines, since)
        counted[key] = [offset, count + found, bool(skipped or skip)]
    state[MESSAGE_COUNT] = counted
    return state


def due_reasons(project, folder, state, registry):
    """`[(reason, detail)]` due for the project now, in DUE_REASONS order (module doc, "Due")."""
    names = reviewed_sets(registry, project)
    found = []
    if not retro_running(state, project) and not docs_may_run(project) and not daily_running(project):
        details = retro_reasons(names, state, registry)
        if details:
            found.append(("retro", "; ".join(details)))
    news = news_waits(names)
    news_line = [("news", f"{news} line(s)")] if news and older(state, NEWS_STARTED, NEWS_GAP_HOURS) else []
    announced = set(state.get(CRITICAL_SEEN) or [])
    critical = [(mark, line) for mark, line in critical_waiting(names) if mark not in announced]
    if critical:
        found.append(("critical", f"{len(critical)} new; first: {critical_label(critical[0][1])}"))
    found += news_line
    for entry in state.get(QUESTIONS) or []:
        if isinstance(entry, dict):
            found.append(("question", f"{entry.get('item')}: {entry.get('why')}"))
    if older(state, REPORT_OFFERED, REPORT_WEEK_DAYS * 24):
        shown = [change for change in report_changes(names, report_window(state)) if change.interesting]
        if shown:
            stamp = parse_time(state.get(REPORT_OFFERED, ""))
            found.append(("report", f"{len(shown)} interesting change(s); last offer "
                          + (f"{stamp.astimezone():%Y-%m-%d}" if stamp else "never")))
    if older(state, SIGNALS_RUN, DUE_DAYS * 24):
        stamp = parse_time(state.get(SIGNALS_RUN, ""))
        found.append(("signals", f"last {stamp.astimezone():%Y-%m-%d}" if stamp else "never"))
    return found


def write_due_file(project, folder, registry, reasons=None):
    """Write the project's due flag file `<retro folder>/due/<project folder>.json` (module doc, "Due"); `reasons`:
    `due_reasons` when None. A write failure is ignored: the next `due` writes it again."""
    if reasons is None:
        reasons = due_reasons(project, folder, load_project(folder), registry)
    data = {"root": str(project.root), "checked": now_utc().isoformat(),
            "reasons": [{"reason": reason, "detail": detail} for reason, detail in reasons]}
    with contextlib.suppress(OSError):
        write_json(retro_dir() / DUE_FOLDER / f"{project.folder}.json", data)


def mark_due(project, folder, registry, reason, out):
    """`due --mark REASON`: stamp the announcement so it is not repeated; 1 when the state stays locked."""
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        if reason == "critical":
            state[CRITICAL_SEEN] = [mark for mark, _ in critical_waiting(reviewed_sets(registry, project))]
        elif reason == "report":
            mark_report(state)
        else:
            state[QUESTIONS] = []
        save_project(folder, state)
    write_due_file(project, folder, registry)
    print(f"marked: {reason} | {project.folder}", file=out)
    return 0


def due_command(directory=None, as_json=False, mark=None, run_signals=False, out=None):
    """`rules-kit due`: the due reasons of every known retro project (or the one of `directory`), one line each, and
    each project's flag file (module doc, "Due")."""
    out = out or sys.stdout
    if mark and not directory:
        print("--mark needs --project", file=sys.stderr)
        return 2
    if directory:
        project = project_for(directory)
        if not project:
            return no_project(directory)
        projects = [(project, project_folder(project))]
    else:
        projects = list(retro_projects())
    registry = load_registry(roots=[project.root for project, _ in projects])
    if mark:
        return mark_due(projects[0][0], projects[0][1], registry, mark, out)
    rows = []
    mapper = Mapper()
    for project, folder in projects:
        with project_lock(folder) as held:
            state = update_message_count(project, load_project(folder), mapper)
            if not state.get(REPORT_OFFERED) and not state.get(REPORT_FROM):  # the first window keeps its start
                state[REPORT_FROM] = (now_utc() - datetime.timedelta(days=REPORT_WEEK_DAYS)).isoformat()
            if held:  # else the count waits for the next `due` (it reads the same bytes again)
                save_project(folder, state)
        reasons = due_reasons(project, folder, state, registry)
        if run_signals and any(reason == "signals" for reason, _ in reasons):
            with contextlib.redirect_stdout(sys.stderr):
                code = signals_command(str(project.root), out=sys.stderr)
            if code == 0:
                reasons = [(reason, detail) for reason, detail in reasons if reason != "signals"]
        write_due_file(project, folder, registry, reasons)
        rows += [{"project": project.folder, "root": str(project.root), "reason": reason, "detail": detail}
                 for reason, detail in reasons]
    if as_json:
        print(json.dumps(rows, ensure_ascii=False), file=out)
    else:
        for row in rows:
            print(f"due | {row['project']} | {row['root']} | {row['reason']} | {' '.join(row['detail'].split())}",
                  file=out)
    return 0
