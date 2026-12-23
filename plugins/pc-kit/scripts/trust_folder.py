"""Marks one folder the owner named as trusted by Claude, so `claude --bg` starts there (start-session.ps1 -TrustFolder).

`claude --bg` refuses a folder never opened with `claude` ("Workspace not trusted", plugins/dev-kit/claude-facts.md). The
owner allowed this one way around it, with these bounds, checked here:
- a real folder inside ~/MyRepositories, not MyRepositories itself; a path through a link or a junction is refused;
- only that folder: Claude keys trust on the repository root, so a folder inside a repository (its trust would cover the
  parent) and a git worktree (it would cover the main checkout) are refused.
That the owner named the folder himself in the PC Service chat is the caller's duty (rules/hub.md, "Servers"); his words are
written to the log.

Trust is `projects["<path with />"].hasTrustDialogAccepted` in ~/.claude.json, which every session writes. Claude saves it
under the lock folder `.claude.json.lock` and takes over a lock older than 10 s (checked with 2.1.357), so this script holds
the same lock, changes that one value and swaps the file in whole.

Usage: trust_folder.py --path <folder> --words "<the owner's words>"
Prints TRUSTED, ALREADY-TRUSTED or REFUSED <why>; exit 0, 0 or 3."""
import argparse
import contextlib
import datetime
import json
import os
import sys
import time
from pathlib import Path

LOCK_WAIT_SEC = 20


class Refused(Exception):
    pass


def same(a, b):
    return os.path.normcase(str(a)) == os.path.normcase(str(b))


def checked_folder(text):
    """The real path of a folder that may be trusted; Refused otherwise."""
    if not os.path.isabs(text):
        raise Refused("the path is not absolute")
    try:
        root = (Path.home() / "MyRepositories").resolve(strict=True)
        real = Path(text).resolve(strict=True)
    except OSError as exc:
        raise Refused(f"the folder cannot be read: {exc}")
    if not real.is_dir():
        raise Refused("it is not a folder")
    if not any(same(root, p) for p in real.parents):
        raise Refused(f"it is not inside {root}")
    if not same(real, os.path.abspath(text)):
        raise Refused(f"the path goes through a link to {real}")
    git = real / ".git"
    if os.path.lexists(git) and (git.is_symlink() or not same(git.resolve(), git) or not git.is_dir()):
        raise Refused("it is a git worktree or its .git is a link: the trust would cover another folder")
    for parent in real.parents:
        if same(parent, root):
            break
        if os.path.lexists(parent / ".git"):
            raise Refused(f"it is inside the repository {parent}: the trust would cover all of it")
    return real


@contextlib.contextmanager
def config_lock(config):
    lock = config.with_name(config.name + ".lock")
    until = time.monotonic() + LOCK_WAIT_SEC
    while True:
        try:
            lock.mkdir()
            break
        except OSError:  # held by a session, or being removed
            if time.monotonic() > until:
                raise Refused(f"{lock} stayed locked for {LOCK_WAIT_SEC} s; try again")
            time.sleep(0.1)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            lock.rmdir()


def trust(config, text):
    """True when the folder was marked now, False when it already was."""
    with config_lock(config):
        key = checked_folder(text).as_posix()  # again: the wait for the lock may be long
        data = json.loads(config.read_text(encoding="utf-8"))
        projects = data.setdefault("projects", {})
        found = [k for k in projects if k.lower() == key.lower()] or [key]
        if any((projects.get(k) or {}).get("hasTrustDialogAccepted") is True for k in found):
            return False
        for k in found:
            projects[k] = {**(projects.get(k) or {}), "hasTrustDialogAccepted": True}
        temp = config.with_name(f"{config.name}.trust-{os.getpid()}.tmp")
        try:
            temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
            for wait in (0.1, 0.3, 1, None):
                try:
                    os.replace(temp, config)
                    break
                except PermissionError:  # another program has the file open
                    if wait is None:
                        raise
                    time.sleep(wait)
        finally:
            temp.unlink(missing_ok=True)
    return True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", required=True)
    parser.add_argument("--words", required=True)
    args = parser.parse_args()
    try:
        words = " ".join(args.words.split())
        if not words:
            raise Refused("the owner's words that name the folder are missing")
        folder = checked_folder(args.path)
        if not trust(Path.home() / ".claude.json", args.path):
            print(f"ALREADY-TRUSTED {folder}")
            return 0
    except Refused as exc:
        print(f"REFUSED {args.path}: {exc}")
        return 3
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        print(f"REFUSED {args.path}: ~/.claude.json was not changed: {type(exc).__name__}: {exc}")
        return 3
    print(f"TRUSTED {folder}")
    with contextlib.suppress(OSError):
        logs = Path.home() / ".claude" / "pc-kit" / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        with open(logs / "servers.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%dT%H:%M:%S} TRUST-FOLDER {folder} «{words[:200]}»\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
