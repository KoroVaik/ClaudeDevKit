"""PreToolUse hook for SendMessage: a message to a named session must start with a kind word of messages.md, and may
not be a bare ack after it. The body stays free text. Sends to subagents (bare hex ids), to a `uds:` pipe and
non-text messages (protocol objects) are not checked.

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
    why = problem(message, kinds())
    if why:
        json.dump({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': 'Message form: ' + why}}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
