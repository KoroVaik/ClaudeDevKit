"""The message form shared by the SendMessage hook (`hooks/message-form.py`) and the mailbox send command
(`dev-kit-sessions mail send`, `session_mailbox.py`): the kind words of `messages.md`, the refusal of a message with no kind
word or a bare ack, the refusal of a `ЧЕКАЮ` while the sender's own run goes on, and which kinds go through the
mailbox (docs/features/session-mailbox.md, "Every session has a mailbox")."""
import json
import re
from pathlib import Path

import standing_runs

MESSAGES = Path(__file__).resolve().parents[1] / 'messages.md'

# Used only when messages.md cannot be read or holds no kind table.
FALLBACK_KINDS = ('ГОТОВО', 'ЗАКРИТО', 'ПИТАННЯ', 'ЗАСТРЯГ', 'ЧЕКАЮ', 'ПРОДОВЖУЮ', 'ПУШ', 'ВЛАСНИК ВІДПОВІВ', 'ДОРУЧЕННЯ',
                  'ВІДПОВІДЬ', 'ВКАЗІВКА', 'ДО ВІДОМА', 'ПРОГРЕС')

# The bare acks the hook refuses (docs/tech/hooks.md, "Message form"); case and closing punctuation ignored.
ACKS = ('ок', 'ok', 'прийняв', 'прийнято', 'зрозумів', 'дякую', '+')

# Kinds that always go through the mailbox (no wait), and kinds that go there with the sender's wait and reason.
MAILBOX_KINDS = ('ГОТОВО', 'ЧЕКАЮ', 'ПРОДОВЖУЮ', 'ДО ВІДОМА', 'ПРОГРЕС')  # ДО ВІДОМА: a letter that needs no answer
WAIT_KINDS = ('ПИТАННЯ', 'ЗАСТРЯГ')
URGENT = ' терміново - '  # `<KIND> терміново - ...`: a wait kind that cannot wait at all goes direct

# A Manager's progress report (`ПРОГРЕС - лишилось ~N хв: <що роблю>`; on a big growth `...; виросло: <чому>`): its time
# left feeds the report clock of `dev-kit-sessions mail send` (docs/features/task-time-left.md, "Progress reports").
PROGRESS = 'ПРОГРЕС'
PROGRESS_LEFT = re.compile(r'лишилось\s*~?\s*(\d+(?:[.,]\d+)?)\s*(хв|год)', re.IGNORECASE)
GROWTH_WORD = re.compile(r'виросло\s*:', re.IGNORECASE)


def progress_left(message):
    """Minutes left of a ПРОГРЕС text (`лишилось ~N хв` or `~N год`), else None."""
    found = PROGRESS_LEFT.search(message or '')
    if not found:
        return None
    number = float(found.group(1).replace(',', '.'))
    return number * 60 if found.group(2).lower() == 'год' else number


def growth_reason(message):
    """The words after «виросло:» of a ПРОГРЕС text (up to its line end), '' when the word stands with none, else None."""
    found = GROWTH_WORD.search(message or '')
    return message[found.end():].splitlines()[0].strip() if found and message[found.end():].strip() else (
        '' if found else None)

SUBAGENT_ID = re.compile(r'^[0-9a-f]{8,}$')
NOTICE_ID = re.compile(r'<tool-use-id>\s*([A-Za-z0-9_-]{1,100})\s*</tool-use-id>')
# The run's own id in a lowercased launch result (shell, then async helper), and in a successful TaskStop result.
RUN_ID = re.compile(r'(?:running in background with id|agentid):\s*([a-z0-9_-]+)')
STOPPED_ID = re.compile(r'successfully stopped task:\s*([a-z0-9_-]+)')
TIMER = re.compile(r'^\s*(sleep\s+\S+|start-sleep\b[^;&|]*|timeout\s+/t\s+\d+[^;&|]*)\s*((;|&&)\s*echo\b[^;&|]*)?$',
                   re.IGNORECASE)
SHELLS = ('Bash', 'PowerShell')
DASHES = chr(0x2013) + chr(0x2014)  # the dashes a writer may put after the kind word
KIND_ROW = re.compile(r'^\|\s*`([^`]+)`\s*\|', re.MULTILINE)


def kinds(text=None):
    """Kind words from the table of messages.md, longest first so «ВЛАСНИК ВІДПОВІВ» wins over a shorter prefix."""
    if text is None:
        try:
            text = MESSAGES.read_text(encoding='utf-8-sig')
        except OSError:
            text = ''
    found = [k.strip() for k in KIND_ROW.findall(text) if k.strip() and k.strip() == k.strip().upper()]
    words = set(found or FALLBACK_KINDS) | set(MAILBOX_KINDS)  # a mailbox kind is a kind even before the table lists it
    return sorted(words, key=len, reverse=True)


def checked(to):
    """True when `to` names a session: not a bare hex subagent id and not a uds pipe."""
    to = to.strip() if isinstance(to, str) else ''
    return bool(to) and not SUBAGENT_ID.match(to) and not to.startswith('uds:')


def kind_of(message, words):
    """The kind word the message starts with, else None."""
    text = message.lstrip()
    return next((w for w in words if text.startswith(w) and not text[len(w):len(w) + 1].isalnum()), None)


def problem(message, words):
    """Why the message is refused, or None when it passes."""
    kind = kind_of(message, words)
    if kind is None:
        return ('the message to another session must start with a kind word from plugins/dev-kit/messages.md (' +
                ', '.join(sorted(words)) + '), then " - " and the text. Add the kind word that fits and send again.')
    rest = message.lstrip()[len(kind):].strip().lstrip('-:' + DASHES).strip()
    if rest.rstrip('.!,;) ').lower() in ACKS:
        return ('a bare ack («' + rest + '») after the kind word carries nothing for the receiver '
                '(plugins/dev-kit/messages.md). Do not send it; send only a message the receiver needs to act on.')
    return None


def urgent(message, kind):
    """Whether a wait kind message is marked as one that cannot wait at all (`<KIND> терміново - `)."""
    return kind in WAIT_KINDS and message.lstrip().startswith(kind + URGENT)


OWNER_ASK_OPENING = re.compile(r'на прохання власника\s*:')  # messages.md, «On the owner's ask»: the opening
OWNER_ASK_WORDS = re.compile(r'власник\w*\s+(?:просить|попросив)\s+передати')
OWNER_ASK_HINT = ("the text passes the owner's ask («На прохання власника:» or «власник просить передати»): send it by "
                  "SendMessage as «ДОРУЧЕННЯ - На прохання власника: «<his words>»» (plugins/dev-kit/messages.md, "
                  "«On the owner's ask»), never as a mailbox letter")


def owner_ask(message, words):
    """Whether a message passes the owner's ask: the text after its kind word opens with «На прохання власника:», or it
    says the owner asks to pass something. Such a message is a `ДОРУЧЕННЯ` (or `ВЛАСНИК ВІДПОВІВ`), never a letter."""
    kind = kind_of(message, words) or ''
    rest = message.lstrip()[len(kind):].lstrip(' -:' + DASHES).lower()
    return bool(OWNER_ASK_OPENING.match(rest) or OWNER_ASK_WORDS.search(rest))


def mailbox_kind(message, words):
    """The kind when the message goes through the mailbox (to a receiver the watcher can wake), else None: a mailbox
    kind, or a wait kind that is not marked urgent."""
    kind = kind_of(message, words)
    if kind in MAILBOX_KINDS or (kind in WAIT_KINDS and not urgent(message, kind)):
        return kind
    return None


def _texts(content):
    if isinstance(content, str):
        yield content
    elif isinstance(content, list):
        for block in content:
            if isinstance(block, str):
                yield block
            elif isinstance(block, dict):
                if isinstance(block.get('text'), str):
                    yield block['text']
                yield from _texts(block.get('content'))


def own_runs(lines, only=None):
    """Ids of the session's own background runs (shell or async helper) with no finish notice yet. A command that only
    serves something or waits for the owner is no run of its work (standing_runs.py). A run stopped with
    TaskStop is finished too: a stopped shell run gives no notice, only the TaskStop result. `only`: 'shell' or
    'agent' leaves the runs of that kind."""
    started, results, done, stops, stopped = {}, {}, set(), set(), set()
    for raw in lines:
        if 'tool-use-id' in raw:
            done.update(NOTICE_ID.findall(raw))
        if '"tool_use' not in raw:
            continue
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        message = entry.get('message') if isinstance(entry, dict) else None
        content = message.get('content') if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else ():
            if not isinstance(block, dict):
                continue
            if block.get('type') == 'tool_use':
                given = block.get('input') if isinstance(block.get('input'), dict) else {}
                name = block.get('name')
                if name in SHELLS and given.get('run_in_background') is True:
                    if not (TIMER.match(str(given.get('command', '')))
                            or standing_runs.stands(given.get('command'), given.get('description'))):
                        started[block.get('id')] = 'shell'
                elif name == 'Agent':
                    started[block.get('id')] = 'agent'
                elif name == 'TaskStop':
                    stops.add(block.get('id'))
            elif block.get('type') == 'tool_result' and block.get('tool_use_id') in stops:
                if not block.get('is_error'):
                    stopped.update(STOPPED_ID.findall(' '.join(_texts(block.get('content')))[:300].lower()))
            elif block.get('type') == 'tool_result' and block.get('tool_use_id') in started:
                if not block.get('is_error'):
                    results[block.get('tool_use_id')] = ' '.join(_texts(block.get('content')))[:300].lower()
    marks = {'shell': 'running in background', 'agent': 'async agent launched'}
    return [i for i, kind in started.items() if only in (None, kind) and i not in done and marks[kind] in results.get(i, '')
            and stopped.isdisjoint(RUN_ID.findall(results[i]))]


def own_run_problem(message, transcript):
    """Why a ЧЕКАЮ is refused while the sender's own run goes on, or None."""
    if not message.lstrip().startswith('ЧЕКАЮ') or not isinstance(transcript, str) or not transcript:
        return None
    try:
        with open(transcript, encoding='utf-8', errors='replace') as f:
            runs = own_runs(f)
    except OSError:
        return None
    if not runs:
        return None
    return ('your own background run is still going (' + str(len(runs)) + ' not finished). A wait on your own build, '
            'test run or helper is not a ЧЕКАЮ (plugins/dev-kit/messages.md; dev-kit:manager). Send nothing; go on when it '
            'ends. ЧЕКАЮ is only for an outside wait while you are idle.')
