"""Bugs found after a task was accepted, from git and the store of records (docs/features/retro-finds-patterns.md). No model.

    find(root, conn)     `[Later]` of the last SINCE_DAYS days of a project's main branch
    record(root, conn)   writes each one the store does not hold yet as a live `quality` line; returns those

How a bug-fix commit is tied to the task that made the bug:
- The task of a commit comes from the main branch's reflog: `merge <branch>: Fast-forward` brought the commits between the
  two entries, and an accepted task whose worktree folder has the branch's name (without `c/` or `worktree-`) and that was
  open at that moment made them. A commit merged another way has no known task.
- A bug fix is a commit whose subject says so (`record_signs.is_bug_fix`) that touches code (`record_signs.counts`) in at
  most `record_signs.SWEEP_FILES` files.
- `git blame` names the commit of every line the fix changed or removed; lines moved or copied count to their first
  author, blank and comment lines do not count. A fix that only adds lines names nobody.
- One task holds more than half of these lines, is not the fix's own task, and was accepted at most WINDOW_DAYS days
  before the fix: that is a bug found after its acceptance. Otherwise nothing is recorded: the same file alone proves
  nothing, since many tasks touch it."""
import datetime
import re
from collections import Counter, namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fixes
import record_events
import record_signs

SINCE_DAYS = 30
WINDOW_DAYS = 14
CLOSE_S = 3600  # a Lead may record the outcome this long before its last merge of the task
GIT_JOBS = 6
KIND = "bug_after_accept"
MERGE = re.compile(r"^merge (?:c/|worktree-)?(\S+): Fast-forward$")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? ", re.M)
BLAME = re.compile(r"^([0-9a-f]{40}) \d+ \d+")
COMMENT = re.compile(r"\s*(?:#|//|\*|/\*|<!--|--)")

Task = namedtuple("Task", "session name project folder started accepted")
Later = namedtuple("Later", "commit subject when task file origin lines total")  # origin: the task's commit; when: unix time


def unix(text):
    try:
        return datetime.datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def accepted_tasks(root, conn):
    """The accepted tasks that worked in a worktree of `root`."""
    home = str(root).replace("\\", "/").rstrip("/").lower() + "/.claude/worktrees/"
    found = []
    for session, name, project, worktree, started, ts in conn.execute(
            "SELECT o.session_id, o.name, o.project, r.worktree, r.started, o.ts FROM task_outcomes o JOIN registry r"
            " ON r.session_id = o.session_id WHERE o.outcome = 'accepted' AND r.worktree IS NOT NULL"):
        path = str(worktree).replace("\\", "/")
        begin, end = unix(started), unix(ts)
        if path.lower().startswith(home) and begin and end:
            found.append(Task(session, name, project, Path(path).name, begin, end))
    return found


def commit_tasks(root, branch, tasks):
    """`{full commit hash: Task}` of the commits the tasks' merges brought into the main branch."""
    code, text = fixes.git(root, "reflog", "show", "--date=unix", "--format=%H%x1f%gd%x1f%gs", f"refs/heads/{branch}")
    entries = [line.split("\x1f") for line in text.splitlines()] if code == 0 else []
    owners = {}
    for (head, name, action), (before, *_) in zip(entries, entries[1:]):
        merge, stamp = MERGE.match(action), fixes.REFLOG_TIME.search(name)
        if not merge or not stamp:
            continue
        moment = int(stamp.group(1))
        open_then = [task for task in tasks if task.folder == merge.group(1)
                     and task.started <= moment <= task.accepted + CLOSE_S]
        if not open_then:
            continue
        code, commits = fixes.git(root, "rev-list", "--no-merges", f"{before}..{head}")
        for commit in commits.split() if code == 0 else []:
            owners[commit] = min(open_then, key=lambda task: task.accepted)
    return owners


def changed_lines(root, commit, paths):
    """`Counter({(origin commit, path): lines})` of the code lines a commit changed or removed."""
    count = Counter()
    for path in paths:
        code, diff = fixes.git(root, "diff", "-U0", "--no-renames", "--no-ext-diff", f"{commit}^", commit, "--", path)
        spans = [(int(start), int(size or 1)) for start, size in HUNK.findall(diff)] if code == 0 else []
        spans = [f"-L{start},{start + size - 1}" for start, size in spans if size]
        if not spans:
            continue
        code, blame = fixes.git(root, "blame", "-w", "-M", "-C", "--line-porcelain", *spans, f"{commit}^", "--", path)
        origin = None
        for line in blame.splitlines() if code == 0 else []:
            head = BLAME.match(line)
            if head:
                origin = head.group(1)
            elif line.startswith("\t") and re.search(r"\w", line) and not COMMENT.match(line[1:]):
                count[origin, path] += 1
    return count


def find(root, conn, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    branch = fixes.main_branch(root)
    tasks = accepted_tasks(root, conn) if branch else []
    owners = commit_tasks(root, branch, tasks) if tasks else {}
    if not owners:
        return []
    since = (now - datetime.timedelta(days=SINCE_DAYS)).strftime("%Y-%m-%dT%H:%M:%S%z")
    code, text = fixes.git(root, "log", f"refs/heads/{branch}", f"--since={since}", "--no-merges", "--no-renames", "--name-only",
                           "--format=%x1e%H%x1f%ct%x1f%s")
    repairs = []
    for chunk in text.split("\x1e") if code == 0 else []:  # `fixes.git` strips the text, its first \x1e included
        if not chunk.strip():
            continue
        head, *names = [line for line in chunk.split("\n") if line.strip()]
        commit, stamp, subject = head.split("\x1f", 2)
        paths = [name for name in names if record_signs.counts(name)]
        if paths and len(paths) <= record_signs.SWEEP_FILES and record_signs.is_bug_fix(subject):
            repairs.append((commit, subject, int(stamp), paths))
    with ThreadPoolExecutor(GIT_JOBS) as pool:
        counts = list(pool.map(lambda repair: changed_lines(root, repair[0], repair[3]), repairs))
    found = []
    for (commit, subject, when, _), lines in zip(repairs, counts):
        total = sum(lines.values())
        per_task = Counter()
        for (origin, _), count in lines.items():
            if origin in owners:
                per_task[owners[origin]] += count
        if not per_task:
            continue
        task, held = per_task.most_common(1)[0]
        if held * 2 <= total or owners.get(commit) == task or not task.accepted <= when <= task.accepted + WINDOW_DAYS * 86400:
            continue
        mine = Counter({place: count for place, count in lines.items() if owners.get(place[0]) == task})
        (origin, path), _ = mine.most_common(1)[0]
        found.append(Later(commit, subject, when, task, path, origin, held, total))
    return found


def record(root, conn, now=None):
    """The found ones that are new to the store, each written as a live line (dev-kit's store files it as a quality sign)."""
    fresh = []
    for later in find(root, conn, now):
        key = f"{KIND}:{later.commit[:12]}"
        if conn.execute("SELECT 1 FROM quality_signals WHERE key = ?", (key,)).fetchone():
            continue
        record_events.append("quality", ts=datetime.datetime.fromtimestamp(later.when, datetime.timezone.utc), source="retro",
                             signal=KIND, key=key, project=later.task.project, session=later.task.session, bad=1, total=1,
                             place=later.file, detail={"fix": later.commit[:8], "made_by": later.origin[:8],
                                                       "lines": later.lines, "of": later.total})
        fresh.append(later)
    return fresh
