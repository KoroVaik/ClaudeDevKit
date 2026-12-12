"""PreToolUse hook for the Write and Edit tools: refuses an edit that adds a dated owner quote to a rule file, so the
history stays in git (docs/features/global-rules-plugin.md, «History stays in git»). On only when the setting
`dated_quotes_check` is true (scripts/agent_kit_settings.py); off by default.

A quote: an added paragraph (a run of added lines up to a blank line, a list item or the next `Why:` line) that holds
`Why:` (or a word of `labels.quote_why_words`), a date YYYY-MM-DD, a person (owner, or a word of
`labels.quote_person_words`, any ending) and a passage of 3+ words in «», “” or "" quotes.
Added lines: the lines of the new text not in the old one (Edit: new_string against old_string; Write: the new
content against the file on disk), so a quote the file already has never blocks.

Rule files (RULE_FILE): any CLAUDE.md; `*.md` under a `skills` folder or directly in an `agents` folder; `*.md` under
a project's `.claude` folder; the user's `~/.claude/CLAUDE.md` and `~/.claude/docs/*.md`; a plugin's top-level
`plugins/<name>/*.md` except README.md, releases and claude-facts.md. Never: PROGRESS.md, IDEAS.md, BACKLOG.md,
`plans/`, any other `docs/` file, memory files, the rest of `~/.claude`. A worktree under `.claude/worktrees/<name>/`
is judged as its own repository. Any error lets the edit through, so a hook bug never stops a session.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import agent_kit_settings  # noqa: E402

DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def configure(cwd=None):
    """The `Why:` and person words from the values `labels.quote_why_words` and `labels.quote_person_words` (a person
    word matches with any ending); the plugin's defaults are kept, so English always counts."""
    global WHY, PERSON
    why, person = {"Why"}, {"owner"}
    try:
        import agent_kit_values  # noqa: E402
        for values in (agent_kit_values.load(cwd), agent_kit_values.read_object(agent_kit_values.DEFAULTS_PATH) or {}):
            labels = values.get("labels") or {}
            why.update(w for w in labels.get("quote_why_words") or [] if isinstance(w, str) and w.strip())
            person.update(w for w in labels.get("quote_person_words") or [] if isinstance(w, str) and w.strip())
    except Exception:
        pass
    WHY = re.compile(r"\b(" + "|".join(map(re.escape, sorted(why))) + r"):")
    PERSON = re.compile(r"\b(" + "|".join(map(re.escape, sorted(person))) + r")\w*\b", re.IGNORECASE)


configure()
QUOTE = re.compile(r"«([^»]*)»|“([^”]*)”|\"([^\"]*)\"")
ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s")
NEVER_NAMES = {"progress.md", "ideas.md", "backlog.md", "memory.md"}
PLUGIN_SKIP = {"readme.md", "claude-facts.md"}
REASON = ("This edit adds a dated owner quote (`%s`) to a rule file. Put the quote and its date in the commit message; "
          "keep in the rule one short reason sentence that tells an agent what was meant.")


def parts_of(path):
    """The folder names and file name of a path, lower case, with a worktree's `.claude/worktrees/<name>/` prefix
    cut so the worktree is judged as its own repository."""
    names = [name.lower() for name in Path(str(path).replace("\\", "/")).parts]
    for index in range(len(names) - 2, -1, -1):
        if names[index] == ".claude" and index + 2 < len(names) and names[index + 1] == "worktrees":
            return names[index + 3:] if index + 3 < len(names) else []
    return names


def is_rule_file(path, home=None):
    names = parts_of(path)
    if not names or not names[-1].endswith(".md"):
        return False
    name = names[-1]
    if name in NEVER_NAMES or "memory" in names[:-1] or "plans" in names[:-1]:
        return False
    home_claude = [name.lower() for name in (Path(home or Path.home()) / ".claude").parts]
    full = [part.lower() for part in Path(str(path).replace("\\", "/")).parts]
    if full[:len(home_claude)] == home_claude:  # the user's own folder: only CLAUDE.md, docs/*.md, skills, agents
        rest = full[len(home_claude):]
        return (rest == ["claude.md"] or (len(rest) == 2 and rest[0] == "docs")
                or (rest[:1] in (["skills"], ["agents"])))
    if name == "claude.md" or "skills" in names[:-1] or (len(names) > 1 and names[-2] == "agents"):
        return True
    if ".claude" in names[:-1]:
        return True
    if "docs" in names[:-1]:
        return False
    for index in range(len(names) - 2):
        if names[index] == "plugins" and index + 3 == len(names):
            return name not in PLUGIN_SKIP and not name.startswith("releases")
    return False


def added_lines(old, new):
    """The lines of `new` that `old` does not have (counted, so a repeated line is added once more)."""
    have = Counter((old or "").splitlines())
    found = []
    for line in (new or "").splitlines():
        if have[line] > 0:
            have[line] -= 1
        else:
            found.append(line)
    return found


def paragraphs(lines):
    """Runs of added lines: a blank line, a list item or a `Why:` line starts a new run."""
    runs = [[]]
    for line in lines:
        if not line.strip():
            runs.append([])
            continue
        if (ITEM.match(line) or WHY.search(line)) and runs[-1]:
            runs.append([])
        runs[-1].append(line.strip())
    return [" ".join(run) for run in runs if run]


def dated_quote(lines):
    """The first added `Why:` text with a date, a person and a quote of 3+ words, cut short; or None."""
    for text in paragraphs(lines):
        why = WHY.search(text)
        if not why:
            continue
        tail = text[why.start():]
        if not (DATE.search(tail) and PERSON.search(tail)):
            continue
        for match in QUOTE.finditer(tail):
            quoted = next(group for group in match.groups() if group is not None)
            if len(quoted.split()) >= 3:
                return tail[:80]
    return None


def refusal(call, home=None):
    """The deny reason for a tool call, or None."""
    tool_input = call.get("tool_input") or {}
    path = tool_input.get("file_path")
    if not isinstance(path, str) or not is_rule_file(path, home):
        return None
    if call.get("tool_name") == "Write":
        try:
            old = Path(path).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            old = ""
        new = tool_input.get("content")
    else:
        old, new = tool_input.get("old_string"), tool_input.get("new_string")
    if not isinstance(new, str):
        return None
    found = dated_quote(added_lines(old if isinstance(old, str) else "", new))
    return REASON % found if found else None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if not isinstance(call, dict) or not agent_kit_settings.load(call.get("cwd")).get("dated_quotes_check"):
            return
        configure(call.get("cwd"))
        reason = refusal(call)
    except Exception:
        return
    if reason:
        json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                          "permissionDecisionReason": reason}}, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
