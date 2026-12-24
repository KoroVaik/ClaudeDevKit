"""Claude Code transcripts (`<claude dir>/projects/**/*.jsonl`, helpers in `**/subagents/`) into the store.

    import_all(conn, deadline=None) -> (rows written, [failure lines])

Fills sessions, session_names, messages, tool_calls, turns, system_records, context_loads, helpers, cost_states and
api_requests. No text is stored: no message text, prompt, tool input value, command, tool result or error body; a tool call
keeps its tool name, the file path, the program name (and one subcommand word for known tools), the skill, helper type or
host (see `describe`; a shell call whose result echoes a sent letter, MAIL_ECHO, keeps the receiver), and the size of its input and result. One named exception (owner, 2026-12-04): an Agent call and a
background shell call keep a 2-3 word label of their description (`waits.make_label`), and a background call gets the time
and status of its finish notice (`<task-notification>` with its `<tool-use-id>`), so the store knows how long each kind of
wait took. A background shell call also gets `stands`: whether its command only serves something or waits for the owner
(`standing_runs.stands`), judged here because the store keeps no command; `fill_stands` judges once the calls stored before
that column.

The rules that keep the numbers equal to the readers of the paid-api slot's plugin (its spend command):
- A message is the rows with one `message.id` in one file. Its usage columns are the first row WITH usage (`usage_message`,
  `analyse`: a message id counts once, the first row wins), `*_last` is the last row's. Rows with no id never share a key.
- A copy of a message in another file (a resumed session copies rows) is its own row with `dup` = 1; the copy in the first
  file by sorted path (the paid-api slot's plugin scans in that order) keeps `dup` = 0. `WHERE dup = 0` equals "a message id once".
- A file belongs to the folder and session that plugin labels it with (`session_label`): the project folder is the first
  part of the path, a helper's session is the folder above `subagents`. `files.repo` is that plugin's `repo_name` of the
  folder;
  `project` of a row is the main repository of the row's cwd.
- Rows arrive in rounds (a file grows). A message's rows may be split between rounds: messages, tool calls and results are
  upserts, the counters add a row only when its offset is past the last one counted (so a repeat adds nothing): the result
  equals a one-shot import.
- Rows are never deleted. A file that was rewritten or truncated keeps its old rows under its old files row, renamed
  `<path>#<head hash>-<imported_at>`; the new content gets a fresh files row and is read from 0. A message, tool call or
  turn id that is now in both is a copy: the older holder keeps `dup` = 0 (`dup` on messages, tool_calls, turns, system_records
  and context_loads; a system record or a context load is one `uuid` of one file).

One transaction (a savepoint) per file: a failing file is rolled back, marked with its error and reported, never raised.
A line that is no JSON object is skipped and counted in `files.bad_lines`. The first import reads every byte once, so lines
are filtered on their bytes before they are parsed."""
import json
import re
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlsplit

import db
import waits
from usage import slot_plugin  # dev-kit's scripts/slot_plugin.py (usage.py puts its folder on the path)
import standing_runs  # the same folder

COMMIT_ROWS = 40000  # rows after which a batch of files is committed
COMMIT_FILES = 50
SKIP_TYPES = {b"api-request-blob", b"api-request-shape", b"data-flow-records", b"file-history-snapshot",
              b"file-history-delta", b"last-prompt", b"queue-operation", b"mode", b"permission-mode", b"atis-latch",
              b"session-owner", b"tools-used", b"relocated", b"worktree-state", b"summary"}
ATTACHMENTS = {b"instructions", b"nested_memory", b"skill_listing", b"hook_additional_context",
               b"mcp_instructions_delta", b"agent_listing_delta"}
SYSTEM_KINDS = ("compact_boundary", "api_error", "model_refusal_fallback", "turn_duration", "local_command", "informational")
SYSTEM_SKIP_KEYS = {"parentUuid", "logicalParentUuid", "uuid", "timestamp", "sessionId", "cwd", "version", "gitBranch",
                    "userType", "entrypoint", "type", "subtype", "slug", "content", "message", "formatted", "error", "commandRun"}
NAME_VALUE = re.compile(r"[A-Za-z0-9_.:/-]{1,60}\Z")
TS = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d\d\d)?Z\Z")
COMMAND_NAME = re.compile(r"<command-name>/?([^<\s]+)</command-name>")  # as the paid-api slot's plugin's COMMAND_NAME
CROSS = re.compile(r'<cross-session-message\b[^>]*?\bfrom-name="([^"]*)"[^>]*>\s*([^\n]{0,40})')
KINDS_FALLBACK = {"ГОТОВО", "ЗАКРИТО", "ПИТАННЯ", "ВІДПОВІДЬ", "ЗАСТРЯГ"}
ENV = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=(?:\"[^\"]*\"|'[^']*'|\S*)\s+")
CD = re.compile(r"(?:cd\s+(?:\"[^\"]*\"|'[^']*'|\S+)|export\s+[A-Za-z_]\w*=(?:\"[^\"]*\"|'[^']*'|\S*))\s*(?:&&|;)\s*")
TIMEOUT = re.compile(r"timeout\s+(?:-\S+\s+)*\d+[smhd]?\s+")
WORD = re.compile(r"(?:\"[^\"]*\"|'[^']*'|[^\s;|&<>()]+)")
SUB_WORD = re.compile(r"[a-z][a-z-]{1,20}\Z")
PROGRAM = re.compile(r"[A-Za-z0-9._-]{1,40}\Z")
EXTENSIONS = (".exe", ".cmd", ".bat", ".ps1", ".py", ".sh", ".cjs", ".mjs", ".js")
QUOTED_PROGRAMS = (".exe", ".ps1", ".cmd", ".bat", ".py", ".sh")  # a quoted first word with no path is a program only with one
PROGRAM_CHARS = 24
DIGITS = re.compile(r"\d{6,}")
SUB_PROGRAMS = {"git", "gh", "npm", "npx", "dotnet", "claude"}
SUB_SLOTS = ("paid-api", "retro")  # the commands of these slots' plugins keep their subcommand word, as dev-kit's own


def sub_prefixes():
    """`dev-kit-` and the `bin` file names of the plugins that fill SUB_SLOTS."""
    names = set()
    for slot in SUB_SLOTS:
        plugin = slot_plugin.folder(slot)
        if plugin and (plugin / "bin").is_dir():
            names.update(path.name for path in (plugin / "bin").iterdir() if path.is_file())
    return ("dev-kit-", *sorted(names))


SUB_PREFIXES = sub_prefixes()
PYTHONS = {"python", "python3", "py"}
FILE_TOOLS = {"Read", "Edit", "Write", "NotebookEdit", "MultiEdit"}
SHELLS = {"Bash", "PowerShell"}
PATH_CHARS = 500
NOTICE = re.compile(r"<task-notification>(.*?)</task-notification>", re.DOTALL)
NOTICE_CALL = re.compile(r"<tool-use-id>\s*([A-Za-z0-9_-]{1,100})\s*</tool-use-id>")
NOTICE_STATUS = re.compile(r"<status>\s*([a-z_]{1,20})\s*</status>")
_kinds = []


def kind_words():
    """The kind words of plugins/dev-kit/messages.md (first column of its table)."""
    if not _kinds:
        try:
            text = (Path(__file__).resolve().parents[2] / "messages.md").read_text(encoding="utf-8")
        except OSError:
            text = ""
        _kinds.append(set(re.findall(r"^\| `([^`]+)` \|", text, re.MULTILINE)) or KINDS_FALLBACK)
    return _kinds[0]


REHOMED = re.compile(r"#[0-9a-f]*-([0-9TZ:.-]*)\Z")  # the tag a rewritten file's old files row gets (see `import_file`)
NO_KEY = ((), 0, "")


def sort_key(path):
    """The order the paid-api slot's plugin scans files in: a path's parts, case ignored (Windows). The renamed row of a rewritten file
    sorts just before the live file, so the older rows keep `dup` = 0."""
    text = str(path)
    tag = REHOMED.search(text)
    if tag:
        text = text[:tag.start()]
    return tuple(part.lower() for part in Path(text).parts), 0 if tag else 1, tag.group(1) if tag else ""


def repo_name(folder):
    """The paid-api slot's plugin's `repo_name`: a worktree counts to its repository, Claude's job folders to `claude-jobs`, home to `~`."""
    if "--claude-jobs-" in folder:
        return "claude-jobs"
    if re.fullmatch(r"[A-Za-z]--Users-[^-]+", folder):
        return "~"
    return folder.partition("--claude-worktrees-")[0].rsplit("-MyRepositories-", 1)[-1] or "?"


def label(path, root):
    """(project folder, session, agent id, kind) of a transcript, as the paid-api slot's plugin's `session_label` reads the path."""
    rel = path.relative_to(root).parts
    folder = rel[0] if len(rel) > 1 else ""
    if "subagents" in rel:
        return folder, rel[rel.index("subagents") - 1], path.stem.removeprefix("agent-"), "subagent"
    return folder, path.stem, "", "transcript"


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def ts_text(value):
    if isinstance(value, str) and TS.match(value):
        return value[:-5] + "Z" if value.endswith(".000Z") else value
    return db.utc(value) if value is not None else None


def text_of(content):
    """The text blocks of a tool result joined by newline (the paid-api slot's plugin's `signals.text_of`)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(block.get("text") or "") for block in content
                         if isinstance(block, dict) and block.get("type") == "text")
    return ""


def program_of(command):
    """(program, subcommand word) of a shell command: only names, never arguments (see the module doc)."""
    rest = command.lstrip()
    for _ in range(12):
        for pattern in (CD, ENV, TIMEOUT):
            found = pattern.match(rest)
            if found:
                if pattern is not TIMEOUT and ("$(" in found.group(0) or "`" in found.group(0)):
                    return None, None  # an assigned value that runs a command: what follows is not a plain program name
                rest = rest[found.end():].lstrip()
                break
        else:
            if rest.startswith("&") and not rest.startswith("&&"):
                rest = rest[1:].lstrip()
                continue
            break
    found = WORD.match(rest)
    if not found:
        return None, None
    first = found.group(0)
    whole = first.strip("\"'").replace("\\", "/")
    if first[0] in "\"'" and "/" not in whole and not whole.lower().endswith(QUOTED_PROGRAMS):
        return None, None  # a quoted word that is no path and no program file is a text
    word = whole.rsplit("/", 1)[-1]
    for extension in EXTENSIONS:
        if word.lower().endswith(extension):
            word = word[:-len(extension)]
    if word == "export" or len(word) > PROGRAM_CHARS or DIGITS.search(word) or not PROGRAM.match(word):
        # `export` here is an assignment the pattern above could not skip (a value with spaces or a subshell)
        return None, None  # too long or with a long number in it: a key, an id or a text, not a program name
    program = word
    tail = rest[found.end():].split()
    sub = None
    if program in PYTHONS:
        if "-m" in tail[:12] and tail.index("-m") + 1 < len(tail):
            sub = tail[tail.index("-m") + 1]
    elif program in SUB_PROGRAMS or program.startswith(SUB_PREFIXES):
        sub = tail[0] if tail else None
    return program, sub if sub and SUB_WORD.match(sub) else None


def describe(name, given):
    """(target, sub) of a tool call, by the rules of the module doc; None where the tool has nothing safe to keep."""
    if name in FILE_TOOLS:
        path = given.get("file_path") or given.get("notebook_path")
        return (path[:PATH_CHARS] if isinstance(path, str) else None), None
    if name in ("Grep", "Glob"):
        path = given.get("path")
        return (path[:PATH_CHARS] if isinstance(path, str) else None), None
    if name in SHELLS:
        command = given.get("command")
        return program_of(command) if isinstance(command, str) else (None, None)
    if name == "Skill":
        skill = given.get("skill")
        return (skill[:100] if isinstance(skill, str) else None), None
    if name in ("Agent", "Task"):
        kind = given.get("subagent_type")
        picked = {key: given[key] for key in ("model", "effort", "run_in_background") if key in given}
        return (kind[:100] if isinstance(kind, str) else None), (db.dump(picked) if picked else None)
    if name == "WebFetch":
        try:
            return urlsplit(given.get("url")).hostname, None
        except (ValueError, AttributeError, TypeError):
            return None, None
    if name == "SendMessage":
        to = given.get("to")
        return (to[:100] if isinstance(to, str) else None), None
    return None, None


def mail_to(block):
    """The receiver (`to=`) of a tool result that starts with a sent letter's echo line, cut to 100; None for any other
    result (an error, a failed send with no echo line). The write keeps it only for a Bash or PowerShell call."""
    if block.get("is_error"):
        return None
    head = text_of(block.get("content")).lstrip().partition("\n")[0]
    if not head.startswith(MAIL_ECHO):
        return None
    for part in head.split("|")[1:]:
        key, _, value = part.strip().partition("=")
        if key == "to" and value.strip():
            return value.strip()[:100]
    return None


def facts(obj, prefix=""):
    """The numbers, flags and name-like strings of a record (one level of nesting), for `data` columns."""
    found = {}
    for key, value in obj.items():
        if key in SYSTEM_SKIP_KEYS:
            continue
        if isinstance(value, dict):
            if not prefix:
                found.update(facts(value, key + "."))
        elif isinstance(value, bool) or isinstance(value, (int, float)):
            found[prefix + key] = value
        elif isinstance(value, str) and NAME_VALUE.match(value):
            found[prefix + key] = value
    return found


USAGE = ("input", "output", "cache_read", "cache_write", "cache_write_5m", "cache_write_1h", "cache_cc", "reasoning")
MSG_COLS = ("file_id", "message_id", "session_id", "agent_id", "ts", "last_ts", "project", "cwd", "git_branch", "model",
            "model_asked", "effort", "effort_turn", "input", "output", "cache_read", "cache_write", "cache_write_5m",
            "cache_write_1h", "cache_cc", "input_last", "output_last", "cache_read_last", "cache_write_last", "reasoning",
            "thinking_ms", "tool_input_ms", "stop_reason", "request_id", "version", "entrypoint", "session_kind", "sidechain",
            "skill", "plugin", "mcp_server", "mcp_tool", "helper", "cache_requested", "cache_miss_reason", "cache_missed",
            "input_transformations", "is_error", "error_status", "quota_limits", "n_text", "n_thinking", "n_tools",
            "text_chars", "pos", "last_pos")
FIRST = ("project", "cwd", "git_branch", "model", "model_asked", "effort", "effort_turn", *USAGE, "thinking_ms",
         "tool_input_ms", "request_id", "version", "entrypoint", "session_kind", "sidechain", "skill", "plugin",
         "mcp_server", "mcp_tool", "helper", "cache_requested", "cache_miss_reason", "cache_missed", "input_transformations")
LAST = ("input_last", "output_last", "cache_read_last", "cache_write_last", "stop_reason", "is_error", "error_status",
        "quota_limits")
COUNTS = ("n_text", "n_thinking", "n_tools", "text_chars")
FRESH = "excluded.pos > messages.last_pos"  # the row is past the ones counted: a repeated import adds nothing
MESSAGE_SQL = (
    f"INSERT INTO messages({','.join(MSG_COLS)}) VALUES({','.join('?' * len(MSG_COLS))}) ON CONFLICT(file_id, message_id) "
    "DO UPDATE SET ts=CASE WHEN messages.input IS NULL AND excluded.input IS NOT NULL THEN excluded.ts ELSE messages.ts END, "
    + ", ".join(f"{col}=COALESCE(messages.{col}, excluded.{col})" for col in FIRST) + ", "
    + ", ".join(f"{col}=CASE WHEN {FRESH} THEN COALESCE(excluded.{col}, messages.{col}) ELSE messages.{col} END"
                for col in LAST) + ", "
    + ", ".join(f"{col}=messages.{col} + CASE WHEN {FRESH} THEN excluded.{col} ELSE 0 END" for col in COUNTS)
    + f", last_ts=CASE WHEN {FRESH} THEN excluded.last_ts ELSE messages.last_ts END"
    f", last_pos=CASE WHEN {FRESH} THEN excluded.last_pos ELSE messages.last_pos END")
CALL_SQL = (
    "INSERT INTO tool_calls(file_id, call_id, session_id, agent_id, message_id, ts, project, tool, target, sub, input_chars,"
    " input_hash, background, pos, label, stands) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(file_id, call_id) DO UPDATE SET "
    "message_id=excluded.message_id, ts=excluded.ts, project=excluded.project, tool=excluded.tool, target=excluded.target, "
    "sub=excluded.sub, input_chars=excluded.input_chars, input_hash=excluded.input_hash, background=excluded.background, "
    "pos=excluded.pos, label=excluded.label, stands=excluded.stands")
# The earliest finish notice wins (the queue entry comes before the row that delivers it); every copy of the call gets it.
# A helper call runs in the background without saying so; one that returned its own duration ran in the foreground.
END_SQL = ("UPDATE tool_calls SET end_ts=?, end_status=? WHERE call_id=? "
           "AND (background = 1 OR (tool IN ('Agent', 'Task') AND total_ms IS NULL)) "
           "AND (end_ts IS NULL OR julianday(end_ts) > julianday(?))")
RESULT_SQL = ("UPDATE tool_calls SET result_ts=?, result_chars=?, is_error=?, denial=?, input_invalid=?, total_tokens=?, "
              "total_ms=?, total_calls=?, resolved_model=?, agent_child=?, result_pos=? WHERE file_id=? AND call_id=?")
# A shell call whose result echoes a sent letter (MAIL_ECHO) keeps the receiver as its target, as SendMessage does.
MAIL_SQL = "UPDATE tool_calls SET target=? WHERE file_id=? AND call_id=? AND tool IN ('Bash', 'PowerShell')"
MAIL_ECHO = "mail sent | "  # the first line of `dev-kit-sessions mail send`'s result: `mail sent | to=<name> | id= | ...`
TURN_SQL = ("INSERT OR IGNORE INTO turns(file_id, uuid, session_id, agent_id, ts, project, origin, turn_origin, wakeup_source, "
            "scheduled_task, client_platform, is_meta, is_result, has_agent_summary, is_task_notification, is_local_command, "
            "command, from_name, from_kind, text_chars, pos) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
SYSTEM_SQL = ("INSERT OR IGNORE INTO system_records(file_id, uuid, session_id, agent_id, ts, project, kind, pre_tokens, "
              "post_tokens, duration_ms, trigger, data, pos) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)")
LOAD_SQL = ("INSERT OR IGNORE INTO context_loads(file_id, uuid, session_id, agent_id, ts, project, kind, name, chars, items, "
            "pos) VALUES(?,?,?,?,?,?,?,?,?,?,?)")
SESSION_SQL = (
    "INSERT INTO sessions(session_id, project, cwd, name, kind, entrypoint, parent_session, first_ts, last_ts, bridge_session,"
    " file_id) VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(session_id) DO UPDATE SET "
    "project=COALESCE(sessions.project, excluded.project), cwd=COALESCE(sessions.cwd, excluded.cwd), "
    "name=COALESCE(excluded.name, sessions.name), kind=COALESCE(sessions.kind, excluded.kind), "
    "entrypoint=COALESCE(sessions.entrypoint, excluded.entrypoint), "
    "parent_session=COALESCE(sessions.parent_session, excluded.parent_session), "
    "first_ts=COALESCE(MIN(sessions.first_ts, excluded.first_ts), sessions.first_ts, excluded.first_ts), "
    "last_ts=COALESCE(MAX(sessions.last_ts, excluded.last_ts), sessions.last_ts, excluded.last_ts), "
    "bridge_session=COALESCE(excluded.bridge_session, sessions.bridge_session), file_id=excluded.file_id")
HELPER_SQL = (
    "INSERT INTO helpers(agent_id, session_id, first_ts, last_ts, file_id) VALUES(?,?,?,?,?) "
    "ON CONFLICT(agent_id, session_id) DO UPDATE SET "
    "first_ts=COALESCE(MIN(helpers.first_ts, excluded.first_ts), helpers.first_ts, excluded.first_ts), "
    "last_ts=COALESCE(MAX(helpers.last_ts, excluded.last_ts), helpers.last_ts, excluded.last_ts), file_id=excluded.file_id")


class Lines:
    """The rows of one file's new lines, collected before they are written."""

    def __init__(self, file_id, session, agent, is_helper, projects):
        self.file_id, self.session, self.agent, self.is_helper, self.projects = file_id, session, agent, is_helper, projects
        self.msgs, self.calls, self.results, self.turns, self.systems, self.loads = {}, [], [], [], [], []
        self.names, self.costs, self.apis, self.ends, self.mails = [], [], [], [], []
        self.first_ts = self.last_ts = self.cwd = self.kind = self.entrypoint = self.parent = self.bridge = self.title = None
        self.bad = 0

    def project(self, cwd):
        if not isinstance(cwd, str):
            return None
        if cwd not in self.projects:
            self.projects[cwd] = db.project_name(cwd)
        return self.projects[cwd]

    def feed(self, pos, raw):
        """One line: skipped on its bytes when it holds nothing the store keeps, else parsed and dispatched."""
        if b"<tool-use-id>" in raw and b"task-notification>" in raw:
            self.finish_notices(raw)
        if raw.startswith(b'{"type":"'):
            if raw[9:raw.find(b'"', 9)] in SKIP_TYPES:
                return
        found = raw.find(b'"attachment":{"type":"')
        if found >= 0:
            if raw[found + 22:raw.find(b'"', found + 22)] not in ATTACHMENTS:
                return
        elif b'"subtype":"stop_hook_summary"' in raw:
            return
        try:
            entry = json.loads(raw)
        except ValueError:
            self.bad += 1
            return
        if type(entry) is not dict:
            self.bad += 1
            return
        kind = entry.get("type")
        stamp = ts_text(entry.get("timestamp")) if kind in ("assistant", "user", "system", "attachment") else None
        if stamp:
            if self.first_ts is None:
                self.first_ts = stamp
            self.last_ts = stamp
            cwd = entry.get("cwd")
            if self.cwd is None and isinstance(cwd, str) and cwd:
                self.cwd = cwd
            if self.kind is None and isinstance(entry.get("sessionKind"), str):
                self.kind = entry["sessionKind"]
            if self.entrypoint is None and isinstance(entry.get("entrypoint"), str):
                self.entrypoint = entry["entrypoint"]
        if kind == "assistant":
            self.assistant(entry, pos, stamp)
        elif kind == "user":
            self.user(entry, pos, stamp)
        elif kind == "attachment":
            self.attachment(entry, pos, stamp)
        elif kind == "system":
            self.system(entry, pos, stamp)
        elif kind == "custom-title" or kind == "agent-name":
            name = entry.get("customTitle" if kind == "custom-title" else "agentName")
            if isinstance(name, str) and name and not self.is_helper:
                self.names.append((self.session, self.last_ts, name, kind, self.file_id, pos))
                if kind == "custom-title":
                    self.title = name
        elif kind == "derived-from":
            parents = entry.get("sessions")
            if isinstance(parents, list) and parents and isinstance(parents[0], dict) and self.parent is None:
                parent = parents[0].get("id")
                self.parent = parent if isinstance(parent, str) and parent != self.session else None
        elif kind == "bridge-session":
            if isinstance(entry.get("bridgeSessionId"), str):
                self.bridge = entry["bridgeSessionId"]
        elif kind == "cost-state":
            data = {key: value for key, value in entry.items() if key not in ("type", "sessionId")}
            self.costs.append((self.session, self.last_ts, db.dump(data), self.file_id, pos))
        elif kind == "api-request":
            params = entry.get("params") if isinstance(entry.get("params"), dict) else {}
            data = {"id": entry.get("id"), "model": params.get("model"), "agent_id": entry.get("agentId"),
                    "shape": entry.get("shapeHash"), "version": entry.get("version")}
            self.apis.append((self.session, ts_text(entry.get("timestamp")), entry.get("querySource"),
                              db.dump({key: value for key, value in data.items() if value is not None}), self.file_id, pos))

    def finish_notices(self, raw):
        """The finish notices of background calls in a queue entry, a delivered user row or a queued attachment: (end time,
        status, call id). Only a text that starts with the notice counts, so a notice quoted in other text is no end."""
        try:
            entry = json.loads(raw)
        except ValueError:
            return
        if type(entry) is not dict or entry.get("type") not in ("queue-operation", "user", "attachment"):
            return
        stamp = ts_text(entry.get("timestamp"))
        if not stamp:
            return
        texts = [entry.get("content")]
        attachment = entry.get("attachment")
        if isinstance(attachment, dict):
            texts.append(attachment.get("prompt"))
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        texts += content if isinstance(content, list) else [content]
        for text in texts:
            text = text.get("text") if isinstance(text, dict) else text
            if not isinstance(text, str) or not text.lstrip().startswith("<task-notification>"):
                continue
            for notice in NOTICE.finditer(text):
                call = NOTICE_CALL.search(notice.group(1))
                status = NOTICE_STATUS.search(notice.group(1))
                if call:
                    self.ends.append((stamp, status.group(1) if status else None, call.group(1), stamp))

    def assistant(self, entry, pos, stamp):
        message = entry.get("message")
        if not isinstance(message, dict):
            return
        mid = str(message.get("id") or f"#{pos}")
        usage = message.get("usage")
        project = self.project(entry.get("cwd"))
        agent = entry.get("agentId") if isinstance(entry.get("agentId"), str) else self.agent
        n_text = n_thinking = n_tools = chars = 0
        content = message.get("content")
        for block in content if isinstance(content, list) else ():
            if type(block) is not dict:
                continue
            kind = block.get("type")
            if kind == "text":
                n_text += 1
                chars += len(str(block.get("text") or "").strip())
            elif kind == "thinking" or kind == "redacted_thinking":
                n_thinking += 1
            elif kind == "tool_use":
                n_tools += 1
                self.call(block, mid, agent, stamp, project, pos)
        vals = dict.fromkeys(MSG_COLS)
        if isinstance(usage, dict):
            cache = usage.get("cache_creation")
            if isinstance(cache, dict) and cache:
                five, hour, creation = (number(cache.get("ephemeral_5m_input_tokens")),
                                        number(cache.get("ephemeral_1h_input_tokens")), 1)
            else:
                five, hour, creation = number(usage.get("cache_creation_input_tokens")), 0, 0
            details = usage.get("output_tokens_details")
            vals.update(input=number(usage.get("input_tokens")), output=number(usage.get("output_tokens")),
                        cache_read=number(usage.get("cache_read_input_tokens")), cache_write=five + hour,
                        cache_write_5m=five, cache_write_1h=hour, cache_cc=creation,
                        reasoning=number(details.get("thinking_tokens")) if isinstance(details, dict) else None)
            vals.update(input_last=vals["input"], output_last=vals["output"], cache_read_last=vals["cache_read"],
                        cache_write_last=five + hour)
        diagnostics = message.get("diagnostics")
        miss = diagnostics.get("cache_miss_reason") if isinstance(diagnostics, dict) else None
        transformations = message.get("input_transformations")
        quota = entry.get("quotaLimits")
        error = entry.get("error")
        vals.update(
            ts=stamp, last_ts=stamp, project=project, cwd=entry.get("cwd") if isinstance(entry.get("cwd"), str) else None,
            git_branch=entry.get("gitBranch"), model=message.get("model"), model_asked=entry.get("requestedModel"),
            effort=entry.get("effort"), effort_turn=entry.get("perTurnEffort"), thinking_ms=entry.get("thinkingDurationMs"),
            tool_input_ms=entry.get("toolInputStreamMs"), stop_reason=message.get("stop_reason"),
            request_id=entry.get("requestId"), version=entry.get("version"), entrypoint=entry.get("entrypoint"),
            session_kind=entry.get("sessionKind"), sidechain=1 if entry.get("isSidechain") else 0,
            skill=entry.get("attributionSkill"), plugin=entry.get("attributionPlugin"),
            mcp_server=entry.get("attributionMcpServer"), mcp_tool=entry.get("attributionMcpTool"),
            helper=entry.get("attributionAgent"), cache_requested=entry.get("promptCacheRequested"),
            cache_miss_reason=miss.get("type") if isinstance(miss, dict) else None,
            cache_missed=miss.get("cache_missed_input_tokens") if isinstance(miss, dict) else None,
            input_transformations=",".join(sorted({str(item.get("type")) for item in transformations
                                                   if isinstance(item, dict)}))
            if isinstance(transformations, list) and transformations else None,
            is_error=1 if entry.get("isApiErrorMessage") else None,
            error_status=" ".join(str(part) for part in (error, entry.get("apiErrorStatus")) if part)
            if entry.get("isApiErrorMessage") else None,
            quota_limits=db.dump(quota) if isinstance(quota, dict) else None,
            n_text=n_text, n_thinking=n_thinking, n_tools=n_tools, text_chars=chars, pos=pos, last_pos=pos)
        for key in ("model", "model_asked", "effort", "effort_turn", "stop_reason", "request_id", "version", "entrypoint",
                    "session_kind", "git_branch", "skill", "plugin", "mcp_server", "mcp_tool", "helper", "cache_requested",
                    "cache_miss_reason"):
            if vals[key] is not None and not isinstance(vals[key], str):
                vals[key] = str(vals[key])
        vals["agent_id"] = agent
        rec = self.msgs.get(mid)
        if rec is None:
            self.msgs[mid] = vals
            return
        if rec["input"] is None and vals["input"] is not None:
            rec["ts"] = stamp
        for key in FIRST:
            if rec[key] is None:
                rec[key] = vals[key]
        for key in LAST:
            if vals[key] is not None:
                rec[key] = vals[key]
        for key in COUNTS:
            rec[key] += vals[key]
        rec["last_ts"], rec["last_pos"] = stamp, pos

    def call(self, block, mid, agent, stamp, project, pos):
        call_id = block.get("id")
        if not isinstance(call_id, str):
            return
        name = block.get("name") if isinstance(block.get("name"), str) else None
        given = block.get("input") if isinstance(block.get("input"), dict) else {}
        target, sub = (None, None) if name is None or name.startswith("mcp__") else describe(name, given)
        canonical = json.dumps(given, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        background = 1 if given.get("run_in_background") else None
        label = (waits.make_label(given.get("description"))
                 if name in ("Agent", "Task") or (name in SHELLS and background) else None)
        self.calls.append((self.file_id, call_id, self.session, agent, mid, stamp, project, name, target, sub, len(canonical),
                           db.short_hash(canonical), background, pos, label, stands(name, given)))

    def user(self, entry, pos, stamp):
        message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
        content = message.get("content")
        is_result = False
        project = self.project(entry.get("cwd"))
        agent = entry.get("agentId") if isinstance(entry.get("agentId"), str) else self.agent
        if isinstance(content, list):
            for block in content:
                if type(block) is dict and block.get("type") == "tool_result":
                    is_result = True
                    self.result(block, entry, stamp, pos)
        origin = entry.get("origin") if isinstance(entry.get("origin"), dict) else {}
        text = ""
        if not is_result:
            text = content if isinstance(content, str) else " ".join(
                str(block.get("text") or "") for block in content or () if isinstance(block, dict))
        command = from_name = from_kind = None
        if "<command-name>" in text:
            found = COMMAND_NAME.search(text)
            command = found.group(1) if found else None
        if "<cross-session-message" in text:
            found = CROSS.search(text)
            if found:
                from_name = found.group(1)
                from_kind = next((word for word in sorted(kind_words(), key=len, reverse=True)
                                  if found.group(2).startswith(word) and not found.group(2)[len(word):][:1].isalpha()), None)
        elif origin.get("kind") == "peer" and isinstance(origin.get("name"), str):
            from_name = origin["name"]

        def pick(key):
            value = entry.get(key) if entry.get(key) is not None else origin.get(key)
            return value if value is None or isinstance(value, str) else str(value)
        self.turns.append((self.file_id, str(entry.get("uuid") or f"#{pos}"), self.session, agent, stamp, project,
                           pick("kind") if origin else None, pick("turnOrigin"), pick("wakeupSource"),
                           pick("scheduledTaskId"), pick("clientPlatform"), 1 if entry.get("isMeta") else 0,
                           1 if is_result else 0, 1 if "<summary>Agent " in text else 0,
                           1 if text.startswith("<task-notification") else 0, 1 if "<local-command-" in text else 0,
                           command, from_name, from_kind, len(text), pos))

    def result(self, block, entry, stamp, pos):
        call_id = block.get("tool_use_id")
        if not isinstance(call_id, str):
            return
        used = entry.get("toolUseResult") if isinstance(entry.get("toolUseResult"), dict) else {}
        model, child = used.get("resolvedModel"), used.get("agentId")
        self.results.append((stamp, len(text_of(block.get("content"))), 1 if block.get("is_error") else 0,
                             entry.get("toolDenialKind") if isinstance(entry.get("toolDenialKind"), str) else None,
                             1 if entry.get("toolInputInvalid") else None, used.get("totalTokens"),
                             used.get("totalDurationMs"), used.get("totalToolUseCount"),
                             model if isinstance(model, str) else None, child if isinstance(child, str) else None, pos,
                             self.file_id, call_id))
        to = mail_to(block)
        if to:
            self.mails.append((to, self.file_id, call_id))

    def system(self, entry, pos, stamp):
        kind = entry.get("subtype")
        if kind not in SYSTEM_KINDS:
            return
        meta = entry.get("compactMetadata") if isinstance(entry.get("compactMetadata"), dict) else {}
        data = facts(entry)
        if kind == "api_error" and isinstance(entry.get("error"), dict):
            data.update(facts({key: entry["error"][key] for key in ("status", "isNetworkDown") if key in entry["error"]},
                              "error."))
        if kind == "local_command" and isinstance(entry.get("commandRun"), dict):
            data["command"] = str(entry["commandRun"].get("command") or "")[:40]
        duration = meta.get("durationMs") if meta else entry.get("durationMs")
        self.systems.append((self.file_id, str(entry.get("uuid") or f"#{pos}"), self.session, self.agent, stamp,
                             self.project(entry.get("cwd")), kind, meta.get("preTokens"), meta.get("postTokens"),
                             duration if isinstance(duration, (int, float)) else None,
                             meta.get("trigger") if isinstance(meta.get("trigger"), str) else None, db.dump(data), pos))

    def attachment(self, entry, pos, stamp):
        attachment = entry.get("attachment")
        if not isinstance(attachment, dict):
            return
        kind = attachment.get("type")
        found = []  # (name, chars, items)
        if kind == "instructions":
            found = [(str(item.get("path")), len(str(item.get("content") or "")), None)
                     for item in attachment.get("files") or () if isinstance(item, dict)]
        elif kind == "nested_memory":
            item = attachment.get("content") if isinstance(attachment.get("content"), dict) else {}
            found = [(str(item.get("path") or attachment.get("path")), len(str(item.get("content") or "")), None)]
        elif kind == "skill_listing":
            found = [("skill_listing", len(str(attachment.get("content") or "")), attachment.get("skillCount"))]
        elif kind == "hook_additional_context":
            texts = attachment.get("content")
            texts = texts if isinstance(texts, list) else [texts]
            found = [(str(attachment.get("hookName") or "hook"), sum(len(str(item or "")) for item in texts), len(texts))]
        elif kind in ("mcp_instructions_delta", "agent_listing_delta"):
            names, blocks = (("addedNames", "addedBlocks") if kind == "mcp_instructions_delta"
                             else ("addedTypes", "addedLines"))
            names, blocks = attachment.get(names) or [], attachment.get(blocks) or []
            found = [(str(name), len(str(blocks[index])) if index < len(blocks) else None, None)
                     for index, name in enumerate(names)]
        uuid = str(entry.get("uuid") or f"#{pos}")
        project = self.project(entry.get("cwd"))
        agent = entry.get("agentId") if isinstance(entry.get("agentId"), str) else self.agent
        for name, chars, items in found:
            self.loads.append((self.file_id, uuid, self.session, agent, stamp, project, kind, name[:300], chars, items, pos))


def settle_dups(conn, table, column, ids, keys):
    """Set `dup` of every copy of the given ids (`column` of `table`): 0 on the copy in the first file by sorted path,
    else 1."""
    ids = [value for value in dict.fromkeys(ids) if not value.startswith("#")]
    changes = []
    for start in range(0, len(ids), 500):
        chunk = ids[start:start + 500]
        holders = {}
        # One entry per (id, file): a table with several rows per id and file (context_loads: one per name) must not look
        # like copies of itself; rows of one id and file that disagree count as -1, which no target value equals.
        for ident, file_id, dup in conn.execute(
                f"SELECT {column}, file_id, CASE WHEN MIN(dup) = MAX(dup) THEN MIN(dup) ELSE -1 END FROM {table}"
                f" WHERE {column} IN ({','.join('?' * len(chunk))}) GROUP BY {column}, file_id", chunk):
            holders.setdefault(ident, []).append((file_id, dup))
        for ident, copies in holders.items():
            if len(copies) < 2 and copies[0][1] == 0:
                continue
            ordered = sorted(copies, key=lambda copy: keys.get(copy[0]) or NO_KEY)
            for index, (file_id, dup) in enumerate(ordered):
                if dup != (1 if index else 0):
                    changes.append((1 if index else 0, file_id, ident))
    conn.executemany(f"UPDATE {table} SET dup=? WHERE file_id=? AND {column}=?", changes)


def write(conn, lines, keys):
    """Store the rows of `lines`; the number of rows written."""
    file_id = lines.file_id
    messages = [(file_id, mid, lines.session, rec.pop("agent_id"), *[rec[col] for col in MSG_COLS[4:]])
                for mid, rec in lines.msgs.items()]
    conn.executemany(MESSAGE_SQL, messages)
    settle_dups(conn, "messages", "message_id", list(lines.msgs), keys)
    conn.executemany(CALL_SQL, lines.calls)
    conn.executemany(RESULT_SQL, lines.results)
    conn.executemany(MAIL_SQL, lines.mails)
    settle_dups(conn, "tool_calls", "call_id", [call[1] for call in lines.calls], keys)
    conn.executemany(END_SQL, lines.ends)
    conn.executemany(TURN_SQL, lines.turns)
    settle_dups(conn, "turns", "uuid", [turn[1] for turn in lines.turns], keys)
    conn.executemany(SYSTEM_SQL, lines.systems)
    settle_dups(conn, "system_records", "uuid", [system[1] for system in lines.systems], keys)
    conn.executemany(LOAD_SQL, lines.loads)
    settle_dups(conn, "context_loads", "uuid", [load[1] for load in lines.loads], keys)
    conn.executemany("INSERT OR IGNORE INTO session_names(session_id, ts, name, source, file_id, pos) VALUES(?,?,?,?,?,?)",
                     lines.names)
    conn.executemany("INSERT OR IGNORE INTO cost_states(session_id, ts, data, file_id, pos) VALUES(?,?,?,?,?)", lines.costs)
    conn.executemany("INSERT OR IGNORE INTO api_requests(session_id, ts, query_source, data, file_id, pos) VALUES(?,?,?,?,?,?)",
                     lines.apis)
    if lines.is_helper:
        conn.execute(HELPER_SQL, (lines.agent, lines.session, lines.first_ts, lines.last_ts, file_id))
    elif lines.first_ts or lines.names or lines.bridge or lines.parent:
        conn.execute(SESSION_SQL, (lines.session, lines.project(lines.cwd), lines.cwd, lines.title, lines.kind,
                                   lines.entrypoint, lines.parent, lines.first_ts, lines.last_ts, lines.bridge, file_id))
    return (len(messages) + len(lines.calls) + len(lines.results) + len(lines.turns) + len(lines.systems)
            + len(lines.loads) + len(lines.names) + len(lines.costs) + len(lines.apis))


def stands(name, given):
    """The `stands` column of a call from its tool name and input: 1 or 0 for a background shell call, else None."""
    if name not in SHELLS or not given.get("run_in_background"):
        return None
    return int(standing_runs.stands(given.get("command"), given.get("description")))


def fill_stands(conn):
    """Judge once the background shell calls stored before the column `stands`, from their transcript lines. A call whose
    line is gone counts as work (0)."""
    if conn.execute("SELECT 1 FROM derive_state WHERE name='stands_filled'").fetchone():
        return
    calls = {}
    for path, pos, file_id, call_id in conn.execute(
            "SELECT f.path, t.pos, t.file_id, t.call_id FROM tool_calls t JOIN files f ON f.id = t.file_id "
            "WHERE t.background = 1 AND t.stands IS NULL AND t.tool IN ('Bash', 'PowerShell')"):
        calls.setdefault(path, []).append((pos, file_id, call_id))
    found = []
    for path, wanted in calls.items():
        try:
            with open(path, "rb") as handle:
                found += [(stands_at(handle, pos, call_id), file_id, call_id) for pos, file_id, call_id in wanted]
        except OSError:
            found += [(0, file_id, call_id) for _, file_id, call_id in wanted]
    conn.executemany("UPDATE tool_calls SET stands=? WHERE file_id=? AND call_id=?", found)
    conn.execute("INSERT INTO derive_state(name, value) VALUES('stands_filled', ?)", (db.now(),))


def stands_at(handle, pos, call_id):
    """`stands` of the call on the transcript line at the byte offset `pos`; 0 when the line does not hold it."""
    handle.seek(pos or 0)
    try:
        content = json.loads(handle.readline())["message"]["content"]
        given = next(block for block in content if block.get("id") == call_id)
        return stands(given["name"], given["input"]) or 0
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return 0


def import_file(conn, path, root, keys, projects):
    """Import the new lines of one transcript; the number of rows written (0 when nothing is new)."""
    folder, session, agent, kind = label(path, root)
    got = db.read_new(conn, path, kind, folder, session)
    if got is None:
        return 0
    row, found, finish = got
    if db.rewritten_file(row, path):  # rewritten or truncated (even to no complete line yet): its old rows stay under a renamed files row
        conn.execute("UPDATE files SET path=path || '#' || COALESCE(head, '') || '-' || COALESCE(imported_at, '') WHERE id=?",
                     (row["id"],))
        keys[row["id"]] = sort_key(conn.execute("SELECT path FROM files WHERE id=?", (row["id"],)).fetchone()[0])
        got = db.read_new(conn, path, kind, folder, session)
        if got is None:
            return 0
        row, found, finish = got
    file_id = row["id"]
    keys[file_id] = sort_key(row["path"])
    lines = Lines(file_id, session, agent, kind == "subagent", projects)
    for pos, raw in found:
        lines.feed(pos, raw)
    count = write(conn, lines, keys)
    conn.execute("UPDATE files SET repo=?, cwd=COALESCE(cwd, ?), agent_id=?, bad_lines=? + ? WHERE id=?",
                 (repo_name(folder), lines.cwd, agent or None, row["bad_lines"], lines.bad, file_id))
    finish()
    return count


def import_meta(conn, path, root):
    """A helper's `agent-<id>.meta.json` into `helpers` (the run's type, launching call, model, depth, state)."""
    folder, session, agent, _ = label(path.with_name(path.name.removesuffix(".meta.json") + ".jsonl"), root)
    got = db.changed(conn, path, "subagent-meta", folder, session)
    if got is None:
        return 0
    row, text, finish = got
    try:
        meta = json.loads(text)
    except ValueError:
        meta = None
    if isinstance(meta, dict):
        description = meta.get("description") if isinstance(meta.get("description"), str) else None
        conn.execute(
            "INSERT INTO helpers(agent_id, session_id, type, call_id, model, effort, depth, description_chars, "
            "description_hash, finished, built_in, request_shape, picked_effort_model, non_interactive, meta_file_id) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(agent_id, session_id) DO UPDATE SET type=excluded.type, "
            "call_id=excluded.call_id, model=excluded.model, effort=excluded.effort, depth=excluded.depth, "
            "description_chars=excluded.description_chars, description_hash=excluded.description_hash, "
            "finished=excluded.finished, built_in=excluded.built_in, request_shape=excluded.request_shape, "
            "picked_effort_model=excluded.picked_effort_model, non_interactive=excluded.non_interactive, "
            "meta_file_id=excluded.meta_file_id",
            (agent, session, str_or_none(meta.get("agentType")), str_or_none(meta.get("toolUseId")),
             str_or_none(meta.get("model")), str_or_none(meta.get("effort")), meta.get("spawnDepth"),
             len(description) if description is not None else None, db.short_hash(description) if description else None,
             flag(meta.get("finished")), flag(meta.get("isBuiltIn")), str_or_none(meta.get("requestShape")),
             str_or_none(meta.get("pickedEffortModel")), flag(meta.get("requestNonInteractive")), row["id"]))
    finish()
    return 1 if isinstance(meta, dict) else 0


def str_or_none(value):
    return value if isinstance(value, str) else None


def flag(value):
    return None if value is None else 1 if value else 0


def import_all(conn, deadline=None):
    """Import every new transcript line; `(rows written, [failure lines])`. Never raises. Stops between two files once
    `time.monotonic()` is past `deadline`; the next run goes on."""
    errors = []
    root = db.claude_dir() / "projects"
    rows = 0
    saved = conn.isolation_level
    try:
        if not root.is_dir():
            return 0, errors
        conn.commit()
        conn.isolation_level = None  # explicit transactions: one savepoint per file inside a batch
        rows = run(conn, root, deadline, errors)
        conn.execute("BEGIN")
        fill_stands(conn)
    except Exception as exc:  # the importer never breaks its caller
        errors.append(f"transcripts: {type(exc).__name__}: {str(exc)[:200]}")
    finally:
        try:
            if conn.in_transaction:
                conn.commit()
        except sqlite3.Error as exc:
            errors.append(f"transcripts: commit failed: {str(exc)[:200]}")
        conn.isolation_level = saved
    return rows, errors


def run(conn, root, deadline, errors):
    paths = sorted(root.rglob("*.jsonl"), key=sort_key)
    metas = sorted(path for path in root.rglob("*.meta.json") if "subagents" in path.parts)
    keys = {file_id: sort_key(path) for file_id, path in conn.execute("SELECT id, path FROM files")}
    projects = {}
    rows = since_commit = files = 0
    conn.execute("BEGIN")
    for path, is_meta in [(path, False) for path in paths] + [(path, True) for path in metas]:
        if deadline is not None and time.monotonic() > deadline:
            break
        conn.execute("SAVEPOINT file")
        try:
            count = import_meta(conn, path, root) if is_meta else import_file(conn, path, root, keys, projects)
            conn.execute("RELEASE file")
        except Exception as exc:  # a failing file is rolled back, marked and reported
            conn.execute("ROLLBACK TO file")
            conn.execute("RELEASE file")
            message = f"{type(exc).__name__}: {str(exc)[:200]}"
            errors.append(f"{path.name}: {message}")
            kind = "subagent-meta" if is_meta else label(path, root)[3]
            db.mark(conn, db.file_row(conn, path, kind)["id"], error=message)
            count = 0
        rows += count
        since_commit += count
        files += 1
        if since_commit >= COMMIT_ROWS or files >= COMMIT_FILES:
            conn.execute("COMMIT")
            conn.execute("BEGIN")
            since_commit = files = 0
    conn.execute("COMMIT")
    return rows
