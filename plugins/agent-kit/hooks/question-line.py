"""Stop and UserPromptSubmit hook: a reply that asks the user something shows it in dot lines or ends with the count line,
so the number of open questions is never lost (agent-kit's rules, "The count line"; the reader: `scripts/question_count.py`).

Stop: a reply that shows a question (a question block, a request to act, a last line that ends with «?») with no dot line and no
count line (either label) as its last line, one whose number is below the questions it shows, or any reply whose count line has a
number above 0 and does not name what waits (without the dot: before its « - »), is sent back once (`decision:
block`): the session sends only the missing line. Never a second time in a turn (`stop_hook_active`), never for a
reply of service lines only, and only in a session that was given the rule: its transcript holds the heading of the
rule, put there by `session-line.py`. So a session that still runs on older rules is left alone. The run also keeps
the count of the session (`<state root>/question-line/<session id>.json`, the state root env AGENT_KIT_STATE_DIR, else
~/.claude/agent-kit).
A session that asks the user nothing (`scripts/session_kind.py`) is never told to add the line: a question in its reply is
sent back once, to go to its lead, and the reply ends with the line of no open question.
UserPromptSubmit: when the user writes while questions are open, one short note reminds the session to end with the
line if any still is; no note after a bare yes or no that answers them all.

Any error ends it with exit code 0 and no output, so the reply passes."""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agent_kit_values  # noqa: E402
import question_count  # noqa: E402
import session_kind  # noqa: E402

HEADING = "## The count line"  # the section of rules.md that a session on the new rules holds in its transcript
QUIET_HEADING = "## Questions to the user"  # and the one a session that asks the user nothing holds
NAMED_RE = re.compile(r":\*\*\s*[^\s-].*? - \S")  # «...:** <what waits> - <how to answer>»
# After the dot the line has no « - <how to answer>»; how to answer alone still names nothing.
DOT_NAMED_RE = re.compile(r":\*\*\s*(?!-|так чи ні|yes or no|прийма\w+ (?:мою|мої)|do you accept|відповідай|answer in words)\S", re.I)
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,100}$")
BARE = {"так", "ні", "ага", "угу", "да", "ок", "окей", "добре", "yes", "yeah", "yep", "no", "nope", "ok", "okay", "+", "-"}
HINT = ("Count line hook: {why} (agent-kit's rules, \"The count line\"). The user already saw the reply: do not repeat "
        "it. Send only that last line (and what another hook asks for now), its number being every question that "
        "still waits on the user, those of earlier replies included, for example: {example}. While your own helper or run "
        "still works, {working}. If nothing waits on "
        "the user (the hook took a quote for a question), send only: {none}")
LEAD_HINT = ("Count line hook: your reply asks the user something, and this session asks the user nothing (agent-kit's rules, "
             "\"Questions to the user\"). If the question has not gone to your lead session yet, send it there now the way "
             "your role says. Do not repeat the reply. Then send only this line (and what another hook asks for now): {none}")
NOTE = ("{count} question(s) to the user were open before this message: end your reply with the count line if any still "
        "is; one about a thing this message makes you change or redo is closed and not counted "
        "(agent-kit's rules, \"The count line\").")


def state_path(session):
    root = Path(os.environ.get("AGENT_KIT_STATE_DIR") or Path.home() / ".claude" / "agent-kit")
    return root / "question-line" / f"{session}.json"


def load(session):
    try:
        found = json.loads(state_path(session).read_text(encoding="utf-8"))
        return int(found["open"]), int(found["advice"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0, 0


def save(session, count, advice):
    path = state_path(session)
    if not count:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"open": count, "advice": advice}), encoding="utf-8")


def has_rule(transcript, heading=HEADING):
    """Whether the session was given the rule of the count line (or the section of another `heading`): a session-start
    text that holds it."""
    with open(transcript, encoding="utf-8", errors="replace") as rows:
        return any(heading in row and '"hook_additional_context"' in row and '"SessionStart"' in row for row in rows)


def example(count, key=""):
    templates = agent_kit_values.load().get("templates") or {}
    key = key or {0: "count_none", 1: "count_one"}.get(count, "count_line")
    found = templates.get(key) or count and templates.get("count_line")
    return str(found or f"**Waiting on you (<N>):** {'...' if count else 'nothing'}").replace("<N>", str(count))


def working(count):
    """How a reply says that the session's own work goes on: a label of the count line in values with
    `templates.count_working`, else the status line under it."""
    templates = agent_kit_values.load().get("templates") or {}
    if templates.get("count_working"):
        return f"its label is the one of {example(count, 'count_working')}, unless your role's rules set the label"
    return f"your status line ({templates.get('status') or '**Working:** ...'}) stands under it"


def unnamed(text, line):
    """Whether the reply's count line counts a question and does not say what waits."""
    rows = [(row, question_count.old_form(row).strip()) for row in question_count.visible_lines(text)]
    rows = [(row, old) for row, old in rows if question_count.parse_line(old)]
    if not line or not line.n or not rows:  # with no count line the dot lines show the questions themselves
        return False
    row, old = rows[-1]
    return not (NAMED_RE if row.strip() == old else DOT_NAMED_RE).search(old)


def is_script_run(call):
    """Whether this is a `claude -p` run, whose last reply is a script's result: a send-back would replace it. PC
    Service runs the same way, in the home folder, and talks with the user."""
    home = os.path.normcase(str(Path.home()))
    return (os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli"
            and os.path.normcase(os.path.normpath(str(call.get("cwd") or ""))) != home)


def on_stop(call):
    session, text = str(call.get("session_id") or ""), call.get("last_assistant_message")
    if not SAFE_ID.match(session) or not isinstance(text, str) or question_count.is_service(text):
        return None
    line, asks = question_count.count_line(text), question_count.asks(text)
    again = bool(call.get("stop_hook_active"))
    if session_kind.asks_nobody(call):
        save(session, 0, 0)
        if again or not (asks or line and line.n) or is_script_run(call) or not has_rule(call["transcript_path"], QUIET_HEADING):
            return None
        return {"decision": "block", "reason": LEAD_HINT.format(none=example(0))}
    if line:
        save(session, line.n, line.advice)
    elif asks or not again:  # the short text after a send-back says nothing about the questions before it
        save(session, asks, asks)
    if question_count.is_paused(text):  # a send-back after the pause line costs a pass on a full chat
        return None
    if question_count.old_form(text).lstrip().startswith("**Тест пушу:**"):  # a push test step has its own form (dev-kit's push test)
        return None
    bare = unnamed(text, line)
    if again or not (bare or asks and not (line and line.n >= asks)) or is_script_run(call) or not has_rule(call["transcript_path"]):
        return None
    why = ("your count line does not say what waits on the user: name it in a few words right after the label" if bare
           else f"your reply shows {asks} question(s), and its last line counts {line.n}" if line
           else "your reply asks the user something with no question line of the rules and does not end with the count line")
    count = max(asks, line.n if line else 0)
    return {"decision": "block", "reason": HINT.format(why=why, example=example(count), working=working(count), none=example(0))}


def on_prompt(call):
    session, text = str(call.get("session_id") or ""), str(call.get("prompt") or "").strip()
    if not SAFE_ID.match(session) or text.startswith(session_kind.NOT_USER):
        return None
    count, advice = load(session)
    own = "\n".join(row for row in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines()
                    if not row.strip().startswith(">"))
    words = re.findall(r"\w+|[+-]", own.lower())
    if words and all(word in BARE for word in words):
        count -= advice
    if count <= 0 or not has_rule(call["transcript_path"]):
        return None
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": NOTE.format(count=count)}}


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        out = on_prompt(call) if call.get("hook_event_name") == "UserPromptSubmit" else on_stop(call)
        if out:
            sys.stdout.reconfigure(encoding="utf-8")
            json.dump(out, sys.stdout, ensure_ascii=False)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
