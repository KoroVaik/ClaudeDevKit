"""UserPromptSubmit and PreToolUse hook: the last lock of the owner's full stop (`scripts/autostart.py`).

While the stop stands, a message that is not the owner's starts no turn: a timer set earlier in the session, a message
of the Watcher, the self-push wake, a message of another session, a turn the Claude app starts by itself. The prompt is
blocked before any model call, and its text is kept (`autostart.hold_message`): the Watcher's too, since one that was on
its way when the stop began already counts there as taken; only its move ask is dropped (the cache it is about is cold
after the stop). A kept session does get its move ask, and the message on a failed move. A message goes through when it
carries the owner's request, or work stands on it and the receiver or the sender is a kept session
(`autostart.peer_allowed`); any other waits, and the receiver sees it with the owner's next message, when it is awake
anyway. The end of a helper or a background
command goes through too: that work was already running. With each of his messages a kept lead gets SAVING,
so that its turn starts nothing he did not ask for, and a task or talk session SAVING_WORK. New timers and cloud tasks (CronCreate, ScheduleWakeup,
RemoteTrigger create, update or run) are refused.

The two saving modes (docs/features/save-the-weekly-limit.md) use the same lock with their own answer to what may pass
(`autostart.turn_allowed`) and their own notes (`saving_modes.note_of`). In the super mode this hook also counts the helpers
a session starts (PreToolUse on Agent and Workflow, `saving_modes.helper_problem`).

A timer's prompt carries no mark of its own; Claude Code writes a `scheduled_task_fire` line with the same text into the
transcript right before it (`claude-facts.md`, "A `UserPromptSubmit` hook can block a timer's turn"), cut at FIRE_CHARS.

After the stop the hook adds the other held messages to the session's next turn.

The same lock holds a paused session (`scripts/compact_pause.py`): its next message is kept, wakes the marker and is
blocked, so the Watcher moves the session and the load prompt gets the kept texts; during the stop only for a kept session.
The load prompts always pass. With
pauses switched off, or no Watcher to do the move, the message goes to the old chat and the pause ends. Any error ends it with exit code 0 and no
output: the owner's message is never blocked by a fault here."""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

PEER = ("<cross-session-message", "Another Claude session sent a message")
# The start of a message that a script sent, not a session: [EVT-..], a scheduled wake, the self-push.
WATCHER = re.compile(r"(?:<cross-session-message[^>]*>\s*)?(?:\[EVT-|Scheduled wake \d{4}-|\[SELF-PUSH\])")
MOVE_ASK = re.compile(r"\[EVT-[^\]]*\] Watcher:\s*MOVE (?:idle|close):")
UNMOVED = re.compile(r"\[EVT-[^\]]*\] Watcher:\s*The compact of your pause did not happen")  # watch-servers.ps1 $UnmovedLine
# Turns the app starts itself (`turnOrigin` host_synthetic): after a limit reset, and news of linked sessions.
APP = ("I hit my usage limit while you were working, but it has reset now.", '<system-reminder>\nThe session "',
       "<system-reminder>\nLinked sessions now")
FIRE_AGE_S = 60
FIRE_CHARS = 200  # the `scheduled_task_fire` line holds no more of the timer's text
TAIL_BYTES = 200_000
REFUSED = "Everything automatic is stopped by the owner (dev-kit-autostart): no timer or cloud task may be set now."
SAVING = ("Token-saving mode: the owner stopped everything automatic{until} to spare the weekly limit. Do only what this message "
          "asks, in as few calls as you can. Start nothing else, whatever your skill says to do by itself: no start checks, no "
          "session, helper, retro, docs run or next backlog item. The project's own work goes on only when he asks for it here. "
          "Large work he asks for or agrees to (code in several files, or code with new tests and docs) waits for one yes/no: ask "
          "«**<Тема>:** <робота і її розмір>, інакше після скидання ліміту. Почати зараз?», then on a no put it in BACKLOG.md; no question only when his words say now or urgent: a plain «так» or «роби» does not (you ask when, not whether). "
          "Small work is done at once. For code and tests of over a minute in the work he asked for use a Sonnet helper, the one start allowed, in place of a Manager: you stay free to answer him. "
          "Write to another session only when he asks (open it with «На прохання власника:») or to answer a question it stands on.")
SAVING_WORK = ("Token-saving mode{until}: a letter to another session wakes nobody, it waits for the owner's next message there. Send no "
               "progress, waiting or for-information letters. Decide yourself or ask the owner here (a task session never asks him); only when your work stands "
               "without your Lead send «ПИТАННЯ терміново - ...» or «ЗАСТРЯГ терміново - ...». His own ask to write to another "
               "session is never refused: it goes at once by SendMessage as «ДОРУЧЕННЯ - На прохання власника: ...» and wakes that "
               "session; `ЗАКРИТО` after his «так» wakes your Lead too.")
# A lead back after a PC restart with newer plugins: its move brings the new versions, so this wakes nothing.
RESTART_NOTE = re.compile(r"/dev-kit:project-lead\s+restart:")
SELF_PUSH = re.compile(r"(?:<cross-session-message[^>]*>\s*)?\[SELF-PUSH\]")
TASK = ("<task-notification", "<system-reminder", "<agent-message", "[SYSTEM NOTIFICATION")
MOVING = "$\\color{5F6875}{\\small\\textsf{Працює: компакт (40 с), потім відповідь на це повідомлення}}$"
STAYS = "**Пауза:** це автоматичне повідомлення не запускає компакт"
STOP_HEAD = "Held back while everything automatic was stopped, shown once; act on what still matters:"
LOAD_HEAD = ("Written to this session during its pause. First load the handoff as this prompt says, then answer these messages "
             "in this same turn. The chat was cleared and no longer shows them, so the first text you write after the load, "
             "even if it is only a status line, opens with each message marked [owner] as a one-line quote (`> ...`, a long "
             "one shortened). If the answer takes longer, the line under the quote says that you look for it: "
             "`$\\color{5F6875}{\\small\\textsf{Працює: шукаю відповідь <where> (N хв)}}$` (without the backticks). Every later text of yours opens with that quote too, up to and "
             "including the answer; before the answer that status line stands under it, and a count line, if one is due, "
             "below. This wins over a no-change line or a count line alone:")
NOW_HEAD = ("Letters of other sessions, kept while you were idle to save tokens, shown once. Answer the owner's message first; then "
            "do only what finished work or a waiting session needs, in as few calls as you can:")
HERE_HEAD = ("Written to this session during its pause. The chat was not compacted and goes on here: answer these messages "
             "together with the new one:")
WHOLE_CHARS = 9000  # the host shows a longer context only as a preview and a file path (claude-facts.md)
CUT_NOTE = "This text is long: if you see only a preview of it, read the whole saved file before you answer."


def fired(transcript, prompt, now):
    """Whether a timer fired with this very prompt just now, by the end of the transcript."""
    import autostart
    with open(transcript, "rb") as handle:
        handle.seek(0, 2)
        handle.seek(max(0, handle.tell() - TAIL_BYTES))
        lines = handle.read().decode("utf-8", "replace").splitlines()
    for line in reversed(lines):
        if '"scheduled_task_fire"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        text = str(entry.get("prompt") or "")
        if text.strip() == prompt or (len(text) >= FIRE_CHARS and prompt.startswith(text.strip())):
            return now - autostart.epoch(entry.get("timestamp")) < FIRE_AGE_S
    return False


def kind_of(prompt, transcript, now):
    """'watcher', 'peer', 'app', 'timer', or '' for the owner's message and the end of running work."""
    text = prompt.strip()
    if text.startswith(PEER) or text.startswith("[SELF-PUSH]"):
        tag = text.find("<cross-session-message")
        return "watcher" if WATCHER.match(text[max(tag, 0):]) else "peer"
    if text.startswith(APP):
        return "app"
    try:
        return "timer" if fired(transcript, text, now) else ""
    except OSError:
        return ""


def pause_kind(prompt, transcript, now):
    """As `kind_of`, with the rest told apart too: 'task' (running work ended), 'script' or 'owner'."""
    import autostart
    kind, text = kind_of(prompt, transcript, now), prompt.strip()
    if kind:
        return kind
    if text.startswith(TASK):
        return "task"
    return "script" if autostart.SCRIPT_PROMPT.match(text) else "owner"


def hold_for_pause(session, name, prompt, transcript, marker, now):
    """The block of a message to a paused or moving session, or None when it must go to the old chat."""
    import autostart
    import compact_pause
    path, data = marker
    kind = pause_kind(prompt, transcript, now)
    if kind == "watcher" and (MOVE_ASK.search(prompt[:600]) or SELF_PUSH.match(prompt[max(prompt.find("<cross-session"), 0):].strip())):
        return {"decision": "block", "reason": STAYS}
    if kind == "script" and RESTART_NOTE.match(prompt.strip()):
        return {"decision": "block", "reason": STAYS}
    text = prompt
    if kind == "owner":
        kept = [r.get("text") for r in autostart.held() if autostart.held_for(r, session, name)]
        text = compact_pause.with_uploads(prompt, session, path, data, kept)
    # Kept before the wake: the move takes what is in the file when its load prompt comes.
    row = autostart.hold_message(session, name, kind, text, pause=compact_pause.number(data.get("paused_at")))
    if kind == "app":
        if compact_pause.state_of(compact_pause.read(path)):
            return {"decision": "block", "reason": STAYS}
    elif compact_pause.wake(path, now):
        return {"decision": "block", "reason": MOVING}
    # The pause ended meanwhile or the wake failed. A text already gone from the file is in the moved session.
    return None if autostart.drop_held(row) else {"decision": "block", "reason": MOVING}


def give(rows, load, head=STOP_HEAD):
    """The hook's output that adds the kept messages to this turn, or None."""
    parts = []
    for paused, title in ((True, LOAD_HEAD if load else HERE_HEAD), (False, head)):
        texts = list(dict.fromkeys(f"[{r['kind']}] {r['text']}" for r in rows if bool(r.get("pause")) == paused))
        if texts:
            parts.append("\n\n".join([title] + texts))
    if not parts:
        return None
    text = "\n\n".join(parts)
    if len(text) > WHOLE_CHARS:
        text = CUT_NOTE + "\n\n" + text
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}


def saving(out, name, stop):
    """`out` with the note of the stop added: in a saving mode what `saving_modes.note_of` says, else the token-saving note for
    a kept lead, a task session or a talk session."""
    import autostart
    import saving_modes
    import session_titles
    own = session_titles.bare(name)
    if not stop:
        return out
    if stop["mode"] != autostart.FULL:
        note = saving_modes.note_of(name, stop)
    else:
        work = own.startswith(session_titles.MANAGER_PREFIXES + session_titles.TALK_PREFIXES)
        text = SAVING_WORK if work else SAVING if own.startswith("L: ") and autostart.kept(name, stop) else ""
        note = text.format(until=f" until {autostart.clock(stop['until'])}" if stop["until"] else "")
    return noted(out, note)


def asked(out, name):
    """`out` with what a lead does with the answer to an open request for the super mode; he may have switched the saving mode off."""
    import saving_modes
    import session_titles
    return noted(out, saving_modes.request_note()) if session_titles.bare(name).startswith(session_titles.LEAD_PREFIXES) else out


def noted(out, note):
    if not note:
        return out
    more = ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext")
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": f"{note}\n\n{more}" if more else note}}


def deny(why):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}


def handle(call, now=None):
    """The hook's output (a dict) or None."""
    import autostart
    now = time.time() if now is None else now
    stop = autostart.current(now)
    if call.get("hook_event_name") == "PreToolUse":
        if call.get("tool_name") in ("Agent", "Workflow"):
            import saving_modes
            why = saving_modes.helper_problem(call, now)
            return deny(why) if why else None
        action = str((call.get("tool_input") or {}).get("action") or "")
        if not stop or (call.get("tool_name") == "RemoteTrigger" and action not in ("create", "update", "run")):
            return None
        return deny(REFUSED)
    session, name = str(call.get("session_id") or ""), str(call.get("session_title") or "")
    prompt, transcript = str(call.get("prompt") or ""), str(call.get("transcript_path") or "")
    import compact_pause
    if compact_pause.is_load(prompt):
        marker = compact_pause.of_load(prompt, session)
        if marker:
            compact_pause.end(marker[0])
        paused_at = compact_pause.number(marker[1].get("paused_at")) if marker else None
        rows = autostart.load_held(session, name, paused_at, pause_only="peers" if stop else False)
        if marker:
            try:
                rows = compact_pause.with_late_files(rows, session, *marker)
            except Exception:  # the held texts are already out of the file: a fault here must not lose them
                pass
        return saving(give(rows, True, NOW_HEAD if stop else STOP_HEAD), name, stop)
    marker = compact_pause.find(session) or compact_pause.of_cleared(name, transcript, now)
    if not marker:
        compact_pause.drop_stray(name, now)
    if not stop:
        if marker:
            out = hold_for_pause(session, name, prompt, transcript, marker, now) if compact_pause.keeps(marker[1], now) else None
            if out:
                return out
            compact_pause.clear(marker[0])
        return asked(give(autostart.take_held(session, name), False), name)
    kind = kind_of(prompt, transcript, now)
    kept = autostart.kept(name, stop)
    if not kind or autostart.turn_allowed("peer" if kind == "watcher" else kind, name, prompt.strip(), stop):
        if marker and kept and compact_pause.keeps(marker[1], now):
            out = hold_for_pause(session, name, prompt, transcript, marker, now)
            if out:
                return out
        his = stop if not kind and not prompt.strip().startswith(TASK) else None
        if marker:
            compact_pause.clear(marker[0])  # the old chat goes on, so its handoff is out of date
        # Letters come only with his words: a bare command of the app (`/clear`) would lose them.
        letters = his and not prompt.strip().startswith("/")
        letters = letters or (kind and stop["mode"] == autostart.SAVING)  # it is awake now: the letters that woke nobody come along
        rows = autostart.take_held(session, name, pause_only="peers" if letters else True) if marker or letters else []
        # In the saving mode a lead a letter woke is told too: else it would go on to its next work by itself.
        return saving(give(rows, False, NOW_HEAD), name, his or (stop if kind and stop["mode"] == autostart.SAVING else None))
    if not MOVE_ASK.search(prompt[:600]):
        autostart.hold_message(session, name, kind, prompt)
    return {"decision": "block", "reason": "Автоматику зупинено (dev-kit-autostart): хід не почато."}


def main():
    try:
        out = handle(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
        if out:
            sys.stdout.reconfigure(encoding="utf-8")
            json.dump(out, sys.stdout, ensure_ascii=False)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
