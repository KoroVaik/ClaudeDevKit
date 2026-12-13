"""PreToolUse hook for SendMessage: a message to a named session must start with a kind word of messages.md, and may
not be a bare ack after it. The body stays free text. Sends to subagents (bare hex ids), to a `uds:` pipe and
non-text messages (protocol objects) are not checked.

A `ЧЕКАЮ` is also refused while the sender's own run still goes on: a background shell command or an async helper
started in its transcript with no finish notice yet. A plain timer (a lone `sleep` / `Start-Sleep` / `timeout`) is an
outside wait and does not count. Why: retro, 2026-12-04 (`docs/tech/hooks.md`, "Message form"): Managers sent `ЧЕКАЮ` while
waiting on their own runs, though dev-kit:manager and messages.md say not to.

A message of a mailbox kind (ГОТОВО, ЧЕКАЮ, ПРОДОВЖУЮ, ДО ВІДОМА, ПРОГРЕС; ПИТАННЯ and ЗАСТРЯГ unless the text starts
`<KIND> терміново - `) to a receiver the watcher can wake (`mailbox.wakeable`, in the state folder of the call's
`cwd`) is refused with the mailbox send command. Any error in that lookup lets the message through. Why: owner,
2026-12-04 (`docs/features/session-mailbox.md`, "Every session has a mailbox").

The form checks live in `scripts/message_kinds.py`, shared with `dev-kit-sessions mail send`.

Why: owner, 2026-12-04 (`docs/features/fix-agent-problems-in-the-retro.md`): sessions write to each other too much;
«Ок» to: keep free text, but a send with no kind word, or a bare ack, is refused."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from message_kinds import (ACKS, FALLBACK_KINDS, KIND_ROW, MAILBOX_KINDS, MESSAGES, SHELLS, SUBAGENT_ID, TIMER,  # noqa: E402,F401
                           OWNER_ASK_HINT, checked, kinds, mailbox_kind, owner_ask, own_run_problem, own_runs,
                           problem)

MAILBOX_HINT = ('Цей лист іде через скриньку: dev-kit-sessions mail send --to "{to}" --text-file <file>'
                '{wait}. Write the text to a file and run that command instead of SendMessage.')


def mailbox_problem(message, to, cwd):
    """The refusal of a mailbox kind message to a wakeable receiver, else None (also on any lookup error)."""
    kind = mailbox_kind(message, kinds())
    if kind is None:
        return None
    if owner_ask(message, kinds()):  # the owner's ask goes as ДОРУЧЕННЯ, to every receiver
        return OWNER_ASK_HINT[0].upper() + OWNER_ASK_HINT[1:] + '.'
    try:
        import dev_kit_state
        import session_mailbox as mailbox
        state_dir = dev_kit_state.project_state_dir(cwd or os.getcwd(), create=False)
        if not mailbox.wakeable(to.strip(), state_dir):
            return None
    except Exception:  # never block a message on an error of the lookup
        return None
    wait = '' if kind in MAILBOX_KINDS else ' --wait <хв> --why "<чому>"'
    return MAILBOX_HINT.format(to=to.strip(), wait=wait)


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
    why = (problem(message, kinds()) or own_run_problem(message, call.get('transcript_path'))
           or mailbox_problem(message, tool_input.get('to'), call.get('cwd')))
    if why:
        json.dump({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': 'Message form: ' + why}}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
