"""The Lead's forced-output line and the time in it: «**Без змін:** з HH:MM» with no question open, «**Чекаю на
тебе (6!):** приймаєш мої 2 поради? Ще 4 питання в черзі. (з HH:MM)» while the question window the Lead showed last waits on the owner (the one
template of service lines, docs/features/one-look-for-service-lines.md; the old forms «Без змін з HH:MM...» and
«Чекаю на твою відповідь на N питання (з HH:MM).» still read as forced lines in old transcripts).

A reply the host forces with nothing new names the time of the Lead's last real message: the owner's local time of
the last assistant text in the transcript that is not itself a forced line (launch lines left out). The Lead gets the
line from `dev-kit-sessions unchanged`, never by guessing; the Stop hook `hooks/lead-reply-form.py` checks the time
with the same function (docs/features/session-mailbox.md, «What the owner sees»). No real message in the transcript
(a fresh context after a move): the line with no time, «**Без змін:**».

The first bold title of a Lead message carries the message's time, «**Статуси сесій:** на 14:05» (the old
«**Статуси сесій** (14:05)» still reads), taken from
`dev-kit-sessions now`. When the last real message has such a time, that time is the one the forced line names, so
the owner finds the message by it (docs/features/lead-messages-to-the-owner.md); else the message's own timestamp.

The waiting form: the last real Lead message that shows a question window, whatever text opens it, or is in the block form
(its first line a block title, or the «**Готово:**», «**Не вийшло:**», «**Відповідь:**», «**Відкрий:**» or
«**Зроби:**» line that opens a message before its blocks) decides. When it ends with a question window (a «Питання:», «Раджу погодитись:» or old «Відкриті питання» block with open items), the line is that
window's count line (agent-kit's rules, "The count line"; its number is the whole queue) with that message's
time. A window with no count line, of a Lead that still runs on older rules, gets the old line, «**Чекаю на тебе:** відповідь
на N питання (з HH:MM)», N being its items, with «Приймаєш мої поради до обох?» under it for two. Owner, 2026-12-13 (docs/features/lead-messages-to-the-owner.md).

The repeat: when REPEAT_AFTER or more messages (the owner's and the Lead's together, forced lines included) stand
after the message that showed the waiting window, the owner would have to scroll for it, so the forced output is the
window again in full: `line` gives that message's «Питання:» block with its title time set to now. Sent, it is
itself the window's message, so the count starts over. Owner, 2026-12-13 (docs/features/lead-messages-to-the-owner.md).

The look: a window may also be dot lines («● **Виріши:** ...», agent-kit's `scripts/question_count.py`). Its line
names its first question and the number of the others (with no question shown: its own «● **Чекаю на тебе (N):**» line); its repeat is those dot lines, a blank line between them, with no title
time. `line` gives every line in the look (grey «Без змін: з HH:MM», the count line with its dot), `old_line` the same
in the older form, which `same` also takes, since a Lead on older rules writes it.
"""
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_kit_path  # noqa: E402


class _OldFormOnly:
    """Stands for agent-kit's reader where agent-kit is missing: `sessions.py` must still run, so only the older form is
    read and written."""
    old_form = without_marks = dot = staticmethod(lambda text: text)
    grey = staticmethod(lambda text: re.sub(r"^([^:]+:)", r"**\1**", text))
    is_grey = staticmethod(lambda line: False)
    dots = staticmethod(lambda text: [])
    RUNS = r"(?!x)x"


question_count = agent_kit_path.load(Path("scripts") / "question_count.py", "question_count") or _OldFormOnly

QUESTION = "Приймаєш мої поради до обох?"  # under the waiting line when the window shown last has two items; one item: the line alone
_CLOSING = r"(?:\n" + re.escape(QUESTION) + r")?"
# The forced lines in the one template of service lines (docs/features/one-look-for-service-lines.md):
# «**Без змін:** з 14:05», «**Без змін:**», «**Чекаю на тебе:** відповідь на 2 питання (з 14:05)».
NEW_FORCED_RE = re.compile(r"^(?:\*\*Без змін:\*\*(?: з (\d{2}:\d{2}))?"
                           r"|\*\*Чекаю на тебе:\*\* відповідь на \d+ питання(?: \(з (\d{2}:\d{2})\))?" + _CLOSING
                           + r"|\*\*Чекаю на тебе \(\d+!?\):\*\* [^\n]*?(?: \(з (\d{2}:\d{2})\))?)$")
COUNT_LINE_RE = re.compile(r"^\*\*(?:Чекаю на тебе|Працюю далі, коли зможеш) \(\d+!?\):\*\* ")  # the last line of a window message (agent-kit, "The count line")
WORKS_LABEL = "**Працюю далі, коли зможеш ("  # the count line of a session whose own work runs
TIME_END_RE = re.compile(r" \(з \d{2}:\d{2}\)$")
# The old forms («Без змін з HH:MM...», the one-dot «Без змін з HH:MM.», «Чекаю на твою відповідь на N питання (з
# HH:MM).») stay forced, so the time search skips them in old transcripts; the Stop hook refuses them in a new reply.
OLD_FORCED_RE = re.compile(r"^(?:Без змін(?: з (\d{2}:\d{2}))?(?:\.\.\.|\." + _CLOSING + r")"
                           r"|Чекаю на твою відповідь на \d+ питання(?: \(з (\d{2}:\d{2})\))?\." + _CLOSING + r")$")
# A block title: «**Статуси сесій:** на 14:05», «**Стан проєкту:**»; the old «**Статуси сесій** (14:05)» still reads.
TITLE_LINE_RE = re.compile(r"^\*\*(?P<name>[^*]+?)(?P<colon>:)?\*\*"
                           r"(?:\s+(?:на (?P<new>\d{2}:\d{2})|\((?P<old>\d{2}:\d{2})\)))?\s*$")
BLOCK_TITLES = ("Статуси сесій", "Стан проєкту", "Питання", "Відкриті питання", "Раджу погодитись")
# The allowed first lines of a Lead message before its blocks (project-lead «Message templates»): such a message is in the
# block form too, so a later «**Готово:** ...» with no window ends the wait on an earlier window (docs/features/lead-messages-to-the-owner.md).
# «**Відкрий:** ...» too: the Lead writes it alone only when no question is open, else the window follows it (discuss.md).
LEAD_LINE_RE = re.compile(r"^\*\*(?:Готово|Не вийшло|Відповідь|Зроби|Відкрий|Open):\*\*")
OPEN_RE = re.compile(r"^\*\*(?:Відкрий|Open):\*\* ")  # the line that sends the owner to a talk
# The one conclusion under a set of pictures (agent-kit's rules, "Answering"), above the blocks of a Lead message.
CONCLUSION_RE = re.compile(r"^\*\*(?:Висновок|Conclusion):\*\* \S")
CONFIRM_RE = re.compile(r"^(?:Чекаю на підтвердження\b|\*\*Чекаю на тебе \(\d+!?\):\*\* (?:[^\n]*? - )?підтвердження\b)")  # the line under «**Зроби:** ...»
WINDOW_TITLES = ("Питання", "Відкриті питання", "Раджу погодитись")
ITEM_RE = re.compile(r"^\d+\.\s")  # a numbered window item
# An item's advice line: «(бо ...)», «(раджу так, бо ...)», or the old «Рекомендую: ...».
ADVICE_RE = re.compile(r"^\s*(\((бо|раджу так, бо|because|I advise yes, because)(?!\w)"
                       r"|Рекомендую:|немає рекомендації:|Recommend:|no recommendation:)")
# A launch line: «**Помічник:** coder · opus - ...», «**Запущено:** «M: X» · opus - ...», its short form beside a long reply
# («**Помічник:** готує гру (~7 хв)», at most 80 characters), or the old «помічник: ... · модель: ...». The grey line of
# running work has no label, so a launch and a status read the same (agent-kit's `question_count.RUNS`).
ALARM = r"🚨 РЕЗЕТ ЗГОРИТЬ .*"  # the alarm line above a lead's reply (benefit_alarm.py), left out like a launch line
LAUNCH_RE = re.compile(r"^\s*(?:\*\*(?:Помічник|Запущено|Helper|Launched):\*\* (?:.+ · .*|.{1,80})"
                       r"|\$\\color\{\w+\}\{(?:\\small)?\\textsf\{(?:(?:Помічник|Запущено|Helper|Launched): .*|(?!(?:Працює|Working):)"
                       + question_count.RUNS + r")\}\}\$"  # the grey one
                       r"|" + ALARM +
                       r"|(помічник|сесія|helper|session): .+ · (модель|model): .*)$\n?", re.MULTILINE)

# The owner's message a reply opens with as a quote, after a custom compact (hooks/autostart-gate.py, LOAD_HEAD).
QUOTE_RE = re.compile(r"\A\s*(?:>[^\n]*(?:\n\s*|\Z))+")


def parse_title(line):
    """(name without the colon, HH:MM or '', whether the line is in the old form) of a bold title line, else None.
    Old: no colon inside the bold, or the time in brackets."""
    match = TITLE_LINE_RE.match(line.strip())
    if not match:
        return None
    name = match.group("name").strip()
    old = not match.group("colon") or bool(match.group("old"))
    return name, match.group("new") or match.group("old") or "", old


def block_title(line):
    """The name of a Lead block title (BLOCK_TITLES) in the line, or None."""
    title = parse_title(line)
    return title[0] if title and title[0] in BLOCK_TITLES else None


def _forced(text):
    text = question_count.old_form(text)
    return NEW_FORCED_RE.match(text) or OLD_FORCED_RE.match(text)


def is_old_forced(text):
    """Whether the text (launch lines left out) is a forced line in the old form."""
    text = LAUNCH_RE.sub("", text).strip()
    return bool(OLD_FORCED_RE.match(text)) and not NEW_FORCED_RE.match(text)


WHAT_CHARS = 80  # a question in a count line made from dot lines is cut to this
REPEAT_AFTER = 4  # messages after the window's message from which the window is shown again in full


def is_forced(text):
    """Whether the text (launch lines left out) is a forced-output line, with or without a time."""
    return bool(_forced(LAUNCH_RE.sub("", text).strip()))


def given_time(text):
    """The HH:MM of a forced line, '' when it has none, None when the text is not a forced line."""
    match = _forced(LAUNCH_RE.sub("", text).strip())
    return None if match is None else next((found for found in match.groups() if found), "")


def window_size(text):
    """The number of open items in the question window of a block message, 0 when it has none. A window of dot lines: the
    questions it shows, requests to act left out, else the number of its count line."""
    dots = question_count.dots(text)
    if dots:
        return sum(item.size for item in dots if not item.act) or next(
            (item.count for item in reversed(dots) if item.count is not None), 0)
    titles = []  # [title, [lines]]
    for raw in LAUNCH_RE.sub("", text).strip().splitlines():
        title = block_title(raw)
        if title:
            titles.append([title, []])
        elif titles:
            titles[-1][1].append(raw)
    for title, lines in reversed(titles):
        if title in WINDOW_TITLES:
            numbered = sum(1 for line in lines if ITEM_RE.match(line.strip()))
            return numbered or (1 if any(ADVICE_RE.match(line) for line in lines) else 0)
    return 0


def title_time(text):
    """The HH:MM in the first title of a Lead message (launch lines left out), or None."""
    for raw in LAUNCH_RE.sub("", text).strip().splitlines():  # «**Готово:** ...» or other text may stand above it
        if block_title(raw):
            return parse_title(raw)[1] or None
    return None


def now():
    """The owner's local time now, HH:MM: the time a Lead writes in its message's first title."""
    return datetime.now().astimezone().strftime("%H:%M")


def _text(entry):
    message = entry.get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text") or "" for part in content or []
                     if isinstance(part, dict) and part.get("type") == "text")


def _is_block(text):
    if window_size(text):  # an open question waits, whatever line opens the message
        return True
    # A grey line is service text: alone it answers no question.
    lines = question_count.old_form("\n".join(raw for raw in text.splitlines() if not question_count.is_grey(raw))).strip().splitlines()
    if lines and CONCLUSION_RE.match(lines[0].strip()):  # above the blocks; alone it answers no question
        lines = [raw for raw in lines[1:] if raw.strip()]
    if lines and lines[0].strip().startswith("**Зроби:**"):  # a request to act alone answers no question: the wait goes on
        return False
    # A block under another opener («**Помилка:** ...») is enough; that opener alone, sent to add a missing line, ends no wait.
    return bool(lines) and bool(any(block_title(raw) for raw in lines) or LEAD_LINE_RE.match(lines[0].strip()))


def _last_real(entries, end=None, blocks_only=False, with_index=False):
    """(text, local time or None) of the last real Lead text among entries[:end] (only a block message when
    blocks_only), or (None, None); with_index, (text, time, index in entries) or (None, None, None)."""
    found = _find_real(entries, end, blocks_only)
    return found if with_index else found[:2]


def _find_real(entries, end, blocks_only):
    stop = len(entries) if end is None else end
    for index in range(stop - 1, -1, -1):
        entry = entries[index]
        if entry.get("type") != "assistant" or entry.get("isSidechain"):
            continue
        text = QUOTE_RE.sub("", LAUNCH_RE.sub("", _text(entry))).strip()
        if not text or is_forced(text) or (blocks_only and not _is_block(text)):
            continue
        stamp = str(entry.get("timestamp") or "")
        try:
            return text, datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(), index
        except ValueError:
            return text, None, index
    return None, None, None


def _is_owner(entry):
    origin = entry.get("origin") or {}
    return entry.get("type") == "user" and (origin.get("kind") == "human" or entry.get("turnOrigin") == "human")


def messages_after(entries, index, end=None):
    """The chat messages after entries[index] up to end: the owner's own and the Lead's texts (one per message id)."""
    seen, count = set(), 0
    for entry in entries[index + 1:end]:
        if entry.get("isSidechain"):
            continue
        if _is_owner(entry):
            count += 1
        elif entry.get("type") == "assistant" and LAUNCH_RE.sub("", _text(entry)).strip():
            key = (entry.get("message") or {}).get("id") or id(entry)
            if key not in seen:
                seen.add(key)
                count += 1
    return count


def window_block(text):
    """The «Питання:» or «Відкриті питання» block of a message, from its title to the end, or its dot lines; '' with none."""
    dots = question_count.dots(text)
    if dots:
        rows = [raw.strip() for raw in question_count.visible_lines(text)]
        found = []
        for item in dots:
            at = rows.index(item.lines[0])
            asker = rows[at - 1] + "\n\n" if at and question_count.ASKER_RE.match(rows[at - 1]) else ""
            found.append(asker + "\n".join(item.lines).replace("**\n", "**\n\n", 1))
        return "\n\n".join(found)
    lines = LAUNCH_RE.sub("", text).strip().splitlines()
    starts = [i for i, raw in enumerate(lines) if block_title(raw) in WINDOW_TITLES]
    return "\n".join(lines[starts[-1]:]).strip() if starts else ""


def repeat(entries, end=None, hhmm=None):
    """The window to show again in full (its title time set to hhmm, default now), or '' when it is not due."""
    text, _, index = _last_real(entries, end, blocks_only=True, with_index=True)
    if text is None or not window_size(text) or messages_after(entries, index, end) < REPEAT_AFTER:
        return ""
    block = window_block(text)
    first, _, rest = block.partition("\n")
    if not block_title(first):  # dot lines have no title to carry the time
        return block
    return f"**{block_title(first)}:** на {hhmm or now()}" + ("\n" + rest if rest else "")


def last_change(entries, end=None):
    """The local time of the last real Lead text among entries[:end], or None."""
    return _last_real(entries, end)[1]


def _time_of(text, moment):
    return title_time(text) or (moment.strftime("%H:%M") if moment else "")


def expected_time(entries, end=None):
    """HH:MM of the last real Lead text: the time in its first title, else its timestamp; '' when there is none."""
    text, moment = _last_real(entries, end)
    return "" if text is None else _time_of(text, moment)


def waiting(entries, end=None):
    """(N, HH:MM) of the question window the Lead showed last, or (0, '') when no question waits on the owner."""
    text, moment = _last_real(entries, end, blocks_only=True)
    count = window_size(text) if text is not None else 0
    return (count, _time_of(text, moment)) if count else (0, "")


def waiting_label(line):
    """A count line as a session that stands writes it: the label «Працюю далі, коли зможеш» becomes «Чекаю на тебе»."""
    return line.replace(WORKS_LABEL, "**Чекаю на тебе (", 1)


def count_line(entries, end=None):
    """The count line of the window shown last, without its time: the window message's own, or the one the Lead sent
    alone after it; '' when the window has none (a Lead on older rules). Dot lines with no count line give one."""
    text, _, index = _last_real(entries, end, blocks_only=True, with_index=True)
    if text is None:
        return ""
    found = made_count_line(text)  # its own line may say only «ще 4 питання в черзі», which names nothing alone
    for part in ([] if found else [text]) + [LAUNCH_RE.sub("", _text(entry)).strip() for entry in entries[index + 1:end]
                          if entry.get("type") == "assistant" and not entry.get("isSidechain")]:
        dotted = [item.lines[0] for item in question_count.dots(part) if item.count is not None]
        last = question_count.old_form(dotted[-1] if dotted else part.splitlines()[-1].strip() if part else "")
        if COUNT_LINE_RE.match(last):
            found = waiting_label(TIME_END_RE.sub("", last))
    return found


def made_count_line(text):
    """The count line of a reply whose dot lines show its questions, in the older form: the first question and how many
    others there are; '' with no dot line. The question goes by its topic when it has one."""
    if not question_count.dots(text):
        return ""
    line, asked = question_count.count_line(text), question_count.shown(text)[0]
    if not line.n or not asked:
        return ""
    first = next((item for item in question_count.dots(text) if item.texts), None)
    what = first and question_count.topic(first) or re.sub(r"\s*\([^()]*\)$", "", asked[0].replace("**", ""))
    what = what if len(what) <= WHAT_CHARS else what[:WHAT_CHARS].rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."
    return f"**Чекаю на тебе ({line.n}{'!' if line.urgent else ''}):** {what}" + (f" і ще {line.n - 1}" if line.n > 1 else "")


def new_look(text):
    """A forced line of the older form in the look; any other text as it is."""
    if "\n" not in text and COUNT_LINE_RE.match(text):
        return question_count.dot(text)
    old = re.match(r"^\*\*Чекаю на тебе:\*\* (відповідь на (\d+) питання(?: \(з \d{2}:\d{2}\))?)" + _CLOSING + "$", text)
    if old:
        return question_count.dot(f"**Чекаю на тебе ({old.group(2)}):** {old.group(1)}")
    return question_count.grey(text.replace("**", "")) if re.match(r"^\*\*Без змін:\*\*[^\n]*$", text) else text


def same(text, expected):
    """Whether the text is the forced line `old_line` gives, in the look or in the older form."""
    text = question_count.old_form(text)
    return text == question_count.old_form(expected) or text == question_count.old_form(new_look(expected))


def is_pause(text):
    """Whether the text ends with the pause line or the notice of a custom compact (compact_pause.PAUSE_LINE, compact_talk.SOON)."""
    lines = text.strip().splitlines() if isinstance(text, str) else []
    return bool(lines) and question_count.old_form(lines[-1]).strip().startswith(
        ("**Пауза:** ", "**Кастомний компакт:** ", "**Custom compact:** "))


def line(entries, end=None):
    """The forced line in the look, as `dev-kit-sessions unchanged` prints it."""
    return new_look(old_line(entries, end))


def old_line(entries, end=None):
    """The forced line in the older form: «**Чекаю на тебе:** відповідь на N питання (з
    HH:MM)» while a window waits (its count line with the window's time, «**Чекаю на тебе (6!):** ... (з HH:MM)»; for
    a window with no count line the old form with its closing question), else «**Без змін:** з HH:MM», or
    «**Без змін:**» with no real message to date it; the window itself in full when it is due again (`repeat`). In a paused session
    (its last real text ends with the pause line) it is that text again, so the pause line stays the last one."""
    last = _last_real(entries, end)[0]
    if is_pause(last):
        return last
    again = repeat(entries, end)
    if again:
        return again
    count, hhmm = waiting(entries, end)
    if count:
        own = count_line(entries, end)
        if own:
            return own + (f" (з {hhmm})" if hhmm else "")
        text = f"**Чекаю на тебе:** відповідь на {count} питання" + (f" (з {hhmm})" if hhmm else "")
        return text + ("\n" + QUESTION if count >= 2 else "")
    hhmm = expected_time(entries, end)
    return f"**Без змін:** з {hhmm}" if hhmm else "**Без змін:**"
