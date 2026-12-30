"""UserPromptSubmit hook: show a project lead the letters waiting in its mailbox at each owner message, and the usage
limit lines held back while it slept, and at every prompt the alarm line of an expiring limit reset.

Only a lead session (its title, the latest custom title or agent name of its transcript, starts with a lead prefix of
`scripts/session_titles.py`). The hook adds the waiting letters, whole, to the turn's context and marks nothing read:
the Lead still handles each letter and runs `dev-kit-sessions mail read`, which marks them done. A letter the Lead
never reads stays in the mailbox and the Watcher delivers it as before, so nothing is lost. Why:
`docs/tech/hooks.md` of the plugin repo (a `ГОТОВО` waited while the owner talked with the Lead).

The limit lines: the Watcher does not wake an idle lead for a `ЛІМІТ:` line; it writes the held ones to `limit-held.json`
of the project's state folder ({<session id>: [{"id", "text", "until"}]}; until: the reset time of a notice, 0 for a reset
line). The hook shows each once and writes its id to `limit-shown.json` ({<session id>: [<id>]}), which the Watcher takes as
told.

The alarm line and the owner's «натиснув»: `scripts/benefit_alarm.py`. It never blocks: any error ends it with exit code 0 and no output."""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

HINT = "(Shown by the lead-mail-inject hook; still unread: handle each letter and run `dev-kit-sessions mail read`.)"
LIMIT_HINT = "(Usage limit lines held while you were idle, shown once: act on them per your project-lead skill.)"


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
    import acceptance
    import dev_kit_state
    import self_push
    import session_mailbox
    state_dir = dev_kit_state.project_state_dir(cwd, create=False)
    acceptance.give_late(state_dir, time.time(), self_push.pid_alive)  # finished work the watcher did not start to accept in time
    letters = session_mailbox.folders(state_dir).get(session_id, [])
    return session_mailbox.full_block(letters) if letters else ""


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def limit_text(cwd, session_id, now):
    """The limit lines held for this session and not shown yet, or ""; notes them as shown."""
    import dev_kit_state
    folder = Path(dev_kit_state.project_state_dir(cwd, create=False))
    held = read_json(folder / "limit-held.json")
    rows = held.get(session_id) or []
    if not rows:
        return ""
    shown_file = folder / "limit-shown.json"
    shown = read_json(shown_file)
    seen = shown.get(session_id) or []
    new = [r for r in rows if r["id"] not in seen and (not r.get("until") or r["until"] > now)]
    if not new:
        return ""
    # Only ids still held are kept: the Watcher drops a line from the held file once it took it as told.
    keep = {sid: [i for i in ids if i in {r["id"] for r in held.get(sid) or []}] for sid, ids in shown.items()}
    keep[session_id] = keep.get(session_id, []) + [r["id"] for r in new]
    tmp = shown_file.with_name(f"{shown_file.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps({sid: ids for sid, ids in keep.items() if ids}), encoding="utf-8")
    os.replace(tmp, shown_file)
    return "\n".join([r["text"] for r in new] + [LIMIT_HINT])


def benefit_text(prompt):
    """The alarm line of an expiring reset and what became of the owner's «натиснув», or ""."""
    import benefit_alarm
    import compact_pause
    import title_count
    words = title_count.owner_text(prompt)
    return benefit_alarm.context(None if words is None else title_count.own_words(words),
                                 after_pause=compact_pause.is_load(prompt))


def part(read, *args):
    """read(*args), or "" when it fails: a broken mailbox does not hide the limit lines, nor the other way round."""
    try:
        return read(*args)
    except Exception:
        return ""


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        session_id = str(call.get("session_id") or "")
        cwd = str(call.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or "")
        transcript = str(call.get("transcript_path") or "")
        if not session_id or not cwd or not transcript or not Path(transcript).is_file():
            return
        import autostart
        import compact_pause
        import session_titles
        if not session_titles.bare(session_title(transcript)).startswith(session_titles.LEAD_PREFIXES):
            return
        # The gate hook holds this prompt for the pause: a limit line shown on it would be lost.
        if autostart.mode() in ("", autostart.SAVING) and compact_pause.holds(session_id, call.get("prompt")):
            return
        letters = part(letters_text, cwd, session_id)
        # During the owner's full stop the gate hook may block this very prompt: a line shown on it would be lost.
        limits = "" if autostart.stopped() else part(limit_text, cwd, session_id, time.time())
        # A prompt held for the pause comes back with the load prompt; marked now, its answer would be lost.
        held = compact_pause.holds(session_id, call.get("prompt"))
        benefits = "" if held else part(benefit_text, call.get("prompt"))
        text = "\n\n".join(t for t in (letters and letters + "\n" + HINT, limits, benefits) if t)
        if not text:
            return
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                          "additionalContext": text}}, sys.stdout, ensure_ascii=False)
    except Exception:
        return  # a broken mailbox never blocks a message


if __name__ == "__main__":
    main()
    sys.exit(0)
