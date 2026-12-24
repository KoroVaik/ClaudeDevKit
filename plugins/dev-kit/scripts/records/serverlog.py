"""The watchdog's log (`logs/servers.log` in the watcher slot's data folder) into
`log_events`: what one line says and which session it names.

A line is `<local time> <KIND> <body>`, written by the watcher's scripts (`Write-Log`). Names contain
spaces, so RULES says per kind where the name ends; a kind with no rule keeps its whole body as `detail`. `detail` is cut at
DETAIL_CHARS; the kinds of TEXT_KINDS keep no free text in it (`detail_of`).

The session of a line: the full id in it, else a guess (`session_guess` 1) through the name: the latest earlier SIZE line of
that name, then the registry record of that name active then, then a registry id that starts with the line's short job id."""
import re

import db

DETAIL_CHARS = 200
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
LINE = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)( +)(\S+)(?: (.*))?$")
ANY_ID = re.compile(rf" \[({UUID})\]| ({UUID})\b")
BRACKET_ID = re.compile(rf" \[({UUID})\]()")
WITH_ID = rf"(?P<name>.+?) (?P<id>{UUID})\b(?P<rest>.*)"
WITH_JOB = r"(?P<name>.+?) (?P<job>[0-9a-f]{8})\b(?P<rest>.*)"
PAREN = r"(?P<name>.+?) (?P<rest>\(.*)"
RULES = {}
for _kinds, *_forms in (
        ("SIZE MOVE-BASE PUSH-SIZE LIMIT LIMIT-END LIMIT-RESUME LIMIT-RESUME-TAKEN LIMIT-RESUME-GIVEUP LIMIT-RESUME-SKIPPED"
         " LIMIT-RESUME-FAILED ERROR-STOP ERROR-RESUME ERROR-RESUME-FAILED ERROR-PUSH ERROR-END"
         " MOVE MOVE-SKIPPED MOVE-ASKED HANDOFF HANDOFF-CLEAR RESUMED STILL-RUNNING NOT-RESUMED HEAL-TASK"
         " HEAL-TASK-TIMEOUT HEAL-TASK-FAILED GIVEUP-TASK COPY-REMOVED", WITH_ID, WITH_JOB),
        ("HEAL-WAIT RETIRED-IDLE", WITH_JOB, PAREN),
        ("WAKE WAKE-SENT WAKE-TAKEN WAKE-FAILED WAKE-FALLBACK WAKE-FALLBACK-NONE",
         r"(?P<name>.+?) (?P<rest>\d{10}-[0-9a-f]{4}\b.*)"),
        ("PUSH-DROPPED", r"(?P<rest>\d{10}-[0-9a-f]{4}\b.*)"),
        ("HANDOFF-WAIT HANDOFF-ASKED MOVE-WAITS", r"(?P<name>.+?) (?P<rest>\S+\.md\b.*)"),
        ("STARTED", r"(?P<name>.+?) (?P<rest>handoff \S+\.md)$", r"(?P<name>.+)$"),
        ("STATE", r"(?P<name>.+): (?P<rest>(?:up|down)\b.*)"),
        ("UP CONTINUE-FAILED", r"(?P<name>.+?), (?P<rest>.*)"),
        ("MODEL", r"(?P<name>.+) (?P<rest>\S+/\S+)$"),
        ("MODE RETRO-DUE", r"(?P<name>.+?) (?P<rest>\S+ \(.*)"),
        ("LEAD-VERSION", r"(?P<name>.+?) (?P<rest>pid \d+.*)"),
        ("EXIT", r"(?P<name>.+?) (?P<rest>code .*)"),
        ("START-FAILED", r"(?P<name>.+?) (?P<rest>exit .*)"),
        ("RENAMED", rf"(?P<rest>.+? -> )(?P<name>.+) (?P<id>{UUID})$", r"(?P<rest>.+? -> )(?P<name>.+) (?P<job>\S+)$"),
        ("TITLE", r"(?P<rest>.+? -> )(?P<name>.+) (?P<job>[0-9a-f]{8})$"),
        ("TITLE-FAILED", r"(?P<name>.+?) (?P<job>[0-9a-f]{8}): (?P<rest>.*)"),
        ("DOWN HEAL HEAL-WAIT-LONG HEAL-TIMEOUT HEAL-FAILED GIVEUP READY-EXPIRED RESTART-ASKED RESTART-DEFERRED RESTART-LEAD RESTART-CLEARED"
         " RESTART-LEAD-TIMEOUT CLEAN-FALLBACK RELEASE-KIND NO-BANS HANDOFF-TIMEOUT", PAREN),
        ("RESTART-LEAD-FAILED HANDOFF-FAILED MOVE-FAILED", r"(?P<name>(?:\w+: )?.+?): (?P<rest>.*)"),
        ("HANDOFF-FALLBACK MOVE-FALLBACK", r"(?P<name>[LP]: \S+|PC Service) (?P<rest>.*)"),
        ("UNLOCK", r"(?P<name>[^\\]+)\\(?P<rest>.*)"),
        ("START-SCRIPT", r"run for (?P<name>[^,]+)$")):
    for _kind in _kinds.split():
        RULES[_kind] = [re.compile(form) for form in _forms]
SUB_LINES = ("session", "event")  # indented lines under a DOWN line
TOKEN_KINDS = ("SIZE", "MOVE-BASE", "PUSH-SIZE")
# Kinds whose tail is what a `claude` run or a script that runs one answered: it may be a model's own words.
TEXT_KINDS = set("WAKE-FAILED PUSH-DROPPED ERROR-RESUME-FAILED LIMIT-RESUME-FAILED LIMIT-RESUME-GIVEUP"
                 " MOVE-FAILED MOVE-FALLBACK HANDOFF-FAILED HANDOFF-FALLBACK"
                 " HANDOFF-TIMEOUT RESTART-LEAD-FAILED RESTART-LEAD-TIMEOUT HEAL-FAILED HEAL-TIMEOUT HEAL-TASK-FAILED"
                 " HEAL-TASK-TIMEOUT START-FAILED".split())
TEXT_HEAD = re.compile(r"(?:[0-9a-f]{8}\b(?!-))?(?:\d{10}-[0-9a-f]{4}\b(?: via (?:[LP]: \S+|PC Service))?)?")
ERROR_WORDS = re.compile(
    r"hit your [\w-]+ limit|no agent named|not taken after \d+ sends|still stopped \d+ h after the reset|no answer in \d+ s"
    r"|not live|no end in \d+ s|\btry \d+(?: of \d+)?|\bexit(?: code)? -?\d+|no session id|no claude program found|timed out"
    r"|still running after the stop|the load resume failed|did not come back after the load resume", re.IGNORECASE)
LEAD = re.compile(r"[LP]: (\S+)$")
HUB = "PC Service"

# A UTF-8 text read as cp437 (the console's code page): every byte became one cp437 character.
_CONT = "".join(bytes([b]).decode("cp437") for b in range(0x80, 0xC0))
CYRILLIC_PAIR = re.compile(f"[╨╤][{_CONT}]")
UTF8_RUN = re.compile(f"[┬-▀][{_CONT}]|Γ[{_CONT}]{{2}}")


def _decode(match):
    try:
        return match[0].encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return match[0]


def repair(text):
    """The text with its cp437-read parts restored, sequence by sequence (a line may mix both); a text with no Cyrillic
    read that way stays as it is."""
    return UTF8_RUN.sub(_decode, text) if CYRILLIC_PAIR.search(text) else text


def parse(text):
    """The columns of one log line; `kind` is None when the line has no known form."""
    match = LINE.match(text)
    if not match:
        return {"ts": None, "kind": None, "detail": f"text {len(text)} chars"}  # the rest of a several-line text
    stamp, gap, kind, body = match[1], match[2], match[3], (match[4] or "").strip()
    found = {"ts": db.utc(stamp), "kind": kind}
    if not (kind in SUB_LINES if len(gap) > 1 else re.fullmatch(r"[A-Z][A-Z-]+", kind)):
        found.update(kind=None, detail=f"text {len(kind) + len(body) + 1} chars")
        return found
    rest = body
    if kind.startswith("WAKE") or kind in ("HANDOFF-ASKED", "HANDOFF-WAIT", "MOVE-WAITS"):
        # WAKE-FAILED ends with free text, which may name another session: only a bracketed id counts there
        given = (BRACKET_ID if kind == "WAKE-FAILED" else ANY_ID).search(" " + body)
        if given:
            found["session_id"] = given[1] or given[2]
            body = rest = (" " + body).replace(given[0], "", 1).strip()
    for form in RULES.get(kind, ()):
        match = form.match(body)
        if match:
            part = match.groupdict()
            found["name"] = part.get("name")
            found["session_id"] = part.get("id") or found.get("session_id")
            found["job"] = part.get("job")
            rest = (part.get("rest") or "").strip()
            break
    if kind == "LIMIT-END" and (found.get("name") or "").startswith("("):
        rest, found["name"] = found["name"], None
    if kind == "session":
        found["job"] = body.split(" ")[0]
    if kind in TOKEN_KINDS:
        number = re.match(r"\d+", rest)
        found["tokens"] = int(number[0]) if number else None
    tried = re.search(r"\btry (\d+)", rest)
    found["try"] = int(tried[1]) if tried else None
    for key in ("owner", "peer", "notify", "units"):
        value = re.search(rf"\b{key}=(\d+)", rest)
        found[key] = int(value[1]) if value else None
    if found.get("job") and kind not in SUB_LINES:
        rest = f"{found['job']} {rest}".strip()
    found["detail"] = rest or None
    return found


def detail_of(kind, rest):
    """What is stored of a line's rest: cut, and for TEXT_KINDS only the message or job id, the relay, the error words and
    the length of what is left."""
    if kind not in TEXT_KINDS or not rest:
        return rest[:DETAIL_CHARS] if rest else None
    head = TEXT_HEAD.match(rest)[0]
    tail = rest[len(head):].strip()
    words = [match[0] for match in ERROR_WORDS.finditer(tail)]
    parts = [head.strip(), "; ".join(dict.fromkeys(words)), f"text {len(tail)} chars" if tail else ""]
    return " | ".join(part for part in parts if part)[:DETAIL_CHARS]


def session_of(conn, name, job, ts):
    """The guessed session id of a name (and short job id) at a time, or None."""
    if name and name != "phone" and ts:
        row = (conn.execute("SELECT session_id FROM log_events WHERE kind='SIZE' AND name=? AND ts<=? AND session_id IS NOT NULL"
                            " ORDER BY ts DESC, id DESC LIMIT 1", (name, ts)).fetchone()
               or conn.execute("SELECT session_id FROM registry WHERE name=? AND started<=? AND (ended IS NULL OR ended>=?)"
                               " ORDER BY started DESC LIMIT 1", (name, ts, ts)).fetchone())
        if row:
            return row[0]
    if job and re.fullmatch(r"[0-9a-f]{8}", job):
        row = conn.execute("SELECT session_id FROM registry WHERE substr(session_id, 1, 8)=? LIMIT 1", (job,)).fetchone()
        return row[0] if row else None
    return None


def project_of(conn, kind, name, session_id):
    if name == HUB:
        return "~"
    lead = LEAD.match(name or "")
    if lead:
        return lead[1]
    for where, value in (("session_id=?", session_id), ("name=?", name), ("project_dir=?", name if kind == "UNLOCK" else None)):
        row = value and conn.execute(f"SELECT project FROM registry WHERE {where} ORDER BY started DESC LIMIT 1",
                                     (value,)).fetchone()
        if row:
            return row[0]
    return None


def import_log(conn, path):
    """Rows added from one log file. The hash of a line is its file's first line + its offset: the same after a rotation,
    different for two equal lines of one log."""
    if not path.exists():
        return 0
    head = db.head_hash(path)
    got = db.read_new(conn, path, "servers.log")
    if not got:
        return 0
    row, lines, finish = got
    added = 0
    for pos, line in lines:
        if not line.strip():
            continue
        found = parse(repair(line.decode("utf-8-sig", "replace")))
        kind, name = found["kind"], found.get("name")
        if kind in ("HANDOFF-FALLBACK", "MOVE-FALLBACK") and not name:  # a task name with no end mark before the reason
            detail = found.get("detail") or ""
            known = conn.execute("SELECT name FROM registry WHERE substr(?, 1, length(name)+1)=name||' '"
                                 " ORDER BY length(name) DESC LIMIT 1", (detail,)).fetchone()
            if known:
                name, found["detail"] = known[0], detail[len(known[0]):].strip()
        session_id, guess = found.get("session_id"), None
        if not session_id:
            session_id = session_of(conn, name, found.get("job"), found["ts"])
            guess = 1 if session_id else None
        added += conn.execute(
            "INSERT OR IGNORE INTO log_events(ts, kind, name, session_id, session_guess, project, try, tokens, owner, peer,"
            " notify, units, detail, line_hash, file_id, pos) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (found["ts"], kind, name, session_id, guess, project_of(conn, kind, name, session_id), found.get("try"),
             found.get("tokens"), found.get("owner"), found.get("peer"), found.get("notify"), found.get("units"),
             detail_of(kind, found.get("detail")), db.short_hash(f"{head}:{pos}"), row["id"], pos)).rowcount
    finish()
    return added
