"""Install check of dev-kit: what the user's global rules and the plugin's own rule files cite must resolve.

    dev-kit-install-check                 print the problems, one per line (nothing when all resolve)
    dev-kit-install-check --hook          SessionStart: the claude-facts pointer line every session, one line when
                                          the agent-kit plugin is not enabled (user, project and local
                                          `enabledPlugins` merged), one on problems, one on a due rules check
    dev-kit-install-check --mark-checked  record the plugin version and the global rules' hash as checked

Read: the global rules (`~/.claude/CLAUDE.md`, `~/.claude/docs/*.md`) and the plugin's `*.md` files. In them, a
backticked `plugin:name` whose plugin is a sibling folder or ends in `-kit` must be a skill or agent of that plugin; a
backticked bare `<name>-kit` must be a plugin folder; a backticked absolute path (`C:/...`, `~/...`) or a
`plugins/...` path of the plugin's repository must exist (a token with a placeholder `<`, `*`, `$` or `...` is left
out, and so are the state folder `~/.claude/dev-kit`, whose files appear on demand, the history paths of
`known_gone_paths` in the user's values, a `*.lock` path, which exists only for moments, and, in plugin files, another
user's home folder `C:/Users/<name>/...` and anything of a plugin that is not installed, `absent_plugin`; the user's own
rules naming such a plugin are still reported). The anchors hooks need: the
overrides file parses (`base_rules.py`) and `base-rules.json` has every key of REQUIRED. User rules are never edited.

A rules check by a model is due when the plugin version or the hash of the global rules (with agent-kit's
`values.json` and the user's `~/.claude/agent-kit.json`, `watched_files`) differs from the state
`<state root>/install-check.json` (state root: env DEV_KIT_STATE_DIR, else `~/.claude/dev-kit`); the hook then asks
the session to launch the `dev-kit:rules-checker` agent and to run `--mark-checked` after it. Any error in hook mode
ends with exit code 0 and no output."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agent_kit_path  # noqa: E402
import base_rules  # noqa: E402

PLUGIN_ROOT = HERE.parent
REQUIRED = {"lead": ("titles", "prose_titles", "advice"),  # the reply keys and templates are agent-kit's
            "texts": ("lead_nudge", "owner_session_note", "owner_session_commit_note"),
            "user_agents": (),
            "known_gone_paths": ()}
FACTS_LINE = ("Before relying on how a Claude app behaves (sessions, Remote Control, background runs, hooks, desktop or "
              "phone app), read the matching section of {path}.")
SHOWN = 8  # problems named in the hook line; the rest are counted
TICK = re.compile(r"`([^`\n]+)`")
PART = re.compile(r"^([a-z][a-z0-9-]*):([a-z][a-z0-9-]*)$")
KIT = re.compile(r"^[a-z][a-z0-9]*-kit$")
SKIP = ("<", "*", "$", "...", "{", " ")


def home():
    return Path.home()


def state_path():
    root = os.environ.get("DEV_KIT_STATE_DIR") or home() / ".claude" / "dev-kit"
    return Path(root) / "install-check.json"


def global_files():
    claude = home() / ".claude"
    files = [claude / "CLAUDE.md"] + sorted((claude / "docs").glob("*.md"))
    return [path for path in files if path.is_file()]


def plugin_files():
    return sorted(path for path in PLUGIN_ROOT.rglob("*.md") if "__pycache__" not in path.parts)


def read(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        return ""


def other_user(token):
    """Whether an absolute path lies in another user's home folder (`C:/Users/<name>/...` with another name)."""
    match = re.match(r"^[A-Za-z]:/Users/([^/]+)", token, re.IGNORECASE)
    return bool(match) and match.group(1).lower() != home().name.lower()


def absent_plugin(token, plugins_dir):
    """The plugin a token names (`<name>-kit`, `<name>-kit:part`, `plugins/<name>/...`) when it has no folder, else None."""
    match = re.match(r"^(?:plugins/([a-z][a-z0-9-]*)(?:/|$)|([a-z][a-z0-9]*-kit)(?::|$))", token)
    name = match and (match.group(1) or match.group(2))
    return name if name and not (plugins_dir / name).is_dir() else None


def cite_problem(token, plugins_dir, repo_root, gone=(), in_plugin=False):
    """Why a backticked token does not resolve, or None. `gone`: paths named in history notes (`known_gone_paths`);
    `in_plugin`: the token is in a plugin file, where another user's home path and a plugin not installed are left out."""
    token = token.strip().rstrip(".,;:")
    if any(token == path or token.startswith(path.rstrip("/") + "/") for path in gone):
        return None
    if in_plugin and (other_user(token) or absent_plugin(token, plugins_dir)):
        return None
    if token.endswith(".lock"):
        return None
    part = PART.match(token)
    if part:
        plugin, name = part.groups()
        folder = plugins_dir / plugin
        if not folder.is_dir():
            return f"plugin {plugin} not found" if plugin.endswith("-kit") else None
        if (folder / "skills" / name / "SKILL.md").is_file() or (folder / "agents" / f"{name}.md").is_file():
            return None
        return f"{token} is no skill or agent"
    if KIT.match(token):
        return None if (plugins_dir / token).is_dir() else f"plugin {token} not found"
    if any(mark in token for mark in SKIP) or "/" not in token:
        return None
    if token.startswith("~/"):
        path = home() / token[2:]
    elif re.match(r"^[A-Za-z]:/", token):
        path = Path(token)
    elif token.startswith("plugins/") and (repo_root / "plugins").is_dir():
        path = repo_root / token
    else:
        return None
    if "/.claude/dev-kit" in path.as_posix().lower():
        return None
    try:
        return None if path.exists() else f"path {token} not found"
    except OSError:
        return f"path {token} not found"


def anchor_problems():
    problems = []
    problem = base_rules.overrides_problem()
    if problem:
        problems.append(problem)
    try:
        values = base_rules.load()
    except (OSError, ValueError) as exc:
        return problems + [f"base-rules.json does not load: {exc}"]
    for key, inner in REQUIRED.items():
        if key not in values:
            problems.append(f"base rules lack key {key}")
            continue
        problems += [f"base rules lack key {key}.{name}" for name in inner
                     if not isinstance(values[key], dict) or name not in values[key]]
    return problems


def problems():
    """Every problem as `<file>: <what>`, the anchors first; each distinct one once."""
    plugins_dir, repo_root = PLUGIN_ROOT.parent, PLUGIN_ROOT.parents[1]
    found = anchor_problems()
    try:
        gone = tuple(base_rules.load().get("known_gone_paths") or ())
    except (OSError, ValueError):
        gone = ()
    for path in global_files() + plugin_files():
        in_plugin = path.is_relative_to(PLUGIN_ROOT)
        where = path.relative_to(plugins_dir if in_plugin else home() / ".claude").as_posix()
        for token in TICK.findall(read(path)):
            problem = cite_problem(token, plugins_dir, repo_root, gone, in_plugin)
            line = f"{where}: {problem}" if problem else None
            if line and line not in found:
                found.append(line)
    return found


def version():
    try:
        return json.loads(read(PLUGIN_ROOT / ".claude-plugin" / "plugin.json")).get("version", "")
    except ValueError:
        return ""


def watched_files():
    """The files whose change makes a rules check due: the global rules, agent-kit's `values.json` and `rules.md` (its
    defaults the user's values override) and the user's `~/.claude/agent-kit.json`."""
    files = global_files()
    try:
        kit = agent_kit_path.root()
    except Exception:
        kit = None
    for path in ([kit / "values.json", kit / "rules.md"] if kit else []) + [home() / ".claude" / "agent-kit.json"]:
        if path.is_file():
            files.append(path)
    return files


def rules_hash():
    digest = hashlib.sha256()
    for path in watched_files():
        digest.update(path.name.encode() + b"\0" + read(path).encode("utf-8") + b"\0")
    return digest.hexdigest()


def current():
    return {"version": version(), "hash": rules_hash()}


def check_due():
    try:
        state = json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    now = current()
    return not isinstance(state, dict) or any(state.get(key) != value for key, value in now.items())


def mark_checked():
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(current(), indent=2), encoding="utf-8")


def enabled_plugins(project):
    """Plugin keys '<plugin>@<marketplace>' set to true after merging the user, project and local settings (a later
    file wins), as Claude Code merges `enabledPlugins`."""
    merged = {}
    files = [home() / ".claude" / "settings.json"]
    if project:
        files += [Path(project) / ".claude" / "settings.json", Path(project) / ".claude" / "settings.local.json"]
    for path in files:
        try:
            data = json.loads(read(path) or "{}")
        except ValueError:
            continue
        plugins = data.get("enabledPlugins") if isinstance(data, dict) else None
        if isinstance(plugins, dict):
            merged.update(plugins)
    return {key for key, value in merged.items() if value is True}


def agent_kit_line(project):
    """One warning line when agent-kit is not enabled, else None."""
    if any(key.split("@")[0] == "agent-kit" for key in enabled_plugins(project)):
        return None
    return ("dev-kit install check, tell the user once: the agent-kit plugin is not enabled; dev-kit expects it "
            "(its Windows shell traps, script-folder and no-op command hooks moved there). Enable it with "
            "`claude plugin install agent-kit@korov-dev --scope user`.")


def hook_text(project=None):
    """The additionalContext of the SessionStart run: the claude-facts pointer, then the problems and the due check."""
    lines = [FACTS_LINE.format(path=(PLUGIN_ROOT / "claude-facts.md").as_posix())]
    missing = agent_kit_line(project)
    if missing:
        lines.append(missing)
    found = problems()
    if found:
        more = f"; and {len(found) - SHOWN} more (run dev-kit-install-check)" if len(found) > SHOWN else ""
        lines.append("dev-kit install check, tell the user once: these cited names or paths do not resolve: "
                     + "; ".join(found[:SHOWN]) + more + ".")
    if check_due():
        lines.append("dev-kit: the plugin, the user's global rules or agent-kit's values changed since the last rules check. Launch the "
                     "`dev-kit:rules-checker` agent (sonnet, from its file) in the background, pass its warning to the user, "
                     "then run `dev-kit-install-check --mark-checked` in the Bash tool, not PowerShell.")
    return "\n".join(lines)


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if "--mark-checked" in argv:
        mark_checked()
        print("Rules check recorded.")
        return
    if "--hook" in argv:
        try:
            raw = sys.stdin.read()
            try:
                call = json.loads(raw or "{}")
            except ValueError:
                call = {}
            cwd = call.get("cwd") if isinstance(call, dict) else None
            text = hook_text(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
        except Exception:
            return
        if text:
            json.dump({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}},
                      sys.stdout, ensure_ascii=False)
        return
    for line in problems():
        print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
    sys.exit(0)
