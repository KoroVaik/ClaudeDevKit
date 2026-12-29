"""Switch the owner's own files to the new look of chat text. Run once, right after the merge into main and the release.

    python -I -X utf8 plans/chat-text-look-live.py

Copies the values of plans/chat-text-look-agent-kit.json into ~/.claude/agent-kit.json (labels and templates only) and rewords the
English forms in ~/.claude/CLAUDE.md. A second run changes nothing. A copy of each file is left beside it as *.before-look.
"""
import json
import shutil
from pathlib import Path

HOME = Path.home() / ".claude"
START = "- The fixed lines (questions block, recommendation, launch line, news line, closing) use the Ukrainian labels"
END = "(the count line while the session's own work goes on))."
NEW = """- The fixed lines use the Ukrainian labels of `agent-kit.json`; an English reply has the same forms and colours with these
  labels, which `agent-kit.json` does not hold: `Decide`, `Tell me`, `Do`, `Waiting on you` after the orange dot; `Helper`, `Working`,
  `Done`, `No change` in grey; `Launched`, `Conclusion` in bold; advice "(I advise yes, because <reason>)"."""


def keep(path):
    copy = path.with_name(path.name + ".before-look")
    if not copy.exists():
        shutil.copy2(path, copy)


def write(path, text):
    ends = "\r\n" if b"\r\n" in path.read_bytes() else "\n"  # the file keeps its line ends
    path.write_text(text, encoding="utf-8", newline=ends)


def main():
    new = json.loads(Path(__file__).with_name("chat-text-look-agent-kit.json").read_text(encoding="utf-8"))["values"]
    path = HOME / "agent-kit.json"
    now = json.loads(path.read_text(encoding="utf-8"))
    before = json.dumps(now)
    for part in ("labels", "templates"):
        now["values"].setdefault(part, {}).update(new[part])
    if json.dumps(now) != before:
        keep(path)
        write(path, json.dumps(now, ensure_ascii=False, indent=2) + "\n")
        print("agent-kit.json: changed")
    path = HOME / "CLAUDE.md"
    text = path.read_text(encoding="utf-8")
    start, end = text.find(START), text.find(END)
    if 0 <= start < end:
        keep(path)
        write(path, text[:start] + NEW + text[end + len(END):])
        print("CLAUDE.md: changed")
    elif NEW not in text:
        print("CLAUDE.md: the old paragraph is not found, reword it by hand")


if __name__ == "__main__":
    main()
