"""The settings of agent-kit, merged in order: defaults < the user file `~/.claude/agent-kit.json` < the project file
`<project>/.claude/agent-kit.json`. The project folder is env CLAUDE_PROJECT_DIR, else the hook's `cwd`. A file that is
missing, does not parse or is not a JSON object is left out; a key with a value of the wrong type is left out too.

Keys:
    commit                "self" | "ask" | "rules" (follow the git rules the session already has); unset by default
    push                  the same values; unset by default
    scripts_folder        the folder for script files the user runs (Windows only); `~` allowed; default ~/Desktop/Claude
    process_mistakes_doc  the doc to read when the user reacts with puzzled marks; unset by default
    skip_title_prefixes   session title prefixes whose replies the word caps hook does not check; default []
    no_user_title_prefixes  title prefixes of sessions that report to a lead session and ask the user nothing
                          (session_kind.py); default []
    long_commands         extra long commands, a list of {"pattern": <regex>, "why": <text>}; default []
                          (a later file's list replaces an earlier one, as for any key)
    dated_quotes_check    true: the quotes hook refuses a dated owner quote added to a rule file; default false
    rules                 false: the session line gives only the settings, not rules.md (for users who keep their own
                          rules); default true
    narrow_helpers        extra helper types that get only the settings line on start, like the plugin's own narrow
                          helpers (NARROW in hooks/session-line.py); default []
    values               the reply values, read by agent_kit_values.py, not here
"""
import json
import os
from pathlib import Path

FILE_NAME = "agent-kit.json"
CHOICES = ("self", "ask", "rules")
DEFAULTS = {"commit": None, "push": None, "scripts_folder": "~/Desktop/Claude", "process_mistakes_doc": None,
            "skip_title_prefixes": [], "no_user_title_prefixes": [], "long_commands": [], "dated_quotes_check": False, "rules": True,
            "narrow_helpers": []}


def user_file():
    return Path.home() / ".claude" / FILE_NAME


def project_dir(cwd=None):
    folder = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    return Path(folder) if folder else None


def project_file(cwd=None):
    folder = project_dir(cwd)
    return folder / ".claude" / FILE_NAME if folder else None


def read_file(path):
    """The valid keys of one settings file; {} when the file is missing or bad."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    found = {}
    for key in ("commit", "push"):
        if data.get(key) in CHOICES:
            found[key] = data[key]
    for key in ("scripts_folder", "process_mistakes_doc"):
        if isinstance(data.get(key), str) and data[key].strip():
            found[key] = data[key].strip()
    for key in ("dated_quotes_check", "rules"):
        if isinstance(data.get(key), bool):
            found[key] = data[key]
    for key in ("skip_title_prefixes", "no_user_title_prefixes", "narrow_helpers"):
        if isinstance(data.get(key), list):
            found[key] = [p for p in data[key] if isinstance(p, str) and p.strip()]
    rows = data.get("long_commands")
    if isinstance(rows, list):
        found["long_commands"] = [{"pattern": r["pattern"], "why": r.get("why") if isinstance(r.get("why"), str) else ""}
                                  for r in rows if isinstance(r, dict) and isinstance(r.get("pattern"), str)]
    return found


def load(cwd=None):
    """The merged settings."""
    merged = dict(DEFAULTS)
    merged.update(read_file(user_file()))
    path = project_file(cwd)
    if path is not None:
        merged.update(read_file(path))
    return merged


def expand(path):
    """A settings path as a Path, with `~` expanded to the user's home."""
    text = str(path)
    if text == "~" or text.startswith(("~/", "~\\")):
        return Path.home() / text[2:]
    return Path(text)
