"""The retro's talk stage: the scores of the conversations with the owner (`rules-kit talk-scores`), the whole-session
sample of the deep analysis (`rules-kit pick`) and its cost check (`rules-kit deep-cost`). A stage of `retro.py`: it
binds these functions and constants to its own names (the stage loop there), so the shared helpers come from
`retro.py`."""
import re

SCORE_MIN_MESSAGES = 5  # a conversation with fewer owner messages is not scored
SCORE_MAX = 10  # a score of 10 is never picked
TALK_HISTORY = "talk-scores.jsonl"  # in the project's retro folder: one line per scored or counted conversation
TALK_PACKETS = "talks"  # in the packets folder: the whole-conversation packets of `talk-scores`


def limit_units(option, when):
    """The size of the weekly limit in units on a day (`--day`, an ISO date) or its mean from a time to now (`--since`, an ISO
    text), as the spend plugin's `limit` command tells it (the size changes with Claude's usage offers); WEEKLY_LIMIT_UNITS when there is no plugin or no answer."""
    done = slot_plugin.run("paid-api", ["limit", option, when], fixes.SPEND_TIMEOUT_S)
    try:
        return float(done.stdout) if done is not None and done.returncode == 0 and float(done.stdout) > 0 \
            else WEEKLY_LIMIT_UNITS
    except ValueError:
        return WEEKLY_LIMIT_UNITS


def parse_levels(text):
    """`{ref: (level, why)}` of the owner-batch answer lines `<ref> | <level>[ | <why>][ | noted]` (`none` included; a
    ref given twice keeps its last line); every other line is ignored."""
    found = {}
    for raw in text.splitlines():
        fields = [field.strip().strip("`").strip() for field in raw.strip().removeprefix("- ").strip().split(" | ", 2)]
        if len(fields) >= 2 and fields[1].lower() in LEVEL_POINTS and MESSAGE_REF.search(fields[0]):
            why = fields[2] if len(fields) == 3 else ""
            found[fields[0]] = (fields[1].lower(), why.removesuffix("| noted").strip())
    return found


def talk_kind(title):
    """The session kind of a title (TALK_KINDS, the old prefixes too), or `other`."""
    title = session_titles.bare(title)
    return next((kind for prefixes, kind in TALK_KINDS if title.startswith(prefixes)), "other")


def talk_score(levels):
    """The score of one conversation from the levels of its owner messages (docs/features/fix-agent-problems-in-the-retro.md, "The worst
    conversation of each kind is read whole"): None under SCORE_MIN_MESSAGES messages, else 10 minus the points per 10 messages, at least 1, one decimal."""
    if len(levels) < SCORE_MIN_MESSAGES:
        return None
    points = sum(LEVEL_POINTS[level] for level in levels)
    return round(max(1.0, SCORE_MAX - points * 10 / len(levels)), 1)


def score_text(score):
    return "not scored" if score is None else f"{score:g}"


def read_history(path):
    rows = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return rows
    for line in text.splitlines():
        with contextlib.suppress(ValueError):
            row = json.loads(line)
            if isinstance(row, dict):
                rows.append(row)
    return rows


def session_notes(title):
    """The lines of the owner's notes files (both) whose session field is this title, each once."""
    found = []
    for folder in (retro_dir(create=False), rules_dir.old_dir()):
        if folder is None:
            continue
        for line in read_lines(Path(folder) / "notes.md"):
            fields = [field.strip() for field in line.strip().removeprefix("- ").split("|")]
            if line.startswith("- ") and len(fields) >= 5 and fields[2] == title and line.strip() not in found:
                found.append(line.strip())
    return found


EARLIER_FIX_STATUSES = ("fixed", "worked", "second-try")  # the items a talk packet lists under "Earlier fixes"


def earlier_fixes(sets):
    """`<item key> | <set> | <files> | <fix date> | <what>` per item of the sets with a status of EARLIER_FIX_STATUSES,
    from its last `fix:` line (fixes.py); `what` is that line's last field."""
    found = []
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, sets):
        lines = [line for line in item.lines if fixes.FIX_ANY.match(line)]
        if item.status.lower() not in EARLIER_FIX_STATUSES or not lines or not item.fixes():
            continue
        date, _, _, files = item.fixes()[-1]
        fields = [field.strip() for field in lines[-1].split("|")]
        what = fields[-1] if len(fields) >= 3 else ""
        found.append(f"{item.key} | {item.set} | {', '.join(files) or '-'} | {date or '-'} | {what or '-'}")
    return found


def talk_packet(folder, path, label, marks, registry, own):
    """Write the whole-conversation packet of a picked session: every owner message with its level and every agent
    text, the notes lines of the session and the rule lines of its candidate sets; returns its path."""
    entries = parts.read_file(path)
    title = parts.title_of(entries).strip()
    found = parts.split(entries, "session", "", parts.HookIndex())
    lines = [f"# Conversation packet: {label}", "", f"- transcript: {path}",
             f"- kind: {talk_kind(title)}; score: {marks['score']:g} of {marks['count']} owner messages this run"]
    sets = parts.candidates(found[0], registry, own) if found else []
    lines += [f"- candidate sets: {', '.join(sets) or 'none'}", "", "## Conversation", ""]
    for number, entry in entries:
        kind = parts.prompt_kind(entry)
        content = (entry.get("message") or {}).get("content")
        if kind == "owner":
            level = marks["levels"].get(number)
            mark = f" [{find_label(level[0])}: {level[1]}]" if level and level[0] != "none" else ""
            lines.append(f"{label} L{number} owner{mark}: {one_line(parts.text_of(content), MESSAGE_CHARS)}")
        elif entry.get("type") == "assistant" and isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text" and str(block.get("text") or "").strip():
                    lines.append(f"L{number} agent: {one_line(block['text'], MESSAGE_CHARS)}")
    lines += ["", "## Notes of this session", ""] + (session_notes(title) or ["(none)"])
    lines += ["", "## Earlier fixes", ""] + (earlier_fixes(sets) or ["none"])
    whys = [why for level, why in marks["levels"].values() if level != "none"]
    rules = packets.rule_lines(registry, sets, packets.chain_kinds(found[0], []), packets.keywords(whys)) \
        if found and whys else []
    lines += ["", "## Rule lines", ""] + ([] if rules else ["(none matched)"])
    for name, rule_path, rel, picked in rules:
        lines.append(f"### {name} | {rel or rule_path}")
        lines += ["..." if item is None else f"{item[0]}: {item[1]}" for item in picked] + [""]
    folder.mkdir(parents=True, exist_ok=True)
    packet = folder / f"{path.stem[:8]}-{datetime.datetime.now():%Y%m%d-%H%M%S}.md"
    packet.write_text("\n".join(lines) + "\n", encoding="utf-8")
    data = {"session": label, "transcript": str(path), "part": found[0].label() if found else "session",
            "lines": [found[0].start, found[0].end] if found else [1, len(entries)], "candidates": sets,
            "own_signs": {}, "general": []}  # what `packets.load` reads, so `add --packet` takes this packet
    packet.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return packet


def talk_scores_command(directory=None, answers=None, out=None):
    """`rules-kit talk-scores`: score each conversation of the owner-batch answers (none given: of the levels kept since the last
    weekly reading), append the scores to the history,
    write a packet for the lowest score under 10 per kind (module doc, "Talk scores"); prints the lines."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    if answers is None:
        text = kept_levels(project, weekly_at(load_project(project_folder(project))))
    else:
        try:
            text = Path(answers).read_text(encoding="utf-8-sig", errors="replace")
        except (OSError, TypeError):
            print(f"no answers file at {answers}", file=sys.stderr)
            return 2
    sessions = {}  # id8 -> {"label", "levels": {line: (level, why)}}
    for ref, (level, why) in parse_levels(text).items():
        id8, number = MESSAGE_REF.search(ref).groups()
        label = ref[:MESSAGE_REF.search(ref).start()].strip()
        session = sessions.setdefault(id8.lower(), {"label": f"{label} ({id8.lower()})".strip(), "title": label,
                                                      "levels": {}})
        session["levels"][int(number)] = (level, why)
    folder = project_folder(project)
    folder.mkdir(parents=True, exist_ok=True)
    history = folder / TALK_HISTORY
    earlier = [{**row, "kind": talk_kind(row.get("kind"))} for row in read_history(history)]  # a line may hold a kind's old name
    day, run = today(), now_utc().isoformat()
    rows = []
    for id8, session in sessions.items():
        levels = [level for level, _ in session["levels"].values()]
        score = talk_score(levels)
        counts = Counter(levels)
        rows.append({"session": id8, "title": session["title"], "kind": talk_kind(session["title"]), "date": day,
                     "run": run, "score": score, "messages": len(levels),
                     "levels": {level: counts[level] for level in LEVEL_POINTS}})
        print(f"score | {rows[-1]['kind']} | {session['label']} | {score_text(score)} | messages {len(levels)} | "
              + " ".join(f"{level} {counts[level]}" for level in LEVEL_POINTS), file=out)
    with project_lock(folder):  # appended even when the lock stays taken: a line is never lost
        with history.open("a", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    picks = {}
    for row in rows:
        if row["kind"] != "other" and row["score"] is not None and row["score"] < SCORE_MAX and \
                (row["kind"] not in picks or row["score"] < picks[row["kind"]]["score"]):
            picks[row["kind"]] = row
    registry = prepare(roots=[project.root], out=sys.stderr) if picks else None
    own = project_set_name(registry, project) if registry else None
    packet_folder = retro_dir() / PACKETS_FOLDER / TALK_PACKETS
    prune(packet_folder, SEEN_DAYS)
    mapper = Mapper()
    for kind, row in picks.items():
        session = sessions[row["session"]]
        path = find_transcript(row["session"], project, mapper)
        packet = talk_packet(packet_folder, path, session["label"], {"score": row["score"], "count": row["messages"],
                             "levels": session["levels"]}, registry, own) if path else "(no transcript)"
        print(f"pick | {kind} | {session['label']} | score {row['score']:g} | {packet}", file=out)
    for kind in sorted({row["kind"] for row in rows + earlier if row.get("score") is not None}):
        now = [row["score"] for row in rows if row["kind"] == kind and row["score"] is not None]
        old = [row["score"] for row in earlier if row.get("kind") == kind and isinstance(row.get("score"), (int, float))]
        print(f"average | {kind} | this run {average_text(now)} | earlier {average_text(old)}", file=out)
    print(f"talk-scores: {len(rows)} session(s), {sum(row['score'] is not None for row in rows)} scored, "
          f"{len(picks)} pick(s); history: {history}", file=out)
    return 0


def average_text(scores):
    return f"{sum(scores) / len(scores):.1f} ({len(scores)})" if scores else "- (0)"


# Pick: the whole-session sample of the deep analysis (module doc, "Pick")

PICK_KINDS = ("ask", "write", "misread", "work")  # the analysis kinds, in the order a session is given to one
RULE_EDIT_KIND = "rule-edit"
PICK_PER_KIND = 3  # one of them calm: picked at random among the sessions with no sign
PICK_SIGN_OWNER = 10  # a session with this many owner messages, or PICK_SIGN_UNITS units, has a sign: these held 86-91% of the useful finds
PICK_SIGN_UNITS = 3_450_000  # (docs/findings/retro-parts-cost-and-yield.md)
PICK_MIN_OWNER = 3  # a candidate has at least this many owner messages («Retro:»/«Docs:» ones for `work` excepted)
PICK_MIN_REPLIES = 3  # `write` counts a session with at least this many replies to the owner
PICK_CAP = 250000  # the default token cap over all packets of one `pick` run
PICK_EDIT_BEFORE = 10  # the owner messages before a rule edit its packet starts with
CHARS_PER_TOKEN = 4
PICK_PACKETS = "picks"  # in the packets folder
DEEP_KEY = "deep_kind"  # a pick packet's JSON: its kind; `add --packet` ends the finding `| deep: <kind>`
DEEP_EVERY = "deep_every_weeks"  # project state: `pick` runs every N weekly readings (default 1; the old `deep_every` counted runs)
DEEP_RUN = "deep_run"  # project state: `{"review": the last weekly reading seen, "index": run count, "picked": index of the last pick}`
DEEP_RUNS = "deep-runs.jsonl"  # in the project's retro folder: one line per `pick` run that wrote packets
DEEP_COST_RUNS = 5  # `deep-cost` reads the last this many pick runs
DEEP_ITEM = "deep-analysis-cost"  # the standing item of RETRO_SET on the deep analysis' frequency
DEEP_ITEM_TITLE = "Глибокий розбір сесій: як часто"
WEEKLY_LIMIT_UNITS = 690e6  # the seed of the spend plugin's weekly limit (docs/findings/token-weights-and-weekly-limit.md),
# used only when that plugin does not answer (`limit_units`);
# a packet token counts as one unit (a fresh Sonnet input token), so a share here is a floor estimate
MISREAD_SIGNS = re.compile(r"^[\s?.!]*\?[\s?.!]*$|не зрозумів|не так|я ж казав|(?:^|\s)що\?|чому ти|^\s*ні,",
                           re.IGNORECASE)  # an owner message puzzled by or correcting the agent (kind `misread`)
LAUNCH_COMMAND = re.compile(r"dev-kit-sessions\s+start|\bclaude\b[^\n|;&]*\s-p\b")  # a session launched from a shell
RULE_CHANGE_COMMAND = re.compile(r"rules-kit\s+change\b")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}


def session_counts(entries, title, owns_rule):
    """The cheap counts of one main transcript for `pick`: `{"owner", "ask", "write", "misread", "work", "edits"}`.
    `owns_rule(path, cwd)`: whether a file is a rule file of a set. `edits`: the line numbers of the rule edits."""
    owner_items, _ = message_items(entries, title)
    owner_lines = {item["line"] for item in owner_items}
    asks = launches = 0
    replies, current, edits = [], None, []
    for number, entry in entries:
        kind = parts.prompt_kind(entry)
        if kind:
            if current:
                replies.append(current)
            current = [] if number in owner_lines else None
            continue
        content = (entry.get("message") or {}).get("content")
        if entry.get("type") != "assistant" or not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and str(block.get("text") or "").strip() and current is not None:
                current.append(str(block["text"]))
            if block.get("type") != "tool_use":
                continue
            name, tool_input = block.get("name"), block.get("input") or {}
            command = str(tool_input.get("command") or "") if isinstance(tool_input, dict) else ""
            if name in WAITING_TOOLS:
                asks += 1
            elif name == parts.AGENT_TOOL or (name in SHELL_TOOLS and LAUNCH_COMMAND.search(command)):
                launches += 1
            if name in SHELL_TOOLS and RULE_CHANGE_COMMAND.search(command):
                edits.append(number)
            elif name in EDIT_TOOLS and isinstance(tool_input, dict) and \
                    owns_rule(tool_input.get("file_path") or tool_input.get("notebook_path"), entry.get("cwd")):
                edits.append(number)
    if current:
        replies.append(current)
    texts = ["\n".join(reply) for reply in replies]
    asks += sum(1 for reply, text in zip(replies, texts)
                if talk.QUESTION_BLOCK.search(text) or reply[-1].rstrip().endswith("?"))
    words = sum(len(text.split()) for text in texts) / len(texts) if len(texts) >= PICK_MIN_REPLIES else 0
    misread = sum(1 for item in owner_items if MISREAD_SIGNS.search(item["text"].strip()))
    return {"owner": len(owner_items), "owner_lines": sorted(owner_lines), "ask": asks, "write": round(words),
            "misread": misread, "work": launches, "edits": edits}


def edit_ranges(owner_lines, edits):
    """`[(start, end)]` of the rule-edit parts: from the PICK_EDIT_BEFORE-th owner message before an edit through it;
    edits with no owner message between them are one part; an edit with no owner message before it is none."""
    found = []
    for line in sorted(edits):
        before = [number for number in owner_lines if number < line]
        if not before:
            continue
        if found and not any(found[-1][1] < number < line for number in owner_lines):
            found[-1] = (found[-1][0], line)
            continue
        found.append((before[-PICK_EDIT_BEFORE:][0], line))
    return found


def pick_body(entries, start, end, rule_edits):
    """The conversation lines of a pick packet between two transcript lines: owner messages, agent texts and the
    calls a reader judges (questions, launches, rule edits)."""
    body, owner_texts = [], []
    for number, entry in entries:
        if number < start or number > end:
            continue
        content = (entry.get("message") or {}).get("content")
        if parts.prompt_kind(entry) == "owner":
            text = parts.text_of(content)
            owner_texts.append(text)
            body.append(f"L{number} owner: {one_line(text, MESSAGE_CHARS)}")
        elif entry.get("type") == "assistant" and isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and str(block.get("text") or "").strip():
                    body.append(f"L{number} agent: {one_line(block['text'], MESSAGE_CHARS)}")
                elif block.get("type") == "tool_use":
                    name, tool_input = block.get("name"), block.get("input") or {}
                    if not isinstance(tool_input, dict):
                        continue
                    command = str(tool_input.get("command") or "")
                    if name in WAITING_TOOLS:
                        body.append(f"L{number} ask: {one_line(json.dumps(tool_input, ensure_ascii=False), REPLY_CHARS)}")
                    elif name == parts.AGENT_TOOL:
                        body.append(f"L{number} launch: {tool_input.get('subagent_type') or parts.DEFAULT_AGENT}: "
                                    f"{one_line(tool_input.get('description') or tool_input.get('prompt') or '', REPLY_CHARS)}")
                    elif name in SHELL_TOOLS and (LAUNCH_COMMAND.search(command) or RULE_CHANGE_COMMAND.search(command)):
                        body.append(f"L{number} shell: {one_line(command, REPLY_CHARS)}")
                    elif number in rule_edits and name in EDIT_TOOLS:
                        body.append(f"L{number} rule edit: {tool_input.get('file_path') or tool_input.get('notebook_path')}")
    return body, owner_texts


def pick_packet(folder, path, entries, label, kind, count, span, registry, own, room, cap, rule_edits):
    """Write one pick packet (.md and the .json `packets.load` reads) when it fits `room` tokens; a packet longer than
    `cap` alone is cut to its last lines that fit. Returns `(path, tokens)` or None when it is not written."""
    start, end = span
    found = parts.split(entries, "session", "", parts.HookIndex())
    sets = parts.candidates(found[0], registry, own) if found else []
    body, owner_texts = pick_body(entries, start, end, rule_edits)
    rules = packets.rule_lines(registry, sets, packets.chain_kinds(found[0], []), packets.keywords(owner_texts)) \
        if found and owner_texts else []
    head = [f"# Pick packet: {label}", "", f"Kind: {kind}", "", f"- transcript: {path} (lines {start}-{end})",
            f"- count: {count}", f"- candidate sets: {', '.join(sets) or 'none'}", "", "## Conversation", ""]
    tail = ["", "## Rule lines", ""] + ([] if rules else ["(none matched)"])
    for name, rule_path, rel, picked in rules:
        tail.append(f"### {name} | {rel or rule_path}")
        tail += ["..." if item is None else f"{item[0]}: {item[1]}" for item in picked] + [""]

    def size(lines):
        return -(-len("\n".join(head + lines + tail) + "\n") // CHARS_PER_TOKEN)

    if size(body) > room:
        if size(body) <= cap:
            return None
        marker = f"(cut: the first {len(body)} lines left out)"  # the longest marker: the kept lines fit with any
        free = room * CHARS_PER_TOKEN - len("\n".join(head + [marker] + tail) + "\n") - 1
        cut = len(body)
        while cut > 0 and free - len(body[cut - 1]) - 1 >= 0:
            free -= len(body[cut - 1]) + 1
            cut -= 1
        if cut >= len(body):
            return None
        body = [f"(cut: the first {cut} lines left out)"] + body[cut:]
    text = "\n".join(head + body + tail) + "\n"
    folder.mkdir(parents=True, exist_ok=True)
    packet = folder / f"{path.stem[:8]}-{kind}-L{start}-{datetime.datetime.now():%Y%m%d-%H%M%S}.md"
    packet.write_text(text, encoding="utf-8")
    data = {"session": label, "transcript": str(path), "part": found[0].label() if found else "session",
            "lines": [start, end], "candidates": sets, "own_signs": {}, "general": [], DEEP_KEY: kind}
    packet.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return packet, size(body)


def deep_turn(state):
    """Count this weekly reading for the deep analysis (one: `weekly_at` changed since the last `pick`) and say whether
    `pick` is due: `(due, every, runs to the next)`. Changes `state` (the caller saves it)."""
    every = state.get(DEEP_EVERY) if isinstance(state.get(DEEP_EVERY), int) and state.get(DEEP_EVERY) > 0 else 1
    run = state.get(DEEP_RUN) if isinstance(state.get(DEEP_RUN), dict) else {}
    last = weekly_at(state)
    last = last.isoformat() if last else None
    if "review" not in run or run.get("review") != last:
        run = {**run, "review": last, "index": int(run.get("index") or 0) + 1}
    picked = run.get("picked")
    due = picked is None or picked == run["index"] or run["index"] - picked >= every
    if due:
        run["picked"] = run["index"]
    state[DEEP_RUN] = run
    return due, every, 0 if due else every - (run["index"] - picked)


def pick_command(directory=None, cap=PICK_CAP, out_dir=None, out=None):
    """`rules-kit pick`: the whole-session sample of the deep analysis (module doc, "Pick")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    folder.mkdir(parents=True, exist_ok=True)
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        due, every, left = deep_turn(state)
        save_project(folder, state)
    if not due:
        print(f"pick: not this run (every {every} weekly readings, next in {left})", file=out)
        return 0
    since = weekly_at(state) or message_since(state)
    mapper = Mapper()
    registry = prepare(mapper, roots=[project.root], out=sys.stderr)
    takes = background_sets_of(registry, project)
    run_start = run_start_of(project) if takes else None
    owners = {}

    def owns_rule(name, cwd):
        if not name:
            return False
        path = Path(name) if Path(name).is_absolute() or not cwd else Path(cwd) / name
        if str(path) not in owners:
            owners[str(path)] = file_owner(registry, str(path))[0] is not None
        return owners[str(path)]

    candidates, seen = [], set()
    paths = [(None, path) for path in project_transcripts(project, mapper, since.timestamp() - MTIME_MARGIN_S)]
    own = {str(path) for _, path in paths}  # the rest are other projects' transcripts, wanted only for their retros
    if takes:
        paths += fixes.main_transcripts(projects_dir(), since.timestamp() - MTIME_MARGIN_S)
    for mtime, path in paths:
        if str(path) in seen:
            continue
        seen.add(str(path))
        entries, _ = complete_entries(path)
        title = parts.title_of(entries).strip()
        target = background_set(title)
        if not target and str(path) not in own:
            continue
        if target and (target not in takes or not background_ended(mtime or path.stat().st_mtime, entries, run_start)):
            continue
        counts = session_counts(entries, title, owns_rule)
        if not target and counts["owner"] < PICK_MIN_OWNER:
            continue
        begin = fixes.started(entries)
        candidates.append({"path": path, "entries": entries, "label": session_ref_label(title, path), "own": target
                           or project_set_name(registry, project), "background": bool(target), "counts": counts,
                           "start": begin.timestamp() if begin else 0})
    packet_folder = Path(out_dir) if out_dir else retro_dir() / PACKETS_FOLDER / PICK_PACKETS
    if not out_dir:
        prune(packet_folder, SEEN_DAYS)
    total, per_kind, files = 0, Counter(), []

    def emit(row, kind, count, span):
        nonlocal total
        made = pick_packet(packet_folder, row["path"], row["entries"], row["label"], kind, count, span, registry,
                           row["own"], cap - total, cap, set(row["counts"]["edits"]))
        if not made:
            print(f"pick | {kind} | {row['label']} | {count} | (over the cap, not written)", file=out)
            return False
        total += made[1]
        per_kind[kind] += 1
        files.append(str(made[0]))
        print(f"pick | {kind} | {row['label']} | {count} | {made[0]}", file=out)
        return True

    for row in candidates:
        if row["background"]:
            continue
        for span in edit_ranges(row["counts"]["owner_lines"], row["counts"]["edits"]):
            emit(row, RULE_EDIT_KIND, sum(1 for line in row["counts"]["edits"] if span[0] <= line <= span[1]), span)
    taken = set()
    units = session_units([row["path"].stem for row in candidates])
    signed = {str(row["path"]) for row in candidates if row["background"] or row["counts"]["owner"] >= PICK_SIGN_OWNER
              or units.get(row["path"].stem, 0) >= PICK_SIGN_UNITS}
    for kind in PICK_KINDS:
        free = [row for row in candidates if str(row["path"]) not in taken and (not row["background"] or kind == "work")]
        rows = [row for row in free if str(row["path"]) in signed and row["counts"][kind] > 0]
        rows.sort(key=lambda row: (-row["counts"][kind], -row["start"]))
        calm = [row for row in free if str(row["path"]) not in signed]
        random.shuffle(calm)
        written = 0
        for row in calm + rows:  # a row whose packet the cap kept out is not taken: the next one may still fit
            if written >= PICK_PER_KIND:
                break
            if str(row["path"]) not in signed and written:
                continue  # one calm session a kind
            last = max((number for number, _ in row["entries"]), default=1)
            if emit(row, kind, row["counts"][kind], (1, last)):
                taken.add(str(row["path"]))
                written += 1
    print(f"pick total | {total} of {cap}", file=out)
    with (folder / DEEP_RUNS).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"date": today(), "run": now_utc().isoformat(), "packets": dict(per_kind),
                                 "tokens": total, "files": files}, ensure_ascii=False) + "\n")
    return 0


def session_units(ids):
    """`{session id: units}` of the sessions, helpers included, from the store of records; {} with no store."""
    conn = fixes.open_store()
    if conn is None or not ids:
        return {}
    try:
        with contextlib.closing(conn):
            found = {}
            for group in chunks(ids, 500):
                found.update(conn.execute("SELECT session_id, SUM(units) FROM spend_rollup WHERE session_id IN "
                                          f"({','.join('?' * len(group))}) GROUP BY session_id", group).fetchall())
            return {session: units or 0 for session, units in found.items()}
    except sqlite3.Error:
        return {}


def places_of(text):
    """`{(id8, line)}`: every line of the session a finding or a `seen:` line names after the session's `(id8)`."""
    id8 = fixes.ID8.search(text)
    if not id8:
        return set()
    rest = text[id8.end():]
    lines = fixes.LINE_REF.findall(rest) + [start for start, _ in fixes.LINES.findall(rest)]
    return {(id8.group(1), int(line)) for line in lines}


def deep_places(names):
    """The places of the kept findings that came from a `pick` packet. The retro writes an item's `seen:` line by hand and
    often drops the `| deep: <kind>` end, so an item is tied to its finding by the session and any shared line."""
    places = set()
    for name in names:
        for part in ("new", "seen"):
            for path in (set_dir(name) / part).glob("*.md"):
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                places.update(*(places_of(line) for line in lines if "| deep: " in line))
    return places


def deep_cost_command(directory=None, every=None, why="", saves=None, out=None, texts=None):
    """`rules-kit deep-cost`: the cost check of the deep analysis, or with `every` its new frequency and a change line
    (`texts`: its `fixes.TEXTS`) on the standing item DEEP_ITEM of RETRO_SET (module doc, "Pick")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    if every is not None:
        if every < 1 or not plain(why):
            print("--every needs a number of 1 or more and --why", file=sys.stderr)
            return 2
        with project_lock(folder) as held:
            if not held:
                return state_busy()
            state = load_project(folder)
            state[DEEP_EVERY] = every
            save_project(folder, state)
        path = retro_dir() / SETS_FOLDER / RETRO_SET / "items" / f"{DEEP_ITEM}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_text(f"# {DEEP_ITEM_TITLE}\n- status: worked\n", encoding="utf-8")
        item = fixes.Item(path, RETRO_SET)
        item.add(fixes.change_line(datetime.date.today(), "retro", f"Глибокий розбір сесій тепер раз на {every} тижневих читань",
                                   why, "", saves, False, texts))
        item.write()
        print(f"deep_every: {every}; change line on {RETRO_SET}/{DEEP_ITEM}", file=out)
        return 0
    runs = read_history(folder / DEEP_RUNS)[-DEEP_COST_RUNS:]
    tokens = 0
    for row in runs:
        tokens += int(row.get("tokens") or 0)
        kinds = ", ".join(f"{kind} {count}" for kind, count in sorted((row.get("packets") or {}).items())) or "none"
        print(f"deep run | {row.get('date')} | tokens {row.get('tokens')} | packets: {kinds}", file=out)
    registry = prepare(roots=[project.root], out=sys.stderr)
    found = landed = rejected = 0
    names = reviewed_sets(registry, project)
    places = deep_places(names)
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, names):
        seen = [line for line in item.lines if line.startswith("- seen:")]
        if not any("| deep: " in line or places_of(line) & places for line in seen):
            continue
        found += 1
        landed += item.status.lower() in ("fixed", "worked")
        rejected += item.status.lower() == "rejected"
    days = {str(row.get("date") or today()) for row in runs}
    sizes = {day: limit_units("--day", day) for day in days}  # each run at the size of its day
    share = sum(int(row.get("tokens") or 0) * 100 / sizes[str(row.get("date") or today())] for row in runs)
    print(f"deep findings | {found} | landed {landed} | rejected {rejected}", file=out)
    shown = ", ".join(sorted({f"{size / 1e6:.0f}M" for size in sizes.values()})) or "-"
    print(f"limit | {shown} units; a packet token counts as one unit", file=out)
    state = load_project(folder)
    current = state.get(DEEP_EVERY) if isinstance(state.get(DEEP_EVERY), int) and state.get(DEEP_EVERY) > 0 else 1
    print(f"deep-cost: ~{share:.2g}% of the weekly limit over {len(runs)} runs, {found} findings, {landed} landed; "
          f"every {current} weekly readings", file=out)
    return 0
