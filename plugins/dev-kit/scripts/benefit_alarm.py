"""The alarm line of an expiring limit reset in every lead's chat, and the owner's word that he pressed the button
(docs/features/claude-updates-news.md).

rules-kit (`claude_benefits.py`) writes `<dev-kit state root>/benefit-alarms.json` = {<key>: {"kind", "name", "press", "end"
(epoch s), "timed", "from" (epoch s of the first reminder), "url"}}: the live benefits the owner must press by hand. This
file writes `benefit-pressed.json` beside it = {<key or article address>: {"at", "end"}}. The Watcher sends no push of a key
in it; `claude_benefits.py` copies the mark of an address to the key of its reset (ending no later than "end"). The
push files stay, so taking a wrong mark of a key away brings the reminders back.

    python -X utf8 benefit_alarm.py list
    python -X utf8 benefit_alarm.py pressed <key>
    python -X utf8 benefit_alarm.py pressed <article address> --end "YYYY-MM-DD HH:MM"   (an article not judged yet)
    python -X utf8 benefit_alarm.py not-pressed <key or address>
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path

MONTHS = ("СІЧНЯ", "ЛЮТОГО", "БЕРЕЗНЯ", "КВІТНЯ", "ТРАВНЯ", "ЧЕРВНЯ", "ЛИПНЯ", "СЕРПНЯ", "ВЕРЕСНЯ", "ЖОВТНЯ",
          "ЛИСТОПАДА", "ГРУДНЯ")
LINE_START = "🚨 РЕЗЕТ ЗГОРИТЬ"  # unchanged_line.LAUNCH_RE leaves such a line out of a lead's reply before its checks
# A message that says only that he pressed it: «натиснув», «так, вже натиснув резет». Anything else is the lead's to read.
PRESSED_RE = re.compile(r"(?:(?:так|вже|уже|все|я|ок|окей|готово) )*натиснув(?:ла)?(?: (?:вже|уже|його|кнопку|резет|ресет|reset|скидання|лімітів))*")
COMMAND = f'python -X utf8 "{Path(__file__).resolve().as_posix()}"'


def root():
    base = os.environ.get("DEV_KIT_STATE_DIR")
    return Path(base) if base else Path.home() / ".claude" / "dev-kit"


def read(name):
    try:
        data = json.loads((root() / name).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def alarms(now):
    """The benefits still to press: {key: benefit}."""
    pressed = read("benefit-pressed.json")
    return {key: item for key, item in read("benefit-alarms.json").items() if item["end"] > now and key not in pressed}


def mark(key, end, now):
    write({**read("benefit-pressed.json"), key: {"at": now, "end": end}})


def unmark(key):
    """Whether the mark stood."""
    pressed = read("benefit-pressed.json")
    found = pressed.pop(key, None)
    write(pressed)
    return found is not None


def write(pressed):
    path = root() / "benefit-pressed.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(pressed, ensure_ascii=False, indent=1), encoding="utf-8")
    for attempt in range(5):
        try:
            return os.replace(temp, path)
        except PermissionError:  # the Watcher reads the file right now
            if attempt == 4:
                raise
            time.sleep(0.1)


def says_pressed(text):
    """True: the message says only that he pressed it; None: the word stands among others or in a question; else False."""
    text = text.lower()
    if "?" not in text and PRESSED_RE.fullmatch(" ".join(re.findall(r"\w+", text))):
        return True
    return None if re.search(r"\bнатис", text) else False


def alarm_line(item, now):
    end = datetime.datetime.fromtimestamp(item["end"])
    if (end.hour, end.minute) == (0, 0):  # midnight belongs to the day it closes
        end -= datetime.timedelta(minutes=1)
    days = (end.date() - datetime.datetime.fromtimestamp(now).date()).days
    day = {0: "СЬОГОДНІ", 1: "ЗАВТРА"}.get(days, f"{end.day} {MONTHS[end.month - 1]}")
    clock = f" О {end:%H:%M}" if item["timed"] else ""
    press = item["press"].upper()
    place = "" if "CLAUDE" in press or "САЙТ" in press else "САЙТ CLAUDE, "
    return f"{LINE_START} {day}{clock}. НАТИСНИ: {place}{press}"


def context(owner_words, now=None, after_pause=False):
    """What a lead's prompt gets: the alarm lines due now, and what became of the owner's «натиснув» (marked here when it
    can only mean one benefit whose reminders run). `owner_words`: his message, None when the prompt is not his. `after_pause`: the prompt
    brings messages held during a pause, which the lead then reads for the word itself."""
    now = time.time() if now is None else now
    live = alarms(now)
    if not live:
        return ""
    running = {key: item for key, item in live.items() if item["from"] <= now}
    parts, said = [], says_pressed(owner_words) if owner_words else None if after_pause and running else False
    if said and len(running) == 1:
        (key, item), = running.items()
        mark(key, item["end"], now)
        del running[key]
        parts.append(f"The owner's «натиснув» stopped the reminders of «{item['name']}». Say so in one short line of your reply. "
                     f"If his word was about something else, run `{COMMAND} not-pressed {key}` instead.")
    elif said is not False:
        rows = "; ".join(f"{key} = «{item['name']}»" for key, item in live.items())
        parts.append(f"If a message of the owner in this turn says he pressed the button of a Claude benefit, run "
                     f"`{COMMAND} pressed <key>` for that one ({rows}): it stops the reminders. Nothing is marked yet.")
    lines = [alarm_line(item, now) for item in running.values() if item["kind"] == "reset"]
    if lines:
        parts.append("A free limit reset is about to expire unused. When you write a reply in this turn, put above everything "
                     "else in it, copied exactly (project-lead skill, \"Message templates\"); leave it out once you mark that reset as pressed:\n" + "\n".join(lines))
    return "\n\n".join(parts)


def main(argv=None):
    parser = argparse.ArgumentParser(description="The benefits the owner must press by hand and his word that he did.")
    parser.add_argument("action", choices=("list", "pressed", "not-pressed"))
    parser.add_argument("key", nargs="?")
    parser.add_argument("--end", help="the end of an article's reset, for an address instead of a key")
    args = parser.parse_args(argv)
    now = time.time()
    if args.action == "list":
        for key, item in alarms(now).items():
            print(f"{key} | {item['name']} | until {datetime.datetime.fromtimestamp(item['end']):%Y-%m-%d %H:%M} | {item['url']}")
        for key in read("benefit-pressed.json"):
            print(f"pressed: {key}")
        return 0
    if not args.key:
        parser.error("name the key")
    if args.action == "not-pressed":
        found = unmark(args.key)
        print(f"{'mark taken away' if found else 'no mark'}: {args.key}")
        return 0 if found else 1
    known = read("benefit-alarms.json").get(args.key)
    if known:
        end = known["end"]
    elif args.key.startswith("https://") and args.end:
        end = datetime.datetime.strptime(args.end, "%Y-%m-%d %H:%M").timestamp()
    else:
        print(f"no such benefit: {args.key} (see `list`; an article address needs --end)", file=sys.stderr)
        return 1
    mark(args.key, end, now)
    print(f"marked as pressed: {args.key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
