"""SessionStart hook: give the PC Service rules to a session that runs in the home folder.

This hook runs in every session on the machine (plugins/dev-kit/claude-facts.md, "A `SessionStart` hook of a
user-scope plugin runs in every session on the machine"). It stays silent unless the
session's cwd is exactly the home folder (a project folder under home gets nothing). The rules are `rules/hub.md`;
`{PLUGIN}` in them is replaced with this plugin's folder, `{VERSION}` with its version (`.claude-plugin/plugin.json`,
`unknown` when unreadable), `{DEVKIT}` with the dev-kit plugin's folder (a sibling
of this plugin; in the plugin cache the newest version folder that holds `bin/dev-kit-sessions`), `{SPENDKIT}` with
the folder of the plugin that fills the paid-api slot and `{RULESKIT}` with the one that fills the retro slot
(`scripts/slot_plugin.py`; NOT_FOUND when none does).
PC Service runs as a `claude remote-control --spawn same-dir` server in the home folder, so a session opened with «+» on
the phone also starts in the home folder. Only the server's own session gets the rules: the hook walks up its process
tree to the session process (`--session-id cse_<id>`); when that process's parent is the PC Service server, the
session is PC Service only if its id is the one kept in `~/.claude/pc-kit/service-session.json`. When the kept id
is not among the server's live sessions (first start, or the PC was off past the ~4 h window and the server
pre-created a fresh session), the server's oldest live session is PC Service (weak spot: a «+» session brought back
before the kept one after a restart would take over; the owner then ends it with «Завершити»): its id is kept and a line SERVICE-SESSION
goes to `logs/servers.log`. The conversation kept before that comes back when the owner writes in it: it is PC Service
again when the kept one holds no owner message (line SERVICE-SESSION ... earlier conversation), and the watcher takes the
empty one off the phone's list (`scripts/service_session.py`). The server may also open an empty spare session beside the kept
one at its start (seen after a restart of the PC): the hook notes it there too, by its start within seconds of the server's. A home-folder session not under that server (a plain `claude` in the home folder) gets the
rules as before. Tests set env PC_KIT_TEST_PROCS to a JSON file of process rows.
Never fails: any error ends it with exit code 0 and no output."""
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
RULES = PLUGIN / "rules" / "hub.md"
NOT_FOUND = "(no plugin installed)"
sys.path.insert(0, str(PLUGIN / "scripts"))
import service_session  # noqa: E402  service-session.json
import slot_plugin  # noqa: E402  the folder of the plugin that fills a slot


def norm(path):
    """Resolved path as a lower-case string with forward slashes, to compare folders."""
    return os.path.normcase(str(Path(path).resolve())).replace("\\", "/").rstrip("/").lower()


def sibling_plugin_folder(name, marker):
    """The folder of the plugin `name` next to this plugin (source layout), or its newest cached version folder; a
    folder counts when it holds the file `bin/<marker>`."""
    sibling = PLUGIN.parent / name
    if (sibling / "bin" / marker).is_file():
        return sibling
    cached = PLUGIN.parent.parent / name  # cache layout: <marketplace>/<plugin>/<version>
    versions = [p for p in cached.iterdir() if (p / "bin" / marker).is_file()] if cached.is_dir() else []
    return max(versions, key=lambda p: p.stat().st_mtime, default=sibling)


def dev_kit_folder():
    return sibling_plugin_folder("dev-kit", "dev-kit-sessions")


def slot_folder(slot):
    """The posix path of the plugin folder that fills `slot`, or NOT_FOUND."""
    found = slot_plugin.folder(slot)
    return found.resolve().as_posix() if found else NOT_FOUND


def plugin_version():
    """This plugin's version from its manifest, or `unknown`."""
    try:
        return str(json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8-sig"))["version"])
    except Exception:
        return "unknown"


CSE = re.compile(r"--session-id\s+(cse_\w+)")


def processes():
    """Process rows {pid, ppid, cmd, created} (created: sortable string)."""
    test = os.environ.get("PC_KIT_TEST_PROCS")
    if test:
        rows = json.loads(Path(test).read_text(encoding="utf-8"))
    else:
        ps = ("Get-CimInstance Win32_Process | "
              "ForEach-Object { [pscustomobject]@{ pid = $_.ProcessId; ppid = $_.ParentProcessId; cmd = [string]$_.CommandLine; "
              "created = $_.CreationDate.ToString('o') } } | ConvertTo-Json -Compress")
        out = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps], capture_output=True, timeout=8)
        rows = json.loads(out.stdout.decode("utf-8", "replace") or "[]")
        rows = rows if isinstance(rows, list) else [rows]
    return [{"pid": int(r["pid"]), "ppid": int(r["ppid"]), "cmd": str(r.get("cmd") or ""),
             "created": str(r.get("created") or "")} for r in rows]


def is_service_server(cmd):
    return bool(re.search(r"\sremote-control(\s|$)", cmd)) and "PC Service" in cmd


def seconds_between(first, second):
    """Seconds from the start of the process row `first` to that of `second`; None when a time is unreadable."""
    try:
        return (datetime.datetime.fromisoformat(second["created"]) - datetime.datetime.fromisoformat(first["created"])).total_seconds()
    except (ValueError, TypeError):
        return None


def keep_id(cse, note, session_id):
    folder = service_session.default_state_dir()
    (folder / "logs").mkdir(parents=True, exist_ok=True)
    service_session.keep(folder, cse, session_id)
    stamp = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    with open(folder / "logs" / "servers.log", "a", encoding="utf-8") as f:
        f.write(f"{stamp} SERVICE-SESSION PC Service {cse} ({note})\n")


def gets_rules(session_id):
    """False only for a session of the PC Service server that is not its own session."""
    rows = processes()
    by_pid = {r["pid"]: r for r in rows}
    cur, own, seen = by_pid.get(os.getppid()), None, set()
    while cur and cur["pid"] not in seen:
        seen.add(cur["pid"])
        m = CSE.search(cur["cmd"])
        if m:
            own = (cur, m.group(1))
            break
        cur = by_pid.get(cur["ppid"])
    if not own:
        return True
    server = by_pid.get(own[0]["ppid"])
    if not server or not is_service_server(server["cmd"]):
        return True
    live = sorted((r for r in rows if r["ppid"] == server["pid"] and CSE.search(r["cmd"])), key=lambda r: r["created"])
    ids = [CSE.search(r["cmd"]).group(1) for r in live]
    state = service_session.load(service_session.default_state_dir())
    kept = str(state.get("session") or "")
    if kept in ids:
        if own[1] == kept:
            return True
        if own[1] not in (state.get("earlier") or []):
            service_session.note_other(service_session.default_state_dir(), own[1], session_id, seconds_between(server, own[0]))
            return False
        if service_session.may_hold_owner_message(state.get("id"), state.get("at")):
            return False
        keep_id(own[1], "earlier conversation", session_id)
        return True
    if not ids:
        return False
    # A conversation that was PC Service before wins over the oldest one, which may be a «+» session.
    pick = next((x for x in reversed(state.get("earlier") or []) if x in ids), ids[0])
    local = session_id if own[1] == pick else service_session.local_id(live[ids.index(pick)]["pid"], pick)
    keep_id(pick, "earlier conversation" if pick in (state.get("earlier") or []) else "fresh conversation", local)
    return own[1] == pick


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))  # unreadable input: no output
        cwd = str(call.get("cwd") or "")  # a missing field falls back to the process cwd
        if norm(cwd or os.getcwd()) != norm(Path.home()):
            return
        if not gets_rules(str(call.get("session_id") or "") or None):
            return
        text = RULES.read_text(encoding="utf-8")
        text = text.replace("{VERSION}", plugin_version())
        text = text.replace("{PLUGIN}", PLUGIN.as_posix()).replace("{DEVKIT}", dev_kit_folder().resolve().as_posix())
        text = text.replace("{SPENDKIT}", slot_folder("paid-api")).replace("{RULESKIT}", slot_folder("retro"))
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}, sys.stdout)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
