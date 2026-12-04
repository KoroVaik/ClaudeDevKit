"""The Lead's forced-output line «Без змін з HH:MM...» and the time in it.

A reply the host forces with nothing new names the time of the Lead's last real message: the owner's local time of
the last assistant text in the transcript that is not itself a forced line (launch lines left out). The Lead gets the
line from `dev-kit-sessions unchanged`, never by guessing; the Stop hook `hooks/lead-reply-form.py` checks the time
with the same function (docs/features/session-mailbox.md, «What the owner sees»). No real message in the transcript
(a fresh context after a move): the old line with no time, «Без змін...».
"""
import re
from datetime import datetime

QUESTIONS = ("Приймаєш мої поради до обох?", "Приймаєш мою пораду?")  # the window shown last has two items, or one
FORCED_RE = re.compile(r"^Без змін(?: з (\d{2}:\d{2}))?(?:\.\.\.|\.\n(?:" + "|".join(map(re.escape, QUESTIONS)) + r"))$")
LAUNCH_RE = re.compile(r"^\s*(помічник|сесія|helper|session): .+ · (модель|model): .*$\n?", re.MULTILINE)  # a launch line


def is_forced(text):
    """Whether the text (launch lines left out) is a forced-output line, with or without a time."""
    return bool(FORCED_RE.match(LAUNCH_RE.sub("", text).strip()))


def given_time(text):
    """The HH:MM of a forced line, '' when it has none, None when the text is not a forced line."""
    match = FORCED_RE.match(LAUNCH_RE.sub("", text).strip())
    return None if match is None else (match.group(1) or "")


def _text(entry):
    message = entry.get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text") or "" for part in content or []
                     if isinstance(part, dict) and part.get("type") == "text")


def last_change(entries, end=None):
    """The local time of the last real Lead text among entries[:end], or None."""
    for entry in reversed(entries[:end] if end is not None else entries):
        if entry.get("type") != "assistant" or entry.get("isSidechain"):
            continue
        text = LAUNCH_RE.sub("", _text(entry)).strip()
        if not text or is_forced(text):
            continue
        stamp = str(entry.get("timestamp") or "")
        try:
            return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone()
        except ValueError:
            return None
    return None


def expected_time(entries, end=None):
    """HH:MM of last_change, or '' when there is none."""
    moment = last_change(entries, end)
    return moment.strftime("%H:%M") if moment else ""


def line(entries, end=None):
    """The no-question form: «Без змін з HH:MM...», or «Без змін...» with no real message to date it."""
    hhmm = expected_time(entries, end)
    return f"Без змін з {hhmm}..." if hhmm else "Без змін..."
