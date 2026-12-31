"""The log of the mark changes in the sessions' titles (docs/features/session-titles-show-state.md, "The log of the marks").

`title_count.py` calls `add` at the one place that sets a title, for the hook's sender and the watcher's check alike, so a line
is written only for a mark the app really got. A line: `2026-12-24 04:12:33 «Discuss: Меню»: (1) -> (1>), бо працює «Run the tests»`.
The file: `<root>/title-count/changes.log`; past LIMIT it becomes `changes.log.old`, replacing the one before.

The reason is worked out from the two marks and the session's record, whose fields for it are: "last" ({"k", "text"}: the last
event of the count), "prompt" (what began the running turn, in words) and "runs" (what still works after the turn).
"""
import os
import re
import time
from pathlib import Path

import session_titles
import standing_runs

LIMIT = 1024 * 1024
WORDS = 60  # signs of a quoted message or description
SUMMARY_RE = re.compile(r"<summary>(.*?)</summary>", re.S)
PEER_RE = re.compile(r"""<cross-session-message\b[^>]*\bfrom-name=["']([^"']+)["']""")
FREED_SEC = 120  # a mark that changed this soon after a permission prompt ended changed for that
UNKNOWN = "невідомо"


def short(text):
    # Half an emoji cannot be written to a file.
    text = " ".join(str(text or "").encode("utf-8", "replace").decode("utf-8").split())
    return text if len(text) <= WORDS else text[:WORDS - 1].rstrip() + "…"


def mark_in(title):
    """What stands in the brackets of a title: '' when it has no mark, None for an unknown title."""
    if title is None:
        return None
    found = session_titles.MARK_RE.match(title)
    return found.group(0).strip()[1:-1] if found else ""


def prompt_words(prompt, own):
    """What began a turn. own = the owner's text in the prompt, None when it is not his."""
    if own is not None:
        return f"твоє повідомлення «{short(own)}»" if own else "твоє повідомлення"
    text = str(prompt or "")
    peer, summary = PEER_RE.search(text), SUMMARY_RE.search(text)
    if peer:
        return f"прийшло повідомлення сесії «{short(session_titles.bare(peer.group(1)))}»"
    if text.lstrip().startswith("<task-notification"):
        return f"прийшла звістка «{short(summary.group(1))}»" if summary else "прийшла звістка про фонову роботу"
    return "почався новий хід"


def named_runs(tasks):
    """The working entries of a Stop call's `background_tasks`, in words: a monitor or a standing command is none."""
    return [short(task.get("description") or task.get("command") or task.get("type"))
            for task in tasks if isinstance(task, dict) and task.get("status") == "running"
            and task.get("type") != "monitor" and not standing_runs.task_stands(task)]


def job_runs(data, path=None):
    """The same from a job's data. With `path`, its transcript is read for the descriptions of the commands: a slow step."""
    fan = data.get("fan")
    runs = [run for run in (fan if isinstance(fan, list) else ())
            if isinstance(run, dict) and not run.get("doneAt") and run.get("kind") != "monitor"]
    told = {}
    shells = {str(run.get("id")) for run in runs if run.get("kind") == "shell"}
    if path and shells:
        try:
            told = standing_runs.launches(path, shells)
        except OSError:
            pass
    found = []
    for run in runs:
        command, about = told.get(str(run.get("id"))) or (run.get("label"), "")
        if run.get("kind") != "shell" or not standing_runs.stands(command, about):
            found.append(short(about or command))
    return [name for name in found if name]


def reason(old, new, record):
    """Why the mark `old` became `new`, in the owner's words."""
    last, error = record.get("last") or {}, (record.get("error") or {}).get("kind")
    if new == "!?":
        return {"safeguards": "Claude відмовився вести цю розмову далі", "other": "сесія довго стоїть на помилці Claude"}.get(
            error, "процес сесії впав і не піднявся")
    if new == "?":
        return "скрипт не може прочитати сесію"
    said = []
    if not old:
        said.append("позначки ще не було" if old == "" else "попередня позначка невідома")
    elif old in ("!?", "?"):
        said.append("сесію знову можна прочитати" if old == "?" else "сесія знову працює" if not record.get("down")
                    else "процесу сесії немає, відлік до поломки почався спочатку")
    before, after = re.sub(r"[>Z?]|!\?", "", old or ""), re.sub(r"[>Z]", "", new)
    his = f"твоє повідомлення «{short(last.get('text'))}»" if last.get("text") else "твоє повідомлення"
    if before != after:
        if record.get("held"):
            said.append("команда чекає твого дозволу")
        elif time.time() - (record.get("freed") or 0) < FREED_SEC:
            said.append("команда більше не чекає дозволу")
        elif after:
            if record.get("buttons"):
                said.append(f"питання з кнопками: {after}")
            elif last.get("k") == "owner":
                said.append(f"хід перервано без відповіді, питання знову чекають: {after}")
            elif record.get("shown") and record["shown"] >= record.get("at", 0):
                said.append(f"відповідь сесії не змінила питань, відкритих лишилось {after}")
            else:
                said.append(f"відкритих питань у відповіді сесії: {after}")
        elif record.get("hidden") or last.get("k") == "owner":
            said.append(his)
        elif last.get("k") == "answered":
            said.append("ти відповів на питання з кнопками")
        else:
            said.append("відповідь сесії нічого не питає")
    others = sorted({name for wait in record.get("waits") or () for name in wait.get("to") or ()})
    if new == "Z" and record.get("state") == "other":
        said.append("чекає на " + ", ".join(f"«{short(name)}»" for name in others) if others else "чекає на іншу подію")
    if new.endswith(">") and not (old or "").endswith(">"):
        runs = record.get("runs") or []
        if runs:
            said.append("працює " + ", ".join(f"«{name}»" for name in runs[:3]) + (f" і ще {len(runs) - 3}" if runs[3:] else ""))
        elif record.get("turn"):
            said.append(record.get("prompt") or "почався новий хід")
        else:
            said.append("сесія працює")
    elif (old or "").endswith(">") and not new.endswith(">") and not record.get("buttons"):
        said.append("процес сесії зупинився" if record.get("down") else "вона стоїть" if record.get("held") else {"limit": "сесію зупинив ліміт Claude", None: "робота закінчилась"}.get(error, "сесію зупинила помилка Claude"))
    return "; ".join(dict.fromkeys(said)) or "змінився стан сесії"


def add(folder, name, old, new, why):
    """Write the line of one change. old and new = what stands in the brackets ('' no mark, None unknown). It never raises: a
    title must not fail for its log."""
    import title_count  # here: it imports this module
    if old == new:
        return
    shown = [UNKNOWN if mark is None else f"({mark})" if mark else "без позначки" for mark in (old, new)]
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} «{name}»: {shown[0]} -> {shown[1]}, бо {why}\n"
    path = Path(folder) / "changes.log"
    try:
        with title_count.locked(folder, "changes.lock", 1.0) as taken:
            if taken and path.exists() and path.stat().st_size > LIMIT:
                os.replace(path, path.with_suffix(".log.old"))
            with open(path, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(line)
    except (OSError, ValueError):
        pass
