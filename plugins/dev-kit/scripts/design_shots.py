"""Two checks of a «Design:» session: the shot of its reply, run by the Stop hook `hooks/lead-reply-form.py`, and the
start message of an item (`start_missing`), run by the PreToolUse hook `hooks/design-start.py`.

The rule: `skills/project-lead/design.md`, "Two messages per item". A turn whose text has an item line («Беру айтем:»,
«Пофіксив:», «Наступний айтем:», «Скіпаю:» at the start of a line) must have sent a picture with SendUserFile; one
picture is enough for the turn, since one screen may belong to several items. A quoted sample (`> ` or a code block)
and a label inside a sentence are not item lines."""
import re

ITEM_RE = re.compile(r"^\s*(?:[-*]\s+|\d+\.\s+)?(?:\*\*)?(Беру айтем|Пофіксив|Наступний айтем|Скіпаю)(?:\*\*)?:", re.MULTILINE)
FENCE_RE = re.compile(r"^\s*```.*?^\s*```", re.MULTILINE | re.DOTALL)
PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".webp")
REASON = ("Design shot hook: this turn names an item ({labels}) and sent no screenshot (dev-kit:project-lead, design.md, "
          "\"Two messages per item\"). Send the missing shot of each named item now with SendUserFile, the item's line "
          "as its caption. Do not send the reply again: after the shots write only the last item's line.")


def _parts(entry):
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [part for part in content or [] if isinstance(part, dict)]


def turn(entries):
    """The entries after the message that woke the turn. Host notes inside a turn (a skill's text, hook feedback) are
    `isMeta` with no origin and do not start one."""
    for index in range(len(entries) - 1, -1, -1):
        entry = entries[index]
        if entry.get("type") != "user" or any(part.get("type") == "tool_result" for part in _parts(entry)):
            continue
        if entry.get("turnCompanion") or entry.get("ownNote"):
            continue
        if entry.get("isMeta") and not entry.get("origin") and not entry.get("turnOrigin"):
            continue
        return entries[index + 1:]
    return entries


def sent_picture(entries):
    """Whether a SendUserFile call with a picture ran and was not refused."""
    parts = [part for entry in entries for part in _parts(entry)]
    failed = {part.get("tool_use_id") for part in parts if part.get("type") == "tool_result" and part.get("is_error")}
    return any(part.get("type") == "tool_use" and part.get("name") == "SendUserFile" and part.get("id") not in failed
               and any(str(name).lower().endswith(PICTURES) for name in (part.get("input") or {}).get("files") or [])
               for part in parts)


def problem(entries, last_message=""):
    """The reason to send the reply back, or None. `last_message` is the hook's `last_assistant_message`: the
    transcript may not hold it yet."""
    entries = [entry for entry in turn(entries) if not entry.get("isSidechain")]
    texts = [part.get("text") or "" for entry in entries if entry.get("type") == "assistant"
             for part in _parts(entry) if part.get("type") == "text"]
    text = FENCE_RE.sub("", "\n\n".join([*texts, last_message or ""]))
    labels = list(dict.fromkeys(ITEM_RE.findall(text)))
    if not labels or sent_picture(entries):
        return None
    return REASON.format(labels=", ".join(f"«{label}»" for label in labels))


# The start message, checked by the PreToolUse hook `hooks/design-start.py`.
# No .html here: shot scripts name a page's address («mobile.html») and write files.
CODE_RE = re.compile(r"[\w\])}-]\.(?:css|scss|less|tsx|jsx|ts|js|vue|svelte)\b(?!\.)")
CODE_FILE_RE = re.compile(r"\.(?:css|scss|less|tsx|jsx|ts|js|vue|svelte|html)$", re.IGNORECASE)
SED_RE = re.compile(r"""\bsed\s+(?:-\w+\s+)*-\w*i\S*((?:"[^"]*"|'[^']*'|[^\n;|&"'])*)""")  # its file, not one read beside it
QUOTED_RE = re.compile(r"\"[^\"]*\"|'[^']*'")
WRITE_RE = re.compile(r"\.write\(|\bwrite_(?:text|bytes)\(|\bwriteFile|\b(?:Set|Add)-Content\b|\bOut-File\b"
                      r"|>\s*[\"']?[^\s\"'|&;<>]+\.(?:css|scss|less|tsx|jsx|ts|js|vue|svelte)\b")
SCRATCH_RE = re.compile(r"[\\/]\.claude[\\/](?!worktrees[\\/])|[\\/]Temp[\\/]", re.IGNORECASE)
START = "Беру айтем"
REMINDER = ("Design start hook: this is the first front-end edit of an item, and no «Беру айтем» went out for it "
            "(dev-kit:project-lead, design.md, \"Two messages per item\"). When the edit starts a new item, send "
            "«Беру айтем: <що>. <що зроблю>» now with SendUserFile, before you go on: his own screenshot or the last shot from before the "
            "edit. When it only goes on with an item already taken, send nothing and do not mention this note.")


def is_front_edit(name, data):
    """Whether a tool call changes front-end code. These sessions edit mostly through scripts, so a shell command or a
    written script counts when it names a front-end file and writes."""
    data = data if isinstance(data, dict) else {}
    if name in ("Bash", "PowerShell"):
        text = str(data.get("command") or "")
    elif name in ("Edit", "Write"):
        path = str(data.get("file_path") or "")
        if CODE_FILE_RE.search(path):
            return not SCRATCH_RE.search(path)
        if name == "Edit" or not path.endswith((".py", ".ps1", ".sh", ".mjs")):
            return False
        text = str(data.get("content") or "")
    else:
        return False
    if any(CODE_RE.search(QUOTED_RE.sub("", found, count=1)) for found in SED_RE.findall(text)):
        return True
    return bool(CODE_RE.search(text) and WRITE_RE.search(text))


def with_shots(entries, shots):
    """The entries plus the noted item shots ([[call id, caption, time]]) the transcript does not hold yet, at the end."""
    known = {part.get("id") for entry in entries for part in _parts(entry)}
    return [*entries, *({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": shot, "name": "SendUserFile", "input": {"caption": caption}}]}}
        for shot, caption, _ in shots if shot not in known)]


def start_missing(entries, call_id=None, shots=()):
    """The reminder at the first front-end edit of an item with no «Беру айтем», or None. An item is open from «Беру
    айтем», else from its first edit, to the next other label. Without «Беру айтем» it also ends at an owner message
    after a stretch with no edit; an owner message right after edits (he picks a variant, tunes it) goes on with it.
    `call_id` is the call now asked about, `shots` the item shots noted by the hook (`with_shots`)."""
    taken = edited = recent = False  # recent: an edit since the owner's last message
    for entry in with_shots(entries, shots):
        if entry.get("isSidechain"):
            continue
        if entry.get("type") == "user" and (entry.get("origin") or {}).get("kind") == "human":
            edited, recent = recent, False
        if entry.get("type") != "assistant":
            continue
        for part in _parts(entry):
            data = part.get("input") or {}
            if part.get("type") == "tool_use":
                if call_id and part.get("id") == call_id:
                    return None if taken or edited else REMINDER  # a parallel later call may be in already
                if is_front_edit(part.get("name"), data):
                    edited = recent = True
            text = part.get("text") if part.get("type") == "text" else (
                data.get("caption") if part.get("name") == "SendUserFile" else None)
            for label in ITEM_RE.findall(FENCE_RE.sub("", text or "")):
                taken = label == START
                edited = recent = False
    return None if taken or edited else REMINDER
