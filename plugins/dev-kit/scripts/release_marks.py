"""The release marks of a plugin (`releases.json`: version -> kind, date, reason, clean), read for `sessions.py release`,
which imports every name here."""
import json
import re
from datetime import datetime
from pathlib import Path

RELEASES = Path(__file__).resolve().parents[1] / "releases.json"  # the dev-kit release marks
RELEASE_KINDS = ("critical", "routine")


def version_key(text):
    """A dotted version (`0.1.103`) as a tuple of ints, else None."""
    text = str(text or "").strip()
    return tuple(int(part) for part in text.split(".")) if re.fullmatch(r"\d+(\.\d+)*", text) else None


def read_releases(path):
    """(entries, warnings) of the release marks file: entries are (version key, version, kind, date, reason, clean) of
    the valid entries; a missing file gives none and no warning, a file or entry that is not valid a warning (it counts
    as routine). `clean` is true only for `"clean": true`; another value than true or false is a warning."""
    if not path.exists():
        return [], []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return [], [f"{path} is unreadable, counted as routine: {exc}"]
    if not isinstance(data, dict):
        return [], [f"{path} is not an object of versions, counted as routine"]
    entries, warnings = [], []
    for version, entry in data.items():
        key = version_key(version)
        mark = entry if isinstance(entry, dict) else {}
        try:
            day = datetime.strptime(str(mark.get("date")), "%Y-%m-%d").date()
        except ValueError:
            day = None
        if key is None or mark.get("kind") not in RELEASE_KINDS or day is None:
            warnings.append(f"{path}: the entry {version!r} is not valid, counted as routine")
            continue
        if "clean" in mark and not isinstance(mark["clean"], bool):
            warnings.append(f"{path}: the entry {version!r} has a clean value that is not true or false, counted as not clean")
        entries.append((key, version, mark["kind"], day, " ".join(str(mark.get("reason") or "").split()),
                        mark.get("clean") is True))
    return entries, warnings


def local_day(value):
    """The local date of an ISO time (`Z` allowed; a fraction of more than 6 digits is cut), else None."""
    text = str(value or "").strip().replace("Z", "+00:00")
    text = re.sub(r"(\.\d{6})\d+", r"\1", text)
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    return (moment.astimezone() if moment.tzinfo else moment).date()
