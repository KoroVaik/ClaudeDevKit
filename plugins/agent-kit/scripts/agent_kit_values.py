"""The reply values of agent-kit (language, caps, labels, texts.word_caps_*), merged in order: `values.json` of the
plugin < the user's values < the project's values (key `values` of `<project>/.claude/agent-kit.json`).

The user's values: env DEV_KIT_OVERRIDES when set (tests point it at a fixture), else key `values` of
`~/.claude/agent-kit.json`, else `~/.claude/dev-kit/overrides.json` (the file dev-kit read before the values moved
here). Deep merge: an object merges key by key, any other value (lists included) replaces. A file that is missing,
does not parse or is not a JSON object is left out. Other plugins (dev-kit's base_rules.py, rules-kit's
user_values.py) load this file by its path. Nothing runs on import.

    load(cwd=None) -> dict     the merged values
    merge(base, extra) -> dict
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # other plugins load this file by path
import agent_kit_settings  # noqa: E402

DEFAULTS_PATH = Path(__file__).resolve().parents[1] / "values.json"
OVERRIDES_ENV = "DEV_KIT_OVERRIDES"


def merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        out[key] = merge(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def read_object(path):
    """The JSON object of a file, or None when it is missing, broken or not an object."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def values_of(path):
    """The `values` object of an agent-kit.json, or None."""
    data = read_object(path) if path is not None else None
    found = data.get("values") if data else None
    return found if isinstance(found, dict) else None


def user_values():
    env = os.environ.get(OVERRIDES_ENV)
    if env:
        return read_object(env) or {}
    found = values_of(agent_kit_settings.user_file())
    if found is not None:
        return found
    return read_object(Path.home() / ".claude" / "dev-kit" / "overrides.json") or {}


def load(cwd=None):
    base = read_object(DEFAULTS_PATH) or {}
    base.pop("_about", None)
    merged = merge(base, user_values())
    return merge(merged, values_of(agent_kit_settings.project_file(cwd)) or {})
