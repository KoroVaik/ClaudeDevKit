"""Talk rules checked by script on every reply to the owner, with no model and no owner correction needed.

A reply is the last assistant text of a turn the owner opened (`parts.prompt_kind` "owner": a `user` line with
`origin.kind: "human"`); a turn ends at the next owner message, slash command or message of another kind. Only the
sessions the owner talks with are checked: the caller leaves out subagent files and «Retro:» or «Docs:»
sessions, and drops a hit with `first_prompt` in a session whose title starts with STARTED_BY_SESSION (an «M:» or a
«Discuss:» session gets its first prompt from the lead, not from the owner; the old «C:» and «Обговорення:» count too).

Before any check the text that is not the agent's own prose is left out: fenced code, inline code, quote lines (`>`),
table rows, and text in «», “” or "" quotes (a verbatim quote may keep a dash).
Checks, each the finding kind `talk <check>`:
- `dash`: an em dash or an en dash;
- `long reply`: a block (the reply, or one topic of it: `# <Topic>`, the older `### ` block) with more than MAX_SENTENCES
  sentences of prose; grey lines, dot lines (a question), list items, headings, the closing question and the recommendation, hint and launch lines
  (SKIP_LINE: «**Помічник:**», «**Запущено:**», «**Зроби:**», the advice line «(бо ...)» or «(раджу так, бо ...)»,
  their English forms, and the old «Рекомендую:», «помічник:», «сесія:», «агент:», «👆») are not counted;
- `long list`: a list of more than MAX_ITEMS items; `long item`: an item over MAX_ITEM_WORDS words (a name or path is
  one word; a batch item's advice part, new or old, is not counted; nested items are left out);
- `not ukrainian`: only when the user's values force Ukrainian (`language.force` "uk", `user_values.py`): the owner's
  message is mostly Cyrillic and a prose paragraph of more than `force_when_paragraph_sentences_over` sentences is not;
The caps (MAX_SENTENCES, MAX_ITEMS, MAX_ITEM_WORDS, BRACKET_WORDS) come from the user's values too (`configure`);
- `yes-no first`: the owner asked one yes/no question (the last sentence, 2-25 words after a leading number or filler
  word, no question word first or inside it, no «чи» or "or" between two options; «що», «шо», «як», «чим» inside
  count as question words only before «же», in a phrase of ASKS_WHAT («на що», «що це за») or in a sentence of at most
  SHORT_QUESTION words with no comma) and the reply does
  not start with «так», «ні», yes or no; a reply that opens with a status or launch line (STATUS_START) is no answer
  yet and is not checked;
- `why no cause`: the owner asked «чому» (WHY_WORDS first, after a leading filler word; not «чому б», a suggestion) and the reply has a
  «Питання:» block (or the old «Відкриті питання») with no cause word (CAUSE) in its text before that block;
- `no example`: the owner said he is lost (LOST) and the reply names no example (EXAMPLE: «наприклад», «приклад», their
  English forms; a reading check «Ти мав на увазі ...?» is none, it stands only when it is unclear in what he is lost);
  a status or launch line (STATUS_START) is no answer yet here too. Only a «Discuss:» session's hits count: the caller
  drops it in others (DISCUSS_ONLY). Only a hint for the reader, never recorded as a problem (HINT_ONLY): a script
  cannot see an example given without such a word.

`rule_refs` finds the rule line of each check in the rule sets: the talk-typed Files rows of the subscriptions (their
Section, else the whole file; then the whole files of those rows) searched for the words of PROBES, the owner's global
set first, then agent-kit's set, then the rest; with no match, the owner's global set, its CLAUDE.md and the section
FALLBACK names. agent-kit's set comes from the registry, else from the agent-kit folder `user_values.agent_kit_root`
finds (an installed plugin is not a sibling the registry sees), so a rule moved from the global rules to agent-kit is
still found."""
import re
from collections import namedtuple
from pathlib import Path

import parts
import session_titles
import subscriptions
import user_values

CHECKS = ("dash", "long reply", "long list", "long item", "not ukrainian", "yes-no first", "why no cause", "no example")
DISCUSS_ONLY = ("no example",)
HINT_ONLY = {  # check -> the note after its line
    "no example": " (a hint, not a problem yet: read the reply, an example may stand there without the word)"}
DISCUSS_PREFIXES = session_titles.DISCUSS_PREFIXES
QUESTION_WORDS_MAX = 25
STARTED_BY_SESSION = session_titles.MANAGER_PREFIXES + session_titles.TALK_PREFIXES
EXCERPT_CHARS = 80


def started_by_session(title):
    """Whether another session wrote the first message of a session titled so (marks before the title are dropped)."""
    return session_titles.bare(title).startswith(STARTED_BY_SESSION)


PROBES = {  # check -> (words of the rule line, the section of the fallback); the words match agent-kit's rules.md
    "dash": ("em dash", "No em dash"),
    "long reply": ("at most {{caps.reply_sentences}}", "Reply style"),
    "long list": ("{{caps.list_items}} items", "Reply style"),
    "long item": ("at most {{caps.item_words}} words", "Reply style"),
    "not ukrainian": ("Reply in Ukrainian whenever", "Reply language"),
    "yes-no first": ("yes/no question gets", "Answering"),
    "why no cause": ('"why" gets the', "Answering"),
    "no example": ("says they are lost", "Answering"),
}
WHY_WORDS = {"чому", "навіщо", "нащо", "нахера", "чо", "why"}
QUESTION_BLOCK = re.compile(r"^\W*(((Відкриті\s+)?питання|(Open\s+)?questions?)\W*|(Питання|Тема|Topic|Question)\s*:.*)$"
                            r"|^\s*\$\\color\{\w+\}\{\\bullet\}\$",  # a dot line asks too
                            re.IGNORECASE | re.MULTILINE)  # the topic title stands for it beside a rule proposal
CAUSE = re.compile(r"(?<!\w)(бо|тому|через|причин\w*|because|since|cause\w*)(?!\w)", re.IGNORECASE)
LOST = re.compile(r"не\s+зрозумі\w*|не\s+розумі\w*|заплута\w*|don'?t\s+understand|(?<!\w)i'?m\s+lost", re.IGNORECASE)
EXAMPLE = re.compile(r"наприклад|приклад|for example|for instance|e\.g\.", re.IGNORECASE)
FALLBACK_FILE = "CLAUDE.md"
DASH = re.compile(r"[—–]")
ECHO = re.compile(r"^\s*\[SYSTEM NOTIFICATION|<task-notification>")  # the model echoed a host notice: no reply of its own
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)  # the app's `<!-- reply N -->` mark before a quoted message
FENCE = re.compile(r"```.*?(```|\Z)", re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
QUOTED = re.compile(r"«[^»\n]*»|“[^”\n]*”|\"[^\"\n]*\"")
ITEM = re.compile(r"^(\s*)([-*+•]|\d+[.)])\s+(.*)$")
HEADING = re.compile(r"^\s*#{1,6}\s")
BLOCK_HEADING = re.compile(r"^\s*#(?:##)?\s")  # a topic (`# <Topic>`) or the older `### ` block
# The two marks of chat text (agent-kit's `scripts/question_count.py`): the dot before a question, a grey service line.
DOT = r"\$\\color\{\w+\}\{\\bullet\}\$"
GREY_LINE = re.compile(r"^\s*\$\\color\{\w+\}\{(?:\\small)?\\textsf\{(.*)\}\}\$\s*$", re.MULTILINE)
SKIP_LINE = re.compile(r"^\s*" + DOT + r"|^\s*-{3,}\s*$|^\W*(Рекомендую|Recommend|немає рекомендації|no recommendation|In English:|I read it as:|"
                       r"Better:|помічник:|helper:|сесія:|session:|агент:|agent:|👆|Чекаю на підтвердження|Waiting for confirmation|"
                       # the one template of service lines (docs/features/one-look-for-service-lines.md)
                       r"(?:Помічник|Запущено|Helper|Launched|Зроби|Do):\*\*"
                       r"|(?:Чекаю на тебе|Працюю далі, коли зможеш|Waiting on you|Still working, when you can) \(\d+!?\):)"
                       r"|^\s*\((?:бо|раджу так, бо|because|I advise yes, because)(?!\w)", re.IGNORECASE)
# The advice part of a question: the old «Рекомендую: ...» or the bracketed «(бо ...)», «(раджу так, бо ...)».
RECOMMEND = re.compile(r"\b(?:Рекомендую|Recommend|немає рекомендації|no recommendation)\b"
                       r"|\((?:бо|раджу так, бо|because|I advise yes, because)(?!\w)", re.IGNORECASE)
BRACKET = re.compile(r"\([^()]*\)")
TITLE_LINE = re.compile(r"^\s*(\*\*[^*]+\*\*(?:\s*\(\d{2}:\d{2}\))?|\*[^*]+\*)\s*$")  # a bold or italic title line


def configure():
    """Set the caps and the forced language from the user's values (`user_values.load()`, read at each check)."""
    global MAX_SENTENCES, MAX_ITEMS, MAX_ITEM_WORDS, BRACKET_WORDS, FORCE_UKRAINIAN, FORCE_OVER
    values = user_values.load()
    caps, language = values["caps"], values["language"]
    MAX_SENTENCES, MAX_ITEMS, MAX_ITEM_WORDS = caps["reply_sentences"], caps["list_items"], caps["item_words"]
    BRACKET_WORDS = caps["bracket_words"]  # a question's example or consequence in brackets
    FORCE_UKRAINIAN = language.get("force") == "uk"
    FORCE_OVER = language.get("force_when_paragraph_sentences_over") or 0


configure()
SENTENCE_END = re.compile(r"(?<=[.!?…])[\"'»)\]*_]*\s+(?=[\"'«(\[*_]*[^\W_a-zа-яіїєґ])")
LETTER = re.compile(r"[^\W\d_]")
YES_NO = re.compile(r"^(так|ні|yes|no)\b", re.IGNORECASE)
LEADING = {"а", "і", "й", "ну", "так", "and", "so", "but", "ok", "ок", "okay", "окей"}
QUESTION_WORDS = {
    "що", "шо", "як", "яка", "яке", "які", "який", "якого", "якій", "якої", "якому", "яким", "якими", "якою", "яку", "чому", "чого", "навіщо", "нащо",
    "де", "куди", "звідки", "коли", "хто", "кого", "кому", "ким", "скільки", "котрий", "котра", "котре", "чий", "чия",
    "чиє", "чиї", "чим", "чо", "нахера", "нашо", "яком", "яких", "скіки", "скіко", "what", "why", "how", "where", "when", "who", "whom", "which", "whose",
}
CONJUNCTIONS = {"що", "шо", "як", "чим"}  # inside a sentence mostly "that" / "as" / "than": no question word there
# «на що ти чекаєш», «що це за процеси», «... що це значить?»: a «що» that asks also in the middle of a sentence. No «ні на
# що» ("for nothing"); «що це означає» and «що за» ask only at the end («думаю, що це означає збій» has "that").
ASKS_WHAT = re.compile(r"(?<!\w)(?:(?<!ні )(?:на|про|за|до|від|з|із|у|в|для|під|через|по|о) (?:що|шо)(?!\w)"
                       r"|(?:що|шо) (?:це|то) (?:за(?!\w)|(?:таке|значить|означає)\W*$)|(?<!, )(?:що|шо) за \w+\W*$)",
                       re.IGNORECASE)
SHORT_QUESTION = 4  # «А дизайнер що каже?»: so few words with no comma hold no "that" clause
Ref = namedtuple("Ref", "set path rel line section")


def cleaned(text):
    """The agent's own prose of a text: no code, quote lines, table rows, grey lines or quoted words (module doc)."""
    text = FENCE.sub("\n", COMMENT.sub("", text or ""))
    lines =[line for line in text.splitlines() if not line.lstrip().startswith((">", "|")) and not GREY_LINE.match(line)]
    return QUOTED.sub("", INLINE_CODE.sub("", "\n".join(lines)))


def sentences(text):
    """The sentences of a run of prose (a paragraph joined into one line)."""
    return [part for part in SENTENCE_END.split(" ".join(text.split())) if LETTER.search(part)]


def cyrillic_share(text):
    letters = LETTER.findall(text)
    return (sum("Ѐ" <= char <= "ӿ" for char in letters) / len(letters)) if letters else 0.0


def is_ukrainian(text):
    return len(LETTER.findall(text)) >= 2 and cyrillic_share(text) >= 0.5


def blocks(text):
    """The `### ` blocks of a reply (the whole reply when it has none), each a list of its lines."""
    found = [[]]
    for line in text.splitlines():
        if BLOCK_HEADING.match(line) and any(item.strip() for item in found[-1]):
            found.append([])
        found[-1].append(line)
    return found


def layout(lines):
    """`(paragraphs, lists)` of a block: prose paragraphs as joined text, lists as lists of top-level item texts."""
    paragraphs, lists = [], []
    prose, items = [], None

    def end_prose():
        if prose:
            paragraphs.append(" ".join(prose))
            prose.clear()

    for line in lines:
        item = ITEM.match(line)
        if not line.strip():
            end_prose()
            continue
        if HEADING.match(line) or SKIP_LINE.match(line) or TITLE_LINE.match(line):
            end_prose()
            items = None
            continue
        if item:
            end_prose()
            if len(item.group(1)) >= 2 and items:
                continue  # a nested item
            if items is None:
                items = []
                lists.append(items)
            items.append(item.group(3))
            continue
        if items is not None and line.startswith((" ", "\t")) and items:
            items[-1] += " " + line.strip()
            continue
        items = None
        prose.append(line.strip())
    end_prose()
    return paragraphs, lists


def without_extras(text):
    """A question's text without its «Рекомендую» part and its bracket example of at most BRACKET_WORDS words."""
    head = RECOMMEND.split(text, maxsplit=1)[0]
    return BRACKET.sub(lambda match: "" if len(match.group(0).split()) <= BRACKET_WORDS else match.group(0), head)


def item_words(item):
    return len(without_extras(item).replace("**", "").split())


def is_yes_no(text):
    """Whether an owner message is one yes/no question (module doc)."""
    found = sentences(cleaned(text).replace("\n", " "))
    if not found or not found[-1].rstrip().endswith("?") or sum(part.rstrip().endswith("?") for part in found) != 1:
        return False
    words = [word.strip(".,!?:;()*\"'").lower() for word in found[-1].split()]
    words = [word for word in words if word]
    while words and (words[0] in LEADING or words[0].isdigit()) and len(words) > 1:
        words = words[1:]
    if not 2 <= len(words) <= QUESTION_WORDS_MAX or words[0] in QUESTION_WORDS or any(
            word in QUESTION_WORDS and word not in CONJUNCTIONS for word in words[1:]) or any(
            word in CONJUNCTIONS and after == "же" for word, after in zip(words, words[1:])):  # «як же» asks how
        return False
    if ASKS_WHAT.search(found[-1]):
        return False
    if len(words) <= SHORT_QUESTION and "," not in found[-1] and any(
            word in CONJUNCTIONS and word != "чим" for word in words):  # «краще чим учора» is "than"
        return False
    return "чи" not in words[1:] and "or" not in words


ANSWER_LABEL = re.compile(r"^(відповідь|answer)\s*[:\-]\s*[*_]*\s*", re.IGNORECASE)


# The fixed lines of running work: the older labels, or a line with only the time left behind it, «Звірка питання (1 хв)».
STATUS_START = re.compile(r"^(?:(?:працює|помічник|запущено)\s*:|(?!готово:|done:)[^\n]*\((?:[^()\n]*[,\s])?~?\d+(?:[.,-]\d+)?\s*(?:с|сек|хв|год|s|sec|min|h)\b[^()\n]*\)\s*(?:\n|$))",
                          re.IGNORECASE)


def reply_start(text):
    """The first words of a reply with its Markdown marks and an «Відповідь:» label taken off."""
    text = re.sub(DOT, "", GREY_LINE.sub(r"\1", text or ""))
    start = re.sub(r"^[\s#*_>`-]+", "", text)
    return re.sub(r"^[\s*_]+", "", ANSWER_LABEL.sub("", start))


def excerpt(text, index):
    start = max(0, index - EXCERPT_CHARS // 2)
    return " ".join(text[start:start + EXCERPT_CHARS].split()).replace("|", "/")


def check_reply(owner_text, reply):
    """The checks a reply breaks: `[(check, excerpt)]`."""
    configure()
    prose = cleaned(reply)
    hits = []
    dash = DASH.search(prose)
    if dash:
        hits.append(("dash", excerpt(prose, dash.start())))
    all_blocks = blocks(prose)
    ukrainian_owner = FORCE_UKRAINIAN and is_ukrainian(cleaned(owner_text))
    for number, block in enumerate(all_blocks):
        paragraphs, lists = layout(block)
        paragraphs = [text for text in (without_extras(paragraph).strip() for paragraph in paragraphs) if text]
        counted =[sentences(paragraph) for paragraph in paragraphs]
        if number == len(all_blocks) - 1 and counted and counted[-1] and counted[-1][-1].rstrip().endswith("?"):
            counted[-1] = counted[-1][:-1]  # the closing question
        total = sum(len(found) for found in counted)
        if total > MAX_SENTENCES:
            hits.append(("long reply", f"{total} sentences: " + excerpt(" ".join(paragraphs), 0)))
        for items in lists:
            if len(items) > MAX_ITEMS:
                hits.append(("long list", f"{len(items)} items: " + excerpt(items[0], 0)))
            long_items = [item for item in items if item_words(item) > MAX_ITEM_WORDS]
            if long_items:
                hits.append(("long item", f"{item_words(long_items[0])} words: " + excerpt(long_items[0], 0)))
        if ukrainian_owner:
            for paragraph, found in zip(paragraphs, [sentences(paragraph) for paragraph in paragraphs]):
                if len(found) > FORCE_OVER and not is_ukrainian(paragraph) and cyrillic_share(paragraph) < 0.5:
                    hits.append(("not ukrainian", excerpt(paragraph, 0)))
                    break
    if is_yes_no(owner_text) and not YES_NO.match(reply_start(reply)) and not STATUS_START.match(reply_start(reply)):
        hits.append(("yes-no first", excerpt(" ".join(owner_text.split()), 0) + " -> " + excerpt(reply_start(reply), 0)))
    owner_own = cleaned(owner_text)
    first = [word.strip(".,!?:;()*\"'").lower() for word in owner_own.split()]
    first = [word for word in first if word]
    while len(first) > 1 and first[0] in LEADING:
        first = first[1:]
    block = QUESTION_BLOCK.search(prose)
    suggests = first[:1] == ["чому"] and first[1:2] in (["б"], ["би"])
    if first and first[0] in WHY_WORDS and not suggests and block and not CAUSE.search(prose[:block.start()]):
        hits.append(("why no cause", excerpt(" ".join(owner_own.split()), 0) + " -> " + excerpt(reply_start(prose), 0)))
    if LOST.search(owner_own) and not EXAMPLE.search(reply) and not STATUS_START.match(reply_start(reply)):
        hits.append(("no example", excerpt(" ".join(owner_own.split()), 0) + " -> " + excerpt(reply_start(prose), 0)))
    seen = set()
    return [hit for hit in hits if not (hit[0] in seen or seen.add(hit[0]))]


def queued_notice(entry):
    """Whether a line is a host notice queued into a running turn (a task notification as a `queued_command`)."""
    attachment = entry.get("attachment") if entry.get("type") == "attachment" else None
    return isinstance(attachment, dict) and attachment.get("type") == "queued_command" and bool(
        ECHO.search(str(attachment.get("prompt") or "")))


def owner_turns(entries, at_start=True):
    """`(prompt line, owner text, reply line, reply text, first_prompt)` of each turn the owner opened that got a reply;
    `first_prompt`: the first owner message of the file (only when the entries start the file, `at_start`)."""
    turns = []
    current = None
    seen_owner = not at_start

    def close():
        if current and current["reply"] is not None:
            turns.append((current["line"], current["text"], current["reply_line"], current["reply"], current["first"]))

    for number, entry in entries:
        kind = parts.prompt_kind(entry)
        if kind is not None:
            close()
            current = None
            if kind == "owner":
                current = {"line": number, "text": parts.text_of((entry.get("message") or {}).get("content")),
                           "reply": None, "reply_line": None, "first": not seen_owner}
                seen_owner = True
            continue
        if current is not None and queued_notice(entry):
            close()  # a task notice queued mid-turn: what follows answers it, not the owner
            current = None
            continue
        if current is None or entry.get("type") != "assistant":
            continue
        content = (entry.get("message") or {}).get("content")
        text = parts.text_of(content) if isinstance(content, list) else ""
        if text.strip() and not ECHO.search(text):
            current["reply"], current["reply_line"] = text, number
    close()
    return turns


def check_entries(entries, at_start=True):
    """The talk hits of a transcript's entries: dicts `check`, `line` (the reply's), `excerpt`, `first_prompt`."""
    hits = []
    for _, owner_text, reply_line, reply, first in owner_turns(entries, at_start):
        for check, text in check_reply(owner_text, reply):
            hits.append({"check": check, "line": reply_line, "excerpt": text, "first_prompt": first})
    return hits


AGENT_KIT = "agent-kit"


def agent_kit_set():
    """agent-kit's subscription read from the folder `user_values.agent_kit_root` finds, or None."""
    try:
        root = user_values.agent_kit_root()
        return subscriptions.load(root / subscriptions.FILE_NAME, root) if root else None
    except Exception:
        return None


def rule_refs(registry):
    """`{check: Ref}`: where each talk check's rule stands (module doc)."""
    rows = []  # (subscription, path, section or None)
    owner = parts.global_set(registry)
    sets = list(registry.sets.values())
    if AGENT_KIT not in registry.sets:
        extra = agent_kit_set()
        if extra is not None and extra.name not in registry.sets:
            sets.append(extra)
    # The global rules first, then agent-kit's, then the rest.
    for subscription in sorted(sets, key=lambda found: (found.name != owner, found.name != AGENT_KIT)):
        for rule in subscription.files:
            if rule.type == "talk":
                rows += [(subscription, path, rule.section) for path in parts.expand(subscription, rule)]
    texts = {}
    found = {}
    for whole in (False, True):
        for subscription, path, section in rows:
            if str(path) not in texts:
                texts[str(path)] = parts.read_lines(path)
            lines = texts[str(path)]
            marks = parts.headings(lines)
            span = (1, len(lines))
            if section and not whole:
                span = parts.section_range(lines, marks, section)
                if not span:
                    continue
            for check, (probe, _) in PROBES.items():
                if check in found:
                    continue
                for number in range(span[0], span[1] + 1):
                    if probe.lower() in lines[number - 1].lower():
                        found[check] = Ref(subscription.name, Path(path), subscription.rel(path), number,
                                           parts.section_of(marks, number))
                        break
    root =registry.sets[owner].root if owner else subscriptions.global_dir()
    for check, (_, section) in PROBES.items():
        found.setdefault(check, Ref(owner, Path(root) / FALLBACK_FILE, FALLBACK_FILE, 0, section))
    return found


def ref_text(ref):
    return f"{ref.rel or ref.path}:{ref.line} ({ref.section})" if ref.line else f"{ref.rel or ref.path} ({ref.section})"
