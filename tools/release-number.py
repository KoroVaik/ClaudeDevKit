"""Give a branch's plugin release the next free version number before it merges into main.

Run in the branch's worktree: python -I -X utf8 tools/release-number.py [--base main] [--root <worktree>]
For each plugin the branch bumped (its `.claude-plugin/plugin.json` version differs from the fork point), a version that is not above
the base's version, or is already a key of the base's `releases.json`, is renumbered to the next free patch number:
in `plugin.json` and as the key of its release mark in `releases.json` (text edits, the rest of each file stays as
it is). Prints one line per plugin it renumbered; changes nothing when every number is free. It does not commit.
It also works while a merge of the base into the branch is not committed yet, once its conflicts are resolved: a version
that only came with the merge is not the branch's bump. After the merge commit a clash can no longer be seen.
Why: several Managers bumped the same number on their branches and the Lead had to ping «version is taken».
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def parse(version):
    return tuple(int(part) for part in version.split("."))


def git_show(root, base):
    def read(path):
        done = subprocess.run(["git", "-C", str(root), "show", f"{base}:{path}"], capture_output=True)
        return done.stdout.decode("utf-8-sig") if done.returncode == 0 else None
    return read


def next_free(base_version, taken):
    parts = list(parse(base_version))
    while True:
        parts[-1] += 1
        candidate = ".".join(str(part) for part in parts)
        if candidate not in taken:
            return candidate


def read_version(read, path):
    text = read(path)
    return json.loads(text)["version"] if text else None


def rename_mark(text, old, new, mark=None):
    """Rename the first release mark keyed <old>; with <mark>, the first one that holds this value (a resolved merge may
    keep two marks under one number, the branch's and the base's)."""
    for found in re.finditer(re.escape(f'"{old}"') + r"\s*:\s*", text):
        if mark is None or json.JSONDecoder().raw_decode(text, found.end())[0] == mark:
            return text[:found.start()] + f'"{new}"' + text[found.start() + len(old) + 2:]
    return text


def renumber(root, read_base, read_fork, read_head=None, read_merged=None):
    """Renumber taken versions under <root>/plugins. read_base / read_fork (relative path) give the text in the base
    branch / at the branch's fork point from it, or None; a plugin whose version equals the fork point's is not bumped.
    During an uncommitted merge read_head / read_merged give the text in HEAD / in the commit being merged."""
    changes = []
    for manifest in sorted(Path(root).glob("plugins/*/.claude-plugin/plugin.json")):
        plugin = manifest.parent.parent
        rel = f"plugins/{plugin.name}/.claude-plugin/plugin.json"
        base_text = read_base(rel)
        if base_text is None:
            continue
        text = manifest.read_text(encoding="utf-8-sig")
        version = json.loads(text)["version"]
        base_version = json.loads(base_text)["version"]
        fork_version = read_version(read_fork, rel)
        if fork_version == version:
            continue
        marks_rel = f"plugins/{plugin.name}/releases.json"
        own_version, own_mark = version, None
        if read_head is not None:
            head_version = read_version(read_head, rel)
            if head_version != fork_version:
                own_version = head_version
                own_mark = json.loads(read_head(marks_rel) or "{}").get(head_version)
            elif version == read_version(read_merged, rel):
                continue
        base_marks = read_base(marks_rel)
        taken = set(json.loads(base_marks)) if base_marks else set()
        taken.add(base_version)
        if parse(version) > parse(base_version) and version not in taken:
            continue
        new = next_free(max(base_version, *taken, key=parse), taken)
        manifest.write_text(re.sub(r'("version"\s*:\s*")' + re.escape(version) + '"', r"\g<1>" + new + '"', text, count=1),
                            encoding="utf-8")
        marks = plugin / "releases.json"
        if marks.exists():
            marks_text = marks.read_text(encoding="utf-8-sig")
            marks.write_text(rename_mark(marks_text, own_version, new, own_mark), encoding="utf-8")
        changes.append((plugin.name, version, new))
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="main")
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    fork = subprocess.run(["git", "-C", str(root), "merge-base", args.base, "HEAD"], capture_output=True, text=True)
    if fork.returncode != 0:
        print(f"no fork point between {args.base} and HEAD", file=sys.stderr)
        return 1
    merging = subprocess.run(["git", "-C", str(root), "rev-parse", "-q", "--verify", "MERGE_HEAD"], capture_output=True)
    merge_reads = (git_show(root, "HEAD"), git_show(root, "MERGE_HEAD")) if merging.returncode == 0 else ()
    for name, old, new in renumber(root, git_show(root, args.base), git_show(root, fork.stdout.strip()), *merge_reads):
        print(f"{name}: {old} -> {new}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
