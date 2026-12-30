"""One switch for everything that starts a paid Claude turn by itself on this PC (docs/features/stop-everything-automatic.md).

    dev-kit-autostart stop [--until "HH:MM" | "YYYY-MM-DD HH:MM"] [--keep "<session>"]... [--dry-run]
    dev-kit-autostart start [--dry-run]
    dev-kit-autostart keep "<session>"
    dev-kit-autostart list
    dev-kit-autostart check
    dev-kit-autostart expire       (the Watcher, each round while a stop whose end has passed is still on disk)
    dev-kit-autostart save | super | helpers | leads | finish | tick       (the two saving modes: saving_modes.py)

`stop` writes one file, `<root>/autostart-stop.json` = {"since": <epoch s>, "until": <epoch s or null>, "keep": [names],
"mode": "stop" | "saving" | "super", "restarts": <epoch s of his yes to restart the leads in the saving mode>}; no or an unknown mode is the full stop, so a reader that knows no modes only stops more.
The modes (docs/features/save-the-weekly-limit.md): `saving` stops the costly automatic starts, and work goes on; `super`
leaves only the sessions of `keep`.
`start` removes it. `<root>` is env DEV_KIT_STATE_DIR if set, else `~/.claude/dev-kit`. The file is the whole switch: every
starter looks at it right before it starts something (`stopped`; pc-kit's `scripts/autostart-lib.ps1` and rules-kit's
`retro.py` read it by the same rule), so it also holds after a PC restart. A stop whose `until` passed counts as over at
once, whoever reads it. A file that cannot be read counts as a stop with no end: a broken switch must not spend.

keep: sessions that must stay reachable for the owner (`kept`: a talk of his counts as one in the full stop, every session in `saving`). The Watcher brings a closed one back with no turn, and messages
between a kept session and any other still arrive. A custom compact it asks for in its own turn (`handoff save --go`) runs.
Its timers and the Watcher's messages stay off. A kept lead gets a note with each owner message (the gate hook): only what he
asks, nothing else started.

The list of starters is `autostart.json` of this plugin; `tools/lint.py` refuses a start call it does not name.
`list` shows each with its state now, and what only this PC knows: timers set in live sessions, the projects' schedules,
Windows tasks and logon entries that name Claude. Exit 0. `check` prints the same list, then whether the Watcher has seen
the stop, then every automatic turn that began after it (the transcripts' `turnOrigin`, script prompts, the Watcher's log).
Exit 0 when nothing got through, 1 otherwise. No model call anywhere.

Messages the gate hook (`hooks/autostart-gate.py`) held back are kept in `<root>/autostart-held.jsonl`; after the stop the
hook shows them to their session at its next message, and `start` names those sessions.
For tests: env AUTOSTART_CLAUDE_DIR (in place of `~/.claude`) and AUTOSTART_WINDOWS_FILE (a JSON list in place of Windows).
"""
import argparse
import base64
import contextlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's own folder out
import compact_pause  # noqa: E402
import session_titles  # noqa: E402

PLUGIN = Path(__file__).resolve().parents[1]
STOP_FILE = "autostart-stop.json"
HELD_FILE = "autostart-held.jsonl"
CLOSED_FILE = "autostart-closed.json"  # [{"short", "id", "name", "at"}]: what the Watcher closed for a mode and brings back after it
FULL, SAVING, SUPER = "stop", "saving", "super"
CREATE_NO_WINDOW = 0x08000000
SEEN_WAIT_S = 180  # the Watcher's round is about 1 min
LOG_LINES = 20000
KINDS = {"scheduled": "таймер", "peer": "повідомлення іншої сесії", "system": "системний запуск",
         "host_synthetic": "запуск самого Claude"}
FROM_NAME = re.compile(r'from-name="([^"]*)"')
PEER_BODY = re.compile(r"<cross-session-message[^>]*>\s*")
STANDS = re.compile(r"ВІДПОВІДЬ\b|(?:ПИТАННЯ|ЗАСТРЯГ) терміново\b")
# In the saving mode: finished work to merge, a question, a stuck session, an answer or an order a session waits for.
STANDS_SAVING = re.compile(r"(?:ВІДПОВІДЬ|ПИТАННЯ|ЗАСТРЯГ|ГОТОВО|ВКАЗІВКА|ВЛАСНИК ВІДПОВІВ)\b|ДО ВІДОМА\W+Частина готова")
WAKES_NOBODY = ("The owner's token-saving stop stands: this message starts no turn of the receiver, it is shown there with the "
                "owner's next message. Do not send it again and do not wait for a reply; go on, or end your turn.")
# The first prompts scripts send: the transcript calls them typed by a human.
SCRIPT_PROMPT = re.compile(r"^(resume: you are still|/dev-kit:project-lead\s+(restart:|handoff:)"
                           r"|/dev-kit:maintain-project-docs weekly|/rules-kit:retro"
                           r"|/continue-work-in-another-context load )")
COMMAND = re.compile(r"<command-name>(.*?)</command-name>.*?(?:<command-args>(.*?)</command-args>|$)", re.S)
# The Watcher's messages a kept session still gets: its idle move ask, and the one on a failed move (hooks/autostart-gate.py).
COMPACT_ASK = re.compile(r"\[EVT-[^\]]*\] Watcher:\s*(?:MOVE idle:|The compact of your pause did not happen)")
CLOSE_ASK = re.compile(r"\[EVT-[^\]]*\] Watcher:\s*MOVE close:")  # the compact of a session a mode is about to close
EVENT = re.compile(r"\[EVT-[^\]]*\] Watcher:")
PUSH_ASK = re.compile(r"\[EVT-[^\]]*\] Watcher: phone push request")
# Event lines that wake nobody in the saving mode; a message of only these is a leak (`turn_allowed`).
OFF_LINE = re.compile(r"(?:retro due: (?!critical)|schedule|restart requested:)")
ASIDE = re.compile(r"Act on these lines |This turn: |</?cross-session-message")  # no event (watch-servers.ps1, Get-WakeText)
LIMIT_BACK = "I hit my usage limit while you were working, but it has reset now."  # the Claude app goes on by itself
LOAD_PROMPT = re.compile(r"^(/dev-kit:project-lead\s+handoff:|/continue-work-in-another-context load )")
RESTART_PROMPT = re.compile(r"^/dev-kit:project-lead\s+restart:")
LOG_TURN = re.compile(r"^\S+ (WAKE-SENT|SCHEDULE-WAKE|LIMIT-RESUME|ERROR-RESUME|MOVE|RESTART-LEAD|STARTED|RESUMED) (.*)$")
FOREIGN = re.compile(r"\bclaude(\.exe|\.cmd)?\b|pc-kit|dev-kit", re.I)
KNOWN_TASK, KNOWN_LINK = "pc-kit watcher guard", "pc-kit - project servers.lnk"


def root():
    base = os.environ.get("DEV_KIT_STATE_DIR")
    return Path(base) if base else Path.home() / ".claude" / "dev-kit"


def claude_home():
    return Path(os.environ.get("AUTOSTART_CLAUDE_DIR") or Path.home() / ".claude")


def current(now=None, folder=None):
    """The stop that stands now ({"since", "until", "keep"}), or None."""
    path = Path(folder or root()) / STOP_FILE
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return {"since": 0.0, "until": None, "keep": [], "mode": FULL}
    try:
        data = json.loads(text)
        until = data.get("until")
        until = None if until is None else float(until)
        stop = {"since": float(data.get("since") or 0), "until": until, "keep": [str(n) for n in data.get("keep") or []],
                "mode": data.get("mode") if data.get("mode") in (SAVING, SUPER) else FULL}
        if data.get("restarts"):
            stop["restarts"] = float(data["restarts"])
    except (ValueError, TypeError, AttributeError):
        return {"since": 0.0, "until": None, "keep": [], "mode": FULL}
    return None if until is not None and until <= (time.time() if now is None else now) else stop


def stopped(now=None, folder=None):
    return current(now, folder) is not None


def mode(now=None, folder=None):
    """FULL, SAVING or SUPER, or "" when nothing is stopped."""
    stop = current(now, folder)
    return stop["mode"] if stop else ""


def started_names():
    """The names of the sessions PC Service started for the owner (pc-kit's `started` folder)."""
    names = set()
    for path in (claude_home() / "pc-kit" / "started").glob("*"):
        with contextlib.suppress(OSError, ValueError):
            names.add(session_titles.bare(path.read_text(encoding="utf-8-sig")))
    return names


def kept(name, stop):
    """Whether the session stays reachable: in the saving mode each one, else one the stop names (a mark before its name
    aside), and in the full stop also one the owner talks in, opened during it too."""
    own = session_titles.bare(name)
    if stop["mode"] == SAVING or own and own in {session_titles.bare(n) for n in stop["keep"]}:
        return True
    return bool(own) and stop["mode"] == FULL and (own.startswith(session_titles.TALK_PREFIXES) or own in started_names())


def cannot_wait(body, mode=FULL):
    """'owner' for a message with the owner's own request (a `ДОРУЧЕННЯ`, or «На прохання власника»; messages.md) or his yes
    to close a talk (`ЗАКРИТО`), 'work' for one that work stands on (an answer, an urgent question or a stuck session; in the
    saving mode STANDS_SAVING, in the super one none), else '': it waits for the receiver's next turn."""
    body = body.lstrip()
    if body.startswith("ДОРУЧЕННЯ") or "На прохання власника" in body[:300] or (mode != SUPER and re.match(r"ЗАКРИТО\b", body)):
        return "owner"
    if mode == SUPER:
        return ""
    return "work" if (STANDS_SAVING if mode == SAVING else STANDS).match(body) else ""


def wakes_nobody(text, now=None):
    """Whether a letter with this text starts no turn of its receiver now."""
    now_mode = mode(now)
    return bool(now_mode) and not (now_mode == SAVING and cannot_wait(text, SAVING))


def peer_allowed(receiver, text, stop):
    """Whether another session's message may start a turn during a stop: it carries the owner's own request, or work stands
    on it (`cannot_wait`) and, in the full stop, one end of it is a session he named (a mark before its name aside)."""
    sender, tag = FROM_NAME.search(text[:600]), PEER_BODY.search(text[:900])
    body = text[tag.end():] if tag else text
    ends = {session_titles.bare(receiver), session_titles.bare(sender.group(1)) if sender else ""}
    why = cannot_wait(body, stop["mode"])
    return why == "owner" or (why == "work" and (stop["mode"] == SAVING or bool(
        ends & {session_titles.bare(name) for name in stop["keep"]} - {""})))


def turn_allowed(kind, name, text, stop):
    """Whether the stop lets this automatic turn of the session `name` start. kind: 'peer' (a session or a script wrote it),
    'app' (Claude itself) or 'timer'. The gate hook blocks by it and `check` looks for leaks by it."""
    if kind == "peer":
        tag = PEER_BODY.search(text[:900])
        body = (text[tag.end():] if tag else text).lstrip()
        if EVENT.match(body):
            # A compact, the phone push of a mode itself, and in the saving mode every event but the lines that are off.
            if COMPACT_ASK.match(body):
                return kept(name, stop)
            if CLOSE_ASK.match(body) or PUSH_ASK.match(body):
                return stop["mode"] != FULL
            lines = [line for line in EVENT.sub("", body, count=1).splitlines() if line.strip() and not ASIDE.match(line)]
            return stop["mode"] == SAVING and not (lines and all(
                OFF_LINE.match(line) and not (stop.get("restarts") and line.startswith("restart requested:")) for line in lines))
        if body.startswith("[SELF-PUSH]") or re.match(r"Scheduled wake \d{4}-", body):
            return False
        return peer_allowed(name, text, stop)
    return kind == "app" and stop["mode"] == SAVING and text.startswith(LIMIT_BACK)


def closed_sessions(folder=None):
    """The rows of CLOSED_FILE."""
    try:
        rows = json.loads((Path(folder or root()) / CLOSED_FILE).read_text(encoding="utf-8-sig"))
        return [r for r in (rows if isinstance(rows, list) else [rows]) if isinstance(r, dict) and r.get("short")]
    except (OSError, ValueError):
        return []


def write(stop, folder):
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder / f"{STOP_FILE}.{os.getpid()}.tmp"
    temp.write_text(json.dumps(stop, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, folder / STOP_FILE)


def parse_until(text, now):
    """The epoch time of `HH:MM` (the next one) or `YYYY-MM-DD HH:MM`, local time; ValueError when unreadable or past."""
    text = text.strip()
    here = datetime.fromtimestamp(now)
    if re.fullmatch(r"\d{1,2}:\d{2}", text):
        hour, minute = map(int, text.split(":"))
        moment = here.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if moment <= here:
            moment += timedelta(days=1)
    else:
        moment = datetime.strptime(text.replace("T", " "), "%Y-%m-%d %H:%M")
    if moment <= here:
        raise ValueError(f"the time has passed: {text}")
    return moment.timestamp()


def clock(epoch_s):
    return datetime.fromtimestamp(epoch_s).strftime("%Y-%m-%d %H:%M")


# --- Messages held by the gate hook ---------------------------------------------------------------------------------

@contextlib.contextmanager
def held_lock(folder):
    """One writer of the held file at a time: a message added while another hook rewrites the file would be lost. After
    2 s it goes on without the lock: a hook must not hang."""
    path, mine, limit = Path(folder) / f"{HELD_FILE}.lock", False, time.monotonic() + 2
    while not mine and time.monotonic() < limit:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL))
            mine = True
        except OSError:
            try:
                if time.time() - path.stat().st_mtime > 10:  # its owner was killed
                    path.unlink()
            except OSError:
                pass
            time.sleep(0.02)
    try:
        yield
    finally:
        if mine:
            try:
                path.unlink()
            except OSError:
                pass


def hold_message(session, name, kind, text, folder=None, pause=False):
    """Keep a message; returns its row. pause: the `paused_at` of the session's own pause that holds it (compact_pause.py),
    not the stop."""
    folder = Path(folder or root())
    folder.mkdir(parents=True, exist_ok=True)
    row = {"ts": time.time(), "session": session, "name": name, "kind": kind, "text": text}
    if pause:
        row["pause"] = pause
    with held_lock(folder), open(folder / HELD_FILE, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def held(folder=None):
    path = Path(folder or root()) / HELD_FILE
    try:
        lines = compact_pause.retry(lambda: path.read_text(encoding="utf-8")).splitlines()
    except OSError:
        return []
    rows = []
    for line in lines:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def take_rows(wanted, folder, stays=lambda row: None):
    """The held rows `wanted(row)` picks, removed from the file; `stays(row)` may give a row to keep there in its place."""
    if not any(wanted(r) for r in held(folder)):
        return []
    with held_lock(folder):
        rows = held(folder)
        mine = [r for r in rows if wanted(r)]
        if mine:
            temp = folder / f"{HELD_FILE}.{os.getpid()}.tmp"
            left = [stays(r) if r in mine else r for r in rows]
            temp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in left if r), encoding="utf-8")
            compact_pause.retry(lambda: os.replace(temp, folder / HELD_FILE))
    return mine


def held_for(row, session, name):
    """Whether a row is this session's, by its id or its name without marks: a `/clear` changes the id."""
    own = session_titles.bare(name)
    return row.get("session") == session or bool(own and session_titles.bare(row.get("name")) == own)


def due(row, pause_only):
    """Whether a held row may be shown now. pause_only: False: every one; True: only those of the session's own pause;
    "peers": those and the letters of other sessions (the owner's message during the stop: the session is awake anyway)."""
    return bool(row.get("pause") or not pause_only or (pause_only == "peers" and row.get("kind") == "peer"))


def take_held(session, name, folder=None, pause_only=False):
    """The messages held for this session, removed from the file. pause_only: `due`. One that a load
    prompt already got (`given`) is not given again."""
    rows = take_rows(lambda r: held_for(r, session, name) and due(r, pause_only)
                     and not (r.get("given") and compact_pause.standing(r["pause"], folder)), Path(folder or root()))
    return [r for r in rows if not r.get("given")]


def load_held(session, name, paused_at, folder=None, pause_only=False):
    """The messages for a load prompt. Those of a pause stay in the file as `given` while its marker (`paused_at`) stands: when
    the move fails after its load prompt, the next load of the same handoff gets them again. The Watcher clears the marker
    at the end of the move; then they are removed at the next look."""
    def wanted(row):
        return bool(row.get("pause") and row["pause"] == paused_at) or (
            held_for(row, session, name) and due(row, pause_only))

    def stays(row):
        return {**row, "given": True} if row.get("pause") and compact_pause.standing(row["pause"], folder) else None
    rows = take_rows(wanted, Path(folder or root()), stays)
    return [r for r in rows if not r.get("given") or r["pause"] == paused_at]


def drop_held(row, folder=None):
    """Take one kept message back out; False when it is not there any more (its session got it)."""
    return bool(take_rows(lambda r: r == row, Path(folder or root())))


# --- What this PC has ------------------------------------------------------------------------------------------------

def starters():
    return json.loads((PLUGIN / "autostart.json").read_text(encoding="utf-8"))["starters"]


def live_jobs():
    """The short ids of the sessions that run now, or None when the list cannot be read."""
    if os.environ.get("AUTOSTART_CLAUDE_DIR"):
        return None
    import sessions
    try:
        out = subprocess.run([sessions.find_claude() or "claude", "agents", "--json"], capture_output=True, timeout=30,
                             creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
        return {str(a.get("id")) for a in json.loads(out.stdout.decode("utf-8", "replace")) if a.get("pid")}
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None


def session_timers():
    """The names of the live sessions that hold a timer now (`inFlight.kinds` of the job state)."""
    names, live = set(), live_jobs()
    for path in (claude_home() / "jobs").glob("*/state.json"):
        if live is not None and path.parent.name not in live:
            continue
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            if state.get("state") != "stopped" and "session_cron" in ((state.get("inFlight") or {}).get("kinds") or []):
                names.add(session_titles.bare(state.get("name")) or path.parent.name)
        except (OSError, ValueError, AttributeError):
            continue
    return sorted(names)


def lead_paths():
    """{lead name: project folder} from pc-kit's server list, {} without pc-kit."""
    try:
        text = (PLUGIN.parent / "pc-kit" / "scripts" / "servers.psd1").read_text(encoding="utf-8-sig")
    except OSError:
        return {}
    return dict(re.findall(r"Session = '([^']+)'; Lead = \$true;[^}\n]*?Path = '([^']+)'", text))


def schedules():
    import scheduled_wakes
    rows = []
    for path in lead_paths().values():
        entries, _bad = scheduled_wakes.parse(scheduled_wakes.read_profile(path))
        rows += [f"{e.session}, щодня о {e.hour:02d}:{e.minute:02d}" for e in entries]
    return rows


WINDOWS_PROBE = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$o = @()
foreach ($t in Get-ScheduledTask) { foreach ($a in $t.Actions) { if ($a.Execute) {
  $o += @{ where = 'task'; name = $t.TaskName; on = ($t.State -ne 'Disabled'); run = "$($a.Execute) $($a.Arguments)" } } } }
$sh = New-Object -ComObject WScript.Shell
foreach ($d in [Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('CommonStartup')) {
  foreach ($f in Get-ChildItem -LiteralPath $d -File -ErrorAction SilentlyContinue) {
    $run = $f.FullName
    if ($f.Extension -eq '.lnk') { $l = $sh.CreateShortcut($f.FullName); $run = "$($l.TargetPath) $($l.Arguments)" }
    $o += @{ where = 'logon'; name = $f.Name; on = $true; run = $run } } }
foreach ($k in 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run', 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run') {
  $r = Get-ItemProperty $k -ErrorAction SilentlyContinue
  if ($r) { foreach ($p in $r.PSObject.Properties) { if ($p.Name -notlike 'PS*') {
    $o += @{ where = 'logon'; name = $p.Name; on = $true; run = [string]$p.Value } } } } }
ConvertTo-Json -InputObject $o -Compress
"""


def windows_entries():
    """The Windows tasks and logon entries as [{where, name, on, run}]; None when they cannot be read."""
    fake = os.environ.get("AUTOSTART_WINDOWS_FILE")
    try:
        if fake:
            return json.loads(Path(fake).read_text(encoding="utf-8"))
        if os.name != "nt":
            return []
        encoded = base64.b64encode(WINDOWS_PROBE.encode("utf-16-le")).decode("ascii")
        out = subprocess.run(["powershell.exe", "-NoProfile", "-EncodedCommand", encoded], capture_output=True,
                             timeout=60, creationflags=CREATE_NO_WINDOW)
        return json.loads(out.stdout.decode("utf-8", "replace"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def foreign(entries):
    """The Windows entries that name Claude or our plugins and are not in the list of starters."""
    return [e for e in entries if e.get("on") and e.get("name") not in (KNOWN_TASK, KNOWN_LINK)
            and FOREIGN.search(re.sub(r"[\\/]\.claude[\\/]", "/", str(e.get("run") or "")))]


HEADS = {FULL: "ЗУПИНЕНО", SAVING: "РЕЖИМ ЕКОНОМІЇ", SUPER: "РЕЖИМ СУПЕРЕКОНОМІЇ"}


def show_list(stop, out):
    """Print the list; returns the problems (an entry the list does not know, or one that cannot be read)."""
    problems = []
    if stop:
        until = f"до {clock(stop['until'])}" if stop["until"] else "доки не скажеш «увімкни»"
        print(f"{HEADS[stop['mode']]} з {clock(stop['since'])}, {until}", file=out)
        if stop["keep"]:
            print(f"Лишаються на зв'язку: {', '.join(stop['keep'])}", file=out)
    else:
        print("УВІМКНЕНО: усе автоматичне працює", file=out)
    print("", file=out)
    entries = windows_entries()
    names = {e.get("name") for e in entries or [] if e.get("on")}
    needs = {"watcher-guard": KNOWN_TASK, "logon": KNOWN_LINK}
    details = {"session-timers": session_timers, "watcher-messages": schedules}
    for item in starters():
        if item["kind"] == "auto":
            part = item.get(stop["mode"]) if stop else None  # `saving`, `super` of the list: what goes on in that mode
            mark = "увімкнено" if not stop else f"лише: {part}" if part else "вимкнено"
        else:
            mark = "без витрат" if item["kind"] == "calm" else "лише на твоє слово"
        if entries is not None and not stop and item["id"] in needs and needs[item["id"]] not in names:
            mark = "НЕ ВСТАНОВЛЕНО"
        print(f"[{mark}] {item['title']} ({item['when']})", file=out)
        for row in details[item["id"]]() if item["id"] in details else []:
            print(f"    - {row}", file=out)
    print("[не видно звідси] Хмарні завдання акаунта (RemoteTrigger list)", file=out)
    if entries is None:
        problems.append("не прочитано завдання й автозапуск Windows")
    problems += [f"невідомий автозапуск Windows: {entry['name']}" for entry in foreign(entries or [])]
    return problems


# --- Turns after the stop ---------------------------------------------------------------------------------------------

def epoch(text):
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def prompt_text(entry):
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return ""
        content = " ".join(str(b.get("text") or "") for b in content if isinstance(b, dict))
    text = str(content or "").strip()
    command = COMMAND.search(text)
    return f"{command.group(1).strip()} {(command.group(2) or '').strip()}".strip() if command else text


def turns_since(since, stop):
    """(automatic turns, count of helper or command ends, count of allowed messages: `turn_allowed`, count of
    the kept sessions' custom compacts) after `since`:
    turns [(epoch, session name, kind, text)]."""
    turns, ends, allowed, compacts = [], 0, 0, 0
    for path in (claude_home() / "projects").glob("*/*.jsonl"):
        try:
            if path.stat().st_mtime < since:
                continue
            handle = open(path, encoding="utf-8", errors="replace")
        except OSError:
            continue
        name, found = "", []
        with handle:
            for line in handle:
                titled = '"custom-title"' in line or '"agent-name"' in line
                if not titled and '"turnOrigin"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if entry.get("type") in ("custom-title", "agent-name"):
                    name = session_titles.bare(entry.get("customTitle") or entry.get("agentName") or name)
                    continue
                at = epoch(entry.get("timestamp"))
                if entry.get("type") != "user" or entry.get("isSidechain") or at <= since:
                    continue
                text, origin = prompt_text(entry), entry.get("turnOrigin")
                if not text:
                    continue
                if origin == "task_notification":
                    ends += 1
                elif origin in KINDS:
                    found.append((at, KINDS[origin], text))
                elif origin == "human" and SCRIPT_PROMPT.match(text):
                    found.append((at, "запуск скриптом", text))
        for at, kind, text in found:
            source = {KINDS["peer"]: "peer", KINDS["host_synthetic"]: "app"}.get(kind, "timer")
            if turn_allowed(source, name, text, stop):
                allowed += 1
            elif stop.get("restarts") and RESTART_PROMPT.match(text):
                allowed += 1
            elif LOAD_PROMPT.match(text) and kept(name, stop):
                compacts += 1
            else:
                turns.append((at, name or path.stem, kind, " ".join(text.split())[:100]))
    return sorted(turns), ends, allowed, compacts


def watcher_log(since):
    """(whether the Watcher logged the stop, its log lines of messages, moves and lead starts after `since`)."""
    path = claude_home() / "pc-kit" / "logs" / "servers.log"
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return False, []
    seen, rows = False, []
    for line in lines[-LOG_LINES:]:
        try:
            at = datetime.fromisoformat(line.split(" ", 1)[0]).timestamp()
        except ValueError:
            continue
        if at < int(since):
            continue
        if " STOP-ALL on" in line:
            seen = True
        match = LOG_TURN.match(line)
        if match and at > since and not match.group(2).startswith("PC Service") and "no turn" not in line:
            rows.append((at, "Watcher", match.group(1), match.group(2)[:100]))
    return seen, rows


def check(out, now=None):
    now = time.time() if now is None else now
    stop = current(now)
    problems = show_list(stop, out)
    print("", file=out)
    if not stop:
        print("Стопу немає: перевіряти нема чого.", file=out)
        return 1
    seen, rows = watcher_log(stop["since"])
    if not seen and now - stop["since"] >= SEEN_WAIT_S:
        problems.append("Watcher не підтвердив стоп: він не працює або на старому коді")
    elif not seen:
        print("Watcher ще не підтвердив стоп (до 3 хв): повтори перевірку.", file=out)
    turns, ends, allowed, compacts = turns_since(stop["since"], stop)
    # What the Watcher may send or move in this mode is judged by the turns in the sessions' own transcripts above.
    rows = [r for r in rows if not (r[2] in ("MOVE", "WAKE-SENT") and (stop["mode"] != FULL or r[3].startswith(
        tuple(f"{n} " for n in stop["keep"])) or r[3].startswith(session_titles.TALK_PREFIXES)))
            and not (stop["mode"] == SAVING and r[2] in ("LIMIT-RESUME", "ERROR-RESUME", "STARTED", "RESUMED"))]
    turns = sorted(turns + rows)
    for at, name, kind, text in turns:
        print(f"ПРОЙШЛО ПІСЛЯ СТОПУ: {clock(at)} | {name} | {kind} | {text}", file=out)
    if ends:
        print(f"Робота, що вже йшла, завершила фонових кроків: {ends}", file=out)
    if allowed:
        print(f"Дозволених повідомлень (твої прохання і сесії на зв'язку): {allowed}", file=out)
    if compacts:
        print(f"Кастомних компактів у сесіях на зв'язку: {compacts}", file=out)
    blocked = len([r for r in held() if r.get("ts", 0) >= stop["since"] and not r.get("pause")])
    if blocked:
        print(f"Затримано на вході повідомлень і таймерів: {blocked}", file=out)
    for problem in problems:
        print(f"ПРОБЛЕМА: {problem}", file=out)
    if not turns and not problems and seen:
        print("ПЕРЕВІРЕНО: після стопу жоден автоматичний хід не пройшов.", file=out)
        return 0
    return 1


# --- Commands ---------------------------------------------------------------------------------------------------------

def unknown_names(names):
    """Of `names`, those the Watcher cannot bring back: no lead, no active task session, no scheduled session and none PC
    Service started (the names in pc-kit's `started` folder)."""
    import scheduled_wakes
    known = set(lead_paths()) | {"PC Service"} | started_names()
    for path in lead_paths().values():
        known |= {e.session for e in scheduled_wakes.parse(scheduled_wakes.read_profile(path))[0]}
    for path in root().glob("*/sessions.json"):
        try:
            records = json.loads(path.read_text(encoding="utf-8-sig"))
            known |= {str(r.get("name")) for r in records if r.get("status") == "active"}
        except (OSError, ValueError, AttributeError):
            continue
    return [n for n in names if n not in known]


def do_stop(until, keep, dry, out, now=None):
    now = time.time() if now is None else now
    try:
        end = parse_until(until, now) if until else None
    except ValueError as error:
        print(f"dev-kit-autostart: --until: {error}", file=sys.stderr)
        return 2
    old = current(now) or {}
    same = old.get("mode") == FULL  # over a saving mode the full stop begins anew
    stop = {"since": (old.get("since") if same else 0) or now, "mode": FULL, "until": end if until else old.get("until"),
            "keep": list(dict.fromkeys(old.get("keep", []) + keep))}
    if not until and not keep:
        stop["until"] = None  # a plain «вимкни все» over a timed stop has no end
    if dry:
        print("ПРОБА, нічого не змінено. Було б:", file=out)
    else:
        write(stop, root())
    for problem in show_list(stop, out):
        print(f"ПРОБЛЕМА: {problem}", file=out)
    for name in unknown_names(stop["keep"]):
        print(f"УВАГА: «{name}» не керівник, не активна сесія керівника, не сесія розкладу і не запущена PC Service: якщо Claude її закриє, вона сама не підніметься",
              file=out)
    return 0


def do_start(dry, out, why=""):
    path = root() / STOP_FILE
    if not path.exists():
        print("Стопу немає: усе вже увімкнено.", file=out)
        return 0
    if dry:
        print("ПРОБА: стоп було б знято.", file=out)
        return 0
    path.unlink(missing_ok=True)
    print(f"УВІМКНЕНО{why}: Watcher сам підніме закриті сесії за кілька хвилин.", file=out)
    names = sorted({str(r.get("name") or r.get("session")) for r in held() if not r.get("pause")})
    if names:
        print(f"Під час стопу затримано повідомлення для: {', '.join(names)}. Кожна сесія побачить їх у своєму "
              "наступному ході.", file=out)
    return 0


def do_expire(out, now=None):
    if not (root() / STOP_FILE).exists() or current(now):
        return 0
    return do_start(False, out, " за часом")


def main(argv=None):
    import saving_modes  # it imports this module
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    out = sys.stdout
    parser = argparse.ArgumentParser(prog="dev-kit-autostart", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    stop = sub.add_parser("stop", help="switch every automatic start off (again: --keep adds names, --until changes the end, neither drops the end)")
    stop.add_argument("--until", default="", help="local time it comes back by itself: HH:MM or 'YYYY-MM-DD HH:MM'")
    stop.add_argument("--keep", action="append", default=[], help="a session that stays reachable (may repeat)")
    start = sub.add_parser("start", help="switch it all back on")
    for command in (stop, start):
        command.add_argument("--dry-run", action="store_true")
    keep = sub.add_parser("keep", help="keep one more session reachable during the stop")
    keep.add_argument("name")
    keep.add_argument("--new", action="store_true", help="a session that is just being started (pc-memory)")
    sub.add_parser("list", help="every starter and whether it is on")
    sub.add_parser("check", help="the list, and every automatic turn that came after the stop")
    sub.add_parser("expire", help="end a stop whose time has passed (the Watcher)")
    saving_modes.add_commands(sub)
    args = parser.parse_args(argv)
    if args.command in saving_modes.COMMANDS:
        return saving_modes.run(args, out)
    if args.command == "stop":
        return do_stop(args.until, args.keep, args.dry_run, out)
    if args.command == "start":
        if not args.dry_run:
            saving_modes.note_off()
        return do_start(args.dry_run, out)
    if args.command == "keep":
        stop = current()
        if not stop or stop["mode"] == SAVING:
            print("Стопу немає: нічого тримати." if not stop else "У режимі економії сесії й так на зв'язку.", file=out)
            return 1
        if stop["mode"] == SUPER:
            return saving_modes.keep_one(args.name, stop, out, args.new)
        return do_stop("", [args.name], False, out)
    if args.command == "check":
        return check(out)
    if args.command == "expire":
        return do_expire(out)
    for problem in show_list(current(), out):
        print(f"ПРОБЛЕМА: {problem}", file=out)
    return 0


if __name__ == "__main__":
    sys.modules.setdefault("autostart", sys.modules["__main__"])  # saving_modes.py works on this very module
    sys.exit(main())
