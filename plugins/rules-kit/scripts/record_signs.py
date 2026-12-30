"""The two signs of the 3-day `rules-kit signals` run, as finding lines for a project's own set (retro.py runs the
command, keeps the marks and writes the lines; this file holds only the pure part: what counts and how a line reads).
Records only, never a fix.

    weak_spots(root, now, days)     the files a bug-fix commit touched at least WEAK_MIN times in the last `days` days
    weak_line(project, spot, days)  the finding line of one such file
    spend_lines(project, stats, days)
                                    the `spend sign` lines from the paid-api slot's `stats --days N --project NAME --compare
                                    --json` object

Weak code spot (owner, 2026-11-29, docs/features/fix-agent-problems-in-the-retro.md): a bug-fix commit is a non-merge commit whose
subject says it is one (BUG_FIX: a clause that opens with fix, fixes, fixed, hotfix or bugfix, a label such as `retro
defects: ...`, or `виправ...`, `баг...` anywhere), not one that only has the word (`the retro fixes rules itself`, `look
fixes`, `fixes of the review`), does not open with a docs or plans label (NOTES), does not start with
`retro-fix:` (the retro's own rule fix, `skills/retro/SKILL.md` step 4; `Revert "retro-fix: ..."` too) and does not name
a `review` (a fix of what a pre-merge review found is no defect that shipped). Only the files that still exist and are
code count: docs and notes (SKIP_SUFFIXES), test files (TEST_FILE) and the release files (SKIP_NAMES) are left out, so
a release bump alone (`dev-kit 0.1.145: ...`) counts nothing; a commit that touches more than SWEEP_FILES counted files
is a sweep (a review's fixes, a rename), not a fix of a place, and counts nothing. A file with WEAK_MIN or more such
commits gets one line, newest commit first:

    - <project> | - | weak code spot | <file>: x<N> bug-fix commits in <days> days, maybe weak code structure here;
      <hash7> <subject>; ... (the first COMMITS_SHOWN)

Spend sign, kind `spend sign`, one line each, `- <project> | - | spend sign | <detail>`:
- `share rose: <X>% of the weekly limit in the last <N> days, before <Y>% (or no spend before)`: only when the share is
  at least SHARE_MIN and more than SHARE_GROWTH times the previous period's, and so are the units (the limit's size changes
  with Claude's usage offers: the same work is then another share);
- `helper <type · Model> costs more per run: <a>% -> <b>% of the weekly limit per run at its size now (x<k>), runs <n> -> <m>`: a helper
  with at least RUNS_MIN runs in both periods (fewer is noise) whose cost per run is at least PER_RUN_GROWTH times the
  previous period's;
- `biggest consumer: <helper|skill> <name>, <X>% of the weekly limit in the last <N> days; look for one saving here,
  test with a two-variant experiment`: always, when anything was spent."""
import re
from datetime import timedelta

import fixes  # the git runner

WEAK_DAYS = 30  # the history window of the weak code spot sign
WEAK_MIN = 3  # bug-fix commits of one file in the window that make a record
SWEEP_FILES = 12  # a commit that touches more counted files than this is a sweep and counts nothing
COMMITS_SHOWN = 5  # the commits a weak code spot line names
SUBJECT_CHARS = 60  # each subject cut to this many characters
# A clause opens at the subject's start or after `:`, `;`, `.` or ` - `. `fixes of/from/after ...` is a noun: what a check found.
BUG_FIX = re.compile(r"(?:^|[:;.]\s+|\s-\s+)(?:(?:hot|bug)[ -]?)?fix(?:es|ed|ing)?\b(?!\s+(?:of|from|after)\b)"
                     r"|\b(?:bug|defect)s?(?:\s+#?\d+)?(?::|\s-\s)|виправ|\bбаг(?!ато)", re.IGNORECASE)
NOTES = re.compile(r"^(docs?|plans?|backlog|progress|ideas?|task file)\b[^:;]*:", re.IGNORECASE)  # words about work, no fix
RETRO_FIX = re.compile(r'^(revert\s+")?retro-fix:', re.IGNORECASE)  # the retro's own commits (and their reverts)
REVIEW = re.compile(r"\breviews?\b", re.IGNORECASE)  # a fix of what a review found before the merge is no defect that shipped
SKIP_SUFFIXES = (".md", ".txt", ".lock")  # docs and plans are not code
TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*$|[^/]*\.tests?\.[^/]*$)", re.IGNORECASE)  # the source file is the spot
SKIP_NAMES = {"releases.json", "plugin.json", "marketplace.json", "package-lock.json"}  # a release bump
SEPARATOR = "\x1e"  # between the commits of the git output
FIELD = "\x1f"  # between a commit's hash and its subject

SHARE_MIN = 0.5  # per cent of the weekly limit: a smaller share is not worth a record
SHARE_GROWTH = 1.2  # the share rose when it is more than this many times the previous period's
RUNS_MIN = 3  # runs of a helper needed in each period before its cost per run is compared
PER_RUN_GROWTH = 1.2  # a helper costs more per run at this many times the previous period's or above


def is_bug_fix(subject):
    """Whether a commit subject names a bug fix and is no retro fix (module doc)."""
    text = subject.strip()
    return bool(BUG_FIX.search(text)) and not (NOTES.match(text) or RETRO_FIX.match(text) or REVIEW.search(text))


def counts(path):
    """Whether a changed file can show a weak code spot: code that is no release file and no test."""
    path = path.replace("\\", "/")
    name = path.rsplit("/", 1)[-1].lower()
    return name not in SKIP_NAMES and not name.endswith(SKIP_SUFFIXES) and not TEST_FILE.search(path)


def commits(root, now, days):
    """`(hash, subject, files)` of each non-merge commit of the last `days` days, newest first; [] when git fails."""
    since = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S%z")  # whole seconds: what git parses safely
    code, text = fixes.git(root, "log", f"--since={since}", "--no-merges", "--no-renames", "--name-only",
                           f"--format={SEPARATOR}%H{FIELD}%s")
    if code != 0:
        return []
    found = []
    for chunk in text.split(SEPARATOR):
        head, _, rest = chunk.strip().partition("\n")
        digest, _, subject = head.partition(FIELD)
        if digest:
            found.append((digest, subject.strip(), [line.strip() for line in rest.splitlines() if line.strip()]))
    return found


def weak_spots(root, now, days=WEAK_DAYS):
    """The files with WEAK_MIN or more bug-fix commits in the last `days` days (module doc): a list of `{"file", "count",
    "newest" (hash7 of the newest such commit), "commits": [(hash7, subject)]}`, the most commits first, then by name."""
    per_file = {}
    for digest, subject, files in commits(root, now, days):
        if not is_bug_fix(subject):
            continue
        code_files = [path for path in files if counts(path)]
        if not code_files or len(code_files) > SWEEP_FILES:
            continue
        for path in code_files:
            per_file.setdefault(path, []).append((digest[:7], subject))
    spots = [{"file": path, "count": len(found), "newest": found[0][0], "commits": found}
             for path, found in per_file.items() if len(found) >= WEAK_MIN and (root / path).is_file()]
    return sorted(spots, key=lambda spot: (-spot["count"], spot["file"]))


def clean(text, limit=SUBJECT_CHARS):
    """One line of a text without the field separator, cut to `limit` characters."""
    words = " ".join(str(text).split()).replace("|", "/")
    return words if len(words) <= limit else words[:limit - 3] + "..."


def weak_line(project, spot, days=WEAK_DAYS):
    """The finding line of one weak code spot (module doc)."""
    shown = "; ".join(f"{digest} {clean(subject)}" for digest, subject in spot["commits"][:COMMITS_SHOWN])
    return (f"- {project} | - | weak code spot | {clean(spot['file'], 200)}: x{spot['count']} bug-fix commits in "
            f"{days:g} days, maybe weak code structure here; {shown}")


def spend_lines(project, stats, days):
    """The `spend sign` lines (module doc) from the `stats --json` object; [] for nothing spent or a bad object."""
    if not isinstance(stats, dict) or not stats.get("units") or not isinstance(stats.get("limit_units"), (int, float)):
        return []
    limit = stats["limit_units"] or 1
    window = f"{days:g} days"
    lines = []

    def line(detail):
        lines.append(f"- {project} | - | spend sign | {detail}")

    share = float(stats.get("share") or 0)
    previous = stats.get("previous") or {}
    before = float(previous.get("share") or 0)
    more_work = stats["units"] > float(previous.get("units") or 0) * SHARE_GROWTH
    if share >= SHARE_MIN and share > before * SHARE_GROWTH and more_work:
        line(f"share rose: {share:.1f}% of the weekly limit in the last {window}, "
             + (f"before {before:.1f}%" if before else "no spend before"))
    for helper in stats.get("helpers") or []:
        was = helper.get("before") or {}
        if (helper.get("runs") or 0) < RUNS_MIN or (was.get("runs") or 0) < RUNS_MIN or not was.get("per_run"):
            continue
        ratio = helper["per_run"] / was["per_run"]
        if ratio >= PER_RUN_GROWTH:
            line(f"helper {clean(helper.get('type'))} · {clean(helper.get('model'))} costs more per run: "
                 f"{was['per_run'] / limit * 100:.2f}% -> {helper['per_run'] / limit * 100:.2f}% of the weekly limit "
                 f"per run at its size now (x{ratio:.1f}), runs {was['runs']} -> {helper['runs']}")
    biggest = stats.get("biggest")
    if isinstance(biggest, dict) and biggest.get("name"):
        line(f"biggest consumer: {clean(biggest.get('kind'))} {clean(biggest['name'])}, "
             f"{float(biggest.get('share') or 0):.1f}% of the weekly limit in the last {window}; look for one saving "
             f"here, test with a two-variant experiment")
    return lines
