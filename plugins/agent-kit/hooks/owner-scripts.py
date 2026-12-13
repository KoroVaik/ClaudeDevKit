"""Hook for the `.cmd` files an agent writes for the user to run (docs/features/clean-up-scripts-made-for-the-owner.md
in the plugins' repository). Windows only: on another system it does nothing.

Such a file goes only into the scripts folder (setting `scripts_folder`, scripts/agent_kit_settings.py; default
`~/Desktop/Claude`), and the agent deletes it after the user confirms the step is done:

- `pre` (PreToolUse, Write): refuses a `.cmd` or `.bat` file written on the desktop outside the scripts folder.
  (PreToolUse, Bash|PowerShell): refuses a shell command that writes, copies or moves a `.cmd` or `.bat` file anywhere
  on the desktop, the scripts folder included, and points to the Write tool, which `post` records; deleting one passes.
- `post` (PostToolUse, Write|Edit): records a `.cmd` or `.bat` file written into the scripts folder, with its time and
  the hash of its text, in `~/.claude/agent-kit/owner-scripts.json`.
- `start` (SessionStart): deletes a recorded file older than a day whose text still has the recorded hash, and drops
  records of files that are gone or changed. A file the agent did not record (the user's own) is never touched; a
  changed file counts as the user's.

The ledger was kept by pc-kit before (`~/.claude/pc-kit/`, older `~/.claude/pult/`): while the new ledger does not
exist, the old one is read, so files recorded there are still cleaned up.

Never fails: any error lets the call through with exit code 0 and no output."""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import agent_kit_settings  # noqa: E402

SCRIPT_EXT = (".cmd", ".bat")
MAX_AGE = 24 * 3600  # seconds a recorded file may stay before a session start deletes it
CWD = None  # the hook call's cwd, for the project settings file


def home():
    return Path.home()


def desktops():
    """The desktop folders: the usual one and OneDrive's."""
    return [home() / "Desktop", home() / "OneDrive" / "Desktop"]


def script_folder():
    return agent_kit_settings.expand(agent_kit_settings.load(CWD)["scripts_folder"])


def state_dir():
    return home() / ".claude" / "agent-kit"


def ledger_path():
    return state_dir() / "owner-scripts.json"


def old_ledger_paths():
    return [home() / ".claude" / "pc-kit" / "owner-scripts.json", home() / ".claude" / "pult" / "owner-scripts.json"]


def log_path():
    return state_dir() / "logs" / "owner-scripts.log"


def norm(path):
    """Absolute path as a lower-case string with forward slashes, to compare folders."""
    return os.path.normcase(os.path.abspath(str(path))).replace("\\", "/").rstrip("/").lower()


def inside(path, folder):
    return norm(path).startswith(norm(folder) + "/")


def is_script(path):
    return str(path).lower().endswith(SCRIPT_EXT)


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_ledger():
    path = ledger_path()
    if not path.exists():
        path = next((old for old in old_ledger_paths() if old.exists()), path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_ledger(data):
    path = ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def log(line):
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + " " + line + "\n")
    except Exception:
        pass


def target(call):
    return str((call.get("tool_input") or {}).get("file_path") or "")


# A desktop `.cmd`/`.bat` path in a shell command, in any spelling (`C:/Users/x/Desktop/...`, `~\Desktop\...`,
# `$env:USERPROFILE\OneDrive\Desktop\...`, `/c/Users/x/Desktop/...`).
DESKTOP_SCRIPT = re.compile(r"desktop[\\/][^\n\r\"'<>|;&]*?\.(?:cmd|bat)(?![\w.])", re.I)
# A redirect straight into such a path (`> x.cmd`, `>> "x.cmd"`, `cat > x.cmd <<EOF`); `2>&1` is not one.
REDIRECT = re.compile(r"(?<![0-9&])>>?\s*[\"']?[^\s\"'<>|;&]*desktop[\\/][^\n\r\"'<>|;&]*?\.(?:cmd|bat)(?![\w.])",
                      re.I)
# Commands that write, copy or move a file. Deleting (`rm`, `Remove-Item`, `del`) and reading are not here.
WRITERS = re.compile(r"(?<![\w-])(?:set-content|add-content|out-file|new-item|copy-item|move-item|rename-item|"
                     r"writealltext|writealllines|writeallbytes|appendalltext|tee|tee-object|cp|mv|copy|move|ren|"
                     r"xcopy|robocopy|sc|ac|cpi|mi|rni)(?![\w-])", re.I)


# A script language run from the shell (`python -c`, `node -e`, a heredoc piped to `python -`).
INTERPRETER = re.compile(r"(?<![\w-])(?:python[0-9.]*|py|node|deno|bun|perl|ruby|php)(?:\.exe)?(?![\w-])", re.I)
# Its calls that write, copy or move a file: `open(p, "w")`, `write_text`, `fs.writeFileSync`, `shutil.copy`,
# `os.rename`, perl's `open(F, ">p")`, ruby's `File.write`. A plain `open(p)` or `read_text` reads, so it passes.
SCRIPT_WRITES = re.compile(r"open\([^)]*?,\s*(?:mode\s*=\s*)?[rbu]?[\"'][rbt]*[wax+]|open\([^)]*?[\"']\s*\+?>|"
                           r"write_(?:text|bytes)|write(?:file|filesync)|append(?:file|filesync)|"
                           r"createwritestream|copy(?:file|filesync|2|fileobj|tree)?\s*\(|"
                           r"(?:os|fs|path|shutil|file|fileutils)\.(?:rename|replace|move|mv|cp|copy)|"
                           r"\.write\s*\(|file_put_contents", re.I)


def writes_desktop_script(command):
    """True when a shell command writes, copies or moves a `.cmd` or `.bat` file on the desktop."""
    if not DESKTOP_SCRIPT.search(command):
        return False
    if REDIRECT.search(command) or WRITERS.search(command):
        return True
    return bool(INTERPRETER.search(command) and SCRIPT_WRITES.search(command))


def pre_shell(call):
    command = str((call.get("tool_input") or {}).get("command") or "")
    if not writes_desktop_script(command):
        return
    reason = (f"write a .cmd or .bat file for the user with the Write tool, into the scripts folder "
              f"({script_folder().as_posix()}), not with a shell command: only a Write is recorded, so a file left "
              "behind is cleaned up a day later")
    json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                      "permissionDecisionReason": reason}}, sys.stdout)


def pre(call):
    if call.get("tool_name") in ("Bash", "PowerShell"):
        return pre_shell(call)
    path = target(call)
    if not path or not is_script(path) or inside(path, script_folder()):
        return
    if not any(inside(path, d) for d in desktops()):
        return
    reason = (f"write this file into the scripts folder ({script_folder().as_posix()}), not elsewhere on the desktop: "
              "scripts made for the user are kept there, and only files written there are cleaned up when left behind")
    json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                      "permissionDecisionReason": reason}}, sys.stdout)


def post(call):
    path = target(call)
    if not path or not is_script(path) or not inside(path, script_folder()) or not Path(path).is_file():
        return
    data = load_ledger()
    key = norm(path)
    entry = data.get(key) or {"path": str(Path(path)), "written": time.time(), "session": call.get("session_id", ""),
                              "cwd": call.get("cwd", "")}
    entry["hash"] = file_hash(path)
    data[key] = entry
    save_ledger(data)


def start(call):
    data = load_ledger()
    if not data:
        return
    now = time.time()
    keep = {}
    for key, entry in data.items():
        path = Path(entry.get("path") or key)
        try:
            if not path.is_file():
                continue  # deleted already, by the agent or the user
            if file_hash(path) != entry.get("hash"):
                log(f"KEEP-CHANGED {path}")  # changed since the agent wrote it: now the user's
                continue
            if now - float(entry.get("written") or now) < MAX_AGE:
                keep[key] = entry
                continue
            path.unlink()
            log(f"DELETED {path} (written {time.strftime('%Y-%m-%d %H:%M', time.localtime(entry['written']))}, "
                f"cwd {entry.get('cwd', '')})")
        except Exception:
            keep[key] = entry  # try again at the next start
    if keep != data:
        save_ledger(keep)


def main():
    global CWD
    try:
        mode = sys.argv[1] if len(sys.argv) > 1 else ""
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")
        if sys.platform != "win32":
            return
        CWD = call.get("cwd")
        {"pre": pre, "post": post, "start": start}[mode](call)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
