"""The Lead's forced-output line «Без змін з HH:MM...» and the time in it.

A reply the host forces with nothing new names the time of the Lead's last real message: the owner's local time of
the last assistant text in the transcript that is not itself a forced line (launch lines left out). The Lead gets the
line from `dev-kit-sessions unchanged`, never by guessing; the Stop hook `hooks/lead-reply-form.py` checks the time
with the same function (docs/features/session-mailbox.md, «What the owner sees»). No real message in the transcript
(a fresh context after a move): the old line with no time, «Без змін...».

The first bold title of a Lead message carries the message's time, «**Статуси сесій** (14:05)», taken from
`dev-kit-sessions now`. When the last real message has such a time, that time is the one the forced line names, so
the owner finds the message by it (docs/features/lead-messages-to-the-owner.md); else the message's own timestamp.
"""
import re
from datetime import datetime

QUESTION = "Приймаєш мої поради до обох?"  # under the one-dot line when the window shown last has two items; one item: the line alone
FORCED_RE = re.compile(r"^Без змін(?: з (\d{2}:\d{2}))?(?:\.\.\.|\.(?:\n" + re.escape(QUESTION) + r")?)$")
TITLE_TIME_RE = re.compile(r"^\*\*(?:Статуси сесій|Стан проєкту|Питання:|Відкриті питання)\*\* \((\d{2}:\d{2})\)\s*$")
LAUNCH_RE = re.compile(r"^\s*(помічник|сесія|helper|session): .+ · (модель|model): .*$\n?", re.MULTILINE)  # a launch line


def is_forced(text):
    """Whether the text (launch lines left out) is a forced-output line, with or without a time."""
    return bool(FORCED_RE.match(LAUNCH_RE.sub("", text).strip()))


def given_time(text):
    """The HH:MM of a forced line, '' when it has none, None when the text is not a forced line."""
    match = FORCED_RE.match(LAUNCH_RE.sub("", text).strip())
    return None if match is None else (match.group(1) or "")


def title_time(text):
    """The HH:MM in the first title of a Lead message (launch lines left out), or None."""
    lines = LAUNCH_RE.sub("", text).strip().splitlines()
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


def _last_real(entries, end=None):
    """(text, local time or None) of the last real Lead text among entries[:end], or (None, None)."""
    for entry in reversed(entries[:end] if end is not None else entries):
        if entry.get("type") != "assistant" or entry.get("isSidechain"):
            continue
        text = LAUNCH_RE.sub("", _text(entry)).strip()
        if not text or is_forced(text):
            continue
        stamp = str(entry.get("timestamp") or "")
        try:
            return text, datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone()
        except ValueError:
            return text, None
    return None, None


def last_change(entries, end=None):
    """The local time of the last real Lead text among entries[:end], or None."""
    return _last_real(entries, end)[1]


def expected_time(entries, end=None):
    """HH:MM of the last real Lead text: the time in its first title, else its timestamp; '' when there is none."""
    text, moment = _last_real(entries, end)
    if text is None:
        return ""
    return title_time(text) or (moment.strftime("%H:%M") if moment else "")


def line(entries, end=None):
    """The no-question form: «Без змін з HH:MM...», or «Без змін...» with no real message to date it."""
    hhmm = expected_time(entries, end)
    return f"Без змін з {hhmm}..." if hhmm else "Без змін..."
