"""Puts the approved look of questions and grey lines into the owner's local settings: run once, right after the merge.

    python -I -X utf8 plans/question-context-live.py                 ~/.claude/agent-kit.json and ~/.claude/CLAUDE.md
    python -I -X utf8 plans/question-context-live.py --json <file>   only the values of this file (the tests' fixture)
Running it again changes nothing. Deleted with the plan."""
import json
import sys
from pathlib import Path


def dot(text):
    return r"$\color{D9A05B}{\bullet}$ " + text


def grey(text):
    return r"$\color{5F6875}{\small\textsf{" + text + "}}$"


TEMPLATES = {
    "question": dot("**<Тема>:** <що сталося>. <питання>?"),
    "question_numbered": dot("**1. <Тема>:** <що сталося>. <питання>?"),
    "reading_check": dot("**Уточнення:** ти мав на увазі <X>?"),
    "rule_edit": dot("**<Тема>:** <що сталося>. Записати правило, що <ідея>?"),
    "status": grey("<що> (N хв)"),
    "launch": grey("<що> (N хв)"),
    "launch_costly": grey("<що> (Fable, N хв)"),
    "news_done": grey("Готово: <що>"),
    "news_session": "**Готово:** [«<сесія>»](<посилання>) - <результат>",
    "grey": grey("<Мітка>: <що>"),
}
# The advice line is gone, and with it the older count lines that ask to accept it.
GONE = ("questions", "launch_short", "rule_why", "count_one", "count_mixed", "count_words", "count_yes_no", "count_request",
        "count_working")
CLAUDE = (
    ("`Decide`, `Tell me`, `Do`, `Waiting on you` after the orange dot; `Helper`, `Working`,\n  `Done`, `No change` in grey; "
     "`Launched`, `Conclusion` in bold; advice \"(I advise yes, because <reason>)\".",
     "the topic, `To check`, `Tell me`, `Do`, `Waiting on you` after the orange dot; `Done`, `No change` in grey\n  (running work has "
     "no label); `Launched`, `Conclusion` in bold."),
    (" (the news line keeps the helper's short English type, such as reviewer)", ""),
)


def values(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    found = data.get("values", data)
    templates = found.setdefault("templates", {})
    templates.update(TEMPLATES)
    for key in GONE:
        templates.pop(key, None)
    found.setdefault("caps", {})["grey_chars"] = 36
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"values set: {path}")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--json":
        return values(Path(sys.argv[2]))
    home = Path.home() / ".claude"
    values(home / "agent-kit.json")
    path = home / "CLAUDE.md"
    text = path.read_text(encoding="utf-8")
    for old, new in CLAUDE:
        if text.count(old) == 1:
            text = text.replace(old, new)
        elif new and new not in text:
            print(f"not found, edit by hand: {old[:60]}...")
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"rules set: {path}")


if __name__ == "__main__":
    main()
