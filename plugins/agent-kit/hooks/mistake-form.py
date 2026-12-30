"""Stop hook: a reply that admits a mistake keeps the standard form, so the user never has to ask whether it will repeat.

The form (agent-kit's rules, "Process mistakes" and "Message forms"): a first line of the label of `templates.mistake`
(«**Mistake:** <what happened>»), then the cause, then what becomes of the rule, one of: the line of `templates.rule_changed`
or `templates.rule_kept`; the grey line of `templates.rule_running` (the edit is written and an approver reads it; a grey line of other
work does not count); the line of `templates.rule_passed` (the edit belongs to another project); or, for what is still asked of the
user, the rule-edit question whose label opens `templates.rule_edit`
(a dot line whose question holds those words, «● **<Topic>:** <what happened>. Write down a rule that ...?», the older
«● **Decide:** write down ...?» or «Write this down: ...?»). The labels come from `agent_kit_values.load()` merged with the plugin's own defaults, so
both the user's labels and the English ones count. A reply admits a mistake when it has the mistake label or one of
the admission phrases below (Ukrainian and English), outside code blocks and quoted lines. Such a reply that lacks the
mistake label line, a cause line after it (not one of those closing lines, a title or an advice line) or a
closing line is sent back once (`decision: block`) with
the form to use. A session that asks the user nothing (`scripts/session_kind.py`) passes the rule idea to its
lead and closes the form only with the line of `templates.rule_passed`. A text after the `stop_hook_active` retry passes, so the hook never loops. Subagents are not checked
(no SubagentStop entry). Unlike the word-caps hook it blocks: a hint for the next turn would come after the user
already had to ask whether the mistake repeats; the agent sends only the missing lines, not the reply again. Any error ends it with exit code 0 and no output."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agent_kit_values  # noqa: E402
import question_count  # noqa: E402
import session_kind  # noqa: E402

# First-person admissions only: «пропустив тест» in a report is not one, «я пропустив» is. Agreement («ти правий», "you're
# right") is none by itself: it mostly answers the user's opinion on the subject (39 of 44 real replies, 2026-12-25).
PHRASES = [
    r"моя помилка", r"мо[яї] провина", r"я помили?вс[яь]", r"я помилився", r"я помилилась", r"помилився я",
    r"(?:я )?не помітив", r"я пропустив", r"я забув", r"я поруши(?:в|ла)", r"я неправильно", r"мій недогляд", r"я зроби(?:в|ла) не те",
    # «я не перевірив» alone says honestly what is untested; right after an agreement it admits
    r"(?:ти правий|маєш рацію|ви праві)\W{1,3}я не (?:перевіри|врахува|зроби|поміти)(?:в|ла)",
    r"мій висновок (?:був )?(?:хибн|неправильн|помилков)\w*",
    r"забув (?:я|оновити|перевірити|додати|написати)", r"вибач(?:те)?\b", r"перепрошую", r"даруй",
    r"my mistake", r"my bad", r"my fault", r"i was wrong", r"i made a mistake",
    r"i missed", r"i forgot", r"i overlooked", r"i should(?:'ve| have)", r"i mis(?:read|understood)", r"\bsorry\b", r"i apologi[sz]e",
]
PHRASE_RE = re.compile(r"(?<!\w)(?:" + "|".join(PHRASES) + r")", re.IGNORECASE)
FENCE_RE = re.compile(r"^\s*(```|~~~)")
# An advice line: the bracketed one under a question («(бо ...)», «(раджу так, бо ...)») or the old «Рекомендую: ...».
ADVICE_LINE_RE = re.compile(r"\((?:бо|раджу так, бо|because|I advise yes, because)\b|"
                            r"(?:Рекомендую|Recommend|немає рекомендації|no recommendation)\b|"
                            r"(?:Чекаю на тебе|Працюю далі, коли зможеш|Waiting on you|Still working, when you can) \(\d", re.IGNORECASE)  # the count line too
HINT = ("Mistake form hook: your reply admits a mistake ({found}) but is not in the standard form of agent-kit's "
        "rules (\"Process mistakes\"): {missing}. Send only the missing lines, never the rest of the reply again: "
        "the user already saw it. The form: the first line «{mistake}», then the cause in one sentence, then the "
        "line on the rule: «{running}» while its edit runs, «{changed}» once it is in force, «{passed}» when it belongs to another "
        "project, or, only for what \"Rule edits\" still asks the user, «{rule_edit}». If the reply admits no mistake of yours (a "
        "quote, someone else's words), end the turn with no text: the user already saw it.")
LEAD_HINT = ("Mistake form hook: your reply admits a mistake ({found}) but is not in the form of agent-kit's rules "
             "(\"Process mistakes\") for a session that asks the user nothing: {missing}. Ask nothing in this chat. If the "
             "rule idea has not gone to your lead session yet, send it now the way your role says; when your role "
             "allows only one report, keep it for that report and do not send that early. Then send only the missing lines, never the rest of the reply again. The "
             "form: the first line «{mistake}», then the cause in one sentence, then the line «{passed}». If the reply "
             "admits no mistake of yours (a quote, someone else's words), end the turn with no text.")


def line_label(form):
    """The label of a fixed line's template («**Rule changed:** ...» -> «Rule changed»), '' when it has none."""
    form = question_count.old_form(form)
    return form.split(":")[0].strip(" *") if ":" in form else ""


def closing_forms():
    """(the labels of the lines that close the form with no question, the words that open the running rule edit, the user's templates)."""
    sources = [(values.get("templates") or {}) for values in
               (agent_kit_values.load(), agent_kit_values.read_object(agent_kit_values.DEFAULTS_PATH) or {})]
    closed = [line_label(str(forms.get(name) or "")) for forms in sources for name in ("rule_changed", "rule_kept", "rule_passed")]
    running = [question_count.GREY_RE.match(str(forms.get("rule_running") or "").strip()) for forms in sources]
    return [label for label in closed if label], [found.group(1).split("(")[0].strip() for found in running if found], sources[0]


def passed_labels():
    """(the labels of the line that says the rule idea went to the lead, the user's template of it)."""
    user = agent_kit_values.load()
    sources = [user, agent_kit_values.read_object(agent_kit_values.DEFAULTS_PATH) or {}]
    forms = [str((values.get("templates") or {}).get("rule_passed") or "") for values in sources]
    old = [question_count.old_form(form) for form in forms]
    return [form.split(":")[0].strip(" *") for form in old if ":" in form], forms[0]


def edit_label(template):
    """The words that open the rule-edit question: the label («Записати: <idea>?»), or, in a dot line
    («● **<Тема>:** <що сталося>. Записати правило, що <idea>?»), the words before «правило» or the idea; '' when the template has neither."""
    found = question_count.dots(template)
    if found:
        return question_count.question_part(" ".join(found[0].texts)).split("<")[0].split(" правило")[0].split(" a rule")[0].strip(" :")
    return template.split(":")[0].strip(" *") if ":" in template else ""


def labels():
    """(mistake labels, words that open the rule-edit question, the user's mistake template, the user's rule-edit template)."""
    sources = [agent_kit_values.load(), agent_kit_values.read_object(agent_kit_values.DEFAULTS_PATH) or {}]
    mistakes, edits = [], ["Write this down", "write down", "записати"]  # the first is the older neutral label, which sessions on older rules still write
    for values in sources:
        templates = values.get("templates") or {}
        mistake = str(templates.get("mistake") or "")
        if ":" in mistake:
            mistakes.append(mistake.split(":")[0].strip(" *"))
        edits.append(edit_label(str(templates.get("rule_edit") or "")))
    user = sources[0].get("templates") or {}
    return [m for m in mistakes if m], [e for e in edits if e], str(user.get("mistake") or ""), \
        str(user.get("rule_edit") or "")


def prose(text):
    """The text with code blocks and quoted lines left out."""
    lines, fenced = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fenced = not fenced
            continue
        if fenced or line.lstrip().startswith(">"):
            continue
        lines.append(line)
    return lines


def is_cause(line, edits):
    """A line after the mistake line that is not a grey or dot line, the rule-edit question, a title or an advice line."""
    if question_count.is_grey(line) or question_count.dots(line):
        return False
    bare = re.sub(r"[*_`]", "", line).strip()
    bare = re.sub(r"^\d+[.)]\s*", "", bare)
    if not re.search(r"\w", bare) or bare.endswith(":") and len(bare.split()) <= 2:
        return False
    if any(re.match(re.escape(label) + r":", bare, re.IGNORECASE) for label in edits):
        return False
    return not ADVICE_LINE_RE.match(bare)


def check(text, mistakes, edits, passed=None, closed=(), running=()):
    """None when the reply passes, else (what admits, what is missing). `closed`: the labels that close the form with no question;
    `running`: the words that open the grey line of a running rule edit. `passed`: the labels that close the form in place
    of the rule-edit question, in a session that asks the user nothing."""
    lines = prose(text)
    body = question_count.old_form("\n".join(lines))
    plain = re.sub(r"[*_`]", "", body)
    label_at = None
    for index, line in enumerate(lines):
        bare = re.sub(r"[*_`]", "", line).strip()
        if any(bare.startswith(label + ":") for label in mistakes):
            label_at = index
            break
    phrase = PHRASE_RE.search(plain)
    if label_at is None and not phrase:
        return None
    found = phrase.group(0) if phrase else "the mistake label"
    missing = []
    if label_at is None:
        missing.append("no mistake line")
    elif not any(is_cause(line, [*edits, *(passed or []), *closed]) for line in lines[label_at + 1:]):
        missing.append("no cause")
    asked = [text for item in question_count.dots(text) for text in item.texts] if passed is None else []
    settled = passed is None and (
        any(re.sub(r"[*_`]", "", line).strip().removeprefix("- ").casefold().startswith(f"{label}:".casefold()) for line in lines for label in closed)
        or any(question_count.runs(line) and question_count.GREY_RE.match(line.strip()).group(1).strip().casefold().startswith(word.casefold())
               for line in lines for word in running))
    if not (settled or any(re.search(r"(?<!\w)" + re.escape(label) + r":", plain, re.IGNORECASE) for label in (edits if passed is None else passed))
            or any(re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", question_count.question_part(question), re.IGNORECASE)
                   for question in asked for label in edits)):
        missing.append("no line on what becomes of the rule" if passed is None else "no line that the rule idea went to your lead")
    return (found, ", ".join(missing)) if missing else None


def final_text(path):
    """Text of the transcript's last assistant message after the last real user message."""
    word_caps_path = Path(__file__).resolve().parent / "word-caps.py"
    import importlib.util
    spec = importlib.util.spec_from_file_location("agent_kit_word_caps_for_mistakes", word_caps_path)
    word_caps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(word_caps)
    entries = word_caps.read_entries(path)
    start = word_caps.turn_start(entries)
    return "" if start is None else word_caps.final_text(entries, start)


def on_stop(call):
    if call.get("stop_hook_active"):
        return None
    text = call.get("last_assistant_message")
    if not isinstance(text, str) or not text:
        path = call.get("transcript_path")
        if not path or not Path(path).is_file():
            return None
        text = final_text(path)
    if question_count.is_paused(text):  # a send-back after the pause line costs a pass on a full chat
        return None
    mistakes, edits, mistake_form, edit_form = labels()
    passed, passed_form = passed_labels() if session_kind.asks_nobody(call) else (None, "")
    closed, running, forms = closing_forms()
    miss = check(text, mistakes, edits, passed, closed, running)
    if not miss:
        return None
    if passed is not None:
        return {"decision": "block", "reason": LEAD_HINT.format(
            found=miss[0], missing=miss[1], mistake=mistake_form or "**Mistake:** <what happened>", passed=passed_form)}
    reason = HINT.format(found=miss[0], missing=miss[1], mistake=mistake_form or "**Mistake:** <what happened>",
                         rule_edit=edit_form or "Write this down: <idea>?", running=forms.get("rule_running") or "",
                         changed=forms.get("rule_changed") or "", passed=forms.get("rule_passed") or "")
    return {"decision": "block", "reason": reason}


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        out = on_stop(call)
    except Exception:
        return
    if out:
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump(out, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
    sys.exit(0)
