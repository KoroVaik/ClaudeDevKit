"""The shot check of a «Design:» session's reply, run by the Stop hook `hooks/lead-reply-form.py`.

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
