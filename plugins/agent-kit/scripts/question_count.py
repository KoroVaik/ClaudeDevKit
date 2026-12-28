"""What a reply asks the user: the questions it shows, and its count line, «**Чекаю на тебе (3!):** <що чекає> - приймаєш мої 3
поради?», or «**Працюю далі, коли зможеш (3):** ...» while the session's own work runs (agent-kit's rules, "The count line").

The one reader of both for the Stop hook `hooks/question-line.py`, the word caps hook, and dev-kit's session titles and
pushes (`title_count.py`, `self_push.py`, which load this file by its path). It knows the Ukrainian and the English
labels, and the old forms with no count line, which sessions that run on older rules still write. Nothing runs on
import.

    count_line(text) -> Line | None     the count line when it is the reply's last line (a pause line may stand under it)
    shown(text) -> ([question], more)   the questions the reply shows; `more` is N of the old line «і ще N питань»
    asks(text) -> int                   how many questions the reply shows, at least 1 when it ends with a question
    is_service(text) -> bool            the reply is only service lines, which change no count
"""
import re
from collections import namedtuple

# n: the questions that wait; urgent: `!` after the number; advice: how many of them a bare yes or no answers; works: the
# line says that the session works on.
Line = namedtuple("Line", "n urgent advice works", defaults=(False,))

_ASK = r"(?:Питання|Відкриті питання|Questions?|Open questions)"
_TIME = r"(?:на \d{2}:\d{2}|\([^()]*\))"
TITLE_RES = (
    re.compile(rf"^\*\*{_ASK}(?: \d+/\d+)?:\*\*\s*(?:{_TIME}\s*$)?(?P<rest>.*)$"),  # the question may follow in the line
    re.compile(rf"^\*\*{_ASK}(?: \d+/\d+)?\*\*\s*{_TIME}?:?$"),
    re.compile(r"^\*\*(?:Питання|Questions?): [^*]+\*\*$"),  # the topic form
    re.compile(rf"^\*\*(?:Раджу погодитись|Recommend agreeing)(?::\*\*|\*\*:?)\s*{_TIME}?:?$"),
)
ITEM_RE = re.compile(r"^ {0,2}(?:\*\*)?\d+[.)]\s+(.*)$")  # deeper ones are options inside an item
# A bold title alone in its line; the labels of a rule proposal stand inside its question block.
OTHER_TITLE_RE = re.compile(rf"^\*\*(?!Чому\b|Як буде\b|Why\b|How it will be\b)[^*?]+(?::\*\*|\*\*:)\s*{_TIME}?$")
QUESTION_END_RE = re.compile(r"\?[\s*_»\"']*(?:\([^()]*\)[\s*_.]*)?$")  # «?», or «?» and an example in brackets
# A question with its advice (the old form) or the marks of an answer («+ або -») behind it in the same line.
ASKED_RE = re.compile(r"\?\s*(?:(?:Рекомендую|Recommend):.*|.*\+ (?:або|or) -[\s.*_]*)$")
MARKER_RE = re.compile(r"^`[^`]+`$")  # a lone code word under a reply, such as the one a scheduled run ends with
PAUSE_RE = re.compile(r"^\*\*(?:Пауза|Pause):\*\* ")  # the last line of a paused session, under the count line
MORE_RE = re.compile(r"^\**(?:і ще|and) (\d+) (?:питан|more)")  # the old line of a lead's queue under its window
REQUEST_RE = re.compile(r"^\*\*(?:Зроби|Do):\*\*\s*(.+)$")
ACT_RE = re.compile(r"^\*\*(?:Чекаю на тебе|Зроби|Тест пушу|Waiting on you|Do):\*\*\s*(.+)$")
NOTHING_RE = re.compile(r"^(?:нічого|немає|нема|nothing|none)\b[^?]*$", re.I)
ADVICE_RE = re.compile(r"^\s*(?:\((?:бо|раджу так, бо|because|I advise yes, because)(?!\w)"
                       r"|Рекомендую:|немає рекомендації:|Recommend:|no recommendation:)")

WORKS_LABELS = "Працюю далі, коли зможеш|Still working, when you can"
COUNT_RE = re.compile(rf"^\*\*(?:Чекаю на тебе|Waiting on you|({WORKS_LABELS})) \((\d+)(!?)\):\*\*\s*(.*)$")
_LINE_ADVICE_RE = re.compile(r"(?:прийма\w+ (?:мою|мої)|accept my) (?:(\d+) )?(?:порад|pieces? of advice|advice)", re.I)
_LINE_WHOLE_RE = re.compile(r"так чи ні|yes or no|підтвердження|confirmation", re.I)

# Lines that say nothing about the questions: a launch, a status, the news of a helper or a session, no change, a push, a merge
# note, a restart, where to go on, a pause. A reply of only such lines leaves the count as it is.
SERVICE_RE = re.compile(
    r"^\*\*(?:Помічник|Запущено|Працює|Без змін|Пуш|Злито|Перезапуск|Відкрий|Пауза"
    r"|Helper|Launched|Working|No change|Push|Merged|Restart|Open|Pause):\*\*"
    r"|^\*\*(?:Готово|Проблема|Done|Problem):\*\* (?:[a-z][a-z0-9:-]*(?: \([^()]*\))?|Lead|\[?«[^»]+»(?:\]\([^()]*\))?) - "
    r"|^(?:помічник|сесія|helper|session): .+ · (?:модель|model): "
    r"|^Без змін(?: з \d{2}:\d{2})?\.")

# The old line of a lead for «nothing changed, the window above still waits», with its closing question under it.
OLD_WAIT_RE = re.compile(r"^\*\*Чекаю на тебе:\*\* відповідь на \d+ питання|^Чекаю на твою відповідь на \d+ питання")


def visible_lines(message):
    """The lines of a message without Markdown quotes and code fences: those hold samples, not questions."""
    lines, fence = [], ""
    for raw in str(message or "").splitlines():
        text = raw.strip()
        if fence:
            if text.startswith(fence):
                fence = ""
        elif text[:3] in ("```", "~~~"):
            fence = text[:3]
        elif text and not text.startswith(">"):
            lines.append(raw.rstrip())
    return lines


def parse_line(line):
    """The Line of a count line, or None for another line."""
    match = COUNT_RE.match(line.strip())
    if not match:
        return None
    count, text = int(match.group(2)), match.group(4)
    advice = _LINE_ADVICE_RE.search(text)
    if advice:
        answered = int(advice.group(1) or 1)
    else:
        answered = count if _LINE_WHOLE_RE.search(text) else 0
    return Line(count, bool(match.group(3)) and count > 0, min(answered, count), bool(match.group(1)))


def count_line(message):
    lines = [line for line in visible_lines(message) if not MARKER_RE.match(line.strip())]
    if lines and PAUSE_RE.match(lines[-1].strip()):
        lines.pop()
    return parse_line(lines[-1]) if lines else None


def is_paused(message):
    """Whether the reply ends with the pause line of a session that waits for its custom compact."""
    lines = visible_lines(message)
    return bool(lines) and bool(PAUSE_RE.match(lines[-1].strip()))


def is_service(message):
    lines = visible_lines(message)
    if lines and OLD_WAIT_RE.match(lines[0].strip()):
        return True
    return bool(lines) and all(SERVICE_RE.match(line.strip()) for line in lines)


def _block_start(line):
    """None when the line opens no question block, else the question text that stands in the same line ('' for none)."""
    for pattern in TITLE_RES:
        match = pattern.match(line.strip())
        if match:
            return (match.groupdict().get("rest") or "").strip()
    return None


def shown(message):
    """([one text per question], more). The questions are the numbered items of the question blocks, 1 for a block with
    text and no number, or for one question with numbered options under it; a request to act («Зроби: ...») is one
    more. With neither, the last line that says what is waited for, in the old form («Чекаю на тебе: ...»)."""
    lines = visible_lines(message)
    blocks, more = [], 0  # a block: [items, first other text, the question before the items]
    current = None
    for line in lines:
        rest = _block_start(line)
        if rest is not None:
            current = [[], rest, rest if QUESTION_END_RE.search(rest) else ""]
            blocks.append(current)
            continue
        if COUNT_RE.match(line.strip()) or ACT_RE.match(line.strip()):
            current = None
        # «Статуси сесій», «Що далі» and so on end the block; before its first text such a title is the block's own.
        elif current and (current[0] or current[1]) and OTHER_TITLE_RE.match(line.strip()):
            current = None
        if current is None:
            continue
        queue, item = MORE_RE.match(line.strip()), ITEM_RE.match(line)
        if queue:
            more = int(queue.group(1))
        elif item:
            current[0].append(item.group(1))
        elif re.search(r"\w", line):
            current[1] = current[1] or line.strip()
            if not current[0] and QUESTION_END_RE.search(line.strip()):
                current[2] = line.strip()
    found = []
    for items, text, question in blocks:
        if question and items and not any("?" in item for item in items):  # the numbers are its options
            items = [question]
        found += items or ([text] if text and not NOTHING_RE.match(text) else [])
    pattern = REQUEST_RE if found else ACT_RE
    acts = [match.group(1) for match in (pattern.match(line.strip()) for line in lines) if match]
    return found + [text for text in acts if not NOTHING_RE.match(text)][-1:], more


def ends_with_question(message):
    """Whether the last line that says something (an advice line, a lone bracket, a lone code word and the count line
    left out) is a question."""
    said = [line.strip() for line in visible_lines(message)]
    said = [line for line in said if re.search(r"\w|\?", line) and not ADVICE_RE.match(line)
            and not re.match(r"^\(.*\)$", line) and not COUNT_RE.match(line)
            and not MARKER_RE.match(line)]
    # A last line that ends inside a quote («...?») is a letter or a sample, not a question to the user.
    return bool(said) and not re.search(r"[»\"”][\s*_.]*$", said[-1]) and bool(
        QUESTION_END_RE.search(said[-1]) or ASKED_RE.search(said[-1]))


def asks(message):
    found = len(shown(message)[0])
    return found or int(ends_with_question(message))
