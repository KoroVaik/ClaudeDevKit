"""Stop hook: a project lead's reply to an event keeps the message form.

Scope is narrow on purpose (docs/features/lead-messages-to-the-owner.md): only a lead session (its title starts with «L: », see `scripts/session_titles.py`), only a
turn not woken by the owner (a session's message, a PC Service event, a subagent notice, a timer). Any text block before
the turn's last message (a step note before or between tool calls; launch lines and the named one-liners, such as the restart line, left
out) is a miss, in any language.
The turn's final text must be empty, one of the named short exceptions of `dev-kit:project-lead` (the forced line
«Без змін з HH:MM...», or «Чекаю на твою відповідь на N питання (з HH:MM).» while a question window waits, must be the
line `unchanged_line` gives, as `dev-kit-sessions unchanged` prints it, when the transcript dates one; a forced line
where that command gives the window again in full is a miss), or the bold
blocks of "Message templates" (the first title carries the message's time, «**Статуси сесій** (14:05)», within
a few minutes before the message's timestamp) with no free text before, between or after them (a first line «**Готово:** ...» or «**Не вийшло:** ...», the result of
the owner's own request, or «**Відповідь:** ...», the answer to his complaint or question, may open the reply or be all of it; the question window's closing question, or its one item with its `Рекомендую:` line, may end the message). The launch lines the owner's global
rules demand («помічник: ...», «сесія: ...») are left out before the check: the Lead writes one before the tool call,
and the transcript may not hold the turn's last message yet when the hook reads it. A miss is a soft nudge: the hook asks for one short
extra step that sends no new text, so the owner never sees the message twice. The hook never blocks twice in a row
(`stop_hook_active`) and any error ends it with exit code 0 and no output."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import base_rules  # noqa: E402  the user's values: `lead.titles`, `lead.prose_titles`, `lead.advice`, `texts.lead_nudge`
import session_titles  # noqa: E402  the new and the old lead and discussion prefixes
import unchanged_line  # noqa: E402  the forced line (no change, or waiting on the owner's answer) and its time


def configure():
    """Set the block titles, the closing advice words and the nudge from the user's values (read at each run)."""
    global TITLES, PROSE_TITLES, CLOSING_RE, NUDGE
    values = base_rules.load()
    lead = values["lead"]
    TITLES, PROSE_TITLES = tuple(lead["titles"]), tuple(lead["prose_titles"])  # prose: body is sentences, not a list
    advice = "|".join(map(re.escape, lead["advice"]))
    CLOSING_RE = re.compile(r"(\?\s*(\([^()]*\))?\s*$)|(\+ або -\s*$)|(^(" + advice + r")\b)")
    NUDGE = values["texts"]["lead_nudge"]


ONE_LINERS = (
    "Зараз нічого не працює і нічого не чекає на тебе.",  # forced output with nothing running
    *(f"Відкрий сесію «{prefix}" for prefix in session_titles.TALK_PREFIXES),  # the one line after starting a discussion or an interaction
    "Тест пушу:",  # push test readiness step
    "Пуш «Тест",  # push test result question
    "⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ",  # restart lines
    "Обговорення закрите",
    "Злито: ",  # the one-line merge note of a ГОТОВО during the owner's talk (project-lead "Wake-up")
)
RESULT_LINES = ("**Готово:**", "**Не вийшло:**", "**Відповідь:**")  # first line: an owner request's result, or the answer to his complaint or question
TITLE_RE = re.compile(r"^\*\*(.+?)\*\*(?:\s*\((\d{2}:\d{2})\))?\s*$")  # a block title; the first one has the time
LATE_MINUTES = 3  # the title's time may be this many minutes before the message's own timestamp (writing takes time)
LIST_LINE_RE = re.compile(r"^(\s+\S|-\s|\d+\.\s|і ще \d+ питан|✅ Вирішено: |\*[^*]+\*\s*$)")  # the counter line; a resolved line; a sub-section line
LAUNCH_RE = re.compile(r"^\s*(помічник|сесія|helper|session): .+ · (модель|model): .*$\n?", re.MULTILINE | re.IGNORECASE)  # a launch line
configure()


def read_entries(path):
    entries = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    return entries


def session_title(entries):
    """The latest custom title or agent name in the transcript."""
    title = ""
    for entry in entries:
        if entry.get("type") == "custom-title":
            title = str(entry.get("customTitle") or title)
        elif entry.get("type") == "agent-name":
            title = str(entry.get("agentName") or title)
    return title


def is_tool_result(entry):
    content = (entry.get("message") or {}).get("content")
    return isinstance(content, list) and any(isinstance(part, dict) and part.get("type") == "tool_result"
                                             for part in content)


def turn_start(entries):
    """Index of the user entry that woke the current turn (not a tool result or a host companion note)."""
    for index in range(len(entries) - 1, -1, -1):
        entry = entries[index]
        if entry.get("type") != "user" or is_tool_result(entry):
            continue
        if entry.get("turnCompanion") or entry.get("ownNote"):
            continue
        return index
    return None


def woken_by_owner(entry):
    origin = entry.get("origin") or {}
    if origin.get("kind") == "human" or entry.get("turnOrigin") == "human":
        return True
    return not entry.get("turnOrigin") and not origin  # an unknown format counts as the owner's: stay narrow


def owner_still_waits(entries, start):
    """Whether the owner's last message has had no final reply before this turn: the turn then answers the owner
    (the Lead's reply to the owner's own question keeps the global caps, not the blocks)."""
    owner = None
    for index in range(start - 1, -1, -1):
        entry = entries[index]
        if entry.get("type") == "user" and not is_tool_result(entry) and woken_by_owner(entry):
            owner = index
            break
    if owner is None:
        return False
    for entry in entries[owner + 1:start]:
        message = entry.get("message") or {}
        if entry.get("type") == "assistant" and message.get("stop_reason") == "end_turn" and any(
                isinstance(part, dict) and part.get("type") == "text" and (part.get("text") or "").strip()
                for part in message.get("content") or []):
            return False
    return True


def final_text(entries, start):
    """Text blocks of the turn's last assistant message."""
    last_id = None
    for entry in entries[start + 1:]:
        if entry.get("type") == "assistant":
            last_id = (entry.get("message") or {}).get("id")
    if last_id is None:
        return ""
    parts = []
    for entry in entries[start + 1:]:
        message = entry.get("message") or {}
        if entry.get("type") != "assistant" or message.get("id") != last_id:
            continue
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text") or "")
    return "\n".join(parts).strip()


def early_texts(entries, start):
    """Non-empty text blocks of the turn's assistant messages before its last one, launch lines left out: on an
    event turn each is a step note the owner sees (project-lead "Forced output"), with no exception."""
    last_id = None
    for entry in entries[start + 1:]:
        if entry.get("type") == "assistant":
            last_id = (entry.get("message") or {}).get("id")
    texts = []
    for entry in entries[start + 1:]:
        message = entry.get("message") or {}
        if entry.get("type") != "assistant" or message.get("id") == last_id:
            continue
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "text":
                text = LAUNCH_RE.sub("", part.get("text") or "").strip()
                if text and not text.startswith(ONE_LINERS):  # a named one-liner, the restart line most of all
                    texts.append(text)
    return texts


def final_moment(entries, start):
    """The local time of the turn's last assistant message, or None."""
    for entry in reversed(entries[start + 1:]):
        if entry.get("type") == "assistant":
            try:
                return datetime.fromisoformat(str(entry.get("timestamp") or "").replace("Z", "+00:00")).astimezone()
            except ValueError:
                return None
    return None


def time_problem(given, moment):
    """None when the title's HH:MM is the message's time (up to LATE_MINUTES before it), else a reason."""
    if not given:
        return "у першому заголовку немає часу: допиши «(HH:MM)» з команди dev-kit-sessions now"
    if moment is None:
        return None
    hours, minutes = map(int, given.split(":"))
    late = (moment.hour * 60 + moment.minute - hours * 60 - minutes) % (24 * 60)
    if late > LATE_MINUTES:
        return f"час у першому заголовку не той: має бути «({moment.strftime('%H:%M')})» з команди dev-kit-sessions now"
    return None


def form_problem(text, expected="", moment=None):
    """None when the text keeps the form, else a short reason in Ukrainian. `expected` is the forced line the
    transcript gives (unchanged_line.line), '' or an undated line when it dates none: then any forced line
    passes. `moment` is the message's own local time; the first block title must carry a time near it (any time when
    None)."""
    configure()
    text = LAUNCH_RE.sub("", text).strip()
    if unchanged_line.is_forced(text):  # forced output with nothing changed: only this line, nothing after it
        if expected and not unchanged_line.is_forced(expected):  # the window is due again (unchanged_line.repeat)
            return "вікно питань уже далеко в чаті: покажи його знову повністю, як дає команда dev-kit-sessions unchanged"
        if expected and unchanged_line.given_time(expected) and text != expected:
            shown = expected.replace("\n", " / ")
            return f"рядок без змін не той: має бути «{shown}» з команди dev-kit-sessions unchanged"
        return None
    if not text or text.startswith(ONE_LINERS):
        return None
    paragraphs = [p.strip("\n") for p in re.split(r"\n\s*\n", text) if p.strip()]
    if paragraphs[0].startswith(RESULT_LINES):  # the result of the owner's own request opens the reply, above the blocks
        paragraphs = paragraphs[1:]
        if not paragraphs:
            return None
    first = TITLE_RE.match(paragraphs[0].splitlines()[0].strip())
    if not first or first.group(1) not in TITLES:
        return "текст перед блоками або замість них"
    problem = time_problem(first.group(2), moment)
    if problem:
        return problem
    blocks = []  # [title, [paragraphs]]
    for paragraph in paragraphs:
        lines = paragraph.splitlines()
        title = TITLE_RE.match(lines[0].strip())
        if title and title.group(1) in TITLES:
            blocks.append([title.group(1), []])
            rest = "\n".join(lines[1:]).strip("\n")
            if rest:
                blocks[-1][1].append(rest)
        else:
            blocks[-1][1].append(paragraph)
    for number, (title, body) in enumerate(blocks):
        if title in PROSE_TITLES:
            continue
        free = [i for i, p in enumerate(body) if not all(LIST_LINE_RE.match(line) for line in p.splitlines())]
        if not free:
            continue
        last_block = number == len(blocks) - 1
        trailing = free == list(range(len(body) - len(free), len(body)))
        if not last_block or not trailing or len(free) > 2:
            return f"вільний текст у блоці «{title}»"
        if not CLOSING_RE.search(body[-1].splitlines()[-1].strip()):
            return f"вільний текст після блоку «{title}»"
    return None


def check(call):
    """The Stop hook's output dict, or None to let the turn end."""
    if call.get("stop_hook_active"):
        return None
    path = call.get("transcript_path")
    if not path:
        return None
    entries = read_entries(path)
    if not session_title(entries).startswith(session_titles.LEAD):
        return None
    start = turn_start(entries)
    if start is None or woken_by_owner(entries[start]) or owner_still_waits(entries, start):
        return None
    problem = None
    if early_texts(entries, start):
        problem = "текст перед викликом інструмента або між викликами: на такому кроці пиши лише кінцеве повідомлення"
    if problem is None:
        problem = form_problem(final_text(entries, start), unchanged_line.line(entries, start + 1),
                               final_moment(entries, start))
    if problem is None:
        return None
    return {"decision": "block", "reason": NUDGE.format(why=problem)}


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        out = check(call)
    except Exception:
        return
    if out:
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump(out, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
    sys.exit(0)
