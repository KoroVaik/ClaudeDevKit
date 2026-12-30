"""The retro's fix loop on the item files: expiry, the weekly cap, replay packets, the fix record, the post-change check,
reverts and revert requests, the done list and the spend cap. No model here; `retro.py` runs these as its commands
(`rules-kit <command>`, see its module doc) and passes the folders and the rule sets in.

Item file (`<sets folder>/<set>/items/<key>.md`, written by the retro session, `skills/retro/SKILL.md`): a `# ` title
(Ukrainian, the done list quotes it), then `- name: value` lines; this module reads and writes:

    - status: waiting | fixed | worked | reverted | second-try | parked | expired | rejected | handed | no-fix | needless | settled | closed-unchecked
    - owner-pointed: yes
    - seen: <YYYY-MM-DD> | <session title (id8)>[ / subagent <type>] | <the finding line>
    - fix: <YYYY-MM-DD> | <set> | <commit hash> | <files, relative to the set root, `, `> | <what it removed or merged>
    - revert: <YYYY-MM-DD> | <revert commit hash> | <fix hash>
    - mark: <YYYY-MM-DD[ HH:MM]> | <status> | <note>
    - point: <kind> | <place kind> | <place> | key=<key of the problem in the store>
    - change: <YYYY-MM-DD[ HH:MM]> | <source> | <interesting yes|no> | <saves or -> | <change> | <why> | <effect or ->[ | <texts>]

A `point:` line (`rules-kit change --problem`) names the problem another session's edit answers: it is a linked problem of the item
("Fix impact"), so a script can see whether it came back (`retro_checks.py`). Status `closed-unchecked`: such an edit with no
`point:` line that the weekly draw did not pick; nobody checked it.

A `change:` line is one change for the retro report (`retro.py`, "Report"; docs/features/fix-agent-problems-in-the-retro.md,
"What you see"): `source` `retro` (`fixed --change`), `session` or `sweep` (an edit another session made, later
`rules-kit change`), `handed` (it builds a finding the retro handed over) or `owner` (OWNER: an edit whose cause was the
owner's own remark or request and that he saw in the changed-rule line, `change --asked` or `describe --asked`; the report leaves it out);
`saves` the estimated share of the weekly limit it saves per week (a number, `-` for none);
`change` (the solution), `why` (the cause: the problem in plain words) and `effect` (the mechanic it fixes, `-` for none;
kept, shown nowhere) one plain Ukrainian line each, `|` made `/`. `texts`: the report's other texts, a JSON object on the
same line with those of TEXTS that are filled: `title`, `where` (who sees the change), `case`, `details`, `what_fixed`;
a `|` or a line break in them is a JSON escape, so neither splits the line; no field when none is filled (every line
before 2026-12-18). Interesting (`yes`) = it changes what the owner sees or does, or saves INTERESTING_SAVES% or
more (`interesting`). `Item.changes()` reads them; `describe` (`rules-kit describe`) rewrites the texts of one change in
every item of every set that holds it (`change_key`: the same text and moment).

Items of the old retro are read as the new ones: status `disputed` is `waiting` (the loop reviews it again), `trivial-fixed`
is `fixed` (`status_word`; the migration rewrites the status line, `normalize_text`); an old `fix:` line
`<date> | <files> (commit abc) | ...` gives its last hash as the fix commit, and one with no hash is a date-only fix: the
post-change check goes by its date and `revert` says there is nothing to revert.

A new line goes after the last `- ` line of the head (the lines before the first blank line or text line).

- Docs-run items (docs/features/fix-agent-problems-in-the-retro.md, "The docs cleanup's rule findings are fixed at once"; `docs_finding`, run by `rules-kit
  docs-finding`): a rule-text finding of the weekly docs run (`Docs: <project>`), head lines `- kind: docs run`,
  `- from: <project>` and `- seen: <YYYY-MM-DD> | docs run | <file> | <passage>` (`|` in the passage made `/`), a body
  line `Пропозиція: <change>`. A new key: status `waiting`. A known key: one more `seen:` line; an item `fixed`,
  `worked` or `rejected` is reopened to `waiting` (with a `mark:` line) only when the passage differs from its last
  docs-run `seen:` line, else nothing changes (`known`). They never expire, their fixes do not count to the cap (the
  done-list `fixed` line carries `"kind": "docs run"`), and replay writes good parts only. That they need no repeat
  sighting is the retro skill's rule: no code decides "fix now".
- Repeats (docs/features/fix-agent-problems-in-the-retro.md, "The retro looks for repeats in old rules"; `docs-finding
  --repeat`): a rule written twice or two rules that disagree, found by the retro's own search or handed over by the docs
  run: head line `- kind: repeat`, `seen:` lines with `repeat` in place of `docs run`, else a docs-run item in every way
  above, but the retro skill lands it with no replay. Its landed fix (`fixed`, or `edit_item` for one another session built) gives the closed status `settled`
  (SETTLED), which `check`, the due checks, possible breakage and the self-fix verdict rule never read: its effect is
  not checked later. `revert` makes it `rejected`: there is no second try.
- Expiry (`expire`, run by `items`): an item with status `waiting`, exactly one `seen:` line and that sighting
  EXPIRE_DAYS or more days old gets `status: expired` and a done-list line. Urgent items never wait, so never expire;
  docs-run items never expire.
- Cap (`landed`): the `fixed` and `sign added` lines of the done list for a set in the last 7 days, today included
  (only fixes `fixed` recorded with a commit), docs-run and repeat fixes left out; FIXES_PER_WEEK per set. Urgent
  fixes land over the cap (the skill says when).
- Possible breakage (`breakage`): a new finding line that names a file of a `fix:` line of an item with status
  `fixed` dated in the last BREAKAGE_DAYS days.
- Replay (`replay`): packets (`packets.write`) of the item's problem parts, found from its `seen:` lines (the session
  id8, a `subagent <type>`, a part label `skill|agent|hook <name>`, `lines <a>-<b>` or one `L<n>` when the line has
  them, else a skill or agent whose short name the line holds, else a marked part; never the bare session root; a helper named by
  its type or its file `agent-<id>` gives its own transcript, not the parent's launch), and of
  up to GOOD_MAX good parts: parts of the same skill or agent (or of the part kinds of the files `--file` names) in the
  sessions of the last GOOD_DAYS days, with no sign (`packets.mark` finds none), one per session, the problem sessions
  and «Retro:» / «Docs:» sessions (the old titles too) left out. Written to `<data>/packets/replay-<key>/`. A
  docs-run item has no problem part: only good parts are written.
- Post-change check (`check`): per item with status `fixed` (and a `worked` one that returned, "Fix impact"),
  whether its last fix commit is in the set's main
  branch (`main`, else the current branch: the owner's global folder) and since when (the oldest entry of the
  branch's reflog that holds it; no reflog: the commit's time), then the sessions started after that moment, newest
  first, CHECK_SESSIONS at most, those with the item's part kinds at work when it has any. Counted only: sessions
  `wanted` takes (the caller passes the projects whose sessions can show the set's problem, `retro.sessions_of_set`)
  that are real work (`real_work`); `has_new_sessions` counts the same sessions.
- Fix impact (`impact_lines`, printed by `check` under each item; the store opened read only, `open_store`): the
  item's linked problems are the store rows whose `item` column names it (`names_item`), their places the
  (kind, place_kind, place) triples. A place that is only a tool (`Bash`) says nothing about the problem, so there a row
  counts only with the cause of a linked one (`cause_of`: the start of the error text, else the program of a shell
  call). `returns: <n> problems after the fix` counts other rows of those places created after the fix moment,
  for the item of a project's own set only that project's rows (`returned_count`). A `worked` item is checked again only when such rows came after its last `worked` mark: it
  then also gets `returned after worked: <n> problems since <time>` (`returned_after_worked`); a new `worked` mark
  starts the count anew. `figure: before <problems>/<sessions> (<cost>), after ...; <verdict>`: after = the check's
  sessions, before = as many matching sessions started right before the moment; problems = rows of those sessions in
  the linked places (no linked problems: no `figure:` line, nothing to compare); cost = the mean `units` of
  the store view `session_overview`.
  Verdict: `not met yet (<n>/FIGURE_MIN)` below FIGURE_MIN sessions after; `not better` when problems per session did
  not drop, or `not better (worse: <signs>)` when only a quality sign got worse; `nothing to compare` with no problem on
  either side; else `better`. A cost per session up over COST_RISE (an unknown cost is no rise) gives `better, but the
  cost per session rose: check by hand` and a `before sessions:` line with the transcripts to compare, since it is the cost of whole sessions, not of the work the change touched; for a
  change meant to save (a `change:` line with `saves`) it is `not better`.
- Quality signs (`quality_of`; the store's `quality_signals`), printed as `quality: <sign> <bad>/<total> in <n> sessions ->
  ...; ...` beside the figure, a sign with no record on both sides left out: failed test runs, the owner's
  correcting messages, and bugs found after acceptance (of the accepted tasks among the sessions; `later_bugs.py`). A
  sign is worse (`got_worse`) when the mean of its share per session rose by WORSE_ERRORS standard errors or more, with
  QUALITY_MIN sessions that have it on each side: sessions, not single runs, are compared, since one long hunt for a
  bug fails many runs. The bugs of the newest tasks may not be found yet, so that sign can miss a loss.
- Handed links (`trailer_commits`, run by `rules-kit link`): a main-branch commit of the last LINK_DAYS days with a
  line `Retro-Item: <set>/<key>` gives that item a `fix:` and `change:` line (source `handed`, `edit_item`) and status
  `fixed`, once per commit (`has_fix`).
- Stale handed (`stale_handed`, also `rules-kit link`): an item with status `handed`, no `fix:` line, its last
  `mark:`, `change:` (none: `seen:`) line more than STALE_DAYS days old and no `mark:` with STALE_NOTE; `--flag` adds
  that mark (`flag_stale`, status kept) so each one is listed once.
- Revert (`revert`): `git revert --no-edit <last fix hash>` in the current folder (the global set: its folder);
  success adds a `revert:` line and sets `reverted`, or `parked` when the item was reverted before (the second try
  failed too); a failed revert is aborted, nothing recorded. A revert request of the item is removed. A park also
  asks the owner: `ask(item, why)` (from `retro.py`: a question record in the state of each project that reviews the
  set, shown by `rules-kit due` as `question`), `why` = `question_why(item)`, one Ukrainian line.
- The owner's «поверни» about one edit: `owner_undo.py` (only that edit's lines go back, status `rejected`).
- Revert request (`request`): `<data>/requests/<set>--<key>.json`; `items` of the reviewing project lists them.
- Done list: `<data>/done.jsonl`, one JSON object per action: `{"date", "set", "key", "action", "text"}` (and
  `"kind": "docs run"` or `"repeat"` on such an item's fix); `action`
  one of ACTIONS; `text` one Ukrainian line. The action `out-of-turn retro` was written by older versions of
  `retro.py` (a critical finding started a retro out of turn; its text `Позачергове ретро <project>: ...`); it is no
  longer written, its old lines still show in `rules-kit list` (the Lead shows it on the owner's ask).
- Spend cap (`budget`): the paid-api slot's command `session --id ID` (a process, `slot_plugin.run`) prints
  `~X% of the weekly limit`; over BUDGET_PCT is `over`; no share (that plugin missing or failing) is `unknown`. The command exits 0 for `under` and 1 for `over` and
  `unknown`: it fails closed, an unknown spend stops the run like an over one.
- `mark --status parked --note <reason>`: the note is the reason the done list shows; `revert` parks an item itself
  only after the second failed try.
- Edits of other sessions (docs/features/fix-agent-problems-in-the-retro.md, "Every change is checked by later
  sessions and reverted when it failed"; `edit_item`): every rule edit becomes a check
  item with status `fixed`, a `fix:` line `<date> | <set> | <hash> | <files> | <source> edit` (no git: the date-only
  form `<date> | <files> | <source> edit`) and a `change:` line. Source `session` (`rules-kit change`, item
  `edit-<date>-<hash7>`), `handed` (`change --item`: a finding the retro handed over, built by another session) or
  `sweep` (`rules-kit sweep`, item `check-<hash7>`). They never write a done-list `fixed` line, so they do not count
  to the weekly cap. The verdict `needless` («зайва»: the situation never met in a month, or the edit repeats another
  rule) is set by `mark --status needless`; `revert` then undoes the edit and the item keeps `needless` (no second
  try) with a done-list line `needless` «Прибрано зайве правило: <title>».
- Self-fix (point 9; `self_fix_refusal`, run by `rules-kit fixed`): a fix whose files include SELF_FILES of the
  rules-kit set (its retro skill and reader agents) is a self-fix. A fix touching GATE_FILES (approver, replayer) is
  always refused. A self-fix of an item that is not owner-pointed (`Item.owner_pointed`: a `- owner-pointed: yes` line,
  or a `seen:` line of an `add --owner-pointed` finding) is refused when another retro self-fix that is not
  owner-pointed landed in the last SELF_FIX_DAYS days (status not `reverted` or `rejected`), or when an earlier one
  touching one of the same files still has status `fixed` (no verdict). Owner-pointed items never count and are never
  refused; items of other sessions' edits (OTHERS_PREFIXES) are no self-fixes."""
import datetime
import json
import math
import os
import re
import sqlite3
import statistics
import subprocess
from collections import namedtuple
from pathlib import Path

import packets
import parts
import record_events
import session_titles
import slot_plugin

EXPIRE_DAYS = 14
FIXES_PER_WEEK = 5
BREAKAGE_DAYS = 14
GOOD_MAX = 5
GOOD_DAYS = 14
HELPER_FILES = 20  # helper transcripts of one type read at most for a problem part
GOOD_FILES = 80  # main transcripts read at most for good parts (newest first)
CHECK_SESSIONS = 20
FIGURE_MIN = 10  # sessions after the fix before the figure gives a verdict
CAUSE_CHARS = 60  # the start of an error text that makes two problems at one tool the same problem
SHELLS = ("Bash", "PowerShell")  # tools whose name says nothing about the call: its program does
COST_RISE = 0.10  # a cost per session up by more than this share counts as a rise
QUALITY_MIN = 5  # sessions with a quality sign on each side before it can speak against a fix
WORSE_ERRORS = 2.5  # standard errors a sign must rise by: three signs are looked at, and chance alone must not revert a fix
QUALITY_SIGNS = (("test_run", "failed test runs"), ("owner_level", "owner corrections"),
                 ("bug_after_accept", "bugs after acceptance"))
STORE_FILE = "records.sqlite"
LINK_DAYS = 60
STALE_DAYS = 7
STALE_NOTE = "stale-flagged"
TRAILER = re.compile(r"^Retro-Item:\s*([^\s/]+)/([^\s/]+)\s*$", re.M)
BUDGET_PCT = 2.0
GIT_TIMEOUT_S = 60
SPEND_TIMEOUT_S = 120
DONE_FILE = "done.jsonl"
REQUESTS_FOLDER = "requests"
PACKETS_FOLDER = "packets"  # the same folder as `rules-kit parts` (retro.PACKETS_FOLDER)
REPLAY_PREFIX = "replay-"
SKIP_TITLES = session_titles.RETRO_PREFIXES + session_titles.DOCS_PREFIXES
ACTIONS = ("fixed", "sign added", "reverted", "second try handed", "parked", "expired", "worked", "handed",
           "revert requested", "needless", "out-of-turn retro")  # the last one: old lines only (module doc)
NEEDLESS = "needless"  # the verdict «зайва»: `revert` undoes the edit and the item keeps this status
# docs/features/fix-agent-problems-in-the-retro.md, "The retro fixes itself only within limits": the files of the
# rules-kit set the retro may fix in itself (a self-fix, limited) and the gates it never fixes; paths relative
# to the rules-kit plugin folder.
SELF_FILES = ("skills/retro/SKILL.md", "agents/talk-reader.md", "agents/message-reader.md", "agents/part-reader.md",
              "agents/rule-reviewer.md")
GATE_FILES = ("agents/approver.md", "agents/replayer.md")
SELF_SET = "rules-kit"
SELF_FIX_DAYS = 7
OTHERS_PREFIXES = ("edit-", "check-")  # items of edits other sessions made (`change`, `sweep`, old hand-written ones)
OWNER_POINTED = "owner-pointed: yes"
OTHERS_FIX_ENDS = ("session edit", "handed edit", "sweep edit")  # the last field of `edit_item`'s `fix:` line
DOCS_KIND = "docs run"  # the `kind:` of a docs-run item and the `kind` of its done-list fix line
REPEAT_KIND = "repeat"  # the same for a repeat or a mismatch in rule text (module doc, "Repeats")
TEXT_KINDS = (DOCS_KIND, REPEAT_KIND)  # problems plain in the text: no expiry, no cap, no problem part
SETTLED = "settled"  # the closed status of a landed repeat fix: no later check
REOPEN_STATUSES = ("fixed", "worked", "rejected", SETTLED)  # a docs-run item reopens from these only on a changed passage
MARK_ACTIONS = {"worked": "worked", "second-try": "second try handed", "parked": "parked",
                "handed": "handed"}  # the marks that go to the done list
MARK_WORDS = {"worked": "Перевірено, зміна спрацювала", "second try handed": "Друга спроба передана Lead як задача",
              "parked": "Відкладено", "handed": "Передано як задача або дефект"}  # parked: `mark` adds the note as the reason
STATUS = re.compile(r"^- status:\s*(.*)$")
SEEN = re.compile(r"^- seen:\s*(\d{4}-\d\d-\d\d)\s*\|(.*)$")
FIX = re.compile(r"^- fix:\s*(\d{4}-\d\d-\d\d)\s*\|\s*([^|]*?)\s*\|\s*([0-9a-fA-F]{7,40})\s*\|\s*([^|]*?)\s*(?:\|.*)?$")
FIX_ANY = re.compile(r"^- fix:\s*(\d{4}-\d\d-\d\d)\s*\|")
OLD_FIX = re.compile(r"^- fix:\s*(\d{4}-\d\d-\d\d)\s*\|\s*([^|]*?)\s*(?:\|.*)?$")  # the old retro: `date | files (commit abc) | ...`
OLD_COMMIT = re.compile(r"\(\s*(?:commit\s+)?([0-9a-fA-F]{7,40}(?:\s*,\s*[0-9a-fA-F]{7,40})*)\s*\)")
OLD_STATUSES = {"disputed": "waiting", "trivial-fixed": "fixed"}  # statuses of the old retro, read as the new ones
STATUS_TEXT = re.compile(r"^(- status:\s*)(\S+)(\s*)$")
REVERT = re.compile(r"^- revert:")
ID8 = re.compile(r"\(([0-9a-f]{8})[0-9a-f-]*\)")
SUBAGENT = re.compile(r"/ subagent ([\w:.-]+)")
PART_LABEL = re.compile(r"\b(skill|agent) ([\w.-]+:[\w.-]+)")
LINES = re.compile(r"\blines (\d+)-(\d+)")
AGENT_FILE = re.compile(r"\bagent-([0-9a-f]{8,})")  # a finding's own helper transcript
LINE_REF = re.compile(r"(?<![\w-])L(\d+)\b")  # a finding's own `L265`: one line
REFLOG_TIME = re.compile(r"@\{(\d+)\}")
SHARE = re.compile(r"~?([\d.]+)% of the weekly limit")
CHANGE = re.compile(r"^- change:\s*(\d{4}-\d\d-\d\d)(?:[ T](\d\d:\d\d))?\s*\|(.*)$")
MARK = re.compile(r"^- mark:\s*(\d{4}-\d\d-\d\d)(?:[ T](\d\d:\d\d))?\s*\|\s*([^|]*?)\s*(?:\|.*)?$")
POINT = re.compile(r"^- point:\s*(?:[^|]*\|){3}\s*key=(.+)$")
BY_SCRIPT = "by script"  # the start of the note of a verdict no model gave
OWNER = "owner"  # the source of a `change:` line the owner asked for himself: never in the report
INTERESTING_SAVES = 3.0  # a hidden change saving this share of the weekly limit per week or more is interesting
TEXTS = ("title", "where", "case", "details", "what_fixed")  # the report's texts in the JSON field of a `change:` line
# saves: float or None; effect "" for none; at: the local moment (a line with no time: the start of its day); verdicts:
# `((status, verdict date or None), ...)` of the items that hold the change, filled by the report only
Change = namedtuple("Change", ("date", "source", "interesting", "saves", "change", "why", "effect", "at", *TEXTS, "verdicts"),
                    defaults=("",) * len(TEXTS) + ((),))


def moment(date_text, time_text=None):
    """A local aware datetime of a line's `YYYY-MM-DD[ HH:MM]` (no time: the start of the day), or None."""
    when = day(date_text)
    if when is None:
        return None
    clock = datetime.time()
    if time_text:
        try:
            clock = datetime.time.fromisoformat(time_text)
        except ValueError:
            pass
    return datetime.datetime.combine(when, clock).astimezone()


def stamp_text(when):
    """`YYYY-MM-DD HH:MM` for today (the time of writing, so a report can tell a change from an offer made the same
    day), `YYYY-MM-DD` for another day (a back-dated line)."""
    if when == datetime.date.today():
        return f"{when.isoformat()} {datetime.datetime.now():%H:%M}"
    return when.isoformat()


def day(value):
    try:
        return datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def status_word(status):
    """A status as the loop reads it: `disputed` of the old retro is `waiting` (the loop reviews it again),
    `trivial-fixed` is `fixed`."""
    return OLD_STATUSES.get(status.lower(), status)


def normalize_text(text):
    """An item's text with the status line of the old retro rewritten (`status_word`); the rest is kept as it is."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        match = STATUS_TEXT.match(line.rstrip("\r"))
        if match and status_word(match.group(2)) != match.group(2):
            lines[index] = f"{match.group(1)}{status_word(match.group(2))}" + ("\r" if line.endswith("\r") else "")
            break
    return "\n".join(lines)


class Item:
    """One item file: its set, key, title, status and the lines this module reads."""

    def __init__(self, path, set_name):
        self.path = Path(path)
        self.set = set_name
        self.key = self.path.stem
        try:
            self.lines = self.path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            self.lines = []

    @property
    def title(self):
        return next((line[2:].strip() for line in self.lines if line.startswith("# ")), self.key)

    @property
    def status(self):
        return status_word(next((STATUS.match(line).group(1).strip() for line in self.lines if STATUS.match(line)), "?"))

    def seen(self):
        """`[(date, rest of the line)]` of the `seen:` lines."""
        return [(day(match.group(1)), match.group(2)) for match in map(SEEN.match, self.lines) if match]

    def fixes(self):
        """`[(date, set, hash, [files])]` of the `fix:` lines, in file order. A line of the old retro (`date | files
        (commit abc) | ...`) gives the last hash of its parenthesis (set `""`); one with no hash is a date-only fix:
        its hash is None (the check goes by its date, there is nothing to revert)."""
        found = []
        for line in self.lines:
            match = FIX.match(line)
            if match:
                files = [name.strip() for name in match.group(4).split(",") if name.strip()]
                found.append((day(match.group(1)), match.group(2), match.group(3), files))
                continue
            old = OLD_FIX.match(line)
            if old:
                commit = OLD_COMMIT.search(old.group(2))
                names = OLD_COMMIT.sub("", old.group(2))
                files = [name.strip() for name in names.split(",") if name.strip()]
                last = re.split(r"\s*,\s*", commit.group(1))[-1] if commit else None
                found.append((day(old.group(1)), "", last, files))
        return found

    def changes(self):
        """`[Change]` of the `change:` lines (module doc), in file order; a line with fewer than 6 fields is skipped."""
        return [change for _, change in self.change_lines()]

    def change_lines(self):
        """`[(index in self.lines, Change)]`, as `changes`."""
        found = []
        for index, match in enumerate(map(CHANGE.match, self.lines)):
            if not match:
                continue
            fields = [field.strip() for field in match.group(3).split("|")]
            if len(fields) < 6:
                continue
            try:
                saves = None if fields[2] in ("", "-") else float(fields[2].lstrip("~").rstrip("%"))
            except ValueError:
                saves = None
            effect = fields[5]
            found.append((index, Change(day(match.group(1)), fields[0], fields[1].lower() == "yes", saves, fields[3],
                                        fields[4], "" if effect == "-" else effect,
                                        moment(match.group(1), match.group(2)), **(line_texts(fields) or {}))))
        return found

    @property
    def others_edit(self):
        """Whether the item records an edit another session made (`edit_item`): a key of OTHERS_PREFIXES, or a last
        `fix:` line ending `session edit`, `handed edit` or `sweep edit`."""
        if self.key.startswith(OTHERS_PREFIXES):
            return True
        last = [line for line in self.lines if FIX_ANY.match(line)]
        return bool(last) and last[-1].rstrip().endswith(OTHERS_FIX_ENDS)

    def worked_at(self):
        """The moment of the last `mark:` line with status `worked` (when the check confirmed the change), or None."""
        found = None
        for match in map(MARK.match, self.lines):
            if match and match.group(3).lower() == "worked":
                found = moment(match.group(1), match.group(2))
        return found

    def points(self):
        """The keys of the store problems its `point:` lines name (module doc)."""
        return [match.group(1).strip() for match in map(POINT.match, self.lines) if match]

    def closed_by_script(self):
        """Whether its last verdict came from the script alone (`close` with a BY_SCRIPT note), not from a reviewer."""
        last = [line for line in self.lines if line.startswith("- mark:")][-1:]
        return any(line.partition(" | ")[2].partition(" | ")[2].startswith(BY_SCRIPT) for line in last)

    @property
    def owner_pointed(self):
        """Whether the owner pointed at the problem (module doc, "Self-fix"): a head line `- owner-pointed: yes`, or a
        `seen:` line that carries `owner-pointed: yes` (an `add --owner-pointed` finding copied into the item)."""
        return any(line.strip() == f"- {OWNER_POINTED}" or (line.startswith("- seen:") and OWNER_POINTED in line)
                   for line in self.lines)

    @property
    def docs_run(self):
        """Whether the item came from the weekly docs run (module doc, "Docs-run items"): a `- kind: docs run` line."""
        return self.text_kind == DOCS_KIND

    @property
    def text_kind(self):
        """The item's kind when it is one of TEXT_KINDS, else None."""
        return next((kind for kind in TEXT_KINDS if any(line.strip() == f"- kind: {kind}" for line in self.lines)), None)

    @property
    def landed_status(self):
        """The status a landed fix gives the item: `settled` for a repeat (module doc, "Repeats"), else `fixed`."""
        return SETTLED if self.text_kind == REPEAT_KIND else "fixed"

    def fix_dates(self):
        return [day(match.group(1)) for match in map(FIX_ANY.match, self.lines) if match]

    def reverted_before(self):
        return any(REVERT.match(line) for line in self.lines)

    def write(self):
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")

    def set_status(self, status):
        for index, line in enumerate(self.lines):
            if STATUS.match(line):
                self.lines[index] = f"- status: {status}"
                return
        self.add(f"- status: {status}")

    def add(self, line):
        """Insert a `- ` line after the last `- ` line of the head (module doc); with none, after the title."""
        at = None
        for index, text in enumerate(self.lines):
            if text.startswith("- "):
                at = index + 1
            elif at is not None and not text.startswith("#"):
                break
        if at is None:
            at = next((index + 1 for index, text in enumerate(self.lines) if text.startswith("# ")), 0)
        self.lines.insert(at, line)


def item_paths(sets_root, key, set_name=None):
    """The item files named `key` in every set folder (or only in `set_name`)."""
    folders = [Path(sets_root) / set_name] if set_name else sorted(Path(sets_root).iterdir()) if Path(sets_root).is_dir() else []
    return [folder / "items" / f"{key}.md" for folder in folders if (folder / "items" / f"{key}.md").is_file()]


def find_item(sets_root, key, set_name=None):
    """`(Item, None)` or `(None, error text)`: no such item, or the key is in two sets and no set was given."""
    found = item_paths(sets_root, key, set_name)
    if not found:
        return None, f"no item {key}" + (f" in set {set_name}" if set_name else "")
    if len(found) > 1:
        return None, f"item {key} is in several sets ({', '.join(path.parent.parent.name for path in found)}): add --set"
    return Item(found[0], found[0].parent.parent.name), None


def items_of(sets_root, names):
    for name in names:
        folder = Path(sets_root) / name / "items"
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            yield Item(path, name)


# The done list


def record(data_dir, set_name, key, action, text, when=None, kind=None):
    """Append one action to the done list (module doc); `kind`: the TEXT_KINDS kind of the fixed item."""
    entry = {"date": (when or datetime.date.today()).isoformat(), "set": set_name, "key": key, "action": action,
             "text": " ".join(str(text).split())}
    if kind:
        entry["kind"] = kind
    with open(Path(data_dir) / DONE_FILE, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_done(data_dir, days=None, today=None):
    """The done-list entries, oldest first; with `days`, those of the last `days` days, today included."""
    path = Path(data_dir) / DONE_FILE
    try:
        raw = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return []
    since = (today or datetime.date.today()) - datetime.timedelta(days=days - 1) if days else None
    found = []
    for line in raw:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and (since is None or (day(entry.get("date")) or since) >= since):
            found.append(entry)
    return found


def list_lines(data_dir, days=None):
    """Plain lines of the done list for PC Service: `<date> | <set> | <text> (<key>, <action>)`."""
    return [f"{entry.get('date')} | {entry.get('set')} | {entry.get('text')} ({entry.get('key')}, {entry.get('action')})"
            for entry in read_done(data_dir, days)]


# Expiry, cap, breakage


def expire(data_dir, sets_root, names, today=None):
    """Expire the one-off items of the sets `names` (module doc); returns `[(set, key)]`."""
    today = today or datetime.date.today()
    done = []
    for item in items_of(sets_root, names):
        seen = item.seen()
        if item.status.lower() != "waiting" or len(seen) != 1 or not seen[0][0] or item.text_kind:
            continue
        if (today - seen[0][0]).days < EXPIRE_DAYS:
            continue
        item.set_status("expired")
        item.add(f"- mark: {today.isoformat()} | expired | seen once, not again in {EXPIRE_DAYS} days")
        item.write()
        record(data_dir, item.set, item.key, "expired",
               f"Закрито без змін, бо не повторилось {EXPIRE_DAYS} днів: {item.title}", today)
        done.append((item.set, item.key))
    return done


def landed(data_dir, name, today=None):
    """The fixes the retro landed for the set in the last 7 days, today included (the weekly cap counts them): the
    `fixed` and `sign added` lines of the done list, which `fixed` writes with the commit it recorded. The hand-written
    `fix:` lines of `check-<slug>` items (other sessions' plugin commits) are not the retro's fixes and do not count,
    nor do the fixes of docs-run and repeat items (the entry's `kind`)."""
    return sum(1 for entry in read_done(data_dir, 7, today)
               if entry.get("set") == name and entry.get("action") in ("fixed", "sign added")
               and entry.get("kind") not in TEXT_KINDS)


def recent_fixes(sets_root, names, today=None):
    """`[(set, key, [files])]` of the items with status `fixed` whose last fix is BREAKAGE_DAYS days old or less."""
    today = today or datetime.date.today()
    found = []
    for item in items_of(sets_root, names):
        fixes = item.fixes()
        if item.status.lower() == "fixed" and fixes and fixes[-1][0] and (today - fixes[-1][0]).days <= BREAKAGE_DAYS:
            found.append((item.set, item.key, fixes[-1][3]))
    return found


def breakage(line, fixes):
    """The key of the recent fix whose file the finding line names, or None."""
    text = line.replace("\\", "/")
    for _, key, files in fixes:
        if any(name and name.replace("\\", "/") in text for name in files):
            return key
    return None


# Git


def git(repo, *args):
    """`(code, stdout)` of a git command in `repo`; `(None, error)` when git cannot run."""
    try:
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=GIT_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc)
    return done.returncode, (done.stdout if done.returncode == 0 else done.stderr or done.stdout).strip()


def set_repo(subscription, global_root, cwd=None):
    """The folder a set's commits are made in: the global set's own folder, else `cwd` (the retro's worktree)."""
    if subscription is not None and Path(os.path.realpath(subscription.root)) == Path(os.path.realpath(global_root)):
        return subscription.root
    return Path(cwd or os.getcwd())


def in_worktree(repo):
    """Whether `repo` is a linked worktree (its git common dir differs from its git dir), not a main checkout."""
    code, common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    code_dir, gitdir = git(repo, "rev-parse", "--path-format=absolute", "--git-dir")
    if code != 0 or code_dir != 0:
        return False
    return Path(os.path.realpath(common)) != Path(os.path.realpath(gitdir))


def revert_refusal(repo, global_root):
    """Why a revert must not run in `repo`, or None: a revert commit in a main checkout would land on main with no
    merge, so it runs only in a worktree, except in the owner's global folder (`global_root`, its own git repo), where
    it runs in place."""
    if Path(os.path.realpath(repo)) == Path(os.path.realpath(global_root)) or in_worktree(repo):
        return None
    return (f"{repo} is a main checkout, not a worktree: a revert there would land on main with no merge; "
            f"call EnterWorktree first and run the revert there")


def uncommitted(repo, files):
    """The files (of `files`, relative to `repo`) that have uncommitted changes, or None when git cannot tell. The
    global set is edited in place in the owner's own repository, so a file the owner is changing is never touched."""
    code, out = git(repo, "status", "--porcelain", "--", *files)
    if code != 0:
        return None
    return [line.strip().split(None, 1)[-1].strip('"') for line in out.splitlines() if line.strip()]  # `XY path`


def commit_files(repo, files, message):
    """Commit only `files` in `repo` (`git commit -- <files>`: whatever else is staged or changed there stays out);
    `(hash, None)` or `(None, error)`."""
    code, out = git(repo, "add", "--", *files)
    if code != 0:
        return None, f"git add failed in {repo}: {out}"
    code, out = git(repo, "commit", "-q", "-m", message, "--", *files)
    if code != 0:
        return None, f"git commit failed in {repo}: {out}"
    code, head = git(repo, "rev-parse", "HEAD")
    return (head, None) if code == 0 else (None, f"git rev-parse failed in {repo}: {head}")


def restore_files(repo, files):
    """Undo the uncommitted edit of `files` only (a rejected fix): `git checkout HEAD -- <files>`, which also drops a
    staged change; `(True, '')` or `(False, error)`."""
    code, out = git(repo, "checkout", "HEAD", "--", *files)
    return (code == 0), ("" if code == 0 else f"git checkout failed in {repo}: {out}")


def main_branch(repo):
    """The repo's default branch as a local branch name: the one `origin/HEAD` points at, else an existing `main`,
    else `master`; never the current work branch (`None` when none of them is there)."""
    names = []
    code, head = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    if code == 0 and head.strip().startswith("origin/"):
        names.append(head.strip()[len("origin/"):])
    for name in names + ["main", "master"]:
        if git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}")[0] == 0:
            return name
    return None


class Branch:
    """The main branch of a repository, read once: its name (None: no repository or branch), its reflog `[(commit,
    unix time text)]` newest first, and the commit graph behind the branch and the reflogs."""

    def __init__(self, repo):
        self.repo = repo
        self.name = main_branch(repo)
        self.log = []
        self.children = {}  # commit -> the commits that have it as a parent
        self.tip = None
        if not self.name:
            return
        ref = f"refs/heads/{self.name}"
        code, tip = git(repo, "rev-parse", "--verify", "--quiet", ref)
        self.tip = tip if code == 0 else None
        code, log = git(repo, "reflog", "show", "--date=unix", "--format=%H %gd", ref)
        for line in log.splitlines() if code == 0 else []:  # `%gd` with unix dates: `main@{<seconds>}`
            head, _, name = line.partition(" ")
            stamp = REFLOG_TIME.search(name)
            if not stamp:
                break
            self.log.append((head, stamp.group(1)))
        # `--reflog` takes the heads a reset left behind too; a pruned one is missing from the graph
        code, graph = git(repo, "rev-list", "--parents", "--ignore-missing", "--reflog", ref)
        for line in graph.splitlines() if code == 0 else []:
            commit, *parents = line.split()
            self.children.setdefault(commit, [])
            for parent in parents:
                self.children.setdefault(parent, []).append(commit)

    def holders(self, commit):
        """The commits whose history holds `commit` (a full hash), itself included; empty: not in the graph."""
        if commit not in self.children:
            return set()
        found, queue = {commit}, [commit]
        while queue:
            for child in self.children[queue.pop()]:
                if child not in found:
                    found.add(child)
                    queue.append(child)
        return found

    def reached(self, commit):
        """`reached` of one commit (a short or a full hash)."""
        if not self.name:
            return None, None
        code, full = git(self.repo, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
        holders = self.holders(full) if code == 0 else set()
        if self.tip not in holders:
            return self.name, None
        moment = None
        for head, stamp in self.log:
            if head not in holders:
                break
            moment = stamp
        if moment is None:
            code, moment = git(self.repo, "show", "-s", "--format=%ct", full)
            if code != 0:
                return self.name, None
        try:
            return self.name, datetime.datetime.fromtimestamp(int(moment.strip()), datetime.timezone.utc)
        except ValueError:
            return self.name, None


def reached(repo, commit, reads=None):
    """`(branch, datetime)` when `commit` is in the repo's main branch (module doc, "Post-change check"); `(branch,
    None)` when it is not yet; `(None, None)` when the repo or branch cannot be read."""
    return (reads or Reads()).branch(repo).reached(commit)


# What a check needs of one transcript; `real`: `counted`
Session = namedtuple("Session", "begin title real")


class Reads:
    """What the checks of one command read, each thing once: the branch of each repository, the list of transcripts and
    the few facts of each transcript (never its entries: the files are gigabytes together). Made per command, so the
    next one sees new commits and sessions."""

    def __init__(self):
        self.branches = {}
        self.listed = {}
        self.sessions = {}
        self.kinds = {}

    def branch(self, repo):
        key = str(repo)
        if key not in self.branches:
            self.branches[key] = Branch(repo)
        return self.branches[key]

    def transcripts(self, projects_root, since=None):
        """`main_transcripts`."""
        key = str(projects_root)
        if key not in self.listed:
            self.listed[key] = main_transcripts(projects_root)
        return [row for row in self.listed[key] if since is None or row[0] >= since]

    def session(self, main, kinds=False):
        """The `Session` of a transcript; `kinds`: its part kinds will be asked too, so one read serves both."""
        if main not in self.sessions:
            entries = parts.read_file(main)
            self.sessions[main] = Session(started(entries), parts.title_of(entries).strip(), counted(entries))
            if kinds and self.sessions[main].real:
                self.kinds[main] = at_work(main, entries)
        return self.sessions[main]

    def kinds_of(self, main):
        if main not in self.kinds:
            self.kinds[main] = at_work(main, parts.read_file(main))
        return self.kinds[main]


# Transcripts


def main_transcripts(projects_root, since=None):
    """`[(mtime, path)]` of the main transcripts, newest first; with `since` (a timestamp) those changed after it."""
    found = []
    for path in Path(projects_root).glob("*/*.jsonl") if Path(projects_root).is_dir() else []:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if since is None or mtime >= since:
            found.append((mtime, path))
    return sorted(found, reverse=True)


def started(entries):
    """The time of a transcript's first dated line, or None."""
    for _, entry in entries:
        stamp = packets.parse_time(entry.get("timestamp")) if entry.get("timestamp") else None
        if stamp:
            return stamp if stamp.tzinfo else stamp.replace(tzinfo=datetime.timezone.utc)
    return None


def kinds_at_work(found):
    return {(part.kind, part.name) for part in found if part.kind in ("skill", "agent") and part.name}


def subagent_files(main):
    return sorted((Path(main).with_suffix("") / "subagents").glob("*.jsonl"))


def at_work(main, entries):
    """The `(kind, name)` of the skills and agents at work in a session, its subagent files included."""
    return kinds_at_work(parts.split(entries)) | {("agent", parts.agent_type(path)) for path in subagent_files(main)}


# Replay


def seen_place(text):
    """`(id8, subagent type, (kind, name), (start, end))` a `seen:` line names; parts it does not name are None."""
    id8 = ID8.search(text)
    agent = SUBAGENT.search(text)
    label = PART_LABEL.search(text.split("| part:", 1)[-1] if "| part:" in text else text)
    lines = LINES.search(text)
    line = None if lines else LINE_REF.search(text)
    return (id8.group(1) if id8 else None, agent.group(1) if agent else None,
            (label.group(1), label.group(2)) if label else None,
            (int(lines.group(1)), int(lines.group(2))) if lines else
            (int(line.group(1)), int(line.group(1))) if line else None)


def pick_part(found, entries, registry, own, kind_name, lines, text=""):
    """The part a sighting names: by its first line, else its label, else a skill or agent whose short name the
    finding's text holds, else the first marked body part; None when nothing names one. Never the bare root: its
    excerpt is the session's start (hook lines), so a replayer could only answer `misses` on it."""
    if lines:
        hit = [part for part in found if part.start == lines[0]] or [
            part for part in found if part.start <= lines[0] <= part.end]
        if hit:
            return parts.body(max(hit, key=lambda part: part.depth)), None
    if kind_name:
        hit = [part for part in found if (part.kind, part.name) == kind_name]
        if hit:
            return hit[0], None
    words = set(re.findall(r"[\w.-]+", text.lower()))
    hit = [part for part in found if part.kind in ("skill", "agent") and part.name
           and part.name.rpartition(":")[2].lower() in words]
    if hit:
        return hit[0], None
    marked = packets.mark(entries, found, registry, own)
    if marked:
        return marked[0].part, marked[0]
    return None, None


def helper_paths(main, kind):
    """`(path, "agent", type)` of the transcripts of a session's helpers of type `kind`."""
    return [(path, "agent", kind) for path in subagent_files(main) if parts.agent_type(path) == kind]


def named_agent_file(main, text):
    """The transcript of the helper a finding names by its file (`agent-<id>`, a workflow's too), or None."""
    match = AGENT_FILE.search(text)
    folder = Path(main).with_suffix("") / "subagents"
    return next(iter(sorted(folder.rglob(f"agent-{match.group(1)}*.jsonl"))), None) if match and folder.is_dir() else None


def file_kinds(registry, files):
    """The `(kind, name)` part kinds of the Files rows that own these files."""
    kinds = set()
    for name in files:
        owner = registry.owner(name)
        if owner:
            kinds.update(kind for kind in owner.rule.kinds if kind[0] in ("skill", "agent"))
    return kinds


def replay(item, registry, projects_root, data_dir, project_of=None, files=(), today=None):
    """Write the replay packets of an item (module doc); returns `[(role, path, label)]`, role `problem` or `good`."""
    folder = Path(data_dir) / PACKETS_FOLDER / f"{REPLAY_PREFIX}{item.key}"
    for old in folder.glob("*") if folder.is_dir() else []:
        try:
            old.unlink()
        except OSError:
            pass
    hooks = parts.HookIndex()
    written = []
    problem_sessions = set()
    kinds = set(file_kinds(registry, files))
    for _, text in [] if item.text_kind else item.seen():  # a docs-run or repeat item has no problem part: good parts only
        id8, agent, kind_name, lines = seen_place(text)
        if not id8:
            continue
        for main in sorted(Path(projects_root).glob(f"*/{id8}*.jsonl")):
            problem_sessions.add(main.stem)
            own = own_set(project_of, main)
            title = parts.title_of(parts.read_file(main))
            label = f"{title} ({main.stem[:8]})" if title else main.stem
            named = named_agent_file(main, text)
            if named:
                paths = [(named, "agent", parts.agent_type(named))]
            elif agent:
                paths = helper_paths(main, agent)
            else:
                paths = [(main, "session", "")]
            for path, root_kind, name in paths[:3]:
                entries = parts.read_file(path)
                found = parts.split(entries, root_kind, name, hooks)
                part, marks = pick_part(found, entries, registry, own, kind_name, lines, text)
                if part is None and path == named:
                    part = found[0]  # the finding is about this very helper
                if part is None:
                    continue
                own_files = helper_paths(main, part.name) if path == main and part.kind == "agent" and not lines else []
                if own_files:  # the parent session holds only the launch: the helper's calls are in its own file
                    root_kind, best = "agent", -1
                    for file, _, kind in own_files[:HELPER_FILES]:  # of several, the one with the most sign lines
                        read = parts.read_file(file)
                        split = parts.split(read, "agent", kind, hooks)
                        signs = packets.mark(read, split, registry, own)
                        count = sum(len(sign.lines) for sign in signs)
                        if count > best:
                            best, path, name, entries, part = count, file, kind, read, split[0]
                            marks = next((sign for sign in signs if sign.part is part), None)
                if part.kind in ("skill", "agent") and part.name:
                    kinds.add((part.kind, part.name))
                marks = marks or packets.Marks(part)
                packet, _ = packets.write(folder, path, label + (f" / subagent {name}" if root_kind == "agent" else ""),
                                          entries, marks, registry, own)
                written.append(("problem", packet, f"{label} | {part.label()} lines {part.start}-{part.end}"))
                break
    since = datetime.datetime.combine((today or datetime.date.today()) - datetime.timedelta(days=GOOD_DAYS),
                                      datetime.time()).timestamp()
    good = 0
    for _, main in main_transcripts(projects_root, since)[:GOOD_FILES]:
        if good >= GOOD_MAX:
            break
        if main.stem in problem_sessions:
            continue
        entries = parts.read_file(main)
        title = parts.title_of(entries).strip()
        if title.startswith(SKIP_TITLES):
            continue
        own = own_set(project_of, main)
        label = f"{title} ({main.stem[:8]})" if title else main.stem
        candidates = [(main, entries, "session", "")] + [(path, None, "agent", parts.agent_type(path))
                                                         for path in subagent_files(main)]
        for path, found_entries, root_kind, name in candidates:
            if root_kind == "agent" and kinds and ("agent", name) not in kinds:
                continue
            found_entries = found_entries if found_entries is not None else parts.read_file(path)
            found = parts.split(found_entries, root_kind, name, hooks)
            bodies = [part for part in found if parts.body(part) is part]
            wanted = [part for part in bodies if (part.kind, part.name) in kinds] if kinds else bodies[:1]
            if not wanted:
                continue
            marked = {id(marks.part) for marks in packets.mark(found_entries, found, registry, own)}
            clean = [part for part in wanted if id(part) not in marked]
            if not clean:
                continue
            part = clean[0]
            packet, _ = packets.write(folder, path, label + (f" / subagent {name}" if root_kind == "agent" else ""),
                                      found_entries, packets.Marks(part), registry, own)
            written.append(("good", packet, f"{label} | {part.label()} lines {part.start}-{part.end}"))
            good += 1
            break
    return written


def own_set(project_of, path):
    return project_of(path) if project_of else None


# Post-change check


def real_work(entries):
    """Whether a session is real work for a check: it has an owner prompt (`parts.prompt_kind` "owner"), or its first
    prompt is a task another session gave it ("other"), or a message came with the load of a moved context
    (`parts.carries_message`). Any other session that opens with a slash command and has no owner prompt is not: a
    Lead made by a custom compact (`/clear`, then the handoff command) only resumes earlier work."""
    first = None
    for _, entry in entries:
        kind = parts.prompt_kind(entry)
        if kind == "owner" or parts.carries_message(entry):
            return True
        if kind and first is None:
            first = kind
    return first == "other"


def counted(entries):
    """Whether a session the caller's `wanted` took counts for the post-change check (module doc): its title is no
    «Retro:» or «Docs:» one and it is real work."""
    return not parts.title_of(entries).strip().startswith(SKIP_TITLES) and real_work(entries)


def check(item, subscription, projects_root, today=None, wanted=None):
    """The post-change check of one fixed item (module doc): `(text, [session lines])`. `wanted(transcript path)`: the
    sessions that can show the item's problem (None: all)."""
    text, found, _ = check_detail(item, subscription, projects_root, wanted)
    return text, [session_line(begin, title, main) for begin, title, main in found]


def session_line(begin, title, main):
    return f"{begin.astimezone().strftime('%Y-%m-%d %H:%M')} | {title or '-'} ({main.stem[:8]}) | {main}"


def check_detail(item, subscription, projects_root, wanted=None, reads=None):
    """`check` with its parts: `(text, [(start, title, transcript)], fix moment or None)`; `reads`: a `Reads` the checks
    of one command share."""
    reads = reads or Reads()
    fixes = item.fixes()
    if not fixes:
        return "no fix commit recorded", [], None
    commit = fixes[-1][2]
    if commit is None:  # a fix of the old retro with no commit: the check goes by the date of the fix
        stamp = fixes[-1][0]
        if stamp is None:
            return "date-only fix with no readable date", [], None
        moment = datetime.datetime.combine(stamp, datetime.time()).astimezone()
        label = f"date-only fix (no commit) of {stamp.isoformat()}, no revert possible"
        branch = None
    else:
        label = commit[:8]
        repo = subscription.root if subscription is not None else None
        if repo is None:
            return f"{label}: the set {item.set} is not known, its repository cannot be read", [], None
        branch, moment = reached(repo, commit, reads)
        if branch is None:
            return f"{label}: no git repository or branch at {repo}", [], None
        if moment is None:
            return f"{label}: not in {branch} yet", [], None
    sessions = matching_sessions(item, projects_root, moment, wanted, CHECK_SESSIONS, reads=reads)
    where = f"in {branch} since" if branch else "after"
    return f"{label}: {where} {moment.astimezone().strftime('%Y-%m-%d %H:%M')}", sessions, moment


def matching_sessions(item, projects_root, moment, wanted, limit, before=False, reads=None):
    """`[(start, title, transcript)]` of the counted sessions with the item's part kinds at work (module doc,
    "Post-change check"), newest first, `limit` at most: those started at or after `moment`, or with `before` those
    started before it, the latest starts (transcripts read newest changed first, until no older one can start later:
    a transcript changes after its start)."""
    kinds = set()
    for _, text in item.seen():
        kind_name = seen_place(text)[2]
        if kind_name:
            kinds.add(kind_name)
    reads = reads or Reads()
    sessions = []
    for mtime, main in reads.transcripts(projects_root, None if before else moment.timestamp()):
        if not before and len(sessions) >= limit:
            break
        if before and len(sessions) >= limit and \
                mtime < sorted(found[0] for found in sessions)[-limit].timestamp():
            break
        if wanted is not None and not wanted(main):
            continue
        begin, title, real = reads.session(main, bool(kinds))
        if not begin or (begin >= moment if before else begin < moment) or not real:
            continue
        if kinds and not reads.kinds_of(main) & kinds:
            continue
        sessions.append((begin, title, main))
    return sorted(sessions, key=lambda found: found[0], reverse=True)[:limit]


# Fix impact: the store's problems and cost before and after a fix (`rules-kit check`), read only


def store_path():
    """The store file (dev-kit's `records/db.py`: env RECORDS_DIR, else `<RECORDS_CLAUDE_DIR or ~/.claude>/records`), or
    None in a throwaway run (`record_events.THROWAWAY` set with no RECORDS_DIR: a test never reads the real store)."""
    folder = os.environ.get(record_events.DIR_ENV)
    if folder:
        return Path(folder) / STORE_FILE
    if any(os.environ.get(name) for name in record_events.THROWAWAY):
        return None
    claude = os.environ.get("RECORDS_CLAUDE_DIR")
    return (Path(claude) if claude else Path.home() / ".claude") / "records" / STORE_FILE


def open_store():
    """A read-only connection to the store, or None when it is missing or cannot be opened."""
    path = store_path()
    if path is None or not path.is_file():
        return None
    try:
        conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
        conn.execute("PRAGMA query_only=1")
        conn.execute("SELECT 1 FROM problems LIMIT 1").fetchall()
        return conn
    except sqlite3.Error:
        return None


def store_time(moment):
    """A moment as the store's UTC text (`YYYY-MM-DDTHH:MM:SS`), comparable with its `ts` columns."""
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def names_item(value, item):
    """Whether a problem's `item` column (`problem-update --item <item file>`: a path, `<set>/<key>` or the key, with or
    without `.md`) names this item."""
    text = str(value or "").replace("\\", "/").strip()
    text = text[:-3] if text.endswith(".md") else text
    return text == item.key or text.endswith("/" + item.key)


def error_start(path, position, call_id):
    """The start of the error text of one tool call, read at its result's byte `position` in the transcript: a hook's
    reason without its command, brackets out and digits as 0, so one refusal reads the same each time. None when the
    transcript is gone or holds another line there."""
    try:
        with open(path, "rb") as file:
            file.seek(position)
            entry = json.loads(file.readline())
        blocks = entry["message"]["content"]
        text = next(parts.result_text(block) for block in blocks if block.get("tool_use_id") == call_id)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, StopIteration):
        return None
    refusal = parts.hook_refusal(text)
    text = re.sub(r"\s*\([^)]*\)", "", refusal[1] if refusal else text)
    return re.sub(r"\d+", "0", " ".join(text.split()))[:CAUSE_CHARS]


def cause_of(conn, key, kind, place_kind, session, ts):
    """What a problem at a tool place was about, from its tool call (a `tool_denied` key names it, the other kinds have
    the time of the call or of its result): `("error", start of the text or None, denial, length of the text)` or
    `("call", tool, program, subcommand)` (the last two only for shells). None: not a tool place, or no such call."""
    if place_kind != "tool":
        return None
    which, values = ("t.call_id = ?", (key.partition(":")[2],)) if kind == "tool_denied" else (
        "t.session_id = ? AND (t.ts = ? OR t.result_ts = ?)", (session, ts, ts))
    row = conn.execute("SELECT t.call_id, t.tool, t.target, t.sub, t.is_error, t.denial, t.result_chars, t.result_pos,"
                       f" f.path FROM tool_calls t LEFT JOIN files f ON f.id = t.file_id WHERE {which}"
                       " ORDER BY t.dup, t.is_error DESC LIMIT 1", values).fetchone()
    if row is None:
        return None
    call_id, tool, target, sub, is_error, denial, chars, position, path = row
    if denial or is_error:
        text = error_start(path, position, call_id) if path and position is not None else None
        return "error", text, denial, chars
    return ("call", tool, target, sub) if tool in SHELLS else ("call", tool, None, None)


def same_cause(left, right):
    """Whether two `cause_of` results are one cause; an error whose text cannot be read is compared by its length."""
    if left and right and left[0] == right[0] == "error":
        return left[1] == right[1] if left[1] and right[1] else left[2:] == right[2:]
    return left == right


def linked_problems(conn, item):
    """`({key}, {(kind, place_kind, place): [cause]})` of the store's problems linked to the item."""
    named = item.points()
    rows = conn.execute("SELECT key, kind, place_kind, place, session_id, ts, item FROM problems WHERE item LIKE ?"
                        f" OR key IN ({','.join('?' * len(named))})", (f"%{item.key}%", *named)).fetchall()
    keys, places = set(), {}
    for key, kind, place_kind, place, session, ts, name in rows:
        if key in named or names_item(name, item):
            keys.add(key)
            places.setdefault((kind, place_kind, place), []).append(cause_of(conn, key, kind, place_kind, session, ts))
    return keys, places


def point_of(key="", kind="", place=""):
    """`(point line or None, note)` for `rules-kit change`: the store's problem with this key, else the newest one of the kind at the
    place. A problem with no place, a tool with no key (the same tool fails for many causes) and an unknown one give no line:
    an edit tied to nothing would look as if it worked."""
    conn = open_store()
    if conn is None:
        return None, "no store of records: the edit is recorded without its problem"
    try:
        which, values = ("key = ?", (key,)) if key else ("kind = ? AND place = ? COLLATE NOCASE", (kind, place))
        row = conn.execute(f"SELECT key, kind, place_kind, place FROM problems WHERE {which} ORDER BY ts DESC LIMIT 1", values).fetchone()
    except sqlite3.Error as error:
        return None, f"the store of records gave no problem ({error}): the edit is recorded without it"
    finally:
        conn.close()
    if row is None:
        return None, "no such problem in the store of records: the edit is recorded without it (kinds and places: `problems`)"
    if not row[3] or (row[2] == "tool" and not key):
        return None, ("this problem names no place" if not row[3] else "a problem at a tool needs --problem with its key") + \
            ": the edit is recorded without it"
    return f"- point: {row[1]} | {row[2] or '-'} | {str(row[3]).replace('|', '/')} | key={row[0]}", ""


def is_return(conn, places, key, kind, place_kind, place, session, ts):
    """Whether a problem row is the problem of the linked `places`: the same place and, at a tool, the same cause."""
    causes = places.get((kind, place_kind, place))
    if causes is None:
        return False
    if place_kind != "tool":
        return True
    cause = cause_of(conn, key, kind, place_kind, session, ts)
    return any(same_cause(cause, linked) for linked in causes)


def store_project(root):
    """The name the store gives the project of a main checkout (dev-kit's `records/db.py`, `project_name`)."""
    return "~" if Path(root).resolve() == Path.home().resolve() else Path(root).name


def returned_count(conn, item, moment, project=None):
    """The problems like the item's linked ones (`is_return`) created after `moment`; None: no linked problems. `project`: the
    store's project name whose sessions' problems alone count, for the item of a project's own set (None: every
    project's). A row's own `project` is the folder of that call, a subfolder too, so the session's comes first."""
    keys, places = linked_problems(conn, item)
    if not places:
        return None
    count = 0
    for kind, place_kind, place in places:
        rows = conn.execute("SELECT key, kind, place_kind, place, session_id, ts FROM problems"
                            " WHERE kind = ? AND place_kind IS ? AND place IS ? AND ts > ?"
                            " AND (? IS NULL OR ? = COALESCE((SELECT s.project FROM sessions s"
                            " WHERE s.session_id = problems.session_id), project) COLLATE NOCASE)",
                            (kind, place_kind, place, store_time(moment), project, project)).fetchall()
        count += sum(row[0] not in keys and is_return(conn, places, *row) for row in rows)
    return count


def returns(conn, item, moment, project=None):
    """`returns: ...` of one fixed item (`returned_count` after the fix)."""
    count = returned_count(conn, item, moment, project)
    return "returns: no linked problems" if count is None else f"returns: {count} problems after the fix"


def returned_after_worked(conn, item, project=None):
    """`returned after worked: ...` of a `worked` item whose problem came back after that verdict, else None (also with
    no store or no `mark:` line of the verdict)."""
    moment = item.worked_at()
    if conn is None or moment is None:
        return None
    try:
        count = returned_count(conn, item, moment, project)
    except sqlite3.Error:
        return None
    return f"returned after worked: {count} problems since {moment.strftime('%Y-%m-%d %H:%M')}" if count else None


def side(conn, session_ids, places):
    """`(problems, sessions, mean cost)` of a list of sessions: the store's problems in them like the linked ones of
    `places` (`is_return`) and the mean of `session_overview.units` (None when the store has none)."""
    if not session_ids:
        return 0, 0, None
    marks = ",".join("?" * len(session_ids))
    rows = conn.execute("SELECT key, kind, place_kind, place, session_id, ts FROM problems"
                        f" WHERE session_id IN ({marks})", list(session_ids)).fetchall()
    problems = sum(is_return(conn, places, *row) for row in rows)
    costs = [row[0] for row in conn.execute(f"SELECT units FROM session_overview WHERE session_id IN ({marks})",
                                            list(session_ids)).fetchall() if row[0] is not None]
    return problems, len(session_ids), (sum(costs) / len(costs) if costs else None)


def quality_of(conn, session_ids):
    """`{kind: [(bad, total)]}`, a pair per session that has the sign (module doc, "Quality signs"); an accepted task with no
    later bug counts as (0, 1). {} with no sessions or a store with no quality signs yet."""
    if not session_ids:
        return {}
    marks = ",".join("?" * len(session_ids))
    try:
        rows = conn.execute("SELECT session_id, kind, SUM(bad), SUM(total) FROM quality_signals"
                            f" WHERE session_id IN ({marks}) GROUP BY session_id, kind", list(session_ids)).fetchall()
        accepted = {row[0] for row in conn.execute("SELECT session_id FROM task_outcomes WHERE outcome = 'accepted'"
                                                   f" AND session_id IN ({marks})", list(session_ids))}
    except sqlite3.OperationalError:
        return {}
    found = {}
    bugs = {session: bad for session, kind, bad, _ in rows if kind == "bug_after_accept"}
    for _, kind, bad, total in rows:
        if kind != "bug_after_accept" and total:
            found.setdefault(kind, []).append((bad, total))
    if accepted:
        found["bug_after_accept"] = [(min(bugs.get(session, 0), 1), 1) for session in sorted(accepted)]
    return found


def got_worse(before, after):
    """Whether a quality sign rose more than chance explains (module doc, "Quality signs"); each side: `[(bad, total)]`."""
    if min(len(before), len(after)) < QUALITY_MIN:
        return False
    old, new = ([bad / total for bad, total in pairs] for pairs in (before, after))
    rise = statistics.fmean(new) - statistics.fmean(old)
    error = math.sqrt(statistics.variance(old) / len(old) + statistics.variance(new) / len(new))
    return rise > 0 and rise >= WORSE_ERRORS * error


def quality_text(pairs):
    return f"{sum(bad for bad, _ in pairs)}/{sum(total for _, total in pairs)} in {len(pairs)} sessions" if pairs else "-"


BY_HAND = "better, but the cost per session rose: check by hand"


def verdict(before, after, worse=(), saving=False):
    """The figure's verdict (module doc, "Fix impact") from two `side` results and the names of the quality signs that got
    worse; `saving`: the change was meant to cut spend."""
    if after[1] < FIGURE_MIN:
        return f"not met yet ({after[1]}/{FIGURE_MIN})"
    none = not before[0] and not after[0]
    if not none and (not before[1] or after[0] / after[1] >= before[0] / before[1]):
        return "not better"
    if worse:
        return f"not better (worse: {', '.join(worse)})"
    rose = before[2] is not None and after[2] is not None and after[2] > before[2] * (1 + COST_RISE)
    if none:
        return "nothing to compare"
    if rose:
        return "not better" if saving else BY_HAND
    return "better"


def cost_text(cost):
    return "-" if cost is None else f"{cost / 1e6:.2f}M units"


def figure(conn, places, after_ids, before_ids, saving=False):
    """The lines `figure: before ..., after ...; <verdict>` and, when the store has quality signs of these sessions,
    `quality: ...` of one fixed item's linked `places` (module doc, "Fix impact")."""
    before, after = side(conn, before_ids, places), side(conn, after_ids, places)
    old, new = quality_of(conn, before_ids), quality_of(conn, after_ids)
    signs = [(name, old.get(kind, []), new.get(kind, [])) for kind, name in QUALITY_SIGNS if kind in old or kind in new]
    worse = [name for name, was, now in signs if got_worse(was, now)]
    lines = [f"figure: before {before[0]}/{before[1]} ({cost_text(before[2])}), "
             f"after {after[0]}/{after[1]} ({cost_text(after[2])}); {verdict(before, after, worse, saving)}"]
    if signs:
        lines.append("quality: " + "; ".join(f"{name} {quality_text(was)} -> {quality_text(now)}" for name, was, now in signs))
    return lines


def impact_lines(conn, item, projects_root, moment, after, wanted=None, reads=None, project=None):
    """The `returns:`, `figure:` and `quality:` lines of one fixed item (no linked problems: no `figure:`, unrelated
    problems would judge the fix); `after`: the sessions `check_detail` found; `project`: as in
    `returned_count`. Fails soft:
    a store that cannot be read gives `figure: store unreadable`."""
    if conn is None:
        return ["figure: store unreadable"]
    try:
        lines = [returns(conn, item, moment, project)]
        _, places = linked_problems(conn, item)
        if places:
            before = matching_sessions(item, projects_root, moment, wanted, len(after), before=True,
                                       reads=reads) if after else []
            lines.extend(figure(conn, places, [main.stem for _, _, main in after], [main.stem for _, _, main in before],
                                saving=any(change.saves for change in item.changes()[-1:])))
            if any(line.endswith(BY_HAND) for line in lines):
                lines.append("before sessions: " + "; ".join(str(main) for _, _, main in before))
        return lines
    except sqlite3.Error:
        return ["figure: store unreadable"]


# Handed items: builds linked by their commit trailer, and those left with no build


def trailer_commits(folder, since):
    """`[(hash, YYYY-MM-DD, subject, [(set, key)])]` of the commits of the `main_branch` (else HEAD) since `since` whose
    message has `Retro-Item: <set>/<key>` lines."""
    ref = main_branch(folder) or "HEAD"
    code, log = git(folder, "log", ref, f"--since={since.isoformat()}", "--format=%x1e%H%x1f%cs%x1f%s%x1f%B")
    found = []
    for block in (log.split("\x1e") if code == 0 else []):
        fields = block.strip("\n").split("\x1f", 3)
        if len(fields) != 4:
            continue
        named = TRAILER.findall(fields[3])
        if named:
            found.append((fields[0], fields[1], fields[2], named))
    return found


def has_fix(item, commit):
    """Whether one of the item's `fix:` lines names `commit` (a short or a full hash)."""
    commit = commit.lower()
    return any(fix[2] and (commit.startswith(fix[2].lower()) or fix[2].lower().startswith(commit))
               for fix in item.fixes())


def stale_handed(sets_root, names, today=None):
    """`[(Item, days, task note)]` of the handed items with no build (module doc, "Stale handed")."""
    today = today or datetime.date.today()
    found = []
    for item in items_of(sets_root, names):
        if item.status.lower() != "handed" or any(FIX_ANY.match(line) for line in item.lines):
            continue
        marks = [line for line in item.lines if MARK.match(line)]
        if any(STALE_NOTE in line for line in marks):
            continue
        dates = [day(MARK.match(line).group(1)) for line in marks]
        dates += [day(match.group(1)) for match in map(CHANGE.match, item.lines) if match]
        dates = [when for when in dates if when] or [when for when, _ in item.seen() if when]
        if not dates or (today - max(dates)).days <= STALE_DAYS:
            continue
        note = "-"
        for line in marks:
            if MARK.match(line).group(3).lower() == "handed":
                note = "|".join(line.split("|")[2:]).strip() or "-"
        found.append((item, (today - max(dates)).days, note))
    return found


def flag_stale(item, days, today=None):
    """The `mark:` note that keeps a stale handed item from being listed again; the status stays `handed`."""
    item.add(f"- mark: {stamp_text(today or datetime.date.today())} | handed | {STALE_NOTE}: no build after {days} days")
    item.write()


def has_new_sessions(item, subscription, projects_root, since=None, wanted=None, reads=None):
    """Whether a session started after the item's last fix reached its branch (a date-only fix: after its date) and
    after `since` (the last review) that the post-change check counts (`counted`: `wanted` takes it, no «Retro:» or
    «Docs:» title, real work): the check of the item has something new to read. False when the fix cannot be placed."""
    reads = reads or Reads()
    fixes = item.fixes()
    if not fixes:
        return False
    if fixes[-1][2] is None:
        if fixes[-1][0] is None:
            return False
        moment = datetime.datetime.combine(fixes[-1][0], datetime.time()).astimezone()
    else:
        repo = subscription.root if subscription is not None else None
        moment = reached(repo, fixes[-1][2], reads)[1] if repo is not None else None
        if moment is None:
            return False
    floor = max(moment, since) if since else moment
    for _, main in reads.transcripts(projects_root, floor.timestamp()):
        if wanted is not None and not wanted(main):
            continue
        begin, _, real = reads.session(main)
        if begin and begin >= floor and real:
            return True
    return False


# Fix record, revert, requests


def interesting(visible, saves):
    """Whether a change goes into the report by name (module doc): it changes what the owner sees or does, or saves
    INTERESTING_SAVES% of the weekly limit per week or more."""
    return bool(visible) or (saves or 0) >= INTERESTING_SAVES


def field(text):
    return " ".join(str(text or "").replace("|", "/").split())


def text_fields(texts):
    """The last field of a `change:` line as a list: the JSON of the filled TEXTS of `texts` (module doc), empty for none."""
    kept = {}
    for name in TEXTS:
        lines = [" ".join(line.split()) for line in str(texts.get(name) or "").splitlines()]
        text = "\n".join(line for line in lines if line)
        if text not in ("", "-"):
            kept[name] = text
    if not kept:
        return []
    return [json.dumps(kept, ensure_ascii=False).replace("|", "\\u007c")]  # (`splitlines` took every line break out)


def line_texts(fields):
    """The texts `text_fields` wrote, from the fields of a `change:` line after its date; None when it has none."""
    if len(fields) < 7 or not fields[-1].startswith("{"):
        return None
    try:
        data = json.loads(fields[-1])
    except ValueError:
        return None
    return {name: str(data[name]) for name in TEXTS if data.get(name)}


def change_line(when, source, change, why, effect="", saves=None, visible=False, texts=None):
    """The `change:` line of one change (module doc); `texts`: a dict that may hold the TEXTS."""
    return " | ".join([f"- change: {stamp_text(when)}", source, "yes" if interesting(visible, saves) else "no",
                       "-" if saves is None else f"{saves:g}", field(change), field(why) or "-", field(effect) or "-",
                       *text_fields(texts or {})])


def line_of(when, source, change):
    """`change_line` of a dict with its `change` and optionally `why`, `effect`, `saves`, `visible` and the TEXTS."""
    return change_line(when, source, change["change"], change.get("why", ""), change.get("effect", ""),
                       change.get("saves"), change.get("visible", False), change)


def change_key(change):
    """What makes two `change:` lines one change, on whatever items: the text (case and the closing dot aside) and the
    moment."""
    return " ".join(change.change.split()).rstrip(".").casefold(), change.at


def recorded_changes(item):
    """`[(label, Change)]` of the different changes of an item; the label is what `describe --at` takes: the line's
    `YYYY-MM-DD[ HH:MM]`, with ` #<n>` when several changes have the same one (`link` writes a few in one minute)."""
    rows = []
    for index, change in item.change_lines():
        if all(change_key(change) != change_key(other) for _, other in rows):
            rows.append((" ".join(filter(None, CHANGE.match(item.lines[index]).groups()[:2])), change))
    stamps = [stamp for stamp, _ in rows]
    return [(f"{stamp} #{stamps[:index + 1].count(stamp)}" if stamps.count(stamp) > 1 else stamp, change)
            for index, (stamp, change) in enumerate(rows)]


def described_line(line, texts):
    """A `change:` line with the texts of `texts` (`change`, `why`, the TEXTS) that are not None put in, and the source
    OWNER with a true `asked`; the rest of the line is kept."""
    head, _, rest = line.partition("|")
    fields = [part.strip() for part in rest.split("|")]
    known = line_texts(fields)
    if known is not None:
        fields.pop()
    given = {name: text for name, text in texts.items() if text is not None}
    if given.get("asked"):
        fields[0] = OWNER
    if "change" in given:
        fields[3] = field(given["change"])
    if "why" in given:
        fields[4] = field(given["why"]) or "-"
    return " | ".join([head.strip(), *fields, *text_fields({**(known or {}), **given})])


def describe(sets_root, change, texts):
    """Put `texts` (`described_line`) into every `change:` line of every set that records `change` (`change_key`); the
    items written. All copies get the same new text, so the report still joins them."""
    written = []
    for item in items_of(sets_root, sorted(path.name for path in Path(sets_root).iterdir() if path.is_dir())):
        hits = [index for index, found in item.change_lines() if change_key(found) == change_key(change)]
        for index in hits:
            item.lines[index] = described_line(item.lines[index], texts)
        if hits:
            item.write()
            written.append(item)
    return written


def fixed(item, data_dir, set_name, commit, files, what="", sign=False, today=None, change=None):
    """Record a landed fix (module doc): the `fix:` line, status `fixed` (a repeat: `settled`), a done-list line. `change`: the dict of
    `line_of`; with one (and a `change` text) a `change:` line with source `retro` is added too."""
    today = today or datetime.date.today()
    item.add(f"- fix: {today.isoformat()} | {set_name} | {commit} | {', '.join(files)} | {' '.join(what.split()) or '-'}")
    if change and field(change.get("change")):
        item.add(line_of(today, "retro", change))
    item.set_status(item.landed_status)
    item.write()
    action = "sign added" if sign else "fixed"
    text = (f"Додано ознаку в підписку {set_name}: {item.title}" if sign else
            f"Виправлено правило ({', '.join(files) or set_name}): {item.title}")
    record(data_dir, set_name, item.key, action, text, today, kind=item.text_kind)


def docs_passage(text):
    """A passage or file as one `seen:` field: one line, `|` made `/`."""
    return " ".join(str(text or "").replace("|", "/").split())


def last_docs_passage(item):
    """The passage of the item's last `seen:` line of a TEXT_KINDS kind (`<date> | <kind> | <file> | <passage>`), or None."""
    found = None
    for _, rest in item.seen():
        fields = [part.strip() for part in rest.split("|")]
        if len(fields) >= 3 and fields[0] in TEXT_KINDS:
            found = " | ".join(fields[2:])
    return found


def docs_finding(sets_root, set_name, key, title, file, passage, change, project, today=None, kind=DOCS_KIND):
    """Write or update a docs-run or repeat item (`kind`; module doc, "Docs-run items", "Repeats"); returns `new`, `seen`, `reopened` or `known`."""
    today = today or datetime.date.today()
    passage = docs_passage(passage)
    seen_line = f"- seen: {today.isoformat()} | {kind} | {docs_passage(file)} | {passage}"
    proposal = f"Пропозиція: {' '.join(str(change or '').split())}"
    path = Path(sets_root) / set_name / "items" / f"{key}.md"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {field(title) or key}\n- status: waiting\n- kind: {kind}\n- from: {field(project)}\n"
                        f"{seen_line}\n\n{proposal}\n", encoding="utf-8")
        return "new"
    item = Item(path, set_name)
    result = "seen"
    if item.status.lower() in REOPEN_STATUSES:
        if last_docs_passage(item) == passage:
            return "known"
        item.set_status("waiting")
        item.add(f"- mark: {stamp_text(today)} | waiting | the {kind} finding has a changed passage")
        result = "reopened"
    item.lines = [f"- kind: {kind}" if line.startswith("- kind:") else line for line in item.lines]
    item.add(seen_line)
    if proposal not in item.lines:
        item.lines += ["", proposal] if item.lines and item.lines[-1].strip() else [proposal]
    item.write()
    return result


def own_rel(set_name, name):
    """A fix's file relative to the rules-kit plugin folder (module doc, "Self-fix"), or None for a file of another
    set: after `plugins/rules-kit/` of a repository path whatever the set (`changed_files` gives that path when the
    commit is made in a ClaudeDevKit worktree, outside the set's root), else relative to the set root in the rules-kit
    set."""
    text = str(name).replace("\\", "/").lstrip("./")
    match = re.search(r"(?:^|/)plugins/rules-kit/(.+)$", text)
    if match:
        return match.group(1)
    return text if set_name == SELF_SET else None


def self_files(set_name, files, which=SELF_FILES):
    return sorted({rel for rel in (own_rel(set_name, name) for name in files) if rel in which})


def self_fix_refusal(item, set_name, files, sets_root, today=None):
    """Why the fix of `item` touching `files` must not land (module doc, "Self-fix"), or None."""
    gates = self_files(set_name, files, GATE_FILES)
    if gates:
        return f"refused: the retro never fixes its own gates ({', '.join(gates)})"
    own = self_files(set_name, files)
    if not own or item.owner_pointed:
        return None
    today = today or datetime.date.today()
    root = Path(sets_root)
    names = sorted(path.name for path in root.iterdir() if path.is_dir()) if root.is_dir() else []
    for other in items_of(root, names):
        if other.path == item.path or other.others_edit or other.owner_pointed:
            continue
        status = other.status.lower()
        for when, fix_set, _, fix_files in other.fixes():
            touched = self_files(fix_set or other.set, fix_files)
            if not touched:
                continue
            if status not in ("reverted", "rejected") and when and (today - when).days < SELF_FIX_DAYS:
                return (f"refused: another self-fix ({other.set}/{other.key}) landed on {when.isoformat()}; at most one "
                        f"self-fix in {SELF_FIX_DAYS} days unless the owner pointed at the problem")
            if status == "fixed" and set(touched) & set(own):
                return (f"refused: the earlier self-fix {other.set}/{other.key} of {', '.join(sorted(set(touched) & set(own)))} "
                        f"has no check verdict yet")
    return None


def edit_item(sets_root, set_name, key, title, commit, files, when, source, change, item=None):
    """Write (or, for an existing key or `item`, update) the item of an edit another session made (module doc,
    "Edits of other sessions"): status `fixed` (a repeat: `settled`), a `fix:` line whose last field is `source` and a `change:` line.
    `change`: the dict of `line_of`; with a true `asked` its line has the source OWNER, the `fix:` line keeps `source`. Never a done-list line: these fixes do not count to the weekly cap."""
    if item is None:
        path = Path(sets_root) / set_name / "items" / f"{key}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_text(f"# {field(title) or key}\n- status: fixed\n", encoding="utf-8")
        item = Item(path, set_name)
    if commit:
        item.add(f"- fix: {when.isoformat()} | {set_name} | {commit} | {', '.join(files)} | {source} edit")
    else:  # no git: a date-only fix (module doc, the old retro's form), the check goes by its date
        item.add(f"- fix: {when.isoformat()} | {', '.join(files)} | {source} edit")
    if field(change.get("change")):
        item.add(line_of(when, OWNER if change.get("asked") else source, change))
    item.set_status(item.landed_status)
    item.write()
    return item


def changed_files(repo, commit, subscription):
    """The files of a commit, relative to the set root when the set holds them, else to the repository."""
    code, out = git(repo, "show", "--name-only", "--format=", commit)
    if code != 0:
        return None
    code, top = git(repo, "rev-parse", "--show-toplevel")
    names = []
    for name in out.splitlines():
        name = name.strip()
        if not name:
            continue
        rel = subscription.rel(Path(top) / name) if subscription is not None and code == 0 else None
        names.append(rel or name)
    return names


def question_why(item):
    """The one line of the owner question a park after two failed tries leaves (module doc, Revert)."""
    return f"Зміна «{item.title}» двічі не спрацювала і відкладена: вирішити, що з нею робити"


def edit_paths(repo, commit, files):
    """The paths in `repo` of an item's files that `commit` changed: a file as recorded (relative to its set root) is
    matched to the commit's path equal to it or ending `/<file>` (a plugin set's file in the plugin repo)."""
    code, out = git(repo, "show", "--name-only", "--format=", commit)
    if code != 0:
        return []
    names = [line.strip() for line in out.splitlines() if line.strip()]
    found = []
    for rel in files:
        rel = rel.replace("\\", "/")
        hit = next((name for name in names if name == rel or name.endswith("/" + rel)), None)
        if hit and hit not in found:
            found.append(hit)
    return found


def restore_before(repo, commit, paths, message):
    """Put `paths` back to their state before `commit` (a file the commit added is removed) and commit only them;
    `(True, hash)` or `(False, error)`. Refused when one of them has uncommitted changes (the owner's own edit)."""
    dirty = uncommitted(repo, paths)
    if dirty is None or dirty:
        return False, f"uncommitted changes in {repo}, not touched: {', '.join(dirty or paths)}"
    kept = []
    for path in paths:
        if git(repo, "cat-file", "-e", f"{commit}^:{path}")[0] == 0:
            code, out = git(repo, "checkout", f"{commit}^", "--", path)
            kept.append(path)
        else:
            code, out = git(repo, "rm", "-q", "--", path)
        if code != 0:
            git(repo, "checkout", "HEAD", "--", *paths)
            return False, f"restore of {path} failed in {repo}: {out}"
    if kept:
        git(repo, "add", "--", *kept)
    code, out = git(repo, "commit", "-q", "-m", message, "--", *paths)
    if code != 0:
        git(repo, "checkout", "HEAD", "--", *paths)
        return False, f"git commit failed in {repo}: {out}"
    return True, git(repo, "rev-parse", "HEAD")[1]


def revert(item, data_dir, repo, today=None, ask=None, change=None, dry_run=False):
    """Revert the item's last fix commit in `repo` (module doc); `(ok, text)`. `ask(item, why)`: called when the item
    is parked (the second failed try), to leave the owner a question. An item with status `needless` keeps it, gets a
    `needless` done-list line and, with `change` (as `fixed`), a `change:` line with source `retro`; when it records
    another session's edit (`others_edit`) only its own files go back (`restore_before`, commit `retro-revert: <set>
    <key>`), never the whole commit. `dry_run`: change nothing, return the diff the revert would make."""
    today = today or datetime.date.today()
    fixes = item.fixes()
    if not fixes:
        return False, f"item {item.key} has no fix commit to revert"
    commit = fixes[-1][2]
    if commit is None:
        return False, (f"item {item.key}: its last fix is a date-only record of the old retro (no commit), so there is "
                       f"nothing to revert; mark it by hand (`rules-kit mark`)")
    partial = item.status.lower() == NEEDLESS and item.others_edit
    if partial:  # another session's commit may hold code, docs or a version bump: only the item's rule files go back
        paths = edit_paths(repo, commit, fixes[-1][3])
        if not paths:
            return False, f"item {item.key}: none of its files ({', '.join(fixes[-1][3])}) is in commit {commit[:8]}"
        if dry_run:
            code, out = git(repo, "diff", "HEAD", f"{commit}^", "--", *paths)
            return code == 0, out if code == 0 else f"git diff failed in {repo}: {out}"
        ok, out = restore_before(repo, commit, paths, f"retro-revert: {item.set} {item.key}")
        if not ok:
            return False, out
    elif dry_run:
        code, out = git(repo, "diff", commit, f"{commit}^")
        return code == 0, out if code == 0 else f"git diff failed in {repo}: {out}"
    else:
        code, out = git(repo, "revert", "--no-edit", commit)
        if code != 0:
            git(repo, "revert", "--abort")
            return False, f"git revert {commit[:8]} failed in {repo}: {out}"
    code, head = git(repo, "rev-parse", "HEAD")
    second = item.reverted_before()
    item.add(f"- revert: {today.isoformat()} | {head if code == 0 else '?'} | {commit}")
    if item.status.lower() == NEEDLESS:  # the edit was needless: undone, never a second try
        if change and field(change.get("change")):
            item.add(line_of(today, "retro", change))
        item.write()
        record(data_dir, item.set, item.key, "needless", f"Прибрано зайве правило: {item.title}", today)
        remove_request(data_dir, item.set, item.key)
        how = f"restored {', '.join(paths)} to before {commit[:8]}" if partial else f"reverted {commit[:8]}"
        return True, f"{how} in {repo}; status {NEEDLESS} (needless edit removed)"
    if item.text_kind == REPEAT_KIND:  # nothing else to try: the repeat stays, and is not found again
        item.set_status("rejected")
        item.write()
        record(data_dir, item.set, item.key, "reverted", f"Повернуто зміну: {item.title}", today)
        remove_request(data_dir, item.set, item.key)
        return True, f"reverted {commit[:8]} in {repo}; status rejected (a repeat has no second try)"
    item.set_status("parked" if second else "reverted")
    item.write()
    record(data_dir, item.set, item.key, "reverted", f"Повернуто зміну, бо не спрацювала: {item.title}", today)
    if second:
        record(data_dir, item.set, item.key, "parked", f"Відкладено після двох невдалих спроб: {item.title}", today)
        if ask:
            ask(item, question_why(item))
    remove_request(data_dir, item.set, item.key)
    return True, f"reverted {commit[:8]} in {repo}; status {'parked' if second else 'reverted'}"


def mark(item, data_dir, status, note="", today=None):
    """Set a status by hand with a `mark:` line; the statuses of MARK_ACTIONS also go to the done list."""
    today = today or datetime.date.today()
    item.set_status(status)
    item.add(f"- mark: {stamp_text(today)} | {status} | {' '.join(note.split()) or '-'}")
    item.write()
    action = MARK_ACTIONS.get(status)
    if action:
        words = MARK_WORDS[action]
        if action == "parked":  # the reason is the note, not always two failed tries
            words = f"Відкладено, причина: {' '.join(note.split())}" if note.strip() else "Відкладено"
        record(data_dir, item.set, item.key, action, f"{words}: {item.title}", today)


def close(item, status, note):
    """A verdict the script gives by itself: status and `mark:` line, no line in the done list (the owner need not see it)."""
    item.set_status(status)
    item.add(f"- mark: {stamp_text(datetime.date.today())} | {status} | {note}")
    item.write()


def request_path(data_dir, set_name, key):
    return Path(data_dir) / REQUESTS_FOLDER / f"{set_name}--{key}.json"


def request(item, data_dir, sender=""):
    """Write a revert request for the item (module doc)."""
    path = request_path(data_dir, item.set, item.key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"set": item.set, "key": item.key, "date": datetime.date.today().isoformat(),
                                "from": sender}, ensure_ascii=False), encoding="utf-8")
    record(data_dir, item.set, item.key, "revert requested", f"Власник попросив повернути: {item.title}")
    return path


def requests(data_dir, names):
    """`[(set, key)]` of the revert requests of the sets `names`."""
    folder = Path(data_dir) / REQUESTS_FOLDER
    found = []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        set_name, _, key = path.stem.partition("--")
        if set_name in names and key:
            found.append((set_name, key))
    return found


def remove_request(data_dir, set_name, key):
    try:
        request_path(data_dir, set_name, key).unlink()
    except OSError:
        pass


# Spend cap


def budget(session_id, limit=BUDGET_PCT):
    """`(word, share or None, text)`: `under`, `over` or `unknown` (the paid-api slot's plugin missing or silent)."""
    done = slot_plugin.run("paid-api", ["session", "--id", session_id], SPEND_TIMEOUT_S)
    match = SHARE.search(done.stdout) if done is not None and done.returncode == 0 else None
    if not match:
        return "unknown", None, "the paid-api slot's plugin gave no share for this session"
    share = float(match.group(1))
    return ("over" if share >= limit else "under"), share, f"{share:g}% of the weekly limit, cap {limit:g}%"
