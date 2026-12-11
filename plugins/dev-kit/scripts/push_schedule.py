"""When a session that waits on the owner is pushed (plans/discuss-when-push.md, «Owner's approval», owner 2026-12-11).

One schedule for every wait that began at the session's last activity:
- an urgent wait (a critical talk, a Manager waiting on the owner): a push 40 minutes after, then 5 hours after that;
- a quiet talk: no 40-minute push, the first one 5 hours after;
- then about every 24 hours from the wait's start, for as long as the wait stands.
Night (NIGHT_HOURS, local; env DEV_KIT_NIGHT_HOURS "<start>-<end>" overrides): a 40-minute or 5-hour push that falls
at night moves to the morning (the night's end); a daily one moves earlier, to EVENING_HOUR of the evening before.
A small spread per session (up to SPREAD_MIN minutes, from its id) keeps the moved pushes of several sessions apart.
Pure functions, no state: `sessions.py stale` and `self_push.py` both use them.
"""
import hashlib
import os
import time
from datetime import datetime, timedelta

FIRST_SEC = 40 * 60
SECOND_SEC = 5 * 3600
DAY_SEC = 24 * 3600
NIGHT_HOURS = (23, 8)
NIGHT_ENV = "DEV_KIT_NIGHT_HOURS"
EVENING_HOUR = 22
SPREAD_MIN = 20


def night_hours():
    raw = os.environ.get(NIGHT_ENV)
    if raw:
        try:
            start, end = (int(part) for part in raw.split("-"))
            return start, end
        except ValueError:
            pass
    return NIGHT_HOURS


def is_night(at):
    start, end = night_hours()
    hour = time.localtime(at).tm_hour
    return (start <= hour or hour < end) if start > end else start <= hour < end


def spread(seed):
    """Minutes 0..SPREAD_MIN-1, the same for the same seed."""
    return int(hashlib.sha1(str(seed).encode("utf-8")).hexdigest(), 16) % SPREAD_MIN


def to_morning(at, seed=""):
    """`at` if it is not night, else the night's end (plus the spread) after it."""
    if not is_night(at):
        return at
    end = night_hours()[1]
    moment = datetime.fromtimestamp(at)
    morning = moment.replace(hour=end, minute=0, second=0, microsecond=0)
    if morning < moment:
        morning += timedelta(days=1)
    return morning.timestamp() + spread(seed) * 60


def to_evening(at, seed=""):
    """`at` if it is not night, else EVENING_HOUR (minus the spread) of the evening before that night."""
    if not is_night(at):
        return at
    start = night_hours()[0]
    moment = datetime.fromtimestamp(at)
    evening = moment.replace(hour=EVENING_HOUR, minute=0, second=0, microsecond=0)
    if moment.hour < start and moment.hour < EVENING_HOUR:  # after midnight: the evening was the day before
        evening -= timedelta(days=1)
    return evening.timestamp() - spread(seed) * 60


def due_times(since, urgent, seed="", limit=400, first_sec=FIRST_SEC):
    """The push moments of a wait that began at `since`, in order (a generator, at most `limit`)."""
    last = since
    count = 0
    if urgent:
        last = to_morning(since + first_sec, seed)
        yield last
        count += 1
        second = to_morning(last + SECOND_SEC, seed)
    else:
        second = to_morning(since + SECOND_SEC, seed)
    last = second
    yield last
    count += 1
    day = 1
    while count < limit:
        moment = to_evening(since + day * DAY_SEC, seed)
        day += 1
        if moment <= last + 3600:  # too close to the push before it: the next day's
            continue
        last = moment
        yield last
        count += 1


def latest_due(since, urgent, at, seed="", first_sec=FIRST_SEC):
    """(number from 1, moment) of the latest push due at `at`, or (0, next moment) when none is due yet."""
    number = 0
    moment = None
    for index, due in enumerate(due_times(since, urgent, seed, first_sec=first_sec), start=1):
        if due > at:
            return (number, moment) if number else (0, due)
        number, moment = index, due
    return number, moment


def waited_text(seconds):
    """The «how long» part of a push: `40 хв`, `5 год`, `4 дні`."""
    minutes = max(int(seconds // 60), 0)
    if minutes < 60:
        return f"{minutes} хв"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} год"
    days = hours // 24
    word = "день" if days % 10 == 1 and days % 100 != 11 else (
        "дні" if days % 10 in (2, 3, 4) and days % 100 not in (12, 13, 14) else "днів")
    return f"{days} {word}"
