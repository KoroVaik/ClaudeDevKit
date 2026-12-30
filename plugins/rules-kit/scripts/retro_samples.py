"""The retro's sample stage: the talks between a session and its helpers (the `helpers-<n>.md` batches of `rules-kit
messages`) and a few random automatic actions of each kind (`rules-kit auto-picks`). A stage of `retro.py`: it binds these
functions and constants to its own names (the stage loop there), so the shared helpers come from `retro.py`. Why random
ones: a check only where a sign shows never sees a loss that gave no sign
(docs/features/fix-agent-problems-in-the-retro.md, "Talks with helpers and automatic work are sampled").

Helper talks. A talk is one Agent call of a main transcript whose helper has a transcript (`<session>/subagents/
agent-<id>.meta.json` holds the call's `toolUseId`): its brief, the helper's last text before each send-back and at the end
(its reports), each send-back (a SendMessage to the helper's id or name) and what the session said and did right after the
last report (AFTER_BLOCKS texts and calls). It counts once a report came back (the notice of the ended helper, or the call's
own result) after the last send-back and is new since the cursor of `messages`; until then it is only counted as running.
Picked (`choose_talks`):
- random: HELPER_RANDOM talks of those with no sign, a coder first, then one per helper type in turn; their places are
  kept before the signed ones;
- signed: up to HELPER_SIGNED talks whose helper was sent back, the newest first; the one-line checks (LINE_CHECKS) and the
  helpers of a «Retro:» or «Docs:» session only enter the random part.
A task launched again is no sign: on 2026-12-23 a likeness of the briefs in one session gave 362 pairs, nearly all of
them parts of one job or planned rounds. The «Retro:» and «Docs:» sessions come from every project, only in the project
that reviews their set and once ended (`background_ended`); one still running is read whole by the next run.
A batch holds up to HELPERS_BATCH talks and BATCH_CHARS characters (one longer talk is alone), each `### <title> (<id8>) L<line of the call>`. Its count line in `messages` says how
many talks were read of how many and what the cap left out.

Automatic picks. `rules-kit auto-picks` takes AUTO_PER_KIND random actions of each kind of work no message of the owner
opened (`unattended_actions` in `retro_spend.py`, plus the ended «Retro:» and «Docs:» sessions of the project) and lays
them out in `auto-<n>.md`: what opened the action, what it did, its cost. Printed: per kind `auto | <kind> | <N> actions |
<units> units | ~<share of the weekly limit> | read <n>`, the batch paths, a total. Without the store: one line, exit 0.
Window: `--days`, else as `spend-table`. The answers to both kinds of batch go to `rules-kit message-finds`."""
import re
import textwrap

HELPER_FINDS = ("misread report",)  # with the bad-order kinds of SEND_FINDS: the finds of a helpers batch
AUTO_FINDS = ("needless action", "costly action")  # the finds of an auto batch
HELPER_RANDOM = 20  # talks picked at random per weekly reading
HELPER_SIGNED = 40  # talks with a sign per weekly reading
HELPERS_BATCH = 6  # talks per batch file, fewer when they pass BATCH_CHARS together
BATCH_CHARS = 40000  # a batch file a reader gets whole with one Read call
LINE_CHARS = 1000  # a longer line is wrapped: a Read may cut long lines
LINE_CHECKS = ("dev-kit:question-reader", "dev-kit:overlap-checker")
BRIEF_CHARS = 6000  # a brief cut shorter would look like one that lacks a fact
REPORT_CHARS = 4000  # a report or a send-back
TALK_CHARS = 24000  # all reports and send-backs of one talk: many of them are each cut shorter
AFTER_CHARS = 400  # each text or call after the last report
AFTER_BLOCKS = 8
AUTO_PER_KIND = 4
AUTO_BLOCKS = 16  # the texts and calls shown of an automatic action: the first and the last ones
TASK_ID = re.compile(r"<task-id>\s*([\w-]+)\s*</task-id>")
BACKGROUND_MARGIN_S = 86400  # a «Retro:» or «Docs:» session one run left as still running is found again this far back
LAUNCHED_ASYNC = "Async agent launched"  # the result of a background Agent call: no report yet


def finished(helper_talk):
    """Whether a report came back after the last send-back."""
    return helper_talk["report_line"] is not None and all(line < helper_talk["report_line"]
                                                          for line, _, _ in helper_talk["sends"])


def cut_text(text, limit):
    """A text on one line cut to `limit`, the cut named so that no reader takes it for a gap of the author."""
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else f"{text[:limit]} [cut by the script, {len(text) - limit} more characters]"


def blocks_of(entry, kind):
    """The content blocks of type `kind` of an entry."""
    content = (entry.get("message") or {}).get("content")
    return [block for block in content if isinstance(block, dict) and block.get("type") == kind] \
        if isinstance(content, list) else []


def call_input(block):
    return block.get("input") if isinstance(block.get("input"), dict) else {}


def action_lines(entries, first, last=None):
    """`L<n> said: ...` / `L<n> did: <tool> ...` of the session's texts and calls on lines `first`..`last`."""
    found = []
    for number, entry in entries:
        if number < first or (last is not None and number > last) or entry.get("type") != "assistant":
            continue
        for block in blocks_of(entry, "text"):
            if str(block.get("text") or "").strip():
                found.append(f"L{number} said: {cut_text(block['text'], AFTER_CHARS)}")
        for block in blocks_of(entry, "tool_use"):
            given = call_input(block)
            shown = given.get("command") or given.get("message") or given.get("file_path") or given.get("description") \
                or json.dumps(given, ensure_ascii=False)
            found.append(f"L{number} did: {block.get('name')} {cut_text(shown, AFTER_CHARS)}")
    return found


def helper_files(path):
    """`{Agent call id: (agent id, transcript path)}` of the helpers of a main transcript."""
    found = {}
    folder = Path(path).with_suffix("") / "subagents"
    for meta in folder.glob("agent-*.meta.json") if folder.is_dir() else []:
        with contextlib.suppress(OSError, ValueError, AttributeError):
            call = json.loads(meta.read_text(encoding="utf-8")).get("toolUseId")
            name = meta.name.removesuffix(".meta.json")
            if call:
                found[call] = (name.removeprefix("agent-"), meta.with_name(f"{name}.jsonl"))
    return found


def helper_talks(path, entries, label, background=False):
    """The talks of a main transcript (module doc), in the order of their calls; `report_line` is None while no report
    came back. The helper's own texts are read only by `talk_text`."""
    files = helper_files(path)
    calls, by_name = {}, {}
    for number, entry in entries if files else []:
        kind, stamp = entry.get("type"), entry.get("timestamp")
        notices = []
        if kind == "assistant":
            for block in blocks_of(entry, "tool_use"):
                given = call_input(block)
                if block.get("name") == parts.AGENT_TOOL and block.get("id") in files:
                    agent, file = files[block["id"]]
                    found = {"line": number, "time": stamp, "label": label, "path": path, "file": file,
                             "type": str(given.get("subagent_type") or "").strip() or parts.DEFAULT_AGENT,
                             "what": str(given.get("description") or ""), "brief": str(given.get("prompt") or ""),
                             "sends": [], "report_line": None, "report_time": None, "background": background}
                    calls[block["id"]] = by_name[agent] = found
                    if given.get("name"):
                        by_name[str(given["name"])] = found
                elif block.get("name") == "SendMessage" and isinstance(given.get("message"), str):
                    receiver = by_name.get(str(given.get("to") or "").strip())
                    if receiver:
                        receiver["sends"].append((number, stamp, given["message"]))
        elif kind == "user":
            for block in blocks_of(entry, "tool_result"):
                if block.get("tool_use_id") in calls and not result_text(block).startswith(LAUNCHED_ASYNC):
                    calls[block["tool_use_id"]].update(report_line=number, report_time=stamp)
            notices = TASK_ID.findall(parts.text_of((entry.get("message") or {}).get("content")))
        elif kind == "attachment":  # a notice that came in the middle of a turn
            notices = TASK_ID.findall(json.dumps(entry.get("attachment"), ensure_ascii=False))
        for agent in notices:
            if agent in by_name:
                by_name[agent].update(report_line=number, report_time=stamp)
    return list(calls.values())


def talk_reports(helper_talk):
    """The helper's last text before each send-back and its last text of all, '' where it wrote none."""
    texts = [(entry.get("timestamp") or "", str(block["text"])) for _, entry in parts.read_file(helper_talk["file"])
             if entry.get("type") == "assistant"
             for block in blocks_of(entry, "text") if str(block.get("text") or "").strip()]
    found, start = [], ""
    for end in [stamp or "" for _, stamp, _ in helper_talk["sends"]] + ["9999"]:
        found.append(next((text for stamp, text in reversed(texts) if start <= stamp < end), ""))
        start = end
    return found


def talk_text(helper_talk, entries):
    """The lines of one talk in a batch file."""
    *earlier, final = talk_reports(helper_talk)
    limit = min(REPORT_CHARS, TALK_CHARS // (2 * len(earlier) + 1))
    lines = [f"### {helper_talk['label']} L{helper_talk['line']}",
             f"time: {helper_talk['time'] or '?'} | helper: {helper_talk['type']} | {cut_text(helper_talk['what'], 100)}",
             "brief: " + (cut_text(helper_talk["brief"], BRIEF_CHARS) or "(empty)")]
    for report, (number, _, text) in zip(earlier, helper_talk["sends"]):
        lines += ["report: " + (cut_text(report, limit) or "(none)"),
                  f"L{number} sent back: {cut_text(text, limit)}"]
    after = action_lines(entries, helper_talk["report_line"])[:AFTER_BLOCKS]
    return lines + ["report: " + (cut_text(final, limit) or "(none)"), "after the last report:",
                    *(after or ["(nothing)"]), ""]


def choose_talks(talks, rng=None):
    """`(random ones, signed ones, count of signed left out)` of the finished talks (module doc, "Helper talks")."""
    rng = rng or random.Random()
    signed, kinds = [], defaultdict(list)
    for found in talks:
        if found["sends"] and not found["background"] and found["type"] not in LINE_CHECKS:
            signed.append(found)
        else:
            kinds[found["type"]].append(found)
    signed.sort(key=lambda found: found["time"] or "", reverse=True)
    order = list(kinds)
    rng.shuffle(order)
    order.sort(key=lambda kind: kind.rpartition(":")[2] != "coder")  # a stable sort: a coder first, the rest stay mixed
    for group in kinds.values():
        rng.shuffle(group)
    drawn = []
    while len(drawn) < HELPER_RANDOM and any(kinds.values()):
        drawn += [kinds[kind].pop() for kind in order if kinds[kind]][:HELPER_RANDOM - len(drawn)]
    return drawn, signed[:HELPER_SIGNED], max(0, len(signed) - HELPER_SIGNED)


def batch_text(lines):
    """The lines of an item as a batch file holds them: a long one wrapped, no word lost."""
    return "\n".join(line if len(line) <= LINE_CHARS else textwrap.fill(line, LINE_CHARS, break_long_words=False,
                                                                       break_on_hyphens=False) for line in lines)


def background_transcripts(project, registry, floor):
    """`[(path, entries, title, ended)]` of the «Retro:» and «Docs:» transcripts of every project whose set `project`
    reviews, changed at or after `floor` less BACKGROUND_MARGIN_S (one already read gives nothing new: its cursor)."""
    takes = background_sets_of(registry, project)
    run_start = run_start_of(project)
    found = []
    for mtime, path in fixes.main_transcripts(projects_dir(), floor - BACKGROUND_MARGIN_S) if takes else []:
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if not any(prefix.encode("utf-8") in raw or json.dumps(prefix)[1:-1].encode("ascii") in raw
                   for prefix in SKIP_TITLES):
            continue  # most transcripts are neither: not parsed
        entries, _ = complete_entries(path)
        title = parts.title_of(entries).strip()
        if background_set(title) in takes:
            found.append((path, entries, title, background_ended(mtime, entries, run_start)))
    return found


def write_batches(folder, stem, texts, head):
    """Write the item texts as `<stem>-<n>.md` files of at most HELPERS_BATCH items and BATCH_CHARS characters (one longer
    item is alone), each under `head(n, count)`; returns the paths."""
    groups, size, written = [], 0, []
    for text in texts:
        if not groups or len(groups[-1]) == HELPERS_BATCH or size + len(text) > BATCH_CHARS:
            groups.append([])
            size = 0
        groups[-1].append(text)
        size += len(text)
    for number, group in enumerate(groups, 1):
        path = folder / f"{stem}-{number}.md"
        path.write_text("\n".join([head(number, len(groups)), "", *group]) + "\n", encoding="utf-8")
        written.append(path)
    return written


def write_helper_batches(project, folder, talks, running, rng=None):
    """Write the `helpers-<n>.md` files of a `messages` run; `(paths, count line)`."""
    drawn, signed, left = choose_talks(talks, rng)
    picked = sorted(drawn + signed, key=lambda found: (str(found["path"]), found["line"]))
    entries, texts = {}, []
    for found in picked:
        if found["path"] not in entries:
            entries[found["path"]] = parts.read_file(found["path"])
        texts.append(batch_text(talk_text(found, entries[found["path"]])))
    written = write_batches(folder, "helpers", texts, lambda number, count: (
        f"# Helpers batch {number} of {count}: {project.name}\nEach item is one talk of a session with its helper: the "
        "brief, each report, each send-back, and what the session said and did right after the last report."))
    return written, (f"helper talks: read {len(picked)} of {len(talks)} ({len(signed)} sent back, {len(drawn)} at random); "
                     f"not read: {left} sent back (over the cap), {len(talks) - len(picked) - left} with no sign; "
                     f"still running: {running}; batches: {len(written)}")


def background_actions(conn, project, since):
    """`{(session, first message time, ""): units}` of the project's «Retro:» and «Docs:» sessions at work since `since`,
    each with its whole cost: a retro stamps its review near its own end."""
    rows = conn.execute("SELECT m.session_id, MIN(m.ts), SUM(m.units), s.name FROM message_units m JOIN sessions s"
                        " ON s.session_id = m.session_id WHERE lower(m.project) = ? GROUP BY m.session_id HAVING MAX(m.ts) >= ?",
                        (project.name.lower(), fixes.store_time(since))).fetchall()
    return {(session, first, ""): units or 0 for session, first, units, name in rows
            if str(name or "").startswith(SKIP_TITLES)}


def auto_item(kind, action, units, run_start):
    """The batch lines of one automatic action: the turn that opened at its time, a helper's talk, or a whole «Retro:» or
    «Docs:» session; None when its place is not found or the session still runs (a run never reads itself)."""
    session, start, agent = action
    path = next(projects_dir().glob(f"*/{session}.jsonl"), None)
    if path is None:
        return None
    entries = parts.read_file(path)
    whole = kind == BACKGROUND_CAUSE
    if whole and not background_ended(path.stat().st_mtime, entries, run_start):
        return None
    label = session_ref_label(parts.title_of(entries).strip(), path)
    cost = f"kind: {kind} | cost: {units / 1000:.0f}K units"
    if agent:
        found = next((found for found in helper_talks(path, entries, label)
                      if found["file"].stem == f"agent-{agent}" and finished(found)), None)
        if found is None:
            return None
        ref, *rest = talk_text(found, entries)
        return [ref, cost, *rest]
    opened = [(number, entry) for number, entry in entries if parts.prompt_kind(entry)]
    place = next((k for k, (_, entry) in enumerate(opened)
                  if whole or (entry.get("timestamp") or "")[:19] == start[:19]), None)
    if place is None:
        return None
    first, last = opened[place][0], place
    while not whole and last + 1 < len(opened) and (opened[last + 1][1].get("timestamp") or "")[:19] == start[:19]:
        last += 1  # notices of one second open one turn: the work stands after the last of them
    opener = " | ".join(cut_text(parts.text_of((message.get("message") or {}).get("content")), MESSAGE_CHARS)
                        for _, message in opened[place:last + 1])
    did = action_lines(entries, first, None if whole or last + 1 == len(opened) else opened[last + 1][0])
    if len(did) > AUTO_BLOCKS:
        half = AUTO_BLOCKS // 2
        did = [*did[:half], f"[{len(did) - 2 * half} more left out by the script]", *did[-half:]]
    return [f"### {label} L{first}", cost, f"time: {start}",
            "opened by: " + opener,
            *(did or ["(did nothing)"]), ""]


def auto_picks_command(directory=None, days=None, out=None, rng=None):
    """`rules-kit auto-picks`: a few random automatic actions of each kind for the reader (module doc)."""
    out = out or sys.stdout
    rng = rng or random.Random()
    project = project_for(directory)
    if not project:
        return no_project(directory)
    conn = fixes.open_store()
    if conn is None:
        print("auto-picks: no store of records, nothing picked", file=out)
        return 0
    since = spend_since(project, days)
    try:
        with contextlib.closing(conn):
            kinds = unattended_actions(conn, project, since, session_moves(conn, project, since))
            kinds.pop("owner", None)
            kinds[BACKGROUND_CAUSE] = background_actions(conn, project, since)
    except sqlite3.Error as error:
        print(f"auto-picks: the store of records gave no actions: {error}", file=out)
        return 0
    lines, read, total = [], 0, 0
    limit = limit_units("--since", since.isoformat())
    run_start = run_start_of(project)
    for kind, actions in sorted(kinds.items(), key=lambda row: -sum(row[1].values())):
        order = sorted(actions)
        rng.shuffle(order)
        picked = 0
        for action in order:
            if picked == AUTO_PER_KIND:
                break
            item = auto_item(kind, action, actions[action], run_start)
            if item:
                picked += 1
                lines.append(batch_text(item))
        read, total, units = read + picked, total + len(actions), sum(actions.values())
        if actions:
            print(f"auto | {kind} | {len(actions)} actions | {units:.0f} units | "
                  f"~{units / limit * 100:.2g}% | read {picked}", file=out)
    if lines:
        folder = retro_dir() / MESSAGES_FOLDER / f"{project.folder}-auto-{datetime.datetime.now():%Y%m%d-%H%M%S}"
        folder.mkdir(parents=True, exist_ok=True)
        for path in write_batches(folder, "auto", lines, lambda number, count: (
                f"# Automatic actions batch {number} of {count}: {project.name}\nEach item is one piece of work no message "
                "of the owner opened, picked at random: its kind and cost, what opened it, what the session said and did.")):
            print(path, file=out)
    print(f"auto-picks: read {read} of {total} actions since {since.astimezone().date().isoformat()}", file=out)
    return 0
