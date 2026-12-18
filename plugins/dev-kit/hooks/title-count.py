"""SessionStart, Stop, UserPromptSubmit, and PreToolUse and PostToolUse of AskUserQuestion hook: the count of open questions in the
session's title in the Claude app (see `scripts/title_count.py`).

It never blocks: any error ends it with exit code 0, and the regular check repairs the title. It prints only at a
prompt of a session that took a marked title over as its name: the bare name, which the host then sets."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def main():
    try:
        import title_count
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        event = call.get("hook_event_name")
        if event == "SessionStart":
            title_count.on_start(call)
            return
        name = title_count.own_name(call) if event == "UserPromptSubmit" else None
        if name:
            sys.stdout.reconfigure(encoding="utf-8")
            print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "sessionTitle": name}},
                             ensure_ascii=False), flush=True)
        title_count.handle(call)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
