"""Stop hook: a project lead's reply to an event keeps the message form; a «Design:» session's reply that names an item
carries its screenshot (`scripts/design_shots.py`, the whole check). The rest of this text is about the lead. A reply with two or more `# ` topics
has its own check, `topics_problem`.

Scope is narrow on purpose (docs/features/lead-messages-to-the-owner.md): only a lead session (its title starts with «L: », see `scripts/session_titles.py`), only a
turn not woken by the owner (a session's message, a PC Service event, a subagent notice, a timer). Any text block before
the turn's last message (a step note before or between tool calls; launch lines, the named one-liners, such as the restart line, and a text right over its picture left
out) is a miss, in any language.
The turn's final text must be empty, one of the named short exceptions of `dev-kit:project-lead` (the forced line
«**Без змін:** з HH:MM», or the window's count line «**Чекаю на тебе (N):** ... (з HH:MM)» while a question window waits, must be the
line `unchanged_line` gives, as `dev-kit-sessions unchanged` prints it, when the transcript dates one; a forced line
where that command gives the window again in full, or one in the old form «Без змін з HH:MM...», is a miss), or the bold
blocks of "Message templates" (the first title carries the message's time, «**Статуси сесій:** на 14:05», within
a few minutes before the message's timestamp; a title in the old form «**Статуси сесій** (14:05)» is a miss) with no
free text before, between or after them (block lines are bold-label lines in the one template of service lines,
docs/features/one-look-for-service-lines.md: «**Працює:** «M: X» - що (~15 хв)»; the old list line «- працює - ...»,
«✅ Вирішено: ...» or a time left with «лишилось» is a miss; a first line «**Готово:** ...» or «**Не вийшло:** ...», the result of
the owner's own request, or «**Відповідь:** ...», the answer to his complaint or question, or «**Зроби:** ...», a request for him to act with its
«Чекаю на підтвердження "+"» line, or «**Помилка:** ...», an admitted mistake with its cause, or what became of a rule (RULE_LINES), may open the reply or be all of it, and so may the one-line «**Висновок:** ...» under a set of pictures, after it; the window's count line ends the message; a window of older rules, with a closing question or one item with its «(бо ...)» line, passes too). The launch lines the owner's global
rules demand (a grey line with its time, «**Запущено:** ...») are left out before the check: the Lead writes one between tool calls,
and the transcript may not hold the turn's last message yet when the hook reads it, so that one comes with the call. A miss is a soft nudge: the hook asks for one short
extra step that sends no new text, so the owner never sees the message twice. The hook never blocks twice in a row
(`stop_hook_active`) and any error ends it with exit code 0 and no output.
In every turn, the owner's too, a session address that no output showed and no job has is sent back (`link_problem`)."""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import base_rules  # noqa: E402  the user's values: `lead.titles`, `lead.prose_titles`, `lead.advice`, `texts.lead_nudge`
import design_shots  # noqa: E402  the check of a «Design:» session's reply
import session_titles  # noqa: E402  the new and the old lead and discussion prefixes
import unchanged_line  # noqa: E402  the forced line (no change, or waiting on the owner's answer) and its time


def configure():
    """Set the block titles, the closing advice words and the nudge from the user's values (read at each run)."""
    global TITLES, PROSE_TITLES, CLOSING_RE, NUDGE
    values = base_rules.load()
    lead = values["lead"]
    TITLES = tuple(title.rstrip(":") for title in lead["titles"])  # compared without the colon: «Стан проєкту:»
    PROSE_TITLES = tuple(title.rstrip(":") for title in lead["prose_titles"])  # prose: body is sentences, not a list
    advice = "|".join(map(re.escape, lead["advice"]))  # the closing advice line «(бо ...)», «(раджу так, бо ...)»
    CLOSING_RE = re.compile(r"(\?\s*(\([^()]*\))?\s*$)|(\+ або -\s*$)|(^\((" + advice + r")(?!\w))")
    NUDGE = values["texts"]["lead_nudge"]


# The one-line messages, in the one template of service lines (docs/features/one-look-for-service-lines.md).
ONE_LINERS = (
    "**Без змін:** нічого не чекає на тебе",  # forced output with nothing running
    "**Без змін:** нічого не працює і не чекає на тебе",  # the same in the older form
    "**Відкрий:** «",  # the one line after starting a discussion or an interaction
    "**Відкрий:** [«",  # the same with the session name as a link
    "**Пуш:** надіслано",  # a sent push (project-lead/pushes.md)
    "**Від PC Service:** ",  # a request another session passed (project-lead/pc-service-request.md)
    "**Від «",
    "**Тест пушу:**",  # push test readiness step
    "Пуш «Тест",  # push test result question
    "**Перезапуск:**",  # restart lines
    "**Компакт:** ", "**Compact:** ",  # the Lead's warning before its compact (compact_talk.lead_lines)
    "**Обговорення закрито:**",
    "**Пауза:** ",  # the last line of a paused session (compact_pause.PAUSE_LINE)
    "**Злито:** ",  # the one-line merge note of a ГОТОВО during the owner's talk (project-lead "Wake-up")
)
# First line: an owner request's result, the answer to his complaint or question, or a request for him to act.
RESULT_LINES = ("**Готово:**", "**Не вийшло:**", "**Відповідь:**", "**Зроби:**")
# What became of a rule (agent-kit's "Rule edits"): alone, or among the first lines, above the blocks.
RULE_LINES = ("**Правило змінено:**", "**Правило не змінено:**", "**Повернуто:**", "**Передано:**")
PICTURE = (".png", ".jpg", ".jpeg", ".gif", ".webp")
LATE_MINUTES = 3  # the title's time may be this many minutes before the message's own timestamp (writing takes time)
# A block line: a bold-label line («**Працює:** «M: X» - що (~15 хв)», «**Чекає на тебе:** ...», «**Вирішено:** ...»),
# an indented or list line, a numbered item, the counter line, a sub-section line.
LIST_LINE_RE = re.compile(r"^(\*\*[^*]+:\*\*\s+\S|\s+\S|-\s|\d+\.\s|і ще \d+ питан|\*[^*]+\*\s*$)")
# Lines of the old form, refused: the Lead list line «- працює - «M: X» (лишилось ~15 хв)», «✅ Вирішено: ...», and
# the word «лишилось» in a time left.
OLD_LINE_RE = re.compile(r"^(-\s+(працює|чекає на тебе|стоїть[^-]*|зроблено)\s+-\s|✅)|\(лишилось ~")
# The end of a paused session with a question open (`handoff save --pause`): the count line, then the pause line.
PAUSE_END_RE = re.compile(r"^\*\*(?:Чекаю на тебе|Працюю далі, коли зможеш|Waiting on you|Still working, when you can) \(\d+!?\):\*\* [^\n]+\n+\*\*Пауза:\*\* [^\n]+$")
# After a custom compact, until his message is answered (autostart-gate.py LOAD_HEAD): what stands under it as a quote.
OWED_RE = re.compile(r"^\*\*(?:Працює|Working):\*\* [^\n]+(?:\n+\*\*(?:Чекаю на тебе|Працюю далі, коли зможеш|Waiting on you|Still working, when you can) \(\d+!?\):\*\* [^\n]+)?$")
LINK_RE = re.compile(r"claude\.ai/code/(session_\w+)")
LINK_REASON = ("Session link hook: no command output of this session shows the address {link}, so it may be made up "
               "(dev-kit:project-lead, «Статуси сесій»). Take the session's link from `dev-kit-sessions list` or "
               "`dev-kit-sessions others`, then send only the corrected line with it; with no link there, the name alone.")
question_count = unchanged_line.question_count  # agent-kit's reader of dot and grey lines
LAUNCH_RE = unchanged_line.LAUNCH_RE  # a launch line, the new and the old form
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
    """The latest custom title or agent name in the transcript, without marks."""
    title = ""
    for entry in entries:
        if entry.get("type") == "custom-title":
            title = str(entry.get("customTitle") or title)
        elif entry.get("type") == "agent-name":
            title = str(entry.get("agentName") or title)
    return session_titles.bare(title)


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


def with_last(entries, start, last):
    """The entries plus the turn's last message when the transcript does not hold it yet (`last`, given with the call)."""
    last = (last or "").strip()
    if not last or last in final_text(entries, start) or any(
            last == str(part.get("text") or "").strip() for entry in entries[start + 1:] if entry.get("type") == "assistant"
            for part in (entry.get("message") or {}).get("content") or [] if isinstance(part, dict)):
        return entries
    ids = [(entry.get("message") or {}).get("id") for entry in entries[start + 1:] if entry.get("type") == "assistant"]
    part = [entry for entry in entries[start + 1:] if ids and (entry.get("message") or {}).get("id") == ids[-1]]
    blocks = [block for entry in part for block in entry["message"].get("content") or [] if isinstance(block, dict)]
    if not any(block.get("type") == "tool_use" for block in blocks) and all(
            (block.get("text") or "").strip() in last for block in blocks if block.get("type") == "text"):
        entries = [entry for entry in entries if entry not in part]  # the first blocks of this very message
    return [*entries, {"type": "assistant", "timestamp": datetime.now(timezone.utc).isoformat(), "message": {
        "id": "last", "content": [{"type": "text", "text": last}]}}]


def forced_after_own_line(entries, start):
    """The forced line dated by a line of this very turn (its restart line), as `dev-kit-sessions unchanged` prints it
    when run after that line."""
    last_id = (next(entry for entry in reversed(entries) if entry.get("type") == "assistant").get("message") or {}).get("id")
    end = next(i for i in range(start + 1, len(entries)) if entries[i].get("type") == "assistant"
               and (entries[i].get("message") or {}).get("id") == last_id)
    return unchanged_line.old_line(entries, end)


def sends_picture(part):
    files = (part.get("input") or {}).get("files") or []
    return str(part.get("name") or "").endswith("SendUserFile") and any(str(name).lower().endswith(PICTURE) for name in files)


def early_texts(entries, start, over_pictures=True):
    """Non-empty text blocks of the turn's assistant messages before its last one, launch lines left out: on an
    event turn each is a step note the owner sees (project-lead "Forced output"), save, with `over_pictures` False,
    the text right over a picture it sends (agent-kit's "Order with pictures")."""
    last_id = None
    for entry in entries[start + 1:]:
        if entry.get("type") == "assistant":
            last_id = (entry.get("message") or {}).get("id")
    texts, last = [], None  # last: the text with no tool call after it yet
    for entry in entries[start + 1:]:
        message = entry.get("message") or {}
        if entry.get("type") != "assistant" or message.get("id") == last_id:
            continue
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                if last is not None and not over_pictures and sends_picture(part):
                    texts.pop(last)
                last = None
            if isinstance(part, dict) and part.get("type") == "text":
                text = LAUNCH_RE.sub("", part.get("text") or "").strip()
                if text and not question_count.old_form(text).startswith(ONE_LINERS):  # a named one-liner, the restart line most of all
                    last = len(texts)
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
        return "у першому заголовку немає часу: допиши «на HH:MM» з команди dev-kit-sessions now"
    if moment is None:
        return None
    hours, minutes = map(int, given.split(":"))
    late = (moment.hour * 60 + moment.minute - hours * 60 - minutes) % (24 * 60)
    if late > LATE_MINUTES:
        return f"час у першому заголовку не той: має бути «на {moment.strftime('%H:%M')}» з команди dev-kit-sessions now"
    return None


def topics(text):
    """The `# <Topic>` parts of a reply with several topics, [(name, body)]; [] when it has fewer than two headings, or
    '' as the name of a text before the first one. A heading in a code fence is none."""
    parts, fenced = [["", []]], False
    for line in text.splitlines():
        fenced ^= bool(re.match(r"\s*(?:```|~~~)", line))
        if not fenced and re.match(r"#\s+\S", line):
            parts.append([line.lstrip("# ").strip(), []])
        else:
            parts[-1][1].append(line)
    found = [(name, "\n".join(body).strip()) for name, body in parts]
    return found[0 if found[0][1] else 1:] if len(found) > 2 else []


def has_blocks(text):
    """Whether a block title stands in the text, code fences and quotes left out."""
    return any((unchanged_line.parse_title(row) or ("",))[0] in TITLES for row in question_count.visible_lines(text))


def topics_problem(parts, expected, moment):
    """The same as `form_problem` for a reply with several topics (project-lead, "Message templates", "Several topics"): free text is
    fine under a heading, a line `---` parts two topics, and the topic with the blocks keeps their form."""
    if not parts[0][0]:  # above the first heading: only the first lines the form allows
        rows = [row.strip() for row in question_count.old_form(parts[0][1]).splitlines() if row.strip()]
        if not all(row.startswith((*RESULT_LINES, *RULE_LINES, "(напиши \"+\"")) or unchanged_line.CONCLUSION_RE.match(row)
                   or unchanged_line.CONFIRM_RE.match(row) for row in rows):
            return "текст перед першим заголовком теми"
        parts = parts[1:]
    if not any(question_count.dots(body) or has_blocks(body) for _, body in parts):
        return "теми без жодного питання і без блоків"
    for number, (name, body) in enumerate(parts):
        rows = body.splitlines()
        if number < len(parts) - 1:
            if not rows or not re.match(r"-{3,}\s*$", rows[-1]):
                return f"немає рядка «---» після теми «{name}»"
            body = "\n".join(rows[:-1]).strip()
        if not body:
            return f"порожня тема «{name}»"
        if has_blocks(body):
            problem = form_problem(body, expected, moment)
            if problem:
                return problem
    return None


def without_rule_lines(paragraphs):
    """The paragraphs with the RULE_LINES that open them left out."""
    while paragraphs and paragraphs[0].startswith(RULE_LINES):
        rest = "\n".join(row for row in paragraphs[0].splitlines() if not row.startswith(RULE_LINES)).strip("\n")
        paragraphs = ([rest] if rest else []) + paragraphs[1:]
    return paragraphs


def form_problem(text, expected="", moment=None):
    """None when the text keeps the form, else a short reason in Ukrainian. `expected` is the forced line the
    transcript gives (unchanged_line.old_line; the same line in the look passes too), '' or an undated line when it dates
    none: then any forced line passes. `moment` is the message's own local time; the first block title must carry a time
    near it (any time when None). Dot lines with their questions, the grey lines beside other text and a lone `# <Topic>`
    heading are left out before the blocks are read; two or more headings: `topics_problem`."""
    configure()
    text = re.sub(rf"(?m)^{unchanged_line.ALARM}\n*", "", text)  # it stands above a quote too
    if unchanged_line.QUOTE_RE.match(text) and OWED_RE.match(  # first: its running line reads as a launch line too
            question_count.old_form(unchanged_line.QUOTE_RE.sub("", text)).strip()):
        return None
    text = LAUNCH_RE.sub("", text).strip()
    text = unchanged_line.QUOTE_RE.sub("", text).strip()
    look, text = text, question_count.old_form(text)
    if unchanged_line.is_old_forced(text):
        shown = unchanged_line.new_look(expected or "**Без змін:** з HH:MM").replace("\n", " / ")
        return f"рядок без змін у старій формі: має бути «{shown}» з команди dev-kit-sessions unchanged"
    if unchanged_line.is_forced(text):  # forced output with nothing changed: only this line, nothing after it
        if expected and not unchanged_line.is_forced(expected):  # the window is due again (unchanged_line.repeat)
            return "вікно питань уже далеко в чаті: покажи його знову повністю, як дає команда dev-kit-sessions unchanged"
        if expected and unchanged_line.given_time(expected) and not unchanged_line.same(text, expected):
            shown = unchanged_line.new_look(expected).replace("\n", " / ")
            return f"рядок без змін не той: має бути «{shown}» з команди dev-kit-sessions unchanged"
        return None
    if not text or text.startswith(ONE_LINERS) or PAUSE_END_RE.match(text):
        return None
    parts = topics(look)
    if parts:
        return topics_problem(parts, expected, moment)
    if look != text:  # the reply has dot or grey lines
        text = question_count.without_marks(look)
        if not text:
            if question_count.dots(look):
                return None
            text = question_count.old_form(look)  # only grey lines: each must be a line the form allows
    paragraphs = without_rule_lines([p.strip("\n") for p in re.split(r"\n\s*\n", text) if p.strip()])
    if paragraphs and paragraphs[0].startswith(RESULT_LINES):  # the result of the owner's own request opens the reply, above the blocks
        request = paragraphs[0].startswith("**Зроби:**")
        paragraphs = paragraphs[1:]
        while paragraphs and paragraphs[0].startswith("**Зроби:**"):  # under the result line, one per step
            request, paragraphs = True, paragraphs[1:]
        if request and paragraphs and unchanged_line.CONFIRM_RE.match(paragraphs[0]) and "\n" not in paragraphs[0]:
            paragraphs = paragraphs[1:]  # its «Чекаю на підтвердження "+"» line set apart
    if paragraphs and paragraphs[0].startswith("**Помилка:**"):  # an admitted mistake, its cause in the same or the next paragraph
        paragraphs = paragraphs[1:]
        if paragraphs and "\n" not in paragraphs[0] and (
                paragraphs[0].startswith("**Причина:**") or not paragraphs[0].startswith("**")):
            paragraphs = paragraphs[1:]
    if paragraphs and unchanged_line.CONCLUSION_RE.match(paragraphs[0]) and "\n" not in paragraphs[0]:
        paragraphs = paragraphs[1:]  # the one conclusion under a set of pictures
    paragraphs = without_rule_lines(paragraphs)  # under a mistake or a conclusion
    if not paragraphs:
        return None
    first = unchanged_line.parse_title(paragraphs[0].splitlines()[0])
    if not first or first[0] not in TITLES:
        return "текст перед блоками або замість них"
    blocks = []  # [title, [paragraphs]]
    for paragraph in paragraphs:
        lines = paragraph.splitlines()
        title = unchanged_line.parse_title(lines[0])
        if title and (title[0] in TITLES or title[0] in unchanged_line.BLOCK_TITLES):
            if title[2] or title[0] not in TITLES:
                return f"заголовок «{title[0]}» у старій формі: пиши «**{title[0]}:**», час - «на HH:MM» після нього"
            blocks.append([title[0], []])
            rest = "\n".join(lines[1:]).strip("\n")
            if rest:
                blocks[-1][1].append(rest)
        else:
            blocks[-1][1].append(paragraph)
    problem = time_problem(first[1], moment)
    if problem:
        return problem
    for title, body in blocks:
        for line in "\n".join(body).splitlines():
            if OLD_LINE_RE.search(line.strip()):
                return (f"рядок у старій формі в блоці «{title}»: пиши «**Працює:** «M: X» - що (~15 хв)», "
                        "«**Чекає на тебе:** «M: X» - що», «**Вирішено:** що - як», час без «лишилось»")
    if blocks[-1][1]:  # the count line ends the message, under a window item written with no number too
        lines = blocks[-1][1][-1].splitlines()
        if unchanged_line.COUNT_LINE_RE.match(lines[-1]):
            blocks[-1][1][-1:] = ["\n".join(lines[:-1])] if lines[:-1] else []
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


def known_link(entries, link):
    """Whether a session's address was shown to this session (a tool result, a message, a hook's context; never its own
    texts or a hook's send-back that repeats one) or belongs to a background job of this PC."""
    for entry in entries:
        kind = str((entry.get("attachment") or {}).get("type") or "")
        if entry.get("type") in ("user", "attachment") and not kind.startswith("hook_blocking"):
            row = json.dumps(entry, ensure_ascii=False)
            if link in row and "Stop hook feedback" not in row and "Session link hook:" not in row:
                return True
    base = os.environ.get("DEV_KIT_JOBS_DIR")
    key = re.compile(r"_" + re.escape(link.split("_", 1)[1]) + r"\b")
    for state in (Path(base) if base else Path.home() / ".claude" / "jobs").glob("*/state.json"):
        try:
            if key.search(state.read_text(encoding="utf-8-sig")):
                return True
        except (OSError, ValueError):
            continue
    return False


def link_problem(entries, start):
    """The reason to send back a turn whose texts name a session address that no output showed, or None."""
    text = "\n".join([*early_texts(entries, start), final_text(entries, start)])
    for link in dict.fromkeys(LINK_RE.findall(text)):
        if not known_link(entries, link):
            return LINK_REASON.format(link=link)
    return None


def check(call):
    """The Stop hook's output dict, or None to let the turn end."""
    if call.get("stop_hook_active"):
        return None
    path = call.get("transcript_path")
    if not path or unchanged_line.is_pause(call.get("last_assistant_message")):  # a send-back would cost a pass on a full chat
        return None
    entries = read_entries(path)
    title = session_title(entries)
    if title.startswith(session_titles.DESIGN_PREFIXES):
        reason = design_shots.problem(entries, call.get("last_assistant_message"))
        return {"decision": "block", "reason": reason} if reason else None
    if not title.startswith(session_titles.LEAD):
        return None
    start = turn_start(entries)
    if start is None:
        return None
    entries = with_last(entries, start, call.get("last_assistant_message"))
    made_up = link_problem(entries, start)
    if made_up:
        return {"decision": "block", "reason": made_up}
    if woken_by_owner(entries[start]) or owner_still_waits(entries, start):
        return None
    problem = None
    if early_texts(entries, start, over_pictures=False):
        problem = "текст перед викликом інструмента або між викликами: на такому кроці пиши лише кінцеве повідомлення"
    if problem is None:
        problem = form_problem(final_text(entries, start), unchanged_line.old_line(entries, start + 1),
                               final_moment(entries, start))
        if problem and unchanged_line.same(LAUNCH_RE.sub("", final_text(entries, start)).strip(),
                                           forced_after_own_line(entries, start)):
            problem = None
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
