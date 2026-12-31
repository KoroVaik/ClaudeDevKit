"""Lint the ClaudeDevKit marketplace: manifests, hooks, the migrations list, skills, agents, slot tables and project
profiles (including the `## documentation` settings table)."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

CORE_PLUGIN = "dev-kit"
RULES_PLUGIN = "rules-kit"  # its `scripts/subscriptions.py` reads the rule sets' subscription files
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins" / CORE_PLUGIN / "scripts"))
import check_docs  # noqa: E402  the documentation settings are validated by the code that reads them
import migrations  # noqa: E402  the migrations list is validated by the code that reads it
import scheduled_wakes  # noqa: E402  the schedule lines are validated by the code that reads them
import run_app  # noqa: E402  the run-app and stop-app lists are validated by the code that runs them
sys.path.append(str(Path(__file__).resolve().parent.parent / "plugins" / RULES_PLUGIN / "scripts"))
try:
    import practice_sources  # the useful-practice section is validated by the code that reads it
except ModuleNotFoundError:  # a marketplace without the rules plugin
    practice_sources = None
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REFERENCE = re.compile(r"^([\w-]+):([\w.-]+)$")
SEPARATOR = re.compile(r"^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$")
BLOCK_SCALARS = {">", "|", ">-", "|-"}
PROFILE_SECTIONS_SKIPPED = {"All agents", "Slots", "long commands", "memory", "schedule", "useful-practice"}
CORE_HEADER = ["Slot", "What it must do"]
EXTENSION_HEADER = ["Slot", "Skill"]
# The long form: also the plugin-relative script of the slot's command and the data folder under ~/.claude/ (or `-`),
# which dev-kit's scripts/slot_plugin.py reads.
EXTENSION_HEADER_FULL = ["Slot", "Skill", "Command", "Data"]
NONE = "-"
PROFILE_HEADER = ["Slot", "Skill or command"]
# Slots a profile may fill with several rows: commands that dev-kit-app runs in order (stop-app in reverse).
LIST_SLOTS = (run_app.START, run_app.STOP)
# Tables that a skill reads from a profile section: the section name -> the headers its tables may have.
PROFILE_TABLES = {
    "manager": [["Task", "Skill"], ["Type", "Model", "When", "Returns"]],
    "fix-bug": [["The report sounds like...", "It is a...", "UI check, if authorized"]],
    "user-check": [["Setting", "Value"]],
    "project-lead": [["Path", "How"], ["Setting", "Value"]],
}
# What the Lead does with each ignored path of a fresh worktree (the project-lead `| Path | How |` table).
WORKTREE_SETUP = ("copy", "link")


class Findings:
    def __init__(self):
        self.items = []

    def error(self, path, message):
        self.items.append(("error", str(path), message))

    def warning(self, path, message):
        self.items.append(("warning", str(path), message))

    def count(self, level):
        return sum(1 for item in self.items if item[0] == level)


def rel(root, path):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def read_text(root, path, findings):
    """Read a file as UTF-8 (a BOM is dropped); report a failure and return None."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        findings.error(rel(root, path), f"not valid UTF-8: {exc.reason}")
    except OSError as exc:
        findings.error(rel(root, path), f"cannot read file: {exc.strerror}")
    return None


def read_json(root, path, findings):
    """Read a JSON object; report a failure and return None."""
    text = read_text(root, path, findings)
    if text is None:
        return None
    try:
        data = json.loads(text)
    except ValueError as exc:
        findings.error(rel(root, path), f"invalid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        findings.error(rel(root, path), "JSON root must be an object")
        return None
    return data


def strip_quotes(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_frontmatter(text):
    """Return the simple `key: value` fields between the leading `---` lines, or None."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        match = re.match(r"^([\w-]+)\s*:\s*(.*)$", line)
        if match:
            key = match.group(1)
            value = match.group(2).strip()
            fields[key] = "" if value in BLOCK_SCALARS else strip_quotes(value)
        elif key and line.startswith((" ", "\t")):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return None


def strip_fences(text):
    """Blank out fenced code blocks (the fence lines included), keeping the line count."""
    lines = []
    inside = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            inside = not inside
            lines.append("")
        else:
            lines.append("" if inside else line)
    return "\n".join(lines)


def table_cells(line):
    return [cell.strip().replace("`", "").strip() for cell in line.strip().strip("|").split("|")]


def parse_table(text):
    """Return (header, rows) of the first table in text, or None.

    A table is a run of contiguous `|` lines outside fenced code. It must have a `|---|`
    separator as its second line; without one there is no usable header.
    """
    block = []
    for line in strip_fences(text).splitlines():
        if line.lstrip().startswith("|"):
            block.append(line)
        elif block:
            break
    if len(block) < 2 or not SEPARATOR.match(block[1].strip()):
        return None
    return table_cells(block[0]), [table_cells(line) for line in block[2:]]


def parse_tables(text):
    """Return (header, rows) of every table in text; header is None for a block without a |---| separator."""
    blocks, block = [], []
    for line in strip_fences(text).splitlines() + [""]:
        if line.lstrip().startswith("|"):
            block.append(line)
        elif block:
            blocks.append(block)
            block = []
    tables = []
    for block in blocks:
        if len(block) < 2 or not SEPARATOR.match(block[1].strip()):
            tables.append((None, []))
        else:
            tables.append((table_cells(block[0]), [table_cells(line) for line in block[2:]]))
    return tables


def section(text, title):
    """Return the body of the `## title` section, or None if there is no such section."""
    body = []
    inside = False
    for line in strip_fences(text).splitlines():
        heading = re.match(r"^##\s+(.*?)\s*$", line)
        if heading:
            if inside:
                break
            inside = heading.group(1) == title
        elif inside:
            body.append(line)
    return "\n".join(body) if inside else None


def headings(text):
    return [m.group(1) for m in re.finditer(r"^##\s+(.*?)\s*$", strip_fences(text), re.MULTILINE)]


def tracked_plugin_names(root):
    """Names of the plugins/ folders that hold a file git tracks, or None when root is not a git checkout. An untracked
    folder (a stub kept at an old plugin path for sessions started before a merge) is no plugin of the marketplace."""
    try:
        result = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", "plugins"], capture_output=True,
                                timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return {Path(name).parts[1] for name in result.stdout.decode("utf-8", "replace").split("\0")
            if len(Path(name).parts) > 2}


def plugin_dirs(root):
    tracked = tracked_plugin_names(root)
    return sorted(p for p in (root / "plugins").glob("*") if p.is_dir() and (tracked is None or p.name in tracked))


def skill_names(root, plugin):
    folders = (root / "plugins" / plugin / "skills").glob("*")
    return {folder.name for folder in folders if (folder / "SKILL.md").is_file()}


def agent_names(root, plugin):
    return {agent.stem for agent in (root / "plugins" / plugin / "agents").glob("**/*.md")}


def check_entry(root, where, entry, names, findings):
    """Check one marketplace entry; return its resolved source folder or None."""
    if not isinstance(entry, dict):
        findings.error(where, "plugin entry must be an object")
        return None
    name = entry.get("name")
    if not isinstance(name, str) or not name:
        findings.error(where, "plugin entry without a name")
        return None
    if name in names:
        findings.error(where, f"plugin '{name}' is listed twice")
    names.add(name)
    source = entry.get("source")
    if not isinstance(source, str) or not source:
        findings.error(where, f"plugin {name}: source must be a non-empty string")
        return None
    manifest = root / source / ".claude-plugin" / "plugin.json"
    if not manifest.is_file():
        findings.error(where, f"plugin {name}: {rel(root, manifest)} not found")
    else:
        data = read_json(root, manifest, findings)
        if data is not None and data.get("name") != name:
            findings.error(rel(root, manifest), f"name '{data.get('name')}' differs from marketplace entry '{name}'")
    return (root / source).resolve()


def check_marketplace(root, findings):
    """Return the names of the marketplace entries."""
    path = root / ".claude-plugin" / "marketplace.json"
    where = rel(root, path)
    data = read_json(root, path, findings)
    if data is None:
        return set()
    entries = data.get("plugins")
    if not isinstance(entries, list) or not entries:
        findings.error(where, "plugins list is missing or empty")
        return set()
    names = set()
    sources = {check_entry(root, where, entry, names, findings) for entry in entries}
    for folder in plugin_dirs(root):
        if folder.resolve() not in sources:
            findings.error(rel(root, folder), "folder is not referenced by any marketplace entry")
    return names


ARG_PLACEHOLDER = re.compile(r"\$(?:\d|ARGUMENTS)")


def check_placeholders(where, text, findings):
    # Claude Code replaces argument placeholders in a skill or agent body: plugins/dev-kit/claude-facts.md,
    # "Claude Code replaces `$1` and `$ARGUMENTS` in a skill or agent body".
    for number, line in enumerate(text.splitlines(), 1):
        if ARG_PLACEHOLDER.search(line):
            findings.error(where, f"line {number}: argument placeholder ($<digit> or $ARGUMENTS) is replaced on a call; write money as '1 USD'")


def check_skills(root, findings):
    for folder in sorted(p for p in root.glob("plugins/*/skills/*") if p.is_dir()):
        skill = folder / "SKILL.md"
        where = rel(root, skill)
        if not skill.is_file():
            findings.error(rel(root, folder), "SKILL.md not found")
            continue
        text = read_text(root, skill, findings)
        if text is None:
            continue
        check_placeholders(where, text, findings)
        fields = parse_frontmatter(text)
        if fields is None:
            findings.error(where, "missing or unclosed frontmatter")
            continue
        description = fields.get("description", "")
        if not description:
            findings.error(where, "description is missing or empty")
        elif not description.startswith("Use when"):
            findings.error(where, "description must start with 'Use when'")
        if fields.get("name") and fields["name"] != folder.name:
            findings.error(where, f"name '{fields['name']}' differs from folder '{folder.name}'")


def check_agents(root, findings):
    for agent in sorted(p for p in root.glob("plugins/*/agents/**/*.md") if p.is_file()):
        where = rel(root, agent)
        text = read_text(root, agent, findings)
        if text is None:
            continue
        check_placeholders(where, text, findings)
        fields = parse_frontmatter(text)
        if fields is None:
            findings.error(where, "missing or unclosed frontmatter")
            continue
        for key in ("name", "description", "model"):
            if not fields.get(key):
                findings.error(where, f"{key} is missing or empty")
        if fields.get("name") and fields["name"] != agent.stem:
            findings.error(where, f"name '{fields['name']}' differs from file name '{agent.stem}'")


def check_migrations(root, findings):
    path = root / "plugins" / CORE_PLUGIN / "migrations.md"
    where = rel(root, path)
    if not path.is_file():
        findings.error(where, "migrations file not found")
        return
    text = read_text(root, path, findings)
    if text is None:
        return
    try:
        migrations.parse(text)
    except migrations.Problem as exc:
        findings.error(where, str(exc))


def load_subscriptions(root):
    """The rules-kit parser of subscription files, loaded by path (no plugin is on the import path), or None when
    the marketplace has no rules-kit scripts."""
    path = root / "plugins" / RULES_PLUGIN / "scripts" / "subscriptions.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("rules_kit_subscriptions", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_subscriptions(root, plugins, findings):
    """Every plugin folder has a valid `rules-subscription.md` (the parser of rules-kit says what valid is), named for
    its folder, whose Files rows match files of the plugin and whose part kinds name skills, agents and plugins that
    exist."""
    parser = load_subscriptions(root)
    if parser is None:
        return
    for folder in plugin_dirs(root):
        path = folder / parser.FILE_NAME
        where = rel(root, path)
        if not path.is_file():
            findings.error(rel(root, folder), f"{parser.FILE_NAME} not found")
            continue
        try:
            subscription = parser.load(path, folder)
        except parser.Problem as exc:
            findings.error(where, str(exc))
            continue
        if subscription.name != folder.name:
            findings.error(where, f"set name '{subscription.name}' differs from folder '{folder.name}'")
        files = [file.relative_to(folder).as_posix() for file in folder.rglob("*") if file.is_file()]
        for rule in subscription.files:
            if not any(subscription.glob(rule.pattern).match(file) for file in files):
                findings.error(where, f"Files row '{rule.pattern}' matches no file of the plugin")
            for kind, name in rule.kinds:
                plugin, _, short = name.partition(":")
                if plugin not in plugins:
                    findings.error(where, f"part kind '{kind} {name}': '{plugin}' is not a marketplace plugin")
                elif kind == "skill" and short not in skill_names(root, plugin):
                    findings.error(where, f"part kind 'skill {name}': no such skill")
                elif kind == "agent" and short not in agent_names(root, plugin):
                    findings.error(where, f"part kind 'agent {name}': no such agent")


def check_hooks(root, findings):
    for path in sorted(root.glob("plugins/*/hooks/hooks.json")):
        read_json(root, path, findings)


def read_slot_table(root, path, header, findings):
    """Return the rows of the slot table at the top of a slots file, or None after reporting."""
    text = read_text(root, path, findings)
    if text is None:
        return None
    table = parse_table(text)
    if table is None or table[0] != header:
        shown = "| " + " | ".join(header) + " |"
        findings.error(rel(root, path), f"table with header '{shown}' and a |---| separator not found")
        return None
    return table[1]


def check_core_slots(root, findings):
    """Return the list of core slot names."""
    path = root / "plugins" / CORE_PLUGIN / "slots.md"
    if not path.is_file():
        findings.error(rel(root, path), "core slots file not found")
        return []
    rows = read_slot_table(root, path, CORE_HEADER, findings)
    slots = []
    for row in rows or []:
        name = row[0]
        if not KEBAB.match(name):
            findings.error(rel(root, path), f"slot '{name}' is not kebab-case")
        if name in slots:
            findings.error(rel(root, path), f"slot '{name}' is listed twice")
        slots.append(name)
    return slots


def check_extension_slots(root, plugins, core_slots, findings):
    filled = {}
    for plugin_dir in plugin_dirs(root):
        path = plugin_dir / "slots.md"
        if plugin_dir.name == CORE_PLUGIN or not path.is_file():
            continue
        where = rel(root, path)
        text = read_text(root, path, findings)
        if text is None:
            continue
        table = parse_table(text)
        if table is None or table[0] not in (EXTENSION_HEADER, EXTENSION_HEADER_FULL):
            findings.error(where, "table with header '| Slot | Skill |' (or '| Slot | Skill | Command | Data |') and a "
                                  "|---| separator not found")
            continue
        for row in table[1]:
            row = row + [NONE] * (4 - len(row)) if table[0] == EXTENSION_HEADER_FULL else row
            slot, skill_ref = row[0], row[1] if len(row) > 1 else ""
            if slot not in core_slots:
                findings.error(where, f"slot '{slot}' is not in the core list")
            if table[0] == EXTENSION_HEADER_FULL:
                check_slot_command_data(plugin_dir, where, slot, skill_ref, row[2], row[3], findings)
            reference = REFERENCE.match(skill_ref)
            if skill_ref == NONE and table[0] == EXTENSION_HEADER_FULL:
                pass  # a slot filled by a command or data only
            elif not reference or reference.group(1) not in plugins:
                findings.error(where, f"skill '{skill_ref}' must be <plugin>:<skill> of a marketplace plugin")
            elif reference.group(2) not in skill_names(root, reference.group(1)):
                findings.error(where, f"skill '{skill_ref}' does not exist")
            if slot in filled and filled[slot] != plugin_dir.name:
                findings.warning(where, f"slot '{slot}' is also filled by {filled[slot]}")
            filled.setdefault(slot, plugin_dir.name)


def check_slot_command_data(plugin_dir, where, slot, skill_ref, command, data, findings):
    """The Command cell is `-` or a plugin-relative file that exists; Data is `-` or a kebab-case folder
    name; a row whose Skill is `-` needs a Command or a Data."""
    if command != NONE:
        script = command.strip("`")  # table_cells already drops the backticks of a cell
        if not script or not (plugin_dir / script).is_file():
            findings.error(where, f"slot '{slot}': command '{command}' must be `-` or a file of the plugin")
    if data != NONE and not KEBAB.match(data):
        findings.error(where, f"slot '{slot}': data '{data}' must be `-` or a kebab-case folder name")
    if skill_ref == NONE and command == NONE and data == NONE:
        findings.error(where, f"slot '{slot}': a row with skill `-` needs a command or data")


def role_exists(root, plugins, name):
    """True if name is an agent or skill of a marketplace plugin; `plugin:name` is looked up in that plugin."""
    reference = REFERENCE.match(name)
    if reference:
        plugin, short = reference.groups()
        return plugin in plugins and short in skill_names(root, plugin) | agent_names(root, plugin)
    return any(name in skill_names(root, p) | agent_names(root, p) for p in plugins)


def check_profile_value(root, plugins, where, value, findings):
    if not value:
        findings.error(where, "slot with an empty value")
        return
    value = value.removeprefix("/")
    plugin = next((p for p in plugins if value.startswith((p + ":", p + "/"))), None)
    if plugin is None:
        return
    reference = REFERENCE.match(value)
    if not reference:
        findings.error(where, f"'{value}' must be written as <plugin>:<name>")
    elif reference.group(2) not in skill_names(root, plugin) | agent_names(root, plugin):
        findings.error(where, f"'{value}' is not a skill or agent of {plugin}")


def check_profile_tables(root, plugins, where, text, findings):
    """Check the tables of the profile sections that a skill reads (PROFILE_TABLES)."""
    for name, allowed in PROFILE_TABLES.items():
        body = section(text, name)
        for header, rows in parse_tables(body) if body is not None else []:
            if header not in allowed:
                shown = " or ".join("| " + " | ".join(h) + " |" for h in allowed)
                findings.error(where, f"section '{name}': table must have header {shown} and a |---| separator")
                continue
            for row in rows:
                if len(row) != len(header):
                    findings.error(where, f"section '{name}': row '{row[0]}' has {len(row)} cells, expected {len(header)}")
                elif name == "project-lead" and header == ["Path", "How"] and row[1].strip("` ") not in WORKTREE_SETUP:
                    findings.error(where, f"section 'project-lead': row '{row[0]}' must say {' or '.join(WORKTREE_SETUP)}, not '{row[1]}'")
                elif name == "project-lead" and header == ["Setting", "Value"] and row[0] == migrations.ROW \
                        and not re.fullmatch(r"\d+", row[1]):
                    findings.error(where, f"section 'project-lead': '{migrations.ROW}' must be a whole number, not '{row[1]}'")
                elif name == "manager":
                    column = 0 if header[0] == "Type" else 1
                    for value in filter(None, (v.strip() for v in row[column].split(","))):
                        check_profile_value(root, plugins, where, value, findings)


def check_slot_lists(where, text, findings):
    """A slot has one row, except the list slots, whose rows must each be one command when there are several."""
    rows = run_app.slot_rows(text)
    for slot in dict.fromkeys(name for name, _ in rows):
        values = [value for name, value in rows if name == slot]
        if len(values) < 2:
            continue
        if slot not in LIST_SLOTS:
            findings.error(where, f"slot '{slot}' is filled twice; only {' and '.join(LIST_SLOTS)} take a list")
            continue
        for value in values:
            if run_app.command_of(value) is None:
                findings.error(where, f"{slot}: a list row must be one command in backticks, not '{value}'")
    if any(name == run_app.STOP for name, _ in rows) and not any(name == run_app.START for name, _ in rows):
        findings.warning(where, f"{run_app.STOP} is filled but {run_app.START} is not")


def check_profile(root, plugins, core_slots, profile, findings):
    where = rel(root, profile)
    text = read_text(root, profile, findings)
    if text is None:
        return
    slots_body = section(text, "Slots")
    if slots_body is not None:
        table = parse_table(slots_body)
        if table is None or table[0] != PROFILE_HEADER:
            findings.error(where, "Slots table with header '| Slot | Skill or command |' and a |---| separator not found")
        for row in table[1] if table and table[0] == PROFILE_HEADER else []:
            if row[0] not in core_slots:
                findings.error(where, f"slot '{row[0]}' is not in the core list")
            check_profile_value(root, plugins, where, row[1] if len(row) > 1 else "", findings)
        check_slot_lists(where, text, findings)
    check_profile_tables(root, plugins, where, text, findings)
    for message in check_docs.profile_errors(text):
        findings.error(where, f"documentation section: {message}")
    for line in scheduled_wakes.parse(text)[1]:
        findings.error(where, f"schedule section: bad line: {line}")
    for message in practice_sources.profile_errors(text) if practice_sources else []:
        findings.error(where, f"useful-practice section: {message}")
    for heading in headings(text):
        if heading not in PROFILE_SECTIONS_SKIPPED and not role_exists(root, plugins, heading):
            findings.error(where, f"section '{heading}' names no agent or skill of a marketplace plugin")


def newest_migration(root):
    """The number of the newest entry of the migrations file; 0 when the file is missing or malformed."""
    try:
        entries = migrations.parse((root / "plugins" / CORE_PLUGIN / "migrations.md").read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, migrations.Problem):
        return 0
    return entries[-1][0] if entries else 0


def pending_migration(root, folder):
    """The first migration the project has not applied, or None when it is at the newest level (or unreadable)."""
    try:
        applied = migrations.applied_level(folder)
    except migrations.Problem:
        return None
    return applied + 1 if applied < newest_migration(root) else None


def check_profiles(root, plugins, core_slots, projects, findings):
    for project, folder in projects.items():
        profile = Path(folder) / ".claude" / "dev-kit.md"
        if not profile.is_file():
            findings.warning(project, f"no profile at {profile} (not yet migrated)")
            continue
        found = Findings()
        check_profile(root, plugins, core_slots, profile, found)
        pending = pending_migration(root, folder)
        for level, path, message in found.items:
            if level == "error" and pending is not None:
                findings.warning(path, f"{message} (migration {pending} pending)")
            else:
                findings.items.append((level, path, message))


def load_projects(root, findings):
    path = root / "tools" / "projects.json"
    if not path.is_file():
        return {}
    data = read_json(root, path, findings) or {}
    bad = [name for name, folder in data.items() if not isinstance(folder, str)]
    for name in bad:
        findings.error(rel(root, path), f"project '{name}': folder must be a string")
    return {name: folder for name, folder in data.items() if name not in bad}


# A call that starts a Claude session or turn, by kind; a match right after a backtick is prose.
START_CALLS = {
    "bg": re.compile(r"""(?<!`)(?:['"]--bg['"]|\bclaude\s+--bg\b)"""),
    "respawn": re.compile(r"""(?<!`)(?:['"]respawn['"]|\bclaude\s+(?:respawn|attach|remote-control)\b)"""),
    "print": re.compile(r"""(?<!`)(?:['"]-p['"]\s*,\s*['"]--|\bclaude(?:\.exe|\.cmd)?\s+-p\b)"""),
    "args": re.compile(r"""\bclaude\s+@\w+|(?:Invoke-Bounded|Start-Process\s+-FilePath|&)\s+\$(?:ClaudeExe|WakeExe)\b"""),
    "send": re.compile(r"""\bSend-Wake\s+[($]"""),
    "task": re.compile(r"""\bRegister-ScheduledTask\s+-|\bschtasks\b.*/create""", re.I),
}
START_CODE = {".py", ".ps1", ".mjs", ".cjs", ".js", ".sh", ".cmd"}
START_NOTES = re.compile(r"\b(?:CronCreate|ScheduleWakeup|RemoteTrigger)\b|\bclaude (?:--bg|respawn)\b|\brules-kit start\b")
START_NOTES_SKIPPED = {"dev-kit/claude-facts.md"}  # it records how the apps behave, it tells no session to start one
START_KINDS = ("auto", "owner", "calm")
NOT_A_CHECK = re.compile(r"^\s*(?:function|def|import|from)\b|^\s*(?:#|//)")


def looks_at_stop(text, check):
    """Whether a code line uses the stop check: its definition, an import and a comment do not count."""
    wanted = re.compile(r"(?<![\w-])" + re.escape(check) + r"(?![\w-])")
    return any(wanted.search(re.split(r"\s#", line)[0]) for line in text.splitlines() if not NOT_A_CHECK.match(line))


def start_calls(text):
    """{kind: count} of the start calls in a code file, comment lines left out."""
    found = {}
    for line in text.splitlines():
        if line.lstrip().startswith(("#", "//")):
            continue
        for kind, pattern in START_CALLS.items():
            hits = len(pattern.findall(line))
            if hits:
                found[kind] = found.get(kind, 0) + hits
    return found


def check_autostart(root, findings):
    """Every start of a Claude session or turn in the plugins is named in dev-kit's autostart.json, and each automatic
    one holds its stop check, so the owner's full stop (`dev-kit-autostart stop`) misses none."""
    path = root / "plugins" / CORE_PLUGIN / "autostart.json"
    if not path.is_file():
        return
    where = rel(root, path)
    data = read_json(root, path, findings) or {}
    listed, notes = {}, set()
    for item in data.get("starters") or []:
        name = item.get("id")
        if item.get("kind") not in START_KINDS or not item.get("title") or not item.get("when"):
            findings.error(where, f"starter '{name}': needs kind ({', '.join(START_KINDS)}), title and when")
        for site in item.get("sites") or []:
            file, kind, count = site.split("#")
            listed[(file, kind)] = listed.get((file, kind), 0) + int(count)
        notes.update(item.get("notes") or [])
        if item.get("kind") == "auto":
            file, _, check = str(item.get("guard") or "").partition("#")
            code = root / "plugins" / file
            text = code.read_text(encoding="utf-8-sig", errors="replace") if file and code.is_file() else ""
            if not check or not looks_at_stop(text, check):
                findings.error(where, f"starter '{name}': its stop check '{check}' is not in '{file}'")
    actual = {}
    for path in sorted((root / "plugins").rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or "node_modules" in path.parts:
            continue
        file = path.relative_to(root / "plugins").as_posix()
        if path.suffix in START_CODE or path.parent.name == "bin" or path.name == "hooks.json":
            for kind, count in start_calls(path.read_text(encoding="utf-8-sig", errors="replace")).items():
                actual[(file, kind)] = count
        elif path.suffix == ".md" and file not in START_NOTES_SKIPPED | notes \
                and START_NOTES.search(path.read_text(encoding="utf-8-sig", errors="replace")):
            findings.error(f"plugins/{file}", "tells a session to set a timer or start a session: name the file in the "
                                              "`notes` of a starter in plugins/dev-kit/autostart.json")
    for key in sorted(set(actual) | set(listed)):
        have, said = actual.get(key, 0), listed.get(key, 0)
        if have != said:
            findings.error(f"plugins/{key[0]}", f"{have} start call(s) of kind '{key[1]}', autostart.json lists {said}: an "
                           "automatic start must be in that list and look at the owner's stop before it runs")


def lint(root, projects=None):
    """Run every check; projects maps a project name to its folder (None reads tools/projects.json)."""
    root = Path(root)
    findings = Findings()
    if projects is None:
        projects = load_projects(root, findings)
    plugins = check_marketplace(root, findings)
    check_hooks(root, findings)
    check_autostart(root, findings)
    check_subscriptions(root, plugins, findings)
    check_migrations(root, findings)
    check_skills(root, findings)
    check_agents(root, findings)
    core_slots = check_core_slots(root, findings)
    check_extension_slots(root, plugins, core_slots, findings)
    check_profiles(root, plugins, core_slots, projects, findings)
    return findings


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    root = Path(__file__).resolve().parent.parent
    findings = lint(root)
    for level, path, message in findings.items:
        print(f"{level}: {path}: {message}")
    errors, warnings = findings.count("error"), findings.count("warning")
    print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
