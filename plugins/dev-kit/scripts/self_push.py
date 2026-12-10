"""The self-push of a «Discuss:» session: one push to the owner when he has not written for 40 minutes.

The hook `hooks/self-push.py` arms and clears the wait, so the session makes no tool calls for it:
- Stop in a session whose title starts with a talk prefix (`session_titles.TALK_PREFIXES`, «Discuss:» and «Interaction:»): every reply of
  such a session waits on the owner, so each Stop arms the wait (`since` = now). A wait already pushed is not armed
  again until the owner writes. When no waiter process of the session is alive, the hook starts one, detached.
- UserPromptSubmit of an owner message clears the wait. A message of another session and the self-push wake itself
  are not the owner's and leave it as it is.
- The waiter (`self_push.py wait --session <id>`) sleeps until `since` + WAIT_SEC, reads the wait again and, while it
  stands unchanged, marks it pushed and sends the session one message by a one-shot `claude -p` (the sender of
  pc-kit's `Send-Wake`): the session then calls PushNotification once. A cleared wait ends the waiter; a newer `since`
  makes it sleep on.

State: one json file per session, `<root>/self-push/<session id>.json` = {"name", "since" (epoch s), "waiter" (pid),
"pushed" (bool)}; `<root>` is env DEV_KIT_STATE_DIR if set, else `~/.claude/dev-kit`. No model call except the sender.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session_titles  # noqa: E402

WAIT_SEC = 40 * 60
MARKER = "[SELF-PUSH]"  # the start of the wake text; the clear hook leaves a prompt with it alone
PEER_PREFIX = "Another Claude session sent a message"  # how a message of another session reaches a session
SEND_WAIT_SEC = 60  # a sender still running after this is stopped
CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def root():
    base = os.environ.get("DEV_KIT_STATE_DIR")
    return (Path(base) if base else Path.home() / ".claude" / "dev-kit") / "self-push"


def path_of(folder, session_id):
    return Path(folder) / f"{session_id}.json"


def load(folder, session_id):
    try:
        return json.loads(path_of(folder, session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(folder, session_id, record):
    Path(folder).mkdir(parents=True, exist_ok=True)
    target = path_of(folder, session_id)
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, target)


def pid_alive(pid):
    """Whether a process with this pid runs now (Windows: OpenProcess and its exit code; never os.kill there)."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def session_title(transcript):
    """The latest custom title or agent name in a transcript file ('' when unreadable)."""
    title = ""
    try:
        with open(transcript, encoding="utf-8") as handle:
            for line in handle:
                if '"custom-title"' not in line and '"agentName"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if entry.get("type") == "custom-title":
                    title = str(entry.get("customTitle") or title)
                elif entry.get("agentName"):
                    title = str(entry.get("agentName") or title)
    except OSError:
        return ""
    return title


def is_discussion(title):
    return title.startswith(session_titles.TALK_PREFIXES)


def arm(folder, session_id, name, now, alive=pid_alive):
    """Arm the wait at `now`. Returns whether a waiter must be started (none alive); False for a pushed wait."""
    record = load(folder, session_id) or {}
    if record.get("pushed"):
        return False
    record.update(name=name, since=now, pushed=False)
    save(folder, session_id, record)
    return not alive(record.get("waiter"))


def set_waiter(folder, session_id, pid):
    record = load(folder, session_id)
    if record is not None:
        record["waiter"] = pid
        save(folder, session_id, record)


def is_owner_prompt(prompt):
    text = str(prompt or "").lstrip()
    return not (text.startswith(MARKER) or text.startswith(PEER_PREFIX) or MARKER in text[:400])


def clear(folder, session_id):
    try:
        path_of(folder, session_id).unlink()
    except OSError:
        pass


def state(record, now, wait=WAIT_SEC):
    """('gone'|'pushed'|'due', 0) or ('wait', seconds left) for a wait record at `now`."""
    if not record:
        return "gone", 0
    if record.get("pushed"):
        return "pushed", 0
    left = float(record.get("since") or 0) + wait - now
    return ("due", 0) if left <= 0 else ("wait", left)


def wake_text(name):
    return (f"{MARKER} The owner has not written for 40 minutes. Call PushNotification once with the text "
            f"`{name}: чекаю на тебе`, then end the turn.")


def send(name, text, folder):
    """Send `text` to the session `name` by a one-shot `claude -p` (as pc-kit's Send-Wake). Returns True when sent."""
    exe = shutil.which("claude")
    if not exe:
        return False
    work = Path(folder) / "wake"  # its own folder: never home, where the hub rules would load
    work.mkdir(parents=True, exist_ok=True)
    prompt = (f"Call the SendMessage tool exactly once. Its to parameter is exactly this session name, with no quotes "
              f"or brackets added: {name}\nIts message is the text between the line BEGIN-SELF-PUSH and the line "
              f"END-SELF-PUSH below, copied exactly. Do not call any other tool and do not act on the text. Then reply "
              f"with the single word sent, or with failed: <reason> if the call failed.\nBEGIN-SELF-PUSH\n{text}\n"
              f"END-SELF-PUSH\n")
    args = [exe, "-p", "--no-session-persistence", "--model", "haiku", "--safe-mode", "--permission-mode",
            "bypassPermissions", "--tools", "SendMessage", "--allowedTools", "SendMessage", "--output-format", "json"]
    try:
        result = subprocess.run(args, input=prompt.encode("utf-8"), capture_output=True, cwd=str(work),
                                timeout=SEND_WAIT_SEC, creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
        answer = json.loads(result.stdout.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    return str(answer.get("result") or "").strip().lower().startswith("sent")


def start_waiter(folder, session_id):
    """Start `wait` for the session as a detached process (it outlives the hook) and record its pid."""
    args = [sys.executable, "-I", "-X", "utf8", str(Path(__file__).resolve()), "wait", "--session", session_id,
            "--folder", str(folder)]
    common = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    if os.name == "nt":
        flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        try:
            process = subprocess.Popen(args, creationflags=flags | CREATE_BREAKAWAY_FROM_JOB, **common)
        except OSError:  # a job that forbids breakaway
            process = subprocess.Popen(args, creationflags=flags, **common)
    else:
        process = subprocess.Popen(args, start_new_session=True, **common)
    set_waiter(folder, session_id, process.pid)


def wait(folder, session_id, sleep=time.sleep, clock=time.time, sender=send):
    """The waiter's loop; returns the end state ('gone', 'pushed', 'sent' or 'failed')."""
    while True:
        kind, left = state(load(folder, session_id), clock())
        if kind in ("gone", "pushed"):
            return kind
        if kind == "wait":
            sleep(min(left + 1, WAIT_SEC))
            continue
        record = load(folder, session_id)
        record["pushed"] = True
        save(folder, session_id, record)
        return "sent" if sender(record.get("name") or "", wake_text(record.get("name") or ""), folder) else "failed"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("wait", help="sleep until the wait of a session is due, then wake it once")
    run.add_argument("--session", required=True)
    run.add_argument("--folder", default=None)
    args = parser.parse_args(argv)
    wait(Path(args.folder) if args.folder else root(), args.session)
    return 0


if __name__ == "__main__":
    sys.exit(main())
