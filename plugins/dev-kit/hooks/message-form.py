"""PreToolUse hook for SendMessage: a message to a named session must start with a kind word of messages.md, and may
not be a bare ack after it. The body stays free text. Sends to subagents (bare hex ids), to a `uds:` pipe and
non-text messages (protocol objects) are not checked.

A `ЧЕКАЮ` is also refused while the sender's own run still goes on: a background shell command or an async helper
started in its transcript with no finish notice yet. A plain timer (a lone `sleep` / `Start-Sleep` / `timeout`) is an
outside wait and does not count. Why: retro, 2026-12-04 (`plans/manager-own-run-wait.md`): Managers sent `ЧЕКАЮ` while
waiting on their own runs, though dev-kit:manager and messages.md say not to.

Why: owner, 2026-12-04 (`plans/retro-gaps.md`, "Owner's approval", point 4): sessions write to each other too much;
«Ок» to: keep free text, but a send with no kind word, or a bare ack, is refused."""
import json
import re
import sys
from pathlib import Path

MESSAGES = Path(__file__).resolve().parents[1] / 'messages.md'

# Used only when messages.md cannot be read or holds no kind table.
FALLBACK_KINDS = ('ГОТОВО', 'ЗАКРИТО', 'ПИТАННЯ', 'ЗАСТРЯГ', 'ЧЕКАЮ', 'ПРОДОВЖУЮ', 'ВЛАСНИК ВІДПОВІВ', 'ДОРУЧЕННЯ',
                  'ВІДПОВІДЬ', 'ВКАЗІВКА')

# The bare acks the hook refuses (plans/retro-gaps.md, "Builder details"); case and closing punctuation ignored.
ACKS = ('ок', 'ok', 'прийняв', 'прийнято', 'зрозумів', 'дякую', '+')

SUBAGENT_ID = re.compile(r'^[0-9a-f]{8,}$')
NOTICE_ID = re.compile(r'<tool-use-id>\s*([A-Za-z0-9_-]{1,100})\s*</tool-use-id>')
TIMER = re.compile(r'^\s*(sleep\s+\S+|start-sleep\b[^;&|]*|timeout\s+/t\s+\d+[^;&|]*)\s*((;|&&)\s*echo\b[^;&|]*)?$',
                   re.IGNORECASE)
SHELLS = ('Bash', 'PowerShell')
KIND_ROW = re.compile(r'^\|\s*`([^`]+)`\s*\|', re.MULTILINE)


def kinds(text=None):
    """Kind words from the table of messages.md, longest first so «ВЛАСНИК ВІДПОВІВ» wins over a shorter prefix."""
    if text is None:
        try:
            text = MESSAGES.read_text(encoding='utf-8-sig')
        except OSError:
            text = ''
    found = [k.strip() for k in KIND_ROW.findall(text) if k.strip() and k.strip() == k.strip().upper()]
    return sorted(found or FALLBACK_KINDS, key=len, reverse=True)


def checked(to):
    """True when `to` names a session: not a bare hex subagent id and not a uds pipe."""
    to = to.strip() if isinstance(to, str) else ''
    return bool(to) and not SUBAGENT_ID.match(to) and not to.startswith('uds:')


def problem(message, words):
    """Why the message is refused, or None when it passes."""
    text = message.lstrip()
    kind = next((w for w in words if text.startswith(w) and not text[len(w):len(w) + 1].isalnum()), None)
    if kind is None:
        return ('the message to another session must start with a kind word from plugins/dev-kit/messages.md (' +
                ', '.join(sorted(words)) + '), then " - " and the text. Add the kind word that fits and send again.')
    rest = text[len(kind):].strip().lstrip('-:\u2013\u2014').strip()
    if rest.rstrip('.!,;) ').lower() in ACKS:
        return ('a bare ack («' + rest + '») after the kind word carries nothing for the receiver '
                '(plugins/dev-kit/messages.md). Do not send it; send only a message the receiver needs to act on.')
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


def own_runs(lines):
    """Ids of the session's own background runs (shell or async helper) with no finish notice yet."""
    started, results, done = {}, {}, set()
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
                    if not TIMER.match(str(given.get('command', ''))):
                        started[block.get('id')] = 'shell'
                elif name == 'Agent':
                    started[block.get('id')] = 'agent'
            elif block.get('type') == 'tool_result' and block.get('tool_use_id') in started:
                if not block.get('is_error'):
                    results[block.get('tool_use_id')] = ' '.join(_texts(block.get('content')))[:300].lower()
    marks = {'shell': 'running in background', 'agent': 'async agent launched'}
    return [i for i, kind in started.items() if i not in done and marks[kind] in results.get(i, '')]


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


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        call = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    except ValueError:
        return
    tool_input = call.get('tool_input') if isinstance(call, dict) else None
    if not isinstance(tool_input, dict):
        return
    message = tool_input.get('message')
    if not isinstance(message, str) or not checked(tool_input.get('to')):
        return
    why = problem(message, kinds()) or own_run_problem(message, call.get('transcript_path'))
    if why:
        json.dump({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': 'Message form: ' + why}}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
