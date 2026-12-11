"""The values of dev-kit's base rules for hooks: agent-kit's reply values (language, caps, labels, templates,
texts.word_caps_*; `agent_kit_values.load()`, which already holds the user's values), under dev-kit's `base-rules.json`
(the lead-only keys), under the user's dev-kit overrides. Without agent-kit the reply keys and templates are missing.

    load() -> dict                 the merged values (a broken overrides file is left out)
    overrides_path() -> Path       env DEV_KIT_OVERRIDES if set, else ~/.claude/dev-kit/overrides.json
    overrides_problem() -> str|None  why the overrides file cannot be used, None when it is missing or fine
    merge(base, extra) -> dict     an object merges key by key; any other value (lists included) replaces

Nothing runs on import."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_kit_path  # noqa: E402

OVERRIDES_ENV = "DEV_KIT_OVERRIDES"
BASE_PATH = Path(__file__).resolve().parents[1] / "base-rules.json"


def overrides_path():
    return Path(os.environ.get(OVERRIDES_ENV) or Path.home() / ".claude" / "dev-kit" / "overrides.json")


def merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        else:
            out[key] = value
    return out


def read_overrides():
    """(dict, problem): the overrides object, or {} with the reason it is unusable (None when missing)."""
    path = overrides_path()
    if not path.is_file():
        return {}, None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return {}, f"overrides file {path} does not parse: {exc}"
    if not isinstance(data, dict):
        return {}, f"overrides file {path} is not a JSON object"
    return data, None


def overrides_problem():
    return read_overrides()[1]


def agent_kit_values():
    """agent-kit's merged reply values, or {} when agent-kit is missing or fails."""
    try:
        module = agent_kit_path.load(Path("scripts") / "agent_kit_values.py", "agent_kit_values")
        return module.load() if module else {}
    except Exception:
        return {}


def load():
    base = merge(agent_kit_values(), json.loads(BASE_PATH.read_text(encoding="utf-8")))
    return merge(base, read_overrides()[0])
