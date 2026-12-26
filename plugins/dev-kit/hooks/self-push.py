"""Stop and UserPromptSubmit hook: the self-push wait of a «Discuss:» or «Interaction:» session (see `scripts/self_push.py`).

Stop in a discussion session arms the wait and starts its waiter when none is alive; an owner message clears it (its marks stay).
A talk with no question open to the owner (`scripts/talk_state.py`) gets no wait, and the one that stood ends.
It never blocks and prints nothing: any error ends it with exit code 0."""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,100}$")


def handle(call, folder=None, start=None):
    """Act on one hook call; returns 'armed', 'armed+waiter', 'cleared' or 'skip'."""
    import self_push
    folder = folder or self_push.root()
    start = start or self_push.start_waiter
    session_id = str(call.get("session_id") or "")
    if not SAFE_ID.match(session_id):
        return "skip"
    event = call.get("hook_event_name")
    if event not in ("UserPromptSubmit", "Stop"):
        return "skip"
    if event == "UserPromptSubmit" and not self_push.is_owner_prompt(call.get("prompt")):
        return "skip"
    title = self_push.session_title(str(call.get("transcript_path") or ""))
    if event == "UserPromptSubmit":  # every record of the talk: its id may change after a `/clear` resume
        name = title if self_push.is_discussion(title) else ""
        answers = self_push.title_count.owner_text(call.get("prompt")) is not None
        return "cleared" if self_push.clear(folder, session_id, name, answers) else "skip"
    if not self_push.is_discussion(title):
        return "skip"
    question, now = self_push.question_of(call.get("last_assistant_message")), time.time()
    if self_push.arm(folder, session_id, title, now, question=question, transcript=str(call["transcript_path"]),
                     event=self_push.title_count.event_of(call, now), working=self_push.title_count.call_works(call)):
        start(folder, session_id)
        return "armed+waiter"
    return "armed"


def main():
    try:
        handle(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
