"""Whether the owner's full stop of everything automatic stands (rules-kit imports no code of dev-kit)."""
import json
import os
import time
from pathlib import Path


def autostart_stopped():
    """dev-kit's `<state root>/autostart-stop.json`, by the rules of its `scripts/autostart.py`: a passed `until` is no
    stop, an unreadable file is one."""
    base = os.environ.get("DEV_KIT_STATE_DIR")
    path = (Path(base) if base else Path.home() / ".claude" / "dev-kit") / "autostart-stop.json"
    try:
        until = json.loads(path.read_text(encoding="utf-8-sig")).get("until")
        return until is None or float(until) > time.time()
    except FileNotFoundError:
        return False
    except (OSError, ValueError, TypeError, AttributeError):
        return True
