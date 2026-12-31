"""What a reply asks the user: the questions it shows, and its count line (agent-kit's rules, "The count line").

The look of chat text has two marks. A dot line, `$\\color{D9A05B}{\\bullet}$ **<Topic>:** <what happened>. <question>?`, asks one
question that a bare yes answers; several are numbered, «**2. <Topic>:**»; `!` after the number, or alone before the topic,
means urgent. The labels «**Розкажи:**» (answered in words) and «**Зроби:**» (a request to act) stand in the topic's place.
«**Чекаю на тебе (N):** <що чекає>» with the dot counts every open question, shown or not. A grey line,
`$\\color{5F6875}{\\small\\textsf{Звірка питання (1 хв)}}$`, is a service line: with no label and a time in brackets it says that
work runs. A dot in a quote or a code block is a sample.
The older forms, which sessions on older rules still write: «**Виріши:**», a list under «**Виріши (3!):**», the grey
«Працює: ...» and «Помічник: ...», «**Питання:**» blocks and the count line without a dot,
«**Чекаю на тебе (3!):** <що чекає> - приймаєш мої 3 поради?» or «**Працюю далі, коли зможеш (3):** ...».

The one reader of all of them for agent-kit's hooks and dev-kit's session titles, pushes and lead checks (which load
this file by its path). It knows the Ukrainian and the English labels. Nothing runs on import.

    count_line(text) -> Line | None     what the count line says (the last line, a pause line and grey lines may stand
                                        under it), or the dot lines when the reply has them
    shown(text) -> ([question], more)   the questions the reply shows; `more` is N of the old line «і ще N питань»
    asks(text) -> int                   how many questions the reply shows, at least 1 when it ends with a question
    is_service(text) -> bool            the reply is only service lines, which change no count
    old_form(text) -> text              each grey line as «**Label:** ...» (a running one with no label as «**Працює:** ...»),
                                        each dot line without its dot
    runs(line) -> bool                  whether a grey line says that work goes on
    topic(dot) -> text                  the topic of a dot line, '' for one that opens with a fixed label
    question_part(text) -> text         the question without the story before it
    brief(dot) -> text                  the topic and the question, for a push
    without_marks(text) -> text         the text with no grey lines, dot blocks and topic headings
    dots(text) -> [Dot]                 the dot lines with what stands under them
    dot(text), grey(text) -> text       a line in the look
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
# The last line of a session that waits for its custom compact, under the count line and the grey lines.
PAUSE_RE = re.compile(r"^\*\*(?:Пауза|Pause|Кастомний компакт|Custom compact):\*\* ")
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
    r"^\*\*(?:Помічник|Запущено|Працює|Без змін|Пуш|Злито|Перезапуск|Компакт|Відкрий|Пауза|Кастомний компакт"
    r"|Правило змінено|Правило не змінено|Повернуто|Rule changed|Rule not changed|Undone"
    r"|Helper|Launched|Working|No change|Push|Merged|Restart|Compact|Open|Pause|Custom compact):\*\*"
    r"|^\*\*(?:Готово|Проблема|Done|Problem):\*\* (?:[a-z][a-z0-9:-]*(?: \([^()]*\))?|Lead|\[?«[^»]+»(?:\]\([^()]*\))?) - "
    r"|^(?:помічник|сесія|helper|session): .+ · (?:модель|model): "
    r"|^Без змін(?: з \d{2}:\d{2})?\.")

# The old line of a lead for «nothing changed, the window above still waits», with its closing question under it.
OLD_WAIT_RE = re.compile(r"^\*\*Чекаю на тебе:\*\* відповідь на \d+ питання|^Чекаю на твою відповідь на \d+ питання")


# The look of chat text. The colour is not read: it may change.
DOT_MARK_RE = re.compile(r"^\$\\color\{\w+\}\{\\bullet\}\$\s*")
GREY_RE = re.compile(r"^\$\\color\{\w+\}\{(?:\\small)?\\textsf\{(.*)\}\}\$$")
_GREY_LABEL_RE = re.compile(r"^([^\W\d_][^:.?]{0,30}):(?:\s+(.*))?$")
DOT_LINE_RE = re.compile(r"^\*\*(?:\d+(!?)\.\s*|(!)\s*)?([^*]+?)(?::\*\*|\*\*:)\s*(.*)$")
_LABEL_NUMBER_RE = re.compile(r"^(.*?)\s*\((\d*)(!?)\)$")  # the number of a fixed label; in a topic brackets are its own text
WORDS_LABELS, ACT_LABELS = ("Розкажи", "Tell me"), ("Зроби", "Do")
FIXED_LABELS = ("Виріши", "Decide", *WORDS_LABELS, *ACT_LABELS, "Чекаю на тебе", "Waiting on you",
                "Працюю далі, коли зможеш", "Still working, when you can")
# What stands in a grey line whose work goes on: the older labels, or no label and a time at the end, «(1 хв)», «(Fable, 9 хв)»,
# «(2 год: <чому>)». A line with one of the other labels tells of something finished, whatever time it holds.
_GREY_DONE = (r"(?:Готово|Не вийшло|Без змін|Злито|Не злито|Перезапуск|Компакт|Пуш|Дрібниця|Проблема|Запущено|Відкрий|Пауза|Чекаю на тебе(?: \(\d+!?\))?"
              r"|Done|Failed|No change|Merged|Not merged|Restart|Compact|Push|Trifle|Problem|Launched|Open|Pause|Waiting on you(?: \(\d+!?\))?):")
RUNS = (r"(?:(?:Працює|Помічник|Working|Helper):[^\n]*|(?!" + _GREY_DONE + r")[^\n]*"
        r"\((?:[^()\n]*[,\s])?~?\d+(?:[.,-]\d+)?\s*(?:с|сек|хв|год|s|sec|min|h)\b[^()\n]*\))")
RUNS_RE = re.compile("^" + RUNS + r"\s*$")
_BLOCK_END_RE = re.compile(r"^(?:#{1,6}\s|-{3,}$|\*\*[^*]+(?::\*\*|\*\*:))")  # a topic, the line between topics, a typed block
ASKER_RE = re.compile(r"^\*[^*]+\*$")  # the session that asks, above its question in a lead's window
_INLINE_ADVICE_RE = re.compile(r"\((?:раджу так, бо|I advise yes, because)(?!\w)")
_CONFIRM_RE = re.compile(r"^\(.*[\"«“`]\+[\"»”`].*\)$")  # «(напиши "+", коли готово)»

# label; count: the open questions of a count line, else None; size: the questions it asks; urgent; texts: one per question
# shown; advice: how many of them a bare yes answers; act: a request to act; lines: the raw lines of its block.
Dot = namedtuple("Dot", "label count size urgent texts advice act lines")


def dot(text):
    return r"$\color{D9A05B}{\bullet}$ " + text


def grey(text):
    return r"$\color{5F6875}{\small\textsf{" + text + "}}$"


def is_grey(line):
    return bool(GREY_RE.match(line.strip()))


def runs(line):
    found = GREY_RE.match(line.strip())
    return bool(found) and bool(RUNS_RE.match(found.group(1).strip()))


def topic(item):
    return "" if item.label in FIXED_LABELS else item.label


def question_part(text):
    """The question of a dot line's text without the story before it: its last sentence, an example in brackets behind
    it (the older form) left out."""
    return re.split(r"(?<=[.!?…])\s+", re.sub(r"(?<=\?)\s*\([^()]*\)$", "", text.strip()))[-1]


def brief(item):
    """A question with a topic in one short line, «<topic>: <question>»; '' for a dot line with a fixed label."""
    return f"{topic(item)}: {question_part(item.texts[0])}" if topic(item) and item.texts else ""


def _old_line(line):
    """A grey or dot line in the old form, any other line as it is."""
    text = line.strip()
    found = GREY_RE.match(text)
    if found and runs(text) and not re.match(r"(?:Працює|Помічник|Working|Helper):", found.group(1).strip()):
        return f"**Працює:** {found.group(1).strip()}"
    if found:
        label = _GREY_LABEL_RE.match(found.group(1).strip())
        return f"**{label.group(1)}:** {label.group(2) or ''}".strip() if label else f"*{found.group(1).strip()}*"
    return DOT_MARK_RE.sub("", text) if DOT_MARK_RE.match(text) else line


def _outside_fences(message):
    """(line, whether it stands outside a code block) for each line; the lines of the fence itself stand inside."""
    fence = ""
    for raw in str(message or "").splitlines():
        text = raw.strip()
        if fence:
            fence = "" if text.startswith(fence) else fence
            yield raw, False
        elif text[:3] in ("```", "~~~"):
            fence = text[:3]
            yield raw, False
        else:
            yield raw, True


def old_form(message):
    if "\\color{" not in str(message or ""):
        return message
    return "\n".join(_old_line(raw) if free else raw for raw, free in _outside_fences(message))


def dots(message):
    found, current = [], None  # current: [label, number, urgent, text, items, advice, raw lines]
    for raw in visible_lines(message):
        line = raw.strip()
        if DOT_MARK_RE.match(line):
            rest = DOT_MARK_RE.sub("", line)
            label, number, urgent, text = _typed(rest)
            current = [label, int(number) if number else None, bool(urgent), text, [],
                       int(bool(_INLINE_ADVICE_RE.search(text))), [line]]
            found.append(current)
            continue
        if current is None or is_grey(line) or _BLOCK_END_RE.match(line) or PAUSE_RE.match(line):
            current = None
            continue
        item = ITEM_RE.match(raw)
        if item:
            current[4].append(item.group(1))
        elif not line.startswith("(") and not ASKER_RE.match(line) and not current[3] and not current[4]:
            current[3] = line  # the question on the line under its type
        current[5] += bool(ADVICE_RE.match(line) or _INLINE_ADVICE_RE.search(line) or _CONFIRM_RE.match(line))
        current[6].append(raw)
    return [_dot(*parts) for parts in found]


def _typed(rest):
    """(label or topic, number, urgent, text) of a dot line without its dot."""
    typed = DOT_LINE_RE.match(rest)
    if not typed:
        return "", None, "", rest
    urgent, label, text = typed.group(1) or typed.group(2), typed.group(3).strip(), typed.group(4)
    counted = _LABEL_NUMBER_RE.match(label)
    if counted and counted.group(1) in FIXED_LABELS:
        return counted.group(1), counted.group(2), urgent or counted.group(3), text
    return label, None, urgent, text


def _dot(label, number, urgent, text, items, advice, lines):
    if number is not None and COUNT_RE.match(DOT_MARK_RE.sub("", lines[0])):
        return Dot(label, number, 0, urgent, [], 0, False, lines)
    act = label in ACT_LABELS
    # Numbered lines under one question are its options.
    texts = items if items and not act and ((number or 1) > 1 or not text) else [text] if text else []
    size = max(len(texts), number or 1)
    if label and label not in (*WORDS_LABELS, *ACT_LABELS) and not (items and label in FIXED_LABELS):
        advice = 1  # a yes/no question: a bare yes answers it with or without advice
    return Dot(label, None, size, urgent, texts, min(advice, size), act, lines)


def _dot_count(message):
    """The Line of a reply with dot lines, or None when it has none. A count line with the dot gives the number."""
    found = dots(message)
    if not found:
        return None
    counts = [parse_line(DOT_MARK_RE.sub("", item.lines[0])) for item in found if item.count is not None]
    size, advice = sum(item.size for item in found), sum(item.advice for item in found)
    works = False  # the grey line under the last dot
    for raw in visible_lines(message):
        if DOT_MARK_RE.match(raw.strip()):
            works = False
        elif runs(raw):
            works = True
    closing = _last_count(message)  # a count line with no dot at the end wins too: a session on mixed rules, or the grey zero
    if closing:
        counts.append(closing)
    if counts:
        last = counts[-1]
        size, advice, works = last.n, max(advice, last.advice), works or last.works
    return Line(size, size > 0 and any(item.urgent for item in found), min(advice, size), works)


def without_marks(message):
    """The reply without its grey lines, dot blocks (with the asking session above one), `# ` headings and `---` lines."""
    kept, inside = [], False
    for raw, free in _outside_fences(message):
        line = raw.strip()
        if free and DOT_MARK_RE.match(line):
            inside = True
            while kept and not kept[-1].strip():
                kept.pop()
            if kept and ASKER_RE.match(kept[-1].strip()):
                kept.pop()
            kept.append("")
        elif free and (is_grey(line) or re.match(r"^(?:#\s|-{3,}$)", line)):
            inside = False
        elif inside and (not line or line.startswith("(") or raw[:1].isspace() or ITEM_RE.match(raw)
                         or ASKER_RE.match(line)):
            continue
        else:
            inside = False
            kept.append(raw)
    return "\n".join(kept).strip()


def visible_lines(message):
    """The lines of a message without Markdown quotes and code fences: those hold samples, not questions."""
    return [raw.rstrip() for raw, free in _outside_fences(message)
            if free and raw.strip() and not raw.strip().startswith(">")]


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
    return _dot_count(message) or _last_count(message)


def _last_count(message):
    """The Line of a count line with no dot at the end of the reply (a pause line and grey lines may stand under it)."""
    lines = [line for line in visible_lines(message) if not MARKER_RE.match(line.strip())]
    if lines and PAUSE_RE.match(_old_line(lines[-1]).strip()):
        lines.pop()
    while lines and is_grey(lines[-1]) and not parse_line(_old_line(lines[-1])):
        lines.pop()
    return parse_line(_old_line(lines[-1])) if lines else None


def is_paused(message):
    """Whether the reply ends with the line of a session that waits for its custom compact (a pause, or a compact soon)."""
    lines = visible_lines(message)
    return bool(lines) and bool(PAUSE_RE.match(_old_line(lines[-1]).strip()))


def is_service(message):
    lines = visible_lines(message)
    if lines and OLD_WAIT_RE.match(lines[0].strip()):
        return True
    return bool(lines) and all(SERVICE_RE.match(line.strip()) or is_grey(line) and not parse_line(_old_line(line))
                               for line in lines)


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
    more. With neither, the last line that says what is waited for, in the old form («Чекаю на тебе: ...»). In a reply with
    dot lines that ask, the questions are theirs, in their order."""
    asked = [text for item in dots(message) for text in item.texts]
    if asked:
        return asked, 0
    lines = [_old_line(line) for line in visible_lines(message) if not is_grey(line)]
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
    said = [_old_line(line).strip() for line in visible_lines(message) if not is_grey(line)]
    said = [line for line in said if re.search(r"\w|\?", line) and not ADVICE_RE.match(line)
            and not re.match(r"^\(.*\)$", line) and not COUNT_RE.match(line)
            and not MARKER_RE.match(line)]
    # A last line that ends inside a quote («...?») is a letter or a sample, not a question to the user.
    return bool(said) and not re.search(r"[»\"”][\s*_.]*$", said[-1]) and bool(
        QUESTION_END_RE.search(said[-1]) or ASKED_RE.search(said[-1]))


def asks(message):
    found = len(shown(message)[0])
    return found or int(ends_with_question(message))
