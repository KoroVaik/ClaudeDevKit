"""The values of dev-kit's base rules for hooks: `base-rules.json` of the plugin with the user's overrides merged over it.

    load() -> dict                 base values, deep-merged with the overrides (a broken overrides file is left out)
    overrides_path() -> Path       env DEV_KIT_OVERRIDES if set, else ~/.claude/dev-kit/overrides.json
    overrides_problem() -> str|None  why the overrides file cannot be used, None when it is missing or fine
    merge(base, extra) -> dict     an object merges key by key; any other value (lists included) replaces

Nothing runs on import."""
import json
import os
from pathlib import Path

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


def load():
    base = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    return merge(base, read_overrides()[0])
