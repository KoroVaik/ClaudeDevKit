"""The owner's «поверни» about one rule edit (`rules-kit revert --item KEY --owner`; the retro's own revert of a fix that did
not work is `fixes.revert`).

Only the edit's own lines go back: the diff its commit made in its rule files is applied in reverse (`git apply -R --3way`), so
later edits of the same files stay. The edit is found by its item; an edit whose files belong to several sets has one item per set with the
same key and commit, and all of them are undone together. The commit's other files (code, docs) stay and are named for the
session; the version file and the release marks of a plugin (VERSION_FILES) are never touched: an undo is a new version.

- done: one commit `rule-undo: <set>/<key>` in the current worktree (the global set: in its folder). Each item gets a `revert:`
  line and the final status `rejected`: no second try, no question, no later check; its revert request is dropped.
- conflict (a later edit changed the same lines): nothing is changed and nothing recorded, exit code CONFLICT. The session takes
  the change out by hand, has it approved, commits it as `rule-undo: ...` and records it with `--commit HASH`.
- the lines are gone already: only the record is written.

`edits` gives the rule edits of sessions for `rules-kit list`, so the key of an edit can be found."""
import datetime
import subprocess
from pathlib import Path

import fixes

CONFLICT = 4
SUBJECT = "rule-undo: "  # `sweep` makes no check item from such a commit
VERSION_FILES = (".claude-plugin/plugin.json", "releases.json")
SESSION_SOURCES = ("session", "handed", fixes.OWNER)
EDITS_DAYS = 14


def same_edit(sets_root, item):
    """The items of every set that record the same edit as `item` (its key and its last fix commit), `item` first."""
    commit = item.fixes()[-1][2]
    others = [fixes.Item(path, path.parent.parent.name) for path in fixes.item_paths(sets_root, item.key)]
    return [item] + [other for other in others if other.path != item.path and other.fixes() and other.fixes()[-1][2] == commit]


def reverse_apply(top, commit, paths):
    """`(state, text)`: `done` with the undo staged, `gone` when nothing of the edit is left, `conflict` or `error` with the
    files as they were."""
    try:
        patch = subprocess.run(["git", "-C", str(top), "diff", "--binary", "--full-index", f"{commit}^", commit, "--", *paths],
                               capture_output=True, timeout=fixes.GIT_TIMEOUT_S)
        if patch.returncode != 0:
            return "error", patch.stderr.decode("utf-8", "replace").strip()
        done = subprocess.run(["git", "-C", str(top), "apply", "-R", "--3way", "--whitespace=nowarn", "-"], input=patch.stdout,
                              capture_output=True, timeout=fixes.GIT_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError) as exc:
        restore(top, paths)
        return "error", str(exc)
    if done.returncode != 0:
        restore(top, paths)
        return "conflict", done.stderr.decode("utf-8", "replace").strip()
    code, _ = fixes.git(top, "diff", "--cached", "--quiet", "HEAD", "--", *paths)
    return ("gone" if code == 0 else "done"), ""


def restore(top, paths):
    """Put `paths` back to HEAD, one by one: a path HEAD does not hold is dropped from the index and the disk."""
    for path in paths:
        if fixes.git(top, "cat-file", "-e", f"HEAD:{path}")[0] == 0:
            fixes.git(top, "checkout", "HEAD", "--", path)
        else:
            fixes.git(top, "rm", "-q", "-f", "--ignore-unmatch", "--", path)


def undo(item, sets_root, data_dir, repo, by_hand=None, dry_run=False, today=None):
    """Undo the last edit `item` records, in `repo` (module doc); `by_hand`: the commit that already took it out, only
    recorded. Returns `(exit code, text)`."""
    today = today or datetime.date.today()
    recorded = item.fixes()
    if not recorded:
        return 1, f"item {item.key} records no edit to undo"
    commit = recorded[-1][2]
    if commit is None:
        return 1, f"item {item.key}: its edit is in no git repository; put the old text back from the process notes"
    if item.status.lower() == "rejected" and any(
            line.startswith("- revert:") and line.rstrip().endswith(commit) for line in item.lines):
        return 1, f"{item.set}/{item.key} is undone already"
    code, top = fixes.git(repo, "rev-parse", "--show-toplevel")
    if code != 0:
        return 1, f"no git repository in {repo}: {top}"
    items = same_edit(sets_root, item)
    names = [name for one in items for name in one.fixes()[-1][3]]
    paths = [path for path in fixes.edit_paths(top, commit, names) if not path.endswith(VERSION_FILES)]
    if not paths:
        return 1, f"item {item.key}: none of its files ({', '.join(names)}) is in commit {commit[:8]} of {top}"
    if dry_run:
        code, out = fixes.git(top, "diff", commit, f"{commit}^", "--", *paths)
        return (0 if code == 0 else 1), out
    note = ""
    if by_hand:
        code, head = fixes.git(top, "rev-parse", "--verify", "--quiet", f"{by_hand}^{{commit}}")
        if code != 0:
            return 1, f"no commit {by_hand} in {top}"
        how = f"recorded the undo {head[:8]} made by hand"
    else:
        dirty = fixes.uncommitted(top, paths)
        if dirty is None or dirty:
            return 1, f"uncommitted changes in {top}, not touched: {', '.join(dirty or paths)}"
        state, text = reverse_apply(top, commit, paths)
        if state == "conflict":
            return CONFLICT, (f"conflict: a later edit changed the same lines; nothing changed. Take the edit {commit[:8]} "
                              f"out of {', '.join(paths)} by hand, then record it with --commit HASH.\n{text}")
        if state == "error":
            return 1, f"undo of {commit[:8]} failed in {top}: {text}"
        if state == "done":
            code, out = fixes.git(top, "commit", "-q", "-m", f"{SUBJECT}{item.set}/{item.key}", "--", *paths)
            if code != 0:
                restore(top, paths)
                return 1, f"git commit failed in {top}: {out}"
        head = fixes.git(top, "rev-parse", "HEAD")[1]
        how = f"undone {commit[:8]} by {head[:8]}" if state == "done" else f"nothing of {commit[:8]} is left"
        kept = [name.strip() for name in fixes.git(top, "show", "--name-only", "--format=", commit)[1].splitlines()
                if name.strip() and name.strip() not in paths]
        note = f"; the edit's commit also changed, left as they are: {', '.join(kept)}" if kept else ""
    for one in items:
        one.add(f"- revert: {today.isoformat()} | {head} | {commit}")
        one.set_status("rejected")
        one.write()
        fixes.remove_request(data_dir, one.set, one.key)
    fixes.record(data_dir, item.set, item.key, "reverted", f"Повернуто на твоє прохання: {item.title}", today)
    return 0, f"{how} in {top} ({', '.join(paths)}); status rejected{note}"


def edits(sets_root, days=None, today=None):
    """`<date time> | <set> | <text> (<key>, session edit)` per rule edit a session made in the last `days` days
    (EDITS_DAYS), oldest first; one of several sets is one line, an undone one is left out."""
    since = (today or datetime.date.today()) - datetime.timedelta(days=(days or EDITS_DAYS) - 1)
    root = Path(sets_root)
    found = {}
    for item in fixes.items_of(root, sorted(path.name for path in root.iterdir() if path.is_dir()) if root.is_dir() else []):
        if item.status.lower() == "rejected" or not item.others_edit:
            continue
        for change in item.changes():
            if change.source in SESSION_SOURCES and change.at and change.at.date() >= since:
                found.setdefault((item.key, change.at, change.change), item.set)
    return [f"{at:%Y-%m-%d %H:%M} | {name} | {text} ({key}, session edit)"
            for (key, at, text), name in sorted(found.items(), key=lambda row: row[0][1])]
