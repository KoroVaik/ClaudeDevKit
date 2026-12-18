"""The retro's transcript reading: the counters of a transcript window (`analyse`), the owner's re-asks, the Managers
that ended without a result, and the `lines` command. A stage of `retro.py`: it binds these functions to its own
names (the stage loop there), so the shared helpers and constants come from `retro.py`."""


def parse_time(value):
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def short(text):
    text = " ".join(str(text).split())
    return text if len(text) <= DETAIL_CHARS else text[:DETAIL_CHARS - 3] + "..."


def read_new_lines(path, offset):
    """The complete lines appended after `offset`, and the offset after the last complete line."""
    try:
        with open(path, "rb") as handle:
            handle.seek(offset)
            data = handle.read()
    except OSError:
        return [], offset
    end = data.rfind(b"\n")
    if end < 0:
        return [], offset
    return data[:end + 1].splitlines(), offset + end + 1


def session_label(path, root):
    """(project folder, session key, label) of a transcript path; a subagent's key is its parent session."""
    rel = path.relative_to(root).parts
    project = rel[0] if len(rel) > 1 else ""
    if "subagents" in rel:
        session = rel[rel.index("subagents") - 1]
        kind = "subagent"
        meta = path.with_suffix(".meta.json")
        try:
            kind = "subagent " + str(json.loads(meta.read_text(encoding="utf-8")).get("agentType") or "").strip()
        except (OSError, ValueError):
            pass
        return project, session, kind.strip()
    return project, path.stem, ""


def result_text(block):
    """The text of a tool result block (a string, or a list of text blocks)."""
    content = block.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(part.get("text") or "") for part in content
                         if isinstance(part, dict) and part.get("type") == "text")
    return ""


def app_error(name, block):
    """The text of a failure of the Claude app in a tool result (see `claude app` in the module doc), with its ids
    replaced and cut to DETAIL_CHARS; None for any other result. Matched by the tool's name, never by the text: the same
    words stand in docs, plans and the output of other tools."""
    if name in APP_SEND_TOOLS:
        try:
            data = json.loads(result_text(block))
        except ValueError:
            return None
        if not isinstance(data, dict) or data.get("success") is not False:
            return None
        text = data.get("message") or data.get("display")
    elif name in APP_START_TOOLS and block.get("is_error"):
        text = result_text(block)
    else:
        return None
    text = " ".join(re.sub(r"</?tool_use_error>", "", str(text or "")).split())
    if APP_SKIP.search(text):
        return None
    for pattern, replacement in APP_IDS:
        text = pattern.sub(replacement, text)
    return short(text or "(no text)")


def version_of(value):
    """A Claude Code version string like `2.1.330` as a tuple of numbers, or None."""
    try:
        return tuple(int(part) for part in value.split("."))
    except (AttributeError, ValueError):
        return None


WRITE_SHAPE_CHARS = 24  # the opening of a written file that marks its kind once spaces go and digits fold
WRITE_SKIP_EXT = {".md", ".txt", ".log"}  # reports and notes are a helper's expected product, not rebuilt tooling


HEREDOC_WRITE = r"cat\s*>\s*(\S+)\s*<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\2"  # compiled on use: `re` is bound by retro.py


def write_shapes(name, tool_input):
    """(extension, opening shape) of each whole file a call creates: a Write call's file or a Bash `cat > f <<E`
    heredoc. The shape is the first `WRITE_SHAPE_CHARS` characters with spaces and quotes removed and digits folded
    to 0, so the same scenario written again with other ports, sizes or paths matches (`rebuilt artifact`)."""
    if not isinstance(tool_input, dict):
        return []
    if name == "Write":
        files = [(str(tool_input.get("file_path") or ""), tool_input.get("content"))]
    elif name == "Bash":
        files = [(found.group(1), found.group(3)) for found in re.finditer(HEREDOC_WRITE, str(tool_input.get("command") or ""), re.S)]
    else:
        return []
    shapes = []
    for path, content in files:
        ext = os.path.splitext(path.strip("'\""))[1].lower()
        if not ext or ext in WRITE_SKIP_EXT or not isinstance(content, str):
            continue
        opening = re.sub(r"\d+", "0", re.sub(r"[\s'\"`]", "", content))[:WRITE_SHAPE_CHARS]
        if len(opening) == WRITE_SHAPE_CHARS:
            shapes.append((ext, opening))
    return shapes


def analyse(lines, since=None, first_line=1, at_start=True, hooks=None):
    """Counters of one transcript window: calls, repeats, errors, slow calls, pauses, Bash commands, title,
    app failures (`app`) and the highest Claude Code version of its lines (`version`). Token units are not counted
    here (the spend plugin reads the transcripts for them); lines dated before `since` are not counted. Also the window's
    parts (`parts.split`, the lines numbered from `first_line`), the lines of its errors, of each repeated call's first
    use and of its hook refusals, and its talk hits (`talk.check_entries`; `at_start`: the window starts the file)."""
    calls = {}
    repeats = Counter()
    first_input = {}
    first_line_of = {}  # repeat key -> the line of its first call
    errors = 0
    error_tools = Counter()
    error_lines = []
    refusals = []  # (line, event, reason, command)
    slow = []
    slow_lines = []  # the result line of each slow call
    pauses = []
    pause_lines = []  # the line of the reply after each pause
    bash = set()
    writes = set()  # (extension, opening shape) of each file written whole, for the `rebuilt artifact` check
    app = Counter()  # (tool, failure text) -> times
    app_lines = {}  # the same key -> the line of the first such failure
    times = {}  # line -> its timestamp text
    version = None
    title = ""
    last_result_time = None
    entries = []
    owner = []  # (line, text, fresh) of each owner message, for the `owner correction` check
    results_seen = set()  # tool_use ids whose result was counted: a transcript may hold the same block twice
    for index, raw in enumerate(lines):
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        number = first_line + index
        entries.append((number, entry))
        found_version = version_of(entry.get("version"))
        if found_version and (version is None or found_version > version):
            version = found_version  # the highest, never the last: a resumed session copies lines of older versions
        kind = entry.get("type")
        if kind == "custom-title":
            title = entry.get("customTitle") or title
            continue
        if kind not in ("assistant", "user"):
            continue
        stamp = parse_time(entry.get("timestamp"))
        times[number] = entry.get("timestamp")
        message = entry.get("message") or {}
        content = message.get("content")
        fresh = not (since and stamp and stamp < since)
        if kind == "user" and parts.prompt_kind(entry) == "owner":
            owner.append((number, parts.text_of(content), fresh))
        if not isinstance(content, list):
            content = []
        if kind == "assistant":
            if last_result_time and stamp:
                gap = (stamp - last_result_time).total_seconds() / 60
                if gap >= SLOW_MODEL_MIN:
                    pauses.append(gap)
                    pause_lines.append(number)
            last_result_time = None
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                if block.get("id") and block.get("id") in calls:
                    continue  # the same tool_use written twice: counted once
                name = block.get("name") or "?"
                tool_input = block.get("input") or {}
                key = name + " " + json.dumps(tool_input, sort_keys=True, ensure_ascii=False)
                own = name == "Bash" and isinstance(tool_input, dict) and any(
                    own_command in str(tool_input.get("command")) for own_command in OWN_COMMAND)
                if not (isinstance(tool_input, dict) and tool_input.get("run_in_background")) and not own \
                        and not name.endswith(PLAN_TOOL) and not packets.browser_step(name):
                    repeats[key] += 1  # left out by design: a re-armed watcher, own checks, plan updates, browser test steps
                    first_line_of.setdefault(key, number)
                first_input.setdefault(key, (name, tool_input))
                calls[block.get("id")] = (name, stamp)
                if name == "Bash" and isinstance(tool_input, dict) and tool_input.get("command") and not own:
                    command = " ".join(str(tool_input["command"]).split())
                    if len(command) >= SCRIPT_MIN_CHARS:
                        bash.add(command)
                writes.update(write_shapes(name, tool_input))
        else:
            got_result = False
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_result":
                    continue
                use_id = block.get("tool_use_id")
                if use_id:
                    if use_id in results_seen:
                        continue  # the same tool_result written twice: counted once
                    results_seen.add(use_id)
                got_result = True
                name, called = calls.get(block.get("tool_use_id"), ("?", None))
                if block.get("is_error"):
                    errors += 1
                    error_tools[name] += 1
                    error_lines.append(number)
                    refusal = parts.hook_refusal(result_text(block))
                    if refusal:
                        refusals.append((number,) + refusal)
                text = app_error(name, block) if fresh else None  # a resumed session copies old lines: not again
                if text:
                    app[(name, text)] += 1
                    app_lines.setdefault((name, text), number)
                if called and stamp and name not in WAITING_TOOLS:
                    minutes = (stamp - called).total_seconds() / 60
                    if minutes >= SLOW_CALL_MIN:
                        slow.append((name, minutes))
                        slow_lines.append(number)
            last_result_time = stamp if got_result else None
    return {
        "title": title, "calls": len(calls), "repeats": repeats, "first_input": first_input, "errors": errors,
        "error_tools": error_tools, "slow": slow, "pauses": pauses, "bash": bash, "app": app, "version": version,
        "writes": writes, "first_line_of": first_line_of, "error_lines": error_lines, "refusals": refusals,
        "parts": parts.split(entries, hooks=hooks), "talk": talk.check_entries(entries, at_start),
        "owner": owner, "at_start": at_start,
        "slow_lines": slow_lines, "pause_lines": pause_lines, "app_lines": app_lines, "times": times,
    }


def merge(a, b):
    """The counters of two windows of one label added together."""
    return {
        "title": b["title"] or a["title"], "calls": a["calls"] + b["calls"], "repeats": a["repeats"] + b["repeats"],
        "first_input": {**b["first_input"], **a["first_input"]}, "errors": a["errors"] + b["errors"],
        "error_tools": a["error_tools"] + b["error_tools"], "slow": a["slow"] + b["slow"],
        "pauses": a["pauses"] + b["pauses"], "bash": a["bash"] | b["bash"],
        "writes": a.get("writes", set()) | b.get("writes", set()),
        "app": a["app"] + b["app"], "version": max(filter(None, (a["version"], b["version"])), default=None),
        "first_line_of": {**b["first_line_of"], **a["first_line_of"]}, "error_lines": a["error_lines"] + b["error_lines"],
        "refusals": a["refusals"] + b["refusals"], "parts": a["parts"] + b["parts"], "talk": a["talk"] + b["talk"],
        "owner": a["owner"] + b["owner"], "at_start": a["at_start"],
        "slow_lines": a["slow_lines"] + b["slow_lines"], "pause_lines": a["pause_lines"] + b["pause_lines"],
        "app_lines": {**b["app_lines"], **a["app_lines"]}, "times": {**b["times"], **a["times"]},
    }


def corrections(result, skip_first):
    """The owner messages of a window that are a re-ask (`packets.reask`, the same check as the sign `owner
    correction` of `parts`), `(line, text)` each. `skip_first`: the first owner message of the file is another
    session's brief (an `M:`, `Discuss:` or `Interaction:` session). Messages a resumed session copied (older than the last scan) are
    compared with, never counted."""
    owner = result.get("owner", [])
    first = owner[0][0] if owner and result.get("at_start") else None
    found, before = [], []
    for number, text, fresh in owner:
        if skip_first and number == first:
            continue
        clean = talk.cleaned(text)
        if fresh and packets.reask(clean, before[-packets.REPEAT_LOOKBACK:]) is not None:
            found.append((number, text))
        before.append(clean)
    return found


def correction_detail(found):
    """`x<N>; L<line>: <words>; ...`: the count and the first QUOTES_MAX messages, each cut to QUOTE_CHARS."""
    quotes = []
    for number, text in found[:QUOTES_MAX]:
        words = " ".join(str(text).split()).replace("|", "/")
        quotes.append(f"L{number}: {words if len(words) <= QUOTE_CHARS else words[:QUOTE_CHARS - 3] + '...'}")
    return f"x{len(found)}; " + "; ".join(quotes)


def state_root():
    """dev-kit's state root (env DEV_KIT_STATE_DIR, else `~/.claude/dev-kit`)."""
    return Path(os.environ[STATE_ENV]) if os.environ.get(STATE_ENV) else Path.home() / ".claude" / "dev-kit"


def path_key(path):
    return subscriptions.fold(str(path).replace("\\", "/").rstrip("/"))


def worktree_branches(root):
    """Each worktree git knows of the repository (a deleted but not pruned one too) -> its branch, or None when git
    fails."""
    code, text = fixes.git(root, "worktree", "list", "--porcelain")
    if code != 0:
        return None
    found, path = {}, None
    for line in text.splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):].strip()
        elif line.startswith("branch refs/heads/") and path:
            found[path_key(path)] = line[len("branch refs/heads/"):].strip()
    return found


def merged_branches(root):
    """The branches merged into MAIN_BRANCH, or None when git fails (no such branch)."""
    code, text = fixes.git(root, "branch", "--merged", MAIN_BRANCH, "--format=%(refname:short)")
    return {line.strip() for line in text.splitlines() if line.strip()} if code == 0 else None


def no_result_records(project):
    """`(mark, line)` of each `session without result` of a retro project not recorded before (module doc, Kinds)."""
    try:
        records = json.loads((state_root() / project.folder / SESSIONS_FILE).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    if not isinstance(records, list):
        return []
    managers = [record for record in records if isinstance(record, dict) and isinstance(record.get("id"), str)
                and str(record.get("name") or "").startswith(session_titles.MANAGER_PREFIXES)]
    seen = set(load_project(retro_dir() / project.folder).get(NO_RESULT_SEEN) or [])
    successors = {record.get("predecessor") for record in records if isinstance(record, dict)}

    def label(record):
        return f"{' '.join(str(record.get('name')).split())} ({record['id'][:8]})"

    found = []
    failed = {}  # task -> the first Manager of it that ended without result
    branches = merged = None
    for record in managers:
        task = task_key(record.get("task"))
        if task and task in failed:
            mark = f"repeat:{record['id']}"
            if mark not in seen:
                found.append((mark, f"- {project.name} | {label(record)} | {NO_RESULT_KIND} | task started again "
                                    f"(first: {label(failed[task])}); task: {short(task)}"))
        if record.get("status") != "stopped" or record["id"] in successors:
            continue
        if branches is None:
            branches, merged = worktree_branches(project.root) or {}, merged_branches(project.root)
        branch = branches.get(path_key(record.get("worktree") or ""))
        if not branch or branch == MAIN_BRANCH or merged is None or branch in merged:
            continue  # a gone worktree or branch is unknown: skipped
        if task:
            failed.setdefault(task, record)
        mark = f"stopped:{record['id']}"
        if mark not in seen:
            found.append((mark, f"- {project.name} | {label(record)} | {NO_RESULT_KIND} | stopped, branch {branch} "
                                f"not merged into {MAIN_BRANCH}, no successor; task: {short(record.get('task') or '-')}"))
    return found


def task_key(task):
    """A registry `task` as one line, or '' for a placeholder (TASK_PLACEHOLDERS) or the backlog file: many Managers
    share those, so they mark no repeat."""
    text = " ".join(str(task or "").split())
    if text.lower() in TASK_PLACEHOLDERS or text.replace("\\", "/").rsplit("/", 1)[-1].lower() == "backlog.md":
        return ""
    return text


def record_no_result(project, found):
    """Store the marks of `found` in the project state; False (record nothing now) when its lock stays taken."""
    folder = retro_dir() / project.folder
    with project_lock(folder) as held:
        if not held:
            return False
        data = load_project(folder)
        data[NO_RESULT_SEEN] = sorted(set(data.get(NO_RESULT_SEEN) or []) | {mark for mark, _ in found})
        save_project(folder, data)
    return True


def parse_line_spec(spec):
    """The sorted line numbers of `120-140,201`; ValueError on a bad part."""
    numbers = set()
    for piece in spec.split(","):
        piece = piece.strip()
        if not piece:
            continue
        low, _, high = piece.partition("-")
        first, last = int(low), int(high or low)
        if first < 1 or last < first:
            raise ValueError(piece)
        numbers.update(range(first, last + 1))
    if not numbers:
        raise ValueError(spec)
    return sorted(numbers)


def transcript_by_name(name):
    """The transcript path of a path or a session id (or its start) under the projects folder; None if not one."""
    path = Path(name)
    if path.is_file():
        return path
    root = projects_dir()
    found = sorted(root.glob(f"*/{name}*.jsonl")) if root.is_dir() and name else []
    found += sorted(root.glob(f"*/*/subagents/{name}*.jsonl")) if root.is_dir() and name else []
    return found[0] if len(found) == 1 else None


def lines_command(name, spec, full=False, out=None):
    """Print the chosen lines of a transcript as a packet renders them (module doc, `lines`)."""
    out = out or sys.stdout
    try:
        wanted = parse_line_spec(spec)
    except ValueError:
        print(f"--lines needs numbers and ranges like 120-140,201, not {spec}", file=sys.stderr)
        return 2
    path = transcript_by_name(name)
    if not path:
        print(f"no single transcript found for {name}", file=sys.stderr)
        return 2
    entries = dict(parts.read_file(path))
    print(f"# {path}", file=out)
    for number in wanted:
        entry = entries.get(number)
        if entry is None:
            print(f"L{number} (no entry)", file=out)
            continue
        text = packets.render(number, entry, width=None if full else packets.LINE_CHARS)
        print(text or f"L{number} ({entry.get('type') or 'entry'}, nothing to show)", file=out)
    return 0
