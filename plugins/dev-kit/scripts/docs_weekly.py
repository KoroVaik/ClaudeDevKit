"""Start the weekly «Docs:» session of a project and keep its state (the session itself is the skill
`dev-kit:maintain-project-docs`, "Weekly background run").

    dev-kit-docs scope [--project DIR]    print what the weekly docs run checks, see below
    dev-kit-docs done [--project DIR] [--checked PATH ...]   stamp the end of the weekly docs run, see below
    dev-kit-docs items [--project DIR]    print the project's docs folder and its docs items, see below
    dev-kit-docs items --task FILE [--project DIR]   the Lead's merge check of an `M: Docs <date>` Manager, see below
    dev-kit-docs hook-start               SessionStart hook of the plugin (JSON on stdin); never fails, exit 0

`--project DIR` is any folder of the project (a worktree too; default the current folder). A project counts when its
main checkout has `.claude/dev-kit.md` with a line `## project-lead`; any other project gets exit code 2 (the hook
stays silent).

Docs folder: `<state root>/<repo-folder-name>-<10 hex>/` of `dev_kit_state.py` (env DEV_KIT_STATE_DIR, else
`~/.claude/dev-kit`; local, outside any repository). It holds `docs.json`, written atomically while the lock file
`docs.lock` exists (stale after LOCK_STALE_S, wait up to LOCK_WAIT_S; a hook that cannot get it starts nothing), and
`docs-items/<key>.md`, one file per docs item written by the weekly docs session. The keys of `docs.json`:
- `docs_started`, `docs_done`: ISO times of the last start and the last end.
- `docs_commit`: the main checkout's HEAD when the last finished run started; the changes are counted from it. `""`: no
  such commit is known (see "Base").
- `docs_start_commit`: HEAD when the present run started (the hook writes it; `scope` does when none is stored, for a
  run started by hand); `done` moves it to `docs_commit`.
- `docs_checked`: doc path -> date (YYYY-MM-DD) of its last check; `done` writes it and drops the docs that are gone.

An item file has the lines `- status: owner | open | fixed | rejected` (`owner`: the owner decides), one or more
`- seen: <YYYY-MM-DD> | <file and passage>`, and optionally `- waiting: <YYYY-MM-DD> | <what: an owner question in
PROGRESS.md, an outside event, another plan>`, set by whoever parks the item and removed when it moves.

`items` prints the docs folder path, then one line per item file:
`<key> | <status>[ | waiting: <date> | <what>][ | old: first seen <date>][ | problem: status must be one of ...]`.
`old` marks an item not `fixed` or `rejected` whose earliest `seen:` date is over OLD_ITEM_DAYS days ago; a last line
`Old items (...): <keys>` lists them for the weekly run's `ГОТОВО`. A status outside the four (a free-text one, or none:
`?`) is a problem. Exit 0.

`items --task FILE`: FILE is the task file of an `M: Docs <date>` Manager; it names each item on its own line by its file,
`docs-items/<key>.md` (a full path or any path ending so; one line per item). It prints `<key> | <status>` per named item
(`missing` when its file is gone) and exits 3, naming the ones not `fixed` or `rejected`, while any is; 0 when all are; 2
when FILE cannot be read or names no item.

Changes: the files named by the commits between the base and the main checkout's HEAD, without the commits that carry
the trailer `Docs-run: <date>` (the docs run's own fixes, its Manager's too). A file counts unless it is a document or
rule text: `docs/`, `plans/`, `ideas-evidence/`, the root `PROGRESS.md`, `BACKLOG.md` and `IDEAS.md`, any
`README.md`, `CLAUDE.md` or `claude-facts.md`, any `.claude/`.

Base: `docs_commit`. When it is missing or git does not know it, a stand-in: where HEAD stood at `docs_started`, else
at `docs_done`, by the reflog, or the last commit before that time when the reflog does not reach it. With neither stamp, or no commit that old, there is no base: the run starts, and `scope` gives only
the old docs, since nothing tells what changed.

`scope` prints, `(none)` for an empty part:

    Since: <commit>                    or: Since: no earlier run known
    ## Changed files (<n>)             the files that count, one path per line
    ## Docs for the changes (<n>)      `<doc> | changed`, `<doc> | names <path>, ...` or `<doc> | changed | names ...`
    ## Old docs (<n>)                  `<doc> | checked <date>` or `<doc> | never checked`

A doc names a file when its text has the file's path, or a feature's "Built in" has a path, folder or glob that covers
it; at most NAMED_SHOWN paths are shown, then `+<n> more`. Old docs: the OLD_DOCS docs not in the part above with the
oldest check date, the never checked first. Docs are the `.md` files the docs check (`check_docs.py`) scans, without
rule text (`CLAUDE.md`, `.claude/`, `docs/standards/`, folders `skills`, `agents`, `rules`; in a plugin also its `docs/`,
`rules.md`, `slots.md` and `messages.md`), index files (`README.md`, `index.md`), `plans/`, `PROGRESS.md`, `BACKLOG.md`
and `IDEAS.md`. Exit 1 when git fails or the docs cannot be listed.

`done` writes `docs_done`, moves `docs_start_commit` to `docs_commit` and deletes it. With none stored (a run started by
hand) it takes the commit the session's worktree (DIR) branched from, in the main checkout HEAD. `--checked` writes
today as the check date of these docs (paths from the repository root); a path that is no doc of the project is
reported and skipped, exit 0.

The docs stamps and items used to live in the retro folder (`~/.claude/dev-kit/retro/<folder>/`, env
DEV_KIT_OLD_RETRO_DIR); the first run copies the two stamps and the item files from there once (the old ones stay).
With DEV_KIT_STATE_DIR set and DEV_KIT_OLD_RETRO_DIR not, there is no old folder (tests never read the real `~/.claude`).

`hook-start`: in a project with a lead, a session titled `Retro:` or `Docs:` (or the old `Ретро:`, `Документація:`)
does nothing; otherwise it starts the background session `Docs: <repo folder>` running `/dev-kit:maintain-project-docs weekly` (with the
`--settings` file no-remote-control.json, so it stays out of the app; env DEV_KIT_DOCS_NO_START=1 skips the start, not
the stamp) when all hold: `docs_done` is older than DOCS_DAYS (or missing); `docs_started` is older than
DOCS_GUARD_HOURS (or missing), so a run that ended with no `done` is retried once a day, not at every session start;
the retro's run file (below) shows no retro session that may still run (`retro_started` younger than
START_GUARD_HOURS and newer than `last_review`) and no retro due (`retro_due`: the retro session starts first);
the retro's `retro_branch` is merged into the main checkout's HEAD (or gone) or `last_review` is older than
DOCS_MERGE_WAIT_HOURS; and a file that counts changed since the base ("Changes" above), or there is no base. So the docs
session runs on the rules the week's retro just fixed, or on its own in a week with no retro, and never in a project
where only documents changed. A start stamps `docs_started`, `docs_start_commit` and the base as `docs_commit`, so a
run that crashed is retried with the same changes. Nothing that counts, or a git call for the changes that failed or
took over GIT_TIMEOUT_S: nothing is stamped, and the next session start looks again.

The retro's run file is read as a file, never through an import of the retro slot's plugin: `<its data folder>/runs/
<project folder name>.json` (the data folder: slot_plugin.data_dir("retro"); the writer and the keys: the module doc of
that plugin's retro command, "Run file"). A missing or unreadable file means no retro ran: nothing to wait for.
"""
import argparse
import contextlib
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the launcher runs this file with runpy, which adds nothing
import dev_kit_state  # noqa: E402  the project's folder name, state folder and main checkout
import session_titles  # noqa: E402  the new and the old retro and docs title prefixes
import slot_plugin  # noqa: E402  the retro slot's data folder

RETRO_DATA_ENV = slot_plugin.env_name("retro", "DATA")
OLD_RETRO_ENV = "DEV_KIT_OLD_RETRO_DIR"
NO_START_ENV = "DEV_KIT_DOCS_NO_START"  # 1: the SessionStart hook does not start the docs session (tests)
PROFILE_LINE = "## project-lead"  # the line of `.claude/dev-kit.md` that makes a project a project with a lead
DOCS_TITLE = session_titles.DOCS  # the title this script gives the docs session it starts
SKIP_TITLES = session_titles.RETRO_PREFIXES + session_titles.DOCS_PREFIXES  # sessions that never start one
DOCS_DAYS = 7  # the weekly docs session runs once in this many days
DOCS_MERGE_WAIT_HOURS = 48  # the docs session waits this long for the retro's branch to be merged
DOCS_GUARD_HOURS = 24  # no new docs session while the last start is younger (one that ended with no `done` too)
START_GUARD_HOURS = 6  # a retro session started less than this long ago may still run (the retro's own guard)
ITEM_STATUSES = ("owner", "open", "fixed", "rejected")  # the only statuses of a docs item
CLOSED_STATUSES = ("fixed", "rejected")
OLD_ITEM_DAYS = 7  # an item not closed whose first `seen:` is older than this is marked old
SEEN_RX = re.compile(r"^- seen:\s*(\d{4}-\d{2}-\d{2})")
TASK_ITEM_RX = re.compile(r"docs-items[/\\]([\w.-]+)\.md")
LOCK_NAME = "docs.lock"
LOCK_STALE_S = 60
LOCK_WAIT_S = 2
GIT_TIMEOUT_S = 2  # each git call of the SessionStart hook (its limit is 10 s)
COMMAND_GIT_TIMEOUT_S = 60  # each git call of `scope` and `done`, which no hook runs
RUN_TRAILER = "Docs-run:"  # the trailer of the docs run's own commits
COMMIT_RX = re.compile(r"[0-9a-fA-F]{4,64}")
REFLOG_RX = re.compile(r"([0-9a-f]{40,64}) .*@\{(\d+)\}")  # `<commit> HEAD@{<unix time>}`
NOT_COUNTED_DIRS = ("docs/", "plans/", "ideas-evidence/")  # a change here starts no run
NOT_COUNTED_FILES = ("PROGRESS.md", "BACKLOG.md", "IDEAS.md")  # at the root
NOT_COUNTED_NAMES = ("CLAUDE.md", "README.md", "claude-facts.md")  # rule text and documents in any folder
WORK_LISTS = ("PROGRESS.md", "BACKLOG.md", "IDEAS.md")  # at the root; no docs of `scope`
INDEX_NAMES = ("readme.md", "index.md")
RULE_DIRS = ("skills", "agents", "rules")  # outside the root docs/: rule text
PLUGIN_RULE_NAMES = ("rules.md", "slots.md", "messages.md")
OLD_DOCS = 5  # `scope` adds this many of the docs unchecked for the longest time
NAMED_SHOWN = 3
WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
NO_REMOTE_CONTROL = Path(__file__).resolve().parent.parent / "no-remote-control.json"  # a background session the
# owner need not open starts with no Remote Control (plugins/dev-kit/claude-facts.md, "`remoteControlAtStartup: true`
# gives every new session Remote Control, with or without `--remote-control`")


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def parse_time(value):
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def older(state, key, hours):
    """True when the stamp `key` is missing or at least `hours` old."""
    stamp = parse_time(state.get(key, ""))
    return not stamp or now_utc() - stamp >= datetime.timedelta(hours=hours)


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path, data):
    """Write a JSON file atomically: a temp file of this process, then replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def is_lead_project(root):
    """Whether the checkout `root` has a `## project-lead` line in `.claude/dev-kit.md`."""
    try:
        text = (Path(root) / ".claude" / "dev-kit.md").read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False
    return any(line.strip() == PROFILE_LINE for line in text.splitlines())


def project_of(directory):
    """`(main checkout, folder name)` of the project of a folder (default the current one), or None when it has no lead."""
    start = str(Path(directory or Path.cwd()).resolve())
    root = dev_kit_state.main_checkout(start)
    if root is None or not is_lead_project(root):
        return None
    return root, dev_kit_state.folder_name(root)


def lock_age(path):
    try:
        return time.time() - path.stat().st_mtime
    except OSError:
        return None


@contextlib.contextmanager
def docs_lock(folder):
    """Hold `docs.lock` of the docs folder (made with O_EXCL; one older than LOCK_STALE_S is taken over); yields False
    after LOCK_WAIT_S seconds."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / LOCK_NAME
    deadline = time.monotonic() + LOCK_WAIT_S
    while True:
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except (FileExistsError, PermissionError):  # Windows: PermissionError while the other side deletes it
            age = lock_age(path)
            if age is not None and age > LOCK_STALE_S:
                with contextlib.suppress(OSError):
                    path.unlink()
                continue
            if time.monotonic() >= deadline:
                yield False
                return
            time.sleep(0.1)
            continue
        os.write(handle, str(os.getpid()).encode("ascii"))
        os.close(handle)
        break
    try:
        yield True
    finally:
        with contextlib.suppress(OSError):
            path.unlink()


def old_retro_dir():
    """The folder the retro kept the docs state in before, or None (see the module doc)."""
    if os.environ.get(OLD_RETRO_ENV):
        return Path(os.environ[OLD_RETRO_ENV])
    return None if os.environ.get(dev_kit_state.STATE_ENV) else Path.home() / ".claude" / "dev-kit" / "retro"


def migrate(folder, folder_name):
    """Copy the docs stamps and docs items of the old retro folder once: only what the docs folder lacks."""
    old = old_retro_dir()
    if old is None or not (old / folder_name).is_dir():
        return
    try:
        if not (folder / "docs.json").exists():
            stamps = read_json(old / folder_name / "state.json")
            kept = {key: stamps[key] for key in ("docs_started", "docs_done") if isinstance(stamps.get(key), str)}
            if kept:
                write_json(folder / "docs.json", kept)
        for source in sorted((old / folder_name / "docs-items").glob("*.md")):
            target = folder / "docs-items" / source.name
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
    except OSError:
        pass


def docs_folder(root, folder_name):
    """The project's docs folder; it exists, with the old retro folder's docs state copied in."""
    folder = dev_kit_state.project_state_dir(root, create=True)
    migrate(folder, folder_name)
    return folder


def retro_run(folder_name):
    """The retro's run file of the project as a dict (see the module doc); {} when there is none."""
    base = slot_plugin.data_dir("retro")
    return read_json(base / "runs" / f"{folder_name}.json") if base else {}


def git_ok(root, *args):
    """True when the git command exits 0; False on any other exit or failure."""
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=GIT_TIMEOUT_S,
                              creationflags=CREATE_NO_WINDOW if WINDOWS else 0).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def merged(root, branch):
    """True when `branch` is merged into the main checkout's HEAD or no longer exists (deleted after its merge). A
    git failure reads as gone; the docs session then starts at once, as it would after DOCS_MERGE_WAIT_HOURS."""
    ref = f"refs/heads/{branch}"
    return not git_ok(root, "rev-parse", "--verify", "--quiet", ref) or git_ok(root, "merge-base", "--is-ancestor",
                                                                                ref, "HEAD")


class GitError(Exception):
    """A git call that failed or timed out: nothing is known about the changes."""


class DocsError(Exception):
    """The docs of the project cannot be listed."""


def git_out(root, *args, timeout=GIT_TIMEOUT_S, allowed=(0,)):
    """`(exit code, output)` of a git command; GitError on a timeout, a failed start or an exit code not in `allowed`."""
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=timeout,
                                creationflags=CREATE_NO_WINDOW if WINDOWS else 0)
    except (OSError, subprocess.SubprocessError) as exc:
        raise GitError(f"git {args[0]}: {exc}") from exc
    if result.returncode not in allowed:
        error = result.stderr.decode("utf-8", errors="replace").strip()
        raise GitError(f"git {args[0]}: exit {result.returncode} {error}")
    return result.returncode, result.stdout.decode("utf-8", errors="replace")


def head_commit(root, timeout=GIT_TIMEOUT_S):
    return git_out(root, "rev-parse", "--verify", "HEAD^{commit}", timeout=timeout)[1].strip()


def base_commit(root, state, timeout=GIT_TIMEOUT_S):
    """The commit the changes are counted from, `""` when there is none (module doc, "Base")."""
    stored = state.get("docs_commit")
    if stored == "":
        return ""
    if isinstance(stored, str) and COMMIT_RX.fullmatch(stored):
        # exit 1: git works and does not know the commit; any other failure raises
        code, out = git_out(root, "rev-parse", "--verify", "--quiet", stored + "^{commit}", timeout=timeout,
                            allowed=(0, 1))
        if code == 0:
            return out.strip()
    stamp = parse_time(state.get("docs_started")) or parse_time(state.get("docs_done"))
    if not stamp:
        return ""
    # what HEAD was then, by the reflog: a branch commit made before the stamp but merged after it must not be the base
    for line in git_out(root, "reflog", "show", "--date=unix", "--format=%H %gd", "HEAD",
                        timeout=timeout)[1].splitlines():
        moved = REFLOG_RX.fullmatch(line.strip())
        if moved and int(moved.group(2)) <= stamp.timestamp():
            return moved.group(1)
    before = stamp.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    return git_out(root, "rev-list", "-1", f"--before={before}", "HEAD", timeout=timeout)[1].strip()


def changed_files(root, base, timeout=GIT_TIMEOUT_S):
    """Every path the commits after `base` name, without the docs run's own commits; sorted. A rename gives both names."""
    out = git_out(root, "log", "-z", "--no-renames", "--no-show-signature", "--basic-regexp", "--invert-grep",
                  f"--grep=^{RUN_TRAILER}", "--name-only", "--format=", f"{base}..HEAD", "--", timeout=timeout)[1]
    return sorted({path for path in (part.strip("\r\n") for part in out.split("\0")) if path})


def counts(path):
    """Whether a change of this file starts a docs run (module doc, "Changes")."""
    parts = path.split("/")
    return not (path.startswith(NOT_COUNTED_DIRS) or path in NOT_COUNTED_FILES or parts[-1] in NOT_COUNTED_NAMES
                or ".claude" in parts[:-1])


def docs_start_command(root, folder, state, run):
    """The command that starts the weekly docs session when it is due (module doc, `hook-start`); it stamps the start
    (the caller holds the lock). None otherwise, and with env DEV_KIT_DOCS_NO_START=1."""
    import autostart
    if autostart.stopped():  # the owner's full stop: not stamped, so it starts once the stop ends
        return None
    if not older(state, "docs_done", DOCS_DAYS * 24) or not older(state, "docs_started", DOCS_GUARD_HOURS):
        return None
    started, reviewed = parse_time(run.get("retro_started", "")), parse_time(run.get("last_review", ""))
    if started and not older(run, "retro_started", START_GUARD_HOURS) and (not reviewed or started > reviewed):
        return None  # the retro session may still run: its fixes come first
    if run.get("retro_due") is True:
        return None  # the retro session starts first (the same session start, or the next one)
    branch = run.get("retro_branch")
    if isinstance(branch, str) and branch and not older(run, "last_review", DOCS_MERGE_WAIT_HOURS) \
            and not merged(root, branch):
        return None  # the retro's fixes are not on main yet
    try:
        head, base = head_commit(root), base_commit(root, state)
        if base and not any(counts(path) for path in changed_files(root, base)):
            return None  # nothing to check the docs against
    except GitError:
        return None  # unknown: the next session start looks again
    import sessions  # late: only a start needs it
    claude = sessions.find_claude()
    if not claude:
        return None
    state.update(docs_started=now_utc().isoformat(), docs_start_commit=head, docs_commit=base)
    write_json(folder / "docs.json", state)
    if os.environ.get(NO_START_ENV) == "1":
        return None
    prompt = "/dev-kit:maintain-project-docs weekly"
    import slot_plugin
    memory = slot_plugin.command("pc-memory")  # the queue for the PC's memory: it starts the session now or later
    if memory:
        return [*memory, "session", "--name", f"{DOCS_TITLE} {root.name}", "--cwd", str(root), "--arg=--settings",
                f"--arg={NO_REMOTE_CONTROL}", "--model", "opus", "--effort", "medium", "--prompt", prompt]
    return [claude, "--bg", "--name", f"{DOCS_TITLE} {root.name}", "--settings", str(NO_REMOTE_CONTROL),
            "--model", "opus", "--effort", "medium", "--permission-mode", "bypassPermissions", "--", prompt]


def spawn(argv, cwd=None):
    """Start a command detached from this process (no window, no console, outlives the caller)."""
    options = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
               "close_fds": True, "cwd": cwd}
    if not WINDOWS:
        subprocess.Popen(argv, start_new_session=True, **options)
        return
    # Not DETACHED_PROCESS: with it CREATE_NO_WINDOW is ignored and every console child (git) opens a window. The
    # breakaway lets the child outlive the session's job object; a job that forbids it makes Popen raise: retry without.
    flags = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen(argv, creationflags=flags | CREATE_BREAKAWAY_FROM_JOB, **options)
    except OSError:
        subprocess.Popen(argv, creationflags=flags, **options)


def hook_start(payload):
    """SessionStart in a project with a lead: start the weekly docs session when it is due (module doc)."""
    title = session_titles.bare(payload.get("session_title"))
    if title.startswith(SKIP_TITLES):
        return
    cwd = payload.get("cwd")
    project = project_of(cwd) if isinstance(cwd, str) and cwd.strip() else None
    if not project:
        return
    root, folder_name = project
    folder = docs_folder(root, folder_name)
    command = None
    with docs_lock(folder) as held:  # two sessions starting at once must not both start a docs session
        if not held:
            return
        command = docs_start_command(root, folder, read_json(folder / "docs.json"), retro_run(folder_name))
    if command:
        spawn(command, cwd=str(root))


def hook_main():
    """Run the hook from the JSON on stdin; never fails and prints nothing."""
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if isinstance(payload, dict):
            hook_start(payload)
    except Exception:  # a hook must never block a session
        pass
    return 0


def no_project(directory, err=None):
    print(f"no project with a lead at {Path(directory or Path.cwd()).resolve()}: its main checkout needs a "
          f"`{PROFILE_LINE}` line in .claude/dev-kit.md", file=err or sys.stderr)
    return 2


def is_rule_text(root, path):
    """Whether a scanned `.md` file is rule text, which the retro keeps (module doc, `scope`)."""
    parts = path.split("/")
    folders = parts[:-1]
    if parts[-1] == "CLAUDE.md" or ".claude" in folders or path.startswith("docs/standards/"):
        return True
    if path.startswith("docs/"):
        return False
    if any(name in RULE_DIRS for name in folders):
        return True
    in_plugin = any((Path(root, *folders[:depth]) / ".claude-plugin" / "plugin.json").is_file()
                    for depth in range(1, len(folders) + 1))
    return in_plugin and ("docs" in folders or parts[-1] in PLUGIN_RULE_NAMES)


def project_docs(root):
    """`(checker, {path: Doc})`: the docs of the project (module doc, `scope`); DocsError when they cannot be listed."""
    import check_docs  # late: the hook never needs it
    try:
        checker = check_docs.Checker(str(root), check_docs.load_settings(str(root))[0])
        docs = {}
        for full in checker.scan_plan():
            path = checker.rel(full)
            if not full.lower().endswith(".md") or path in WORK_LISTS or path.startswith("plans/") \
                    or path.rsplit("/", 1)[-1].lower() in INDEX_NAMES or is_rule_text(root, path):
                continue
            docs[path] = checker.doc(full)
    except (OSError, SystemExit) as exc:  # SystemExit: the docs check stops on a broken skills lock
        raise DocsError(f"cannot list the docs: {exc}") from exc
    return checker, docs


def docs_naming(checker, docs, files):
    """`{doc path: [changed files it names]}` (module doc, `scope`)."""
    import check_docs
    entries = {feature.doc.rel: feature.entries for feature in checker.features()}
    # a path, also after `../`, that is not a part of a longer path
    patterns = [(path, path.lower(), re.compile(r"(?<![\w/\\.-])(?:\.{1,2}/)*" + re.escape(path) + r"(?![\w/-]|\.\w)",
                                                re.I)) for path in files]
    named = {}
    for doc_path, doc in docs.items():
        text = doc.text.replace("\\", "/")
        text += "\n" + check_docs.unescape(text)  # a link target may hold %20
        lowered = text.lower()
        built = entries.get(doc_path, [])
        found = [path for path, low, rx in patterns
                 if any(check_docs.entry_match(entry, path) >= 0 for entry in built)
                 or (low in lowered and rx.search(text))]
        if found:
            named[doc_path] = found
    return named


def checked_dates(state):
    """`docs_checked` of the state: only its valid dates."""
    stored = state.get("docs_checked")
    dates = {}
    for path, value in stored.items() if isinstance(stored, dict) else ():
        with contextlib.suppress(TypeError, ValueError):
            dates[path] = datetime.date.fromisoformat(value).isoformat()
    return dates


def print_part(title, lines, out):
    print(f"\n## {title} ({len(lines)})", file=out)
    print("\n".join(lines) or "(none)", file=out)


def scope(directory=None, out=None):
    """Print the changed files, the docs to check for them and the old docs (module doc, `scope`)."""
    out = out or sys.stdout
    project = project_of(directory)
    if not project:
        return no_project(directory)
    root = project[0]
    folder = docs_folder(*project)
    try:
        head = head_commit(root, COMMAND_GIT_TIMEOUT_S)
        with docs_lock(folder) as held:
            state = read_json(folder / "docs.json")
            if held and not state.get("docs_start_commit"):  # a run started by hand
                state["docs_start_commit"] = head
                write_json(folder / "docs.json", state)
        base = base_commit(root, state, COMMAND_GIT_TIMEOUT_S)
        changed = changed_files(root, base, COMMAND_GIT_TIMEOUT_S) if base else []
        checker, docs = project_docs(root)
    except (GitError, DocsError) as exc:
        print(f"dev-kit-docs scope: {exc}", file=sys.stderr)
        return 1
    files = [path for path in changed if counts(path)]
    named = docs_naming(checker, docs, files)
    current = []
    for path in sorted(docs):
        parts = ["changed"] if path in changed else []
        if path in named:
            more = len(named[path]) - NAMED_SHOWN
            parts.append(f"names {', '.join(named[path][:NAMED_SHOWN])}" + (f" +{more} more" if more > 0 else ""))
        if parts:
            current.append((path, parts))
    dates = checked_dates(state)
    listed = {path for path, _ in current}
    old = sorted((path for path in docs if path not in listed), key=lambda path: (dates.get(path, ""), path))
    print(f"Since: {base or 'no earlier run known'}", file=out)
    print_part("Changed files", files, out)
    print_part("Docs for the changes", [" | ".join([path, *parts]) for path, parts in current], out)
    print_part("Old docs", [f"{path} | checked {dates[path]}" if path in dates else f"{path} | never checked"
                            for path in old[:OLD_DOCS]], out)
    return 0


def hand_start_commit(root, directory):
    """The start commit of a run started by hand: where the worktree of `directory` branched from the main checkout's
    HEAD, which is HEAD itself in the main checkout; None when git fails."""
    try:
        head = head_commit(root, COMMAND_GIT_TIMEOUT_S)
        code, out = git_out(Path(directory or Path.cwd()).resolve(), "merge-base", "HEAD", head,
                            timeout=COMMAND_GIT_TIMEOUT_S, allowed=(0, 1))
    except GitError:
        return None
    return out.strip() if code == 0 else head


def done(directory=None, out=None, checked=()):
    """Stamp the end of the weekly docs session and the check dates of the docs `checked` (module doc, `done`)."""
    out = out or sys.stdout
    project = project_of(directory)
    if not project:
        return no_project(directory)
    root = project[0]
    folder = docs_folder(*project)
    notes = []
    try:
        docs = project_docs(root)[1]
    except DocsError as exc:  # the end is stamped all the same: else the run starts again tomorrow
        docs = None
        notes.append(f"{exc}; no check date written")
    hand_commit = hand_start_commit(root, directory)  # before the lock: git may be slow
    with docs_lock(folder) as held:
        if not held:
            print("the docs state is locked by another command; run this again", file=sys.stderr)
            return 1
        state = read_json(folder / "docs.json")
        state["docs_done"] = now_utc().isoformat()
        commit = state.pop("docs_start_commit", None) or hand_commit
        if commit:
            state["docs_commit"] = commit
        else:
            notes.append("git did not give the start commit; `docs_commit` stays as it was")
        if docs is not None:
            dates = {path: date for path, date in checked_dates(state).items() if path in docs}
            by_name = {path.lower(): path for path in docs}
            for given in checked:
                name = given.strip().replace("\\", "/")
                path = by_name.get(name[2:].lower() if name.startswith("./") else name.lower())
                if path:
                    dates[path] = datetime.date.today().isoformat()
                else:
                    notes.append(f"not a doc of this project, skipped: {given}")
            state["docs_checked"] = dates
        write_json(folder / "docs.json", state)
    print("\n".join(["docs run stamped", *notes]), file=out)
    return 0


def item_lines(path):
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return []


def line_value(lines, name):
    """The value of the first `- <name>:` line, or None."""
    for line in lines:
        if line.startswith(f"- {name}:"):
            return line[len(name) + 3:].strip()
    return None


def read_status(path):
    """The value of the `- status:` line of an item file, `?` when it has none."""
    return line_value(item_lines(path), "status") or "?"


def first_seen(lines):
    """The earliest date of the item's `- seen: <YYYY-MM-DD> | ...` lines, or None."""
    dates = []
    for line in lines:
        match = SEEN_RX.match(line)
        if match:
            with contextlib.suppress(ValueError):
                dates.append(datetime.date.fromisoformat(match.group(1)))
    return min(dates) if dates else None


def item_line(path, today):
    """`<key> | <status>` with the item's `waiting:` line, its age mark and a bad status (module doc, `items`)."""
    lines = item_lines(path)
    status = line_value(lines, "status") or "?"
    parts = [path.stem, status]
    waiting = line_value(lines, "waiting")
    if waiting:
        parts.append(f"waiting: {waiting}")
    seen = first_seen(lines)
    old = status not in CLOSED_STATUSES and seen is not None and (today - seen).days > OLD_ITEM_DAYS
    if old:
        parts.append(f"old: first seen {seen.isoformat()}")
    if status not in ITEM_STATUSES:
        parts.append(f"problem: status must be one of {', '.join(ITEM_STATUSES)}")
    return " | ".join(parts), old


def item_files(folder):
    return sorted((folder / "docs-items").glob("*.md")) if (folder / "docs-items").is_dir() else []


def items(directory=None, out=None, task=None):
    """Print the docs folder and one line per docs item; with `task`, the merge check (module doc, `items --task`)."""
    out = out or sys.stdout
    project = project_of(directory)
    if not project:
        return no_project(directory)
    folder = docs_folder(*project)
    if task:
        return task_check(folder, task, out)
    print(folder, file=out)
    print("\n## Docs items", file=out)
    today = datetime.date.today()
    lines, old = [], []
    for path in item_files(folder):
        line, is_old = item_line(path, today)
        lines.append(line)
        if is_old:
            old.append(path.stem)
    print("\n".join(lines) or "(none)", file=out)
    if old:
        print(f"\nOld items (not fixed or rejected, first seen over {OLD_ITEM_DAYS} days ago): {', '.join(old)}",
              file=out)
    return 0


def task_check(folder, task, out):
    """Exit 3 while an item the task file names is not `fixed` or `rejected`; 0 when all are; 2 on a bad task file."""
    try:
        text = Path(task).read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        print(f"cannot read the task file {task}: {exc}", file=sys.stderr)
        return 2
    keys = list(dict.fromkeys(TASK_ITEM_RX.findall(text)))
    if not keys:
        print(f"the task file {task} names no docs item (a line with `docs-items/<key>.md`)", file=sys.stderr)
        return 2
    unclosed = []
    for key in keys:
        path = folder / "docs-items" / f"{key}.md"
        status = read_status(path) if path.is_file() else "missing"
        print(f"{key} | {status}", file=out)
        if status not in CLOSED_STATUSES:
            unclosed.append(key)
    if unclosed:
        print(f"not closed (set `status:` to fixed or rejected before the merge): {', '.join(unclosed)}", file=out)
        return 3
    print("all items closed", file=out)
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="dev-kit-docs")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("scope", "done", "items"):
        command = sub.add_parser(name)
        command.add_argument("--project", help="any folder of the project (default: the current folder)")
        if name == "done":
            command.add_argument("--checked", metavar="PATH", nargs="*", action="extend", default=[],
                                 help="docs this run checked, as paths from the repository root")
        if name == "items":
            command.add_argument("--task", metavar="FILE", help="merge check: exit 3 while an item this task file "
                                                                "names is not fixed or rejected")
    sub.add_parser("hook-start")
    args = parser.parse_args(argv)
    if args.command == "hook-start":
        return hook_main()
    if args.command == "items":
        return items(args.project, task=args.task)
    if args.command == "scope":
        return scope(args.project)
    return done(args.project, checked=args.checked)


if __name__ == "__main__":
    sys.exit(main())
