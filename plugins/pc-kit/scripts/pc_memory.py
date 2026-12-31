"""pc-memory: one place on the PC that decides who gets memory (docs/features/share-pc-memory-between-projects.md).

Every heavy start by an agent asks here first: a session of a Lead, a session the Watcher brings back, a project's heavy
program (Unity, a local app). Enough memory stays free after the start: it goes. Not enough: it waits in one queue. The
script decides, whoever calls it; the Watcher only runs `serve` each round. No model call.

  pc-memory session --name "M: x" --cwd <folder> --prompt-file <file> [--model opus] [--effort medium] [--arg=<claude flag>]
            [--task <text> [--task-id ..] [--reason ..] [--estimate N] [--parent ..] [--predecessor ..]]
        starts the background session now, or queues it whole and starts it later. --task: also `dev-kit-sessions add`.
  pc-memory program --program Unity [--pid <caller pid>] [--why "..."]     asked right before the program is started
  pc-memory use --program Unity [--pid <caller pid>]                       each command that uses the program
  pc-memory critical --program Unity --until HH:MM --why "..." | --off     nobody lowers or closes it until then
  pc-memory answer yes|no [--program Unity] [--until HH:MM]                the answer to an ask of this script
  pc-memory cancel --name "M: x" | status
  internal: `return` (the Watcher, before it brings a session back), `fits` (does one that waits fit now), `script-session` (start-session.ps1), `raw` (the hook
  raw-session-start.py), `serve` (one round), all with --min-free from the Watcher when it differs; `guard`, kept running by
  `serve`: looks at the free memory every second and, when it runs out, takes back memory nobody touches (no close).

Exit codes: 0 go (also after any failure of this script: it never blocks a start), 75 wait (queued, or the program is
being closed), 2 wrong arguments. A caller treats everything but 75 as «go».

State: `~/.claude/pc-kit/memory/` (env PC_MEMORY_DIR): state.json (every change under the file lock `lock`),
state.prev.json (read when state.json is broken), prompts/, uses.jsonl (one line per ended run of a program: who started
it, why, its peak), push.json (a push for the Watcher), memory.log. Free memory that stays after a start: --min-free, env
PC_MEMORY_MIN_FREE_MB, else 1536 MB (the Watcher's $MinFreeMB); 0 turns the check off.

A project declares its programs in the section `## memory` of `.claude/dev-kit.md`, one table row each:
  | Program | Size MB | Processes | In use | Lower | Close |
Processes: process names, comma separated; a process counts when its command line or path holds the project folder.
In use, Lower, Close: commands run in the project folder, `-` for none. In use: exit 0 not in use, 3 in use. Lower, Close:
exit 0 done, 3 not now (unsaved work, in use). Any other exit, or a time-out, means «in use» or «not done».
"""
import argparse
import contextlib
import csv
import ctypes
import datetime
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

WINDOWS = os.name == "nt"
NO_WINDOW = 0x08000000 if WINDOWS else 0
WAIT = 75
BACKGROUND_PREFIXES = ("Retro:", "Ретро:", "Docs:", "Документація:")  # off in the saving mode (dev-kit's autostart.json)
REFUSED = 76  # the super saving mode: a new session needs the owner's yes
SUPER_REFUSED = ("Super saving mode: a new session needs the owner's yes. Ask him one question: how many sessions, the model, the "
                 "reasoning, and why it cannot be done in this chat. After his yes: your own `pc-memory session` command with "
                 "`--approved \"<his words>\"` added (Bash tool).")
MIN_FREE_MB = 1536
SESSION_MB = 400
NEW_SESSION_MB = 1000  # a new session with the work it runs (builds, tests, their antivirus scan): 9 starts counted as 400 took 6 GB in 6 minutes
RESERVE_SEC = 180  # a start counts with its usual size until it has grown, at most this long
NEW_SESSION_SEC = 600  # a new session starts its work minutes after its process
IDLE_AFTER_SEC = 120  # a new session idle this long after its start has nothing running: its promise ends
GRANT_HOLD_SEC = 300  # memory kept for a queued program whose session was told to start it
RETURN_GONE_SEC = 300  # a bring-back the Watcher no longer asks for is dropped
PROGRAM_WAIT_SEC = 2 * 3600
STARTING_SEC = 300  # a start cut by a crash goes back to the queue after this
CLOSING_SEC = 600
UNSEEN_SEC = 600  # a granted program whose process never showed up
PUSH_AFTER_SEC = 600
PUSH_MANY = 5  # this many waiting sessions are pushed about at once, without the wait above
ASK_SEC = 600
NO_SEC = 1800  # a «no» without --until, and no answer, hold this long
YES_SEC = 900
MOVE_SEC = 180  # a session whose process went away this lately may be moving to a fresh context, so it may be at work
RETRY_SEC = 1800  # a lowering or a close is tried again after this
IN_USE_SEC = 300  # a program found in use is looked at again after this
OWNER_SEC = 1800  # «lately» for the owner
INPUT_SEC = 15
ROUND_SEC = 1200  # a longer `serve` is logged as hung
LOG_GAP_SEC = 300
STARTS_PER_ROUND = 3
START_TRIES = 3
BACK_IDLE_SEC = 20  # a session that came back and is idle this long after it holds what it will hold: its promise ends
LOW_MB = 2048  # Claude looks once a minute and closes idle sessions below about 1024; a growing program takes 1 GB in 8 s
GUARD_STEP_SEC = 1
GUARD_SETTLE_SEC = 3  # Windows gives the trimmed memory back within this time
TRIM_SESSIONS_SEC = 60  # idle sessions hold little again so soon after a trim
TRIM_PROGRAMS_SEC = 5  # a program that goes on growing: 140 MB/s took 2 GB within a pause of 20 s
TRIM_VAIN_SEC = 30  # the pause after a trim of programs that hold TRIM_VAIN_SHARE of it again GUARD_SETTLE_SEC later: they use it
TRIM_VAIN_SHARE = 0.7
GUARD_GONE_SEC = ROUND_SEC + 300  # no round began for this long: the Watcher is stopped, the guard ends
LOW_SEC = 300  # for this long after a low spell a program nobody uses is freed also with nobody waiting
RANK_OWNER, RANK_RETURN, RANK_NEW, RANK_PROGRAM = 0, 1, 2, 3
# Sessions where the owner talks, and Leads: a copy of LEAD_PREFIXES and TALK_PREFIXES of dev-kit's
# scripts/session_titles.py (no plugin imports another's code; test_pc_memory.py compares them).
OWNER_PREFIXES = ("L:", "P:", "Discuss:", "Обговорення:", "Design:", "Do:", "Interaction:")
ALONE_PREFIXES = ("M:", "C:", "Retro:", "Ретро:", "Docs:", "Документація:")  # sessions that work alone: they end by themselves, nobody writes to them later
MARK = re.compile(r"^\((?:\d+!?>?|>|Z|\?|!\?|M)\) ")  # the marks of dev-kit's session_titles.py (its MARK_RE; test_pc_memory.py compares them)
SENDER = "пам'ять ПК"
# Windows itself and the sessions: never named to the owner as something to close.
SYSTEM = {"system", "svchost", "memory compression", "dwm", "explorer", "msmpeng", "registry", "csrss", "wininit", "services",
          "lsass", "winlogon", "searchindexer", "searchhost", "startmenuexperiencehost", "system idle process", "claude",
          "node", "powershell", "python", "conhost", "bash", "git", "taskmgr", "fontdrvhost", "audiodg", "wmiprvse"}
NAMES = {"chrome": "Chrome", "vmmemwsl": "WSL (Docker)", "vmmem": "WSL (Docker)", "msedgewebview2": "Edge WebView"}


# ---- places ----

def state_dir():
    given = os.environ.get("PC_MEMORY_DIR")
    return Path(given) if given else Path.home() / ".claude" / "pc-kit" / "memory"


def log(text):
    with contextlib.suppress(OSError):
        path = state_dir() / "memory.log"
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > 1_000_000:
            os.replace(path, path.with_suffix(".old.log"))
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {text}\n")


def norm(path):
    return os.path.normcase(os.path.abspath(str(path))).replace("/", "\\").rstrip("\\") if path else ""


def project_root(folder):
    """The main checkout of `folder`: a worktree lies in `<root>/.claude/worktrees/`."""
    folder = os.path.abspath(str(folder))
    found = re.search(r"[\\/]\.claude[\\/]worktrees[\\/]", folder + os.sep, re.IGNORECASE)
    return folder[:found.start()] if found else folder


def checkout(folder):
    """The checkout `folder` lies in: the nearest folder with `.git` (a file in a worktree), else itself."""
    start = Path(os.path.abspath(str(folder)))
    return str(next((p for p in (start, *start.parents) if (p / ".git").exists()), start))


def inside(folder, root):
    folder, root = norm(folder), norm(root)
    return bool(root) and (folder == root or folder.startswith(root + "\\"))


# ---- the state, under one lock ----

EMPTY = {"queue": [], "reservations": [], "programs": [], "critical": [], "asks": [], "shortage": {}, "sizes": {},
         "seen": []}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(temp, path)
            return
        except PermissionError:  # a reader holds it for a moment
            if attempt == 4:
                raise
            time.sleep(0.05)


def load():
    folder = state_dir()
    if not (folder / "state.json").exists():
        return json.loads(json.dumps(EMPTY))
    for name in ("state.json", "state.prev.json"):
        try:
            data = json.loads((folder / name).read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("not an object")
            if name != "state.json":
                log("WARN state.json is broken, read state.prev.json")
            for key, value in EMPTY.items():
                if not isinstance(data.setdefault(key, type(value)()), type(value)):
                    raise ValueError(key)
            return data
        except (OSError, ValueError) as exc:
            log(f"WARN cannot read {name}: {exc}")
    # Both are broken: set aside, so the next start works again; this one goes through.
    with contextlib.suppress(OSError):
        os.replace(folder / "state.json", folder / f"state-broken-{int(time.time())}.json")
    raise RuntimeError("the state is unreadable")


def save(state):
    folder = state_dir()
    with contextlib.suppress(OSError):
        if (folder / "state.json").exists():
            shutil.copyfile(folder / "state.json", folder / "state.prev.json")
    write_json(folder / "state.json", state)


@contextlib.contextmanager
def file_lock(name, wait):
    """The exclusive lock file `name`; TimeoutError when another process holds it over `wait` seconds. The system frees it
    when its holder dies."""
    path = state_dir() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "a+b")
    try:
        end = time.time() + wait
        while True:
            try:
                handle.seek(0)
                if WINDOWS:
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() >= end:
                    raise TimeoutError(name)
                time.sleep(0.05)
        yield
    finally:
        handle.close()


@contextlib.contextmanager
def locked():
    """The state for a change: read, changed by the caller, written before the lock is freed."""
    with file_lock("lock", 10):
        state = load()
        yield state
        if not state["queue"]:
            state["shortage"] = {}  # nobody waits: the next wait is a new shortage, with its own push
        save(state)


# ---- the PC ----

def free_mb():
    """Free physical memory in MB, None when it cannot be read."""
    fake = os.environ.get("PC_MEMORY_TEST_FREE")
    if fake:
        return int(Path(fake).read_text().strip())
    if not WINDOWS:
        return None

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ("total", "avail", "total_page", "avail_page", "total_virtual",
                                                    "avail_virtual", "avail_extended")]
    status = Status()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return int(status.avail // 1048576)


def process_info(pid):
    """(created epoch, working set MB) of a live process, else None."""
    if not WINDOWS or not pid:
        return None
    from ctypes import wintypes
    kernel, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    handle = kernel.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:  # STILL_ACTIVE
            return None
        times = [wintypes.FILETIME() for _ in range(4)]
        kernel.GetProcessTimes(handle, *[ctypes.byref(item) for item in times])
        created = ((times[0].dwHighDateTime << 32) + times[0].dwLowDateTime) / 1e7 - 11644473600

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                (f"size{i}", ctypes.c_size_t) for i in range(8)]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        return created, counters.size1 / 1048576  # size1: WorkingSetSize
    finally:
        kernel.CloseHandle(handle)


def process_tree():
    """{pid: (parent pid, name)} of every process, read in milliseconds: `processes()` takes seconds when memory is short."""
    fake = os.environ.get("PC_MEMORY_TEST_PROCS")
    if fake or not WINDOWS:
        return {proc["pid"]: (proc["parent"], proc["name"]) for proc in (processes() or [])}
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t),
                    ("module", wintypes.DWORD), ("threads", wintypes.DWORD), ("parent", wintypes.DWORD),
                    ("priority", wintypes.LONG), ("flags", wintypes.DWORD), ("name", wintypes.WCHAR * 260)]
    kernel = ctypes.WinDLL("kernel32")
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    for call in (kernel.Process32FirstW, kernel.Process32NextW):
        call.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if not snapshot or snapshot == wintypes.HANDLE(-1).value:
        return {}
    found, entry = {}, Entry()
    entry.size = ctypes.sizeof(entry)
    try:
        more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            found[entry.pid] = (entry.parent, entry.name)
            more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)
    return found


def trim(pid):
    """Windows takes back the memory the process does not touch right now; it goes on running and gets each page back when it
    needs it. True when done."""
    fake = os.environ.get("PC_MEMORY_TEST_TRIMMED")
    if fake:
        with open(fake, "a", encoding="utf-8") as handle:
            handle.write(f"{pid}\n")
        return True
    if not WINDOWS:
        return False
    from ctypes import wintypes
    kernel, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1100, False, int(pid))  # PROCESS_SET_QUOTA, PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        return bool(psapi.EmptyWorkingSet(handle))
    finally:
        kernel.CloseHandle(handle)


def processes():
    """Every process: {pid, parent, name, path, line, mb, created}; None when the list cannot be read."""
    fake = os.environ.get("PC_MEMORY_TEST_PROCS")
    if fake:
        return json.loads(Path(fake).read_text(encoding="utf-8"))
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process | ForEach-Object { [pscustomobject]@{"
              "pid=$_.ProcessId;parent=$_.ParentProcessId;name=$_.Name;path=$_.ExecutablePath;line=$_.CommandLine;"
              "mb=[int]($_.WorkingSetSize/1MB);created=$(if($_.CreationDate){([DateTimeOffset]$_.CreationDate)"
              ".ToUnixTimeMilliseconds()/1000}else{0})} } | ConvertTo-Json -Compress")
    try:
        done = subprocess.run(["powershell.exe", "-NoProfile", "-Command", script], capture_output=True, timeout=60,
                              creationflags=NO_WINDOW)
        return json.loads(done.stdout.decode("utf-8-sig"))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        log(f"WARN cannot list the processes: {exc}")
        return None


def sessions():
    """The live Claude sessions, from `~/.claude/sessions/<pid>.json`: {pid, id, name, cwd, status, short}; None when the
    folder cannot be read. `status`: idle; busy (a turn or a helper); shell (a background command runs)."""
    folder = Path(os.environ.get("PC_MEMORY_SESSIONS_DIR") or Path.home() / ".claude" / "sessions")
    found = []
    try:
        files = list(folder.glob("*.json"))
    except OSError:
        return None
    if not folder.is_dir():
        return None
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        pid = data.get("pid") or (int(path.stem) if path.stem.isdigit() else None)
        if not pid or not (process_info(pid) or os.environ.get("PC_MEMORY_TEST_ALL_ALIVE")):
            continue
        found.append({"pid": pid, "id": str(data.get("sessionId") or ""), "name": bare(data.get("name")),
                      "cwd": str(data.get("cwd") or ""), "status": str(data.get("status") or "unknown"),
                      "short": str(data.get("jobId") or ""), "kind": str(data.get("kind") or ""),
                      "started": float(data.get("startedAt") or 0) / 1000})
    return found


def bare(name):
    """A session's name without marks, as `bare` of dev-kit's session_titles.py: a session brought back carries its app title's."""
    name = str(name or "").strip()
    while MARK.match(name):
        name = MARK.sub("", name).strip()
    return name


def me():
    """(session id, name) of the session that runs this command, ('', '') outside one."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    return sid, next((s["name"] for s in sessions() or [] if sid and s["id"] == sid), "")


def keep_seen(state, live, at):
    """Remember the live sessions: a move or a restart ends the process of a session at work for some seconds."""
    if live is None:
        return
    now = [{"short": s["short"], "id": s["id"], "name": s["name"], "cwd": s["cwd"], "at": at} for s in live]
    state["seen"] = now + [s for s in state["seen"] if at - s["at"] < MOVE_SEC and not is_live(s, live)]


def is_live(known, live):
    return any(s["id"] == known["id"] or known["short"] and s["short"] == known["short"]
               or s["name"] == known["name"] and norm(s["cwd"]) == norm(known["cwd"]) for s in live)


def working(record, live, state, at):
    """The sessions in a turn, or with a command of theirs running, that belong to the program's project by their folder, and
    the one that used it last wherever it sits. None when that is not known: `live` is unreadable, or a session of the
    project was there a moment ago and is not now."""
    def of_project(session):
        return not session["cwd"] or inside(session["cwd"], record["project"]) or session["id"] == (record.get("last_session") or None)
    if live is None or any(at - s["at"] < MOVE_SEC and of_project(s) and not is_live(s, live) for s in state["seen"]):
        return None
    return [s for s in live if s["status"] != "idle" and of_project(s)]


def on_hold():
    """Whether the Watcher is on hold: then nothing at all is started."""
    return (state_dir().parent / "hold").exists()


def stop_mode():
    """The owner's switch (dev-kit's autostart.py): "stop", "saving", "super", or "" when none stands."""
    base = Path(os.environ.get("DEV_KIT_STATE_DIR") or Path.home() / ".claude" / "dev-kit")
    try:
        stop = json.loads((base / "autostart-stop.json").read_text(encoding="utf-8-sig"))
        if stop.get("until") and float(stop["until"]) <= time.time():
            return ""
        return stop.get("mode") if stop.get("mode") in ("saving", "super") else "stop"
    except FileNotFoundError:
        return ""
    except (OSError, ValueError, TypeError, AttributeError):
        return "stop"  # a stop that cannot be read still stands


def stopped():
    """True while the Watcher is on hold, or the owner's full stop or super saving mode stands: nothing is started or freed
    then. In the saving mode the sessions already asked for still start."""
    return on_hold() or stop_mode() in ("stop", "super")


def process_name(name):
    return re.sub(r"\.exe$", "", name or "", flags=re.IGNORECASE).lower()


def owner_fronts(at):
    """({process name: when} of the windows the owner used lately, why the PC log cannot tell or ""). The PC logger (MyPC,
    docs/pc-logger.md) writes the active window's process and the seconds since the last input every 10 s."""
    folder = Path(os.environ.get("PC_MEMORY_PCLOGS") or Path.home() / "PCLogs")
    used, last = {}, at - OWNER_SEC
    days = {f"{datetime.datetime.fromtimestamp(stamp):%Y-%m-%d}" for stamp in (last, at)}
    for day in sorted(days):
        try:
            with open(folder / f"pc-{day}.csv", encoding="utf-8-sig", newline="") as handle:
                for row in csv.DictReader(handle):
                    try:
                        stamp = datetime.datetime.strptime(row["Time"], "%Y-%m-%d %H:%M:%S").timestamp()
                        idle = float(row["IdleSec"] or 0)
                    except (KeyError, TypeError, ValueError):
                        continue
                    if stamp < at - OWNER_SEC or stamp > at + 60:
                        continue
                    if stamp - last > LOG_GAP_SEC:
                        return used, "the PC log has a gap"
                    last = max(last, stamp)
                    if idle <= INPUT_SEC:
                        used[str(row.get("Foreground") or "").lower()] = stamp
        except OSError:
            continue
    return used, "" if at - last <= LOG_GAP_SEC else "the PC log is not fresh"


def owner_used(names, at):
    """Why the owner counts as using a program with these process names: '' when he does not."""
    used, unknown = owner_fronts(at)
    stamps = [used[name] for name in map(process_name, names) if name in used]
    return f"the owner used it at {clock(max(stamps))}" if stamps else unknown


def run(command, folder, seconds):
    """Exit code and output of a declared command; code None on a time-out (its processes are stopped) or no start."""
    return execute(command, folder, seconds, shell=True, tree=True)


def execute(command, folder, seconds, shell=False, tree=False):
    """Exit code and output. The output goes to a file, not a pipe: a child that outlives the command and holds a pipe open would
    block the wait. On a time-out the command is stopped, with `tree` its children too (never for `claude`: Claude's own service,
    which holds every session, may be among them)."""
    with tempfile.TemporaryFile() as sink:
        try:
            proc = subprocess.Popen(command, shell=shell, cwd=folder, stdin=subprocess.DEVNULL, stdout=sink,
                                    stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        except OSError as exc:
            return None, str(exc)
        try:
            code = proc.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            if tree and WINDOWS:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
            else:
                proc.kill()
            return None, f"no end in {seconds} s"
        sink.seek(0)
        return code, sink.read().decode("utf-8", "replace").strip()


# ---- what a project declares ----

def declared(folder):
    """{program lower-case: {name, size, processes, in_use, lower, close}} of the `## memory` table of the project."""
    try:
        text = (Path(folder) / ".claude" / "dev-kit.md").read_text(encoding="utf-8-sig")
    except OSError:
        return {}
    section = re.search(r"^##\s+memory\s*$(.*?)(?=^##\s|\Z)", text, re.MULTILINE | re.DOTALL)
    found = {}
    for line in (section.group(1).splitlines() if section else []):
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip().replace("\\|", "|").strip("`").strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) < 6 or not cells[1].isdigit():
            continue  # the head, the rule under it, or a broken row
        cells = ["" if cell == "-" else cell for cell in cells]
        found[cells[0].lower()] = {"name": cells[0], "size": int(cells[1]),
                                   "processes": [p.strip() for p in cells[2].split(",") if p.strip()],
                                   "in_use": cells[3], "lower": cells[4], "close": cells[5]}
    return found


def usual(state, key, given):
    """The usual size in MB: the given one, corrected by what past runs really held (at least 3 of them)."""
    past = state["sizes"].get(key) or []
    if len(past) < 3:
        return given
    return int(min(max(statistics.median(past), given / 2), given * 2))


def note_size(state, key, mb):
    state["sizes"][key] = ((state["sizes"].get(key) or []) + [int(mb)])[-10:]


# ---- the decision ----

def rank_of(name, owner=False):
    return RANK_OWNER if owner or bare(name).startswith(OWNER_PREFIXES) else RANK_NEW


def session_mb(state, rank):
    """What a starting session counts as. A new one works right away; a talk or one that comes back mostly waits for a message."""
    size = usual(state, "session", SESSION_MB)
    return max(size, NEW_SESSION_MB) if rank == RANK_NEW else size


def hold_sec(item):
    """How long the size of a started item stays promised."""
    return NEW_SESSION_SEC if item["kind"] == "session" and item["rank"] == RANK_NEW else RESERVE_SEC


def reserved(state, at):
    """MB promised to starts that have not grown yet; ended promises, and those of a session that is gone or idle, are dropped."""
    total, kept = 0, []
    if any(r.get("name") and not r.get("pids") for r in state["reservations"]):
        by_name = {s["name"]: s["pid"] for s in sessions() or []}
        for item in state["reservations"]:
            if item.get("name") in by_name and not item.get("pids"):
                item["pids"] = [by_name[item["name"]]]
    settled = [r for r in state["reservations"] if r.get("pids") and r.get("idle_from", at + 1) <= at < r["until"]]
    idle = {s["pid"] for s in sessions() or [] if s["status"] == "idle"} if settled else set()
    for item in state["reservations"]:
        if item["until"] <= at:
            continue
        alive = [info for info in (process_info(pid) for pid in item.get("pids") or []) if info]
        held = sum(info[1] for info in alive)
        gone = item.get("pids") and not alive and not os.environ.get("PC_MEMORY_TEST_ALL_ALIVE")
        if gone or held >= item["mb"] or item in settled and idle & set(item["pids"]):
            continue
        kept.append(item)
        total += item["mb"] - held
    state["reservations"] = kept
    return total


def reserve(state, key, mb, at, seconds=RESERVE_SEC):
    state["reservations"] = [r for r in state["reservations"] if r["key"] != key]
    state["reservations"].append({"key": key, "mb": mb, "until": at + seconds, "pids": []})
    if seconds == NEW_SESSION_SEC:
        state["reservations"][-1]["idle_from"] = at + IDLE_AFTER_SEC


def fitting(state, floor, at, asked=None):
    """The ids of the waiting items that may start now, in queue order. A small one may pass a larger one that does not
    fit yet; memory that is not known, or a floor of 0, lets everything go. Notes on each item since when it is short.
    During the owner's full stop only his talks, returns and the item `asked` for right now start, so nothing else holds a place; in the
    super saving mode in place of his talks what he said yes to (`approved`)."""
    held, his = stopped(), stop_mode() == "super"
    saving = stop_mode() == "saving"
    free = free_mb() if floor > 0 else None
    left = None if free is None else free - reserved(state, at) - floor
    found = []
    state["queue"].sort(key=lambda item: (item["rank"], item["asked"]))
    for item in state["queue"]:
        if saving and item["kind"] == "session" and bare(item["name"]).startswith(BACKGROUND_PREFIXES):
            continue  # queued before the mode; a retro or docs run waits for its end
        if item["state"] != "waiting" or (held and item["id"] != asked and item["kind"] != "return"
                                          and not (item.get("approved") if his else item["rank"] == RANK_OWNER)):
            continue
        if left is None or item["mb"] <= left:
            left = None if left is None else left - item["mb"]
            item["short"] = None
            found.append(item["id"])
        elif not item.get("short"):
            item["short"] = at
    return found


def new_item(kind, name, folder, mb, rank, at, **more):
    sid, own = me()
    return {"id": uuid.uuid4().hex[:8], "kind": kind, "name": name, "folder": folder, "project": project_root(folder),
            "mb": mb, "rank": rank, "asked": at, "seen": at, "state": "waiting", "short": None, "tries": 0,
            "session": sid, "session_name": own, "others": [], **more}


def ask_for(state, item, floor, at):
    """Queue `item` (or find it there by its key) and say whether it may start now: then it leaves the queue and its size is
    reserved. The item as it stands in the queue."""
    old = next((q for q in state["queue"] if q["key"] == item["key"]), None)
    if old:
        old["seen"] = at
        if item["session"] not in [old["session"], *(other["session"] for other in old["others"])]:
            old["others"].append({"session": item["session"], "name": item["session_name"]})
        item = old
    else:
        state["queue"].append(item)
    if item["state"] == "granted" or (item["state"] == "waiting" and item["id"] in fitting(state, floor, at, item["id"])):
        state["queue"].remove(item)
        reserve(state, item["key"], item["mb"], at, hold_sec(item))
        if item["kind"] == "return":
            state["reservations"][-1].update(name=bare(item["name"]), idle_from=at + BACK_IDLE_SEC)
        return True, item
    return False, item


def place(state, item):
    return 1 + state["queue"].index(item)


def short_line(state, item, floor):
    free = free_mb()
    return f"place {place(state, item)} in the queue, {free if free is not None else '?'} MB free, needs {item['mb'] + floor} MB"


# ---- starting a session ----

def find_claude():
    """The argv head that runs claude with a long prompt: never `claude.cmd`, which cuts a prompt at its first line end."""
    given = os.environ.get("PC_MEMORY_CLAUDE")
    if given:
        return [sys.executable, given] if given.endswith(".py") else [given]
    exe = os.environ.get("CLAUDE_CODE_EXECPATH")
    if exe and Path(exe).is_file():
        return [exe]
    found = shutil.which("claude")
    if found and found.lower().endswith((".cmd", ".ps1")) or found and WINDOWS and not found.lower().endswith(".exe"):
        real = Path(found).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        if real.is_file():
            return [str(real)]
        found = shutil.which("claude.exe")
    if not found:
        local = Path.home() / ".local" / "bin" / "claude.exe"
        found = str(local) if local.is_file() else None
    return [found] if found else None


def sessions_py():
    """dev-kit's `sessions.py`: the sibling plugin, or its newest version in the plugin cache."""
    given = os.environ.get("PC_MEMORY_SESSIONS_PY")
    if given:
        return given
    plugin = Path(__file__).resolve().parents[1]
    sibling = plugin.parent / "dev-kit" / "scripts" / "sessions.py"
    if sibling.is_file():
        return str(sibling)
    cached = list((plugin.parent.parent / "dev-kit").glob("*/scripts/sessions.py"))
    return str(max(cached, key=lambda path: path.stat().st_mtime)) if cached else None


def dev_kit(*words):
    """Run `dev-kit-sessions <words>`; (ok, output)."""
    script = sessions_py()
    if not script:
        return False, "dev-kit is not found"
    try:
        done = subprocess.run([sys.executable, "-X", "utf8", script, *words], capture_output=True, timeout=90,
                              creationflags=NO_WINDOW)
        return done.returncode == 0, (done.stdout + done.stderr).decode("utf-8", "replace").strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)


def start_now(item):
    """Start the session of an item: (ok, short id, full id, message)."""
    job = item["run"]
    if job.get("argv"):  # start-session.ps1, which pins and lists the session itself
        argv = [part.replace("{PROMPT}", job["prompt"]) for part in job["argv"]]
    else:
        claude = find_claude()
        if not claude:
            return False, "", "", "no claude command found"
        try:
            prompt = Path(job["prompt"]).read_text(encoding="utf-8-sig")
        except (OSError, ValueError) as exc:
            return False, "", "", f"its prompt cannot be read: {exc}"
        argv = [*claude, "--bg", "--name", item["name"], "--permission-mode", "bypassPermissions", "--model", job["model"],
                "--effort", job["effort"], *job["args"], "--", prompt]
    begun = time.time()
    code, said = execute(argv, item["folder"], 150)
    said = re.sub(r"\x1b\[[0-9;]*m", "", said)
    found = re.search(r"backgrounded[^0-9A-Za-z\n]+([0-9a-f]{8})\b", said)
    twin = None if found else twin_of(item, begun - 2)  # it started, and only its answer was lost
    for _ in range(20 if code is None and said.startswith("no end in") else 0):  # a slow start may show up a little later
        if twin:
            break
        time.sleep(1)
        twin = twin_of(item, begun - 2)
    if not found and not twin:
        return False, "", "", said[:500] or f"exit code {code}"
    return (True, *finish(item, found.group(1) if found else twin["short"]))


def twin_of(item, since):
    """The live session an earlier try of this item started, else None."""
    return next((s for s in sessions() or [] if s["name"] == item["name"] and norm(s["cwd"]) == norm(item["folder"])
                 and s["short"] and s["started"] > since), None)


def finish(item, short):
    """After the start: (short id, full id, message). Ties the reserved memory to the process and registers the session."""
    keep_open(item["name"])
    job, full = item["run"], ""
    for _ in range(40):  # the session writes its file a moment after the command returns
        entry = next((s for s in sessions() or [] if s["short"] == short), None)
        if entry and entry["id"]:
            full = entry["id"]
            with contextlib.suppress(Exception), locked() as state:
                for item_reserved in state["reservations"]:
                    if item_reserved["key"] == item["key"]:
                        item_reserved["pids"] = [entry["pid"]]
            break
        time.sleep(0.5)
    message = ""
    if job.get("register"):
        if full:
            ok, out = dev_kit("--project", item["folder"], "add", "--id", full, "--name", item["name"], "--worktree",
                              item["folder"], *job["register"])
            message = "registered" if ok or "already registered" in out else f"NOT registered ({out[:300]}): run dev-kit-sessions add"
        else:
            message = "NOT registered (its full id is not known yet): run dev-kit-sessions add"
    elif not job.get("argv") and not bare(item["name"]).startswith(ALONE_PREFIXES):
        message = keep_started(short, item["name"])
    return short, full, message


def keep_open(name):
    """In the super saving mode a session the owner said yes to joins the ones that stay open."""
    if stop_mode() == "super":
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            subprocess.run([sys.executable, "-X", "utf8", str(Path(sessions_py() or "").with_name("autostart.py")), "keep", "--new", name],
                           capture_output=True, timeout=60, creationflags=0x08000000 if os.name == "nt" else 0)


def keep_started(short, name):
    """Put a session no registry holds on the Watcher's list of started ones (as start-session.ps1 does): it pins them, so
    Claude does not close them while they wait, and brings a closed one back."""
    try:
        folder = state_dir().parent / "started"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / short).write_text(name, encoding="utf-8")
        return ""
    except OSError as exc:
        return f"NOT kept ({exc}): Claude may close it after 8 h of waiting"


def keep_prompt(item, prompt):
    path = state_dir() / "prompts" / f"{item['id']}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(prompt, encoding="utf-8")
    item["run"]["prompt"] = str(path)


def drop_prompt(item):
    with contextlib.suppress(OSError, KeyError, TypeError):
        Path(item["run"]["prompt"]).unlink()


def cmd_session(args):
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8-sig")
    else:
        prompt = args.prompt or ""
    if not prompt.strip():
        print("pc-memory: the prompt is empty", file=sys.stderr)
        return 2
    folder = os.path.abspath(args.cwd)
    if not os.path.isdir(folder):
        print(f"pc-memory: no folder {folder}", file=sys.stderr)
        return 2
    register = []
    if args.task:
        register = ["--task", args.task]
        for flag in ("task_id", "reason", "estimate", "parent", "predecessor"):
            if getattr(args, flag):
                register += ["--" + flag.replace("_", "-"), str(getattr(args, flag))]
    approved = bool((args.approved or "").strip())
    if stop_mode() == "super" and not approved:
        print(f"NOT started | {args.name} | {SUPER_REFUSED}")
        return 1
    job = {"model": args.model, "effort": args.effort, "args": args.arg, "register": register}
    at = time.time()
    item = new_item("session", args.name, folder, SESSION_MB, rank_of(args.name, args.owner), at, run=job,
                    key=f"session|{args.name}|{norm(folder)}", approved=approved)
    try:
        keep_prompt(item, prompt)
        with locked() as state:
            known = next((q for q in state["queue"] if q["key"] == item["key"]), None)
            if known:
                drop_prompt(item)
                print(f"queued already | {args.name} | {short_line(state, known, args.min_free)}")
                return WAIT
            item["mb"] = session_mb(state, item["rank"])
            go, item = ask_for(state, item, args.min_free, at)
            if not go:
                log(f"QUEUED session {args.name} ({short_line(state, item, args.min_free)})")
                print(f"queued | {args.name} | {short_line(state, item, args.min_free)}\n"
                      "It starts by itself when memory is free; a letter tells you. Do not start it again.")
                return WAIT
    except Exception as exc:  # fail open: the session starts without the check
        log(f"WARN session {args.name} started without a check: {exc}")
        temp = Path(os.environ.get("TEMP") or "/tmp") / f"pc-memory-{item['id']}.txt"
        temp.write_text(prompt, encoding="utf-8")
        item["run"]["prompt"] = str(temp)
    ok, short, full, message = start_now(item)
    drop_prompt(item)
    if not ok:
        print(f"NOT started | {args.name} | {message}")
        return 1
    log(f"STARTED session {args.name} {short}")
    print(f"started | {args.name} | {full or '?'} | {short}" + (f" | {message}" if message else ""))
    return 0


def cmd_script_session(args):
    """start-session.ps1 asks before it starts: 0 it starts the session itself, 75 it is queued with `command`."""
    at = time.time()
    item = new_item("session", args.name, os.path.abspath(args.cwd), SESSION_MB, RANK_OWNER, at,
                    key=f"session|{args.name}|{norm(args.cwd)}", run={"argv": args.command}, approved=True)  # he asked for it
    keep_prompt(item, Path(args.prompt_file).read_text(encoding="utf-8-sig"))
    with locked() as state:
        item["mb"] = session_mb(state, item["rank"])
        go, kept = ask_for(state, item, args.min_free, at)
        if go or kept is not item:
            drop_prompt(item)
        if go:
            keep_open(args.name)
            return 0
        log(f"QUEUED session {args.name} ({short_line(state, kept, args.min_free)})")
        print(short_line(state, kept, args.min_free))
        return WAIT


def cmd_return(args):
    """The Watcher asks each round for a session it wants to bring back."""
    at = time.time()
    with locked() as state:
        rank = RANK_OWNER if args.owner else min(rank_of(args.name), RANK_RETURN)
        item = new_item("return", args.name, "", session_mb(state, rank), rank, at, key=f"return|{args.id}")
        if args.wait_only:
            old = next((q for q in state["queue"] if q["key"] == item["key"]), None)
            if old:
                old["seen"] = at
            else:
                state["queue"].append(item)
            return WAIT
        drop_returned(state, sessions())
        go, item = ask_for(state, item, args.min_free, at)
        if go:
            return 0
        print(short_line(state, item, args.min_free))
        return WAIT


def cmd_fits(args):
    """Asked by the Watcher between its rounds: 0 when one of the sessions `--id` it was refused may come back now, else 75."""
    with file_lock("lock", 10):
        state = load()
    drop_returned(state, sessions())
    fit = fitting(state, args.min_free, time.time())
    keys = {f"return|{sid}" for sid in args.id}
    return 0 if any(q["id"] in fit and q["key"] in keys for q in state["queue"]) else WAIT


def drop_returned(state, live):
    """A session somebody else brought back waits no more: it must hold no place before the others."""
    up = {name for s in live or [] for name in (s["name"], s["short"]) if name}
    state["queue"] = [q for q in state["queue"] if q["kind"] != "return" or not (
        {bare(q["name"]), q["key"].split("|", 1)[1][:8]} & up)]


def cmd_raw(args):
    """A raw `claude --bg` (the hook): 0 it may run, its size is reserved; 75 too little memory. Nothing is queued."""
    at = time.time()
    if stop_mode() == "super":
        print(SUPER_REFUSED)
        return REFUSED
    with locked() as state:
        rank = rank_of(args.name or "")
        item = new_item("session", args.name or "?", os.getcwd(), session_mb(state, rank), rank, at,
                        key=f"raw|{uuid.uuid4().hex}")
        go, item = ask_for(state, item, args.min_free, at)
        if not go:
            state["queue"].remove(item)
        return 0 if go else WAIT


# ---- programs ----

def record_of(state, program, folder):
    return next((r for r in state["programs"] if r["program"].lower() == program.lower()
                 and norm(r["folder"]) == norm(folder)), None)


def stamp_use(record, args, at):
    sid, name = me()
    record["last_use"] = at
    if sid:
        record["last_session"], record["last_name"] = sid, name
    if args.pid:
        info = process_info(args.pid)
        if info:
            record["runners"] = [r for r in record.get("runners") or [] if r["pid"] != args.pid]
            record["runners"].append({"pid": args.pid, "created": info[0]})


def is_closing(record, at):
    return bool(record and record["state"] == "closing" and at - record.get("closing", 0) < CLOSING_SEC)


def cmd_program(args):
    at, folder = time.time(), checkout(os.getcwd())
    known = declared(folder).get(args.program.lower())
    if not known:
        log(f"WARN {args.program} of {folder} is not in its `## memory` table: started without a check")
        return 0
    with locked() as state:
        record = record_of(state, known["name"], folder)
        closing = is_closing(record, at)
        key = f"program|{known['name']}|{norm(folder)}"
        if record and not closing and (record["state"] != "granted" or at - record["granted"] < RESERVE_SEC):
            state["queue"] = [q for q in state["queue"] if q["key"] != key]
            stamp_use(record, args, at)
            return 0
        item = new_item("program", known["name"], folder, usual(state, key, known["size"]), RANK_PROGRAM, at, key=key,
                        why=args.why or "")
        if closing:
            old = next((q for q in state["queue"] if q["key"] == key), None)
            if not old:
                state["queue"].append(item)
            go, item = False, old or item
            if item["state"] == "granted":
                item["state"] = "waiting"
        else:
            go, item = ask_for(state, item, args.min_free, at)
        if not go:
            log(f"QUEUED {known['name']} of {item['project']} ({short_line(state, item, args.min_free)})")
            print(f"{known['name']}: too little memory now, {short_line(state, item, args.min_free)}. Do not retry: end this "
                  "step, a message comes when there is memory, then run the same command again.")
            return WAIT
        sid, name = me()
        state["programs"] = [r for r in state["programs"] if r is not record]
        record = {"program": known["name"], "folder": folder, "project": item["project"], "session": sid, "session_name": name,
                  "why": args.why or item.get("why") or "", "state": "granted", "granted": at, "started": None, "pids": [],
                  "peak": 0, "runners": [], "last_use": at, "last_session": sid, "last_name": name}
        stamp_use(record, args, at)
        state["programs"].append(record)
        log(f"STARTED {known['name']} of {item['project']} for {name or 'no session'}: {record['why'] or '-'}")
    return 0


def cmd_use(args):
    at, folder = time.time(), checkout(os.getcwd())
    with locked() as state:
        record = record_of(state, args.program, folder)
        if is_closing(record, at):
            print(f"{args.program} is being closed to free memory. Run the command again in a minute: it is then started "
                  "again through the queue.")
            return WAIT
        if record:
            stamp_use(record, args, at)
    return 0


def parse_until(text, at):
    found = re.fullmatch(r"(\d{1,2}):(\d{2})", text or "")
    if not found or int(found.group(1)) > 23 or int(found.group(2)) > 59:
        raise ValueError(f"--until takes HH:MM, not {text!r}")
    when = datetime.datetime.fromtimestamp(at).replace(hour=int(found.group(1)), minute=int(found.group(2)), second=0,
                                                       microsecond=0)
    return (when if when.timestamp() > at else when + datetime.timedelta(days=1)).timestamp()


def is_critical(state, record, at):
    return next((c for c in state["critical"] if c["program"].lower() == record["program"].lower()
                 and norm(c["project"]) == norm(record["project"]) and c["until"] > at), None)


def cmd_critical(args):
    at, project = time.time(), project_root(checkout(os.getcwd()))
    if not args.off and not (args.until and args.why):
        print("pc-memory: critical needs --until HH:MM and --why, or --off", file=sys.stderr)
        return 2
    until = None if args.off else parse_until(args.until, at)
    known = declared(checkout(os.getcwd())) or declared(project)
    if args.program.lower() not in known:
        print(f"pc-memory: no program {args.program!r} in the `## memory` table of {project}: "
              f"{', '.join(row['name'] for row in known.values()) or 'none there'}", file=sys.stderr)
        return 2
    with locked() as state:
        if not args.off and any(is_closing(r, at) and r["program"].lower() == args.program.lower()
                                and norm(r["project"]) == norm(project) for r in state["programs"]):
            print(f"{args.program} is being closed right now: start it again, then mark it")
            return WAIT
        state["critical"] = [c for c in state["critical"] if c["until"] > at and not (
            c["program"].lower() == args.program.lower() and norm(c["project"]) == norm(project))]
        if not args.off:
            state["critical"].append({"program": args.program, "project": project, "until": until, "why": args.why,
                                      "session_name": me()[1]})
    print(f"{args.program}: " + ("the critical mark is off" if args.off else f"not lowered or closed until {clock(until)}"))
    return 0


def cmd_answer(args):
    at, project, sid = time.time(), project_root(checkout(os.getcwd())), me()[0]
    with locked() as state:
        open_asks = [a for a in state["asks"] if a["answer"] is None
                     and (not args.program or a["program"].lower() == args.program.lower())]
        found = next((a for a in open_asks if sid and a["session"] == sid), None) or next(
            (a for a in open_asks if norm(a["project"]) == norm(project)), None)
        if not found:
            print("pc-memory: no open ask for this session or project")
            return 1
        until = parse_until(args.until, at) if args.until else at + (YES_SEC if args.word == "yes" else NO_SEC)
        found.update(answer=args.word, until=until)
        log(f"ANSWER {args.word} for {found['program']} of {found['project']} until {clock(until)}")
    print(f"{found['program']}: " + (f"noted, it may be lowered or closed until {clock(until)}" if args.word == "yes" else
                                    f"noted, not asked again before {clock(until)}"))
    return 0


def cmd_cancel(args):
    with locked() as state:
        gone = [q for q in state["queue"] if q["name"] == args.name and q["state"] != "starting"]
        state["queue"] = [q for q in state["queue"] if q not in gone]
    for item in gone:
        drop_prompt(item)
        log(f"CANCELLED {item['kind']} {item['name']}")
    print(f"cancelled: {len(gone)}")
    return 0 if gone else 1


def cmd_status(args):
    at = time.time()
    with file_lock("lock", 10):
        state = load()
    print(f"free: {free_mb()} MB, promised: {round(reserved(state, at))} MB, kept free: {args.min_free} MB")
    for number, item in enumerate(sorted(state["queue"], key=lambda q: (q["rank"], q["asked"])), 1):
        print(f"waits {number}: {item['kind']} {item['name']} ({item['mb']} MB, {round((at - item['asked']) / 60)} min, "
              f"{item['state']})")
    for record in state["programs"]:
        mark = is_critical(state, record, at)
        print(f"program: {record['program']} of {record['folder']} ({record['state']}, peak {record['peak']} MB), started by "
              f"{record['session_name'] or '?'}: {record['why'] or '-'}" + (f"; critical until {clock(mark['until'])}" if mark else ""))
    return 0


# ---- letters ----

def clock(at):
    return f"{datetime.datetime.fromtimestamp(at):%H:%M}"


def lead_of(project):
    """The Lead's name of a project folder: its row in servers.psd1, else `L: <folder name>`."""
    path = Path(os.environ.get("PC_MEMORY_SERVERS") or Path(__file__).with_name("servers.psd1"))
    with contextlib.suppress(OSError):
        for row in path.read_text(encoding="utf-8-sig").splitlines():
            name, folder = re.search(r"Session\s*=\s*'([^']+)'", row), re.search(r"Path\s*=\s*'([^']+)'", row)
            if name and folder and "Lead" in row and not row.lstrip().startswith("#") and norm(folder.group(1)) == norm(project):
                return name.group(1)
    return f"L: {Path(project).name}"


def letter(project, text, to=None, to_id=None, quiet=False):
    """A letter to the project's Lead, or to the named session. Quiet: it waits for the receiver's next turn."""
    path = state_dir() / f"letter-{uuid.uuid4().hex[:8]}.txt"
    path.write_text(text, encoding="utf-8")
    words = ["--project", project, "mail", "post", "--to", to or lead_of(project), "--from", SENDER, "--text-file", str(path)]
    if to_id:
        words += ["--to-id", to_id]
    if quiet:
        words.append("--quiet")
    ok, out = dev_kit(*words)
    with contextlib.suppress(OSError):
        path.unlink()
    log(f"LETTER {'quiet ' if quiet else ''}to {to or lead_of(project)}: {text}" if ok else
        f"WARN letter to {to or lead_of(project)} failed: {out[:300]}")
    return ok


# ---- one round (the Watcher runs it) ----

def runs(runner):
    """Whether the process of a `--pid` still lives."""
    info = process_info(runner["pid"])
    return bool(info) and abs(info[0] - runner["created"]) < 2


def refresh_programs(state, procs, at):
    """Match the records with the running processes. A record whose processes are gone is written to uses.jsonl and ends."""
    kept = []
    children = {}
    for proc in procs:
        children.setdefault(proc["parent"], []).append(proc)
    for record in state["programs"]:
        known = declared(record["folder"]).get(record["program"].lower())
        names = [name.lower() for name in known["processes"]] if known else []
        folder, trees = norm(record["folder"]), norm(os.path.join(record["folder"], ".claude", "worktrees"))
        own = []
        for proc in procs:
            text = f"{proc.get('line') or ''} {proc.get('path') or ''}".replace("/", "\\").lower()
            if (proc["name"] or "").lower() in names and re.search(re.escape(folder) + r"(?![\w.-])", text) \
                    and trees + "\\" not in text:
                own.append(proc)
        driven = any(runs(runner) for runner in record.get("runners") or [])
        if own and record["state"] == "granted" and min(p["created"] for p in own) < record["granted"] - 5:
            log(f"{record['program']} of {record['project']} ran before the ask: it counts as the owner's")
            continue
        known_ones = record.get("born") or {}
        if own and known_ones and not driven and not any(
                abs(known_ones.get(str(p["pid"]), 0) - p["created"]) < 2 for p in own):
            # Ours ended, and nobody of ours started this one: the owner did.
            log(f"{record['program']} of {record['project']} was started anew by somebody else: it counts as the owner's")
            own = []
        if not own:
            # Not seen yet: waited for while its starter lives; a starter that ended without it failed to start it.
            if record["state"] == "granted" and (driven or not record.get("runners") and at - record["granted"] < UNSEEN_SEC):
                kept.append(record)
                continue
            if record["started"]:
                note_size(state, f"program|{record['program']}|{folder}", record["peak"])
                with contextlib.suppress(OSError), open(state_dir() / "uses.jsonl", "a", encoding="utf-8") as handle:
                    handle.write(json.dumps({key: record.get(key) for key in (
                        "program", "folder", "project", "session", "session_name", "why", "started", "peak")} | {"ended": at},
                        ensure_ascii=False) + "\n")
            log(f"ENDED {record['program']} of {record['project']} (peak {record['peak']} MB)")
            if driven and record["state"] == "running":  # a command of ours starts it again: the record waits for it
                for key in ("born", "now"):
                    record.pop(key, None)
                record.update(state="granted", granted=record["last_use"], started=None, pids=[], peak=0)
                kept.append(record)
            continue
        seen, todo = {}, list(own)
        while todo:
            proc = todo.pop()
            if proc["pid"] in seen:
                continue
            seen[proc["pid"]] = proc
            todo += [c for c in children.get(proc["pid"], []) if c["created"] >= proc["created"]]
        record["pids"] = sorted(seen)
        record["born"] = {str(proc["pid"]): proc["created"] for proc in seen.values()}
        record["now"] = sum(proc["mb"] for proc in seen.values())
        record["peak"] = max(record["peak"], record["now"])
        if record["state"] == "granted":
            record.update(state="running", started=at)
        if record["state"] in ("closing", "lowering") and at - record.get("closing", 0) >= CLOSING_SEC:
            record["state"] = "running"
        for item in state["reservations"]:
            if item["key"] == f"program|{record['program']}|{folder}":
                item["pids"] = record["pids"]
        kept.append(record)
    state["programs"] = kept


def session_sizes(state, live, procs, at):
    """Once an hour: what one background session holds now (its process tree and its host), the median of all."""
    if at - state.get("sized", 0) < 3600:
        return
    by_id = {proc["pid"]: proc for proc in procs}
    sizes = []
    for session in live or []:
        proc = by_id.get(session["pid"])
        if not proc or session["kind"] != "bg":
            continue
        host = by_id.get(proc["parent"])
        sizes.append(proc["mb"] + (host["mb"] if host and "--bg-pty-host" in (host.get("line") or "") else 0))
    if len(sizes) >= 3:
        note_size(state, "session", statistics.median(sizes))
        state["sized"] = at


def tidy_queue(state, live, at):
    """Drop what nobody waits for any more; the letters to send about it: [(project, text)]."""
    letters, kept = [], []
    drop_returned(state, live)
    ids = None if live is None else {session["id"] for session in live}
    for item in state["queue"]:
        if item["state"] == "starting" and at - item.get("since", 0) >= STARTING_SEC:
            item["state"] = "waiting"
        if item["state"] == "granted" and at - item["since"] >= GRANT_HOLD_SEC:
            why = f"сесія «{item['session_name']}» не запустила її за {GRANT_HOLD_SEC // 60} хв після дозволу"
        elif item["kind"] == "return" and at - item["seen"] >= RETURN_GONE_SEC:
            continue
        elif item["kind"] == "program" and ids is not None and item["session"] and not ids & {
                item["session"], *(other["session"] for other in item["others"])}:
            why = f"сесії «{item['session_name']}», що її просила, вже немає"
        elif item["kind"] == "program" and at - item["asked"] >= PROGRAM_WAIT_SEC:
            why = "пам'ять не звільнилась за 2 години"
        else:
            kept.append(item)
            continue
        letters.append((item["project"], f"ДО ВІДОМА - {item['name']} знято з черги за пам'яттю: {why}."))
        log(f"DROPPED {item['kind']} {item['name']}: {why}")
    state["queue"] = kept
    return letters


def tell_waiting(item, text):
    """The letter `text` to every session that waits for the queued program."""
    for person in [{"session": item["session"], "name": item["session_name"]}, *item["others"]]:
        letter(item["folder"], text, to=person["name"] or None, to_id=person["session"] or None)


def start_waiting(floor):
    """Start the queued sessions that fit now, and tell the sessions whose program fits."""
    tried = set()  # a failed start is tried again in the next round
    for _ in range(STARTS_PER_ROUND):
        if on_hold():
            return
        at = time.time()
        with locked() as state:
            ready = fitting(state, floor, at)
            back = next((q for q in state["queue"] if q["kind"] == "program" and q["state"] == "waiting" and (
                record_of(state, q["name"], q["folder"]) or {}).get("state") in ("running", "lowering")), None)
            if back:  # it was queued during a close that was called off: the program is up and needs no memory
                state["queue"].remove(back)
        if back:
            log(f"BACK {back['name']} of {back['project']}: its close was called off")
            tell_waiting(back, f"ДО ВІДОМА - {back['name']} не закрито, вона працює: запусти ту саму команду ще раз.")
            continue
        with locked() as state:
            ready = fitting(state, floor, at)
            item = next((q for q in state["queue"] if q["id"] in ready and q["kind"] != "return"
                         and q["id"] not in tried), None)
            if not item:
                return
            item["since"] = at
            tried.add(item["id"])
            if item["kind"] == "program":
                item["state"] = "granted"
                reserve(state, item["key"], item["mb"], at, GRANT_HOLD_SEC)
            else:
                item["state"] = "starting"
                item["tries"] += 1
                item.setdefault("tried", at)
                reserve(state, item["key"], item["mb"], at, hold_sec(item))
            item = dict(item)
        if item["kind"] == "program":
            log(f"GRANTED {item['name']} of {item['project']} to {item['session_name']}")
            tell_waiting(item, f"ДО ВІДОМА - пам'ять для {item['name']} є: запусти ту саму команду ще раз. "
                               f"Місце тримається до {clock(at + GRANT_HOLD_SEC)}.")
            continue
        # An earlier try did start it. Not looked for before the first try: a predecessor of the same name may have come back.
        twin = twin_of(item, item["tried"]) if item["tries"] > 1 else None
        ok, short, full, message = (True, *finish(item, twin["short"])) if twin else start_now(item)
        with locked() as state:
            stored = next((q for q in state["queue"] if q["id"] == item["id"]), None)
            if stored and (ok or stored["tries"] >= START_TRIES):
                state["queue"].remove(stored)
            elif stored:
                stored["state"] = "waiting"
        if ok:
            drop_prompt(item)
            log(f"STARTED session {item['name']} {short} after {round((at - item['asked']) / 60)} min")
            note = "" if not item["run"].get("register") else ", внесено в реєстр" if message == "registered" else f"; {message}"
            letter(item["folder"], f"ДО ВІДОМА - сесію «{item['name']}» запущено з черги за пам'яттю ({short}, {full or '?'})"
                                   f"{note}.", quiet="NOT" not in message and item["rank"] != RANK_OWNER)  # a talk: the owner waits for its link
        else:
            log(f"WARN session {item['name']} did not start: {message}")
            if item["tries"] >= START_TRIES:
                drop_prompt(item)
                letter(item["folder"], f"ДО ВІДОМА - сесія «{item['name']}» з черги за пам'яттю не запустилась за "
                                       f"{START_TRIES} спроби, знято з черги: {message}")


def in_use(record, known, state, at):
    """Why the program is in use whoever works in the project, '' when it is not. Anything unknown is «in use»."""
    mark = is_critical(state, record, at)
    if mark:
        return f"critical until {clock(mark['until'])}: {mark['why']}"
    for runner in record.get("runners") or []:
        if runs(runner):
            return "a command of the project runs in it"
    why = owner_used(known["processes"], at)
    if why:
        return why
    if known["in_use"]:
        code, out = run(known["in_use"], record["folder"], 60)
        if code != 0:
            return out.splitlines()[-1][:200] if code == 3 and out else f"its «in use» check said {code}"
    return ""


def action_for(record, known, at):
    """What to do with the program now: 'lower' first, then 'close'; None when it was in use a moment ago, or neither is
    declared, or both were tried lately."""
    if at - record.get("busy_at", 0) < IN_USE_SEC:
        return None
    for word in ("lower", "close"):
        if known[word] and at - record.get(word + "_at", 0) >= RETRY_SEC:
            return word
    return None


def act(record, known, word, agreed):
    """Lower or close one program: the state `closing` (`lowering`: it goes on running, so a start is not held) first, use
    looked at again, then the command."""
    at = time.time()
    if stopped():
        return False
    with locked() as state:
        stored = record_of(state, record["program"], record["folder"])
        if not stored or stored["state"] != "running":
            return False
        busy = working(stored, sessions(), state, at)
        if (busy or busy is None) and not agreed:
            return False
        stored["state"], stored["closing"] = "closing" if word == "close" else "lowering", at
        view = json.loads(json.dumps(state))
    done, ran, why = False, False, ""
    before = free_mb()
    try:
        why = in_use(record, known, view, at)
        if not why:
            with locked() as state:  # the check took a while: a mark or a command may have come meanwhile
                stored = record_of(state, record["program"], record["folder"])
                mark, busy = is_critical(state, record, time.time()), stored and not agreed and working(
                    stored, sessions(), state, time.time())
                why = ("it is gone" if not stored else f"critical until {clock(mark['until'])}" if mark else
                       "a command of the project runs in it" if any(runs(r) for r in stored.get("runners") or []) else
                       "a session of the project works now" if busy or busy is None else "")
        why = why or owner_used(known["processes"], time.time()) or ("the full stop" if stopped() else "")
        if not why:
            ran = True
            code, out = run(known[word], record["folder"], 120)
            done = code == 0
            why = "" if done else (out.splitlines() or [f"exit code {code}"])[-1][:200]
    finally:
        after = free_mb()
        gain = max(0, (after or 0) - (before or 0))
        with locked() as state:
            waited = any(q["state"] == "waiting" and q.get("short") for q in state["queue"])
            stored = record_of(state, record["program"], record["folder"])
            if stored:
                stored["state"] = "running"  # a closed one ends in the next round, when its processes are gone
                stored[word + "_at" if ran else "busy_at"] = at
                if done and word == "close":
                    stored["state"], stored["closing"] = "closing", time.time()
            if done:
                state["shortage"].setdefault("freed", []).append(
                    f"{record['program']} ({Path(record['project']).name}) {'закрито' if word == 'close' else 'зменшено'}, "
                    f"+{gigabytes(gain)}")
                state["asks"] = [a for a in state["asks"] if not same(a, record)] if word == "close" else state["asks"]
    verb = "закрито" if word == "close" else "зменшено навантаження"
    if not done:
        log(f"KEPT {record['program']} of {record['project']} ({word}): {why}")
        return False
    log(f"{'CLOSED' if word == 'close' else 'LOWERED'} {record['program']} of {record['project']}, +{gain} MB")
    cause = "іншим сесіям бракувало пам'яті" if waited else "на ПК закінчувалась пам'ять"
    letter(record["project"], f"ДО ВІДОМА - {record['program']}: {verb}, бо {cause} "
                              f"({clock(at)}, звільнено {gigabytes(gain)}). Коли знову знадобиться, запусти як звичайно.",
           quiet=True)
    return True


def same(ask, record):
    return ask["program"].lower() == record["program"].lower() and norm(ask["folder"]) == norm(record["folder"])


def free_some(at):
    """Somebody waits, or the memory just ran out (the guard): free memory, cheapest first, one action a round. A project where
    nobody works is not asked; a working session is asked first, with nobody waiting only while the memory is still low."""
    with locked() as state:
        waiter = next((q for q in sorted(state["queue"], key=lambda q: (q["rank"], q["asked"]))
                       if q["state"] == "waiting" and q.get("short")), None)
        low = at - state.get("low", 0) < LOW_SEC
        if not waiter and not low:
            return
        for ask in state["asks"]:
            if ask["answer"] is None and at - ask["at"] >= ASK_SEC:
                ask.update(answer="silence", until=at + NO_SEC)
                log(f"NO ANSWER on {ask['program']} from {ask['session_name']}: nothing is stopped")
        state["asks"] = [a for a in state["asks"] if a["answer"] is None or a["until"] > at]
        view = json.loads(json.dumps(state))
    live = sessions()
    idle, busy = [], []
    for record in view["programs"]:
        known = declared(record["folder"]).get(record["program"].lower())
        if record["state"] != "running" or not known or waiter and \
                f"program|{record['program']}|{norm(record['folder'])}" == waiter["key"]:
            continue
        word, people = action_for(record, known, at), working(record, live, view, at)
        if not word or people is None or is_critical(view, record, at):
            continue
        ask = next((a for a in view["asks"] if same(a, record)), None)
        # An ask holds until its time also when the session it went to ended its turn: «no» and silence stop nothing.
        if not people and not ask or ask and ask["answer"] == "yes":
            idle.append((word == "close", -record.get("now", 0), record, known, word, bool(people)))
        elif not ask:
            busy.append((record, known, people))
    for _, _, record, known, word, agreed in sorted(idle, key=lambda row: row[:2]):
        if act(record, known, word, agreed):
            return
    if not waiter and (free_mb() or LOW_MB) >= LOW_MB:
        return
    for record, known, people in busy:
        if owner_used(known["processes"], at):
            continue
        # The session that used it last; when that one does not work now, the Lead, else any other that works.
        person = next((p for p in people if p["id"] == record.get("last_session")), None) or next(
            (p for p in people if p["name"].startswith("L:")), people[0])
        with locked() as state:
            state["asks"].append({"program": record["program"], "folder": record["folder"], "project": record["project"],
                                  "session": person["id"], "session_name": person["name"], "at": at, "answer": None,
                                  "until": 0})
        why = f"іншим сесіям бракує пам'яті (чекає «{waiter['name']}»)" if waiter else "на ПК закінчується пам'ять"
        log(f"ASK {person['name']} about {record['program']} of {record['project']}")
        letter(record["folder"],
               f"ПИТАННЯ - {why}. Можна зменшити або закрити {record['program']} "
               f"({gigabytes(record.get('now', 0))})? Відповідь однією командою в Bash з папки проєкту: pc-memory answer yes, або "
               "pc-memory answer no --until HH:MM, якщо зараз потрібна. Власника не питай. "
               f"Без відповіді до {clock(at + ASK_SEC)} нічого не закриваю.", to=person["name"], to_id=person["id"])
        return


# ---- the guard: a program that grows after its start ----

def idle_sessions(live, tree):
    """The pids of the background sessions with nothing running, each with its host: a `claude` that holds only it."""
    def is_claude(pid):
        return tree.get(pid, (0, ""))[1].lower().startswith("claude")
    pids = []
    for session in live or []:
        if session["kind"] != "bg" or session["status"] != "idle" or not is_claude(session["pid"]):
            continue
        host = tree[session["pid"]][0]
        pids.append(session["pid"])
        if is_claude(host) and sum(parent == host for parent, _ in tree.values()) == 1:
            pids.append(host)
    return pids


def grown_programs(state, tree, at):
    """[(name, pids)] of the programs agents started, with every process under them, also one born since the last round. Not one
    marked critical, and none the owner used lately; a process under it whose window he used (an editor opened from it) is his too."""
    children, found = {}, []
    his, unknown = owner_fronts(at)
    if unknown:
        return []
    for pid, (parent, _) in tree.items():
        children.setdefault(parent, []).append(pid)
    for record in state["programs"]:
        known = declared(record["folder"]).get(record["program"].lower())
        if record["state"] != "running" or not known or is_critical(state, record, at) or \
                any(process_name(name) in his for name in known["processes"]):
            continue
        born, todo, seen = record.get("born") or {}, [], {}
        for pid in record["pids"]:
            info = process_info(pid)  # a pid of an ended process may be another program's now
            if info and abs(info[0] - born.get(str(pid), 0)) < 2:
                seen[pid] = info[0]
                todo.append(pid)
        while todo:
            above = todo.pop()
            for pid in children.get(above, []):
                info = None if pid in seen or process_name(tree[pid][1]) in his else process_info(pid)
                if info and info[0] >= seen[above]:
                    seen[pid] = info[0]
                    todo.append(pid)
        if seen:
            found.append((record["program"], list(seen)))
    return found


def guard_step(done, at):
    """One look at the free memory. `done`: when each kind was trimmed last. Idle sessions first; the programs when that was not
    enough. What it did in words, "" for nothing."""
    free = free_mb()
    if free is None or free >= LOW_MB or stopped():
        return ""
    what = ""
    if at - done.get("sessions", 0) >= TRIM_SESSIONS_SEC:
        live = sessions()
        pids = [pid for pid in idle_sessions(live, process_tree()) if trim(pid)]
        done["sessions"] = at
        if pids:
            done["any"] = at
            what = "idle sessions " + ", ".join(f"«{s['name']}»" for s in live if s["pid"] in pids)
    if not what and at - done.get("any", 0) >= GUARD_SETTLE_SEC and at >= done.get("programs", 0):
        with file_lock("lock", 1):
            state = load()
        done["programs"] = at + TRIM_PROGRAMS_SEC
        grown = grown_programs(state, process_tree(), at)
        done["pids"] = [pid for _, pids in grown for pid in pids]
        done["held"] = held_mb(done["pids"])
        trimmed = [(name, sum(trim(pid) for pid in pids)) for name, pids in grown]
        what = ", ".join(f"{name} ({count} processes)" for name, count in trimmed if count)
        if what:
            done["any"] = at
    if not what:
        return ""
    with contextlib.suppress(TimeoutError), locked() as state:
        state["low"] = at
    return f"{what}: {free} MB were free"


def held_mb(pids):
    return sum(info[1] for info in map(process_info, pids) if info)


def settle(done, at):
    """Once a trim took effect: programs that hold the same memory again are left alone for longer, it would only go to and fro."""
    pids = done.pop("pids", None)
    if pids and held_mb(pids) >= TRIM_VAIN_SHARE * done["held"]:
        done["programs"] = at + TRIM_VAIN_SEC


def cmd_guard(args):
    """Runs until its code changes or the Watcher's rounds stop; a second one ends at once."""
    try:
        with file_lock("guard.lock", 0):
            code, begun, done, end = Path(__file__).stat().st_mtime, time.time(), {}, "its time is over"
            log("GUARD started")
            while time.time() - begun < (args.seconds or float("inf")):
                try:
                    if not Path(__file__).exists() or Path(__file__).stat().st_mtime != code:
                        end = "its code changed"
                        break
                    if time.time() - max(begun, (state_dir() / "round").stat().st_mtime) > GUARD_GONE_SEC:
                        end = "no round of the Watcher"
                        break
                    did = guard_step(done, time.time())
                    if did:
                        time.sleep(GUARD_SETTLE_SEC)
                        settle(done, time.time())
                        log(f"TRIMMED {did}, {free_mb()} MB after")
                except TimeoutError:
                    pass  # the state is being written: the next look tries again
                except Exception as exc:  # it must outlive one bad look; not more often than once a minute
                    log(f"WARN guard: {type(exc).__name__}: {exc}")
                    time.sleep(60)
                time.sleep(GUARD_STEP_SEC)
            log(f"GUARD ended: {end}")
    except TimeoutError as exc:
        if str(exc) != "guard.lock":
            raise
    return 0


def keep_guard():
    """Start the guard unless it runs. Never for a state folder of a test: it acts on the PC's real processes."""
    if norm(state_dir()) != norm(Path.home() / ".claude" / "pc-kit" / "memory") or os.environ.get("PC_MEMORY_TEST_FREE"):
        return
    try:
        with file_lock("guard.lock", 0):
            pass
    except TimeoutError:
        return
    subprocess.Popen([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "guard"], cwd=state_dir(),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)


# ---- the push ----

def gigabytes(mb):
    return f"{mb / 1024:.1f} ГБ"


def owner_programs(state, procs):
    """[(name, MB)] of the largest programs with no start record, the ones only the owner may close."""
    ours = {pid for record in state["programs"] for pid in record["pids"]}
    sums = {}
    for proc in procs or []:
        name = re.sub(r"\.exe$", "", proc["name"] or "", flags=re.IGNORECASE)
        if proc["pid"] in ours or name.lower() in SYSTEM:
            continue
        sums[name] = sums.get(name, 0) + proc["mb"]
    top = sorted(sums.items(), key=lambda row: -row[1])[:3]
    return [(NAMES.get(name.lower(), name), mb) for name, mb in top if mb >= 300]


def push_text(state, waiting, floor, procs, at):
    """(push line under 200 characters, the detailed text for the chat of the Lead that sends it)."""
    free, longest = free_mb() or 0, round((at - min(q["short"] for q in waiting)) / 60)
    can_close = owner_programs(state, procs)
    names = ", ".join(f"«{q['name']}»" for q in waiting[:2]) + (f" і ще {len(waiting) - 2}" if len(waiting) > 2 else "")
    advice = "закрий " + " або ".join(f"{name} ({gigabytes(mb)})" for name, mb in can_close[:2]) if can_close \
        else f"вільно лише {gigabytes(free)}"
    line = f"Бракує пам'яті: {names} - {advice} (чекають {longest} хв)"
    if len(line) > 199:
        line = f"Бракує пам'яті: чекають сесії, {len(waiting)} - {advice} (до {longest} хв)"[:199]
    text = [f"**Бракує пам'яті:** сесії в черзі - чекають до {longest} хв", ""]
    text += [f"- Чекає «{q['name']}» ({round((at - q['short']) / 60)} хв)." for q in waiting[:6]]
    pids = {s["pid"] for s in sessions() or [] if s["pid"]}
    if pids and procs:
        held = f"відкрито сесій: {len(pids)}, {gigabytes(sum(p['mb'] for p in procs or [] if p['pid'] in pids))}"
        line = f"{line}; {held}" if len(f"{line}; {held}") < 200 else line
        text.append(f"- {held[0].upper()}{held[1:]}.")
    text.append(f"- Вільно {gigabytes(free)}, для наступної треба {gigabytes(waiting[0]['mb'] + floor)}.")
    freed = state["shortage"].get("freed") or []
    text.append(f"- Уже звільнено: {'; '.join(freed[-4:])}." if freed else "- Скрипт поки нічого не звільнив.")
    for record in state["programs"][:4]:
        if record["state"] != "running":
            continue
        mark = is_critical(state, record, at)
        ask = next((a for a in state["asks"] if same(a, record)), None)
        why = (f"критична робота до {clock(mark['until'])}" if mark else
               f"«{ask['session_name']}» відповіла «ні»" if ask and ask["answer"] == "no" else
               f"«{ask['session_name']}» не відповіла" if ask and ask["answer"] == "silence" else
               f"чекаю відповіді «{ask['session_name']}»" if ask else "зараз у роботі")
        text.append(f"- Не закрито: {record['program']} ({Path(record['project']).name}, {gigabytes(record.get('now', 0))}), {why}.")
    text += [f"- Закрити можеш тільки ти: {name}, звільнить до {gigabytes(mb)}." for name, mb in can_close]
    return line, "\n".join(text)


def make_push(floor, procs, at):
    """push.json for the Watcher, once per shortage; it takes the file away when it queues the push (not at night)."""
    path = state_dir() / "push.json"
    with locked() as state:
        shortage = state["shortage"]
        if shortage.get("push") and not path.exists():
            shortage["pushed"] = True
        waiting = [q for q in state["queue"] if q["kind"] != "program" and q["state"] == "waiting" and q.get("short")]
        if len(waiting) < PUSH_MANY:
            waiting = [q for q in waiting if at - q["short"] >= PUSH_AFTER_SEC]
        if shortage.get("pushed"):
            return
        if not waiting:
            with contextlib.suppress(OSError):
                path.unlink()
            shortage.pop("push", None)
            return
        line, detail = push_text(state, waiting, floor, procs, at)
        shortage["push"] = shortage.get("push") or uuid.uuid4().hex[:8]
        write_json(path, {"id": shortage["push"], "text": line, "detail": detail})


def cmd_serve(args):
    try:
        with file_lock("serve.lock", 0):
            at = time.time()
            (state_dir() / "round").write_text(str(at))
            if args.min_free > 0:
                try:
                    keep_guard()
                except OSError as exc:
                    log(f"WARN the guard did not start: {exc}")
            with file_lock("lock", 10):
                state = load()
            if not state["queue"] and not state["programs"]:
                with contextlib.suppress(OSError):
                    (state_dir() / "push.json").unlink()
                if at - state.get("sized", 0) < 3600:
                    return 0
            procs, live = processes(), sessions()
            with locked() as state:
                if procs is not None:
                    refresh_programs(state, procs, at)
                    session_sizes(state, live, procs, at)
                keep_seen(state, live, at)
                letters = tidy_queue(state, live, at)
                fitting(state, args.min_free, at)
            for project, text in letters:
                letter(project, text, quiet=True)
            start_waiting(args.min_free)
            if not stopped():
                free_some(time.time())
            make_push(args.min_free, procs, time.time())
    except TimeoutError as exc:
        if str(exc) != "serve.lock":
            raise
        with contextlib.suppress(OSError, ValueError):  # the last round still runs
            since = float((state_dir() / "round").read_text())
            if time.time() - since > ROUND_SEC:
                log(f"WARN a round has been running since {clock(since)}")
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    command = []
    if "--" in argv:
        argv, command = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--min-free", type=int, default=int(os.environ.get("PC_MEMORY_MIN_FREE_MB") or MIN_FREE_MB))
    parser = argparse.ArgumentParser(prog="pc-memory", description="who gets the PC's memory")
    sub = parser.add_subparsers(dest="action", required=True)

    def add(name, call, *flags):
        found = sub.add_parser(name, parents=[common])
        found.set_defaults(call=call)
        for flag in flags:
            found.add_argument(flag)
        return found

    session = add("session", cmd_session, "--prompt-file", "--prompt", "--task", "--task-id", "--reason", "--estimate",
                  "--parent", "--predecessor")
    session.add_argument("--name", required=True)
    session.add_argument("--cwd", required=True)
    session.add_argument("--model", default="opus")
    session.add_argument("--effort", default="medium")
    session.add_argument("--arg", action="append", default=[], help="one more claude flag, as --arg=<flag>")
    session.add_argument("--owner", action="store_true", help="the owner asked for this session: it goes first")
    session.add_argument("--approved", help="super saving mode: the owner's words of his yes to this very start")
    script = add("script-session", cmd_script_session)
    for flag in ("--name", "--cwd", "--prompt-file"):
        script.add_argument(flag, required=True)
    back = add("return", cmd_return)
    back.add_argument("--name", required=True)
    back.add_argument("--id", required=True)
    back.add_argument("--owner", action="store_true")
    back.add_argument("--wait-only", action="store_true", help="only keep its place in the queue")
    add("raw", cmd_raw, "--name")
    add("fits", cmd_fits).add_argument("--id", action="append", default=[], help="a session refused in the last round")
    for name, call in (("program", cmd_program), ("use", cmd_use)):
        program = add(name, call)
        program.add_argument("--program", required=True)
        program.add_argument("--pid", type=int)
        program.add_argument("--why")
    critical = add("critical", cmd_critical, "--until", "--why")
    critical.add_argument("--program", required=True)
    critical.add_argument("--off", action="store_true")
    answer = add("answer", cmd_answer, "--program", "--until")
    answer.add_argument("word", choices=("yes", "no"))
    add("cancel", cmd_cancel).add_argument("--name", required=True)
    add("status", cmd_status)
    add("serve", cmd_serve)
    add("guard", cmd_guard).add_argument("--seconds", type=float, default=0)
    args = parser.parse_args(argv)
    args.command = command
    try:
        return args.call(args)
    except ValueError as exc:
        print(f"pc-memory: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # fail open: a broken script blocks no start
        log(f"WARN {args.action} failed: {type(exc).__name__}: {exc}")
        # A failed `return` is no yes: it would let every closed session back at once, uncounted. The Watcher then checks by itself.
        if args.action in ("answer", "critical", "cancel", "status", "serve", "fits", "return"):
            print(f"pc-memory: {args.action} failed: {exc}", file=sys.stderr)
            return 1
        return 0


if __name__ == "__main__":
    sys.exit(main())
