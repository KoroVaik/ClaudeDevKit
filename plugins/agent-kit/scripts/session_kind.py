"""Whether the user talks with this session at all. The setting `no_user_title_prefixes` (agent_kit_settings.py) lists the
title prefixes of the sessions that report to a lead session and ask the user nothing; the Stop hooks `mistake-form.py`
and `question-line.py` never push such a session to ask. A title may carry marks in brackets before the prefix,
«(1) <title>». Nothing runs on import.

    asks_nobody(call) -> bool    call: the hook's JSON; False with no setting, no title or an unreadable transcript

The title is the payload's `session_title` (SessionStart and UserPromptSubmit have it; at a session's start the transcript
does not exist yet), else the transcript's latest one.
"""
import json
import re

import agent_kit_settings

# How a prompt that the user did not write begins (a host or helper notice, another session's letter, a command).
NOT_USER = ("<task-notification", "<system-reminder", "<agent-message", "<cross-session-message", "<local-command", "<command-",
            "[SYSTEM NOTIFICATION", "[SELF-PUSH]", "Another Claude session sent a message", "Stop hook feedback", "/")
MARKS_RE = re.compile(r"^(?:\([^()\s]{1,6}\)\s+)+")
TITLE_KEYS = {"custom-title": "customTitle", "agent-name": "agentName"}


def title(transcript):
    """The latest title in the transcript; '' when it has none."""
    found = ""
    with open(transcript, encoding="utf-8", errors="replace") as rows:
        for row in rows:
            if '"custom-title"' not in row and '"agent-name"' not in row:
                continue
            try:
                entry = json.loads(row)
            except ValueError:
                continue
            key = TITLE_KEYS.get(entry.get("type")) if isinstance(entry, dict) else None
            found = str(entry.get(key) or found) if key else found
    return found


def asks_nobody(call):
    prefixes = tuple(agent_kit_settings.load(call.get("cwd"))["no_user_title_prefixes"])
    if not prefixes:
        return False
    try:
        found = call.get("session_title") or title(call.get("transcript_path"))
        return MARKS_RE.sub("", str(found).strip()).startswith(prefixes)
    except (OSError, TypeError):
        return False
