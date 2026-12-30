"""Stop and UserPromptSubmit hook: the turn's final reply keeps the word caps of the user's rules.

The caps, labels and texts come from `agent_kit_values.load()` (agent-kit's values.json with the user's and the
project's values): `caps`, `labels.questions_titles`, `labels.advice`, `texts.word_caps_hint` and
`texts.word_caps_reasons`. It counts, in the final text only: each list item (at most `item_words` in the whole item, however many sentences; a question item
under a questions title may add a bracket of at most `bracket_words`; an advice line at most `advice_words` after the
label), and each prose paragraph (at most `paragraph_sentences` sentences, each at most `item_words`). The whole reply,
or each topic of it (`# <Topic>`, the older `### ` block), has at most `list_items` list items and at most `reply_sentences` prose sentences outside
the questions: a reply of many short lines keeps no cap otherwise (talk replies of 100-160 words passed). A word is any whitespace-separated piece with a letter or digit, so a name or path is one
word. Left out before the count: code blocks, quoted lines, tables, headings, bold title lines, grey lines, the mark and label of a dot line (its question is a question item, the story before it another one), the count line and the launch lines,
and the turn's picture-captions list (a numbered item that repeats a caption of the turn's `SendUserFile` calls in the
transcript). The topic title (`templates.topic` up to its "<") opens the questions like a questions title.
Not checked at all: a session whose title starts with one of the setting `skip_title_prefixes` (agent-kit.json; a
plugin with its own form for a session kind checks that kind itself, as dev-kit does for its leads), and a text after
the `stop_hook_active` retry; a skipped session's pending hint is left alone. A miss never blocks the turn: a block
made agents invent no-op tool calls and then a filler reply to close it.
The Stop run only saves one hint for the session (`<state root>/word-caps/<session id>.txt`, the state root env
AGENT_KIT_STATE_DIR, else ~/.claude/agent-kit); the next UserPromptSubmit run adds it to the context once and deletes
it; a later Stop with no miss deletes it too. A deliverable or a verbatim draft the rules allow is named as the way
out. dev-kit's word-caps hook loads this file by its path. Any error ends it with exit code 0 and no output."""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agent_kit_settings  # noqa: E402
import agent_kit_values  # noqa: E402
import question_count  # noqa: E402

FENCE_RE = re.compile(r"^\s*(```|~~~)")
SKIP_LINE_RE = re.compile(r"^\s*(>|\||#{1,6}\s|\*\*(?:Чекаю на тебе|Працюю далі, коли зможеш|Waiting on you|Still working, when you can) \(\d+!?\):\*\*|\*\*[^*]+\*\*(?:\s*\(\d{2}:\d{2}\))?\s*$|\*[^*]+\*\s*$)")
ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$")
WORD_RE = re.compile(r"\w", re.UNICODE)
SENTENCE_RE = re.compile(r"(?<=[.!?…])\s+")
TRAILING_BRACKET_RE = re.compile(r"\(([^()]*)\)\s*$")
SKIPPED = object()  # check(): the session is not checked, its pending hint stays


BOLD_LABEL_RE = re.compile(r"^\s*(\*\*[^*]+:\*\*)")


def launch_pattern(sources):
    """A launch line, from `templates.launch` and `templates.launch_session` of each values source (the user's and the
    plugin's defaults): `**<label>:** <type> · <model> - ...` with the template's bold label, or its short form beside a long reply,
    `**<label>:** <what> (~N min)`, of at most 80 characters. A grey template with no label adds nothing: a grey line is
    never counted. The bold lines of older rules always count as launch lines. Values still in the old
    form (`<lead label>: ... · <model label>: ...` and `templates.launch_session_prefix`) give the old line."""
    bold, leads, models = {"**Помічник:**", "**Helper:**"}, set(), set()
    for values in sources:
        templates = values.get("templates") or {}
        for key in ("launch", "launch_session"):
            launch = templates.get(key)
            if not isinstance(launch, str) or "·" not in launch and not question_count.is_grey(launch):
                continue
            label = BOLD_LABEL_RE.match(question_count.old_form(launch))  # a grey template: its older bold line still counts
            if label:
                bold.add(label.group(1))
            elif key == "launch" and "·" in launch:
                parts = [part.strip() for part in launch.split("·")]
                leads.add(parts[0].split(":")[0].strip())
                models.add(parts[1].split(":")[0].strip())
        prefix = templates.get("launch_session_prefix")
        if isinstance(prefix, str) and prefix.strip():
            leads.add(prefix.strip().rstrip(":"))
    leads.discard("")
    models.discard("")
    forms = []
    if bold:
        forms.append(r"^\s*(?:" + "|".join(map(re.escape, sorted(bold))) + r")\s(?:.+ · .*|.{1,80})$\n?")
    if leads and models:
        forms.append(r"^\s*(?:" + "|".join(map(re.escape, sorted(leads))) + r"): .+ · (?:"
                     + "|".join(map(re.escape, sorted(models))) + r"): .*$\n?")
    return re.compile("|".join(forms) if forms else r"(?!x)x", re.MULTILINE)


def advice_pattern(labels):
    """An advice line: `(<opener> <reason>)` on the line after the question, the openers from `labels.advice`
    («бо», «раджу так, бо»); a label that ends with a colon (the old «Рекомендую:») also opens a line with no
    brackets. Group 1 is the opener, group 2 the reason."""
    labels = sorted((label for label in labels if label), key=len, reverse=True)
    openers = "|".join(map(re.escape, labels)) or r"(?!x)x"
    old = "|".join(map(re.escape, (label for label in labels if label.endswith(":")))) or r"(?!x)x"
    return re.compile(r"^\s*(?:\((" + openers + r")(?!\w)\s*(.*?)\)?|(" + old + r")\s*(.*))\s*$")


def configure(cwd=None):
    """Set the caps, label patterns and texts from the user's values (read at each run: tests switch them)."""
    global ITEM_CAP, BRACKET_CAP, ADVICE_CAP, SENTENCES_CAP, ITEMS_CAP, REPLY_SENTENCES_CAP
    global ADVICE_RE, QUESTIONS_RE, HINT, REASONS, LAUNCH_RE
    values = agent_kit_values.load(cwd)
    LAUNCH_RE = launch_pattern([values, agent_kit_values.read_object(agent_kit_values.DEFAULTS_PATH) or {}])
    caps = values["caps"]
    ITEM_CAP, BRACKET_CAP, ADVICE_CAP = caps["item_words"], caps["bracket_words"], caps["advice_words"]
    SENTENCES_CAP, ITEMS_CAP, REPLY_SENTENCES_CAP = caps["paragraph_sentences"], caps["list_items"], caps["reply_sentences"]
    labels = values["labels"]
    ADVICE_RE = advice_pattern(labels["advice"])
    titles = r"^\s*\*\*(" + "|".join(map(re.escape, labels["questions_titles"])) + r")\*\*(?:\s*\(\d{2}:\d{2}\))?\s*$"
    titles += r"|^\s*\*\*(?:Тема|Питання|Topic|Question): [^*]+\*\*\s*$"  # the topic title of sessions on older rules
    topic = (values.get("templates") or {}).get("topic")
    prefix = topic.split("<")[0].strip() if isinstance(topic, str) else ""
    if prefix.strip("#"):  # not `# <Topic>`, which opens a whole topic; the topic title of a reply that also proposes a rule edit opens the questions too
        titles += r"|^\s*" + re.escape(prefix) + r".*$"
    QUESTIONS_RE = re.compile(titles)
    HINT, REASONS = values["texts"]["word_caps_hint"], values["texts"]["word_caps_reasons"]


configure()


def hint_path(session_id):
    """The file that holds the session's pending hint."""
    root = Path(os.environ.get("AGENT_KIT_STATE_DIR") or Path.home() / ".claude" / "agent-kit")
    return root / "word-caps" / (re.sub(r"[^\w-]", "_", session_id) + ".txt")


def read_entries(path):
    entries = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    return entries


def session_title(entries):
    """The latest custom title or agent name in the transcript."""
    title = ""
    for entry in entries:
        if entry.get("type") == "custom-title":
            title = str(entry.get("customTitle") or title)
        elif entry.get("type") == "agent-name":
            title = str(entry.get("agentName") or title)
    return title


def is_tool_result(entry):
    content = (entry.get("message") or {}).get("content")
    return isinstance(content, list) and any(isinstance(part, dict) and part.get("type") == "tool_result"
                                             for part in content)


def turn_start(entries):
    """Index of the user entry that woke the current turn (not a tool result or a host companion note)."""
    for index in range(len(entries) - 1, -1, -1):
        entry = entries[index]
        if entry.get("type") != "user" or is_tool_result(entry):
            continue
        if entry.get("turnCompanion") or entry.get("ownNote"):
            continue
        return index
    return None


def final_text(entries, start):
    """Text blocks of the turn's last assistant message."""
    last_id = None
    for entry in entries[start + 1:]:
        if entry.get("type") == "assistant":
            last_id = (entry.get("message") or {}).get("id")
    if last_id is None:
        return ""
    parts = []
    for entry in entries[start + 1:]:
        message = entry.get("message") or {}
        if entry.get("type") != "assistant" or message.get("id") != last_id:
            continue
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text") or "")
    return "\n".join(parts).strip()


def turn_captions(entries, start):
    """The captions of the turn's `SendUserFile` calls, as in the transcript."""
    captions = []
    for entry in entries[start + 1:]:
        if entry.get("type") != "assistant":
            continue
        for part in (entry.get("message") or {}).get("content") or []:
            if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "SendUserFile":
                caption = (part.get("input") or {}).get("caption")
                if isinstance(caption, str) and caption.strip():
                    captions.append(caption)
    return captions


def caption_key(text):
    """Text reduced for comparing a list item with a caption: no marks or square brackets, no leading number, lower case."""
    text = re.sub(r"</?u>|[*_`\[\]]", "", text)
    text = re.sub(r"^\s*\d+[.)]?\s*", "", text)
    return " ".join(text.split()).lower()


def is_caption_item(body, captions):
    """A list item that repeats a caption of the turn's pictures (whole, one of its lines, or its lines joined)."""
    key = caption_key(body)
    if not key:
        return False
    for caption in captions:
        lines = [caption_key(line) for line in caption.splitlines()]
        lines = [line for line in lines if line]
        joined = " ".join(lines)
        if key == joined or key in lines or (len(key) >= 3 and (key in joined or any(line in key for line in lines
                                                                                     if len(line) >= 3))):
            return True
    return False


def words(text):
    return [piece for piece in text.split() if WORD_RE.search(piece)]


def plain(text):
    """Text with markdown emphasis and inline code marks dropped (inline code stays one word per piece)."""
    return re.sub(r"[*_`]", "", text)


def content_lines(text):
    """The lines to count, with code blocks, quotes, tables, headings, title lines and launch lines left out."""
    text = LAUNCH_RE.sub("", text)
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
        label, reason = (advice.group(1), advice.group(2)) if advice.group(1) else (advice.group(3), advice.group(4))
        count = len(words(plain(reason)))
        return REASONS["advice"].format(label=label, count=count, cap=ADVICE_CAP) \
            if count > ADVICE_CAP else None
    body = plain(body)
    bracket = TRAILING_BRACKET_RE.search(body) if in_questions else None
    if bracket:
        extra = len(words(bracket.group(1)))
        if extra > BRACKET_CAP:
            return REASONS["bracket"].format(count=extra, cap=BRACKET_CAP)
        body = body[:bracket.start()]
    found = words(body)  # the whole item, not each sentence: an item is one sentence
    if len(found) > ITEM_CAP:
        return REASONS["item"].format(start=" ".join(found[:4]), count=len(found), cap=ITEM_CAP)
    return None


def caps_problem(text, cwd=None, captions=()):
    """None when the text keeps the caps, else the first miss as a short reason (`texts.word_caps_reasons`).
    `captions`: the turn's picture captions; a numbered item that repeats one is left out of every cap."""
    configure(cwd)
    in_questions = False
    paragraph = []
    blocks = []  # ("item", [text, in_questions], section) or ("prose", text, (section, in_questions))
    item = None
    section = 0

    def flush_paragraph():
        if paragraph:
            blocks.append(("prose", " ".join(paragraph), (section, in_questions)))
            paragraph.clear()

    raw = LAUNCH_RE.sub("", text)
    fenced = False
    for original, line in zip(raw.splitlines(), content_lines(text)):
        if FENCE_RE.match(original):
            fenced = not fenced
        dot = None if fenced else next(iter(question_count.dots(original)), None)
        if fenced:
            pass
        elif question_count.is_grey(original):
            line = ""
        elif dot:  # a question line: its text is a question item, a list may follow under it
            flush_paragraph()
            in_questions = True
            asked = "" if dot.count is not None else " ".join(dot.texts)
            if question_count.topic(dot):  # a story, then the question: each has the cap of an item
                question = question_count.question_part(asked)
                blocks.append(("item", [asked.partition(question)[0] if question else "", True, False], section))
                asked = question
            item = [asked, True, False]
            blocks.append(("item", item, section))
            continue
        elif QUESTIONS_RE.match(original):
            flush_paragraph()  # a paragraph right above the title is not part of the questions block
            in_questions = True
        # a topic (`# <Topic>`, the older `### ` block) has its own caps
        elif re.match(r"^\s*#(?:##)?\s", original):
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
            item = [match.group(1) if match else line.strip(), in_questions,
                    bool(match and captions and re.match(r"^\s*\d", line))]
            blocks.append(("item", item, section))
        elif item is not None and line.startswith((" ", "\t")):
            item[0] += " " + line.strip()
        else:
            item = None
            paragraph.append(line.strip())
    flush_paragraph()

    items, prose = {}, {}  # per section, outside the questions
    for kind, value, flag in blocks:
        if kind == "item":
            if value[2] and is_caption_item(value[0], captions):
                continue  # the turn's picture-captions list keeps no cap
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
            return REASONS["paragraph"].format(count=len(sentences), cap=SENTENCES_CAP)
        for sentence in sentences:
            count = len(words(sentence))
            if count > ITEM_CAP:
                return REASONS["sentence"].format(start=" ".join(words(sentence)[:4]), count=count, cap=ITEM_CAP)
    for count in items.values():
        if count > ITEMS_CAP:
            return REASONS["list"].format(count=count, cap=ITEMS_CAP)
    for count in prose.values():
        if count > REPLY_SENTENCES_CAP:
            return REASONS["reply"].format(count=count, cap=REPLY_SENTENCES_CAP)
    return None


def hint_for(text, cwd=None, captions=()):
    """The hint for a reply text, or None when it keeps the caps."""
    problem = caps_problem(text, cwd, captions)
    return None if problem is None else HINT.format(why=problem)


def check(call):
    """The hint for the turn's final reply, None when it keeps the caps, or SKIPPED for a skipped session."""
    if call.get("stop_hook_active"):
        return None
    path = call.get("transcript_path")
    if not path:
        return None
    entries = read_entries(path)
    prefixes = tuple(agent_kit_settings.load(call.get("cwd"))["skip_title_prefixes"])
    if prefixes and session_title(entries).startswith(prefixes):
        return SKIPPED
    start = turn_start(entries)
    captions = turn_captions(entries, start) if start is not None else []
    text = call.get("last_assistant_message")
    if not isinstance(text, str) or not text:
        # the host may write the last reply to the transcript after Stop runs; its own copy comes first
        if start is None:
            return None
        text = final_text(entries, start)
    return hint_for(text, call.get("cwd"), captions)


def save(session_id, hint):
    """Keep the hint for the session's next prompt, or delete an older one when hint is None."""
    path = hint_path(session_id)
    if hint:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(hint, encoding="utf-8")
    elif path.is_file():
        path.unlink()  # a later turn ended with no hint: an older one would name the wrong reply


def on_stop(call):
    """Save the hint of a miss for the session's next prompt; the turn ends either way."""
    session_id = str(call.get("session_id") or "")
    if not session_id:
        return
    hint = check(call)
    if hint is not SKIPPED:
        save(session_id, hint)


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
