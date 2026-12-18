"""What a session waits for when it stands: the owner, something else, or nothing (docs/features/session-titles-show-state.md).

The one check for the title (`title_count.py`) and the reminders (`self_push.py`): `read` works from the transcript, the
hook's own event and the record the caller stored before. Each caller keeps its own copy of the result, for the two hooks
run on the same Stop in no set order.

Only a talk (a title with one of `session_titles.TALK_PREFIXES`) has waits, and only its reply with no count line and no
question is the implied 1 (`title_count.fold`). Its waits for another session, counted from the owner's last message:
- a SendMessage or a shell `mail send` of a WAITING kind whose result says it was sent. It ends with a message from its
  receiver; a `ЧЕКАЮ` that names another session («M: X») ends with that one's instead, and with the sender's `ПРОДОВЖУЮ`;
- a ScheduleWakeup or CronCreate of the turn that just ended. A monitor is none: it may run for days.
With no owner message in the part that is read (a custom compact, `/clear`), the stored waits go on.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import message_kinds  # noqa: E402
import session_titles  # noqa: E402
import title_count  # noqa: E402

OWNER, OTHER, NOTHING = "owner", "other", "nothing"  # waits for the owner, waits for something else, needs nothing
WAITS, GOES_ON = "ЧЕКАЮ", "ПРОДОВЖУЮ"
WAITING = ("ПИТАННЯ", "ЗАСТРЯГ", WAITS, "ГОТОВО", "ЗАКРИТО")
TIMER = "timer"
PREFIXES = (session_titles.TALK_PREFIXES + session_titles.LEAD_PREFIXES + session_titles.MANAGER_PREFIXES
            + session_titles.RETRO_PREFIXES + session_titles.DOCS_PREFIXES)

RESULT_ID_RE = re.compile(rb'"tool_use_id":\s*"([^"]+)"')
CALLS = (b'"SendMessage"', b'mail ', b'"ScheduleWakeup"', b'"CronCreate"', b'"CronDelete"', b'"AskUserQuestion"')
# The echo of `sessions.mail_send`; the letter's text follows it.
MAILED_RE = re.compile(r"^mail sent \| to=(.+?) \| id=\S+ \| kind=(.+?) \| wait=\S*[ \r]*$", re.M)
LETTER_RE = re.compile(r"^[^\W\d_][^\n«»]* from «(.+?)»(?: \([^()\n]*\))?:", re.M)  # `session_mailbox.delivery_text`
MAILBOX_RE = re.compile(r"^Mailbox: \d+ letter", re.M)
UNSENT_RE = re.compile(r"offline right now|delivery is queued|delivery: (?:queued|undelivered)")
# The receiver's name in a result: the call may hold its address, or a name with a ref behind it.
RECEIVER_RE = re.compile(r'” → (.+?) \((?:another|a) Claude session|session local_\S+ \("(.+?)"\)')
REF_RE = re.compile(r" \[[0-9a-f]{6,8}\]$")
NOTICE = "[Cross-session delivery notice]"  # a message counted as sent was held or refused after all
MESSAGE_ID_RE = re.compile(r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b")
PEER_RE = re.compile(r'<cross-session-message\b[^>]*?\bfrom-name="([^"]*)"')
NAMED_RE = re.compile(r"«([^«»]+)»")
CRON_ID_RE = re.compile(r"^Scheduled [^(]*?\b([0-9a-f]{8})\b")


def is_talk(name):
    return title_count.bare(name).startswith(session_titles.TALK_PREFIXES)


def read(path, record, name, event=None):
    """`title_count.compute` of a session now plus "waits" ([{"kind", "to": [names]}]) and "state" (OWNER, OTHER or
    NOTHING). `record` is what the caller stored before ({} for none), `event` the one of the hook that calls."""
    talk = is_talk(name)
    out = title_count.compute(path, record, title_count.is_lead(title_count.bare(name)), event, talk)
    waits = []
    if talk and not (event and event["k"] in ("owner", "answered")):
        try:
            waits = standing(path, record.get("waits") or [], name)
        except Exception:  # an unknown form of a transcript must not silence the talk: no wait, the owner is waited for
            waits = []
    out.update(waits=waits, state=state_of(out, waits))
    return out


def state_of(count, waits):
    """An open question wins over a wait, and a wait over the implied 1 of a reply that asks nothing."""
    if count["n"] and not (count["implied"] and waits):
        return OWNER
    return OTHER if waits else NOTHING


def standing(path, stored, name):
    """The waits that stand at the end of a transcript."""
    events, whole = scan(path)
    waits = [] if whole else [wait for wait in stored if wait.get("kind") != TIMER]
    own = title_count.bare(name)
    for event in events:
        kind = event["k"]
        if kind == "from":
            waits = [wait for wait in waits if not event["names"] & set(wait["to"])]
        elif kind == "timer":
            waits.append({"kind": TIMER, "to": []})
        elif kind == "sent" and event["kind"] == GOES_ON:
            waits = [wait for wait in waits if wait["kind"] != WAITS]
        elif kind == "sent":
            names = named(event["text"], own) if event["kind"] == WAITS else set()
            # A Lead told of a third session is not the one waited for; any other receiver still is, whomever it names.
            told = names and any(title_count.is_lead(name) for name in event["to"])
            wait = {"kind": event["kind"], "to": sorted(names if told else names | set(event["to"]))}
            if wait not in waits:
                waits.append(wait)
    return waits


def named(text, own):
    """The other sessions a `ЧЕКАЮ` names: quoted words with a session prefix; other quotes are only words."""
    names = {title_count.bare(name) for name in NAMED_RE.findall(text)}
    return {name for name in names if name != own and name.startswith(PREFIXES)}


# --- The transcript ----------------------------------------------------------------------------------------------

def scan(path):
    """(events oldest first, whole): what was sent and what came after the owner's last message; whole = that message
    was found. Read from the end, so a call's result comes before the call: it holds the event's place until then."""
    events, results, notices = [], {}, {}
    cancelled, stopped, turn = set(), False, False  # of the turn that just ended; turn = its start was passed
    addresses = {}
    whole = False
    lines = title_count._lines_back(path, title_count.READ_LIMIT)
    for raw, _first in lines:
        if b'"user"' not in raw and b'"queued_command"' not in raw and b'"assistant"' not in raw:
            continue
        ids = RESULT_ID_RE.findall(raw)
        if ids:  # parsed only when its call turns out to be of use
            for number in ids:
                place = {"k": "result", "raw": raw, "turn": turn}
                events.append(place)
                results[number.decode("utf-8", "replace")] = place
            continue
        if b'"assistant"' in raw and not any(call in raw for call in CALLS):
            continue
        try:
            entry = json.loads(raw.decode("utf-8"))
        except ValueError:  # includes UnicodeDecodeError
            continue
        if not isinstance(entry, dict) or entry.get("isSidechain"):
            continue
        if entry.get("type") == "assistant":
            content = (entry.get("message") or {}).get("content")
            for part in reversed(content) if isinstance(content, list) else ():
                if not (isinstance(part, dict) and part.get("type") == "tool_use" and part.get("id") in results):
                    continue
                place = results[part["id"]]
                text, failed = result_of(place["raw"], part["id"])
                tool, given = part.get("name"), part.get("input") or {}
                if tool == "AskUserQuestion":
                    said = title_count.result_kind(text)
                    if said == "message" or said == "answered" and not failed:  # he answered: as a message of his
                        whole = True
                        break
                elif failed:
                    continue
                elif tool == "SendMessage":
                    place.update(sent_message(given, text, notices))
                elif tool in message_kinds.SHELLS:
                    place.update(mailbox_call(str(given.get("command") or ""), text))
                elif not place["turn"] and tool == "ScheduleWakeup":
                    if given.get("stop"):
                        stopped = True
                    elif not stopped and text.startswith("Next wakeup"):
                        place["k"] = "timer"
                elif not place["turn"] and tool == "CronDelete":
                    cancelled.add(str(given.get("id")))
                elif not place["turn"] and tool == "CronCreate":
                    made = CRON_ID_RE.match(text)
                    if made and made.group(1) not in cancelled:
                        place["k"] = "timer"
            if whole:
                events = events[:events.index(place)]  # what stands before his answer does not count
                break
            continue
        if title_count.owner_message(entry) is not None:
            whole = True
            break
        turn = turn or starts_turn(entry)
        text = prompt_of(entry)
        if text.startswith(NOTICE):
            for number in MESSAGE_ID_RE.findall(text):  # the newest word on a message stands
                notices.setdefault(number, "not delivered" in text.lower())
        names, address = senders(entry, text)
        if address:
            addresses[address] = names
        if names:
            events.append({"k": "from", "names": names})
    events = [event for event in spread(events) if event["k"] != "result"]
    add_names(events, addresses, lines)
    return events[::-1], whole


def spread(events):
    """One shell call may hold several letters, sent or read: each gets its own place (newest first, as the rest)."""
    for event in events:
        yield from reversed(event["all"]) if event["k"] == "letters" else (event,)


def result_of(raw, number):
    """(text, failed) of a tool result."""
    for part in (json.loads(raw.decode("utf-8")).get("message") or {}).get("content") or []:
        if isinstance(part, dict) and part.get("tool_use_id") == number:
            content = part.get("content")
            return content if isinstance(content, str) else title_count._texts(content), bool(part.get("is_error"))
    return "", True


def sent_message(given, text, notices):
    """The event of a SendMessage with its result, {} when it did not reach another session."""
    try:
        answer = json.JSONDecoder().raw_decode(text.lstrip())[0]
    except ValueError:
        return {}
    to = REF_RE.sub("", str(given.get("to") or "").strip())
    if (not isinstance(answer, dict) or answer.get("success") is not True or "pin" in answer  # a subagent's result
            or "resumedAgentId" in answer or message_kinds.SUBAGENT_ID.match(to) or notices.get(answer.get("msg_id"))):
        return {}
    said = str(answer.get("message") or "")
    message = str(given.get("message") or given.get("content") or "")
    kind = message_kinds.kind_of(message, WAITING + (GOES_ON,))
    if kind is None or UNSENT_RE.search(said):
        return {}
    names = {title_count.bare(to)}
    for found in RECEIVER_RE.findall(said):
        names.add(title_count.bare(found[0] or found[1]))
    return {"k": "sent", "kind": kind, "to": names, "text": message}


def mailbox_call(command, text):
    """The letters a shell call sent (by the echo of each) and, for a `mail read`, the ones it brought."""
    found = []
    if "mail send" in command:
        echoes = list(MAILED_RE.finditer(text))
        for index, echo in enumerate(echoes):
            if echo.group(2) in WAITING + (GOES_ON,):
                end = echoes[index + 1].start() if index + 1 < len(echoes) else len(text)
                letter = text[echo.end():end]
                found.append({"k": "sent", "kind": echo.group(2), "to": {title_count.bare(echo.group(1))},
                              "text": letter if letter.strip() else command})  # the output may be cut to the echo
    if "mail read" in command and letters(text):
        found.append({"k": "from", "names": letters(text)})
    return {"k": "letters", "all": found} if found else {}


def letters(text):
    """The senders of the letters in a mailbox block."""
    if not MAILBOX_RE.search(text):
        return set()
    return {title_count.bare(name) for name in LETTER_RE.findall(text)} - {"?"}


def prompt_of(entry):
    """The text of a prompt, or of a message taken into the running turn."""
    if entry.get("type") == "attachment":
        return title_count._texts((entry.get("attachment") or {}).get("prompt"))
    return title_count._texts((entry.get("message") or {}).get("content"))


def senders(entry, text):
    """(the names and the address a peer message came from, its address): several with letters the watcher brought.
    Empty when the message is no peer's or is a subagent's report."""
    origin = entry.get("origin") or (entry.get("attachment") or {}).get("origin") or {}
    if origin.get("kind") != "peer" or origin.get("handback"):
        return set(), ""
    address = str(origin.get("from") or "")
    tag = PEER_RE.search(text)
    name = title_count.bare(origin.get("name") or (tag.group(1) if tag else ""))
    return ({name, address} | letters(str(origin.get("body") or text))) - {""}, address


def starts_turn(entry):
    """Whether a user entry begins a turn: not a message taken into one, nor a note the host adds inside it (a hook's
    send-back, a skill's text, an image)."""
    if entry.get("type") != "user" or entry.get("isCompactSummary"):
        return False
    return bool(entry.get("turnOrigin") or entry.get("origin") or entry.get("promptSource") or not entry.get("isMeta"))


def add_names(events, addresses, lines):
    """A reply may go to the address a message came from; after a restart its session writes from a new one. So each such
    receiver gets its name too, from a message of that address, read further back when needed."""
    unknown = {}
    for event in events:
        if event["k"] == "sent":
            for address in [name for name in event["to"] if name.startswith("uds:")]:
                if address in addresses:
                    event["to"] |= addresses[address]
                elif len(event["to"]) == 1:
                    unknown.setdefault(address, []).append(event)
    for raw, _first in lines if unknown else ():
        if b'"peer"' not in raw:
            continue
        for address in [known for known in unknown if known.rsplit("\\", 1)[-1].encode() in raw]:
            try:
                entry = json.loads(raw.decode("utf-8"))
            except ValueError:
                continue
            names, found = senders(entry, prompt_of(entry))
            if found == address:
                for event in unknown.pop(address):
                    event["to"] |= names
        if not unknown:
            break
