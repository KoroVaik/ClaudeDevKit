"""The retro's review stage: `items`, `done`, the due reasons and the run file, `add`, and the item commands of the fix
loop (`replay`, `fixed`, `describe`, `self-check`, `check`, `change`, `docs-finding`, `sweep`, `link`, `revert`,
`global`, `mark`, `request`, `list`). A stage of `retro.py`: it binds these functions to its own names (the stage loop there), so the
shared helpers and constants come from `retro.py`."""


def seen_cost(line):
    """The share of the weekly limit (in percent) that a `- seen:` line names (the spend plugin writes it into the detail of
    its rework, model and waste findings as `X% of the weekly limit`); 0 for none."""
    total = 0.0
    for number in WEEKLY_SHARE.findall(line):
        with contextlib.suppress(ValueError):
            total += float(number)
    return total


def read_item(path):
    """`(status, kind, sightings, cost)` of one item file; cost: the sum of `seen_cost` of its `- seen:` lines."""
    status = kind = "?"
    sightings = 0
    cost = 0.0
    for line in read_lines(path):
        if line.startswith("- status:"):
            status = fixes.status_word(line[len("- status:"):].strip() or "?")
        elif line.startswith("- kind:"):
            kind = line[len("- kind:"):].strip() or "?"
        elif line.startswith("- seen:"):
            sightings += 1
            cost += seen_cost(line)
    return status, kind, sightings, cost


def cost_text(cost):
    """`X.Y%` for a cost, `0%` for none."""
    return f"{cost:.1f}%" if cost else "0%"


def items(directory=None, out=None):
    """Print the project's new findings and items, and record which `new/` files were shown (see the module doc)."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    names = reviewed_sets(prepare(roots=[project.root], out=sys.stderr), project)
    for set_name, key in fixes.expire(retro_dir(), retro_dir() / SETS_FOLDER, names):
        print(f"expired: {set_name}/{key}", file=out)
    recent = fixes.recent_fixes(retro_dir() / SETS_FOLDER, names)
    folder = project_folder(project)
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        lines = {}  # set name -> its new findings
        shown = []
        for name in names:
            new = set_dir(name) / "new"
            files = sorted(new.glob("*.md")) if new.is_dir() else []
            lines[name] = [breakage_note(line, recent) for path in files for line in read_lines(path)]
            shown += [f"{name}/{path.name}" for path in files]
        state = load_project(folder)
        state["shown"] = shown
        save_project(folder, state)
    print(retro_dir(create=False) / SETS_FOLDER, file=out)
    print("sets: " + ", ".join(names), file=out)
    reviewed = parse_time(state.get("last_review", ""))
    print("last review: " + (reviewed.astimezone().strftime("%Y-%m-%d %H:%M") if reviewed else "never"), file=out)
    version = load_state(retro_dir(create=False)).get("claude_version")  # the global state, read only
    if version:
        print(f"claude code: {version}", file=out)
    print("\n## Priority: token problems (read first)", file=out)
    print_by_set(lines, out, lambda line: URGENT_LINE.search(line))
    print("\n## New findings", file=out)
    print_by_set(lines, out, lambda line: not URGENT_LINE.search(line))
    print("\n## Revert requests", file=out)
    print("\n".join(f"{set_name} | {key}" for set_name, key in fixes.requests(retro_dir(), names)) or "(none)", file=out)
    print("\n## Items", file=out)
    counts = []
    for name in names:
        found = []
        folder_items = set_dir(name) / "items"
        for path in sorted(folder_items.glob("*.md")) if folder_items.is_dir() else []:
            status, kind, sightings, cost = read_item(path)
            found.append((KIND_ORDER.get(kind, 1), -cost, -sightings, path.stem,
                          f"{path.stem} | {status} | {kind} | sightings {sightings} | cost {cost_text(cost)}"))
        rows = [row for *_, row in sorted(found)]  # KIND_ORDER, then the costliest, the most seen, by key
        print(f"### {name} ({folder_items})", file=out)
        print("\n".join(rows) or "(none)", file=out)
        counts.append(f"landed fixes in the last 7 days ({name}): "
                      f"{fixes.landed(retro_dir(), name)} of {FIXES_PER_WEEK}")
    print("\n" + "\n".join(counts), file=out)
    return 0


def breakage_note(line, recent):
    """The finding line, with `| possible breakage: <key>` when it names a file of a recent fix (`fixes.breakage`)."""
    key = fixes.breakage(line, recent)
    return f"{line} | possible breakage: {key}" if key else line


def print_by_set(lines, out, keep):
    """The lines of each set that `keep` accepts under a `### <set>` heading; `(none)` when no set has one."""
    shown = False
    for name, found in lines.items():
        chosen = [line for line in found if keep(line)]
        if chosen:
            print(f"### {name}\n" + "\n".join(chosen), file=out)
            shown = True
    if not shown:
        print("(none)", file=out)


def done(directory=None, out=None, branch=None):
    """Move the `new/` files the last `items` showed to `seen/`, stamp `last_review` and `retro_branch`, drop old files
    of `seen/`."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry_now = prepare(roots=[project.root], out=sys.stderr)
    names = reviewed_sets(registry_now, project)
    folder = project_folder(project)
    moved = 0
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        for entry in state.pop("shown", None) or []:
            name, _, file_name = str(entry).partition("/")  # `<set>/<file>`; an older entry with no set is dropped
            source = set_dir(name) / "new" / Path(file_name).name
            if name not in names or not file_name or not source.is_file():
                continue
            seen = set_dir(name) / "seen"
            seen.mkdir(parents=True, exist_ok=True)
            target = seen / source.name
            while target.exists():
                target = seen / f"{source.stem}-{secrets.token_hex(3)}{source.suffix}"
            os.replace(source, target)
            os.utime(target)  # the age counts from the review, not from the finding
            moved += 1
        state["last_review"] = now_utc().isoformat()
        pending = state.pop(MESSAGES_PENDING, None)
        pending_at = state.pop(MESSAGES_PENDING_AT, None)
        if isinstance(pending, dict):  # the lines `messages` gave this run's readers are read
            cursor = state.get(MESSAGES_CURSOR) if isinstance(state.get(MESSAGES_CURSOR), dict) else {}
            cursor = {key: value for key, value in {**cursor, **pending}.items() if Path(key).is_file()}
            state[MESSAGES_CURSOR] = cursor
            state[MESSAGES_AT] = pending_at or state["last_review"]
        state[MESSAGE_COUNT] = {key: [entry[0], 0] + entry[2:3] for key, entry in (state.get(MESSAGE_COUNT) or {}).items()
                                if isinstance(entry, list) and len(entry) >= 2}
        if branch:
            state["retro_branch"] = branch
        else:
            state.pop("retro_branch", None)
        save_project(folder, state)
        write_run_file(project, state, names, registry_now)
    limit = time.time() - SEEN_DAYS * 86400
    for name in names:
        seen = set_dir(name) / "seen"
        for old in seen.iterdir() if seen.is_dir() else []:
            with contextlib.suppress(OSError):
                if old.is_file() and old.stat().st_mtime < limit:
                    old.unlink()
    print(f"marked reviewed: {moved} file(s) moved to seen", file=out)
    return 0


def older(state, key, hours):
    """True when the stamp `key` is missing or at least `hours` old."""
    stamp = parse_time(state.get(key, ""))
    return not stamp or now_utc() - stamp >= datetime.timedelta(hours=hours)


def new_record_count(names):
    """The finding lines (`- `) waiting in the `new/` of the sets `names`."""
    return sum(len(read_lines(path)) for name in names for path in (set_dir(name) / "new").glob("*.md"))


def news_waits(names):
    """Whether a line of the daily Claude news check (claude_news.py) waits in the `new/` of the sets `names`."""
    return any(NEWS_LINE in line for name in names for path in (set_dir(name) / "new").glob("*.md")
               for line in read_lines(path))


def retro_reasons(names, state, registry=None):
    """Why a retro is due, one short English text per reason (empty: not due): the last review is at least
    REVIEW_HOURS old (or none) and, in the sets (`names`) the project reviews, RETRO_ENOUGH or more finding lines wait
    in `new/`, or one Claude news line does (its facts are promised within a day,
    docs/features/claude-updates-news.md), or a revert request waits, or a `reverted` item waits for its second try. The checks that
    wait (`waiting_checks`) are named only beside another reason. The messages details (`<N> new messages`,
    `3 days since review`, module doc "Due") need no REVIEW_HOURS wait."""
    found = []
    messages = message_total(state)
    if messages >= DUE_MESSAGES:
        found.append(f"{messages} new messages")
    elif messages and older(state, "last_review", DUE_DAYS * 24):
        found.append(f"{DUE_DAYS} days since review")
    if not older(state, "last_review", REVIEW_HOURS):
        return found
    count = new_record_count(names)
    if count >= RETRO_ENOUGH:
        found.append(f"{count} new records")
    elif news_waits(names):
        found.append("Claude news waits")
    found += [f"revert request {name}/{key}" for name, key in fixes.requests(retro_dir(), names)]
    items_now = list(fixes.items_of(retro_dir() / SETS_FOLDER, names))  # a generator, read twice below
    found += [f"second try waits {item.set}/{item.key}" for item in items_now if item.status.lower() == "reverted"]
    return found + waiting_checks(items_now, state, registry) if found else []


def waiting_checks(items_now, state, registry=None):
    """`check waits <set>/<key>` for each `fixed` item of the retro's own fixes (not `Item.others_edit`: reading every
    project's sessions for each of them made `due` slow) with sessions started since its fix and the last review that its
    check has not read yet (`registry`: to place the fix in its repository; without it none is found). No reason of its
    own: `rules-kit check` reads every fixed item in each run, so the check waits for a retro due for another reason,
    and a retro started only for it was a needless wake of the Lead."""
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


def sessions_of_set(subscription, mapper):
    """The sessions whose transcripts can show a set's problem, as `wanted(transcript path)` for `fixes.check` and
    `fixes.has_new_sessions`; None: every project's sessions. A project's own set (its root is a retro project's main
    checkout) is checked in that project's sessions only; a plugin set and the owner's global set in the sessions of
    every project (the global rules hold in all projects)."""
    if subscription is None:
        return None
    root = subscriptions.fold(subscriptions.canon(subscription.root))
    if root == subscriptions.fold(subscriptions.canon(subscriptions.global_dir())):
        return None
    project = mapper.project_of_cwd(str(subscription.root))
    if project is None or subscriptions.fold(subscriptions.canon(project.root)) != root:
        return None

    def wanted(path):
        found = mapper.project_of_transcript(path)
        return found is not None and subscriptions.fold(subscriptions.canon(found.root)) == root
    return wanted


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
    transcript of the project are read; a transcript with no entry from the last review, else DUE_DAYS days back)."""
    since = parse_time(state.get("last_review") or "") or now_utc() - datetime.timedelta(days=DUE_DAYS)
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


def retro_due(names, state, registry=None):
    """Whether a retro is due (`retro_reasons` gives any reason); the run file's `retro_due`."""
    return bool(retro_reasons(names, state, registry))


def write_run_file(project, state, names, registry=None):
    """Write the project's run file from its state (see "Run file" in the module doc); `names`: the sets the project
    reviews. The caller holds the project lock. A write failure is ignored: the next start or review writes it again."""
    data = {"root": state.get("root"), "retro_started": state.get("retro_started"),
            "last_review": state.get("last_review"), "retro_branch": state.get("retro_branch"),
            "retro_due": retro_due(names, state, registry)}
    with contextlib.suppress(OSError):
        write_json(retro_dir() / RUNS_FOLDER / f"{project.folder}.json", data)


def docs_may_run(project):
    """Whether dev-kit's weekly docs session may still run: its `docs.json` (read as a file, never through an import;
    dev-kit's state folder of the project, env DEV_KIT_STATE_DIR else `~/.claude/dev-kit`) has `docs_started` younger
    than START_GUARD_HOURS and newer than `docs_done`. The retro session never starts beside it."""
    try:
        docs = json.loads((state_root() / project.folder / "docs.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    if not isinstance(docs, dict):
        return False
    started, finished = parse_time(docs.get("docs_started", "")), parse_time(docs.get("docs_done", ""))
    return bool(started and not older(docs, "docs_started", START_GUARD_HOURS) and (not finished or started > finished))


def add(text, sender=None, directory=None, out=None, set_name=None, packet=None, critical=False, owner_pointed=False):
    """Add one finding line to the `new/` of a set, as a file of its own. `set_name` names the set; otherwise the
    project (`--project`, see `project_for`) is the alias for the sets it reviews that the text names (a file or a
    skill or agent of that set), else for its own set. `packet`: the part reader's packet the finding came from; a set
    none of whose own signs fired for that part also gets a `sign-gap` line in the same file (`packets.gap_line`).
    `critical`: the line counts as critical whatever it says (a refusal to move to a fresh context is written
    `move refusal | <reason>`): its file name ends CRITICAL_FILE_END, so `rules-kit due` tells the Lead of every
    project that reviews the set."""
    out = out or sys.stdout
    registry = None
    project = None
    data = None
    if packet:
        data = packets.load(packet)
        if data is None:
            print(f"no packet at {packet} (its .json beside it is missing or broken)", file=sys.stderr)
            return 2
    if set_name:
        registry = prepare(out=sys.stderr)
        if set_name not in registry.sets:
            print(f"no rule set named {set_name} (known: {', '.join(registry.sets) or 'none'})", file=sys.stderr)
            return 2
        names = [set_name]
    else:
        project = project_for(directory)
        if not project:
            return no_project(directory)
        registry = prepare(roots=[project.root], out=sys.stderr)
        reviewed = reviewed_sets(registry, project)
        named = [name for name in sets_of_text(str(text), registry, text_roots(project.root)) if name in reviewed]
        if FACT_LINE.match(str(text)) and FACTS_SET in reviewed:  # the scan routes its `claude app` lines the same way
            named = [FACTS_SET]
        names = named or [project_set_name(registry, project)]
    if not sender:
        origin = Mapper().root_of(str(Path.cwd().resolve()))
        sender = origin.name
    stamp = datetime.datetime.now()
    line = f"- {stamp.date().isoformat()} | from {sender} | {' '.join(str(text).split())}"
    if data and data.get(DEEP_KEY):  # a finding from a `pick` packet: `deep-cost` counts it
        line += f" | deep: {data[DEEP_KEY]}"
    if owner_pointed:  # the retro copies the line into the item's `seen:`, which makes the item owner-pointed
        line += f" | {fixes.OWNER_POINTED}"
    for name in names:
        file_name = f"add-{stamp.date().isoformat()}-{stamp.strftime('%H%M%S')}-{secrets.token_hex(3)}"
        if critical:  # its own file, so the sign-gap line is never critical
            print(f"added to {write_new(name, file_name + CRITICAL_FILE_END, [line])}", file=out)
        gap = packets.gap_line(data, name, stamp.date().isoformat()) if data else None
        lines = ([] if critical else [line]) + ([gap] if gap else [])
        if lines:
            print(f"added to {write_new(name, file_name + '.md', lines)}", file=out)
        if gap:
            print(f"sign gap recorded for {name}", file=out)
    record_events.problem("agent_report", f"agent_report|{stamp.date().isoformat()}|{text_hash(' '.join(str(text).split()))}",
                          RECORD_SOURCE, project=project.name if project else None,
                          session=os.environ.get("CLAUDE_CODE_SESSION_ID") or None, place_kind="rule",
                          place=", ".join(names), detail="critical" if critical else None)
    return 0


def item_or_error(key, set_name):
    """`(Item, registry)`, or `(None, None)` after printing why on stderr (no such item, or in several sets)."""
    registry = prepare(out=sys.stderr)
    item, error = fixes.find_item(retro_dir() / SETS_FOLDER, key, set_name)
    if error:
        print(error, file=sys.stderr)
        return None, None
    return item, registry


def own_set_of(registry, mapper):
    """A function: a transcript's project set name, or None (for the replay packets' candidate sets)."""
    def find(path):
        project = mapper.project_of_transcript(path)
        return project_set_name(registry, project) if project else None
    return find


def replay_command(key, set_name=None, files=(), out=None):
    out = out or sys.stdout
    item, registry = item_or_error(key, set_name)
    if not item:
        return 2
    written = fixes.replay(item, registry, projects_dir(), retro_dir(), own_set_of(registry, Mapper()),
                           [str(Path(name).resolve()) for name in files])
    for role, path, label in written:
        print(f"{role} | {path} | {label}", file=out)
    problem = sum(role == "problem" for role, _, _ in written)
    if item.text_kind:
        print(f"{item.text_kind}: good parts only", file=out)
    print(f"replay {item.set}/{item.key}: problem parts {problem}, good parts {len(written) - problem}", file=out)
    return 0


def text_arguments(command, default=""):
    """The flags of the report's texts of a change (`fixes.TEXTS`)."""
    command.add_argument("--title", default=default, help="a short heading of the change, plain Ukrainian")
    command.add_argument("--where", default=default, help="who sees the change: Lead, помічники, усі сесії, ...")
    command.add_argument("--case", default=default, help="the real case: date, session, the owner's words")
    command.add_argument("--details", default=default, help="what changed, in more detail")
    command.add_argument("--what-fixed", default=default, help="the skill, agent, command or hook, and whose")


def change_arguments(command, required=False):
    """The flags of a `change:` line (`fixed`, `revert`, `change`)."""
    command.add_argument("--change", default="", required=required,
                         help="the solution: what is different now, plain Ukrainian, one line")
    command.add_argument("--why", default="", required=required,
                         help="the cause in plain words: what happened to the owner or ate the limit")
    command.add_argument("--effect", default="", help="kept in the item, shown nowhere")
    command.add_argument("--saves", type=float, help="estimated share of the weekly limit saved per week")
    command.add_argument("--visible", action="store_true", help="it changes what the owner sees or does")
    text_arguments(command)


def asked_argument(command):
    """`--asked` (`change`, `describe`): the report leaves the change out (`fixes.OWNER`)."""
    command.add_argument("--asked", action="store_true",
                         help="the owner's own remark or request caused the change and he saw its changed-rule line: not in the report")


def describe_arguments(command):
    command.add_argument("--item", required=True, help="the item's cause key")
    command.add_argument("--set", dest="set_name", help="the set of the item (when the key is in several)")
    command.add_argument("--at", help="which change, when the item holds several: the moment of its line")
    command.add_argument("--project", help="any folder of the project (the item is found in every set without it)")
    command.add_argument("--change", help="the solution, a new text of the change itself")
    command.add_argument("--why", help="the cause")
    text_arguments(command, default=None)
    asked_argument(command)


def texts_of(args):
    return {name: getattr(args, name) for name in fixes.TEXTS}


def change_of(args):
    return {"change": args.change, "why": args.why, "effect": args.effect, "saves": args.saves, "visible": args.visible,
            **texts_of(args)}


RETRO_FOUND = ("retro", "handed")  # the sources of a change that comes from a finding of the retro
ASKED_REFUSAL = "--asked is not for a change that comes from a finding of the retro: the report shows it"


def describe_command(key, texts, set_name=None, at=None, directory=None, out=None):
    """`rules-kit describe`: fill or rewrite the texts of one recorded change in every set that holds it
    (`fixes.describe`); `texts`: `change`, `why` and the `fixes.TEXTS`, None for one left as it is; a true `asked`
    marks the change as asked for by the owner (`fixes.OWNER`). Exit 2 when the item holds several changes and `at` names
    none of them (they are listed), or when `asked` meets a change the retro found."""
    out = out or sys.stdout
    if directory and not project_for(directory):
        return no_project(directory)
    if all(text is None for text in texts.values()):
        print("nothing to write: give at least one text or --asked", file=sys.stderr)
        return 2
    if texts["change"] is not None and not filled(texts["change"]):
        print("--change cannot be empty", file=sys.stderr)
        return 2
    item, _ = item_or_error(key, set_name)
    if not item:
        return 2
    rows = fixes.recorded_changes(item)
    if not rows:
        print(f"{item.set}/{item.key} has no change line", file=sys.stderr)
        return 2
    wanted = " ".join(at.replace("T", " ").split()) if at else None
    found = [change for label, change in rows if wanted in (None, label)]
    if len(found) != 1:
        print(f"{item.set}/{item.key}: " + (f"no change at {wanted}" if wanted else "several changes") + ", add --at:",
              *(f"  {label} | {change.change}" for label, change in rows), sep="\n", file=sys.stderr)
        return 2
    if texts.get("asked") and found[0].source in RETRO_FOUND:
        print(ASKED_REFUSAL, file=sys.stderr)
        return 2
    for written in fixes.describe(retro_dir() / SETS_FOLDER, found[0], texts):
        print(f"described: {written.set}/{written.key}", file=out)
    return 0


def fixed_command(key, commit, set_name=None, what="", sign=False, out=None, change=None):
    """`rules-kit fixed`: record a landed fix (`fixes.fixed`); `change`: the dict of the change flags (`change_of`; a
    `change:` line with source `retro` when `--change` is given)."""
    out = out or sys.stdout
    item, registry = item_or_error(key, set_name)
    if not item:
        return 2
    subscription = registry.sets.get(item.set)
    repo = fixes.set_repo(subscription, subscriptions.global_dir())
    files = fixes.changed_files(repo, commit, subscription)
    if files is None:
        print(f"no commit {commit} in {repo}", file=sys.stderr)
        return 1
    refusal = fixes.self_fix_refusal(item, item.set, files, retro_dir() / SETS_FOLDER)
    if refusal:
        print(refusal, file=sys.stderr)
        return 3
    fixes.fixed(item, retro_dir(), item.set, commit, files, what, sign, change=change)
    print(f"{item.status} {item.set}/{item.key}: {commit[:8]} ({', '.join(files)}); landed in the last 7 days: "
          f"{fixes.landed(retro_dir(), item.set)} of {FIXES_PER_WEEK}", file=out)
    return 0


def self_check_command(key, files, set_name=None, out=None):
    """`rules-kit self-check`: the self-fix rules of `fixed` (`fixes.self_fix_refusal`) before any edit is made;
    `ok` (exit 0) or the refusal (exit 3). Files: relative to the set root or to the repository
    (`plugins/rules-kit/...`), as `fixed` sees them."""
    item, _ = item_or_error(key, set_name)
    if not item:
        return 2
    refusal = fixes.self_fix_refusal(item, item.set, [str(name) for name in files], retro_dir() / SETS_FOLDER)
    print(refusal or "ok", file=out or sys.stdout)
    return 3 if refusal else 0


def check_command(directory=None, out=None):
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    names = reviewed_sets(registry, project)
    shown = 0
    listed = {}  # a session list already printed -> the item it was printed under
    table = {}  # session id -> (start, transcript) of every session named: printed once, after the items
    mapper = Mapper()
    reads = fixes.Reads()  # shared by all items: each repository and transcript is read once
    store = fixes.open_store()  # read only; None: every figure says the store is unreadable
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, names):
        status = item.status.lower()
        if status not in ("fixed", "worked"):
            continue
        subscription = registry.sets.get(item.set)
        wanted = sessions_of_set(subscription, mapper)
        own = fixes.store_project(subscription.root) if wanted is not None else None
        returned = fixes.returned_after_worked(store, item, own) if status == "worked" else None
        if status != "fixed" and not returned:
            continue
        text, found, moment = fixes.check_detail(item, subscription, projects_dir(), wanted, reads)
        sessions = [f"{title or '-'} ({main.stem[:8]})" for _, title, main in found]
        table.update({main.stem: (begin, main) for begin, _, main in found})
        print(f"{item.set} | {item.key} | {text} | sessions after: {len(sessions)}", file=out)
        if returned:
            print(f"  {returned}", file=out)
        first = listed.setdefault(tuple(sessions), f"{item.set}/{item.key}")
        if sessions and first != f"{item.set}/{item.key}":
            print(f"  the same sessions as {first}", file=out)  # one list per distinct set, not one per item
        else:
            if sessions:
                print("  sessions: " + "; ".join(sessions), file=out)
        if moment is not None:
            for line in fixes.impact_lines(store, item, projects_dir(), moment, found, wanted, reads, own):
                print(f"  {line}", file=out)
        shown += 1
    if store is not None:
        store.close()
    if table:
        print("## Sessions (id | start | transcript)", file=out)
        for begin, main in sorted(table.values(), key=lambda row: row[0], reverse=True):
            print(f"{main.stem[:8]} | {begin.astimezone().strftime('%Y-%m-%d %H:%M')} | {main}", file=out)
    if not shown:
        print("no fixed items to check", file=out)
    return 0


def file_owner(registry, name):
    """`(set, path relative to its root)` of a rule file a session edited, or `(None, None)`: the file as given (relative
    to the current folder), else its path in the main checkout (an edit in a worktree), else, for a
    `plugins/<plugin>/...` path, the plugin set of that name (the installed plugins are a copy of the plugin repo)."""
    path = Path(name) if Path(name).is_absolute() else Path.cwd() / name
    candidates = [path]
    code, top = fixes.git(path.parent if path.parent.is_dir() else Path.cwd(), "rev-parse", "--show-toplevel")
    main = folder_naming.main_checkout(path.parent) if path.parent.is_dir() else None
    if code == 0 and main is not None:
        rel = os.path.relpath(path, top)
        if not rel.startswith(".."):
            candidates.append(Path(main) / rel)
    for candidate in candidates:
        owner = registry.owner(candidate)
        if owner:
            return owner.set, owner.set.rel(candidate)
    match = re.search(r"/plugins/([\w.-]+)/(.+)$", subscriptions.canon(path))
    if match:
        plugins = subscriptions.fold(subscriptions.canon(subscriptions.plugins_dir()))
        for found in registry.sets.values():
            if found.root.name == match.group(1) and \
                    subscriptions.fold(subscriptions.canon(found.root.parent)) == plugins and found.rules_for(match.group(2)):
                return found, match.group(2)
    return None, None


def change_command(directory, files, commit, change, key=None, set_name=None, out=None):
    """`rules-kit change`: a session's rule edit becomes a check item per set (module doc, "Edits of other sessions";
    `fixes.edit_item`); with `key`, the retro item whose handed finding the edit builds gets the lines (source
    `handed`). A file no set owns: `no set: <file>`, skipped. `commit` is needed (exit 2 without) unless every file is
    in no git repository: then the item key ends a short hash of the file paths and the fix is date-only."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    if key and change.get("asked"):
        print(ASKED_REFUSAL, file=sys.stderr)
        return 2
    commit = (commit or "").strip()
    if not commit:
        absolute = [Path(name) if Path(name).is_absolute() else Path.cwd() / name for name in files]
        if any(fixes.git(path.parent if path.parent.is_dir() else Path.cwd(), "rev-parse", "--git-dir")[0] == 0
               for path in absolute):
            print("--commit names the commit of the edit (the files are in a git repository)", file=sys.stderr)
            return 2
    registry = prepare(roots=[project.root], out=sys.stderr)
    today_date = datetime.date.today()
    by_set = {}
    for name in files:
        found, rel = file_owner(registry, name)
        if found is None:
            print(f"no set: {name}", file=out)
            continue
        by_set.setdefault(found.name, []).append(rel)
    sets_root = retro_dir() / SETS_FOLDER
    if key:
        item, error = fixes.find_item(sets_root, key, set_name)
        if error:
            print(error, file=sys.stderr)
            return 2
        named = [rel for rels in by_set.values() for rel in rels] or list(files)
        fixes.edit_item(sets_root, item.set, item.key, item.title, commit or None, named, today_date, "handed", change,
                        item)
        print(f"handed item fixed: {item.set}/{item.key}", file=out)
        return 0
    short = commit[:7] or hashlib.sha1("\n".join(sorted(map(str, files))).encode("utf-8")).hexdigest()[:7]
    item_key = f"edit-{today_date.isoformat()}-{short}"
    for name, rels in by_set.items():
        fixes.edit_item(sets_root, name, item_key, change.get("change"), commit or None, rels, today_date, "session",
                        change)
        print(f"edit item: {name}/{item_key} | {', '.join(rels)}", file=out)
    return 0


def kebab(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


RULE_FILES = 5  # `rule-files` gives this many, as many old docs as the weekly docs run takes
RULES_CHECKED = "rules_checked"  # project state: rule file -> when its last search for repeats was


def rule_files_command(directory=None, checked=(), out=None):
    """Rule files (docs/features/fix-agent-problems-in-the-retro.md, "The retro looks for repeats in old rules"): `rules-kit
    rule-files` prints the RULE_FILES `.md` files of the sets the project reviews that no run has checked for the longest
    (never checked first), `<path> | never checked` or `<path> | checked <date>`, then `rule files: <shown> of <all>`. Left
    out: a file of type `technical` and one the set's `special editor` names. `--checked PATH ...` stamps files as checked
    now, a worktree's path counting as the main checkout's; the stamps are `rules_checked` in the project's `state.json`,
    `<set>/<path in the set>` -> ISO time, and a file that is gone is dropped.
    """
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    files = {}  # `<set>/<path relative to the set root>` -> path
    for name in reviewed_sets(registry, project):
        found = registry.sets.get(name)
        if found is None:
            continue
        for path in sorted({path for rule in found.files if rule.pattern.endswith(".md")
                            for path in Path(found.root).glob(rule.pattern) if path.is_file()}):
            rel = path.relative_to(found.root).as_posix()
            owner = registry.owner(path)
            if owner and owner.set is found and found.type_of(path) != "technical" and \
                    "/.claude/worktrees/" not in f"/{rel}" and rel not in (found.special_editor or ""):
                files[f"{name}/{rel}"] = path
    folder = project_folder(project)
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        stored = state.get(RULES_CHECKED)
        dates = {key: value for key, value in (stored if isinstance(stored, dict) else {}).items()
                 if key in files and parse_time(value)}
        if checked:
            for given in checked:
                owner, rel = file_owner(registry, given)
                key = f"{owner.name}/{rel}" if owner else None
                if key in files:
                    dates[key] = now_utc().isoformat()
                    print(f"checked: {key}", file=out)
                else:
                    print(f"not a rule file of this project's sets, skipped: {given}", file=out)
            state[RULES_CHECKED] = dates
            save_project(folder, state)
            return 0
    for key in sorted(files, key=lambda key: (dates.get(key, ""), key))[:RULE_FILES]:
        when = f"checked {parse_time(dates[key]).astimezone():%Y-%m-%d}" if key in dates else "never checked"
        print(f"{files[key]} | {when}", file=out)
    print(f"rule files: {min(len(files), RULE_FILES)} of {len(files)}", file=out)
    return 0


def docs_key(file, passage, prefix="docs"):
    """The default key of a docs-run item (`docs_finding_command`); `prefix`: `repeat` for a repeat,
    whose key has the whole path: the same words stand in several files, and many are named `SKILL.md`."""
    words = kebab(passage).split("-")[:DOCS_KEY_WORDS]
    return "-".join(part for part in [prefix, kebab(Path(file).with_suffix("") if prefix == "repeat" else Path(file).stem)] + words if part)


def docs_owner(registry, project, name):
    """`(set, rel)` of a file the docs run names: as given when absolute, else from the project's main checkout."""
    path = Path(name)
    return file_owner(registry, str(path if path.is_absolute() else Path(project.root) / path))


def read_docs_item(path):
    """`(title, status, seen text, {body label: text})` of a docs item of the weekly run (`docs_finding_command`)."""
    title, status, seen, body = "", "", "", {}
    try:
        lines = Path(path).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        lines = []
    for line in lines:
        text = line.strip()
        if text.startswith("# ") and not title:
            title = text[2:].strip()
        elif text.startswith("- status:"):
            status = text[len("- status:"):].strip().split()[0].lower() if text[len("- status:"):].strip() else ""
        elif text.startswith("- seen:") and not seen:
            seen = text.split("|", 1)[1].strip() if "|" in text else ""
        else:
            for label in ("Було", "Це проблема, бо", "Виправлення", "Стане"):
                if text.startswith(label + ":"):
                    body[label] = text[len(label) + 1:].strip()
    return title, status, seen, body


def docs_finding_command(directory, file=None, passage="", change="", key=None, from_item=None, out=None,
                         repeat=False):
    """Docs finding (docs/features/fix-agent-problems-in-the-retro.md, "The docs cleanup's rule findings are fixed at once"): the weekly docs run (`Docs: <project>`) hands a
    finding that would change rule text to the retro. `rules-kit docs-finding --file F --passage TEXT --change TEXT` finds
    the set owning F (`file_owner`; a relative F is taken from the project's main checkout) and writes item KEY there
    (default `docs-<file stem>-<first DOCS_KEY_WORDS words of the passage>`, kebab-case) with `fixes.docs_finding`
    (`scripts/fixes.py`, "Docs-run items": kind `docs run`, `from: <repo folder>`, the `seen:` line `<date> | docs run |
    <file> | <passage>`). Printed `docs item: <set>/<key>`, `known: <set>/<key>` for a closed item whose passage did not
    change, or `no set: <file>` (exit 0: the docs run keeps its own item). `--from-item PATH` reads a docs item of the
    weekly run (`# <title>`, `- status:`, `- seen: <date> | <file and passage>`, body lines `Було:`, `Це проблема, бо:`,
    `Виправлення:`, `Стане:`): status `owner` or `open` and a path in its `seen:` text owned by a set (the first such
    path) make the item KEY = the docs item's file name, passage `Було:` (else the `seen:` text), change `Виправлення:`
    plus `Стане:`; printed `moved: <path> -> <set>/<key>`, else `kept: <path> (<why>)`. The docs item is not changed: the
    caller closes it. `--repeat`: the finding is a rule written twice or two rules that disagree (kind `repeat`, default key
    `repeat-...`, `scripts/fixes.py`, "Repeats"); the docs run and the retro's own search both write it so.
    """
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    sets_root = retro_dir() / SETS_FOLDER
    origin = Path(project.root).name
    kind = fixes.REPEAT_KIND if repeat else fixes.DOCS_KIND
    if from_item:
        title, status, seen, body = read_docs_item(from_item)
        if status not in DOCS_OPEN:
            print(f"kept: {from_item} (status {status or 'none'})", file=out)
            return 0
        owned = next(((found, rel) for found, rel in (docs_owner(registry, project, name)
                                                       for name in DOCS_PATH.findall(seen)) if found), None)
        if not owned:
            print(f"kept: {from_item} (no set owns a file of: {seen or 'no seen line'})", file=out)
            return 0
        found, rel = owned
        key = Path(from_item).stem
        change = "; ".join(part for part in (body.get("Виправлення"), body.get("Стане") and
                                             f"стане: {body['Стане']}") if part)
        result = fixes.docs_finding(sets_root, found.name, key, title, rel, body.get("Було") or seen, change, origin,
                                    kind=kind)
        print(f"moved: {from_item} -> {found.name}/{key}" + (" (known)" if result == "known" else ""), file=out)
        return 0
    if not (file and passage and change):
        print("--file, --passage and --change are needed (or --from-item)", file=sys.stderr)
        return 2
    found, rel = docs_owner(registry, project, file)
    if found is None:
        print(f"no set: {file}", file=out)
        return 0
    key = kebab(key) if key else docs_key(rel, passage, "repeat" if repeat else "docs")
    result = fixes.docs_finding(sets_root, found.name, key, f"{rel}: {fixes.docs_passage(passage)}"[:120], rel,
                                passage, change, origin, kind=kind)
    print(f"{'known' if result == 'known' else 'docs item'}: {found.name}/{key}", file=out)
    return 0


# The retro's own commits (its fixes, their `git revert --no-edit`, the restore of a needless edit's files) and the owner's undo.
SWEEP_SKIP = ("retro-fix", 'Revert "retro-fix', "retro-revert", "rule-undo: ")  # the last: `owner_undo.SUBJECT`


def sweep_root(subscription, project):
    """`(git folder, its top)` to read a set's history: the set's root, else `<project>/plugins/<root name>` (the plugin
    repo holds the source of an installed plugin); `(None, None)` when neither is in git."""
    for folder in (subscription.root, Path(project.root) / "plugins" / subscription.root.name):
        if Path(folder).is_dir():
            code, top = fixes.git(folder, "rev-parse", "--show-toplevel")
            if code == 0:
                return Path(folder), Path(top)
    return None, None


def sweep_command(directory=None, out=None):
    """`rules-kit sweep`: a check item for every commit since the last review that touched a file of a set the project
    reviews and that no item names yet (module doc, "Sweep")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    since = parse_time(load_project(project_folder(project)).get("last_review", "")) or \
        now_utc() - datetime.timedelta(days=REPORT_WEEK_DAYS)
    sets_root = retro_dir() / SETS_FOLDER
    made = 0
    for name in reviewed_sets(registry, project):
        found = registry.sets.get(name)
        if found is None:
            continue
        known = {fix[2][:7] for item in fixes.items_of(sets_root, [name]) for fix in item.fixes() if fix[2]}
        folder, top = sweep_root(found, project)
        if folder is None:
            made += sweep_dates(found, since, sets_root, out)
            continue
        ref = fixes.main_branch(folder) or "HEAD"  # not the checked-out branch: it would add unmerged commits
        code, log = fixes.git(folder, "log", ref, f"--since={since.isoformat()}", "--no-merges",
                              "--format=%x1e%H%x1f%cs%x1f%s", "--name-only", "--", ".")
        for block in (log.split("\x1e") if code == 0 else []):
            head, _, names = block.strip().partition("\n")
            fields = head.split("\x1f")
            if len(fields) != 3:
                continue
            commit, when, subject = fields
            if subject.startswith(SWEEP_SKIP) or commit[:7] in known:
                continue
            rels = []
            for line in names.splitlines():
                rel = os.path.relpath(top / line.strip(), folder).replace("\\", "/") if line.strip() else ".."
                if not rel.startswith("..") and found.rules_for(rel):
                    rels.append(rel)
            key = f"check-{commit[:7]}"
            if not rels or (sets_root / name / "items" / f"{key}.md").is_file():
                continue
            fixes.edit_item(sets_root, name, key, subject, commit, rels, fixes.day(when) or datetime.date.today(),
                            "sweep", {"change": subject, "why": "-"})
            known.add(commit[:7])
            made += 1
            print(f"sweep item: {name}/{key} | {subject}", file=out)
    print(f"sweep: {made} new item(s) since {since.astimezone():%Y-%m-%d %H:%M}", file=out)
    return 0


def link_command(directory=None, flag=False, out=None):
    """`rules-kit link`: link handed items to the main-branch commits whose message names them (`Retro-Item:
    <set>/<key>`), then list the handed items left with no build (`fixes` module doc, "Handed links", "Stale
    handed"); `flag`: mark each listed one so it is listed once. Also records the bugs found after a task was accepted
    (`later_bugs.record`)."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    names = reviewed_sets(registry, project)
    sets_root = retro_dir() / SETS_FOLDER
    since = now_utc() - datetime.timedelta(days=fixes.LINK_DAYS)
    made = 0
    read = set()  # repositories already read: several plugin sets share one
    for name in names:
        found = registry.sets.get(name)
        folder, top = sweep_root(found, project) if found is not None else (None, None)
        if folder is None or subscriptions.fold(subscriptions.canon(top)) in read:
            continue
        read.add(subscriptions.fold(subscriptions.canon(top)))
        for commit, when, subject, named in fixes.trailer_commits(folder, since):
            for set_name, key in named:
                if set_name not in names:
                    continue
                item, error = fixes.find_item(sets_root, key, set_name)
                if error:
                    print(f"no item: {set_name}/{key} ({commit[:8]})", file=out)
                    continue
                if fixes.has_fix(item, commit):
                    continue
                files = fixes.changed_files(folder, commit, registry.sets.get(set_name)) or []
                fixes.edit_item(sets_root, item.set, item.key, item.title, commit, files,
                                fixes.day(when) or datetime.date.today(), "handed", {"change": subject, "why": "-"},
                                item)
                made += 1
                print(f"linked: {item.set}/{item.key} | {commit[:8]} | {subject}", file=out)
    print(f"link: {made} new link(s)", file=out)
    store = fixes.open_store()
    if store is not None:
        with contextlib.closing(store), contextlib.suppress(sqlite3.Error):  # a store with no quality signs yet
            print(f"bugs after acceptance: {len(later_bugs.record(project.root, store))} new", file=out)
    for item, days, note in fixes.stale_handed(sets_root, names):
        print(f"stale handed: {item.set}/{item.key} | {days} | {note}", file=out)
        if flag:
            fixes.flag_stale(item, days)
    return 0


def sweep_dates(subscription, since, sets_root, out):
    """The sweep of a set whose root is in no git repository: one item per listed file changed after `since` (its
    date, no hash); returns how many it made."""
    made = 0
    seen = set()
    for rule in subscription.files:
        for path in Path(subscription.root).glob(rule.pattern):
            rel = subscription.rel(path)
            if not path.is_file() or rel in seen or not rel:
                continue
            seen.add(rel)
            try:
                mtime = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
            except OSError:
                continue
            if mtime <= since:
                continue
            when = mtime.astimezone().date()
            key = f"check-{when.isoformat()}-{re.sub(r'[^A-Za-z0-9]+', '-', rel).strip('-').lower()}"
            if (Path(sets_root) / subscription.name / "items" / f"{key}.md").is_file():
                continue
            fixes.edit_item(sets_root, subscription.name, key, rel, None, [rel], when, "sweep",
                            {"change": f"Змінено {rel}", "why": "-"})
            made += 1
            print(f"sweep item: {subscription.name}/{key} | {rel}", file=out)
    return made


def undo_command(key, set_name=None, by_hand=None, dry_run=False, out=None):
    """`rules-kit revert --owner`: the owner's «поверни» about one rule edit (`owner_undo.py`). Exit 4 on a conflict."""
    sets_root = retro_dir() / SETS_FOLDER
    paths = fixes.item_paths(sets_root, key, set_name)
    item, registry = item_or_error(key, set_name or (paths[0].parent.parent.name if paths else None))
    if not item:
        return 2
    repo = fixes.set_repo(registry.sets.get(item.set), subscriptions.global_dir())
    refusal = None if dry_run or by_hand else fixes.revert_refusal(repo, subscriptions.global_dir())
    if refusal:
        print(refusal, file=sys.stderr)
        return 1
    code, text = owner_undo.undo(item, sets_root, retro_dir(), repo, by_hand, dry_run)
    print(text, file=(out or sys.stdout) if code == 0 else sys.stderr)
    return code


def revert_command(key, set_name=None, out=None, change=None, dry_run=False):
    """`rules-kit revert`: `fixes.revert` in the set's folder; `change`: as `fixed_command` (used for a `needless`
    item, whose removal is a change of the retro); `dry_run`: print the diff the revert would make, change nothing
    (the retro's approver reads it first)."""
    out = out or sys.stdout
    item, registry = item_or_error(key, set_name)
    if not item:
        return 2
    repo = fixes.set_repo(registry.sets.get(item.set), subscriptions.global_dir())
    recorded = item.fixes()
    refusal = None if dry_run or (recorded and recorded[-1][2] is None) else \
        fixes.revert_refusal(repo, subscriptions.global_dir())
    if refusal:  # (a date-only fix has nothing to revert: `fixes.revert` says so)
        print(refusal, file=sys.stderr)
        return 1
    ok, text = fixes.revert(item, retro_dir(), repo, ask=lambda parked, why: ask_owner(registry, parked, why),
                            change=change, dry_run=dry_run)
    print(text, file=out if ok else sys.stderr)
    return 0 if ok else 1


def ask_owner(registry, item, why):
    """Leave the owner a question about `item` (`fixes.revert` parked it): a record `{"item": "<set>/<key>", "why",
    "date"}` in QUESTIONS of the state of every retro project that reviews its set, once per item; `due` shows it as
    `question` until `due --mark question`. A state that stays locked gets none (said on stderr)."""
    key = f"{item.set}/{item.key}"
    for project, folder in retro_projects():
        if item.set not in reviewed_sets(registry, project):
            continue
        with project_lock(folder) as held:
            if not held:
                print(f"question not recorded for {project.name}: its state is locked", file=sys.stderr)
                continue
            state = load_project(folder)
            asked = [entry for entry in state.get(QUESTIONS) or [] if isinstance(entry, dict)]
            if any(entry.get("item") == key for entry in asked):
                continue
            state[QUESTIONS] = asked + [{"item": key, "why": why, "date": today()}]
            save_project(folder, state)
        write_due_file(project, folder, registry)  # a Lead that starts now reads the question at once


def global_command(action, files, message="", out=None):
    """`rules-kit global check|commit|restore --file F ...`: the owner's global folder is a git repository edited in
    place, so a fix there needs a clean start and touches only its own files. `check`: `clean`, or the files with
    uncommitted changes (exit 1: the fix is not made, the closing ГОТОВО says so); `commit`: `git commit -- <files>`
    prints the hash for `fixed --commit`; `restore`: undo the edit of those files only (a rejected fix)."""
    out = out or sys.stdout
    repo = subscriptions.global_dir()
    names = [str(Path(name).resolve().relative_to(Path(repo).resolve())) if Path(name).is_absolute() else name
             for name in files]
    if action == "check":
        dirty = fixes.uncommitted(repo, names)
        if dirty is None:
            print(f"git cannot read {repo}", file=sys.stderr)
            return 1
        if dirty:
            print("uncommitted changes, do not edit: " + ", ".join(dirty), file=sys.stderr)
            return 1
        print("clean", file=out)
        return 0
    if action == "commit":
        commit, error = fixes.commit_files(repo, names, message or "retro-fix")
        if not commit:
            print(error, file=sys.stderr)
            return 1
        print(commit, file=out)
        return 0
    ok, error = fixes.restore_files(repo, names)
    print("restored: " + ", ".join(names) if ok else error, file=out if ok else sys.stderr)
    return 0 if ok else 1


def mark_command(key, status, set_name=None, note="", out=None):
    item, _ = item_or_error(key, set_name)
    if not item:
        return 2
    fixes.mark(item, retro_dir(), status, note)
    print(f"{item.set}/{item.key}: status {status}", file=out or sys.stdout)
    return 0


def request_command(key, set_name=None, sender="", out=None):
    item, _ = item_or_error(key, set_name)
    if not item:
        return 2
    path = fixes.request(item, retro_dir(), sender)
    print(f"revert requested: {item.set}/{item.key} ({path}); the next retro of the set's reviewer carries it out",
          file=out or sys.stdout)
    return 0


def list_command(days=None, out=None):
    out = out or sys.stdout
    lines = fixes.list_lines(retro_dir(create=False), days)
    print("\n".join(lines) if lines else "(nothing)", file=out)
    made = owner_undo.edits(retro_dir(create=False) / SETS_FOLDER, days)
    if made:
        print("\n## Rule edits of sessions\n" + "\n".join(made), file=out)
    return 0


def retro_command(claude, project, memory=None):
    """The command line of the retro session of `project` (module doc, "Start"); through `memory`, the pc-memory slot's argv, if any."""
    name = f"{RETRO_TITLE} {project.name}"
    if memory:
        return [*memory, "session", "--name", name, "--cwd", str(project.root), "--arg=--settings",
                f"--arg={NO_REMOTE_CONTROL}", "--model", "sonnet", "--effort", "medium", "--prompt", "/rules-kit:retro"]
    return [claude, "--bg", "--name", name, "--settings", str(NO_REMOTE_CONTROL),
            "--model", "sonnet", "--effort", "medium", "--permission-mode", "bypassPermissions", "--", "/rules-kit:retro"]


def migrate_items(registry, out):
    """Take over the item and new-finding files of the old per-project folders once, into the set folders: an item goes
    to the set of the files its `fix:` lines name, else of the files its text names, else the project's own set; a
    finding file goes to the project's own set. Copies, never over a file (a file that differs keeps both under
    another name); the old folders stay as they are. A folder with no recorded root waits for a later run. What moved is
    printed, once; `sets/migrated.json` lists the folders done."""
    sets = retro_dir() / SETS_FOLDER
    marker = sets / MIGRATED_FILE
    try:
        done_folders = json.loads(marker.read_text(encoding="utf-8")).get("folders", {})
    except (OSError, ValueError, AttributeError):
        done_folders = {}
    if not isinstance(done_folders, dict):
        done_folders = {}
    changed = False
    for state in sorted(retro_dir().glob("*/state.json")):
        old = state.parent
        root = load_project(old).get("root")
        if old.name == SETS_FOLDER or old.name in done_folders or not isinstance(root, str) or not root:
            continue
        own = set_name_of_root(registry, root)
        moved = []
        for path in sorted((old / "items").glob("*.md")) if (old / "items").is_dir() else []:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            fix_lines = "\n".join(line for line in text.splitlines() if line.startswith("- fix:"))
            named = sets_of_text(fix_lines, registry, text_roots(root)) or sets_of_text(text, registry, text_roots(root))
            target = named[0] if named else own
            moved += copy_file(path, set_dir(target) / "items", f"{path.stem}-{Path(root).name.lower()}{path.suffix}",
                               f"{old.name}/items/{path.name} -> {SETS_FOLDER}/{target}/items/", normalize_item)
        for path in sorted((old / "new").glob("*.md")) if (old / "new").is_dir() else []:
            moved += copy_file(path, set_dir(own) / "new", None, f"{old.name}/new/{path.name} -> {SETS_FOLDER}/{own}/new/")
        done_folders[old.name] = {"set": own, "moved": len(moved)}
        changed = True
        for line in moved:
            print("moved " + line, file=out)
    if changed:
        write_json(marker, {"folders": done_folders})
