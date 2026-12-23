"""UserPromptSubmit and PreToolUse hook: the last lock of the owner's full stop (`scripts/autostart.py`).

While the stop stands, a message that is not the owner's starts no turn: a timer set earlier in the session, a message
of the Watcher, the self-push wake, a message of another session, a turn the Claude app starts by itself. The prompt is
blocked before any model call, and its text is kept (`autostart.hold_message`): the Watcher's too, since one that was on
its way when the stop began already counts there as taken; only its move ask is dropped (the cache it is about is cold
after the stop). A message goes through when the receiver or the sender is a kept session, or it carries the owner's
request (`autostart.peer_allowed`). The end of a helper or a background
command goes through too: that work was already running. New timers and cloud tasks (CronCreate, ScheduleWakeup,
RemoteTrigger create, update or run) are refused.

A timer's prompt carries no mark of its own; Claude Code writes a `scheduled_task_fire` line with the same text into the
transcript right before it (`claude-facts.md`, "A `UserPromptSubmit` hook can block a timer's turn").

After the stop the hook adds the held messages to the session's next turn. Any error ends it with exit code 0 and no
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
MOVE_ASK = re.compile(r"\[EVT-[^\]]*\] Watcher:\s*MOVE idle:")
# Turns the app starts itself (`turnOrigin` host_synthetic): after a limit reset, and news of linked sessions.
APP = ("I hit my usage limit while you were working, but it has reset now.", '<system-reminder>\nThe session "',
       "<system-reminder>\nLinked sessions now")
FIRE_AGE_S = 60
TAIL_BYTES = 200_000
REFUSED = "Everything automatic is stopped by the owner (dev-kit-autostart): no timer or cloud task may be set now."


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
        if str(entry.get("prompt") or "").strip() == prompt:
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


def handle(call, now=None):
    """The hook's output (a dict) or None."""
    import autostart
    now = time.time() if now is None else now
    stop = autostart.current(now)
    if call.get("hook_event_name") == "PreToolUse":
        action = str((call.get("tool_input") or {}).get("action") or "")
        if not stop or (call.get("tool_name") == "RemoteTrigger" and action not in ("create", "update", "run")):
            return None
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": REFUSED}}
    session, name = str(call.get("session_id") or ""), str(call.get("session_title") or "")
    prompt = str(call.get("prompt") or "")
    if not stop:
        rows = autostart.take_held(session, name)
        if not rows:
            return None
        texts = list(dict.fromkeys(f"[{r['kind']}] {r['text']}" for r in rows))
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext":
                "Held back while everything automatic was stopped, shown once; act on what still matters:\n\n"
                + "\n\n".join(texts)}}
    kind = kind_of(prompt, str(call.get("transcript_path") or ""), now)
    if not kind:
        return None
    if kind == "peer" and autostart.peer_allowed(name, prompt, stop["keep"]):
        return None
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
