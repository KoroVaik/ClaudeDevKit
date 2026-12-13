"""Copy of dev-kit's scripts/slot_plugin.py, keep equal (tools/tests/test_slot_plugin.py compares the code below this
doc). Find the plugin that fills a slot, its command and its data folder: this plugin names no other add-on, it reads
the add-ons' `slots.md` tables (`| Slot | Skill | Command | Data |`, see dev-kit's slots.md) and runs their command as
a process; it never imports their code. spend-kit also uses `candidates()` to find the sibling plugins'
`experiments.json` (experiments.py).

    folder(slot) -> Path | None     the sibling plugin folder whose slots.md fills `slot`: the repository layout
                                    `plugins/*`, or the newest version folder in the plugin cache
                                    `<marketplace>/<plugin>/<version>`; any copy of this file
                                    finds the same (several can be imported in one process)
    command(slot) -> list | None    the argv that runs the slot's command (add the subcommand): env
                                    DEV_KIT_SLOT_<SLOT>_BIN (a script path), else the plugin's Command script; None
                                    when there is none
    name(slot) -> str | None        the plugin's name from its `.claude-plugin/plugin.json`
    run(slot, args, timeout) -> CompletedProcess | None
                                    run the command with `args` and capture its output as UTF-8; None when there is no
                                    command, it cannot start or runs over `timeout` seconds
    data_dir(slot, home=None) -> Path | None
                                    `<home>/.claude/<Data>`; env DEV_KIT_SLOT_<SLOT>_DATA overrides it; None when no
                                    plugin gives the slot a Data folder
    data_name(slot) -> str | None   the bare Data cell (no env), for a reader that has its own `.claude` folder

<SLOT> is the slot name upper-case with `-` as `_` (paid-api -> PAID_API). Nothing runs on import."""
import json
import os
import subprocess
import sys
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000
NONE = "-"
HEADER = ["Slot", "Skill", "Command", "Data"]
# Old names, kept for running setups: the env variables the earlier per-plugin clients read (env name -> (slot, kind)).
OLD_ENV = {
    "RULES_KIT_BIN": ("retro", "BIN"),
    "SPEND_KIT_BIN": ("paid-api", "BIN"),
    "RULES_KIT_DIR": ("retro", "DATA"),
    "SPEND_KIT_DIR": ("paid-api", "DATA"),
}


def env_name(slot, kind):
    """`DEV_KIT_SLOT_<SLOT>_<kind>`."""
    return f"DEV_KIT_SLOT_{slot.upper().replace('-', '_')}_{kind}"


def env_value(slot, kind):
    """The env override of `slot`'s BIN or DATA, the old names read after the new one; None when unset."""
    names = [env_name(slot, kind)] + [old for old, key in OLD_ENV.items() if key == (slot, kind)]
    return next((os.environ[name] for name in names if os.environ.get(name)), None)


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def rows(plugin):
    """slot -> (command, data) of the plugin folder's slots.md table; {} for a missing file or another table."""
    try:
        lines = (plugin / "slots.md").read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return {}
    table = [line for line in lines if line.lstrip().startswith("|")]
    if not table or cells(table[0])[:2] != HEADER[:2]:
        return {}
    found = {}
    for line in table[2:]:
        row = cells(line) + [NONE] * 4
        found.setdefault(row[0], (row[2], row[3]))
    return found


def candidates():
    """The sibling plugin folders: the repository layout first, then the newest version of each cached plugin."""
    plugin = Path(__file__).resolve().parents[1]
    try:
        found = [p for p in sorted(plugin.parent.iterdir()) if p.is_dir()]  # this plugin too: every copy finds the same
    except OSError:
        found = []
    market = plugin.parent.parent  # cache layout: <marketplace>/<plugin>/<version>
    try:
        others = sorted(market.iterdir())
    except OSError:
        others = []
    for other in others:
        try:
            if other == plugin.parent or not other.is_dir():
                continue
            versions = [p for p in other.iterdir() if (p / "slots.md").is_file()]
            if versions:
                found.append(max(versions, key=lambda p: (p / "slots.md").stat().st_mtime))
        except OSError:
            continue
    return found


def lookup(slot):
    """(plugin folder, command cell, data cell) of the first sibling that fills `slot`, or None."""
    for plugin in candidates():
        row = rows(plugin).get(slot)
        if row:
            return plugin, *row
    return None


def folder(slot):
    """The plugin folder that fills `slot`, or None (see the module doc)."""
    found = lookup(slot)
    return found[0] if found else None


def name(slot):
    """The plugin name (its `.claude-plugin/plugin.json` "name") that fills `slot`, or None."""
    found = folder(slot)
    if not found:
        return None
    try:
        return json.loads((found / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8-sig"))["name"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def command(slot):
    """The argv that runs `slot`'s command, or None (see the module doc)."""
    script = env_value(slot, "BIN")
    if not script:
        found = lookup(slot)
        if found and found[1] != NONE:
            script = str(found[0] / found[1].strip("`"))
    return [sys.executable, "-X", "utf8", script] if script and Path(script).is_file() else None


def run(slot, args, timeout):
    """Run `slot`'s command with `args`; the finished process with its text output, or None (see the module doc)."""
    argv = command(slot)
    if not argv:
        return None
    try:
        return subprocess.run([*argv, *args], capture_output=True, timeout=timeout, encoding="utf-8", errors="replace",
                              creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    except (OSError, subprocess.SubprocessError):
        return None


def data_dir(slot, home=None):
    """`<home>/.claude/<Data>` of `slot`'s plugin, or the env override; None when there is none."""
    override = env_value(slot, "DATA")
    if override:
        return Path(override)
    found = data_name(slot)
    return Path(home or Path.home()) / ".claude" / found if found else None


def data_name(slot):
    """The bare Data folder name of `slot`'s plugin (for a reader with its own `.claude` folder), or None; no env."""
    found = lookup(slot)
    return found[2] if found and found[2] != NONE else None
