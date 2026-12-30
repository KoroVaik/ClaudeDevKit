"""The scheduled wakes of a project (docs/features/scheduled-wakes.md): the `## schedule` section of its profile
`.claude/dev-kit.md`, which wakes are due and which code-word checks are due, and the code-word check itself.
No model call and no state of its own: the caller (the watcher, the watcher slot's plugin) passes what it already did.

A line of the section: `- <session name> | daily HH:MM | word <text, {date} = YYYY-MM-DD> | check after <N> min | <wake text>`.
The slot of a day is its HH:MM in local time; its key is `YYYY-MM-DDTHH:MM`. State (a json file): {"<session>|<slot>":
{"woke": "<ISO time of the wake>", "checked": true|false, "created": "<ISO time the slot was first due>"}}; a slot
with no `woke` was not woken yet. The section's other kind of line, `every N min | run <command>`, is read by
scheduled_scripts.py.
"""
import json
import re
from collections import namedtuple
from datetime import datetime, time as clock, timedelta
from pathlib import Path

SECTION = "schedule"
Entry = namedtuple("Entry", "session hour minute word check text")
DAILY = re.compile(r"^daily\s+(\d{1,2}):(\d{2})$")
WORD = re.compile(r"^word\s+(\S.*)$")
CHECK = re.compile(r"^check after\s+(\d+)\s*min$")
MOVE_BEFORE_MIN = 30  # no idle move this close to a slot: the move must end before the wake


def section_lines(text):
    """The lines of the `## schedule` section, outside code fences, up to the next `#` or `##` heading."""
    lines, inside, found = [], False, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            inside = not inside
            continue
        if inside:
            continue
        if re.match(r"^#{1,2}[ \t]", line):
            if found:
                break
            found = re.match(r"^##[ \t]+" + SECTION + r"[ \t]*$", line) is not None
            continue
        if found:
            lines.append(line)
    return lines


def parse(text):
    """(entries, bad lines) of a profile text. A bad line is skipped and returned for the caller to report."""
    entries, bad = [], []
    for line in section_lines(text):
        match = re.match(r"^\s*-\s+(.*\S)\s*$", line)
        if not match:
            continue
        fields = [part.strip() for part in match.group(1).split("|", 4)]
        daily = DAILY.match(fields[1]) if len(fields) == 5 else None
        word = WORD.match(fields[2]) if daily else None
        check = CHECK.match(fields[3]) if word else None
        if len(fields) > 1 and fields[1].startswith("every"):
            import scheduled_scripts  # late: it imports this module
            if scheduled_scripts.parse_line(line) is None:
                bad.append(line.strip())
            continue
        if not check or not fields[0] or not fields[4] or int(daily.group(1)) > 23 or int(daily.group(2)) > 59:
            bad.append(line.strip())
            continue
        entries.append(Entry(fields[0], int(daily.group(1)), int(daily.group(2)), word.group(1).strip(),
                             int(check.group(1)), fields[4]))
    return entries, bad


def read_profile(project):
    """The text of <project>/.claude/dev-kit.md, '' when there is none."""
    try:
        return (Path(project) / ".claude" / "dev-kit.md").read_text(encoding="utf-8-sig")
    except OSError:
        return ""


def parse_time(text):
    return datetime.fromisoformat(str(text).strip().replace("Z", "+00:00"))


def aware(moment):
    """The moment with a time zone; a naive one is local time."""
    return moment.astimezone() if moment.tzinfo is None else moment


def local(moment):
    """The moment as naive local time."""
    return aware(moment).astimezone().replace(tzinfo=None)


def newest_slot(entry, now):
    """The newest slot at or before `now` (naive local time): today's, else yesterday's."""
    today = datetime.combine(now.date(), clock(entry.hour, entry.minute))
    return today if today <= now else today - timedelta(days=1)


def slot_key(slot):
    return slot.strftime("%Y-%m-%dT%H:%M")


def word_for(entry, key):
    return entry.word.replace("{date}", key[:10])


def due(entries, state, now):
    """The due lines for `now` (a datetime). `wake`: the newest slot of an entry that was never woken (a slot missed while
    the PC was off is caught up once; the older ones are not). `check`: a woken slot whose check delay passed and that
    was not checked. `unwoken`: a slot the state holds that was never woken nor checked, whose check delay passed from
    max(slot time, its `created`). Returns tuples: ("wake", session, slot key, wake text), ("check", session, slot key,
    word, woke) and ("unwoken", session, slot key)."""
    out = []
    here = local(now)
    for entry in entries:
        key = slot_key(newest_slot(entry, here))
        if not (state.get(f"{entry.session}|{key}") or {}).get("woke"):
            out.append(("wake", entry.session, key, entry.text))
    by_slot = {(entry.session, f"{entry.hour:02d}:{entry.minute:02d}"): entry for entry in entries}
    for state_key in sorted(state):
        record = state[state_key] or {}
        session, _, key = state_key.rpartition("|")
        entry = by_slot.get((session, key[11:16]))
        if not entry or record.get("checked") or "#" in key:  # "#": a slot of a script line, it has no code word
            continue
        if not record.get("woke"):
            # Never woken (the session was down or busy): a miss once the check delay passed from the slot time, or from
            # when the caller first saw the slot due (`created`), whichever is later.
            try:
                base = aware(datetime.fromisoformat(key))
                if record.get("created"):
                    base = max(base, aware(parse_time(record["created"])))
            except ValueError:
                continue
            if aware(now) >= base + timedelta(minutes=entry.check):
                out.append(("unwoken", session, key))
            continue
        try:
            woke = aware(parse_time(record["woke"]))
        except ValueError:
            continue
        if aware(now) >= woke + timedelta(minutes=entry.check):
            out.append(("check", session, key, word_for(entry, key), woke.isoformat()))
    return out


def movable(entries, state, now, before=MOVE_BEFORE_MIN):
    """Whether each scheduled session may get the watcher's idle move now: [(session, "yes" | "no")], one per session.
    "no" while any of its slots is at work or close: the newest slot not woken or not checked yet (its wake is due, or
    its work runs until the code-word check), or its next slot starts within `before` minutes."""
    here = local(now)
    ok = {}
    for entry in entries:
        slot = newest_slot(entry, here)
        record = state.get(f"{entry.session}|{slot_key(slot)}") or {}
        done = bool(record.get("woke")) and bool(record.get("checked"))
        soon = slot + timedelta(days=1) - here <= timedelta(minutes=before)
        ok[entry.session] = ok.get(entry.session, True) and done and not soon
    return [(session, "yes" if fine else "no") for session, fine in ok.items()]


def assistant_text(entry):
    """The text the assistant wrote in one transcript entry (no tool calls, no user text), '' for any other entry."""
    if entry.get("type") != "assistant":
        return ""
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return content
    return "\n".join(block.get("text", "") for block in content or []
                     if isinstance(block, dict) and block.get("type") == "text")


def word_after(transcript, word, after):
    """True when the assistant wrote `word` in the transcript (a jsonl file) at or after `after` (a datetime). Only the
    assistant's own text counts, so the wake text, which may repeat the word, is not mistaken for it."""
    limit = aware(after)
    try:
        lines = Path(transcript).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    for line in lines:
        try:
            entry = json.loads(line)
            when = aware(parse_time(entry["timestamp"]))
        except (ValueError, KeyError, TypeError):
            continue
        if when >= limit and word in assistant_text(entry):
            return True
    return False
