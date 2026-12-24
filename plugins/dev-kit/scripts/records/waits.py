"""How long a kind of wait took before: the label of a background run and the hint made from past runs
(plans/wait-estimates.md, «Owner's approval»).

    make_label(description)            2-3 lower-case words of an Agent or shell call's description, or None
    stems(label)                       the label's meaningful word stems (what two labels must share to match)
    past_runs(conn, project, kind)     [(label, seconds)] of the kind in the project, newest first
    hint(runs, label)                  (median s, lowest s, highest s, matched by label) or None
    hint_line(found)                   the one Ukrainian line the PreToolUse hook gives the session

A kind is a helper type, or "shell" for a background Bash or PowerShell command. A run's time: launch to its finish
notice when the store has one (background), else the result's own duration (totalDurationMs).
"""
import re
import statistics

LABEL_WORDS = 3
WORD_CHARS = 24
LAST_RUNS = 10
DROP_SLOWEST_FROM = 5
STEM_CHARS = 5
SHELL = "shell"
DEFAULT_HELPER = "general-purpose"  # an Agent call with no subagent_type runs this one
WORD = re.compile(r"[^\W_]+")
STOP_WORDS = {
    "a", "an", "the", "and", "or", "of", "to", "for", "in", "on", "with", "from", "by", "at", "into", "is", "are", "be",
    "it", "its", "this", "that", "these", "those", "all", "some", "one", "two", "new", "via", "as", "then", "per",
    "і", "й", "та", "а", "але", "в", "у", "на", "з", "із", "зі", "до", "для", "по", "що", "це", "цей", "ця", "ці", "як",
    "від", "за", "про", "під", "над", "при", "чи", "не", "його", "її", "їх", "всі", "все", "один", "одна", "нові", "новий",
}
# Endings cut before the stem is shortened: «перевірки» and «перевірка», "reviews" and "review" meet.
ENDINGS = ("ами", "ями", "ові", "еві", "ing", "ies", "ах", "ях", "ів", "ям", "ом", "ою", "ею", "ed", "es",
           "а", "я", "и", "і", "у", "ю", "е", "о", "s")


def make_label(description):
    """The first meaningful words of a description, lower case, at most 3; None when it has none."""
    if not isinstance(description, str):
        return None
    words = [word[:WORD_CHARS] for word in WORD.findall(description.lower())
             if word not in STOP_WORDS and not word.isdigit()]
    return " ".join(words[:LABEL_WORDS]) or None


def stem(word):
    for ending in ENDINGS:
        if len(word) - len(ending) >= 3 and word.endswith(ending):
            word = word[:-len(ending)]
            break
    return word[:STEM_CHARS]


def stems(label):
    return {stem(word) for word in WORD.findall((label or "").lower())
            if word not in STOP_WORDS and not word.isdigit() and len(word) >= 3}


def kind_of(tool, given):
    """The kind of a background call (its tool name and input), or None when it is not a background Agent or shell.
    A helper runs in the background unless the call says false: Claude Code no longer asks for the field."""
    if not isinstance(given, dict):
        return None
    asked = given.get("run_in_background")
    if tool in ("Agent", "Task") and asked is not False:
        kind = given.get("subagent_type")
        return kind if isinstance(kind, str) and kind else DEFAULT_HELPER
    if tool in ("Bash", "PowerShell") and asked is True:
        return SHELL
    return None


RUNS_SQL = """
SELECT label, CASE WHEN end_ts IS NOT NULL THEN (julianday(end_ts) - julianday(ts)) * 86400.0 ELSE total_ms / 1000.0 END
FROM tool_calls
WHERE project = ? AND dup = 0 AND (end_status IS NULL OR end_status = 'completed') AND {where}
  AND (end_ts IS NOT NULL OR total_ms IS NOT NULL)
ORDER BY ts DESC LIMIT 500"""


def past_runs(conn, project, kind):
    """[(label, seconds)] of finished runs of the kind in the project, newest first."""
    if kind == SHELL:
        where, args = "tool IN ('Bash', 'PowerShell') AND background = 1", ()
    elif kind == DEFAULT_HELPER:
        where, args = "tool IN ('Agent', 'Task') AND (target = ? OR target IS NULL)", (kind,)
    else:
        where, args = "tool IN ('Agent', 'Task') AND target = ?", (kind,)
    return [(label, seconds) for label, seconds in conn.execute(RUNS_SQL.format(where=where), (project, *args))
            if seconds is not None and seconds >= 0]


def hint(runs, label):
    """(median, lowest, highest, by_label) of the last runs that share a word with the label, else of all the runs; the
    slowest of 5 or more is left out. None with no runs."""
    wanted = stems(label)
    matched = [seconds for past, seconds in runs if wanted & stems(past)] if wanted else []
    chosen = matched or [seconds for _, seconds in runs]
    chosen = chosen[:LAST_RUNS]
    if not chosen:
        return None
    if len(chosen) >= DROP_SLOWEST_FROM:
        chosen = sorted(chosen)[:-1]
    return statistics.median(chosen), min(chosen), max(chosen), bool(matched)


def span(seconds):
    """A time in plain Ukrainian units: seconds below 2 minutes, else minutes."""
    if seconds < 120:
        return max(1, round(seconds)), "с"
    return max(2, round(seconds / 60)), "хв"


def hint_line(found):
    median, low, high, by_label = found
    (low_n, low_unit), (high_n, high_unit), (mid_n, mid_unit) = span(low), span(high), span(median)
    if (low_n, low_unit) == (high_n, high_unit):
        spread = f"{low_n} {low_unit}"
    elif low_unit == high_unit:
        spread = f"{low_n}-{high_n} {high_unit}"
    else:
        spread = f"{low_n} {low_unit} - {high_n} {high_unit}"
    what = "такі запуски" if by_label else "запуски цього типу"
    told = mid_n if mid_unit == "хв" else max(1, round(mid_n / 60))  # the unit of the line's «(~N хв)»
    return (f"{what} йшли {spread}, зазвичай {mid_n} {mid_unit}; у рядку для користувача пиши ~{told} хв, "
            "не межу із запасом")
