"""SessionStart hook: tell the session where process notes for corrections go, the `notes.md` of rules-kit's data
folder (`scripts/rules_dir.py`), which the retro reads. Any error ends it with exit code 0 and no output."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

if __name__ == "__main__":
    try:
        import rules_dir
        sys.stdin.read()
        line = f"Process notes file for corrections: {(rules_dir.data_dir() / 'notes.md').as_posix()}"
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}}, sys.stdout)
    except Exception:
        pass
    sys.exit(0)
