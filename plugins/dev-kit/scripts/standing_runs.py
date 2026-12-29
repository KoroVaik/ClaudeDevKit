"""Which background commands of a session only stand - they serve something (an app, a dev server) or wait for the owner -
and so are no work of the session (docs/features/session-titles-show-state.md, "`>` comes after about 10 seconds").

Claude Code tells nothing of the kind of a command, only its text and the description the session gave it, so `stands`
judges those two, for any project. In doubt it says no: the command counts as work. Readers: the title
(`title_count.py`), the waits and the report clock (`sessions.py`), the check of a ЧЕКАЮ (`message_kinds.own_runs`), the store of
records (`records/transcripts.py`).

Where the two texts come from: a Stop call's `background_tasks` holds both. A job file's `fan` holds only the command,
cut at about 200 signs; `only_stands` finds the rest in the transcript by the run's id.

The title alone also uses a sign that needs no words, `long_quiet`: a real long job looks the same, and a wrong mark costs
less than a wait or a report taken as over.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

STANDS_SEC = 3 * 3600  # a command that has run this long in a session quiet for as long only stands
SHELLS = ("Bash", "PowerShell")
NO_WORK = ("session_cron", "monitor")  # the kinds of a job's tasks in flight that are no work
LAUNCHED = re.compile(r"running in background with ID:\s*([A-Za-z0-9_-]+)", re.IGNORECASE)

SPLIT = re.compile(r"\|\||&&|(?<![>&])&(?![>&])|[;|\n]")
REDIRECT = re.compile(r"\s*(?:\d|&|\*)?>{1,2}\s*(?:&\d|\"[^\"]*\"|'[^']*'|[^\s\"']+)")
# What may stand before the program: a time limit, a variable, a runner.
PREFIX = re.compile(r"^(?:timeout\s+(?:-\S+\s+)*\d+\w?\s+|nohup\s+|exec\s+|env\s+|[A-Za-z_]\w*=(?:\"[^\"]*\"|'[^']*'|[^\s\"']*)\s+"
                    r"|npx\s+(?:-\S+\s+)*|bunx\s+|(?:pnpm|yarn)\s+(?:exec|dlx)\s+|(?:uv|poetry|pipenv)\s+run\s+)+")
# A part that only prepares or shows; one with a command inside it (`$(...)`, `<(...)`) may hide work.
SETUP = re.compile(r"^(?!.*(?:[$<>]\(|`))(?:(?:cd|pushd|export|set|source|\.|mkdir|echo|sleep|set-location|start-sleep|tee|"
                   r"tail|cat|true)(?:\s.*)?|\$?[\w:]+\s*=\s*\S*|)$", re.IGNORECASE | re.DOTALL)
SERVER = re.compile(r"""^(?:
    (?:npm|pnpm|yarn|bun)(?:\.cmd)? (?:\s+-\S+)* (?:\s+run)? \s+ (?:start|(?:dev|serve|preview|watch|storybook)
        (?::(?:web|app|api|client|server|frontend|backend|ui|site|docs|all|local|host|lan|admin|mobile))?) (?=\s|$)
  | (?:vite|astro|nuxt|nuxi|next)(?:\s+(?:dev|serve|preview|start))? (?=\s+-|\s*$)
  | ng\s+serve | webpack(?:-dev-server|\s+serve) | (?:http|live|json)-server | serve | storybook\s+dev
  | (?:\S*[\\/])?(?:python|py)[\d.]*(?:\.exe)? (?:\s+-(?:[^m\s]\S*)(?:\s+utf8)?)* \s+ (?:
        -m\s+(?:http\.server|uvicorn|gunicorn|hypercorn|streamlit\s+run|flask(?:\s+(?:--app|-A)\s+\S+|\s+--debug)*\s+run)\b | \S*manage\.py\s+runserver\b )
  | uvicorn | gunicorn | hypercorn | flask(?:\s+(?:--app|-A)\s+\S+|\s+--debug)*\s+run | streamlit\s+run | jupyter[\s-](?:lab|notebook)
  | dotnet\s+watch | (?:bin/)?rails\s+(?:s|server) | php\s.*-S | ngrok | cloudflared\s+tunnel | claude\s+remote-control
  | (?:(?:\S*[\\/])?(?:node|deno|bun|python|py|tsx|ts-node|ruby|php)[\d.]*(?:\.exe)? (?:\s+(?:-\S+|run|utf8))* \s+)
        [\"']?(?:[^\s\"']*[\\/])?(?:(?:dev|web|api|app|http|static|file|mock|preview|local|game)[-_.]?)?(?:server|serve)\.\w+[\"']?
  )(?=\s|$)""", re.IGNORECASE | re.VERBOSE)
# A run of a server that ends by itself.
ENDS = re.compile(r"(?:^|\s)(?:build|test|tests|--?(?:test|check|once|help|version|build|dry-run))(?=\s|$)", re.IGNORECASE)

SERVES = re.compile(r"^serv(?:e|es|ing)\s|^host(?:s|ing)?\s+(?:the|a|an|my|our)\s|"
                    r"^(?:start|run|launch|keep)\s+(?:(?:the|a|an|my|our)\s+)?"
                    r"(?:(?!(?:on|to|from|against|with|via|in|for|of)\b)[\w.'’-]+\s+){0,4}server"
                    r"(?=\s*$|[.,(]|\s+(?:on|in|for|at|as|with|from|again|locally|up|running)\b)", re.IGNORECASE)
# What the wait is for must be the owner's own act: «the owner's CI run» is work.
WAITS = re.compile(r"^(?:keep\s+)?(?:wait|watch|listen)(?:s|ing)?\s+(?:\w+\s+)?(?:for|until|till|on)\s+(?:the\s+)?"
                   r"(?:(?:he|she|him|her)\b|(?:owner|user)(?=\s*\.?$|\s+(?:to|in|on|at|before|is|has|says?|press\w*|"
                   r"click\w*|taps?|answers?|repl\w+|opens?|plays?|cho\w+|decides?|confirms?|input|feedback)\b)"
                   r"|(?:owner|user)['’]s\s+(?:\w+\s+)?(?:done|answers?|reply|replies|press|click|tap|choice|decision|input|"
                   r"feedback|word|yes|confirmation|verdict|message)\b)[^,;]*$", re.IGNORECASE)
# The same wait with nobody named: for a press («the next "Done" in the game»), which only a person makes. An answer or a
# choice counts only on a screen, since a server or another session answers too, and so does a bare «Done»; the text ends there («in the game log» is work).
SCREEN = (r"\s+(?:in|on)\s+(?:the|his|her|their|a|an)\s+(?:(?:game|web|phone|mobile|quiz|mockup)\s+)?"
          r"(?:game|form|page|app|mockup|browser|phone|screen|window|dialog|quiz|survey)")
LABEL = r"(?:done|ok|yes|next|submit|save|send|start|stop|ready)"
BUTTON = rf"[\"'«“]?{LABEL}[\"'»”]?"
PRESSED = re.compile(r"^(?:keep\s+)?(?:wait|watch|listen)(?:s|ing)?\s+(?:"
                     r"for\s+(?:(?:the|a|an)\s+)?(?:(?:next|first|second|last|new|another)\s+)?(?:"
                     rf"(?:press|tap|click)(?:\s+(?:of|on)\s+(?:the\s+)?{BUTTON}(?:\s+button)?)?(?:{SCREEN})?"
                     rf"|{BUTTON}\s+(?:button|press|tap|click)(?:{SCREEN})?"
                     rf"|(?:done|[\"'«“]{LABEL}[\"'»”]|answer|reply|choice|pick|feedback){SCREEN})"
                     rf"|(?:until|till)\s+(?:the\s+)?(?:{BUTTON}|button|{BUTTON}\s+button)\s+is\s+"
                     rf"(?:pressed|tapped|clicked)(?:{SCREEN})?)\s*\.?$", re.IGNORECASE)
# How a description of a known server command may begin when it also names work (what the server is for).
STARTS = re.compile(r"^(?:(?:re)?start|serv|host|launch|keep|open)", re.IGNORECASE)
# A description that also names work.
WORKS = re.compile(r"\b(?:and|then|build\w*|tests?|testing|check\w*|finish\w*|complet\w*|ends?|import\w*|crawl\w*|"
                   r"download\w*|upload\w*|deploy\w*|install\w*|migrat\w*|jobs?|runs?\s+out)\b", re.IGNORECASE)


def stands(command, description=""):
    """Whether a background command only serves something or waits for the owner. In doubt: no."""
    command, description = str(command or "").strip(), str(description or "").strip()
    if (WAITS.match(description) or PRESSED.match(description)) and not WORKS.search(description):
        return True
    if not command or "<<" in command:
        return False
    parts = [PREFIX.sub("", REDIRECT.sub("", part).strip()) for part in SPLIT.split(command)]
    parts = [part for part in parts if not SETUP.match(part)]
    if not parts or any(ENDS.search(part) for part in parts):
        return False
    if all(SERVER.match(part) for part in parts):
        return bool(STARTS.match(description)) or not WORKS.search(description)
    return len(parts) == 1 and bool(SERVES.match(description)) and not WORKS.search(description)


def task_stands(task):
    """The same for one entry of a Stop call's `background_tasks`."""
    return task.get("type") == "shell" and stands(task.get("command"), task.get("description"))


def launches(path, wanted):
    """run id -> (command, description) of the wanted background commands, from the transcript."""
    calls, found = {}, {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            if '"run_in_background"' not in raw and "running in background with ID" not in raw:
                continue
            try:
                content = (json.loads(raw).get("message") or {}).get("content")
            except (ValueError, AttributeError):
                continue
            for block in content if isinstance(content, list) else ():
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("name") in SHELLS:
                    given = block.get("input") if isinstance(block.get("input"), dict) else {}
                    calls[block.get("id")] = (given.get("command"), given.get("description"))
                elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                    run = LAUNCHED.search(json.dumps(block.get("content"), ensure_ascii=False)[:600])
                    if run and run.group(1) in wanted:
                        found[run.group(1)] = calls[block["tool_use_id"]]
    return found


def long_quiet(data, now):
    """The ids of a job's commands that have run for STANDS_SEC while the session had no turn. `updatedAt` tells the end of
    the last turn; the transcript's write time does not, since Claude Code writes to it with no turn too."""
    try:
        quiet = now - datetime.fromisoformat(str(data.get("updatedAt")).replace("Z", "+00:00")).timestamp()
    except (ValueError, OSError, OverflowError):
        return set()
    fan = data.get("fan")
    if quiet < STANDS_SEC or not isinstance(fan, list):
        return set()
    started = {str(run.get("id")): run.get("startedAt") for run in fan if isinstance(run, dict)}
    # Below 1e12 it is no time in milliseconds.
    return {run for run, at in started.items()
            if type(at) in (int, float) and at > 1e12 and now - at / 1000 >= STANDS_SEC}


def only_stands(data, transcript=None, now=None):
    """Whether something of a job (its `state.json` data) runs and all of it only stands: background commands that serve
    or wait for the owner, beside timers and monitors at most. With `now` (the title), `long_quiet` counts too."""
    flying = data.get("inFlight")
    kinds = flying.get("kinds") if isinstance(flying, dict) else None
    if not isinstance(kinds, list) or set(kinds) - set(NO_WORK) != {"local_bash"}:
        return False
    fan = data.get("fan")
    runs = {str(run.get("id")): str(run.get("label") or "") for run in (fan if isinstance(fan, list) else ())
            if isinstance(run, dict) and run.get("kind") == "shell" and not run.get("doneAt")}
    if not runs or kinds == ["local_bash"] and flying.get("tasks") != len(runs):
        return False  # the list and the count disagree: one of them lags
    # A cut command may hide work after the cut.
    open_runs = {run for run, label in runs.items() if label.endswith("…") or not stands(label)}
    if now is not None:
        open_runs -= long_quiet(data, now)
    if not open_runs:
        return True
    path = transcript or data.get("linkScanPath")
    try:
        told = launches(path, open_runs) if path else {}
    except OSError:
        return False
    return all(run in told and stands(*told[run]) for run in open_runs)


def turn_over(agent, job, transcript=None):
    """Whether a live entry of the session list (`claude agents --json`) that shows as busy has its turn over and only
    standing commands left. The list says `busy` for both; the session's own process entry says `shell`."""
    base = os.environ.get("DEV_KIT_JOBS_DIR")
    folder = (Path(base).parent if base else Path.home() / ".claude") / "sessions"
    try:
        entry = json.loads((folder / f"{int(agent.get('pid'))}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return False
    return isinstance(entry, dict) and entry.get("status") == "shell" and only_stands(job, transcript)
