"""Stop hook: the word caps for a lead's reply. The caps check itself moved to agent-kit (`hooks/word-caps.py`), which
skips the titles of its setting `skip_title_prefixes`; the user puts the lead prefixes there, and this hook checks a
lead the way it was checked before the move: a lead's turn not woken by the owner is not checked (its message form is
the hook `lead-reply-form.py`'s), nor a lead's reply in its own template form (the skill's format wins). Any other
reply it leaves to agent-kit. It loads agent-kit's hook by its path (`scripts/agent_kit_path.py`) and saves the hint in
agent-kit's state, so agent-kit's UserPromptSubmit run gives it. Without agent-kit it does nothing.

A session started before dev-kit 0.1.235 still runs this path on UserPromptSubmit (plugins/dev-kit/claude-facts.md,
"A running session keeps its plugins' hook paths"): that run gives agent-kit's pending hint. Any error ends it with
exit code 0 and no output."""
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import agent_kit_path  # noqa: E402
import session_titles  # noqa: E402

_spec = importlib.util.spec_from_file_location("lead_reply_form", HERE / "lead-reply-form.py")
form = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(form)


def lead_hint(caps, call):
    """(checked, hint): whether the turn is a lead's this hook decides on, and the hint or None."""
    if not call.get("transcript_path"):
        return False, None
    entries = form.read_entries(call["transcript_path"])
    if not form.session_title(entries).startswith(session_titles.LEAD_PREFIXES):
        return False, None
    start = form.turn_start(entries)
    if call.get("stop_hook_active") or start is None or not form.woken_by_owner(entries[start]):
        return True, None
    text = call.get("last_assistant_message")
    if not isinstance(text, str) or not text:
        # the host may write the last reply to the transcript after Stop runs; its own copy comes first
        text = form.final_text(entries, start)
    if form.LAUNCH_RE.sub("", text).strip() and form.form_problem(text) is None:
        return True, None  # a lead's message in its own template form: the skill's format wins over the caps
    text = re.sub(rf"(?m)^{form.unchanged_line.ALARM}\n*", "", text)  # the alarm line of an expiring reset counts for nothing
    return True, caps.hint_for(text, call.get("cwd"))


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        caps = agent_kit_path.load(Path("hooks") / "word-caps.py", "agent_kit_word_caps")
        if caps is None:
            return
        if call.get("hook_event_name") == "UserPromptSubmit":
            out = caps.on_prompt(call)
            if out:
                sys.stdout.reconfigure(encoding="utf-8")
                json.dump(out, sys.stdout, ensure_ascii=False)
            return
        session_id = str(call.get("session_id") or "")
        checked, hint = lead_hint(caps, call)
        if session_id and checked:
            caps.save(session_id, hint)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
