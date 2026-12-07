"""Stop and UserPromptSubmit hook: the turn's final reply keeps the word caps of the owner's global rules («Chat replies»).

It counts, in the final text only: each list item (at most 15 words; a question item of «Відкриті питання» may add
a bracket of at most 6 words; a «Рекомендую:» / «Recommend:» line at most 12 words after the label), and each prose
paragraph (at most 5 sentences, each at most 15 words). The whole reply, or each `### ` block of it, has at most 5
list items and at most 5 prose sentences outside «Відкриті питання»: a reply of many short lines keeps no cap
otherwise (Zhratva «Discuss:» replies of 100-160 words passed; Zhratva retro, 2026-12-06). A word is any whitespace-separated piece with a letter or
digit, so a name or path is one word. Left out before the count: code blocks, quoted lines, tables, headings, bold
title lines and the launch lines. Not checked at all: a lead's turn not woken by the owner (its message form is the
hook `lead-reply-form.py`'s), a lead's reply in its own template form (the skill's format wins), the background «Retro:» and «Docs:» sessions, and a text after the
`stop_hook_active` retry. A miss never blocks the turn: a block made agents invent no-op tool calls and then a
filler reply to close it (ClaudeDevKit session d73edf34, 2026-12-04). The Stop run only saves one hint for the
session (`<state root>/word-caps/<session id>.txt`, the state root as in `dev_kit_state.py`); the next
UserPromptSubmit run adds it to the context once and deletes it; a later Stop with no miss deletes it too. A
deliverable or a verbatim draft the rules allow is named as the way out. Any error ends it with exit code 0 and no output."""
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import session_titles  # noqa: E402

_spec = importlib.util.spec_from_file_location("lead_reply_form", HERE / "lead-reply-form.py")
form = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(form)

ITEM_CAP = 15
BRACKET_CAP = 6
ADVICE_CAP = 12
SENTENCES_CAP = 5
ITEMS_CAP = 5
REPLY_SENTENCES_CAP = 5

FENCE_RE = re.compile(r"^\s*(```|~~~)")
SKIP_LINE_RE = re.compile(r"^\s*(>|\||#{1,6}\s|\*\*[^*]+\*\*(?:\s*\(\d{2}:\d{2}\))?\s*$|\*[^*]+\*\s*$)")
ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$")
ADVICE_RE = re.compile(r"^\s*(Рекомендую:|Recommend:|немає рекомендації:|no recommendation:)\s*(.*)$")
WORD_RE = re.compile(r"\w", re.UNICODE)
SENTENCE_RE = re.compile(r"(?<=[.!?…])\s+")
TRAILING_BRACKET_RE = re.compile(r"\(([^()]*)\)\s*$")

HINT = ("Хук лімітів слів: твоя попередня відповідь перевищила ліміти «Chat replies» з глобальних правил власника: "
        "{why}. Власник її вже бачив: не повторюй її і не виправляй окремо, а цю відповідь тримай у лімітах. Якщо "
        "та відповідь була винятком із правил (результат зі своїми правилами, чернетка, яку скіл велить показати "
        "дослівно), нічого не роби.")


def hint_path(session_id):
    """The file that holds the session's pending hint."""
    root = Path(os.environ.get("DEV_KIT_STATE_DIR") or Path.home() / ".claude" / "dev-kit")
    return root / "word-caps" / (re.sub(r"[^\w-]", "_", session_id) + ".txt")


def words(text):
    return [piece for piece in text.split() if WORD_RE.search(piece)]


def plain(text):
    """Text with markdown emphasis and inline code marks dropped (inline code stays one word per piece)."""
    return re.sub(r"[*_`]", "", text)


def content_lines(text):
    """The lines to count, with code blocks, quotes, tables, headings, title lines and launch lines left out."""
    text = form.LAUNCH_RE.sub("", text)
    lines, fenced = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fenced = not fenced
            continue
        if fenced or SKIP_LINE_RE.match(line):
            lines.append("")
            continue
        lines.append(line)
    return lines


def item_problem(body, in_questions):
    advice = ADVICE_RE.match(body)
    if advice:
        count = len(words(plain(advice.group(2))))
        return f"рядок «{advice.group(1)}» має {count} слів (ліміт {ADVICE_CAP})" if count > ADVICE_CAP else None
    body = plain(body)
    bracket = TRAILING_BRACKET_RE.search(body) if in_questions else None
    if bracket:
        extra = len(words(bracket.group(1)))
        if extra > BRACKET_CAP:
            return f"дужки питання мають {extra} слів (ліміт {BRACKET_CAP})"
        body = body[:bracket.start()]
    for sentence in SENTENCE_RE.split(body):  # report item 1 may be two sentences: the cap counts per sentence
        count = len(words(sentence))
        if count > ITEM_CAP:
            return f"пункт «{' '.join(words(sentence)[:4])} ...» має {count} слів (ліміт {ITEM_CAP})"
    return None


def caps_problem(text):
    """None when the text keeps the caps, else the first miss as a short reason in Ukrainian."""
    in_questions = False
    paragraph = []
    blocks = []  # ("item", [text, in_questions], section) or ("prose", text, (section, in_questions))
    item = None
    section = 0

    def flush_paragraph():
        if paragraph:
            blocks.append(("prose", " ".join(paragraph), (section, in_questions)))
            paragraph.clear()

    raw = form.LAUNCH_RE.sub("", text)
    fenced = False
    for original, line in zip(raw.splitlines(), content_lines(text)):
        if FENCE_RE.match(original):
            fenced = not fenced
        if fenced:
            pass
        elif re.match(r"^\s*\*\*(Відкриті питання|Open questions)\*\*(?:\s*\(\d{2}:\d{2}\))?\s*$", original):
            flush_paragraph()  # a paragraph right above the title is not part of the questions block
            in_questions = True
        elif re.match(r"^\s*###\s", original):  # a block of «Several questions in one message»: its own caps
            flush_paragraph()
            section += 1
            in_questions = False
        if not line.strip():
            flush_paragraph()
            item = None
            continue
        match = ITEM_RE.match(line)
        advice = ADVICE_RE.match(line)
        if match or advice:
            flush_paragraph()
            item = [match.group(1) if match else line.strip(), in_questions]
            blocks.append(("item", item, section))
        elif item is not None and line.startswith((" ", "\t")):
            item[0] += " " + line.strip()
        else:
            item = None
            paragraph.append(line.strip())
    flush_paragraph()

    items, prose = {}, {}  # per section, outside «Відкриті питання»
    for kind, value, flag in blocks:
        if kind == "item":
            problem = item_problem(value[0], value[1])
            if problem:
                return problem
            if not value[1] and not ADVICE_RE.match(value[0]):
                items[flag] = items.get(flag, 0) + 1
            continue
        sentences = [s for s in SENTENCE_RE.split(plain(value)) if words(s)]
        if not flag[1]:
            prose[flag[0]] = prose.get(flag[0], 0) + len(sentences)
        if len(sentences) > SENTENCES_CAP:
            return f"абзац має {len(sentences)} речень (ліміт {SENTENCES_CAP})"
        for sentence in sentences:
            count = len(words(sentence))
            if count > ITEM_CAP:
                return f"речення «{' '.join(words(sentence)[:4])} ...» має {count} слів (ліміт {ITEM_CAP})"
    for count in items.values():
        if count > ITEMS_CAP:
            return f"список має {count} пунктів (ліміт {ITEMS_CAP})"
    for count in prose.values():
        if count > REPLY_SENTENCES_CAP:
            return f"відповідь має {count} речень поза списком (ліміт {REPLY_SENTENCES_CAP})"
    return None


def check(call):
    """The hint for the turn's final reply, or None when it keeps the caps or is not checked."""
    if call.get("stop_hook_active"):
        return None
    path = call.get("transcript_path")
    if not path:
        return None
    entries = form.read_entries(path)
    title = form.session_title(entries)
    if title.startswith(session_titles.RETRO_PREFIXES + session_titles.DOCS_PREFIXES):
        return None
    start = form.turn_start(entries)
    if start is None:
        return None
    if title.startswith(session_titles.LEAD_PREFIXES) and not form.woken_by_owner(entries[start]):
        return None
    text = form.final_text(entries, start)
    if title.startswith(session_titles.LEAD_PREFIXES) and form.LAUNCH_RE.sub("", text).strip() \
            and form.form_problem(text) is None:
        return None  # a lead's message in its own template form: the skill's format wins over the caps
    problem = caps_problem(text)
    if problem is None:
        return None
    return HINT.format(why=problem)


def on_stop(call):
    """Save the hint of a miss for the session's next prompt; the turn ends either way."""
    session_id = str(call.get("session_id") or "")
    if not session_id:
        return
    hint = check(call)
    path = hint_path(session_id)
    if hint:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(hint, encoding="utf-8")
    elif path.is_file():
        path.unlink()  # a later turn ended with no hint: an older one would name the wrong reply


def on_prompt(call):
    """The UserPromptSubmit output with the session's pending hint, given once, or None."""
    session_id = str(call.get("session_id") or "")
    if not session_id:
        return None
    path = hint_path(session_id)
    if not path.is_file():
        return None
    hint = path.read_text(encoding="utf-8")
    path.unlink()
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": hint}}


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if call.get("hook_event_name") == "UserPromptSubmit":
            out = on_prompt(call)
        else:
            out = on_stop(call)
    except Exception:
        return
    if out:
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump(out, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
    sys.exit(0)
