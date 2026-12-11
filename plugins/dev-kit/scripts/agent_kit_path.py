"""Where agent-kit lives, for the dev-kit code that reads agent-kit's values or loads its word caps hook.

    root() -> Path|None     the agent-kit plugin folder: the sibling folder `agent-kit` (this repository, a directory
                            marketplace), else the first installPath of `agent-kit@*` in
                            ~/.claude/plugins/installed_plugins.json; None when neither has `scripts/agent_kit_values.py`
    load(relative, name)    the module at `<root>/<relative>`, or None when agent-kit is missing

rules-kit keeps its own copy of this lookup (plugins/rules-kit/scripts/user_values.py). Nothing runs on import."""
import importlib.util
import json
from pathlib import Path

MARK = Path("scripts") / "agent_kit_values.py"


def root():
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


def load(relative, name):
    folder = root()
    if folder is None:
        return None
    spec = importlib.util.spec_from_file_location(name, folder / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
