"""The user's values for rules-kit's talk check: agent-kit's reply values when agent-kit is present, else DEFAULTS with
the user's overrides merged over them.

agent-kit is found as the sibling folder `agent-kit` (this repository, a directory marketplace), else as the
installPath of `agent-kit@*` in ~/.claude/plugins/installed_plugins.json; its `scripts/agent_kit_values.py` is loaded by
its path (a copy of dev-kit's `scripts/agent_kit_path.py` lookup). The fallback reads the overrides file dev-kit's hooks
read (env DEV_KIT_OVERRIDES, else ~/.claude/dev-kit/overrides.json); DEFAULTS repeat the neutral values of agent-kit's
values.json that the talk check uses. A missing or broken file gives DEFAULTS. Nothing runs on import."""
import importlib.util
import json
import os
from pathlib import Path

DEFAULTS = {
    "language": {"force": None, "force_when_paragraph_sentences_over": None},
    "caps": {"item_words": 25, "bracket_words": 10, "list_items": 7, "reply_sentences": 8},
}
MARK = Path("scripts") / "agent_kit_values.py"


def overrides_path():
    return Path(os.environ.get("DEV_KIT_OVERRIDES") or Path.home() / ".claude" / "dev-kit" / "overrides.json")


def merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        out[key] = merge(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def agent_kit_root():
    sibling = Path(__file__).resolve().parents[2] / "agent-kit"
    if (sibling / MARK).is_file():
        return sibling
    try:
        data = json.loads((Path.home() / ".claude" / "plugins" / "installed_plugins.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    plugins = data.get("plugins") if isinstance(data, dict) else None
    for key, entries in (plugins.items() if isinstance(plugins, dict) else ()):
        if not key.startswith("agent-kit@") or not isinstance(entries, list):
            continue
        for entry in entries:
            path = entry.get("installPath") if isinstance(entry, dict) else None
            if isinstance(path, str) and path and (Path(path) / MARK).is_file():
                return Path(path)
    return None


def agent_kit_values():
    """agent-kit's merged values, or None when agent-kit is missing or fails."""
    try:
        root = agent_kit_root()
        if root is None:
            return None
        spec = importlib.util.spec_from_file_location("agent_kit_values", root / MARK)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return merge(DEFAULTS, module.load())
    except Exception:
        return None


def load():
    found = agent_kit_values()
    if found is not None:
        return found
    try:
        data = json.loads(overrides_path().read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        data = {}
    return merge(DEFAULTS, data if isinstance(data, dict) else {})
