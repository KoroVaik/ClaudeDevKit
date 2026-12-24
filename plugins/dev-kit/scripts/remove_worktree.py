"""Remove a closed task's git worktree and the empty folders that earlier removals left behind.

    dev-kit-worktree remove <path> [--force]   remove one worktree, then sweep
    dev-kit-worktree sweep [--dry-run]         only the sweep; --dry-run changes nothing and names the folders

Why not plain `git worktree remove`: on Windows, while a process still has its current folder inside the worktree (a
session that is just ending), git deletes the files, fails with "Permission denied" on the held folder and still
unregisters the worktree. The empty folder stays and git can no longer remove it; once the process ends, rmdir can.

`remove` refuses (exit 2, nothing changed): the main checkout; a path that is neither a registered worktree nor a folder
under `<main>/.claude/worktrees`; a folder inside a worktree or one that holds another worktree; the current folder or
its parent; a folder with a symlink or junction inside (a delete through it may destroy the target's data); an
unregistered folder that holds files. When git refuses (changed or untracked files, a locked worktree), its message and
exit code are passed on and nothing is deleted; `--force` goes to git only when given. An empty folder that git left is
retried for WAIT_SECONDS; one still held after that is exit 0, a later sweep takes it.

The sweep looks at the folders directly in `<main>/.claude/worktrees` that are not registered. One with no file and no
link inside, unchanged for SWEEP_AGE_SECONDS, is removed (a held one is skipped); one with files is only named (`left:`).
This script itself deletes only empty folders (os.rmdir); files are deleted by git alone.
"""
import argparse
import os
import subprocess
import sys
import time

from dev_kit_state import CREATE_NO_WINDOW

WAIT_SECONDS = 20
RETRY_SECONDS = 0.5
SWEEP_AGE_SECONDS = 3600
LINKS_SHOWN = 5


class Refused(Exception):
    """The command does nothing: exit code 2."""


def git(folder, *args):
    # No stdin: git for Windows asks "Should I try again?" on a terminal when it cannot delete a folder.
    return subprocess.run(["git", *args], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)


def key(path):
    return os.path.normcase(os.path.realpath(path))


def inside(path, folder):
    """Whether `path` is `folder` or lies under it."""
    path, folder = key(path), key(folder)
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def is_link(path):
    return os.path.islink(path) or os.path.isjunction(path)


def worktrees(start):
    """The worktree paths of the repository of `start`, the main checkout first; None when git cannot tell."""
    try:
        result = git(start, "worktree", "list", "--porcelain", "-z")
    except OSError:  # the folder does not exist
        return None
    if result.returncode != 0:
        return None
    return [os.path.normpath(field[len("worktree "):]) for field in result.stdout.split("\0")
            if field.startswith("worktree ")] or None


def find_worktrees(*starts):
    for start in starts:
        found = worktrees(start)
        if found:
            return found
    raise Refused("no git repository found from the path or the current folder")


def long_path(path):
    """The form that lets Windows read paths over 260 characters."""
    path = os.path.realpath(path)
    return "\\\\?\\" + path if os.name == "nt" and not path.startswith("\\\\") else path


class Tree:
    """What a folder holds, read without following links. Raises OSError when a part cannot be read."""

    def __init__(self, path):
        self.files, self.links, self.folders = 0, [], []  # folders: parents before children
        waiting = [long_path(path)]
        while waiting:
            folder = waiting.pop()
            self.folders.append(folder)
            with os.scandir(folder) as entries:
                for entry in entries:
                    if entry.is_symlink() or entry.is_junction():
                        self.links.append(entry.path.removeprefix("\\\\?\\"))
                    elif entry.is_dir(follow_symlinks=False):
                        waiting.append(entry.path)
                    else:
                        self.files += 1

    @property
    def empty(self):
        return not self.files and not self.links

    def changed(self):
        return max(os.stat(folder).st_mtime for folder in self.folders)


def remove_empty(path):
    """Remove a folder tree that holds only folders. False when it holds anything else or a process holds a folder."""
    try:
        tree = Tree(path)
        if not tree.empty:
            return False
        for folder in reversed(tree.folders):
            os.rmdir(folder)
    except OSError:
        return not os.path.lexists(path)
    return True


def remove_empty_waiting(path):
    end = time.monotonic() + WAIT_SECONDS
    while not remove_empty(path):
        if time.monotonic() >= end:
            return False
        time.sleep(RETRY_SECONDS)
    return True


def sweep(main, dry_run=False):
    base = os.path.join(main, ".claude", "worktrees")
    registered = find_worktrees(main)
    done = 0
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        path = os.path.join(base, name)
        if is_link(path) or not os.path.isdir(path) or any(inside(item, path) for item in registered) \
                or inside(os.getcwd(), path):
            continue
        try:
            tree = Tree(path)
            if tree.files:
                print(f"left: {name} ({tree.files} files)")
                continue
            if tree.links or time.time() - tree.changed() < SWEEP_AGE_SECONDS:
                continue
        except OSError:  # unreadable, or it went away meanwhile
            continue
        if dry_run:
            print(f"would sweep: {name}")
            done += 1
        elif remove_empty(path):
            done += 1
    print(f"{'would sweep' if dry_run else 'swept'}: {done}")


def check(path, registered):
    """Refuse a path that must not be removed; return whether it is a registered worktree."""
    main = registered[0]
    if is_link(path):
        raise Refused(f"{path} is a link, not a worktree folder")
    if key(path) == key(main):
        raise Refused(f"{path} is the main checkout")
    if inside(os.getcwd(), path):
        raise Refused(f"the current folder is inside {path}; run the command from another folder")
    known = key(path) in map(key, registered)
    base = os.path.join(main, ".claude", "worktrees")
    if not known and (key(path) == key(base) or not inside(path, base)):
        raise Refused(f"{path} is neither a registered worktree nor a folder under {base}")
    for other in registered:
        if key(other) == key(path):
            continue
        if inside(other, path):
            raise Refused(f"{path} holds another worktree: {other}")
        if not known and other != main and inside(path, other):
            raise Refused(f"{path} is a folder inside the worktree {other}")
    if not os.path.lexists(path):
        return known
    try:
        tree = Tree(path)
    except OSError as exc:
        raise Refused(f"cannot read all of {path}, so a link inside cannot be ruled out: {exc}") from exc
    if tree.links:
        more = [f"and {len(tree.links) - LINKS_SHOWN} more"] if len(tree.links) > LINKS_SHOWN else []
        raise Refused("\n  ".join([f"{path} holds links; remove the links first (not their targets):",
                                   *tree.links[:LINKS_SHOWN], *more]))
    if not known and tree.files:
        raise Refused(f"{path} is not a registered worktree and holds {tree.files} files")
    return known


def remove(path, force):
    path = os.path.abspath(path)
    # A half-removed worktree has no usable .git file, so its parent folder is asked too.
    registered = find_worktrees(path, os.path.dirname(path), os.getcwd())
    main = registered[0]
    code = 0
    if check(path, registered):
        result = git(main, "worktree", "remove", *(["--force"] if force else []), path)
        message = (result.stderr or result.stdout).strip()
        if result.returncode != 0:
            if key(path) in map(key, find_worktrees(main)):
                print(message, file=sys.stderr)
                return result.returncode
            try:
                rest = Tree(path).empty
            except OSError:
                rest = not os.path.lexists(path)
            if not rest:  # git stopped half way; the sweep below names the folder
                print(message, file=sys.stderr)
                code = result.returncode
    if code == 0:
        if not os.path.lexists(path) or remove_empty_waiting(path):
            print(f"removed: {path}")
        else:
            print(f"held: {path} is empty but a process still uses it; a later sweep removes it")
    sweep(main)
    return code


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="dev-kit-worktree", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    remover = commands.add_parser("remove", help="remove one worktree, then sweep")
    remover.add_argument("path")
    remover.add_argument("--force", action="store_true", help="also with changed or untracked files (git's --force)")
    sweeper = commands.add_parser("sweep", help="remove the old empty folders of removed worktrees")
    sweeper.add_argument("--dry-run", action="store_true", help="only name the folders")
    args = parser.parse_args(argv)
    try:
        if args.command == "remove":
            return remove(args.path, args.force)
        sweep(find_worktrees(os.getcwd())[0], args.dry_run)
        return 0
    except Refused as exc:
        print(f"dev-kit-worktree: refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
