"""The retro's messages stage: the sends between sessions and the `mail send` letters, the batches of `rules-kit
messages` and the finds of `rules-kit message-finds`. A stage of `retro.py`: it binds these functions to its own names
(the stage loop there), so the shared helpers and constants come from `retro.py`."""

SEND_FINDS = ("bare ack", "repeat", "same question again", "answer in files", "relay seen", "mechanical ping",
              "question without answer", "wrong wait", "unclear order", "missing fact", "reversed order")
MESSAGES_FOLDER = "messages"  # in the retro folder: the batch folders of `rules-kit messages`
MESSAGE_PACKETS = "messages"  # in the packets folder: the packets of `message-finds` (never over a `parts` packet)
OWNER_BATCH = 12  # owner messages per batch file: a reader missed half the corrections at 40 (test 2026-12-04, docs/tech/project-lead.md)
SENDS_BATCH = 20  # sends per batch file: shorter items, so more of them
REPLY_CHARS = 600  # the session's reply before an owner message is cut to this
MESSAGE_CHARS = 1500  # an owner message or a sent message is cut to this


def named_send(block):
    """`(to, text)` of a SendMessage call to a named session (its `to` no subagent's hex id and no `uds:` pipe) whose
    message is a text (a protocol object is left out); None for any other block."""
    if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("name") != "SendMessage":
        return None
    tool_input = block.get("input")
    if not isinstance(tool_input, dict):
        return None
    to, text = tool_input.get("to"), tool_input.get("message")
    if not isinstance(to, str) or not isinstance(text, str) or not to.strip():
        return None
    to = to.strip()
    return None if NAMED_HEX.match(to) or to.startswith("uds:") else (to, text)


def mail_call(block):
    """Whether a block is a Bash or PowerShell call of `dev-kit-sessions mail send` (a letter if its result echoes)."""
    if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("name") not in MAIL_SHELLS:
        return False
    command = (block.get("input") or {}).get("command") if isinstance(block.get("input"), dict) else None
    return isinstance(command, str) and MAIL_COMMAND in command


def shell_segments(command):
    """`(segments, heredocs)` of a shell command: its simple commands as token lists, and `(line, body)` of each heredoc
    (cut from the segments); no segments when it cannot be split (an unclosed quote: a PowerShell here-string)."""
    heredocs = []

    def cut(match):
        heredocs.append((match.group(1) + match.group(4), match.group(5)))
        return match.group(1) + match.group(4)

    flat = HEREDOC.sub(cut, command)
    try:
        lexer = shlex.shlex(flat, posix=True, punctuation_chars=";&|\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return [], heredocs
    segments = [[]]
    for token in tokens:
        if token and set(token) <= set(";&|\n"):
            segments.append([])
        else:
            segments[-1].append(token)
    return [segment for segment in segments if segment], heredocs


def printed_text(segment):
    """`(file, text)` a `printf` or `echo` command writes with `> file`; None for any other command or a text with a
    command substitution. Of `printf` only `%s`, `%%` and the escapes of a newline and a tab are read."""
    if segment[0] not in ("printf", "echo"):
        return None
    k = next((i for i, token in enumerate(segment) if re.match(r">(?!>)", token)), None)
    if k is None:
        return None
    target = segment[k][1:] or "".join(segment[k + 1:k + 2])
    words = segment[1:k]
    if not target or not words or any("$(" in word or "`" in word for word in words):
        return None
    if segment[0] == "echo":
        return target, " ".join(words[1:] if words[0] in ("-e", "-n") else words)
    shape, values = words[0].replace("\\n", "\n").replace("\\t", "\t"), words[1:]
    size = shape.count("%s")
    rows = [values[i:i + size] for i in range(0, len(values), size)] if size and values else [[]]
    text = "".join(re.sub("%s", lambda _, left=iter(row): next(left, ""), shape) for row in rows)
    return target, text.replace("%%", "%")


def file_key(path):
    """The name a written letter file is found by: its last path part (one call names it `$DIR/x`, another by its full
    path); None when that part is a variable."""
    name = re.split(r"[\\/]", str(path).strip("'\""))[-1]
    return name if name and "$" not in name else None


def written_files(block):
    """`{file_key: text}` of the files a Write call, or a shell command's heredoc, `printf` or `echo`, writes."""
    tool_input = block.get("input") if isinstance(block, dict) and block.get("type") == "tool_use" else None
    if not isinstance(tool_input, dict):
        return {}
    pairs = []
    if block.get("name") == "Write":
        pairs.append((tool_input.get("file_path"), tool_input.get("content")))
    elif block.get("name") in MAIL_SHELLS and ">" in str(tool_input.get("command")):
        segments, heredocs = shell_segments(str(tool_input["command"]))
        pairs += filter(None, map(printed_text, segments))
        for head, body in heredocs:
            target = re.search(r"(?<!>)>\s*(\"[^\"]+\"|'[^']+'|[^\s;&|>]+)", head)
            if target:
                pairs.append((target.group(1), body))
    return {file_key(path): text for path, text in pairs if path and file_key(path) and isinstance(text, str)}


def command_letter(command, files=None):
    """`(text, last)` of a shell command holding `mail send`: the letter text its arguments give (`--text <text>`, a
    heredoc fed to `--text -`, or the `--text-file` file as this command or an earlier call wrote it, `files` as
    `written_files` gives; None when none shows it) and whether the `mail send` part is the command's last (no other
    command after it or piped from it)."""
    segments, heredocs = shell_segments(command)
    if not segments:  # not split: the output is all there is
        return None, True
    index = next((i for i, segment in enumerate(segments)
                  if any(segment[k:k + 2] == ["mail", "send"] for k in range(len(segment)))), None)
    if index is None:
        return None, True
    segment, last = segments[index], index == len(segments) - 1
    for k, token in enumerate(segment):
        option, _, value = token.partition("=")
        if option not in ("--text", "--text-file"):
            continue
        if not value and k + 1 < len(segment):
            value = segment[k + 1]
        shell = "$(" in value or "`" in value or value.lstrip().startswith("$")
        if option == "--text" and value != "-" and not shell:
            return value.strip(), last
        if option == "--text" and shell and "<<" not in value:
            return None, last  # a variable or command substitution: the text is not in the command
        if option == "--text" or not value:
            target = re.compile(MAIL_COMMAND)
        else:
            target = re.compile(r">\s*['\"]?" + re.escape(value) + r"['\"]?(\s|$)")
        body = next((text for head, text in heredocs if target.search(head)), None)
        if body is None and option == "--text-file" and value:
            written = dict(filter(None, map(printed_text, segments[:index])))  # the same spelling, a variable included
            body = written.get(value, (files or {}).get(file_key(value)))
        return (body.strip() if body is not None else None), last
    return None, last


def mail_letter(block, given=None):
    """`{"to", "text", "wait"}` of a tool result whose text starts with the echo line of a sent letter (`wait` the
    stated minutes or '-'); None for any other block, a failed send (no echo line) included. The text is what the
    call gives (`given`, its `command_letter`), else the echoed lines after the echo line when the `mail send` part is
    the command's last, else the echo's kind word and LETTER_UNSEEN (a cut or chained output holds no or other text)."""
    if not isinstance(block, dict) or block.get("type") != "tool_result" or block.get("is_error"):
        return None
    head, _, rest = result_text(block).lstrip().partition("\n")
    if not head.startswith(MAIL_ECHO):
        return None
    fields = dict(part.strip().partition("=")[::2] for part in head.split("|")[1:])
    to = fields.get("to", "").strip()
    if not to:
        return None
    text, last = given or (None, True)
    if not text:
        text = (rest.strip() if last else "") or f"{fields.get('kind', '').strip()} - {LETTER_UNSEEN}"
    return {"to": to, "text": text, "wait": fields.get("wait", "").strip() or "-"}


def mail_commands(entries):
    """`{tool_use id: command_letter}` of the `mail send` calls of a transcript's entries."""
    found, files = {}, {}
    for _, entry in entries:
        content = (entry.get("message") or {}).get("content")
        for block in content if entry.get("type") == "assistant" and isinstance(content, list) else []:
            if mail_call(block) and block.get("id"):
                found[block["id"]] = command_letter(block["input"]["command"], files)
            files.update(written_files(block))
    return found


def mail_results(entry, calls):
    """The tool result blocks of a user entry that answer one of the `mail send` calls `calls` (tool_use ids) with a
    sent letter's echo line."""
    content = (entry.get("message") or {}).get("content")
    return [block for block in content if isinstance(block, dict) and block.get("tool_use_id") in calls
            and mail_letter(block)] if isinstance(content, list) else []


def one_line(text, limit):
    """A text on one line, cut to `limit` characters."""
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def kind_word(text):
    """The kind word a message starts with (`ПИТАННЯ`, `ВЛАСНИК ВІДПОВІВ`), or `(no kind word)`."""
    found = KIND_WORD.match(str(text or ""))
    return found.group(1) if found else "(no kind word)"


def complete_entries(path):
    """`(entries, line count)` of the complete lines of a transcript (a line still being written waits)."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return [], 0
    end = data.rfind(b"\n")
    if end < 0:
        return [], 0
    lines = data[:end + 1].splitlines()
    return parts.read_entries(lines), len(lines)


def send_failed(block):
    """Whether a SendMessage result failed: marked as an error, or its JSON text has `"success": false`."""
    if block.get("is_error"):
        return True
    try:
        data = json.loads(result_text(block))
    except ValueError:
        return False
    return isinstance(data, dict) and data.get("success") is False


def message_items(entries, title):
    """`(owner, sends)` of one main transcript: each owner message `{"line", "time", "text", "before"}` (`before`: the
    session's last text since his previous message, '' for none) and each named send `{"line", "time", "to", "text",
    "failed", "wait"}` (`wait`: a `mail send` letter's stated wait, None for a SendMessage). The first owner message of an `M:`, `Discuss:` or `Interaction:` session is another session's brief: left out."""
    owner, sends = [], []
    reply = ""
    brief = title.strip().startswith(talk.STARTED_BY_SESSION)
    first = True
    pending = {}  # tool_use id -> its send, for the result
    mail = {}  # tool_use id -> `command_letter` of the `mail send` calls whose result is not read yet
    files = {}  # the files written so far (`written_files`)
    for number, entry in entries:
        kind = entry.get("type")
        content = (entry.get("message") or {}).get("content")
        if kind == "assistant" and isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and str(block.get("text") or "").strip():
                    reply = str(block["text"])
                found = named_send(block)
                if found and not (block.get("id") and block.get("id") in pending):  # a block written twice counts once
                    item = {"line": number, "time": entry.get("timestamp"), "to": found[0], "text": found[1],
                            "failed": False, "wait": None}
                    sends.append(item)
                    pending[block.get("id") or f"line{number}"] = item
                elif mail_call(block) and block.get("id"):
                    mail[block["id"]] = command_letter(block["input"]["command"], files)
                files.update(written_files(block))
        elif kind == "user":
            for block in mail_results(entry, mail):  # a letter's line is its result's: the echo names the receiver
                letter = mail_letter(block, mail.pop(block.get("tool_use_id"), None))
                sends.append({"line": number, "time": entry.get("timestamp"), "to": letter["to"],
                              "text": letter["text"], "failed": False, "wait": letter["wait"]})
            if parts.prompt_kind(entry) == "owner":
                if not (brief and first):
                    owner.append({"line": number, "time": entry.get("timestamp"), "text": parts.text_of(content),
                                  "before": reply})
                first = False
                reply = ""
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_result" and \
                            block.get("tool_use_id") in pending and send_failed(block):
                        pending[block["tool_use_id"]]["failed"] = True
    return owner, sends


def project_transcripts(project, mapper, floor=None):
    """The main transcripts (no subagent files) of a retro project changed at or after `floor` (a POSIX time)."""
    root = projects_dir()
    found = []
    for path in sorted(root.glob("*/*.jsonl")) if root.is_dir() else []:
        try:
            if floor is not None and path.stat().st_mtime < floor:
                continue
        except OSError:
            continue
        owner = mapper.project_of_transcript(path)
        if owner and owner.folder == project.folder:
            found.append(path)
    return found


def message_since(state):
    """Where `messages` starts in a transcript it has no cursor for: the time of the last reviewed `messages`, else the
    last review, else DUE_DAYS days back."""
    return (parse_time(state.get(MESSAGES_AT) or "") or parse_time(state.get("last_review") or "")
            or now_utc() - datetime.timedelta(days=DUE_DAYS))


def session_ref_label(title, path):
    """`<title> (<id8>)` of a main transcript, `(<id8>)` with no title; `|` made `/` so a reader's line splits."""
    clean = " ".join(str(title or "").split()).replace("|", "/")
    return f"{clean} ({Path(path).stem[:8]})" if clean else f"({Path(path).stem[:8]})"


def note_lines(project, days):
    """The lines of the owner's notes files (`notes.md` of the retro folder, then the old one) of the project dated on
    one of `days` (YYYY-MM-DD), each once."""
    found = []
    for folder in (retro_dir(create=False), rules_dir.old_dir()):
        if folder is None:
            continue
        try:
            text = (Path(folder) / "notes.md").read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for line in text.splitlines():
            fields = [field.strip() for field in line.strip().removeprefix("- ").split("|")]
            if line.startswith("- ") and len(fields) >= 5 and fields[0] in days and \
                    fields[1].lower() == project.name.lower() and line.strip() not in found:
                found.append(line.strip())
    return found


def local_day(stamp):
    found = parse_time(stamp or "")
    return found.astimezone().date().isoformat() if found else None


def chunks(items, size):
    return [items[start:start + size] for start in range(0, len(items), size)] if items else []


def pair_key(label, to):
    """The two session titles of a send with no id or ref, sorted: the same key for both directions of a pair."""
    return tuple(sorted(re.sub(r"\s*[(\[][0-9a-f]{4,}[)\]]$", "", " ".join(name.split()).replace("|", "/"))
                        for name in (label, to)))


def pair_chunks(rows, size):
    """The sends `[(session label, item)]` in batches of at most `size`: the pairs in the time order of their first send,
    both directions of a pair together in time order; a pair is split only when it alone is over `size`."""
    pairs = defaultdict(list)
    for label, item in sorted(rows, key=lambda row: (row[1]["time"] or "", row[0], row[1]["line"])):
        pairs[pair_key(label, item["to"])].append((label, item))
    found = []
    for pair in pairs.values():
        for piece in chunks(pair, size):
            if found and len(found[-1]) + len(piece) <= size:
                found[-1].extend(piece)
            else:
                found.append(list(piece))
    return found


def owner_batch(project, number, total, chunk):
    """The text of one owner batch file: `chunk` is `[(session label, item)]` in order (module doc, "Messages")."""
    days = sorted({day for _, item in chunk for day in [local_day(item["time"])] if day})
    span = f"{days[0]} - {days[-1]}" if days else "no dates"
    lines = [f"# Owner messages, batch {number} of {total}: {project.name}, {span}",
             "Each item: its ref, the session's last reply before it (cut), the owner's message; per session in time order.",
             "The last section holds the process-mistake notes of these days: a find already noted there is not returned.",
             ""]
    heading = None
    for label, item in chunk:
        if label != heading:
            lines += [f"## Session {label}", ""]
            heading = label
        lines += [f"### {label} L{item['line']}", f"time: {item['time'] or '?'}",
                  "reply before: " + (one_line(item["before"], REPLY_CHARS) or "(none)"),
                  "owner: " + (one_line(item["text"], MESSAGE_CHARS) or "(empty)"), ""]
    notes = note_lines(project, set(days))
    lines += ["## Notes of these days", ""] + (notes or ["(none)"])
    return "\n".join(lines) + "\n"


def sends_batch(project, number, total, chunk):
    """The text of one sends batch file: `chunk` is `[(session label, item)]`, a pair's sends together (`pair_chunks`)."""
    days = sorted({day for _, item in chunk for day in [local_day(item["time"])] if day})
    span = f"{days[0]} - {days[-1]}" if days else "no dates"
    lines = [f"# Messages between sessions, batch {number} of {total}: {project.name}, {span}",
             "Each item: its ref, its time, the message text (a failed send and a letter's stated wait are marked); "
             "both directions of a pair together.",
             "Pairs and their items in time order; counts per kind word and pair: counts.md beside this file.",
             ""]
    heading = None
    for label, item in chunk:
        if (label, item["to"]) != heading:
            lines += [f"## From {label} to {item['to']}", ""]
            heading = (label, item["to"])
        lines += [f"### {label} L{item['line']}", f"time: {item['time'] or '?'}" + (" | FAILED SEND" if item["failed"] else "")
                  + (f" | stated wait: {item['wait']} min" if item.get("wait") not in (None, "-") else ""),
                  "message: " + (one_line(item["text"], MESSAGE_CHARS) or "(empty)"), ""]
    return "\n".join(lines) + "\n"


def counts_text(project, owner_by_session, sends):
    """`counts.md`: owner messages per session, sends per kind word and per sender-receiver pair."""
    kinds = Counter(kind_word(item["text"]) for _, item in sends)
    pairs = Counter((label, item["to"]) for label, item in sends)
    lines = [f"# Message counts: {project.name}", "",
             f"Owner messages: {sum(owner_by_session.values())}; sends to named sessions: {len(sends)} "
             f"({sum(item['failed'] for _, item in sends)} failed).", "", "## Owner messages per session", "",
             "| Session | Messages |", "|---|---|"]
    lines += [f"| {label} | {count} |" for label, count in owner_by_session.most_common()] or ["| (none) | 0 |"]
    lines += ["", "## Sends per kind word", "", "| Kind word | Sends |", "|---|---|"]
    lines += [f"| {kind} | {count} |" for kind, count in kinds.most_common()] or ["| (none) | 0 |"]
    lines += ["", "## Sends per pair", "", "| From | To | Sends |", "|---|---|---|"]
    lines += [f"| {label} | {to} | {count} |" for (label, to), count in pairs.most_common()] or ["| (none) | - | 0 |"]
    return "\n".join(lines) + "\n"


def messages_command(directory=None, batch=None, out=None):
    """`rules-kit messages`: write the batch files of the owner messages and the named sends added since the cursor
    (module doc, "Messages"), print their paths and a count line, keep the new cursor as `messages_pending`."""
    out = out or sys.stdout
    if batch is not None and batch <= 0:
        print("--batch needs a number above 0", file=sys.stderr)
        return 2
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    state = load_project(folder)
    if older(state, OWNER_READ_AT, OWNER_LATE_HOURS):  # the daily read did not run or did not end: this run reads them
        claim_owner(project, folder)
        state = load_project(folder)
    weekly = weekly_due(state)
    letters = (state.get(MESSAGES_CURSOR) or {}, message_since(state))
    helpers = (state.get(HELPERS_CURSOR, state.get(MESSAGES_CURSOR)) or {}, weekly_at(state) or message_since(state))
    since = min(letters[1], helpers[1]) if weekly else letters[1]
    started = now_utc()
    pending = {}
    owner_rows = unread_rows(state)  # what the daily read left
    owner_by_session = Counter(label for label, _ in owner_rows)
    send_rows = []  # (session label, item)
    talks, running = [], 0  # the talks with helpers (`retro_samples.py`), only in a weekly reading

    def fresh(path, item, source):
        start = source[0].get(str(path))
        if isinstance(start, int):
            return item["line"] > start
        stamp = parse_time(item["time"] or "")
        return stamp is None or stamp >= source[1]  # a line with no time is read: nothing is missed

    def take_talks(path, found):
        nonlocal running
        for item in found if weekly else ():
            if finished(item):
                if fresh(path, {"line": item["report_line"], "time": item["report_time"]}, helpers):
                    talks.append(item)
                continue
            line, stamp = item["sends"][-1][:2] if item["sends"] else (item["line"], item["time"])
            running += fresh(path, {"line": line, "time": stamp}, helpers)

    for path in project_transcripts(project, Mapper(), since.timestamp() - MTIME_MARGIN_S):
        entries, count = complete_entries(path)
        pending[str(path)] = count
        title = parts.title_of(entries).strip()
        if title.startswith(SKIP_TITLES):
            continue
        label = session_ref_label(title, path)
        send_rows += [(label, item) for item in message_items(entries, title)[1] if fresh(path, item, letters)]
        take_talks(path, helper_talks(path, entries, label) if weekly else [])
    registry = prepare(roots=[project.root], out=sys.stderr)
    for path, entries, title, ended in background_transcripts(project, registry, since.timestamp() - MTIME_MARGIN_S) if weekly else ():
        start = helpers[0].get(str(path))
        if ended:
            pending[str(path)] = entries[-1][0] if entries else 0
            take_talks(path, helper_talks(path, entries, session_ref_label(title, path), background=True))
        else:  # still running, this run included: the next run reads it whole
            pending[str(path)] = start if isinstance(start, int) else 0
    base = retro_dir() / MESSAGES_FOLDER
    prune_folders(base, SEEN_DAYS)
    batch_dir = base / f"{project.folder}-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    while batch_dir.exists():
        batch_dir = batch_dir.with_name(batch_dir.name + "-" + secrets.token_hex(2))
    batch_dir.mkdir(parents=True)
    written = []
    owner_chunks = chunks(owner_rows, batch or OWNER_BATCH)
    for number, chunk in enumerate(owner_chunks, 1):
        path = batch_dir / f"owner-{number}.md"
        path.write_text(owner_batch(project, number, len(owner_chunks), chunk), encoding="utf-8")
        written.append(path)
    send_chunks = pair_chunks(send_rows, batch or SENDS_BATCH)
    for number, chunk in enumerate(send_chunks, 1):
        path = batch_dir / f"sends-{number}.md"
        path.write_text(sends_batch(project, number, len(send_chunks), chunk), encoding="utf-8")
        written.append(path)
    helper_paths, helper_line = write_helper_batches(project, batch_dir, talks, running)
    written += helper_paths
    counts = batch_dir / "counts.md"
    counts.write_text(counts_text(project, owner_by_session, send_rows), encoding="utf-8")
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        state[MESSAGES_PENDING] = pending
        state[MESSAGES_PENDING_AT] = started.isoformat()
        state[MESSAGES_WEEKLY] = weekly
        save_project(folder, state)
    last = weekly_at(state)
    print(f"weekly reading: {'yes' if weekly else 'no'} (last {f'{last.astimezone():%Y-%m-%d}' if last else 'never'})", file=out)
    for path in written:
        print(path, file=out)
    print(f"counts: {counts}", file=out)
    if weekly:
        print(helper_line, file=out)
    print(f"messages: {len(owner_rows)} owner in {len(owner_by_session)} session(s), {len(send_rows)} sends "
          f"({sum(item['failed'] for _, item in send_rows)} failed); batches: {len(owner_chunks)} owner, "
          f"{len(send_chunks)} sends", file=out)
    return 0


def prune_folders(folder, days):
    """Delete the subfolders of a folder last changed more than `days` days ago."""
    limit = time.time() - days * 86400
    for old in folder.iterdir() if folder.is_dir() else []:
        with contextlib.suppress(OSError):
            if old.is_dir() and old.stat().st_mtime < limit:
                shutil.rmtree(old, ignore_errors=True)


def parse_finds(text):
    """`([(ref, find kind, why)], malformed count, noted count)` of a reader's answer lines `<ref> | <find kind> |
    <why>[ | noted]`; `none`, `<ref> | ok` and blank lines are skipped, a find ending in `| noted` (a notes line of the
    batch already holds it) is counted, not returned; a line with no ref, an unknown kind or no why counts as
    malformed."""
    found, malformed, noted = [], 0, 0
    kinds = OWNER_FINDS + OWNER_LEVELS + SEND_FINDS + HELPER_FINDS + AUTO_FINDS
    for raw in text.splitlines():
        line = raw.strip().removeprefix("- ").strip()
        if not line or line.strip("`*. ").lower() == "none":
            continue
        fields = [field.strip().strip("`").strip() for field in line.split(" | ", 2)]
        if len(fields) >= 2 and fields[1].lower() in ("ok", "none") and MESSAGE_REF.search(fields[0]):
            continue
        if len(fields) == 3 and fields[2].lower().endswith("| noted") and fields[1].lower() in kinds:
            noted += 1
            continue
        if len(fields) < 3 or not fields[2] or fields[1].lower() not in kinds \
                or not MESSAGE_REF.search(fields[0]):
            malformed += 1
            continue
        found.append((fields[0], fields[1].lower(), fields[2]))
    return found, malformed, noted


def find_transcript(id8, project, mapper):
    """The main transcript whose id starts with `id8`, of the project when several match; None for none."""
    root = projects_dir()
    found = sorted(root.glob(f"*/{id8.lower()}*.jsonl")) if root.is_dir() else []
    own = [path for path in found if getattr(mapper.project_of_transcript(path), "folder", None) == project.folder]
    return (own or found or [None])[0]


def scan_reask_at(entries, title, line):
    """Whether the scan counts the owner message at `line` as a re-ask (`corrections`: the same check and brief)."""
    skip_first = title.strip().startswith(talk.STARTED_BY_SESSION)
    owner = [(number, talk.cleaned(parts.text_of((entry.get("message") or {}).get("content"))))
             for number, entry in entries if parts.prompt_kind(entry) == "owner"]
    before = []
    for number, clean in owner:
        if skip_first and number == owner[0][0]:
            continue
        if number == line:
            return packets.reask(clean, before[-packets.REPEAT_LOOKBACK:]) is not None
        before.append(clean)
    return False


def message_at(entry, commands=None):
    """`(text, to)` of the owner message, the first named send or a helper's brief on a transcript line; ('', None) for none.
    `commands`: the transcript's `mail_commands`, so a `mail send` letter's text comes from its call."""
    if parts.prompt_kind(entry) == "owner":
        return parts.text_of((entry.get("message") or {}).get("content")), None
    content = (entry.get("message") or {}).get("content")
    for block in content if isinstance(content, list) else []:
        found = named_send(block)
        if found:
            return found[1], found[0]
        if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == parts.AGENT_TOOL:
            given = call_input(block)
            return str(given.get("prompt") or ""), f"helper {given.get('subagent_type') or parts.DEFAULT_AGENT}"
        letter = mail_letter(block, (commands or {}).get(block.get("tool_use_id")) if isinstance(block, dict) else None)
        # a `mail send` letter's line is its result's (`message_items`)
        if letter:
            return letter["text"], letter["to"]
    return "", None


def message_finds_command(directory=None, answers=None, out=None, made=None):
    """`rules-kit message-finds`: each find of the readers' answers becomes a finding line in `new/` of the project's
    own set, a problem record and a part packet (module doc, "Messages"); prints the packet lines. `made`: a list that gets the
    packet paths; without it (a run's own readers) the levels of owner messages are kept too (`keep_levels`)."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    try:
        text = Path(answers).read_text(encoding="utf-8-sig", errors="replace")
    except (OSError, TypeError):
        print(f"no answers file at {answers}", file=sys.stderr)
        return 2
    finds, malformed, noted = parse_finds(text)
    registry = prepare(roots=[project.root], out=sys.stderr)
    own = project_set_name(registry, project)
    folder = project_folder(project)
    seen = load_project(folder).get(MESSAGE_FINDS_SEEN)
    seen = dict(seen) if isinstance(seen, dict) else {}
    mapper = Mapper()
    hooks = parts.HookIndex()
    files = {}  # path -> (entries by line, entries, parts, title)
    groups = {}  # (path, part start) -> [Marks, path, label, entries, {sign: [evidence]}, set]
    lines, keys = defaultdict(list), {}  # `lines`: the set -> its finding lines
    counts = Counter()
    day = today()
    for ref, find, why in finds:
        id8, number = MESSAGE_REF.search(ref).groups()
        number = int(number)
        path = find_transcript(id8, project, mapper)
        if path is None:
            counts["unresolved"] += 1
            continue
        if path not in files:
            entries = parts.read_file(path)
            files[path] = (dict(entries), entries, parts.split(entries, "session", "", hooks),
                           parts.title_of(entries).strip(), mail_commands(entries))
        by_line, entries, found, title, commands = files[path]
        message, to = message_at(by_line.get(number) or {}, commands)
        if find in AUTO_FINDS and to is None and by_line.get(number):  # the line that opened an automatic turn
            message, to = parts.text_of((by_line[number].get("message") or {}).get("content")), "itself"
        if not message and to is None:
            counts["unresolved"] += 1
            continue
        owner_find = find in OWNER_FINDS or find in OWNER_LEVELS
        key = f"{path.stem}|message|{number}|{find.replace(' ', '_')}"
        if key in seen or key in keys:
            counts["already written"] += 1
            continue
        if owner_find and scan_reask_at(entries, title, number):
            counts["already a scan re-ask"] += 1
            continue
        kind = REASK_SIGN if owner_find else NEEDLESS_KIND
        label = session_ref_label(title, path)
        words = one_line(message, QUOTE_CHARS).replace("|", "/")
        said = f"owner: «{words}»" if to is None else f"to {to.replace('|', '/')}: «{words}»"
        at = parts.innermost(found, number)
        part = parts.body(at) if at is not None else (found[0] if found else None)
        detail = f"L{number}: {find_label(find)}: {one_line(why, DETAIL_CHARS).replace('|', '/')}; {said}"
        target = background_set(title)
        target = target if target in registry.sets else own
        lines[target].append(f"- {path.parent.name} | {label} | {kind} | {detail}"
                     + (f" | part: {part.label()}" if part is not None else "")
                     + (f" | day: {day_said}" if (day_said := local_day(by_line.get(number, {}).get("timestamp"))) else ""))
        keys[key] = (kind, mapper.name_of_transcript(path), path.stem, by_line.get(number, {}).get("timestamp"), find)
        counts["written"] += 1
        if part is None:
            continue
        group = groups.get((path, part.start))
        if group is None:
            group = groups[(path, part.start)] = [packets.Marks(part), path, label, entries, defaultdict(list), target]
        marks = group[0]
        marks.lines.add(number)
        marks.evidence.append(message)
        group[4][kind].append((f"L{number} {find_label(find)}: {why} («{words}»)", packets.pattern_of(message)))
    for target, added in lines.items():
        stamp = datetime.datetime.now()
        path = write_new(target, f"messages-{stamp.date().isoformat()}-{stamp.strftime('%H%M%S')}.md", added)
        print(f"added {len(added)} finding(s) to {path}", file=out)
    for key, (kind, name, session, stamp, find) in keys.items():
        record_events.problem(kind.replace(" ", "_"), key, RECORD_SOURCE, ts=stamp, project=name, session=session,
                              detail=find)
    packet_folder = retro_dir() / PACKETS_FOLDER / MESSAGE_PACKETS
    prune(packet_folder, SEEN_DAYS)
    for marks, path, label, entries, signs, target in groups.values():
        for sign, evidence in signs.items():
            marks.general[sign] = ("process", evidence[0][1], "; ".join(text for text, _ in evidence))
        packet, data = packets.write(packet_folder, path, label, entries, marks, registry, target)
        if made is not None:
            made.append(str(packet))
        first = min(marks.lines)
        stamp = next((entry.get("timestamp") for number, entry in entries if number >= first and entry.get("timestamp")),
                     None)
        record_packet(data, mapper.name_of_transcript(path), path.stem, "", marks.part.start, stamp, list(signs))
        print(f"{packet} | {label} | {marks.part.label()} lines {marks.part.start}-{marks.part.end} | "
              f"signs: {', '.join(signs)} | sets: {', '.join(data['candidates'])}", file=out)
    if keys:
        with project_lock(folder) as held:
            if held:  # else a second run of the same answers may write them again: a repeat, never a loss
                data = load_project(folder)
                limit = (datetime.date.today() - datetime.timedelta(days=SEEN_DAYS)).isoformat()
                kept = {key: when for key, when in (data.get(MESSAGE_FINDS_SEEN) or {}).items()
                        if isinstance(when, str) and when >= limit}
                data[MESSAGE_FINDS_SEEN] = {**kept, **{key: day for key in keys}}
                save_project(folder, data)
    if made is None:
        keep_levels(project, text)
    print(f"finds: {counts['written']} written, {counts['already a scan re-ask']} already a scan re-ask, "
          f"{counts['already written']} already written, {counts['unresolved']} unresolved, {noted} already a notes line; packets: {len(groups)}",
          file=out)
    if malformed:
        print(f"{malformed} malformed line(s) skipped (want `<ref> | <find kind> | <why>`)", file=sys.stderr)
    return 0


def find_label(find):
    """A find kind as a finding line shows it: an improvement sign is marked so (IMPROVEMENT_SIGNS)."""
    return f"{find} (improvement sign)" if find in IMPROVEMENT_SIGNS else find
