"""SessionStart (every source: startup, resume, clear, compact) and SubagentStart hook: gives the agent one short line
with the resolved agent-kit settings (scripts/agent_kit_settings.py), then the rules of `rules.md` resolved with the
merged values (scripts/agent_kit_values.py).

A helper does not see the SessionStart text, and a compacted session loses it unless the hook prints it again, so the
text is printed on every SessionStart source and on SubagentStart (docs/features/global-rules-plugin.md, "One
resolved line, no placeholders").
While `commit` or `push` is unset in every settings file, the session's line asks the agent to ask the user once and
store the answers; a helper never asks the user, so its line keeps only the resolved values. The scripts-folder part
is on Windows only, as are the two shell bans (SHELL_BANS).

Rules: a section of rules.md is given when its marker `<!-- to: ... -->` names `session` (sessions only) or `all`
(sessions and helpers); `windows` in the marker keeps it to Windows. `{{key.path}}` takes the merged value (a number
indexes a list, a whole list is joined with ", "), `{{docs}}` the plugin's docs folder; an unknown placeholder stays
as written. Setting `rules` false gives the line only.

Slots: the host replaces one hook's text over 10,000 chars with a short preview, so hooks.json runs this file 5 times
per event with the argument 0..4 (none means 0). Each run builds the same text (the line first), packs it into chunks
of at most 9,000 chars at section boundaries (a longer section at paragraphs) and prints only its own chunk, nothing
when there is none. Past 5 chunks the last one ends with a line naming rules.md to read. Never fails: any error ends with exit code 0, and a failure in
the rules part still gives the line.

Resume: a resumed session still sends its old SessionStart text (checked on two transcripts: the first request after
the resume held the old text), so on source `resume` a chunk that the transcript already holds after its last
compaction is not printed again; a changed chunk is.

Narrow helpers (NARROW and the setting `narrow_helpers`) get the line only: they work from their brief, and the rules
cost input on every turn with no gain seen (docs/findings/model-choice-experiments.md, "Narrow helpers")."""
import json
import re
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
try:
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import agent_kit_settings  # noqa: E402
except Exception:
    sys.exit(0)

RULES_PATH = PLUGIN / "rules.md"
DOCS_PATH = PLUGIN / "docs"
MARKER = re.compile(r"^<!--\s*to:\s*([^>]*?)\s*-->\s*$")
PLACEHOLDER = re.compile(r"\{\{\s*([\w.]+)\s*\}\}")
CHUNK = 9000  # the host cuts one hook's additionalContext over 10,000 chars to a preview; several hooks arrive whole
NARROW = {  # helper types with a fixed output that never talk to the user
    "dev-kit:overlap-checker", "dev-kit:question-reader", "dev-kit:records-reader", "dev-kit:mechanical-editor",
    "rules-kit:part-reader", "rules-kit:message-reader", "rules-kit:replayer", "rules-kit:talk-reader",
    "rules-kit:approver", "web-kit:shot-taker",
    "spend-kit:run-reader", "spend-kit:console-reader",
}
SLOTS = 5  # hooks.json runs this file once per slot 0..4 for each event
# The bans of hooks/windows-traps.py that agents break most, said before the command is written; the number is its
# HEREDOC_LIMIT. The full rule: docs/windows-tools.md.
SHELL_BANS = ("never a shell heredoc over 7000 characters (use the Write tool) or a /tmp path in Python code "
              "(use $CLAUDE_JOB_DIR/tmp as a C:/ path)")
OVERFLOW = "The rest of agent-kit's rules did not fit here: read {path} now (sections after this point)."


def action_part(word, value):
    if value == "self":
        return f"{word} by yourself"
    if value == "ask":
        return f"ask the user before a {word}"
    return f"{word} as your git rules say"


def setup_part():
    return ("ask the user once, in one batch, whether you commit by yourself and whether you push by yourself; "
            "do not commit or push before that answer; then write {\"commit\": ..., \"push\": ...} (values \"self\", "
            "\"ask\" or \"rules\") to .claude/agent-kit.json of the project")


def line(settings, event, windows):
    parts = [action_part(key, settings[key]) for key in ("commit", "push") if settings.get(key)]
    if event != "SubagentStart" and (not settings.get("commit") or not settings.get("push")):
        parts = [setup_part()]
    if windows and settings.get("scripts_folder"):
        folder = agent_kit_settings.expand(settings["scripts_folder"]).as_posix()
        parts.append(f"console steps for the user go as script files in {folder}, deleted and their window closed after the user confirms")
    if windows:
        parts.append(SHELL_BANS)
    return "agent-kit: " + "; ".join(parts) + "." if parts else ""


def sections(text, helper, windows):
    """The rules.md sections for the audience, markers left out."""
    kept, keep = [], False
    for row in text.splitlines():
        found = MARKER.match(row.strip())
        if found:
            words = {w.strip() for w in found.group(1).split(",")}
            keep = ("all" in words or ("session" in words and not helper)) and (windows or "windows" not in words)
            continue
        if keep:
            kept.append(row)
    return "\n".join(kept).strip()


def lookup(values, path):
    node = values
    for key in path.split("."):
        if isinstance(node, dict) and key in node:
            node = node[key]
        elif isinstance(node, list) and key.isdigit() and int(key) < len(node):
            node = node[int(key)]
        else:
            return None
    if isinstance(node, list):
        return ", ".join(str(x) for x in node)
    return None if isinstance(node, dict) or node is None else str(node)


def resolve(text, values, docs):
    def one(found):
        if found.group(1) == "docs":
            return docs
        value = lookup(values, found.group(1))
        return found.group(0) if value is None else value
    return PLACEHOLDER.sub(one, text)


def rules_text(cwd, helper, windows):
    try:
        import agent_kit_values  # noqa: E402
        values = agent_kit_values.load(cwd)
        body = sections(RULES_PATH.read_text(encoding="utf-8"), helper, windows)
        return resolve(body, values, DOCS_PATH.as_posix())
    except Exception:
        return ""


def pieces(text, budget):
    """Pieces of at most `budget` chars: the text's `## ` sections, a section over the budget split at paragraphs, a
    paragraph over it cut at lines and then at the budget."""
    blocks, current = [], []
    for row in text.split("\n"):
        if row.startswith("## ") and current:
            blocks.append("\n".join(current).strip())
            current = []
        current.append(row)
    blocks.append("\n".join(current).strip())
    out = []
    for block in filter(None, blocks):
        if len(block) <= budget:
            out.append(block)
            continue
        for para in filter(None, (p.strip() for p in block.split("\n\n"))):
            while len(para) > budget:
                cut = para.rfind("\n", 0, budget)
                cut = cut if cut > 0 else budget
                out.append(para[:cut].rstrip())
                para = para[cut:].lstrip("\n")
            if para:
                out.append(para)
    return out


def chunks(text, budget=CHUNK, slots=SLOTS, overflow_path=None):
    """The text packed in order into at most `slots` chunks of at most `budget` chars, joined at piece boundaries.
    When it needs more, the last chunk ends with OVERFLOW naming where the rest is."""
    packed = []
    for piece in pieces(text, budget):
        if packed and len(packed[-1]) + 2 + len(piece) <= budget:
            packed[-1] += "\n\n" + piece
        else:
            packed.append(piece)
    if len(packed) <= slots:
        return packed
    note = OVERFLOW.format(path=overflow_path or RULES_PATH.as_posix())
    last, room = packed[slots - 1], budget - len(note) - 2
    if len(last) > room:
        cut = last.rfind("\n\n", 0, room)
        last = last[:cut if cut > 0 else room].rstrip()
    return packed[:slots - 1] + [last + "\n\n" + note]


def already_given(transcript, text):
    """True when the session's transcript holds this SessionStart text after its last compaction. Any doubt is False:
    printing twice costs tokens, printing nothing would lose the rules."""
    found = False
    try:
        with open(transcript, encoding="utf-8") as rows:
            for row in rows:
                if '"compact_boundary"' not in row and '"hook_additional_context"' not in row:
                    continue
                data = json.loads(row)
                if data.get("type") == "system" and data.get("subtype") == "compact_boundary":
                    found = False
                    continue
                kept = data.get("attachment") if data.get("type") == "attachment" else None
                if (isinstance(kept, dict) and kept.get("type") == "hook_additional_context"
                        and kept.get("hookEvent") == "SessionStart"):
                    content = kept.get("content")
                    found = found or text in (content if isinstance(content, list) else [content])
    except Exception:
        return False
    return found


def slot_of(argv):
    try:
        return int(argv[1]) if len(argv) > 1 else 0
    except ValueError:
        return 0


def main():
    try:
        slot = slot_of(sys.argv)
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")
        event = call.get("hook_event_name") or "SessionStart"
        settings = agent_kit_settings.load(call.get("cwd"))
        windows = sys.platform == "win32"
        text = line(settings, event, windows)
        helper = event == "SubagentStart"
        kind = call.get("agent_type")
        narrow = helper and (kind in NARROW or kind in settings["narrow_helpers"])
        if settings.get("rules", True) and not narrow:
            rules = rules_text(call.get("cwd"), helper, windows)
            text = "\n\n".join(part for part in (text, rules) if part)
        parts = chunks(text) if text else []
        if slot >= len(parts):
            return
        text = parts[slot]
        if len(parts) > 1:
            # Parallel hooks may join in finish order: each part says which it is and holds whole sections.
            text = (f"[agent-kit rules, part {slot + 1} of {len(parts)}; the parts may arrive in any order, "
                    f"each holds whole sections]\n" + text)
        if event == "SessionStart" and call.get("source") == "resume" and already_given(call.get("transcript_path"), text):
            return
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}, sys.stdout,
                  ensure_ascii=False)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
