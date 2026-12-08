"""The user's values for rules-kit's talk check: DEFAULTS with the user's overrides merged over them.

The overrides file is the one dev-kit's hooks read (env DEV_KIT_OVERRIDES, else ~/.claude/dev-kit/overrides.json);
rules-kit reads it itself, as no plugin imports another's code. DEFAULTS repeat the neutral values of dev-kit's
base-rules.json that the talk check uses. A missing or broken file gives DEFAULTS. Nothing runs on import."""
import json
import os
from pathlib import Path

DEFAULTS = {
    "language": {"force": None, "force_when_paragraph_sentences_over": None},
    "caps": {"item_words": 25, "bracket_words": 10, "list_items": 7, "reply_sentences": 8},
}


def overrides_path():
    return Path(os.environ.get("DEV_KIT_OVERRIDES") or Path.home() / ".claude" / "dev-kit" / "overrides.json")


def merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        out[key] = merge(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def load():
    try:
        data = json.loads(overrides_path().read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        data = {}
    return merge(DEFAULTS, data if isinstance(data, dict) else {})
