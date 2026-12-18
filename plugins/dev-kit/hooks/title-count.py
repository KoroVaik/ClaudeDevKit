"""Stop, UserPromptSubmit, and PreToolUse and PostToolUse of AskUserQuestion hook: the count of open questions in the
session's title in the Claude app (see `scripts/title_count.py`).

It never blocks and prints nothing: any error ends it with exit code 0, and the regular check repairs the title."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def main():
    try:
        import title_count
        title_count.handle(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
