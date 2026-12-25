"""Make the Claude app show each lead under its current name.

    python -I -X utf8 sync-app-titles.py "L: Zhratva" "L: Prishch" ...
    python -I -X utf8 sync-app-titles.py --bridge <bridge session id> "PC Service"

The app lists a background session by the title of its Remote Control session on claude.ai, set once when the
session first connects. Renaming the job (resume-lib.ps1, Set-LeadStateName), a resume with new flags or `/rename`
does not change it (plugins/dev-kit/claude-facts.md, "The app's session title is set once, at the first Remote
Control connect"). So for each name given: the newest job in ~/.claude/jobs whose state.json "name" is that name and
that has a "bridgeSessionId" gets its title read (GET /v1/code/sessions/<id>) and, when it differs, set to the name
(PUT with {"title": ...}), the same call Claude Code makes when it retitles a session.
`--bridge <id> <name>` (any number of pairs, mixed with names) gives the Remote Control session itself, for a session
that has no job: the PC Service server's own session (start-servers.ps1, Sync-ServerTitle; resume-lib.ps1, Get-ServerBridgeId). A restart brings back the
session made at the server's first start, with that start's title (the server was once named Pult), and `--name`
does not change it. In the output its <job> is the bridge id. Auth: the owner's Claude login
(~/.claude/.credentials.json, claudeAiOauth.accessToken). Nothing is written locally.
`--status <bridge session id>` changes nothing and prints `STATUS <status>` (`active`, `archived`) of that session, or
`STATUS-FAILED <reason>`: the watcher does not bring back a session archived in the app.

One line per name: `TITLE <old> -> <new> <job>` (changed), `TITLE-OK <name> <job>` (already right,
also when the title is the name after a mark in brackets, `(2) `, `(>) ` or `(Z) `, that dev-kit's title_count.py sets),
`TITLE-SKIP <name>: <reason>` (no job, no link) or `TITLE-FAILED <name> <job>: <reason>`. Exit code 0, or 1 when any
call failed (an expired login token gives 401; the next run tries again).
Env overrides (tests): DEV_KIT_JOBS_DIR, DEV_KIT_CREDENTIALS_FILE, DEV_KIT_SESSIONS_API (base URL).
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

JOBS = Path(os.environ.get("DEV_KIT_JOBS_DIR") or Path.home() / ".claude" / "jobs")
CREDS = Path(os.environ.get("DEV_KIT_CREDENTIALS_FILE") or Path.home() / ".claude" / ".credentials.json")
API = (os.environ.get("DEV_KIT_SESSIONS_API") or "https://api.anthropic.com").rstrip("/")

MARK = re.compile(r"^\((?:\d+!?>?|>|Z|\?|!\?|M)\) ")  # the marks of dev-kit's title_count.py (its MARK_RE)


def newest_jobs():
    """name -> (job folder name, bridgeSessionId) of the most recently updated job with that name (marks left out) and a link."""
    found = {}
    for f in JOBS.glob("*/state.json"):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        name, bridge = s.get("name"), s.get("bridgeSessionId")
        if not isinstance(name, str) or not isinstance(bridge, str) or not bridge:
            continue
        while MARK.match(name):  # a session brought back may carry its app title's mark
            name = MARK.sub("", name)
        at = str(s.get("updatedAt") or "")
        if name not in found or at > found[name][0]:
            found[name] = (at, f.parent.name, bridge)
    return {n: (job, bridge) for n, (_, job, bridge) in found.items()}


def call(method, bridge, token, body=None):
    req = urllib.request.Request(f"{API}/v1/code/sessions/{bridge}", method=method,
                                 data=None if body is None else json.dumps(body).encode("utf-8"), headers={
        "Authorization": "Bearer " + token, "anthropic-version": "2023-06-01", "Content-Type": "application/json",
        "anthropic-beta": "ccr-byoc-2025-07-29,oauth-2025-04-20", "User-Agent": "claude-cli (pc-kit)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read() or b"{}")


def parse(argv):
    """[(name, job, bridge or None)]: a plain name is looked up in the jobs, `--bridge <id> <name>` is given."""
    out, i = [], 0
    while i < len(argv):
        if argv[i] == "--bridge" and i + 2 < len(argv):
            out.append((argv[i + 2], argv[i + 1], argv[i + 1]))
            i += 3
        else:
            out.append((argv[i], None, None))
            i += 1
    return out


def main(argv):
    try:
        token = json.loads(CREDS.read_text(encoding="utf-8"))["claudeAiOauth"]["accessToken"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"TITLE-FAILED *: no login token ({type(e).__name__})")
        return 1
    if argv[:1] == ["--status"] and len(argv) == 2:
        try:
            d = call("GET", argv[1], token)
            print(f"STATUS {(d.get('response_shape') or d).get('status')}")
            return 0
        except Exception as e:  # network, HTTP status, bad JSON
            print(f"STATUS-FAILED {e}")
            return 1
    jobs, failed = newest_jobs(), False
    for name, job, bridge in parse(argv):
        if bridge is None:
            if name not in jobs:
                print(f"TITLE-SKIP {name}: no job with a Remote Control link")
                continue
            job, bridge = jobs[name]
        try:
            d = call("GET", bridge, token)
            old = (d.get("response_shape") or d).get("title")
            if MARK.sub("", old or "") == name or old == name:
                print(f"TITLE-OK {name} {job}")
                continue
            call("PUT", bridge, token, {"title": name})
            print(f"TITLE {old} -> {name} {job}")
        except Exception as e:  # network, HTTP status, bad JSON: reported, the next run retries
            failed = True
            print(f"TITLE-FAILED {name} {job}: {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
