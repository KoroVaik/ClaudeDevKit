"""The retro's check stage: `rules-kit check` and the script's own verdicts on the rule edits other sessions made. A stage of
`retro.py`: it binds these functions and constants to its own names (the stage loop there); how the later sessions and the
returned problems are found: `fixes.py`, "Post-change check" and "Fix impact".

Edits of other sessions (items `edit-*`, `check-*`; docs/features/fix-agent-problems-in-the-retro.md, "Every change is checked by later
sessions"). Silence proves something only when the script knows what to look for, so:
- an edit with a `point:` line (`rules-kit change --problem`: the problem it answers, by its kind and place in the store) is judged by the
  script, each day (`close_checked_edits`) and before each `check`: FIGURE_MIN later sessions of its set, no return of that problem and no
  `not better` figure -> `worked`, its `mark:` line noted BY_SCRIPT, so it is not in the owner's report. One whose problem came
  back, or whose figure is `not better`, is listed by `check` for the reviewer. One with too few sessions waits;
- an edit with no `point:` line cannot be judged so: the `check` of a weekly reading draws EDIT_SAMPLE random ones for the
  reviewer (kept in the project state until `done`, so a second `check` lists the same) and gives the others the
  honest status `closed-unchecked`. One younger than EDIT_AGE_DAYS days waits for the next week.
The retro's own fixes and the builds of its handed findings are always listed."""
import random  # noqa: F401  (`retro.py` holds it too)

EDIT_SAMPLE = 10
EDIT_AGE_DAYS = 3  # an edit younger than this has too few sessions after it
CHECK_SAMPLE = "check_sample"  # project state: `[<set>/<key>]` of the edits drawn in this weekly reading
UNCHECKED = "closed-unchecked"


def session_edits(names):
    """The `fixed` items of the edits other sessions made that no finding of the retro stands behind."""
    return [item for item in fixes.items_of(retro_dir() / SETS_FOLDER, names)
            if item.key.startswith(fixes.OTHERS_PREFIXES) and item.status.lower() == "fixed"]


def edit_judgement(item, registry, mapper, reads, store):
    """What the script knows of an edit with a `point:` line: `worked`, `look` (the problem came back, or the figure is worse) or
    `wait` (too few sessions, not in main yet, no store)."""
    subscription = registry.sets.get(item.set)
    wanted = sessions_of_set(subscription, mapper)
    own = fixes.store_project(subscription.root) if wanted is not None else None
    _, found, moment = fixes.check_detail(item, subscription, projects_dir(), wanted, reads)
    if moment is None or store is None:
        return "wait"
    try:
        if fixes.returned_count(store, item, moment, own):
            return "look"
    except sqlite3.Error:
        return "wait"
    if len(found) < fixes.FIGURE_MIN:
        return "wait"
    lines = fixes.impact_lines(store, item, projects_dir(), moment, found, wanted, reads, own)
    if any("store unreadable" in line for line in lines):
        return "wait"
    return "look" if any("; not better" in line for line in lines) else "worked"


def close_checked_edits(project, registry):
    """Give the script's verdict `worked` to the edits it can judge (module doc); returns how many."""
    edits = [item for item in session_edits(reviewed_sets(registry, project)) if item.points()]
    if not edits:
        return 0
    mapper, reads, store, closed = Mapper(), fixes.Reads(), fixes.open_store(), 0
    for item in edits:
        if edit_judgement(item, registry, mapper, reads, store) == "worked":
            fixes.close(item, "worked", f"{fixes.BY_SCRIPT}: its problem did not come back in {fixes.FIGURE_MIN} later sessions")
            closed += 1
    if store is not None:
        store.close()
    return closed


def drawn_edits(project, names, out):
    """`{"<set>/<key>"}` of the edits with no `point:` line this weekly reading checks; the others old enough are closed
    (module doc). An empty set outside a weekly reading."""
    folder = project_folder(project)
    state = load_project(folder)
    if state.get(MESSAGES_WEEKLY) is not True:
        return set()
    if isinstance(state.get(CHECK_SAMPLE), list):
        return set(state[CHECK_SAMPLE])
    limit = datetime.date.today() - datetime.timedelta(days=EDIT_AGE_DAYS)
    old = [item for item in session_edits(names) if not item.points()
           and all(when and when <= limit for when in item.fix_dates()[-1:])]
    drawn = random.sample(old, min(EDIT_SAMPLE, len(old)))
    chosen = {f"{item.set}/{item.key}" for item in drawn}
    with project_lock(folder) as held:
        if not held:
            print("the project state is locked: no edit drawn or closed; run `check` again", file=out)
            return set()
        state = load_project(folder)
        state[CHECK_SAMPLE] = sorted(chosen)
        save_project(folder, state)
    for item in old:
        if f"{item.set}/{item.key}" not in chosen:
            fixes.close(item, UNCHECKED, f"{fixes.BY_SCRIPT}: no problem recorded with the edit, nothing to look for")
    print(f"edits with no recorded problem: {len(chosen)} drawn for the reviewer, {len(old) - len(chosen)} closed unchecked", file=out)
    return chosen


def check_command(directory=None, out=None):
    """`rules-kit check`: the fixed items a reviewer has to judge (module doc), with their later sessions and figures."""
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
    close_checked_edits(project, registry)
    drawn = drawn_edits(project, names, out)
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, names):
        status = item.status.lower()
        if status not in ("fixed", "worked"):
            continue
        if status == "fixed" and item.key.startswith(fixes.OTHERS_PREFIXES) and f"{item.set}/{item.key}" not in drawn and not (
                item.points() and edit_judgement(item, registry, mapper, reads, store) == "look"):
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
