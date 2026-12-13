"""UserPromptSubmit hook: show a project lead the letters waiting in its mailbox at each owner message.

Only a lead session (its title, the latest custom title or agent name of its transcript, starts with a lead prefix of
`scripts/session_titles.py`). The hook adds the waiting letters, whole, to the turn's context and marks nothing read:
the Lead still handles each letter and runs `dev-kit-sessions mail read`, which marks them done. A letter the Lead
never reads stays in the mailbox and the Watcher delivers it as before, so nothing is lost. Why:
`plans/lead-mail-inject.md` of the plugin repo (a `ГОТОВО` waited while the owner talked with the Lead). It never
blocks: any error ends it with exit code 0 and no output."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

HINT = "(Shown by the lead-mail-inject hook; still unread: handle each letter and run `dev-kit-sessions mail read`.)"


def session_title(path):
    """The latest custom title or agent name in the transcript (as hooks/lead-reply-form.py reads it)."""
    title = ""
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if '"custom-title"' not in line and '"agent-name"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("type") == "custom-title":
                title = str(entry.get("customTitle") or title)
            elif entry.get("type") == "agent-name":
                title = str(entry.get("agentName") or title)
    return title


def letters_text(cwd, session_id):
    """The full block of this session's waiting letters, or "" when none."""
    import dev_kit_state
    import session_mailbox
    state_dir = dev_kit_state.project_state_dir(cwd, create=False)
    letters = session_mailbox.folders(state_dir).get(session_id, [])
    return session_mailbox.full_block(letters) if letters else ""


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        session_id = str(call.get("session_id") or "")
        cwd = str(call.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or "")
        transcript = str(call.get("transcript_path") or "")
        if not session_id or not cwd or not transcript or not Path(transcript).is_file():
            return
        import session_titles
        if not session_title(transcript).startswith(session_titles.LEAD_PREFIXES):
            return
        text = letters_text(cwd, session_id)
        if not text:
            return
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                          "additionalContext": text + "\n" + HINT}}, sys.stdout, ensure_ascii=False)
    except Exception:
        return  # a broken mailbox never blocks a message


if __name__ == "__main__":
    main()
    sys.exit(0)
