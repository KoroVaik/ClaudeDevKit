"""The Lead's forced-output line and the time in it: «Без змін з HH:MM...» with no question open, «Чекаю на твою
відповідь на N питання (з HH:MM).» while the question window the Lead showed last waits on the owner.

A reply the host forces with nothing new names the time of the Lead's last real message: the owner's local time of
the last assistant text in the transcript that is not itself a forced line (launch lines left out). The Lead gets the
line from `dev-kit-sessions unchanged`, never by guessing; the Stop hook `hooks/lead-reply-form.py` checks the time
with the same function (docs/features/session-mailbox.md, «What the owner sees»). No real message in the transcript
(a fresh context after a move): the old line with no time, «Без змін...».

The first bold title of a Lead message carries the message's time, «**Статуси сесій** (14:05)», taken from
`dev-kit-sessions now`. When the last real message has such a time, that time is the one the forced line names, so
the owner finds the message by it (docs/features/lead-messages-to-the-owner.md); else the message's own timestamp.

The waiting form: the last real Lead message in the block form (its first line a block title, or the «**Готово:**»,
«**Не вийшло:**» or «**Відповідь:**» line that opens a message before its blocks) decides. When it ends
with a question window (a «Питання:» or «Відкриті питання» block with open items), N is the number of items in that
window (the numbered ones, or 1 for a single unnumbered item), never the queue size, and the time is that message's
time; with two items the closing question «Приймаєш мої поради до обох?» stays under the line, so a bare «так» still
answers the window. Owner, 2026-12-13 (docs/features/lead-messages-to-the-owner.md).

The repeat: when REPEAT_AFTER or more messages (the owner's and the Lead's together, forced lines included) stand
after the message that showed the waiting window, the owner would have to scroll for it, so the forced output is the
window again in full: `line` gives that message's «Питання:» block with its title time set to now. Sent, it is
itself the window's message, so the count starts over. Owner, 2026-12-13 (docs/features/lead-messages-to-the-owner.md).
"""
import re
from datetime import datetime

QUESTION = "Приймаєш мої поради до обох?"  # under the waiting line when the window shown last has two items; one item: the line alone
_CLOSING = r"(?:\n" + re.escape(QUESTION) + r")?"
# The old one-dot «Без змін з HH:MM.» (a question open, before 2026-12-13) still counts as forced, so the time search skips it.
FORCED_RE = re.compile(r"^(?:Без змін(?: з (\d{2}:\d{2}))?(?:\.\.\.|\." + _CLOSING + r")"
                       r"|Чекаю на твою відповідь на \d+ питання(?: \(з (\d{2}:\d{2})\))?\." + _CLOSING + r")$")
TITLE_TIME_RE = re.compile(r"^\*\*(?:Статуси сесій|Стан проєкту|Питання:|Відкриті питання)\*\* \((\d{2}:\d{2})\)\s*$")
BLOCK_TITLE_RE = re.compile(r"^\*\*(Статуси сесій|Стан проєкту|Питання:|Відкриті питання)\*\*(?: \(\d{2}:\d{2}\))?\s*$")
# The allowed first lines of a Lead message before its blocks (project-lead «Message templates»): such a message is in the
# block form too, so a later «**Готово:** ...» with no window ends the wait on an earlier window (plans/unchanged-after-done.md).
LEAD_LINE_RE = re.compile(r"^\*\*(?:Готово|Не вийшло|Відповідь):\*\*")
WINDOW_TITLES = ("Питання:", "Відкриті питання")
ITEM_RE = re.compile(r"^\d+\.\s")  # a numbered window item
ADVICE_RE = re.compile(r"^\s*(Рекомендую:|немає рекомендації:|Recommend:|no recommendation:)")  # an item's advice line
LAUNCH_RE = re.compile(r"^\s*(помічник|сесія|helper|session): .+ · (модель|model): .*$\n?", re.MULTILINE)  # a launch line


REPEAT_AFTER = 4  # messages after the window's message from which the window is shown again in full


def is_forced(text):
    """Whether the text (launch lines left out) is a forced-output line, with or without a time."""
    return bool(FORCED_RE.match(LAUNCH_RE.sub("", text).strip()))


def given_time(text):
    """The HH:MM of a forced line, '' when it has none, None when the text is not a forced line."""
    match = FORCED_RE.match(LAUNCH_RE.sub("", text).strip())
    return None if match is None else (match.group(1) or match.group(2) or "")


def window_size(text):
    """The number of open items in the question window of a block message, 0 when it has none."""
    titles = []  # [title, [lines]]
    for raw in LAUNCH_RE.sub("", text).strip().splitlines():
        title = BLOCK_TITLE_RE.match(raw.strip())
        if title:
            titles.append([title.group(1), []])
        elif titles:
            titles[-1][1].append(raw)
    for title, lines in reversed(titles):
        if title in WINDOW_TITLES:
            numbered = sum(1 for line in lines if ITEM_RE.match(line.strip()))
            return numbered or (1 if any(ADVICE_RE.match(line) for line in lines) else 0)
    return 0


def title_time(text):
    """The HH:MM in the first title of a Lead message (launch lines left out), or None."""
    lines = [raw for raw in LAUNCH_RE.sub("", text).strip().splitlines() if raw.strip()]
    if lines and LEAD_LINE_RE.match(lines[0].strip()):  # «**Готово:** ...» opens the message; the first title follows
        lines = lines[1:]
    match = TITLE_TIME_RE.match(lines[0].strip()) if lines else None
    return match.group(1) if match else None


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
    lines = text.splitlines()
    return bool(lines) and bool(BLOCK_TITLE_RE.match(lines[0].strip()) or LEAD_LINE_RE.match(lines[0].strip()))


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
        text = LAUNCH_RE.sub("", _text(entry)).strip()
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
    """The «Питання:» or «Відкриті питання» block of a message, from its title to the end, or ''."""
    lines = LAUNCH_RE.sub("", text).strip().splitlines()
    starts = [i for i, raw in enumerate(lines) if (m := BLOCK_TITLE_RE.match(raw.strip())) and m.group(1) in WINDOW_TITLES]
    return "\n".join(lines[starts[-1]:]).strip() if starts else ""


def repeat(entries, end=None, hhmm=None):
    """The window to show again in full (its title time set to hhmm, default now), or '' when it is not due."""
    text, _, index = _last_real(entries, end, blocks_only=True, with_index=True)
    if text is None or not window_size(text) or messages_after(entries, index, end) < REPEAT_AFTER:
        return ""
    block = window_block(text)
    first, _, rest = block.partition("\n")
    title = BLOCK_TITLE_RE.match(first.strip()).group(1)
    return f"**{title}** ({hhmm or now()})" + ("\n" + rest if rest else "")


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


def line(entries, end=None):
    """The forced line, as `dev-kit-sessions unchanged` prints it: «Чекаю на твою відповідь на N питання (з HH:MM).»
    (with the closing question under it when N is 2) while a window waits, else «Без змін з HH:MM...», or «Без змін...»
    with no real message to date it; the window itself in full when it is due again (`repeat`)."""
    again = repeat(entries, end)
    if again:
        return again
    count, hhmm = waiting(entries, end)
    if count:
        text = f"Чекаю на твою відповідь на {count} питання" + (f" (з {hhmm})." if hhmm else ".")
        return text + ("\n" + QUESTION if count >= 2 else "")
    hhmm = expected_time(entries, end)
    return f"Без змін з {hhmm}..." if hhmm else "Без змін..."
