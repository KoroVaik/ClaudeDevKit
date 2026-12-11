"""SessionStart (every source: startup, resume, clear, compact) and SubagentStart hook: gives the agent one short line
with the resolved agent-kit settings (scripts/agent_kit_settings.py).

A helper does not see the SessionStart line, and a compacted session loses it unless the hook prints it again, so the
line is printed on every SessionStart source and on SubagentStart (plans/discuss-rules-plugin.md, "Build log" (a)).
While `commit` or `push` is unset in every settings file, the session's line asks the agent to ask the user once and
store the answers; a helper never asks the user, so its line keeps only the resolved values, and nothing when none.
The scripts-folder part is on Windows only. Never fails: any error ends with exit code 0 and no output."""
import json
import sys
from pathlib import Path

try:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import agent_kit_settings  # noqa: E402
except Exception:
    sys.exit(0)

def action_part(word, value):
    if value == "self":
        return f"{word} by yourself"
    if value == "ask":
        return f"ask the user before a {word}"
    return f"{word} as your git rules say"


def setup_part():
    return ("ask the user once, in one batch, whether you commit by yourself and whether you push by yourself; "
            "do not commit or push before that answer; then write {\"commit\": ..., \"push\": ...} (values \"self\", "
            "\"ask\" or \"rules\") to .claude/agent-kit.json of the project")


def line(settings, event, windows):
    parts = [action_part(key, settings[key]) for key in ("commit", "push") if settings.get(key)]
    if event != "SubagentStart" and (not settings.get("commit") or not settings.get("push")):
        parts = [setup_part()]
    if windows and settings.get("scripts_folder"):
        folder = agent_kit_settings.expand(settings["scripts_folder"]).as_posix()
        parts.append(f"console steps for the user go as script files in {folder}, deleted after the user confirms")
    return "agent-kit: " + "; ".join(parts) + "." if parts else ""


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")
        event = call.get("hook_event_name") or "SessionStart"
        settings = agent_kit_settings.load(call.get("cwd"))
        text = line(settings, event, sys.platform == "win32")
        if not text:
            return
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}, sys.stdout,
                  ensure_ascii=False)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
