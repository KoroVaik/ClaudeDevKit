"""Which background sessions stand on a permission prompt of Claude Code, their own or a helper's.

Such a prompt comes also in `bypassPermissions` (plugins/dev-kit/claude-facts.md, "A heredoc body with `$$(` beside an rm is
held for permission"). The session's process entry (`~/.claude/sessions/<pid>.json`) then says `status: waiting`,
`waitingFor: permission prompt`, its `statusUpdatedAt` is the start, and its job's `state.json` says what waits:
`needs: approve Bash: <command>`. A prompt of the session's own turn times out after 2 minutes, a helper's stands until
someone answers. So the title changes after TITLE_SEC, and the event for the Lead and the push come after TELL_SEC.

Used by `title_count.py` (the mark), `self_push.py` (no other push meanwhile) and `sessions.py` (`check`, `held`).
The rule: docs/features/fewer-pushes.md.
"""
import json
import os
from pathlib import Path

import session_titles

WAITING_FOR = "permission prompt"
TITLE_SEC = 60
TELL_SEC = 180
NEEDS_CHARS = 160
NAME_CHARS = 70


def jobs_dir():
    base = os.environ.get("DEV_KIT_JOBS_DIR")
    return Path(base) if base else Path.home() / ".claude" / "jobs"


def _read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def since(process):
    """The epoch second a process entry's permission prompt began, or None when it stands on none."""
    if not process or process.get("status") != "waiting" or process.get("waitingFor") != WAITING_FOR:
        return None
    at = process.get("statusUpdatedAt")
    return at / 1000 if isinstance(at, (int, float)) and at > 0 else None


def needs(job):
    """What the job `job` (its short id) waits for, in one line without ` | `; '' when it does not say."""
    text = " ".join(str(_read(jobs_dir() / str(job) / "state.json").get("needs") or "").split()).replace("|", "/")
    return text if len(text) <= NEEDS_CHARS else text[:NEEDS_CHARS - 3].rstrip() + "..."


def of_agent(agent, now, least=TELL_SEC):
    """(start, what waits) of an entry of `claude agents --json` that has stood on a prompt for `least` seconds, else None."""
    if agent.get("waitingFor") != WAITING_FOR or not agent.get("pid") or not agent.get("id"):
        return None  # one with no job is the owner's own: he sees the prompt there
    start = since(_read(jobs_dir().parent / "sessions" / f"{agent['pid']}.json"))
    return (start, needs(agent["id"])) if start and now - start >= least else None


def stands(session_id, now):
    """Whether the live session `session_id` stands on a prompt now."""
    import self_push  # here: it imports this module
    for path in (jobs_dir().parent / "sessions").glob("*.json"):
        data = _read(path)
        if since(data) and now - since(data) >= 0 and self_push.pid_alive(data.get("pid")):
            job = _read(jobs_dir() / str(data.get("jobId")) / "state.json") if data.get("jobId") else {}
            if session_id in (data.get("sessionId"), job.get("sessionId"), job.get("resumeSessionId")):
                return True
    return False


def push_text(name, start, now):
    """The push to the owner: one line under 200 characters."""
    name = " ".join(session_titles.bare(name or "сесія без назви").replace("|", "/").split())
    name = name if len(name) <= NAME_CHARS else name[:NAME_CHARS - 3].rstrip() + "..."
    minutes = int((now - start) // 60)
    waited = f"{minutes} хв" if minutes < 60 else f"{minutes // 60} год"
    return f"Чекає на тебе: «{name}» - дозволь або відхили команду ({waited})"
