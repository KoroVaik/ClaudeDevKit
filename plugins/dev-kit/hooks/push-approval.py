"""PreToolUse hook for Bash and PowerShell: stops a `git push` that would update main in a project where main
deploys, unless the owner's «так» to that push was just recorded (docs/features/push-to-main-after-the-owners-yes.md).

A project opts in with the row `| main deploys | yes |` in the `## project-lead` table of its `.claude/dev-kit.md`.
There a push that updates main (an explicit `main` target or a refspec ending in `main`, `HEAD:main` included, a bare
push while on main, `--all`, `--mirror`, any remote, `git -C <path> push`) passes only when all hold:
- the session works in the main checkout (`git rev-parse --git-dir` equals `--git-common-dir`), never a worktree;
- the approval file `<git common dir>/dev-kit-push-approval.json` exists, is at most 10 minutes old and its commit
  equals the local main.
The hook deletes the file when it lets the push through: one «так», one push. The Lead writes the file right after
the owner's «так» with `dev-kit-push-approve --words "<owner's words>"` (this script, mode `approve`). The file sits in
the git folder, so it is never committed and is outside every data folder. Known limit, accepted by the owner: it stops
mistakes, not a session that deliberately writes the file.

Any error in the hook itself lets the command run, so a hook bug never stops the shell.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import time

FILE = "dev-kit-push-approval.json"
MAX_AGE = 600
BRANCH = "main"
# `git [global options] push ...` in command position; group 1: global options, group 2: the rest up to a separator.
PUSH = re.compile(r'(?:^|[;&|(\n{]|\$\()\s*(?:\S*[\\/])?git(?:\.exe)?((?:\s+-[cC]\s+(?:"[^"]*"|' r"'[^']*'"
                  r'|\S+)|\s+--?[\w-]+(?:=\S+)?)*)'
                  r'\s+push\b([^;&|\n)]*)')


# A change of folder before the push: `cd`, `Set-Location`, `Push-Location`, `sl`, `pushd`.
CD = re.compile(r'(?:^|[;&|(\n{])\s*(?:cd|Set-Location|Push-Location|sl|pushd)\s+(?:-Path\s+)?("[^"]*"|'
                r"'[^']*'" r'|[^\s;&|)]+)', re.I)


def git(cwd, *args):
    out = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=10)
    return out.stdout.strip() if out.returncode == 0 else None


def pushes(command):
    """(the folder the push runs in or None, push args) for each `git push` in the command text: its `-C` folder,
    else the last `cd` before it."""
    found = []
    for match in PUSH.finditer(command):
        moves = [m.group(1).strip("\"'").replace("\\", "/") for m in CD.finditer(command, 0, match.start())]
        try:
            # Backslashes become slashes first: shlex would drop them from an unquoted Windows path.
            options = shlex.split(match.group(1).replace("\\", "/"), posix=True)
            args = shlex.split(match.group(2), posix=True)
        except ValueError:
            options, args = match.group(1).split(), match.group(2).split()
        folder = moves[-1] if moves else None
        for i, option in enumerate(options[:-1]):
            if option == "-C":
                folder = os.path.join(folder, options[i + 1]) if folder else options[i + 1]
        found.append((folder, args))
    return found


def updates_main(args, current, upstream=None):
    """True when a push with these args would update main; `current` is the checked-out branch, `upstream` the
    branch a bare push updates (`@{push}`, e.g. `origin/main`)."""
    if any(a in ("--all", "--mirror") for a in args):
        return True
    words = [a for a in args if not a.startswith("-")]
    refspecs = words[1:]
    if not refspecs:
        return current == BRANCH or (upstream or "").split("/")[-1] == BRANCH
    for spec in refspecs:
        target = spec.lstrip("+").split(":")[-1]
        if target in ("HEAD", "@") and ":" not in spec:
            target = current or ""
        if target == BRANCH or "*" in target or target.endswith("/" + BRANCH):
            return True
    return False


def main_deploys(top):
    try:
        with open(os.path.join(top, ".claude", "dev-kit.md"), encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return False
    return re.search(r'^\|\s*main deploys\s*\|\s*yes\s*\|', text, re.M | re.I) is not None


def full(cwd, path):
    return os.path.normcase(os.path.abspath(os.path.join(cwd, path)))


def verdict(folder):
    """None to let the push run, else the one-line reason it is stopped."""
    top = git(folder, "rev-parse", "--show-toplevel")
    if not top or not main_deploys(top):
        return None
    git_dir, common = git(folder, "rev-parse", "--git-dir"), git(folder, "rev-parse", "--git-common-dir")
    if full(folder, git_dir) != full(folder, common):
        return "a push to main goes only from the main checkout, never a worktree; the Lead pushes after the owner's «так»"
    path = os.path.join(full(folder, common), FILE)
    try:
        with open(path, encoding="utf-8") as handle:
            approval = json.load(handle)
    except (OSError, ValueError):
        return ("no owner's approval: ask him one plain question naming what goes to prod, and after his «так» run "
                "dev-kit-push-approve --words \"<his words>\", then push")
    if time.time() - os.path.getmtime(path) > MAX_AGE:
        return "the owner's approval is over 10 minutes old: ask him again"
    if approval.get("commit") != git(folder, "rev-parse", BRANCH):
        return "the approved commit is not the local main: ask the owner again for what goes now"
    os.remove(path)
    return None


def check(command, cwd):
    for folder, args in pushes(command):
        folder = full(cwd, folder) if folder else cwd
        current = git(folder, "branch", "--show-current")
        upstream = git(folder, "rev-parse", "--abbrev-ref", "@{push}")
        if updates_main(args, current, upstream):
            reason = verdict(folder)
            if reason:
                return reason
    return None


def approve(argv):
    """`approve --words "<owner's words>" [--repo <folder>]`: record the owner's «так» to push the local main."""
    words, repo = None, os.getcwd()
    for i, arg in enumerate(argv[:-1]):
        if arg == "--words":
            words = argv[i + 1]
        elif arg == "--repo":
            repo = argv[i + 1]
    if not words:
        print('usage: dev-kit-push-approve --words "<the owner\'s words>" [--repo <folder>]')
        return 2
    common, commit = git(repo, "rev-parse", "--git-common-dir"), git(repo, "rev-parse", BRANCH)
    if not common or not commit:
        print("not a git repo with a local main: " + repo)
        return 1
    path = os.path.join(full(repo, common), FILE)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "words": words, "commit": commit}, handle,
                  ensure_ascii=False)
    print("approved one push of main at %s for 10 minutes" % commit[:10])
    return 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["approve"]:
        sys.exit(approve(sys.argv[2:]))
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        command = call["tool_input"]["command"]
        if "push" not in command:
            return
        reason = check(command, call.get("cwd") or os.getcwd())
    except Exception:
        return
    if reason:
        json.dump({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "Push to main stopped: " + reason + "."}}, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
