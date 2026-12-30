"""The two saving modes for the weekly limit (docs/features/save-the-weekly-limit.md), commands of `dev-kit-autostart`:

    dev-kit-autostart save [--until "YYYY-MM-DD HH:MM"] [--dry-run]       the saving mode, by the owner's word
    dev-kit-autostart super [--keep "<session>"]... [--drop "<session>"]... [--until ..] [--dry-run]
    dev-kit-autostart super --no                                          he said no to the request
    dev-kit-autostart helpers <N>                                         his yes to more helpers at once than HELPERS
    dev-kit-autostart leads                                               his yes to restart the leads in the saving mode
    dev-kit-autostart finish (--text-file <file> | --text <letter>)       super mode: a talk ends with no lead
    dev-kit-autostart tick                                                the Watcher, every few minutes: no Claude turn

The mode is one more field of the owner's stop file (autostart.py, `mode`), so each starter's own look at it holds here too.

`tick` reads the weekly limit from the store of records (`read_limit`): per cent left divided by the days to the reset. At most
SAVING_RATE a day it switches the saving mode on until the reset, with a push. At most SUPER_RATE it asks the owner for the
super mode: a push whose chat text holds the list of sessions that would stay (`proposal`), at most once in ASK_AGAIN_S;
the gate hook tells the lead he answers in which command to run (`request_note`). What he switched off stays off until the
reset. It also proves the mode (`prove`): soon after a switch and once a day, that no turn ran the mode does not let run.

State: `<root>/saving-modes.json` = {"week": <reset epoch>, "off": he switched the saving mode off, "asked": epoch, "answer":
"yes"|"no"|"", "proved": epoch, "proof_since": <the `since` of that mode>}; `<root>/saving-helpers.json` = {session:
{"limit", "until", "mode", "ids"}}; `<root>/autostart-finish.json`: the talks `finish` ended, for the Watcher, which closes them.
Pushes go through the Watcher's `push-queue` with "saving": true (they pass the mode) and "detail" (a text for that chat).
For tests: env AUTOSTART_READING = "<per cent used>,<reset epoch>" in place of the store.
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import autostart
import session_titles

COMMANDS = ("save", "super", "helpers", "leads", "finish", "tick")
SAVING_RATE, SUPER_RATE = 4.5, 1.5  # per cent of the weekly limit left per day to its reset (owner, 2026-12-29)
READING_AGE_S = 3600  # a session reports the per cent of its own last call: the highest of the last hour counts
ASK_AGAIN_S = 24 * 3600
PUSH_LIVES_S = 20 * 3600
PROOF_AFTER_S, PROOF_AGAIN_S = 900, 24 * 3600
TALKED_S = 24 * 3600  # a session he wrote to this lately is proposed to stay
HELPERS = {autostart.SAVING: 5, autostart.SUPER: 2}  # at once, with no question (owner, 2026-12-30 and 2026-12-29)
HELPERS_YES_S = 2 * 3600
HELPER_LIVES_S = 3 * 3600
MEMO, HELPERS_FILE, FINISH_FILE = "saving-modes.json", "saving-helpers.json", "autostart-finish.json"
LOG_FILE = "saving-modes.log"
NOTICE_ID = re.compile(r"<tool-use-id>\s*([^<\s]+)")
CREATE_NO_WINDOW = 0x08000000

LARGE = ("Large work (code in several files, or code with new tests and docs) waits for one yes/no first: ask "
         "«**<Тема>:** <робота і її розмір>, інакше після скидання ліміту. Почати зараз?»; on a no put it in BACKLOG.md. No question only "
         "when his words say now or urgent: a plain «так» or «роби» does not (you ask when, not whether). ")
ASK_HELPERS = ("Up to {helpers} helpers at once in this session need no question; before more, or a workflow, ask the owner{through}, "
               "then run `dev-kit-autostart helpers <N>`. ")
LEAD_NOTE = ("Saving mode{until}: the weekly limit runs low. Work goes on as always, but start nothing by yourself except what a "
             "Watcher line or a session's letter asks of you (a critical retro item too): no next backlog item, routine retro, docs run or "
             "extra check. " + LARGE + ASK_HELPERS + "Write to another session only what its work stands on; any other letter wakes nobody.")
THROUGH = " (a Manager or another session he does not talk in: through its Lead, which passes the question on to him and never says yes itself)"
OTHER_NOTE = "Saving mode{until}: the weekly limit runs low. " + ASK_HELPERS.strip()
WORK_NOTE = ("Saving mode{until}: the weekly limit runs low. " + ASK_HELPERS + "Work goes on as always, and letters that work stands on go as always "
             "(ГОТОВО, ЗАКРИТО, a question, «ДО ВІДОМА - Частина готова»). Send no progress, waiting or other ДО ВІДОМА letters: they wake "
             "nobody. His own ask to write to a session goes as «ДОРУЧЕННЯ - На прохання власника: ...» and wakes it at once: never refuse it.")
TALK_NOTE = " " + LARGE.strip()
SUPER_NOTE = ("Super saving mode{until}: almost nothing is left of the weekly limit, and only the sessions he kept are open. Do what he "
              "asks in this chat, in as few calls as you can. " + LARGE + "Never write to or wake another session but on his ask (open "
              "with «ДОРУЧЕННЯ - На прохання власника:»). A new session only after his yes to one question that names how many, the "
              "model, the reasoning and why not in this chat; then add `--approved \"<his words>\"` to your usual `pc-memory session` command "
              "(PC Service: a session he asks you for has his yes already, start it as your rules say). "
              + ASK_HELPERS + "On his «увімкни» run `dev-kit-autostart start`.")
CLOSE_TALK = ("Super saving mode: a script ends this talk, not the lead. Commit your work, write this same letter to a file and "
              "run `dev-kit-autostart finish --text-file <file>` (Bash tool) in place of this message. Then end the turn with "
              "«**Обговорення закрито:** усе вже в main» when it says MERGED, or «**Обговорення закрито:** гілка чекає кінця режиму» on NOT MERGED.")
NO_LETTER = ("Super saving mode: another session is never written to without the owner's own ask. On his ask open the text with "
             "«ДОРУЧЕННЯ - На прохання власника: ...»; else go on without it and send it no other way.")
REQUEST_NOTE = ("A request to the owner is open: «Увімкнути суперекономію?» (sent {when}; it would keep: {keep}). If this message "
                "answers it: on a yes run `dev-kit-autostart super` (Bash tool) with one --keep \"<session>\" per session of that list or "
                "of his answer and one --drop \"<session>\" per session he removes, and tell him in one line what stayed open; on a no run `dev-kit-autostart super --no`. "
                "If it is about something else, ignore this note.")


# --- State ------------------------------------------------------------------------------------------------------------

def read_json(name, empty):
    try:
        data = json.loads((autostart.root() / name).read_text(encoding="utf-8-sig"))
        return data if isinstance(data, type(empty)) else empty
    except (OSError, ValueError):
        return empty


def write_json(name, data):
    folder = autostart.root()
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder / f"{name}.{os.getpid()}.tmp"
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    autostart.compact_pause.retry(lambda: os.replace(temp, folder / name))


def memo_of(week):
    """The memo of the limit week that ends at `week`; a new week starts a new one."""
    memo = read_json(MEMO, {})
    return memo if week and abs(float(memo.get("week") or 0) - week) < 3600 else {"week": week}


def update_memo(week=0, **fields):
    """Change only these fields of the memo as it stands now: the owner's word may have come since the caller read it."""
    with autostart.held_lock(autostart.root()):
        memo = memo_of(week) if week else read_json(MEMO, {})
        write_json(MEMO, {**memo, **fields})


def note_off():
    """The owner switched it all back on: a saving mode does not come back by itself before the reset."""
    stop, limit = autostart.current(), read_limit()
    if stop and stop["mode"] != autostart.FULL:
        update_memo(limit[1] if limit else stop["until"], off=True, answer="no")


def read_limit(now=None):
    """(per cent of the weekly limit left, epoch of its reset), or None when no reading of this week is known."""
    now = time.time() if now is None else now
    given = os.environ.get("AUTOSTART_READING")
    if given:
        used, reset = given.split(",")
        return (100 - float(used), float(reset)) if float(reset) > now else None
    if os.environ.get("AUTOSTART_CLAUDE_DIR"):
        return None
    sys.path.insert(0, str(Path(__file__).resolve().parent / "records"))
    try:
        import db
        with contextlib.closing(db.connect_read()) as store:
            week = "FROM usage_readings WHERE week_pct IS NOT NULL AND week_resets > ?"
            last = store.execute(f"SELECT MAX(ts) {week}", (now,)).fetchone()[0]
            if not last:
                return None
            start = datetime.fromtimestamp(autostart.epoch(last) - READING_AGE_S, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
            row = store.execute(f"SELECT MAX(week_pct), MAX(week_resets) {week} AND ts >= ?", (now, start)).fetchone()
            return 100 - float(row[0]), float(row[1])
    except Exception:  # no store, or one of another version: no mode switches by itself
        return None


def rate_of(limit, now):
    return limit[0] / max((limit[1] - now) / 86400, 1e-6)


def day_text(epoch_s):
    days = ("понеділка", "вівторка", "середи", "четверга", "п'ятниці", "суботи", "неділі")
    at = datetime.fromtimestamp(epoch_s)
    return f"{days[at.weekday()]} {at:%H:%M}"


# --- Sessions ---------------------------------------------------------------------------------------------------------

def live():
    """The live background sessions with a name: [{"name", "id", "short"}]."""
    import sessions
    try:
        listed = sessions.agents_list()
    except RuntimeError:
        return []
    return [{"name": str(a["name"]), "id": str(a.get("sessionId") or ""), "short": str(a.get("id") or "")}
            for a in listed if a.get("pid") and a.get("kind") == "background" and a.get("name")]


def last_words(session_id):
    """Epoch of the owner's last own message in the session, 0 when none is found in its last 4 MB."""
    import sessions
    path = sessions.find_transcript(session_id) if session_id else None
    if not path:
        return 0.0
    try:
        with open(path, "rb") as handle:
            handle.seek(0, 2)
            handle.seek(max(0, handle.tell() - 4_000_000))
            lines = handle.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return 0.0
    for line in reversed(lines):
        if '"turnOrigin"' not in line or '"human"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        text = autostart.prompt_text(entry)
        if (entry.get("type") == "user" and entry.get("turnOrigin") == "human" and not entry.get("isSidechain") and text
                and not autostart.SCRIPT_PROMPT.match(text)):
            return autostart.epoch(entry.get("timestamp"))
    return 0.0


def proposal(now, listed=None):
    """The names of the live sessions the super mode would keep: his talks he wrote to in the last day."""
    started = autostart.started_names()
    return [s["name"] for s in (live() if listed is None else listed)
            if (s["name"].startswith(session_titles.TALK_PREFIXES) or s["name"] in started) and now - last_words(s["id"]) < TALKED_S]


def own_name(listed):
    me = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    return next((s["name"] for s in listed if me and s["id"] == me), "")


def in_app_chat():
    """Whether this command runs in a live session that is no background one, such as PC Service: no mode closes it."""
    import sessions
    me = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    try:
        return any(me and a.get("sessionId") == me and a.get("pid") and a.get("kind") != "background" for a in sessions.agents_list())
    except RuntimeError:
        return False


def named(given, names):
    """The one of `names` the owner's word means: the exact name, else the only one that holds it; else None."""
    bare = session_titles.bare(given)
    if bare in names:
        return bare
    found = [n for n in names if bare.casefold() in n.casefold()] if bare else []
    return found[0] if len(found) == 1 else None


# --- The switches -----------------------------------------------------------------------------------------------------

def push(push_id, text, now, detail=""):
    folder = autostart.root() / "push-queue"
    folder.mkdir(parents=True, exist_ok=True)
    row = {"id": push_id, "text": text, "at": now, "expires": now + PUSH_LIVES_S, "saving": True}
    if detail:
        row["detail"] = detail
    temp = folder / f"{push_id}.{os.getpid()}.tmp"
    temp.write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, folder / f"{push_id}--1.json")


def switch(mode, until, keep, now):
    old = autostart.current(now) or {}
    said = {"restarts": old["restarts"]} if mode == autostart.SAVING == old.get("mode") and old.get("restarts") else {}
    autostart.write({"since": now, "until": until, "keep": keep, "mode": mode, **said}, autostart.root())


def end_of(until, now, out):
    """The end of a mode: his own time, else the weekly reset; None (told) when neither is known."""
    try:
        if until:
            return autostart.parse_until(until, now)
    except ValueError as error:
        print(f"dev-kit-autostart: --until: {error}", file=sys.stderr)
        return None
    limit = read_limit(now)
    if limit:
        return limit[1]
    print("dev-kit-autostart: the time of the weekly reset is not known: give --until \"YYYY-MM-DD HH:MM\"", file=sys.stderr)
    return None


def do_save(until, dry, out, now=None):
    now = time.time() if now is None else now
    end = end_of(until, now, out)
    if end is None:
        return 2
    if dry:
        print("ПРОБА, нічого не змінено. Було б:", file=out)
        stop = {"since": now, "until": end, "keep": [], "mode": autostart.SAVING}
    else:
        switch(autostart.SAVING, end, [], now)
        update_memo((read_limit(now) or (0, end))[1], off=False)
        stop = autostart.current(now)
    for problem in autostart.show_list(stop, out):
        print(f"ПРОБЛЕМА: {problem}", file=out)
    return 0


def do_super(keep, drop, until, dry, out, now=None):
    now = time.time() if now is None else now
    end = end_of(until, now, out)
    if end is None:
        return 2
    listed, old = live(), autostart.current(now)
    names = [s["name"] for s in listed]
    if not names:
        print("dev-kit-autostart: the session list could not be read: nothing switched", file=sys.stderr)
        return 1
    wanted = {word: named(word, names) for word in keep + drop}
    unknown = [word for word, name in wanted.items() if not name]
    if unknown:  # a misread name would close the very session he wants
        print(f"Немає однієї відкритої сесії з назвою: {', '.join(unknown)}. Відкриті: {', '.join(names)}", file=out)
        return 2
    first = old["keep"] if old and old["mode"] == autostart.SUPER else proposal(now, listed)
    dropped = {wanted[word] for word in drop}
    chosen = [n for n in dict.fromkeys(first + [wanted[word] for word in keep]) if n not in dropped]
    if not chosen:
        chosen = [own_name(listed)] if own_name(listed) else []
    if not chosen and not in_app_chat():
        print("dev-kit-autostart: no session would stay open: name one with --keep", file=sys.stderr)
        return 2
    if dry:
        print("ПРОБА, нічого не змінено. Було б:", file=out)
    else:
        same = old and old["mode"] == autostart.SUPER  # a changed list: what he opened since the switch is still newer than it
        switch(autostart.SUPER, end, chosen, old["since"] if same else now)
        update_memo((read_limit(now) or (0, end))[1], off=False, answer="yes")
    print(f"РЕЖИМ СУПЕРЕКОНОМІЇ до {autostart.clock(end)}", file=out)
    print(f"Лишаються відкритими: {', '.join(chosen) or 'лише ця розмова'}", file=out)
    rest = [n for n in dict.fromkeys(names) if n not in chosen]
    print(f"Закриються за кілька хвилин, після компакту: {', '.join(rest) or 'жодної'}", file=out)
    print("Після скидання ліміту вони повернуться самі. Лишити ще одну: dev-kit-autostart keep \"<сесія>\"", file=out)
    return 0


def keep_one(name, stop, out, new=False):
    """`keep` in the super mode: one more session stays; the Watcher brings a closed one back."""
    names = [s["name"] for s in live()] + [str(r.get("name")) for r in autostart.closed_sessions()] + list(stop["keep"])
    found = session_titles.bare(name) if new else named(name, list(dict.fromkeys(names)))
    if not found:
        print(f"Немає однієї сесії з назвою «{name}»", file=out)
        return 2
    autostart.write({**stop, "keep": list(dict.fromkeys(stop["keep"] + [found]))}, autostart.root())
    print(f"Лишаються відкритими: {', '.join(autostart.current()['keep'])}", file=out)
    return 0


def do_no(out, now=None):
    now = time.time() if now is None else now
    limit = read_limit(now)
    update_memo(limit[1] if limit else 0, answer="no")
    print("Лишається режим економії. Запит буде ще раз не раніше ніж за добу.", file=out)
    return 0


def do_tick(out, now=None):
    """The Watcher's look: switches the saving mode on, asks for the super one, proves the mode that stands."""
    now = time.time() if now is None else now
    stop, limit = autostart.current(now), read_limit(now)
    if stop and stop["mode"] == autostart.FULL:
        return 0
    if limit:
        memo, rate, left = memo_of(limit[1]), rate_of(limit, now), f"{limit[0]:.0f}%"
        turned_on = rate <= SAVING_RATE and not stop and not memo.get("off")
        if turned_on:
            switch(autostart.SAVING, limit[1], [], now)
            stop = autostart.current(now)
            print(f"SAVING on ({left} left, {rate:.1f} a day)", file=out)
        asks = (rate <= SUPER_RATE and not (stop and stop["mode"] == autostart.SUPER)
                and now - float(memo.get("asked") or 0) >= ASK_AGAIN_S)
        if asks:
            keep = proposal(now)
            update_memo(limit[1], asked=now, answer="", keep=keep)
            push(f"super-ask-{int(now)}", f"Лишилось {left} тижневого ліміту до {day_text(limit[1])}. Увімкнути суперекономію?",
                 now, request_text(limit, keep, now))
            print(f"SUPER asked ({left} left, {rate:.1f} a day)", file=out)
        elif turned_on:
            push(f"saving-on-{int(limit[1])}", f"Режим економії ввімкнено: лишилось {left} тижневого ліміту до {day_text(limit[1])}. "
                 "Вимкнути: напиши керівнику «увімкни все».", now)
    if stop:
        prove(stop, now, out)
    return 0


def request_text(limit, keep, now):
    """The chat text under the push, where he answers: a question in the owner's form."""
    listed = [s["name"] for s in live()]
    rest = len([n for n in listed if n not in keep])
    stay = ", ".join(f"«{n}»" for n in keep) or "тільки ця розмова"
    return "\n".join([
        f"**Ліміт:** лишилось {limit[0]:.0f}% до {day_text(limit[1])}. У суперекономії все автоматичне вимкнено, а відкриті "
        "лише сесії зі списку.", "",
        f"**Лишаться:** {stay}. Закриються інші ({rest}), після скидання вони повернуться самі.", "",
        "$\\color{D9A05B}{\\bullet}$ **Суперекономія:** інакше ліміт скінчиться до скидання; сесію зі списку можна додати чи прибрати. "
        "Увімкнути з цим списком?"])


# --- The notes of the gate hook ---------------------------------------------------------------------------------------

def note_of(name, stop, now=None):
    """What the mode tells a session with the owner's message, or ""."""
    own = session_titles.bare(name)
    until = f" until {autostart.clock(stop['until'])}" if stop["until"] else ""
    if stop["mode"] == autostart.SUPER:
        return SUPER_NOTE.format(until=until, helpers=HELPERS[autostart.SUPER], through="")
    given = {"until": until, "helpers": HELPERS[autostart.SAVING], "through": THROUGH}
    if own.startswith(session_titles.LEAD_PREFIXES):
        return "\n\n".join(t for t in (LEAD_NOTE.format(**given), request_note(now)) if t)
    if own.startswith(session_titles.TALK_PREFIXES):
        return WORK_NOTE.format(**given) + TALK_NOTE
    if own.startswith(session_titles.MANAGER_PREFIXES):
        return WORK_NOTE.format(**given)
    return "\n\n".join(t for t in (OTHER_NOTE.format(**given), request_note(now)) if t)  # PC Service, whose session has a system name, or one he started himself


def request_note(now=None):
    """What to do with his answer to the open request for the super mode, "" when none is open."""
    now = time.time() if now is None else now
    memo = read_json(MEMO, {})
    asked = float(memo.get("asked") or 0)
    if not asked or memo.get("answer") or now - asked > ASK_AGAIN_S or float(memo.get("week") or 0) <= now:
        return ""
    return REQUEST_NOTE.format(when=datetime.fromtimestamp(asked).strftime("%H:%M"), keep=", ".join(memo.get("keep") or []) or "this chat")


def letter_problem(message):
    """In the super mode, why this SendMessage is refused, else None."""
    if autostart.mode() != autostart.SUPER or autostart.cannot_wait(message, autostart.SUPER) == "owner":
        return None
    return CLOSE_TALK if message.lstrip().startswith("ЗАКРИТО") else NO_LETTER


# --- Helpers ----------------------------------------------------------------------------------------------------------

def over(ids, transcript):
    """Of the launches `ids`, those that ended: a finish notice, or a result that is no «launched» one."""
    ended = set()
    try:
        lines = open(transcript, encoding="utf-8", errors="replace")
    except OSError:
        return ended
    with lines:
        for line in lines:
            if "tool-use-id" in line:
                ended.update(set(NOTICE_ID.findall(line)) & ids)
            if '"tool_result"' not in line or not any(i in line for i in ids):
                continue
            with contextlib.suppress(ValueError, AttributeError):
                for block in (json.loads(line).get("message") or {}).get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("tool_use_id") in ids:
                        if block.get("is_error") or "async agent launched" not in json.dumps(block.get("content")).lower():
                            ended.add(block["tool_use_id"])
    return ended


def helper_problem(call, now=None):
    """In a saving mode, why this launch of a helper is refused, else None; a launch that goes is counted."""
    now = time.time() if now is None else now
    mode = autostart.mode(now)
    if mode not in HELPERS:
        return None
    free = HELPERS[mode]
    session, own_id = str(call.get("session_id") or ""), str(call.get("tool_use_id") or now)
    with autostart.held_lock(autostart.root()):
        rows = read_json(HELPERS_FILE, {})
        row = rows.get(session) or {}
        yes = float(row.get("until") or 0) > now and row.get("mode") == mode  # his yes counts in the mode it was given in
        limit = max(free, int(row.get("limit") or 0)) if yes else free
        ids = {i: at for i, at in (row.get("ids") or {}).items() if now - at < HELPER_LIVES_S}
        ended = over(set(ids), str(call.get("transcript_path") or ""))
        ids = {i: at for i, at in ids.items() if i not in ended}
        many = call.get("tool_name") == "Workflow"  # it starts helpers of its own, how many is not known
        refused = not yes if many else len(ids) >= limit
        if not refused and not many:
            ids[own_id] = now
        rows[session] = {**row, "ids": ids}
        write_json(HELPERS_FILE, {s: r for s, r in rows.items() if r.get("ids") or float(r.get("until") or 0) > now})
    if not refused:
        return None
    return (f"{'Super saving' if mode == autostart.SUPER else 'Saving'} mode: at most {limit} helpers at once with no question, and no workflow. Wait until one ends, or "
            f"ask the owner{'' if mode == autostart.SUPER else THROUGH} (how many, the model, why at once) and after his yes run `dev-kit-autostart helpers <N>`.")


def do_helpers(count, out, now=None):
    now = time.time() if now is None else now
    session = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    if not session or count < 1:
        print("dev-kit-autostart: run it in the session that starts the helpers, with their number", file=sys.stderr)
        return 2
    with autostart.held_lock(autostart.root()):
        rows = read_json(HELPERS_FILE, {})
        rows[session] = {**(rows.get(session) or {}), "limit": count, "until": now + HELPERS_YES_S, "mode": autostart.mode(now)}
        write_json(HELPERS_FILE, rows)
    print(f"Up to {count} helpers at once in this session until {autostart.clock(now + HELPERS_YES_S)}", file=out)
    return 0


def do_leads(out, now=None):
    """His yes: the Watcher restarts the leads for the critical releases it asked about, and `restart-leads.ps1` works."""
    now = time.time() if now is None else now
    stop = autostart.current(now)
    if not stop or stop["mode"] != autostart.SAVING:
        print("Режиму економії немає: дозвіл на перезапуск не потрібен." if not stop else
              "Дозвіл діє лише в режимі економії: зараз керівники закриті або зупинені.", file=out)
        return 1
    autostart.write({**stop, "restarts": now}, autostart.root())
    print("Дозвіл записано: Watcher перезапустить керівників за кілька хвилин, кожного, щойно він вільний.", file=out)
    return 0


# --- The end of a talk with no lead -----------------------------------------------------------------------------------

def git(folder, *args):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=120, creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    return done.returncode, (done.stdout + done.stderr).strip()


def merge(folder):
    """Merge the branch of the worktree `folder` into the trunk of its main checkout: (merged, words for the lead). Nothing is
    pushed, and the lead's own checks are never skipped: a branch that deletes or renames a file waits for it."""
    branch = git(folder, "rev-parse", "--abbrev-ref", "HEAD")[1]
    listed = git(folder, "worktree", "list", "--porcelain")[1]
    main = re.search(r"^worktree (.+)$", listed, re.M)
    if not main or branch in ("main", "master"):
        return True, "власної гілки немає"
    if branch == "HEAD":
        return False, f"коміт {git(folder, 'rev-parse', 'HEAD')[1][:12]} не злито: він не на гілці"
    main = main.group(1)
    trunk = git(main, "rev-parse", "--abbrev-ref", "HEAD")[1]
    if trunk not in ("main", "master"):
        return False, f"гілку {branch} не злито: головна копія стоїть на {trunk}"
    if git(folder, "merge-base", "--is-ancestor", branch, trunk)[0] == 0:
        return True, f"гілка {branch} вже в {trunk}"
    if re.search(r"^[DR]", git(folder, "diff", "--name-status", "-M", f"{trunk}...{branch}")[1], re.M):
        return False, f"гілку {branch} не злито: вона видаляє або перейменовує файли"
    if git(folder, "merge", "--no-edit", trunk)[0] != 0:
        git(folder, "merge", "--abort")
        return False, f"гілку {branch} не злито: конфлікт із {trunk}"
    code, said = git(main, "merge", "--ff-only", branch)
    if code:
        return False, f"гілку {branch} не злито: {' '.join(said.split())[:200]}"
    return True, f"гілку {branch} злито в {trunk} скриптом, не запушено"


def do_finish(text, out, now=None):
    now = time.time() if now is None else now
    if autostart.mode(now) != autostart.SUPER:
        print("Not the super saving mode: send your ЗАКРИТО to the lead with SendMessage.", file=out)
        return 2
    if not text.lstrip().startswith("ЗАКРИТО"):
        print("The letter must start with «ЗАКРИТО - »", file=out)
        return 2
    me = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    own = next((s for s in live() if me and s["id"] == me), None)
    if not own:
        print("This session is not in the list of live background sessions: nothing done.", file=out)
        return 1
    folder = git(os.getcwd(), "rev-parse", "--show-toplevel")
    merged, words = True, "репозиторію немає"
    if folder[0] == 0:
        if git(folder[1], "status", "--porcelain", "--untracked-files=no")[1]:
            print("Uncommitted changes: commit them first, then run this again.", file=out)
            return 2
        merged, words = merge(folder[1])
    letter = f"{text.strip()}\nРежим суперекономії, чат закрито скриптом: {words}. Лишилось керівнику: " + (
        "перевірка злитого, пуш за правилами, прибрати гілку." if merged else "злити гілку і прибрати її.")
    posted = post_letter(folder[1] if folder[0] == 0 else os.getcwd(), own["name"], letter)
    with autostart.held_lock(autostart.root()):
        rows = [r for r in read_json(FINISH_FILE, []) if r.get("id") != me]
        write_json(FINISH_FILE, rows + [{"id": me, "short": own["short"], "name": own["name"], "at": now,
                                         "project": folder[1] if folder[0] == 0 else os.getcwd()}])
        stop = autostart.current(now)
        if stop and stop["mode"] == autostart.SUPER:
            autostart.write({**stop, "keep": [n for n in stop["keep"] if n != own["name"]]}, autostart.root())
    print(f"{'MERGED' if merged else 'NOT MERGED'}: {words}", file=out)
    print("The letter waits for the lead until the mode ends." if posted else "NO LETTER: no lead of this project is known; tell the owner.", file=out)
    print("The Watcher closes this chat within about 2 minutes after your turn ends.", file=out)
    return 0


def post_letter(folder, sender, text):
    """Leave the letter in the mailbox of the project's lead, which gets it after the mode."""
    main = re.search(r"^worktree (.+)$", git(folder, "worktree", "list", "--porcelain")[1], re.M)
    main = os.path.normcase(os.path.abspath(main.group(1) if main else folder))
    lead = next((n for n, path in autostart.lead_paths().items() if os.path.normcase(os.path.abspath(path)) == main), "")
    if not lead:
        return False
    done = subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).with_name("sessions.py")), "--project", folder, "mail",
                           "post", "--to", lead, "--from", sender, "--text", text], capture_output=True, timeout=120,
                          creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    return done.returncode == 0


# --- The proof --------------------------------------------------------------------------------------------------------

def prove(stop, now, out):
    """Soon after a switch and once a day: names to the owner every turn that ran though the mode does not let it. Read from
    the sessions' own records (autostart.turns_since), which the store is filled from: the store keeps no text to judge by."""
    memo = read_json(MEMO, {})
    fresh = float(memo.get("proof_since") or 0) != stop["since"]
    if now - stop["since"] < PROOF_AFTER_S or (not fresh and now - float(memo.get("proved") or 0) < PROOF_AGAIN_S):
        return
    since = stop["since"] if fresh else float(memo["proved"])
    turns, _, allowed, compacts = autostart.turns_since(since, stop)
    update_memo(proved=now, proof_since=stop["since"])
    print(f"PROOF {len(turns)} turns got through, {allowed} allowed, {compacts} compacts", file=out)
    if turns:
        names = ", ".join(dict.fromkeys(f"{name} ({kind})" for _, name, kind, _ in turns))
        push(f"saving-leak-{int(now)}", f"Режим економії: {len(turns)} автоматичних ходів пройшло без тебе: {names}"[:190], now)
    for at, name, kind, text in turns:
        print(f"LEAK {autostart.clock(at)} | {name} | {kind} | {text}", file=out)


# --- Commands ---------------------------------------------------------------------------------------------------------

def add_commands(sub):
    save = sub.add_parser("save", help="the saving mode: no costly automatic start, work goes on")
    large = sub.add_parser("super", help="the super saving mode: only the named sessions stay open")
    for command in (save, large):
        command.add_argument("--until", default="", help="local time it ends (default: the weekly reset)")
        command.add_argument("--dry-run", action="store_true")
    large.add_argument("--keep", action="append", default=[], help="one more session that stays open")
    large.add_argument("--drop", action="append", default=[], help="a proposed session that is closed")
    large.add_argument("--no", action="store_true", help="the owner said no to the request")
    sub.add_parser("helpers", help="a saving mode: the owner's yes to this many helpers at once").add_argument("count", type=int)
    sub.add_parser("leads", help="saving mode: the owner's yes to restart the leads for a critical release")
    text = sub.add_parser("finish", help="super mode: merge this talk's branch and close its chat").add_mutually_exclusive_group(required=True)
    text.add_argument("--text")
    text.add_argument("--text-file")
    sub.add_parser("tick", help="the Watcher: switch, ask and prove by the weekly limit")


def run(args, out):
    if args.command == "save":
        return do_save(args.until, args.dry_run, out)
    if args.command == "super":
        return do_no(out) if args.no else do_super(args.keep, args.drop, args.until, args.dry_run, out)
    if args.command == "helpers":
        return do_helpers(args.count, out)
    if args.command == "leads":
        return do_leads(out)
    if args.command == "finish":
        return do_finish(Path(args.text_file).read_text(encoding="utf-8-sig") if args.text_file else args.text, out)
    said = io.StringIO()
    code = do_tick(said)
    if said.getvalue():  # the Watcher does not wait for the answer
        with contextlib.suppress(OSError), open(autostart.root() / LOG_FILE, "a", encoding="utf-8") as log:
            log.writelines(f"{autostart.clock(time.time())} {line}\n" for line in said.getvalue().splitlines())
        print(said.getvalue(), end="", file=out)
    return code
