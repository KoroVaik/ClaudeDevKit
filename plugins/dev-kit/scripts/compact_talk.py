"""The custom compact of a session the owner talks with (docs/features/catch-wasted-work.md, "A compact in a talk").

Three parts. The notice: from the moment a session decides to compact until it happens, the last line of every reply is one
of SOON (a go marker stands) or LATER (its `FILL self:` came, but its own helper or run holds the save) with the size of the
context now (`sized`); the hook `hooks/compact-notice.py` gives the line and asks for it. A Lead's own warning: `lead_lines`. The gate (`wait`): the Watcher stops the session only when his last message is
answered and he had the time to read the reply. The carry-over (`carry`): what was said after the handoff was written goes
into the new chat word for word, answered messages apart from the open ones.
A message that comes between the stop and the load is held by `hooks/autostart-gate.py`: right before the stop the Watcher
turns the marker into a woken one (`stopping`), as if a pause ended (compact_pause.py), and `unstop` takes it back.
Standard library only: hooks import this at every prompt."""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's own folder out
import compact_pause  # noqa: E402
import session_mailbox as mailbox  # noqa: E402
from session_transcripts import last_usage  # noqa: E402

SOON = ("**Кастомний компакт:** за хвилину", "**Custom compact:** in a minute")
LATER = ("**Кастомний компакт:** після цієї роботи", "**Custom compact:** after this work")
NOTICE_RE = re.compile(r"^\*\*(?:Кастомний компакт|Custom compact):\*\* ")
SIZES = (", зайнято {} тис. токенів", ", {}k tokens in use")
SIZE_RE = re.compile(r"(?:, зайнято (\d+) тис\. токенів|, (\d+)k tokens in use)\.?$")
SIZE_SLACK = 50  # thousand tokens the figure of a reply may differ from the size now: it grows within one turn
LEAD_LINES = ("Компакт: {} тис. токенів (30 с)", "Compact: {}k tokens (30 s)")
LEAD_NO_SIZE = ("Компакт: за 30 с", "Compact: in 30 s")
CLOSE_ASK_RE = re.compile(r"Це все, що хотів обговорити\?|Закриваємо\?")  # project-lead's discuss.md and interaction.md
CLOSED_RE = re.compile(r"^\*\*(?:Обговорення закрито|Сесію закрито|Session closed):\*\* ", re.M)
NOT_MERGED_RE = re.compile(r"^\*\*(?:Не злито|Not merged):\*\* [^\n]*$")  # a handed in Manager's whole answer to «Не зливаю»: it still only waits
HANDED_RE = re.compile(r"(?:Готово: Lead зіллє роботу|Done: Lead merges, closes)")  # a Manager's line after its whole ГОТОВО, never after a part
READ_MIN, READ_MAX = mailbox.TALK_AFTER_REPLY, 60  # seconds a reply stays on the screen before the chat is cleared
WORDS_PER_S = 3
FILL = b"FILL self: "
FILL_GO = b"<its file name> --go"  # a Lead's own FILL line says `(no --go)`: it has its own warning line
SETTLED = re.compile(rb"handoff (?:save|refuse|clear)\b")
SERVICE_LINE = re.compile(r"^\$\\color\{\w+\}\{(?:\\small)?\\textsf\{.*\}\}\$$")
REPLY_CHARS = 4000  # of one carried reply
CARRY_CHARS = 12_000  # of the whole text: it goes on a command line, which Windows cuts off at 32,767
GO_S = 30 * 60  # a go older than this did not move its session: the notice would promise a compact that does not come
SURE = 2  # `final` of a reply with a later turn after it; True: the last thing in the transcript, a stop may have cut it
NOTE = "NOTE FROM THE WATCHER: "
OPEN_HEAD = "=== OWNER MESSAGES SENT AFTER THE COMPACT WAS ASKED (the old session may not have answered them; answer them now) ==="
OPEN_HOW = ("The chat was cleared and no longer shows them, so the first text you write after the load, even if it is only a status "
            "line, opens with each of them you still have to answer as a one-line Markdown quote (a long one shortened). If the "
            "answer takes longer, a status line under the quote says that you look for it. Every later text of yours opens with "
            "that quote too, up to and including the answer; before the answer that status line stands under it, and a count "
            "line, if one is due, below. This wins over a no-change line or a count line alone.")
DONE_HEAD = ("=== ALREADY ANSWERED IN THE OLD CHAT (do not answer these again; his words count like the handoff's «Дослівно»; do now what "
             "a reply promised for the new chat; a question to him open in the last reply is asked again in full) ===")


# --- The notice ------------------------------------------------------------------------------------------------------

def last_line(text):
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""


def size(transcript):
    """The context of the session now in thousands of tokens, counted as `dev-kit-sessions fill` does; None when unknown."""
    try:
        usage = last_usage(Path(transcript)) if transcript else None
    except OSError:
        return None
    return round(usage[0] / 1000) if usage else None


def sized(lines, thousands):
    """SOON or LATER with the size, or as they are when it is unknown."""
    return lines if thousands is None else tuple(line + tail.format(thousands) for line, tail in zip(lines, SIZES))


def is_notice(line, lines, thousands):
    """Whether `line` is one of `lines` (SOON or LATER) with about the size now; with the size unknown any or no figure will do."""
    found = SIZE_RE.search(line)
    if (line[:found.start()] if found else line) not in lines:
        return False
    return thousands is None or bool(found) and abs(int(found.group(1) or found.group(2)) - thousands) <= SIZE_SLACK


def lead_lines(thousands):
    """The grey line a Lead warns the owner with 30 seconds before its compact, in Ukrainian and in English."""
    texts = LEAD_NO_SIZE if thousands is None else tuple(line.format(thousands) for line in LEAD_LINES)
    return tuple("$\\color{5F6875}{\\small\\textsf{" + text + "}}$" for text in texts)


def text_end(text):
    """What a reply says of the end of its talk: 'asked' (its one question is whether the talk ends), 'closed' (the talk or a
    Manager's task is over and only the Lead's merge is ahead), 'same' (it says nothing new: a service line, why the merge waits, or the count line
    of the one question above), '' (the talk goes on)."""
    from unchanged_line import question_count
    if not hasattr(question_count, "shown"):  # no agent-kit
        return ""
    text = without_notice(text)
    if CLOSED_RE.search(question_count.old_form(text)) or HANDED_RE.search(text):
        return "closed"
    questions = question_count.shown(text)[0]
    count = question_count.count_line(text)
    if any(CLOSE_ASK_RE.search(question) for question in questions):
        return "asked" if len(questions) == 1 and (count is None or count.n == 1) else ""
    if count is not None:
        return "same" if count.n == 1 and not questions else ""
    return "same" if not text or text == "No response requested." or question_count.is_service(text) or NOT_MERGED_RE.match(text) else ""


def ended(rows):
    """'asked', 'closed' or '' for a chat whose transcript entries come newest first: nothing is worth a compact once the talk
    waits only for his «так» to its end, or for the Lead's merge. A message of his after that, or an order of the Lead, opens it again."""
    for entry in rows:
        if entry.get("isSidechain"):
            continue
        if entry.get("type") == "assistant":
            state = text_end(mailbox._reply_text(entry))
            if state != "same":
                return state
        elif mailbox._owner_text(entry) or not mailbox._has(entry, "tool_result") and any(
                "Не зливаю" not in rest[:40] for rest in json.dumps(entry, ensure_ascii=False).split("ВКАЗІВКА - ")[1:]):
            return ""
    return ""


def without_notice(text):
    return "\n".join(line for line in str(text or "").splitlines() if not NOTICE_RE.match(line.strip())).strip()


def go_marker(session, folder=None):
    """(path, data) of the go marker of this session that waits for its move, else None. Not a Lead's (`handoff.json`): it
    has its own warning line."""
    if not session:
        return None
    return compact_pause.latest(folder, lambda path, data: path.stem != "handoff" and data.get("go") is True and not compact_pause.state_of(data) and (
        data.get("session") == session or path.stem == f"handoff-{session}"))


def asked(transcript):
    """Whether this chat got the `FILL self:` line of a talk session and has not saved or refused its handoff since."""
    try:
        with open(transcript, "rb") as handle:
            rows = handle.read()
    except OSError:
        return False
    at = rows.rfind(FILL)
    while at >= 0:
        start, end = rows.rfind(b"\n", 0, at) + 1, rows.find(b"\n", at)
        row = rows[start:end if end >= 0 else len(rows)]
        # Only a message to the session: its own texts, tool results and hook notes may quote the line.
        if (b'"type":"user"' in row or b'"type": "user"' in row) and b"tool_result" not in row and b"Watcher:" in row and FILL_GO in row:
            return not any(b"tool_use" in line and SETTLED.search(line) for line in rows[at:].splitlines())
        at = rows.rfind(FILL, 0, start) if start else -1
    return False


def due(session, transcript, folder=None):
    """The lines one of which ends this session's replies now (SOON or LATER), or None."""
    marker = go_marker(session, folder)
    if marker:
        late = time.time() - compact_pause.number(marker[1].get("go_at")) > GO_S
        return SOON if compact_pause.watcher_ready() and not late else None  # with no Watcher no move comes
    return LATER if transcript and asked(transcript) else None


# --- What was said ---------------------------------------------------------------------------------------------------

def said(rows):
    """[(epoch, 'owner' or 'reply', text, final)] oldest first, of transcript entries newest first. A reply is final when
    its turn ended with it."""
    found, later = [], None
    for entry in rows:
        if entry.get("isSidechain"):
            continue
        owner = mailbox._owner_text(entry)
        if entry.get("type") == "attachment" and not owner:
            continue
        if entry.get("type") == "user" and mailbox._content_text((entry.get("message") or {}).get("content")).startswith(mailbox.INTERRUPTED):
            found.append((mailbox.epoch(entry.get("timestamp")) or 0.0, "reply", "", SURE))  # he stopped the turn: no answer comes
        elif owner:
            found.append((mailbox.epoch(entry.get("timestamp")) or 0.0, "owner", owner, True))
        elif entry.get("type") == "assistant":
            text = mailbox._reply_text(entry)
            ends = later is None or (later.get("type") in ("user", "attachment") and not mailbox._has(later, "tool_result"))
            if text and text != "No response requested.":
                found.append((mailbox.epoch(entry.get("timestamp")) or 0.0, "reply", text,
                              ends and not mailbox._has(entry, "tool_use") and (SURE if later is not None else True)))
        later = entry
    return found[::-1]


def read_seconds(text):
    """How long he reads a reply: 0 for one of only the notice, a pause line and grey lines."""
    lines = [line.strip() for line in without_notice(text).splitlines()]
    words = sum(len(re.findall(r"\w+", line)) for line in lines
                if not SERVICE_LINE.match(line) and not line.startswith(("**Пауза:**", "**Pause:**")))
    return min(max(words / WORDS_PER_S, READ_MIN), READ_MAX) if words else 0


def wait(rows, at):
    """(seconds, why) the move still waits: 'unanswered' his last message has no answer yet, 'reading' he reads the reply;
    (0, '') when it may go."""
    talk = said(rows)
    asked_at = max((when for when, who, _text, _final in talk if who == "owner"), default=None)
    if asked_at is None or at - asked_at >= mailbox.TALK_OWNER_MINUTES * 60:
        return 0, ""
    replies = [(when, text) for when, who, text, final in talk if who == "reply" and final and when >= asked_at]
    if not replies:
        return mailbox.TALK_AFTER_REPLY, "unanswered"
    left = max(when + read_seconds(text) - at for when, text in replies)
    return (left, "reading") if left > 0 else (0, "")


def carry(rows, since, cut=False):
    """What was said after `since`, as the text the load prompt brings, '' when nothing is to be carried. `cut`: the stop
    broke a running turn, so the last message may have no whole answer."""
    groups = []  # [[owner texts], [reply texts], the last text of an unfinished turn]
    for when, who, text, final in said(rows):
        if when < since:
            continue
        if who == "owner":
            if not groups or groups[-1][1]:
                groups.append([[], [], ""])
            groups[-1][0].append(text)
        else:
            if not groups:
                groups.append([[], [], ""])
            if (final == SURE or final and not cut) and without_notice(text):
                groups[-1][1].append(without_notice(text))
            groups[-1][2] = without_notice(text)
    if not any(group[0] for group in groups) and not (cut and groups and groups[-1][2]):
        return ""
    last = groups[-1]
    open_group = last if not last[1] else None
    done = [group for group in groups if group[0] and group is not open_group]
    out = [NOTE + ("this move was forced while the old session was still working, so the handoff file may miss what follows. It is "
                   "given verbatim." if cut else
                   "the talk went on after the handoff file was written, so the file may miss what follows. It is given verbatim.")]
    if done:
        out.append(DONE_HEAD)
        for group in done:
            out += [f"--- owner message ---\n{text}" for text in group[0]]
            out.append("--- reply he got ---\n" + "\n".join(group[1])[-REPLY_CHARS:])
    if open_group and open_group[0]:
        out += [OPEN_HEAD, OPEN_HOW] + [f"--- owner message ---\n{text}" for text in open_group[0]]
    if open_group and open_group[2]:
        out.append("=== LAST REPLY OF THE OLD SESSION AFTER THAT (may be cut off by the stop) ===\n" + open_group[2][-REPLY_CHARS:])
    return "\n".join(out)


# --- The marker right before the stop ----------------------------------------------------------------------------------

def stopping(data, session, name, now=None):
    """The marker's data once the move begins: messages to the session are held from now on and answered in the new chat.
    A marker already woken (a pause ended) stays as it is."""
    if compact_pause.state_of(data):
        return data
    now = time.time() if now is None else now
    out = dict(data)
    out.update(go=True, go_at=data.get("go_at") or now, woken=now, paused_at=now, session=session, name=name,
               before={key: data.get(key) for key in ("go", "go_at", "session", "name")})
    return out


def unstopped(data):
    """The marker's data as it was before `stopping`."""
    before = data.get("before")
    if not isinstance(before, dict):
        return data
    out = {key: value for key, value in data.items() if key not in ("woken", "paused_at", "before", *before)}
    out.update({key: value for key, value in before.items() if value is not None})
    return out


def began(data):
    """Whether the move of this marker began with `stopping`, not with the end of a pause."""
    return isinstance((data or {}).get("before"), dict)
