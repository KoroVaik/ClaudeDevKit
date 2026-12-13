"""Find problems in the sessions' transcripts with no model, sort them into one folder per rule set, and serve the
retro session and the lead of each project. A model reads the findings; this script uses none.

A rule set is a group of rule files with one subscription file (`scripts/subscriptions.py`: the plugins, the owner's
global rules and each project's own rules). Findings and items live per set, in `<retro folder>/sets/<set>/`. A
project's retro handles only the sets its project reviews (`reviewed by` in the subscription; a project's own set, the
default one when it has no file, is reviewed by that project).

    rules-kit scan [--force] [--days N]           the full scan of every transcript (once a day without --force)
    rules-kit scan --transcript PATH              only that transcript and its subagents
    rules-kit items [--project DIR]               the new findings and the items of the sets the project reviews
    rules-kit done [--branch NAME] [--project DIR]
                                                  move the findings the last `items` showed to `seen/`; NAME: the
                                                  branch the retro session left for its lead to merge
    rules-kit add --text LINE [--from NAME] [--project DIR | --set NAME] [--packet PATH] [--critical]
                  [--owner-pointed]
                                                  add a finding to a set's `new/` (any session, any project);
                                                  --owner-pointed: the line ends `| owner-pointed: yes` (from an
                                                  owner correction or puzzlement; exempt from the self-fix limits);
                                                  --critical: it counts as a critical line (see "Due"),
                                                  e.g. `add --critical --set pc-kit --from "L: Zhratva" --text "move
                                                  refusal | <reason>"` for a session's refusal to move to a fresh
                                                  context; with
                                                  --project, to the sets that project reviews which the text names (a
                                                  file, or a skill or agent `plugin:name`; a line that starts
                                                  `claude app` or `owner check`: FACTS_SET), else to its own set; with
                                                  --packet (the part reader's answer on that packet) also a `sign-gap`
                                                  line when none of the set's own signs fired for the part
    rules-kit lines --transcript PATH|ID --lines SPEC [--full]
                                                  print the chosen lines of a transcript the way a packet shows them
                                                  (owner, agent text, calls, results, hooks), `L<n> ...`; SPEC: line
                                                  numbers and ranges, e.g. `120-140,201`; ID: a session id (or its
                                                  start) under the projects folder; --full: no cut per line; a line
                                                  that shows nothing prints its entry type
    rules-kit parts [--project DIR] [--session ID] [--since DATE] [--limit N]
                                                  split the transcripts into parts and write a packet per part with a
                                                  sign for the part reader (see "Parts"); --project: only the
                                                  sessions of that project (default: every project's)
    rules-kit messages [--project DIR] [--batch N]
                                                  the batch files of the owner messages and the messages between
                                                  sessions added since the last run, for `rules-kit:message-reader`;
                                                  N: items per file (see "Messages")
    rules-kit message-finds [--project DIR] --file ANSWERS
                                                  the readers' finds as findings, records and part packets (see
                                                  "Messages"); one line per packet
    rules-kit talk-scores [--project DIR] --file ANSWERS
                                                  score each conversation of the owner-batch answers, keep the scores,
                                                  write a whole-conversation packet per pick (see "Talk scores")
    rules-kit pick [--project DIR] [--cap TOKENS] [--out DIR]
                                                  the whole-session sample of the deep analysis: 2 sessions per kind
                                                  (ask, write, misread, work) and the rule-edit parts, one packet each,
                                                  under a token cap (see "Pick"); one line per packet
    rules-kit deep-cost [--project DIR] [--every N --why TEXT [--saves PCT]]
                                                  the cost check of the deep analysis over the last pick runs; with
                                                  --every: `pick` every N retro runs and a change line (see "Pick")
    rules-kit spend-table [--project DIR] [--days N]
                                                  the token table of the spend no session reads as talk (see "Spend
                                                  table")
    rules-kit sets                                the sets found, their reviewers, and subscription files that fail
    rules-kit signals [--project DIR] [--days N]  the project's `weak code spot` and `spend sign` records (see Kinds),
                                                  N (default 3) the spend window; for the watcher, every 3 days
    rules-kit replay --item KEY [--set S] [--file PATH ...]
                                                  write the replay packets of an item: its problem parts and up to 5
                                                  good parts (`scripts/fixes.py`, "Replay"); one line per packet
    rules-kit fixed --item KEY --commit HASH [--set S] [--what TEXT] [--sign]
                    [--change TEXT --why TEXT [--effect TEXT] [--saves PCT] [--visible]]
                                                  record a landed fix: `fix:` line with the set, the hash and the
                                                  commit's files, status `fixed`, a done-list line; with --change also
                                                  a `change:` line, source `retro` (`scripts/fixes.py`), for the
                                                  report: PCT the estimated share of the weekly limit saved per week,
                                                  --visible: it changes what the owner sees or does; exit 3 with the
                                                  reason for a refused self-fix (`scripts/fixes.py`, "Self-fix")
    rules-kit self-check --item KEY [--set S] --file F [--file F ...]
                                                  before a fix is made: the self-fix rules of `fixed`
                                                  (`scripts/fixes.py`, "Self-fix"); prints `ok` (exit 0) or the
                                                  refusal (exit 3)
    rules-kit change [--project DIR] --file F [--file F ...] [--commit HASH] --change TEXT --why TEXT [--effect TEXT]
                     [--saves PCT] [--visible] [--item KEY [--set S]]
                                                  (--commit is needed unless the files are in no git repo: exit 2;
                                                  without it the key ends a short hash of the file paths)
                                                  any session after a rule edit: per set owning a file (the file, its
                                                  main-checkout path, or `plugins/<plugin>/...`), item
                                                  `edit-<date>-<hash7>` status `fixed` with a `fix:` line and a
                                                  `change:` line, source `session`; --item: that retro item gets them,
                                                  source `handed`; a file of no set: `no set: <file>` (see "Sweep")
    rules-kit docs-finding [--project DIR] --file F --passage TEXT --change TEXT [--key KEY]
                                                  the weekly docs run's rule-text finding as a retro item of the set
                                                  owning F (see "Docs finding"); `docs item: <set>/<key>`, `known:
                                                  <set>/<key>`, or `no set: <file>` (exit 0)
    rules-kit docs-finding [--project DIR] --from-item PATH
                                                  move an open docs item (`docs-items/<key>.md`) to the retro:
                                                  `moved: <path> -> <set>/<key>` or `kept: <path> (<why>)`
    rules-kit sweep [--project DIR]               an item `check-<hash7>` per commit since the last review that
                                                  touched a file of a set the project reviews (see "Sweep")
    rules-kit check [--project DIR]               the post-change check of the fixed items of the sets the project
                                                  reviews: in main since when, and the sessions started after that
    rules-kit revert --item KEY [--set S] [--dry-run] [--change TEXT --why TEXT ...]
                                                  `git revert --no-edit` of the item's last fix in the current folder
                                                  (the global set: its folder); status `reverted`, `parked` the second
                                                  time; an item marked `needless` keeps that status (the change flags
                                                  as `fixed`: the removal is a retro change), and when it records
                                                  another session's edit only its rule files go back to before that
                                                  commit (commit `retro-revert: <set> <key>`); --dry-run prints the
                                                  diff it would make and changes nothing
    rules-kit mark --item KEY --status S [--set S] [--note TEXT]
                                                  set a status by hand (`worked`, `second-try`, `parked`, `rejected`...)
    rules-kit revert-request KEY [--set S] [--from NAME]
                                                  the owner's «поверни»: the next run of the reviewing project reverts it
    rules-kit global check|commit|restore --file F [--file F ...] [--message M]
                                                  the owner's global folder (a git repo edited in place): `check` refuses
                                                  files with uncommitted changes (exit 1), `commit` commits only those
                                                  files (`git commit -- <files>`) and prints the hash, `restore` undoes
                                                  the edit of only those files (a rejected fix)
    rules-kit list [--days N]                     the done list, one plain line per action (the Lead shows it on the owner's ask)
    rules-kit due [--project DIR] [--json] [--run-signals]
                                                  what is due for each retro project, one line each `due | <project
                                                  folder> | <root> | <reason> | <detail>`, and its flag file (see "Due")
    rules-kit due --project DIR --mark critical|report|question
                                                  the Lead told the owner: that reason is not repeated
    rules-kit start --project DIR                 the Lead starts its project's retro session now (see "Start")
    rules-kit report --out PATH [--project DIR] [--days N]
                                                  the project's retro report of the changes since the last offer
                                                  (none: the last 7 days; N: the last N days) as a Markdown file;
                                                  prints its path and `offer: <the Lead's question or none>` (see
                                                  "Report")
    rules-kit budget --session-id ID              the run's spend against the cap: `under`, `over` or `unknown`
                                                  (exit 0 for `under`, 1 otherwise: an unknown spend stops the run)
    rules-kit hook-start | hook-end               SessionStart and SessionEnd hooks of the plugin (JSON on stdin)

The fix loop's rules (expiry, the weekly cap, replay, the post-change check, reverts, revert requests, the done list
`done.jsonl`, the spend cap) are in `scripts/fixes.py`. These commands exit 2 for an unknown item or set and 1 when
git fails.

Token spend (units, the weekly limit, `critical`, per-session spend) is not counted here: it belongs to the plugin
that fills the paid-api slot (below "the spend plugin"; its commands `session | critical | calibrate`), found by
`slot_plugin.py`. The scan runs its command `findings` (a process, no import) and takes its token findings and
`## Spend` table; with no spend plugin installed there are none. The weekly docs session (`Docs:`) is dev-kit's (`plugins/dev-kit/scripts/docs_weekly.py`);
this plugin only writes the run file it waits for (see "Run file").

`--project DIR` is any folder of the project (a worktree too; default the current folder), or a bare repository folder
name of a known retro project (`ClaudeDevKit`, ignoring case; known = it has an item folder whose `state.json` records
its `root`, so another project's retro can write `add --project ClaudeDevKit ...`); a bare name that is no known
project is taken as a folder. A project that is not a retro project gets exit code 2 (the hooks stay silent
instead); when the project's `state.json` stays locked (see Lock), `items` and `done` exit 1 and change
nothing.

Parts (`scripts/parts.py`): each transcript window is split into parts by the skill, agent or hook at work. A
`repeated call`, `failed calls` or `hook refusal` finding is laid to the part at work on its lines (for failed calls,
the part with most of them) and goes to that part's set (`parts.target`: the set whose Files rows name the part's kind,
a hook refusal the set of the hook's plugin; else the session's project set); its line ends `| part: <part> | sets:
<candidate sets>`. The `talk <check>` findings (`scripts/talk.py`) go to the set that owns the talk rule. A finding laid
to a plugin set or the owner's global set is routed from every project (the global rules are checked in the sessions
of every project); one laid to a project's own set only from a retro project, as below. `rules-kit parts` reads whole
transcripts (with --session, the main files whose id starts with ID and their subagents; else those changed since
DATE, default yesterday; the newest first; «Retro:» and «Docs:» sessions, the old «Ретро:» and «Документація:» too,
are read only with `--project` of the project that reviews RETRO_SET (`rules-kit`) or DOCS_SET (`dev-kit`): those of
every project, once ended (the transcript RUNNING_S old) and started before the run's own start (`retro_started`), so
a run never reads itself; their packets' own set is that set; other projects never take them), marks the parts with a sign
and writes their packets (`scripts/packets.py`) to `<retro folder>/packets/` (older than SEEN_DAYS days deleted), at
most `--limit` (PACKETS_MAX) packets that are no re-ask: a packet whose part has the sign `owner correction` (the
owner re-asked: strong words, a bare «?», «що?» or «ще раз», or a repeated question, `packets.reask`) is always written
and never counted by the limit; the first owner message of an `M:` / `Discuss:` / `Interaction:` session is the task and stays skipped;
it prints one line per packet `<path> | <session> | <part> lines <a>-<b> | signs: ... | sets: ...` and then the parts
counted by kind.

Retro projects: a project counts when its main checkout (the parent of the git common dir) has `.claude/dev-kit.md`
with a line `## project-lead`, or its own `.claude/rules-subscription.md`. A transcript belongs to the project of the
`cwd` of its lines (git, cached per cwd; when git fails, a deleted worktree, the path is cut at `/.claude/worktrees/`
and the part before it is the checkout). Only the findings of retro projects are routed to the project's own set: the
findings of other projects (the home folder, PC Service, a project with no lead) that no part lays to a plugin or the global
set stay in `scan-<date>.md` only. A token finding from the spend plugin names the `cwd` of
its session and is routed by it the same way. One exception: the `claude app` findings (see Kinds) of every transcript,
a project with no lead, PC Service and the home folder included, go to the set FACTS_SET (`dev-kit`, the owner of the Claude
app facts) when it is known, else to the own set of the retro project named `ClaudeDevKit` (found by its repository
folder name among the known retro projects and this scan's projects, never by the place of this script), and not to
the set of their transcript's project; with no such project they stay in the log. The findings of a session whose title starts with `Retro:` (a retro session)
or `Docs:` (the weekly docs session; the old `Ретро:` and `Документація:` too) and of its subagents, its token findings
included, go only to RETRO_SET (`rules-kit`) for a retro session and DOCS_SET (`dev-kit`) for a docs session, whatever
project it ran in, and to the log; never to the project's own or the global set (no such set known: dropped, log
included). The full scan leaves such a transcript changed in the last RUNNING_S seconds for a later scan (it may
still run); so the run that reviews these sets reads them one run late. `messages`, `talk-scores` and the message
count of "Due" still skip them (no owner talk; no retro is due because of a retro session).

Folders: the retro folder is env RULES_KIT_DIR, else `~/.claude/rules-kit` (local, outside any repository; the retro
used `~/.claude/dev-kit/retro` before, which `scripts/rules_dir.py` copies here once on the first run and leaves as it
is). It holds the global `state.json` (byte offsets, `claude_version`: the
highest Claude Code version seen in the transcripts, a string like `2.1.330`; `facts_recheck`: the day of the
last weekly facts re-check line; the keys an older version kept there, `weekly_started` of the removed weekly session,
the token keys `daily`, `fit` and the like, are left alone: the spend plugin copied them once), `scan.lock`, the human
log `scan-<date>.md` (all findings of a full scan and the `## Spend` tables) and the owner's `notes.md`. Each rule set
has `<retro folder>/sets/<set name>/` with:
- `new/`: findings no review has seen, one file per writer and run, never shared: `scan-<date>-<HHMMSS>.md` (full
  scan), `<date>-<session id8>-<HHMMSS>.md` (one transcript), `notes-<date>-<HHMMSS>.md` (owner notes), `add-...md`
  (`add`), `signals-<date>-<HHMMSS>.md` (`signals`); each finding is a line starting `- `;
- `seen/`: files moved there by `done`, deleted after SEEN_DAYS days;
- `items/<cause-key>.md`: one file per item, written by the retro session and the fix-loop commands; its lines:
  `scripts/fixes.py`.
The retro folder also holds `done.jsonl` (the done list) and `requests/` (revert requests): `scripts/fixes.py`.
Each retro project has `<retro folder>/<repo-folder-name>-<10 hex>/` (`folder_naming.folder_name`, the name of its
state folder) with `state.json`: `root` (the main checkout), `last_review`, `retro_started`, `retro_branch`,
`shown` (the `<set>/<file>` entries of `new/` the last `items` showed), and the keys of "Due" (`critical_announced`,
`questions`, `report_offered`, `signals_run`, `message_count`), of "Messages" (`messages_cursor`, `messages_at`,
`messages_pending`, `messages_pending_at`, `message_finds_seen`) and of the records (`no_result_seen`, `signals_seen`). Written
atomically (temp file and replace). The state folders of older versions also hold `new/`, `seen/` and `items/` of the
time before sets: on the first run the retro copies them into the set folders (`migrate_items`: an item goes to the set
of the files its `fix:` lines or text name, else to the project's own set; the old files stay where they are;
`sets/migrated.json` lists the folders done; what moved is printed).
The global subscription `~/.claude/rules-subscription.md` (env RULES_KIT_GLOBAL_DIR) is written from the plugin's
template on the first run when it is missing, and committed in that folder's git repository.
Transcripts: every `*.jsonl` under env DEV_KIT_PROJECTS_DIR, else `~/.claude/projects`, subagent ones in
`<session>/subagents/` included.

Run file: `<retro folder>/runs/<project folder name>.json`, written (atomically, under the project lock) at each
`hook-start` of the project, by `start` and by `done`: `{"root": <main checkout>, "retro_started": <ISO time or null>,
"last_review": <ISO time or null>, "retro_branch": <branch the retro left for its lead to merge or null>, "retro_due":
<true when the last review is REVIEW_HOURS old or missing and, in the sets the project reviews, RETRO_ENOUGH or more
finding lines wait in `new/`, or a revert request waits, or an item is `reverted` (its second try waits), or a `fixed`
item of the retro's own fixes (no `edit-`/`check-` item or other session's edit) has sessions started since its fix and the last review that its check has not read; or, with no REVIEW_HOURS
wait, a messages detail of "Due": `retro_due`>}`. dev-kit's
weekly docs session start reads it as a file (never an import) to wait for the retro and for the merge of its branch;
whether the branch is merged it asks git itself. The other way, `start` and `due` read dev-kit's `<state root>/<project
folder name>/docs.json` (`docs_started`, `docs_done`; env DEV_KIT_STATE_DIR, else `~/.claude/dev-kit`) as a file to
start no retro session while a docs session may still run (`docs_may_run`).

Due (owner, 2026-11-29, docs/features/fix-agent-problems-in-the-retro.md): nothing on a clock runs in a Lead, so the
Watcher runs `rules-kit due` and wakes the Lead with its lines; a Lead reads its flag file at its start, since a
message to a stopped Lead is lost. For each known retro project (its state folder records a `root` that is a retro
project; `--project`: only that one) it prints one line per reason (`--json`: a list of `{"project", "root",
"reason", "detail"}`), in this order:
- `retro`: `retro_reasons` gives any (as `retro_due` above; detail e.g. `7 new records; check waits <set>/<key>`), no
  retro still runs (`retro_running`: `retro_started` younger than START_GUARD_HOURS and newer than `last_review`;
  past START_GRACE_MINUTES only while a `Retro: <project>` session is live or the session list is unreadable) and
  no docs session may still run. The Lead then runs `rules-kit start`. RETRO_ENOUGH: see its comment. Two more
  details come from the messages (owner, 2026-12-04, docs/features/fix-agent-problems-in-the-retro.md: «100 нових повідомлень або три дні, що
  раніше»), with no REVIEW_HOURS wait: `<N> new messages` when the owner messages plus the sends to named sessions
  (as in "Messages") written since `last_review` reach DUE_MESSAGES, else `3 days since review` when `last_review` is
  DUE_DAYS days old (or missing) and one or more such messages wait. Each `due` counts them incrementally into the
  project state's `message_count` (`{transcript path: [byte offset, count, skipped]}`, `skipped`: a «Retro:» or
  «Docs:» title stands in it, its count is left out; a transcript with no entry is counted from `last_review`, else
  DUE_DAYS days back; when the project state stays locked, the count waits for the next `due`), so a `due` reads only
  the new bytes; `done` sets every count to 0 and keeps the offsets;
- `critical`: a critical line (`is_critical`: `| experiment alarm |`, `| move refusal |`, or a `| token spend |` /
  `| token waste |` line whose detail has the spend plugin's `critical`; and every line of a file `add --critical` wrote,
  `add-...-critical.md`) waits in `new/` of a set the project reviews and its mark `<set>/<file>#<line>` is not in the
  state's `critical_announced`; detail `<N> new; first: <kind>: <session>`. No retro starts out of turn any more: the
  Lead hands the item to a helper. `--mark critical` puts the marks of all critical lines waiting now there;
- `question`: one line per record in the state's `questions` (`{"item": "<set>/<key>", "why", "date"}`, left by
  `revert` when it parks an item after the second failed try, `fixes.question_why`), detail `<set>/<key>: <why>`,
  until `--mark question` empties the list;
- `report`: the state's `report_offered` is REPORT_WEEK_DAYS days old or missing and at least one interesting change
  (as in "Report") is in the report's window (detail `<N> interesting change(s); last offer <date or never>`); the
  Lead builds the report (`rules-kit report`), asks its `offer:` line unless it is `none`, and runs `--mark report`;
- `signals`: the state's `signals_run` (stamped by every `rules-kit signals` of the project) is DUE_DAYS days old or
  missing; with `--run-signals` `signals` runs now for the project (its output on stderr) and, when it succeeds, there
  is no line.
Each run also writes, per project it checked, the flag file `<retro folder>/due/<project folder>.json`: `{"root",
"checked": <ISO time>, "reasons": [{"reason", "detail"}]}` (no reasons: an empty list); `--mark` and a new question
rewrite it too. `--mark` needs `--project`; a state that stays locked: exit 1.

Start: `rules-kit start --project DIR` (the Lead, on a `retro` due line or the owner's ask) refuses with exit 1 and a
`not started: <why>` line when a docs session may still run, a retro of the project still runs (`retro_running`) or
no `claude` command is found; else, under the project lock, it stamps `retro_started` and `root`, writes the run file
and starts a background `Retro: <repo folder>` session on Sonnet (a helper session the owner is not in; the approver
runs on another model, Opus) running `/rules-kit:retro`, with the `--settings` file NO_REMOTE_CONTROL (no Remote
Control, so it stays out of the app), in the main checkout, and prints `started: Retro: <repo folder>` (`claude --bg`
is detached, so no session id is known here). Env RULES_KIT_NO_START=1: the stamp and the run file, no session,
`not started: RULES_KIT_NO_START=1 (stamped)`. The retro's `done` stamps `last_review`, which ends `retro_running`.

Locks (lock files made with O_EXCL; a lock older than its limit is taken over): the global `state.json` is read,
changed and written only while `scan.lock` exists (stale after LOCK_STALE_S). A transcript scan waits up to
LOCK_WAIT_TRANSCRIPT_S for it and then exits 0 with no output (its lines are read by the next full scan); a full scan
waits up to LOCK_WAIT_FULL_S. A project's `state.json` is read, changed and written only
while `state.lock` exists in its item folder (stale after PROJECT_LOCK_STALE_S, wait up to PROJECT_LOCK_WAIT_S): the
stamps of `hook-start`, `start`, `items`, `done`, `due --mark` and the scan's `root` record. `start` that cannot get
it starts nothing, so two starts at once never both start a retro session.

`scan` reads only what was appended to each transcript since the last scan (`state.json` keeps a byte offset per
file, up to the last complete line, and in `lines` the number of lines before it, so the parts know their line
numbers). On the first full scan (no full scan yet) a file last changed before `--days`
days ago (default 1) that has no offset is skipped and its offset set to its size, so it does not read the whole
history. A full scan writes `scan-<YYYY-MM-DD>.md` (local date; a second scan the same day with `--force` appends to
it), one line per finding, and each line also goes to the `new/` of the own set of its project (token lines from
the spend plugin too):

    - <project folder> | <session title (first 8 of its id)> or <session id>[ / subagent <type>] | <kind> | <detail>

A full scan also reads the new lines of `<retro folder>/notes.md` (offset kept in the global state) and then those of
the OLD notes file `~/.claude/dev-kit/retro/notes.md` (`old_notes_offset`; the owner's global docs still name that
path; a line the first copy put into the new file counts once) and puts each into
the `new/` of the own set of the retro project whose repository folder name equals the line's project field, ignoring
case; other lines are dropped. `script candidate` lines go to the own set of the project when all their sessions are of
one project, else to the own set of the project of the repository that holds this plugin (when it is a retro project).
`scan --transcript PATH` is for the SessionEnd hook: only that transcript and its `<id>/subagents/*.jsonl`, the same
per-transcript kinds (and the spend plugin's token findings of that transcript), no cross-transcript kinds, no
priority lines, no notes; its findings go to one `new/<date>-<id8>-<HHMMSS>.md` and are appended to `scan-<date>.md`;
nothing found, no file.

`items` first expires the one-off items of the sets the project reviews (`fixes.expire`, one `expired: <set>/<key>`
line each), then prints: the sets folder path; `sets: <the sets the project reviews>`; `last review: <local date and
time of last_review, or never>`; `claude code: <claude_version>` when the global state has it; the new findings of the
`new/` of those sets (token problems first, under "Priority"; each set under a `### <set>` heading; a line that names a
file of a recent fix ends `| possible breakage: <key>`, `fixes.breakage`); the revert requests of those sets
(`## Revert requests`, `<set> | <key>`); for each set under `### <set> (<its items folder>)` one line per `items/*.md`
file `<cause-key> | <status> | <kind> | sightings <N> | cost <X.Y>%` (N = the lines starting `- seen:`; cost = the sum of
the numbers `<X>% of the weekly limit` in those lines, which the spend plugin's findings carry, `cost 0%` for none), the
docs-run items first (kind `docs run`, see "Docs finding"), then the costliest, then the most seen, then by key (the
retro fixes in that order); and per set `landed fixes in the last 7 days (<set>): <N> of FIXES_PER_WEEK`
(`fixes.landed`, docs-run fixes left out). It records the `new/` file names it
showed (`<set>/<file>`); `done` moves exactly those to `seen/` of their set, sets `last_review`, records `retro_branch`
(`--branch`, else none) and deletes what is older than SEEN_DAYS in `seen/`. Findings that came after `items` stay
new. `items`, `add` and `done` print the work of the first run (the migration) on stderr.
`hook-start` (never fails, exit 0): a session titled `Retro:` or `Docs:` (or the old `Ретро:`, `Документація:`) does
nothing; in a retro project a full scan is spawned (detached) when none ran today and the scan lock is free; then,
under the project lock, it records `root` and writes the run file. It starts no session: the project's Lead starts the
retro (`rules-kit start`, see "Due" and "Start"); the weekly retro session is gone (owner, 2026-11-29). The weekly
docs session is not started here either: dev-kit's own SessionStart hook starts it.
`hook-end` in a retro project spawns (detached) `scan --transcript` of the ending session when its transcript
exists. Detached start: on Windows CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB (not
DETACHED_PROCESS, which makes the console children, git, open windows); when the session's job forbids the breakaway
(Popen raises OSError) it is started again without it. Elsewhere `start_new_session`.

Kinds, per transcript and per scan window (each subagent run, its own file, counts alone, never summed with another run
of its type; thresholds below):
- `repeated call`: the same tool with the same input, REPEAT_MIN or more times (`run_in_background` calls left out:
  a watcher a lead on dev-kit before 0.1.78 re-arms after each exit is by design; plan updates, PLAN_TOOL, too);
- `failed calls`: ERRORS_MIN or more tool results marked as an error;
- `many calls`: MANY_CALLS or more tool calls;
- `slow call`: a tool result that came SLOW_CALL_MIN or more minutes after its call (tools that wait on the owner
  by design, WAITING_TOOLS, are left out);
- `long pause`: SLOW_MODEL_MIN or more minutes between a tool result and the next assistant message;
- `claude app`: the Claude app itself failed a call, found by the tool's name, never by text (the same words stand in
  docs and plans): a `SendMessage` result whose JSON text has `"success": false` (not marked as an error: no such
  agent, a session not active, not delivered) or an error result of `Agent` or a session start tool
  (APP_START_TOOLS: a subagent limit, an unknown agent type, a refused folder). No threshold; ids are replaced
  (`cse_<id>`) and one line per distinct tool and text with `x<count>` when repeated, detail `<tool>[ x<N>]: <text>`.
  Results with APP_SKIP (`Re-send with the ref`, a one-time confirm, a hook error: normal flow or the project's own
  hook) are left out; lines older than the previous scan (a resumed session copies them) are not counted. Routed to
  ClaudeDevKit (see above). The full scan also reads `version` of every line (the highest of the scan, before
  anything else is read) and, when it is higher than `claude_version` of the global state, stores it and adds
  `- ClaudeDevKit | - | claude app | updated <old> -> <new>` (the first run stores it with no line);
  once in 7 days (global state `facts_recheck`, the day of the last one) it also adds
  `- ClaudeDevKit | - | claude app | weekly re-check due`, so the ClaudeDevKit retro starts and re-checks the facts;
- `hook refusal`: one hook's reason HOOK_REFUSALS_MIN or more times (an error result `<Event>:<Tool> hook error:
  <reason>`), detail `<event> x<N> (<plugin>): <reason>`;
- `talk <check>` (not for a subagent's file; `scripts/talk.py`): the replies to the owner that break a talk rule, one
  line per check and window, detail `<set>: <file>:<line> (<section>): x<N>; L<reply line>: <excerpt>`;
- `owner correction` (not for a subagent's file): the owner's messages that are a re-ask (`packets.reask`, the same
  check as the sign of `parts`; the first owner message of an `M:`, `Discuss:` or `Interaction:` session is its brief and left out;
  messages older than the previous scan are compared with, not counted), one line per window, detail `x<N>; L<line>:
  <his words>; ...` (the first QUOTES_MAX, each cut to QUOTE_CHARS, `|` made `/`). Recorded only, never fixed. A
  model's find in his messages comes as the same kind from `message-finds` (see "Messages");
- `needless message` (from `message-finds` only, see "Messages"): a message to a named session that a model judged
  needless; routed to the project's own set;
and per retro project (the projects of the transcripts read; the full scan also every known retro project), from
dev-kit's registry `<state root>/<project folder name>/sessions.json` (read as a file; state root as for `docs.json`):
- `session without result`: a Manager (title `M:`, the old `C:` too) with status `stopped` that no record names as
  its `predecessor` (`replaced` is a normal handoff) and whose branch (of its `worktree`, from `git worktree list`) is
  not in `git branch --merged main`; a worktree git no longer lists, a branch `main` or no `main` is unknown and
  skipped. Line `- <repo folder> | <name> (<id8>) | session without result | stopped, branch <b> not merged into main,
  no successor; task: <task>`. Also a task started again: a Manager whose `task` (never the title) is that of an
  earlier Manager without result as above (a placeholder `none`, `-`, `0`, empty, or the backlog file `BACKLOG.md`
  never counts); it gets `... | task started again (first: <name> (<id8>)); task: <task>`, naming the first Manager
  of that task without result. Each is recorded once: its mark (`stopped:<id>`, `repeat:<id>`) is kept in
  the project's `state.json` key `no_result_seen` (when that state stays locked, nothing is recorded this time).
  Routed to the project's own set. Recorded only, never fixed;
and per retro project from `rules-kit signals` (not the scan; `scripts/record_signs.py` holds what counts, the formats and
the thresholds; written to `new/signals-<date>-<HHMMSS>.md` of the project's own set, recorded only, never fixed):
- `weak code spot`: a file that bug-fix commits touched 3 or more times in the last 30 days of the project's git history
  (a bug fix: the subject names a fix; no `retro-fix:` commit, no release bump, no docs, plans, tests or sweeps), one
  line per file, `<file>: x<N> bug-fix commits in 30 days, maybe weak code structure here; <hash7> <subject>; ...`;
- `spend sign`, from the spend plugin's `stats --days N --project NAME --compare --json` (a spend plugin that is
  missing or fails: none): the project's share of the weekly limit when it rose against the N days before, each helper whose cost per run
  grew (3 or more runs in both periods), and always the biggest consumer with `look for one saving here, test with a
  two-variant experiment`. A record is made once: the project state key `signals_seen` (mark -> day) keeps the mark of a
  weak code spot as `weak:<file>@<hash7 of its newest fix commit>` (a new fix makes a new record) and of the spend lines of
  a run as `spend:<day>:<N>`, marks older than SIGNALS_KEEP_DAYS are dropped (when that state stays locked, `signals`
  exits 1 and records nothing);
and across transcripts:
- `script candidate`: the same Bash command of SCRIPT_MIN_CHARS or more in SCRIPT_SESSIONS or more sessions (subagents
  count with their session).
The plugin's own commands (containing OWN_COMMAND) count for neither repeats nor script candidates: rules run them.

Token findings (owner, 2026-11-20, docs/features/fix-agent-problems-in-the-retro.md): `long session`, `opus coder`,
`token spend` and `token waste` come from the spend plugin (its `findings`, its module doc, "Findings", holds the
units, the waste kinds, the thresholds and the line formats). Each line is routed like the other findings (a
`Retro:` or `Docs:` session's lines are dropped, the old titles too); `token ...` lines are the "Priority" part of `items`. The
scan file also gets the spend plugin's `## Spend` section of `| `-table lines (not findings; they stay in the scan
files only). Its lines of the kinds `experiment alarm` and `experiment result` go to the spend plugin's own set
(`spend_set()`, the set named as that plugin)
whatever their `cwd` (the experiments belong to the plugins); a critical token line (below) also gets a copy in that
set besides the own set of its project. Its other kinds (`rework`, `model mismatch`, `duplicate work`) are routed by
the `cwd` like the first four.

A critical line (see "Due") no longer starts a retro out of turn (owner, 2026-11-29): `due` tells the Lead.

Report (owner, 2026-12-13, plans/discuss-retro-review.md, «Owner's approval» 1-3: changes only, interesting ones by
name, one project, at most weekly): `rules-kit report --out PATH [--project DIR] [--days N]` writes a Markdown file and
prints its absolute path, then the line `offer: <question>` or `offer: none`. There is no report across projects.
Window: from the moment of the project's last offer (`report_offered`, stamped by `due --mark report`), else the last
REPORT_WEEK_DAYS days; `--days N`: the last N days. Changes: the `change:` lines (`scripts/fixes.py`; written with the
time of day, a line with none counts from the start of its day) of the items of the sets the project reviews; one with
source `retro` counts by its own moment while its item is `fixed`, `worked` or `needless` (the removal of a needless
edit, `revert --change`), one of any other source (`session`, `handed`, `sweep`) only once its item is `worked`, by the
moment of that verdict (its `mark:` line), so a verdict after the next offer still shows; a `fixed` or `worked` item with a `fix:` line in the window and no `change:` line is
one small hidden change with no saving. The file, plain Ukrainian:
- `# Ретро <repo folder> за тиждень` (`за N днів` for `--days` other than 7), an empty line;
- the interesting changes numbered: `<n>. <change>. Навіщо: <why>. Ефект: ~X% ліміту на тиждень менше. Лагодить:
  <effect>.` (`Навіщо` with a why, `Ефект` with a saving, `Лагодить` with an effect);
- `Ще N дрібних змін, разом ~X% ліміту.` for the rest (no `разом` part when they save nothing); `Змін немає.` with no
  change at all;
- an empty line, then `Ціна ретро: ~X% ліміту.`: the share of the weekly limit spent by the project's `Retro: <repo
  folder>` sessions (the old title too) started in the window, each by the spend plugin's `session --id` (as `fixes.budget`),
  summed; `Ціна ретро: невідомо.` when one is unknown.
Offer: `Ретро <repo folder> за тиждень: N змін, ~X% ліміту на тиждень менше. Показати?` (N the interesting changes, X
their summed saving), `... за тиждень: N змін у роботі сесій. Показати?` when they save nothing, `none` with no
interesting change. `report` exits 2 with no `--out`, `--days` not above 0, or no retro project.

Problem records (docs/features/ask-one-store-of-records.md; `record_events.py`): what the scan, `parts`, `signals` and `add` find
is also appended, one `problem` line each, to the store's live file, with names and numbers only. Keys: scan findings
`<session or subagent file>|<kind>|<line>` (many calls: no line; a talk check adds its name), an owner correction
`reask|<session>|<line>` (the spend plugin gives the same message the same key), `script_candidate|<hash>`, `no_result|<mark>`,
`<project>|<mark>` of `signals` (a spend sign adds what it is about), `<session or subagent file>|packet|<part start>`,
`agent_report|<day>|<hash of the text>`, a find of `message-finds` `<session>|message|<line>|<find kind, `_` for
spaces>` (problem kind `owner_correction` or `needless_message`, detail the find kind). The spend plugin's lines are not
written here: its own scan writes them.

Messages (owner, 2026-12-04, docs/features/fix-agent-problems-in-the-retro.md: «важливіше нічого не пропустить»): a model
reads every owner message and every message between sessions; this script only lays them out and records the finds.
`rules-kit messages` reads the main transcripts of the project (no subagent files; «Retro:» and «Docs:» sessions left
out, the old titles too) changed since `message_since` (the last reviewed `messages`, `messages_at`, else
`last_review`, else DUE_DAYS days back): a transcript in `messages_cursor` (`{path: line count}`) from the line after
its count, another one from the lines dated since that time (a line with no time is read). It collects each owner
message (`parts.prompt_kind` "owner"; the first one of an `M:`, `Discuss:` or `Interaction:` session is its brief, left out) with the
session's last text since his previous message (`reply before`, cut to REPLY_CHARS), and each SendMessage call to a
named session (`to` no bare hex subagent id and no `uds:` pipe; a `message` that is no text is left out) with whether
it failed (an error result or `"success": false`), and each letter sent by a Bash or PowerShell `mail send` call (its
result starts with the echo line MAIL_ECHO; the item's line, receiver and stated wait come from that result, its text
from the call's command (`command_letter`), else from the result when the `mail send` part ends the command; a
send with no echo line failed and is no letter). Each item has the ref `<session title> (<id8>) L<line>` (`|` in a
title made `/`; no title: `(<id8>) L<line>`). It writes `<retro folder>/messages/<project folder>-<YYYYMMDD-HHMMSS>/`
(folders older than SEEN_DAYS deleted): `owner-<n>.md` (OWNER_BATCH items each, or `--batch`), the sessions in the time
order of their first item, each `## Session <label>` with its items `### <ref>`, `time:`, `reply before:`, `owner:`,
and at the end `## Notes of these days`: the lines of the owner's notes files (both) of the project dated on a day
of the batch's items; `sends-<n>.md` (SENDS_BATCH items each, or `--batch`), the groups `## From <label> to <to>` in
the time order of their first send, items `### <ref>`, `time:` (`| FAILED SEND`), `message:`; texts are on one line,
cut to MESSAGE_CHARS. Each batch file starts with a 3-line header (what it holds). `counts.md`: owner messages per
session, sends per kind word (`kind_word`) and per pair. It prints each batch path, `counts: <path>` and `messages: <N>
owner in <S> session(s), <M> sends (<F> failed); batches: <a> owner, <b> sends`, and keeps the line counts of the
transcripts it read as `messages_pending` (its start time as `messages_pending_at`); `done` moves them into
`messages_cursor` and `messages_at`, so an aborted run reads the same lines again.
`rules-kit message-finds --file ANSWERS` reads the readers' lines `<ref> | <find kind> | <why>` (a `- ` before it and
backticks around a field are allowed; `none`, `<ref> | ok`, `<ref> | none[ | <why>]` and blank lines skipped; a find ending in `| noted`, which a
notes line of the batch already holds, is only counted; any other line is malformed: counted on stderr). Find kinds:
the owner levels OWNER_LEVELS (`high`, `medium`, `low`, `hint`; `none` is recorded nowhere) and the old OWNER_FINDS
make an `owner correction` finding, a level of IMPROVEMENT_SIGNS shown as `<level> (improvement sign)`; SEND_FINDS a
`needless message`. The ref is
resolved by its `(<id8>) L<line>` to the main transcript (of the project when several match) and its owner message
or named send. A find is skipped when the transcript cannot be resolved, when its record key is in the project
state's `message_finds_seen` (key -> day, kept SEEN_DAYS days) or twice in the file, and an owner find when the scan
counts that message as a re-ask (`scan_reask_at`: the scan's own `owner correction` line and record have it). Each
other find becomes the line `- <project folder> | <title> (<id8>) | <kind> | L<line>: <find kind>: <why>; owner:
«<words>»` (a send: `to <to>: «<words>»`) `| part: <part>` in a new `new/messages-<date>-<HHMMSS>.md` of the project's
own set, a problem record (see "Problem records") and, per part holding finds (`parts.body` of the part at work on
the line), one part packet (`packets.write`, general sign = the finding kind, its evidence the finds) under
`<retro folder>/packets/messages/` (older than SEEN_DAYS deleted), printed like the lines of `parts`, then `finds: <N>
written, ...; packets: <P>`. The packets go to `rules-kit:part-reader` as the ones of `parts` do.

Talk scores (plans/retro-talk.md, «Owner's approval» 4-6, 8): `rules-kit talk-scores --file ANSWERS` reads the same
owner-batch answers, every line `<ref> | <level>[ | <why>]` with a level of LEVEL_POINTS (`none` included; other lines
ignored; a ref twice keeps its last line). Per session (the ref's id8) the owner messages are the refs answered; under
SCORE_MIN_MESSAGES it is not scored, else score = max(1, 10 - points * 10 / messages), one decimal, points high 3,
medium 2, low 1, hint and none 0. The levels that are improvement signs are IMPROVEMENT_SIGNS, the one place to add a
criterion. The kind comes from the title prefix (TALK_KINDS: `L:`, `M:`, `Discuss:`, `Interaction:`, `Retro:`,
`Docs:`, the old prefixes mapped; else `other`, never picked). Every session gets a line in TALK_HISTORY of the
project's folder in the retro folder (`{"session", "title", "kind", "date", "run", "score" (null: not scored),
"messages", "levels": {level: count}}`). Per kind the lowest score under SCORE_MAX is picked (the first on a tie) and
gets a packet under `<retro folder>/packets/talks/` (older than SEEN_DAYS deleted): every owner message of the whole
transcript as `<title (id8)> L<n> owner [<level>: <why>]: ...` (the reader's ref, copyable) with this run's level and
why, every agent text (each cut to MESSAGE_CHARS), the notes lines whose session field is the title, "Earlier fixes":
per item of the candidate sets with status `fixed`, `worked` or `second-try` the line `<item key> | <set> | <files of
the fix> | <fix date> | <what>` from its last `fix:` line (`none` when empty), the candidate sets of the session part and their rule lines matched by the words of the whys.
Beside it goes the packet's `.json` (as `packets.write` writes: session, transcript, the session part and its lines,
the candidate sets, no signs), so `add --packet <talk packet>` takes it (no sign-gap line: it has no signs).
Printed: per session `score | <kind> | <title (id8)> | <score or not scored> | messages <N> | high <a> medium <b> low
<c> hint <d> none <e>`, per pick `pick | <kind> | <title (id8)> | score <N> | <packet path>`, per kind with a score
`average | <kind> | this run <avg> (<n>) | earlier <avg> (<n>)` (earlier: the history before this run; `- (0)` for
none), then `talk-scores: <S> session(s), <K> scored, <P> pick(s); history: <path>`.

Findings and item files are read as UTF-8 with a BOM allowed and bad bytes replaced. `notes.md` holds what only a
session can see; sessions append one line per case (agent-kit's `docs/process-mistakes.md`, or the doc of its setting `process_mistakes_doc`):

    - <YYYY-MM-DD> | <project> | <session name> | <correction | wrong order> | <what happened, one sentence>

Sweep (point 5 of plans/discuss-retro-review.md; replaces the hand-written `check-<slug>` items of ClaudeDevKit, in
every project): `rules-kit sweep` reads, per set the project reviews, `git log --no-merges --since=<last review>` (no
review: REPORT_WEEK_DAYS days back) of the set's root, else of `<project>/plugins/<root folder>` (an installed plugin's
source in the plugin repo). A commit that changed a file the set lists gets an item `check-<hash7>` (status `fixed`, a
`fix:` line ending `sweep edit`, a `change:` line from its subject with why `-`), unless an item of that set already
names its hash or its subject starts SWEEP_SKIP (the retro's `retro-fix` commits and their reverts). A set root in no git
repository: one date-only item per listed file changed after the last review, `check-<date>-<file slug>`. Printed:
`sweep item: <set>/<key> | <subject>` per item, then `sweep: <N> new item(s) since <time>`. `rules-kit change` does the
same for one edit, at once (`fixes.edit_item`). These items are checked like any fixed item (`check`; a plugin or
global set's item in every project's sessions) and never count to the weekly cap.

Docs finding (plans/discuss-retro-docs.md, «Owner's approval» 3-4): the weekly docs run (`Docs: <project>`) hands a
finding that would change rule text to the retro. `rules-kit docs-finding --file F --passage TEXT --change TEXT` finds
the set owning F (`file_owner`; a relative F is taken from the project's main checkout) and writes item KEY there
(default `docs-<file stem>-<first DOCS_KEY_WORDS words of the passage>`, kebab-case) with `fixes.docs_finding`
(`scripts/fixes.py`, "Docs-run items": kind `docs run`, `from: <repo folder>`, the `seen:` line `<date> | docs run |
<file> | <passage>`). Printed `docs item: <set>/<key>`, `known: <set>/<key>` for a closed item whose passage did not
change, or `no set: <file>` (exit 0: the docs run keeps its own item). `--from-item PATH` reads a docs item of the
weekly run (`# <title>`, `- status:`, `- seen: <date> | <file and passage>`, body lines `Було:`, `Це проблема, бо:`,
`Виправлення:`, `Стане:`): status `owner` or `open` and a path in its `seen:` text owned by a set (the first such
path) make the item KEY = the docs item's file name, passage `Було:` (else the `seen:` text), change `Виправлення:`
plus `Стане:`; printed `moved: <path> -> <set>/<key>`, else `kept: <path> (<why>)`. The docs item is not changed: the
caller closes it.

Pick (points 4, 6 and 8 of plans/discuss-retro-review.md, «Owner's approval»): `rules-kit pick` picks the sessions a
`rules-kit:talk-reader` reads whole, by counts with no model. Window: the one of `messages` (`message_since`).
Candidates: the project's main transcripts changed in it with PICK_MIN_OWNER or more owner messages (as `messages`
counts them: an `M:` / `Discuss:` / `Interaction:` session's first one is its brief); in the project that reviews
RETRO_SET or DOCS_SET also the «Retro:» / «Docs:» sessions of every project as `parts` takes them, for kind `work`
only. Counts per session:
- `ask`: AskUserQuestion calls, plus replies to the owner (the agent texts of a turn the owner opened) that hold a
  question block (`talk.QUESTION_BLOCK`) or whose last text ends with «?»;
- `write`: the words of those replies per reply, with PICK_MIN_REPLIES or more replies (else 0);
- `misread`: owner messages that match MISREAD_SIGNS (a bare «?» or «??..», «не зрозумів», «не так», «я ж казав»,
  «що?», «чому ти», «ні,» at the start);
- `work`: Agent calls plus Bash / PowerShell commands that match LAUNCH_COMMAND (`dev-kit-sessions start`, `claude
  ... -p`).
First the `rule-edit` parts of every candidate with owner talk: per Edit / Write / MultiEdit / NotebookEdit call on a
file `file_owner` gives a set for, or a `rules-kit change` command, a part from the PICK_EDIT_BEFORE-th owner message
before it through it (edits with no owner message between them: one part; none before it: no part). Then per kind in
PICK_KINDS order the PICK_PER_KIND sessions with the highest count above 0 not yet taken by an earlier kind, ties to the
later start (a session whose packet the cap kept out is not taken and does not count: the next one is tried); a kind's
packet is the whole session. A packet (`<retro folder>/packets/picks/`, or `--out`) has the
header line `Kind: <kind>`, the owner messages, agent texts and the asks, launches and rule edits, and the rule lines
of its candidate sets as a talk packet has; its `.json` beside it is what `packets.load` reads plus DEEP_KEY, so `add
--packet` takes it and ends the finding `| deep: <kind>`. Cap: tokens = chars / CHARS_PER_TOKEN over the run's packets
(default PICK_CAP); a packet that would pass it is not written (`(over the cap, not written)`), one longer than the
cap alone is cut to its last lines that fit. Prints `pick | <kind> | <title (id8)> | <count> | <packet path>` per
packet, then `pick total | <tokens> of <cap>`, and appends `{"date", "run", "packets": {kind: n}, "tokens", "files"}` to
`<project folder>/deep-runs.jsonl`. Frequency: the project state's DEEP_EVERY (default 1); a retro run is counted
when `last_review` changed since the last `pick` (DEEP_RUN); a run that is not due prints only `pick: not this run
(every N runs, next in M)` and writes nothing; a second `pick` in a due run picks again.
`rules-kit deep-cost` prints per the last DEEP_COST_RUNS pick runs `deep run | <date> | tokens N | packets: ...`, then
`deep findings | F | landed L | rejected R` (the items of the reviewed sets with a `seen:` line carrying `| deep: `;
landed: status `fixed` or `worked`), the limit used, and `deep-cost: ~X% of the weekly limit over N runs, F findings, L
landed; every K runs`. X: the packets' tokens over WEEKLY_LIMIT_UNITS (the spend plugin's seed, a token as one unit: a floor,
the reader's own output and prompt not counted). `--every N --why TEXT [--saves PCT]` sets DEEP_EVERY and adds a
`change:` line (source `retro`, «Глибокий розбір сесій тепер раз на N ретро») to the item DEEP_ITEM of RETRO_SET,
made with status `worked` when missing.

Spend table (point 8): `rules-kit spend-table` prints `spend-table | <project> | since <date> | ...`, then one row
`<source> | <tokens> | <share of the weekly limit> | <USD> | <note>` per source, the largest share first, unknown ones
last, then `top | <source> | ~<share>`. Window: `--days`, else since the last review (none: DUE_DAYS days). Sources:
wakes (`claude -p` runs and watcher resumes: the spend plugin does not separate them, one row «пробудження: невідомо»); hook
context (per hook-added context attachment of the project's transcripts its chars times the assistant messages after
it, / CHARS_PER_TOKEN); custom compact and context moves (a session whose first prompt is a slash command and that is
no real work, `fixes.real_work`: the prompt tokens of its first message); the project's «Retro:» and «Docs:» sessions
(their spend plugin session shares, as `retro_cost`); paid API calls (the spend plugin's API log files read as files, USD of the
project's lines, `невідомо` when none is priced). Tokens become a share over WEEKLY_LIMIT_UNITS. An unknown figure is
«невідомо», never 0.

Exit codes: 0 done, 2 bad arguments, 3 a refused self-fix (`fixed`).
"""
import argparse
import contextlib
import datetime
import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the launcher runs this file with runpy, which adds nothing
import claude_path  # noqa: E402  the `claude` command (a copy of dev-kit's, no plugin imports another's code)
import fixes  # noqa: E402  the fix loop on the item files: expiry, cap, replay, check, revert, done list
import folder_naming  # noqa: E402  the project's folder name and main checkout (a copy of dev-kit's `dev_kit_state`)
import packets  # noqa: E402  the parts with a sign and their packets for the part reader
import parts  # noqa: E402  a transcript split into parts by the skill, agent or hook at work
import rules_dir  # noqa: E402  the data folder and the one-time copy from dev-kit's retro folder
import session_titles  # noqa: E402  the new and the old session title prefixes
import record_events  # noqa: E402  the problem lines for the store of records
import record_signs  # noqa: E402  the weak code spot and spend sign records of `rules-kit signals` (not the spend plugin's)
import slot_plugin  # noqa: E402  runs the paid-api slot's command (token spend), no import of its code
import subscriptions  # noqa: E402  the rule sets, their subscription files and who owns a file
import talk  # noqa: E402  the talk rules checked on every reply to the owner

RETRO_ENV = rules_dir.DIR_ENV
SETS_FOLDER = "sets"  # in the retro folder: one folder per rule set (`new/`, `seen/`, `items/`)
MIGRATED_FILE = "migrated.json"  # in the sets folder: the per-project folders whose items were taken over once
FACTS_SET = "dev-kit"  # the set that owns the Claude app facts: the `claude app` lines go to it (else to ClaudeDevKit's set)
PROJECTS_ENV = "DEV_KIT_PROJECTS_DIR"
NO_START_ENV = "RULES_KIT_NO_START"  # 1: `rules-kit start` stamps but does not start the retro session (tests)
STATE_ENV = "DEV_KIT_STATE_DIR"  # dev-kit's state root (the same env as its `dev_kit_state.py`), read for `docs.json`
RUNS_FOLDER = "runs"  # in the retro folder: the run file of each project (see the module doc)
PROFILE_LINE = "## project-lead"  # the line of `.claude/dev-kit.md` that makes a project a retro project
FIXES_PER_WEEK = fixes.FIXES_PER_WEEK  # the cap of landed fixes per set per week, shown by `items`
DOCS_KEY_WORDS = 4  # words of the passage in a docs-run item's default key
DOCS_OPEN = ("owner", "open")  # the docs items `docs-finding --from-item` moves
DOCS_PATH = re.compile(r"[\w./-]+\.[A-Za-z]\w*")  # a file path in a docs item's `seen:` text
REVIEW_HOURS = 20  # no retro is due while the last review is younger
START_GRACE_MINUTES = 10  # a retro stamped this recently blocks a start even before its session shows in the list
AGENTS_ENV = "RULES_KIT_AGENTS_JSON"  # a file standing in for `claude agents --json` (tests)
START_GUARD_HOURS = 6  # a retro started this recently and not reviewed since (`done`) still runs: no second start
# A retro run costs a Sonnet session and an Opus approver; fewer new lines than this rarely show a cause that repeats,
# so they wait for more (build choice).
RETRO_ENOUGH = 5
DUE_DAYS = 3  # the `signals` run is due again after this many days (the owner's «every 3 days»)
DUE_FOLDER = "due"  # in the retro folder: the due flag file of each project (see the module doc, "Due")
DUE_REASONS = ("retro", "critical", "question", "report", "signals")  # the order of the `due` lines of a project
DUE_MARKS = ("critical", "report", "question")  # what `due --mark` stamps
CRITICAL_SEEN = "critical_announced"  # project state: the `<set>/<file>#<line>` of the critical lines already announced
QUESTIONS = "questions"  # project state: the owner questions of the retro (`fixes.revert` parks an item)
REPORT_OFFERED = "report_offered"  # project state: when the Lead last offered the report (`due --mark report`)
SIGNALS_RUN = "signals_run"  # project state: when `rules-kit signals` last ran for the project
CRITICAL_FILE_END = "-critical.md"  # an `add --critical` file: every line in it is critical
CRITICAL_LABEL_CHARS = 100  # the first critical line's kind and title in the `critical` detail
REPORT_WEEK_DAYS = 7  # the report's window with no offer yet, and how old the last offer must be for `due` `report`
SPEND_SET_KINDS = ("experiment alarm", "experiment result")  # the spend plugin's kinds for `spend_set()` whatever cwd
CRITICAL_KINDS = ("experiment alarm", "move refusal")  # a finding of these kinds is critical (`due`: `critical`)
REPORT_RETRO_STATUSES = ("fixed", "worked")  # a `retro` change counts in the report while its item has one of these
SEEN_DAYS = 30  # `done` deletes what is older in `seen/`
LOCK_NAME = "scan.lock"
LOCK_STALE_S = 600
LOCK_WAIT_TRANSCRIPT_S = 5
LOCK_WAIT_FULL_S = 60
PROJECT_LOCK_NAME = "state.lock"  # in a project's item folder, for its state.json
PROJECT_LOCK_STALE_S = 60
PROJECT_LOCK_WAIT_S = 2
RETRO_TITLE = session_titles.RETRO  # the title this script gives the retro session it starts
# Retro sessions and the weekly docs session of dev-kit, the old titles too: their findings are dropped, they start nothing.
SKIP_TITLES = session_titles.RETRO_PREFIXES + session_titles.DOCS_PREFIXES
RETRO_SET = fixes.SELF_SET  # the set a «Retro:» session's findings go to, whatever project it ran in
DOCS_SET = FACTS_SET  # the set a «Docs:» session's findings go to (dev-kit owns the docs session)
RUNNING_S = 600  # a «Retro:» or «Docs:» transcript changed this recently may still run: no run reads it yet
WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
HEAD_LINES = 200  # the lines of a transcript's start searched for its `cwd`
WORKTREES = re.compile(r"[\\/]\.claude[\\/]worktrees[\\/]", re.IGNORECASE)
URGENT_LINE = re.compile(r" \| token (spend|waste) \| ")
CRITICAL_TOKEN = re.compile(r" \| token (?:spend|waste) \| .*critical")  # the spend plugin: `critical`
WEEKLY_SHARE = re.compile(r"([\d.]+)% of the weekly limit")  # the cost the spend plugin puts into a finding's detail
Project = namedtuple("Project", "root name folder")  # main checkout, its folder name, the retro folder name
# One finding of a window: `lines` lay it to a part; `at` (its line, or None), `place` (a tool or hook event, or None) and
# `note` (names and numbers only) are for the store of records, `detail` is for the retro's own files.
Finding = namedtuple("Finding", "kind detail lines at place note")
RECORD_SOURCE = "rules-kit"  # the `source` of the problem lines
REPEAT_MIN = 3
ERRORS_MIN = 3
MANY_CALLS = 150
SLOW_CALL_MIN = 10
SLOW_MODEL_MIN = 5
SCRIPT_SESSIONS = 3
HOOK_REFUSALS_MIN = 2  # one refusal is the hook doing its work; a second one of the same reason is a call repeated
PART_FINDINGS = ("repeated call", "failed calls", "hook refusal")  # the technical findings laid to a part's set
PACKETS_FOLDER = "packets"  # in the retro folder: the packets of `rules-kit parts`
PACKETS_MAX = 20  # the packets one `parts` run writes at most (each costs one part reader); a re-ask packet is not counted
REASK_SIGN = "owner correction"  # the general sign of an owner's re-ask (packets.GENERAL): its packets are always written
NEEDLESS_KIND = "needless message"  # a message between sessions a model judged needless (`message-finds`)
# The find kinds of `rules-kit:message-reader` (module doc, "Messages"): an owner kind becomes REASK_SIGN, a send kind
# NEEDLESS_KIND.
OWNER_FINDS = ("owner re-asks", "owner says wrong", "session re-asks", "session misread")  # old kinds, still parsed
# The level the reader gives every owner message (plans/retro-talk.md, «Owner's approval» 2) and its score points.
LEVEL_POINTS = {"high": 3, "medium": 2, "low": 1, "hint": 0, "none": 0}
# The levels that are improvement signs (ibid. 8): the one place to add a new criterion; they cost no score points.
IMPROVEMENT_SIGNS = ("hint",)
OWNER_LEVELS = tuple(level for level in LEVEL_POINTS if level != "none")  # the levels that are finds
SCORE_MIN_MESSAGES = 5  # a conversation with fewer owner messages is not scored
SCORE_MAX = 10  # a score of 10 is never picked
TALK_KINDS = ((session_titles.LEAD_PREFIXES, "L:"), (session_titles.MANAGER_PREFIXES, "M:"),
              (session_titles.DISCUSS_PREFIXES, "Discuss:"), (session_titles.INTERACTION_PREFIXES, "Interaction:"),
              (session_titles.RETRO_PREFIXES, "Retro:"), (session_titles.DOCS_PREFIXES, "Docs:"))
TALK_HISTORY = "talk-scores.jsonl"  # in the project's retro folder: one line per scored or counted conversation
TALK_PACKETS = "talks"  # in the packets folder: the whole-conversation packets of `talk-scores`
SEND_FINDS = ("bare ack", "repeat", "same question again", "answer in files", "relay seen", "mechanical ping",
              "question without answer", "wrong wait")
MESSAGES_FOLDER = "messages"  # in the retro folder: the batch folders of `rules-kit messages`
MESSAGE_PACKETS = "messages"  # in the packets folder: the packets of `message-finds` (never over a `parts` packet)
OWNER_BATCH = 12  # owner messages per batch file: a reader missed half the corrections at 40 (test 2026-12-04, docs/tech/project-lead.md)
SENDS_BATCH = 20  # sends per batch file: shorter items, so more of them
REPLY_CHARS = 600  # the session's reply before an owner message is cut to this
MESSAGE_CHARS = 1500  # an owner message or a sent message is cut to this
MTIME_MARGIN_S = 120  # a transcript changed this little before the window still is read (clock and write delays)
DUE_MESSAGES = 100  # new messages (owner's plus named sends) since the last review that make a retro due
MESSAGE_COUNT = "message_count"  # project state: `{path: [byte offset, count, skipped]}` of the new messages (`due`)
MESSAGES_CURSOR = "messages_cursor"  # project state: `{path: line count}` read by the last reviewed `messages`
MESSAGES_AT = "messages_at"  # project state: when that `messages` ran
MESSAGES_PENDING = "messages_pending"  # project state: the cursor of the last `messages`, moved by `done`
MESSAGES_PENDING_AT = "messages_pending_at"
MESSAGE_FINDS_SEEN = "message_finds_seen"  # project state: record key -> day of each `message-finds` find written
NAMED_HEX = re.compile(r"^[0-9a-f]{8,}$", re.IGNORECASE)  # a subagent's id as a SendMessage `to`: not a named session
KIND_WORD = re.compile(r"^[\W_]*([A-ZА-ЯІЇЄҐ'’]{2,}(?: [A-ZА-ЯІЇЄҐ'’]{2,})*)(?![\w'’])")  # `ПИТАННЯ`, `ВЛАСНИК ВІДПОВІВ`
MESSAGE_REF = re.compile(r"\(([0-9a-f]{8})\) L(\d+)$", re.IGNORECASE)  # the end of a batch ref `<title> (<id8>) L<line>`
QUOTES_MAX = 3  # the owner's messages an `owner correction` line quotes
QUOTE_CHARS = 80  # each cut to this many characters
NO_RESULT_KIND = "session without result"
SESSIONS_FILE = "sessions.json"  # dev-kit's registry of the Managers in its project state folder (read as a file)
MAIN_BRANCH = "main"  # the branch a Manager's work is merged into
TASK_PLACEHOLDERS = {"", "none", "-", "0"}  # registry tasks that name no task: never a repeat
NO_RESULT_SEEN ="no_result_seen"  # the project state key: the `stopped:<id>` and `repeat:<id>` marks already recorded
SIGNALS_SEEN = "signals_seen"  # the project state key: mark -> day of each `rules-kit signals` record already made
SIGNALS_DAYS = 3  # the default spend window of `signals`, and how often the watcher runs it
SIGNALS_KEEP_DAYS = 60  # a mark older than this is dropped (a weak code spot looks back only 30 days)
SPEND_STATS_TIMEOUT_S = 120  # the spend plugin's `stats` call of `signals`
WAITING_TOOLS = {"AskUserQuestion"}
OWN_COMMAND = packets.OWN_COMMAND  # the plugins' own commands, run by rules at fixed moments (the Lead's checks)
SCRIPT_MIN_CHARS = 30  # shorter Bash commands (git status, ls) are not worth a script
DETAIL_CHARS = 160
CLAUDE_APP_KIND = "claude app"  # a finding about the Claude app itself, not about the session: routed to DEVKIT_NAME
DEVKIT_NAME = "claudedevkit"  # the retro project (lower-case repository folder name) that gets every `claude app` line
PLAN_TOOL = "update_plan"  # the end of the plan tool's name (`mcp__ccd_turn__update_plan`): a plan update is progress
MAIL_SHELLS = {"Bash", "PowerShell"}  # the tools a `dev-kit-sessions mail send` letter is sent with
MAIL_COMMAND = "mail send"  # in the call's command
MAIL_ECHO = "mail sent | "  # the first line of a sent letter's result: `mail sent | to=<name> | id= | kind= | wait=`
HEREDOC = re.compile(r"^([^\n]*?)<<-?[ \t]*(['\"]?)(\w+)\2([^\n]*)\n(.*?)\n[ \t]*\3[ \t]*$", re.MULTILINE | re.DOTALL)
APP_SEND_TOOLS = {"SendMessage"}  # a failure is a JSON result with "success": false, not marked as an error
APP_START_TOOLS = {"Agent", "mcp__ccd_session__start_session", "mcp__ccd_session__hand_off_to_session",
                   "mcp__ccd_session__spawn_task", "mcp__ccd_session__move_to_cloud"}  # a refusal is an error result
APP_SKIP = re.compile(r"Re-send with the ref|needs a one-time confirm|hook error")  # normal flow, the project's own hook
APP_IDS = ((re.compile(r"\b(cse|local)_[\w-]+"), r"\1_<id>"), (re.compile(r"cc-msg-\w+"), "cc-msg-<id>"),
           (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE), "<id>"))
# ids and hashes of a failure text, replaced so that the same failure of two sessions or two calls is one line
SPEND_TIMEOUT_FULL_S = 300  # the spend plugin's `findings` call of a full scan (it may read a week of transcripts)
SPEND_TIMEOUT_TRANSCRIPT_S = 60  # the same for the one-transcript scan of the SessionEnd hook


def background_set(title):
    """RETRO_SET for a «Retro:» title, DOCS_SET for a «Docs:» one (the old titles too), else None."""
    title = str(title or "").strip()
    if title.startswith(session_titles.RETRO_PREFIXES):
        return RETRO_SET
    return DOCS_SET if title.startswith(session_titles.DOCS_PREFIXES) else None


def background_ended(mtime, entries, run_start):
    """Whether a «Retro:» or «Docs:» session may be read: its transcript is RUNNING_S old and it started before
    `run_start` (the reading run's own start), so a run never reads itself."""
    begin = fixes.started(entries)
    return time.time() - mtime >= RUNNING_S and (begin is None or run_start is None or begin < run_start)


def background_sets_of(registry, project):
    """The sets among RETRO_SET and DOCS_SET that `project` reviews: it reads the «Retro:» / «Docs:» sessions of
    every project for them. None (no project): an empty set."""
    if project is None:
        return set()
    reviewed = reviewed_sets(registry, project)
    return {name for name in (RETRO_SET, DOCS_SET) if name in reviewed and name in registry.sets}


def run_start_of(project):
    """The start of the project's current retro run (`retro_started`), else now."""
    return parse_time(load_project(project_folder(project)).get("retro_started") or "") or now_utc()


def retro_dir(create=True):
    """The retro folder (module doc); with `create` it exists and holds the copy of dev-kit's old retro folder."""
    folder = rules_dir.data_dir()
    if create:
        folder.mkdir(parents=True, exist_ok=True)
        rules_dir.migrate(folder)
    return folder


def projects_dir():
    return Path(os.environ[PROJECTS_ENV]) if os.environ.get(PROJECTS_ENV) else Path.home() / ".claude" / "projects"


def today():
    return datetime.date.today().isoformat()


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def load_state(folder):
    """The global state (offsets, token statistics); read-modify-write it only under `scan_lock`."""
    path = folder / "state.json"
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    if not isinstance(state, dict):
        state = {}
    state.setdefault("offsets", {})
    state.setdefault("last_scan", "")
    return state


def write_json(path, data):
    """Write a JSON file atomically: a temp file of this process, then replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def save_state(folder, state):
    write_json(folder / "state.json", state)


def lock_age(path):
    """Seconds since the lock file was made, or None when there is none."""
    try:
        return time.time() - path.stat().st_mtime
    except OSError:
        return None


def lock_free(folder):
    """Whether no live scan lock is held (no lock file, or a stale one)."""
    age = lock_age(folder / LOCK_NAME)
    return age is None or age > LOCK_STALE_S


@contextlib.contextmanager
def scan_lock(folder, wait):
    """Hold `scan.lock` of the retro folder for the global state; yields False after `wait` s (see `file_lock`)."""
    with file_lock(folder / LOCK_NAME, wait, LOCK_STALE_S) as held:
        yield held


@contextlib.contextmanager
def project_lock(folder):
    """Hold `state.lock` of a project's item folder for its `state.json`; yields False when it stays taken."""
    folder.mkdir(parents=True, exist_ok=True)
    with file_lock(folder / PROJECT_LOCK_NAME, PROJECT_LOCK_WAIT_S, PROJECT_LOCK_STALE_S) as held:
        yield held


@contextlib.contextmanager
def file_lock(path, wait, stale):
    """Hold a lock file (made with O_EXCL; one older than `stale` s is taken over); yields False after `wait` s."""
    deadline = time.monotonic() + wait
    while True:
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except (FileExistsError, PermissionError):  # Windows: PermissionError while the other side deletes it
            age = lock_age(path)
            if age is not None and age > stale:
                with contextlib.suppress(OSError):
                    path.unlink()
                continue
            if time.monotonic() >= deadline:
                yield False
                return
            time.sleep(0.1)
            continue
        os.write(handle, str(os.getpid()).encode("ascii"))
        os.close(handle)
        break
    try:
        yield True
    finally:
        with contextlib.suppress(OSError):
            path.unlink()


def load_project(folder):
    """The state of one project's item folder (see the module doc); {} when none."""
    try:
        data = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_project(folder, data):
    write_json(folder / "state.json", data)


def remember_root(project):
    """Record the project's main checkout in its item folder state, so the notes can be sorted by repository name."""
    folder = retro_dir() / project.folder
    if load_project(folder).get("root") == str(project.root):
        return
    with project_lock(folder) as held:
        if held:  # else the next scan records it
            data = load_project(folder)
            data["root"] = str(project.root)
            save_project(folder, data)


def is_retro_project(root):
    """Whether the checkout `root` has a `## project-lead` line in `.claude/dev-kit.md`, or its own subscription file
    `.claude/rules-subscription.md`."""
    if (Path(root) / ".claude" / subscriptions.FILE_NAME).is_file():
        return True
    try:
        text = (Path(root) / ".claude" / "dev-kit.md").read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False
    return any(line.strip() == PROFILE_LINE for line in text.splitlines())


def head_cwd(path):
    """The `cwd` of the first line of a transcript that has one (within HEAD_LINES lines), or None."""
    try:
        with open(path, "rb") as handle:
            for number, raw in enumerate(handle):
                if number >= HEAD_LINES:
                    break
                if b'"cwd"' not in raw:
                    continue
                try:
                    entry = json.loads(raw)
                except ValueError:
                    continue
                cwd = entry.get("cwd") if isinstance(entry, dict) else None
                if isinstance(cwd, str) and cwd:
                    return cwd
    except OSError:
        pass
    return None


class Mapper:
    """Folders and transcripts to retro projects; the git calls are cached per cwd."""

    def __init__(self):
        self.roots = {}  # cwd -> main checkout
        self.projects = {}  # main checkout -> Project or None
        self.heads = {}  # transcript path -> cwd or None

    def root_of(self, cwd):
        """The main checkout of a folder; for a path git cannot read (a deleted worktree) the part before
        `/.claude/worktrees/`, else the folder itself."""
        if cwd not in self.roots:
            root = folder_naming.main_checkout(cwd)
            if root is None:
                base = WORKTREES.split(cwd, maxsplit=1)[0]
                root = folder_naming.main_checkout(base) or Path(base)
            self.roots[cwd] = root
        return self.roots[cwd]

    def project_of_cwd(self, cwd):
        """The retro project of a folder, or None."""
        if not isinstance(cwd, str) or not cwd.strip():
            return None
        root = self.root_of(cwd)
        key = str(root)
        if key not in self.projects:
            self.projects[key] = (Project(root, root.name, folder_naming.folder_name(root))
                                  if is_retro_project(root) else None)
        return self.projects[key]

    def project_of_transcript(self, path):
        """The retro project of a transcript (the `cwd` of its first lines), None for another or an unknown one."""
        key = str(path)
        if key not in self.heads:
            self.heads[key] = head_cwd(path)
        cwd = self.heads[key]
        if cwd is None:
            del self.heads[key]  # look again at the next call: the lines may come
        return self.project_of_cwd(cwd)

    def name_of_transcript(self, path):
        """The main checkout's folder name of a transcript, a retro project or not; None when it has no `cwd`."""
        self.project_of_transcript(path)
        cwd = self.heads.get(str(path))
        return self.root_of(cwd).name if cwd and cwd.strip() else None


def plugin_project(mapper):
    """The retro project of the repository that holds this plugin, or None."""
    return mapper.project_of_cwd(str(Path(__file__).resolve().parents[3]))


def known_roots():
    """Retro projects with an item folder: lower-case repository folder name -> (item folder name, main checkout)."""
    found = {}
    for state in sorted(retro_dir(create=False).glob("*/state.json")):
        root = load_project(state.parent).get("root")
        if isinstance(root, str) and root:
            found.setdefault(Path(root).name.lower(), (state.parent.name, root))
    return found


def known_root_paths():
    """The main checkouts recorded in the project folders' `state.json` (any name, a root listed once)."""
    roots = {}
    for state in sorted(retro_dir(create=False).glob("*/state.json")):
        root = load_project(state.parent).get("root")
        if isinstance(root, str) and root:
            roots.setdefault(subscriptions.fold(subscriptions.canon(root)), Path(root))
    return list(roots.values())


def set_dir(name):
    """The folder of one rule set: `new/`, `seen/` and `items/` of its findings (see the module doc)."""
    return retro_dir() / SETS_FOLDER / name


def load_registry(mapper=None, roots=()):
    """The rule sets (`subscriptions.discover`): the plugins next to this one, the global folder and every project
    known to the retro (recorded roots, this scan's projects, `roots`) that is a retro project."""
    found = {}
    candidates = known_root_paths() + [owner.root for owner in (mapper.projects.values() if mapper else ()) if owner]
    for root in list(candidates) + [Path(root) for root in roots]:
        found.setdefault(subscriptions.fold(subscriptions.canon(root)), Path(root))
    return subscriptions.discover(project_roots=[root for root in found.values()
                                                 if root.is_dir() and is_retro_project(root)])


def prepare(mapper=None, out=None, roots=()):
    """The registry for a command, after the first-run work: the global subscription is written from its template
    when missing, and the items of the old per-project folders are taken over once (`migrate_items`)."""
    retro_dir()
    subscriptions.ensure_global()
    registry = load_registry(mapper, roots)
    migrate_items(registry, out or sys.stdout)
    return registry


def set_name_of_root(registry, root):
    """The name of a project's own set: the set at its root, else the default one of that folder."""
    found = registry.set_at(root)
    return found.name if found else subscriptions.default_project(root).name


def project_set_name(registry, project):
    return set_name_of_root(registry, project.root)


def reviewed_sets(registry, project):
    """The names of the sets this project's retro handles: the sets whose subscription names it as reviewer, and its
    own set when that set is not known at all (a file that does not parse)."""
    names = [found.name for found in registry.reviewed_by(project.name)]
    if registry.set_at(project.root) is None:
        names.insert(0, project_set_name(registry, project))
    return names


def project_sets(registry, mapper, plugin=None):
    """Retro projects by lower-case repository folder name -> the name of their own set: the known ones, the ones this
    scan's transcripts belong to and `plugin` (the project that holds this plugin, when given)."""
    found = {}
    for root in known_root_paths():
        found.setdefault(root.name.lower(), set_name_of_root(registry, root))
    for owner in mapper.projects.values():
        if owner:
            found.setdefault(owner.name.lower(), set_name_of_root(registry, owner.root))
    if plugin:
        found.setdefault(plugin.name.lower(), set_name_of_root(registry, plugin.root))
    return found


FACT_LINE = re.compile(r"\s*(claude app|owner check)\b", re.IGNORECASE)  # an added line about a Claude app fact
PATH_TOKEN = re.compile(r"[^\s|`\"'()<>,;«»]+")
PART_REF = re.compile(r"(?<![\w:/.-])([a-z][\w-]*):([a-z][\w-]*)(?![\w:/-])")
FILE_ENDINGS = (".md", ".py", ".json", ".ps1", ".psd1", ".mjs", ".cs", ".sh", ".yml", ".css", ".html")


def sets_of_text(text, registry, roots):
    """The sets a text names, the most named first: by the files it names (a path, absolute or relative to one of
    `roots`, which the registry says a set owns), else by the skills and agents it names (`plugin:name`)."""
    counts = {}
    order = []
    for token in PATH_TOKEN.findall(text):
        token = re.sub(r":\d+(-\d+)?$", "", token.rstrip(".:"))
        if not ("/" in token or "\\" in token or token.endswith(FILE_ENDINGS)):
            continue
        token = str(Path(token).expanduser()) if token.startswith("~") else token
        absolute = token.startswith("/") or re.match(r"^[A-Za-z]:", token)
        for path in ([Path(token)] if absolute else [Path(root) / token for root in roots]):
            owner = registry.owner(path)
            if owner:
                counts[owner.set.name] = counts.get(owner.set.name, 0) + 1
                order.append(owner.set.name)
                break
    if not counts:
        for kind_ref in PART_REF.finditer(text):
            reference = kind_ref.group(0)
            for kind in ("skill", "agent"):
                for found in registry.candidates(kind, reference):
                    counts[found.name] = counts.get(found.name, 0) + 1
                    order.append(found.name)
    return sorted(counts, key=lambda name: (-counts[name], order.index(name)))


def text_roots(root):
    """The folders a relative path in a finding or an item may be written against: the project, the repository that
    holds this plugin and the owner's global folder."""
    return [Path(root), subscriptions.plugins_dir().parent, subscriptions.global_dir()]


def migrate_items(registry, out):
    """Take over the item and new-finding files of the old per-project folders once, into the set folders: an item goes
    to the set of the files its `fix:` lines name, else of the files its text names, else the project's own set; a
    finding file goes to the project's own set. Copies, never over a file (a file that differs keeps both under
    another name); the old folders stay as they are. A folder with no recorded root waits for a later run. What moved is
    printed, once; `sets/migrated.json` lists the folders done."""
    sets = retro_dir() / SETS_FOLDER
    marker = sets / MIGRATED_FILE
    try:
        done_folders = json.loads(marker.read_text(encoding="utf-8")).get("folders", {})
    except (OSError, ValueError, AttributeError):
        done_folders = {}
    if not isinstance(done_folders, dict):
        done_folders = {}
    changed = False
    for state in sorted(retro_dir().glob("*/state.json")):
        old = state.parent
        root = load_project(old).get("root")
        if old.name == SETS_FOLDER or old.name in done_folders or not isinstance(root, str) or not root:
            continue
        own = set_name_of_root(registry, root)
        moved = []
        for path in sorted((old / "items").glob("*.md")) if (old / "items").is_dir() else []:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            fix_lines = "\n".join(line for line in text.splitlines() if line.startswith("- fix:"))
            named = sets_of_text(fix_lines, registry, text_roots(root)) or sets_of_text(text, registry, text_roots(root))
            target = named[0] if named else own
            moved += copy_file(path, set_dir(target) / "items", f"{path.stem}-{Path(root).name.lower()}{path.suffix}",
                               f"{old.name}/items/{path.name} -> {SETS_FOLDER}/{target}/items/", normalize_item)
        for path in sorted((old / "new").glob("*.md")) if (old / "new").is_dir() else []:
            moved += copy_file(path, set_dir(own) / "new", None, f"{old.name}/new/{path.name} -> {SETS_FOLDER}/{own}/new/")
        done_folders[old.name] = {"set": own, "moved": len(moved)}
        changed = True
        for line in moved:
            print("moved " + line, file=out)
    if changed:
        write_json(marker, {"folders": done_folders})


def normalize_item(data):
    """The bytes of an old item with its status of the old retro rewritten (`fixes.normalize_text`: `disputed` is
    `waiting`, `trivial-fixed` is `fixed`); its old-format `fix:` lines stay, `fixes.Item.fixes` reads them."""
    return fixes.normalize_text(data.decode("utf-8", errors="surrogateescape")).encode("utf-8", errors="surrogateescape")


def copy_file(source, folder, alternative, label, transform=None):
    """Copy `source` into `folder` under its own name (the bytes through `transform` when given); when that name holds
    other bytes, under `alternative` (or a numbered name when there is none). `[label]` when something was copied, []
    for an identical file already there."""
    data = source.read_bytes()
    if transform:
        data = transform(data)
    folder.mkdir(parents=True, exist_ok=True)
    names = [source.name] + ([alternative] if alternative else []) + [f"{source.stem}-{n}{source.suffix}" for n in range(1, 100)]
    for name in names:
        target = folder / name
        if not target.exists():
            target.write_bytes(data)
            return [label]
        try:
            if target.read_bytes() == data:
                return []
        except OSError:
            continue
    return []


def write_new(set_name, name, lines):
    """Write `lines` to a new file of the set's `new/` folder, never over another file; None for no lines."""
    if not lines:
        return None
    new = set_dir(set_name) / "new"
    new.mkdir(parents=True, exist_ok=True)
    stem = name[:-len(".md")]
    for number in range(1000):
        path = new / (name if number == 0 else f"{stem}-{number}.md")
        try:
            handle = open(path, "x", encoding="utf-8")
        except FileExistsError:
            continue
        with handle:
            handle.write("".join(line + "\n" for line in lines))
        return path
    return None


def parse_time(value):
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def short(text):
    text = " ".join(str(text).split())
    return text if len(text) <= DETAIL_CHARS else text[:DETAIL_CHARS - 3] + "..."


def read_new_lines(path, offset):
    """The complete lines appended after `offset`, and the offset after the last complete line."""
    try:
        with open(path, "rb") as handle:
            handle.seek(offset)
            data = handle.read()
    except OSError:
        return [], offset
    end = data.rfind(b"\n")
    if end < 0:
        return [], offset
    return data[:end + 1].splitlines(), offset + end + 1


def session_label(path, root):
    """(project folder, session key, label) of a transcript path; a subagent's key is its parent session."""
    rel = path.relative_to(root).parts
    project = rel[0] if len(rel) > 1 else ""
    if "subagents" in rel:
        session = rel[rel.index("subagents") - 1]
        kind = "subagent"
        meta = path.with_suffix(".meta.json")
        try:
            kind = "subagent " + str(json.loads(meta.read_text(encoding="utf-8")).get("agentType") or "").strip()
        except (OSError, ValueError):
            pass
        return project, session, kind.strip()
    return project, path.stem, ""


def result_text(block):
    """The text of a tool result block (a string, or a list of text blocks)."""
    content = block.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(part.get("text") or "") for part in content
                         if isinstance(part, dict) and part.get("type") == "text")
    return ""


def app_error(name, block):
    """The text of a failure of the Claude app in a tool result (see `claude app` in the module doc), with its ids
    replaced and cut to DETAIL_CHARS; None for any other result. Matched by the tool's name, never by the text: the same
    words stand in docs, plans and the output of other tools."""
    if name in APP_SEND_TOOLS:
        try:
            data = json.loads(result_text(block))
        except ValueError:
            return None
        if not isinstance(data, dict) or data.get("success") is not False:
            return None
        text = data.get("message") or data.get("display")
    elif name in APP_START_TOOLS and block.get("is_error"):
        text = result_text(block)
    else:
        return None
    text = " ".join(re.sub(r"</?tool_use_error>", "", str(text or "")).split())
    if APP_SKIP.search(text):
        return None
    for pattern, replacement in APP_IDS:
        text = pattern.sub(replacement, text)
    return short(text or "(no text)")


def version_of(value):
    """A Claude Code version string like `2.1.330` as a tuple of numbers, or None."""
    try:
        return tuple(int(part) for part in value.split("."))
    except (AttributeError, ValueError):
        return None


def analyse(lines, since=None, first_line=1, at_start=True, hooks=None):
    """Counters of one transcript window: calls, repeats, errors, slow calls, pauses, Bash commands, title,
    app failures (`app`) and the highest Claude Code version of its lines (`version`). Token units are not counted
    here (the spend plugin reads the transcripts for them); lines dated before `since` are not counted. Also the window's
    parts (`parts.split`, the lines numbered from `first_line`), the lines of its errors, of each repeated call's first
    use and of its hook refusals, and its talk hits (`talk.check_entries`; `at_start`: the window starts the file)."""
    calls = {}
    repeats = Counter()
    first_input = {}
    first_line_of = {}  # repeat key -> the line of its first call
    errors = 0
    error_tools = Counter()
    error_lines = []
    refusals = []  # (line, event, reason, command)
    slow = []
    slow_lines = []  # the result line of each slow call
    pauses = []
    pause_lines = []  # the line of the reply after each pause
    bash = set()
    app = Counter()  # (tool, failure text) -> times
    app_lines = {}  # the same key -> the line of the first such failure
    times = {}  # line -> its timestamp text
    version = None
    title = ""
    last_result_time = None
    entries = []
    owner = []  # (line, text, fresh) of each owner message, for the `owner correction` check
    results_seen = set()  # tool_use ids whose result was counted: a transcript may hold the same block twice
    for index, raw in enumerate(lines):
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        number = first_line + index
        entries.append((number, entry))
        found_version = version_of(entry.get("version"))
        if found_version and (version is None or found_version > version):
            version = found_version  # the highest, never the last: a resumed session copies lines of older versions
        kind = entry.get("type")
        if kind == "custom-title":
            title = entry.get("customTitle") or title
            continue
        if kind not in ("assistant", "user"):
            continue
        stamp = parse_time(entry.get("timestamp"))
        times[number] = entry.get("timestamp")
        message = entry.get("message") or {}
        content = message.get("content")
        fresh = not (since and stamp and stamp < since)
        if kind == "user" and parts.prompt_kind(entry) == "owner":
            owner.append((number, parts.text_of(content), fresh))
        if not isinstance(content, list):
            content = []
        if kind == "assistant":
            if last_result_time and stamp:
                gap = (stamp - last_result_time).total_seconds() / 60
                if gap >= SLOW_MODEL_MIN:
                    pauses.append(gap)
                    pause_lines.append(number)
            last_result_time = None
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                if block.get("id") and block.get("id") in calls:
                    continue  # the same tool_use written twice: counted once
                name = block.get("name") or "?"
                tool_input = block.get("input") or {}
                key = name + " " + json.dumps(tool_input, sort_keys=True, ensure_ascii=False)
                own = name == "Bash" and isinstance(tool_input, dict) and any(
                    own_command in str(tool_input.get("command")) for own_command in OWN_COMMAND)
                if not (isinstance(tool_input, dict) and tool_input.get("run_in_background")) and not own \
                        and not name.endswith(PLAN_TOOL):
                    repeats[key] += 1  # an older lead's re-armed background watcher, the plugin's own checks and plan updates are by design
                    first_line_of.setdefault(key, number)
                first_input.setdefault(key, (name, tool_input))
                calls[block.get("id")] = (name, stamp)
                if name == "Bash" and isinstance(tool_input, dict) and tool_input.get("command") and not own:
                    command = " ".join(str(tool_input["command"]).split())
                    if len(command) >= SCRIPT_MIN_CHARS:
                        bash.add(command)
        else:
            got_result = False
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_result":
                    continue
                use_id = block.get("tool_use_id")
                if use_id:
                    if use_id in results_seen:
                        continue  # the same tool_result written twice: counted once
                    results_seen.add(use_id)
                got_result = True
                name, called = calls.get(block.get("tool_use_id"), ("?", None))
                if block.get("is_error"):
                    errors += 1
                    error_tools[name] += 1
                    error_lines.append(number)
                    refusal = parts.hook_refusal(result_text(block))
                    if refusal:
                        refusals.append((number,) + refusal)
                text = app_error(name, block) if fresh else None  # a resumed session copies old lines: not again
                if text:
                    app[(name, text)] += 1
                    app_lines.setdefault((name, text), number)
                if called and stamp and name not in WAITING_TOOLS:
                    minutes = (stamp - called).total_seconds() / 60
                    if minutes >= SLOW_CALL_MIN:
                        slow.append((name, minutes))
                        slow_lines.append(number)
            last_result_time = stamp if got_result else None
    return {
        "title": title, "calls": len(calls), "repeats": repeats, "first_input": first_input, "errors": errors,
        "error_tools": error_tools, "slow": slow, "pauses": pauses, "bash": bash, "app": app, "version": version,
        "first_line_of": first_line_of, "error_lines": error_lines, "refusals": refusals,
        "parts": parts.split(entries, hooks=hooks), "talk": talk.check_entries(entries, at_start),
        "owner": owner, "at_start": at_start,
        "slow_lines": slow_lines, "pause_lines": pause_lines, "app_lines": app_lines, "times": times,
    }


def merge(a, b):
    """The counters of two windows of one label added together."""
    return {
        "title": b["title"] or a["title"], "calls": a["calls"] + b["calls"], "repeats": a["repeats"] + b["repeats"],
        "first_input": {**b["first_input"], **a["first_input"]}, "errors": a["errors"] + b["errors"],
        "error_tools": a["error_tools"] + b["error_tools"], "slow": a["slow"] + b["slow"],
        "pauses": a["pauses"] + b["pauses"], "bash": a["bash"] | b["bash"],
        "app": a["app"] + b["app"], "version": max(filter(None, (a["version"], b["version"])), default=None),
        "first_line_of": {**b["first_line_of"], **a["first_line_of"]}, "error_lines": a["error_lines"] + b["error_lines"],
        "refusals": a["refusals"] + b["refusals"], "parts": a["parts"] + b["parts"], "talk": a["talk"] + b["talk"],
        "owner": a["owner"] + b["owner"], "at_start": a["at_start"],
        "slow_lines": a["slow_lines"] + b["slow_lines"], "pause_lines": a["pause_lines"] + b["pause_lines"],
        "app_lines": {**b["app_lines"], **a["app_lines"]}, "times": {**b["times"], **a["times"]},
    }


def corrections(result, skip_first):
    """The owner messages of a window that are a re-ask (`packets.reask`, the same check as the sign `owner
    correction` of `parts`), `(line, text)` each. `skip_first`: the first owner message of the file is another
    session's brief (an `M:`, `Discuss:` or `Interaction:` session). Messages a resumed session copied (older than the last scan) are
    compared with, never counted."""
    owner = result.get("owner", [])
    first = owner[0][0] if owner and result.get("at_start") else None
    found, before = [], []
    for number, text, fresh in owner:
        if skip_first and number == first:
            continue
        clean = talk.cleaned(text)
        if fresh and packets.reask(clean, before[-packets.REPEAT_LOOKBACK:]) is not None:
            found.append((number, text))
        before.append(clean)
    return found


def correction_detail(found):
    """`x<N>; L<line>: <words>; ...`: the count and the first QUOTES_MAX messages, each cut to QUOTE_CHARS."""
    quotes = []
    for number, text in found[:QUOTES_MAX]:
        words = " ".join(str(text).split()).replace("|", "/")
        quotes.append(f"L{number}: {words if len(words) <= QUOTE_CHARS else words[:QUOTE_CHARS - 3] + '...'}")
    return f"x{len(found)}; " + "; ".join(quotes)


def state_root():
    """dev-kit's state root (env DEV_KIT_STATE_DIR, else `~/.claude/dev-kit`)."""
    return Path(os.environ[STATE_ENV]) if os.environ.get(STATE_ENV) else Path.home() / ".claude" / "dev-kit"


def path_key(path):
    return subscriptions.fold(str(path).replace("\\", "/").rstrip("/"))


def worktree_branches(root):
    """Each worktree git knows of the repository (a deleted but not pruned one too) -> its branch, or None when git
    fails."""
    code, text = fixes.git(root, "worktree", "list", "--porcelain")
    if code != 0:
        return None
    found, path = {}, None
    for line in text.splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):].strip()
        elif line.startswith("branch refs/heads/") and path:
            found[path_key(path)] = line[len("branch refs/heads/"):].strip()
    return found


def merged_branches(root):
    """The branches merged into MAIN_BRANCH, or None when git fails (no such branch)."""
    code, text = fixes.git(root, "branch", "--merged", MAIN_BRANCH, "--format=%(refname:short)")
    return {line.strip() for line in text.splitlines() if line.strip()} if code == 0 else None


def no_result_records(project):
    """`(mark, line)` of each `session without result` of a retro project not recorded before (module doc, Kinds)."""
    try:
        records = json.loads((state_root() / project.folder / SESSIONS_FILE).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    if not isinstance(records, list):
        return []
    managers = [record for record in records if isinstance(record, dict) and isinstance(record.get("id"), str)
                and str(record.get("name") or "").startswith(session_titles.MANAGER_PREFIXES)]
    seen = set(load_project(retro_dir() / project.folder).get(NO_RESULT_SEEN) or [])
    successors = {record.get("predecessor") for record in records if isinstance(record, dict)}

    def label(record):
        return f"{' '.join(str(record.get('name')).split())} ({record['id'][:8]})"

    found = []
    failed = {}  # task -> the first Manager of it that ended without result
    branches = merged = None
    for record in managers:
        task = task_key(record.get("task"))
        if task and task in failed:
            mark = f"repeat:{record['id']}"
            if mark not in seen:
                found.append((mark, f"- {project.name} | {label(record)} | {NO_RESULT_KIND} | task started again "
                                    f"(first: {label(failed[task])}); task: {short(task)}"))
        if record.get("status") != "stopped" or record["id"] in successors:
            continue
        if branches is None:
            branches, merged = worktree_branches(project.root) or {}, merged_branches(project.root)
        branch = branches.get(path_key(record.get("worktree") or ""))
        if not branch or branch == MAIN_BRANCH or merged is None or branch in merged:
            continue  # a gone worktree or branch is unknown: skipped
        if task:
            failed.setdefault(task, record)
        mark = f"stopped:{record['id']}"
        if mark not in seen:
            found.append((mark, f"- {project.name} | {label(record)} | {NO_RESULT_KIND} | stopped, branch {branch} "
                                f"not merged into {MAIN_BRANCH}, no successor; task: {short(record.get('task') or '-')}"))
    return found


def task_key(task):
    """A registry `task` as one line, or '' for a placeholder (TASK_PLACEHOLDERS) or the backlog file: many Managers
    share those, so they mark no repeat."""
    text = " ".join(str(task or "").split())
    if text.lower() in TASK_PLACEHOLDERS or text.replace("\\", "/").rsplit("/", 1)[-1].lower() == "backlog.md":
        return ""
    return text


def record_no_result(project, found):
    """Store the marks of `found` in the project state; False (record nothing now) when its lock stays taken."""
    folder = retro_dir() / project.folder
    with project_lock(folder) as held:
        if not held:
            return False
        data = load_project(folder)
        data[NO_RESULT_SEEN] = sorted(set(data.get(NO_RESULT_SEEN) or []) | {mark for mark, _ in found})
        save_project(folder, data)
    return True


def spend_stats(project, days):
    """The object of the spend plugin's `stats --days N --project NAME --compare --json` (a process, never an import),
    or None when no spend plugin is installed, it fails or prints no object."""
    done = slot_plugin.run("paid-api", ["stats", "--days", f"{days:g}", "--project", project.name, "--compare", "--json"],
                           SPEND_STATS_TIMEOUT_S)
    if not done or done.returncode != 0:
        return None
    try:
        data = json.loads(done.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def signal_records(project, days):
    """`(mark, lines)` of each record `rules-kit signals` can make now (module doc, Kinds): a weak code spot per file,
    the spend lines of this run together."""
    found = [(f"weak:{spot['file']}@{spot['newest']}", [record_signs.weak_line(project.name, spot)])
             for spot in record_signs.weak_spots(project.root, now_utc())]
    stats = spend_stats(project, days)
    if stats is None:
        print("the paid-api slot's plugin gave no stats: no spend signs this time", file=sys.stderr)
    else:
        lines = record_signs.spend_lines(project.name, stats, days)
        if lines:
            found.append((f"spend:{today()}:{days:g}", lines))
    return found


def signals_command(directory=None, days=SIGNALS_DAYS, out=None):
    """Write the records of `signal_records` that no earlier run made to a new file of the project's own set, and keep
    their marks and the run's time (SIGNALS_RUN) in the project state; 1 when that state stays locked."""
    out = out or sys.stdout
    if days <= 0:
        print("--days needs a number above 0", file=sys.stderr)
        return 2
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    records = signal_records(project, days)
    folder = project_folder(project)
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        data = load_project(folder)
        limit = datetime.date.today() - datetime.timedelta(days=SIGNALS_KEEP_DAYS)
        seen = {}
        for mark, day in (data.get(SIGNALS_SEEN) or {}).items():
            with contextlib.suppress(ValueError, TypeError):
                if datetime.date.fromisoformat(day) >= limit:
                    seen[mark] = day
        fresh = [(mark, lines) for mark, lines in records if mark not in seen]
        lines = [line for _, group in fresh for line in group]
        stamp = datetime.datetime.now()
        path = write_new(project_set_name(registry, project),
                         f"signals-{stamp.date().isoformat()}-{stamp.strftime('%H%M%S')}.md", lines)
        if fresh:
            data[SIGNALS_SEEN] = {**seen, **{mark: today() for mark, _ in fresh}}
        data[SIGNALS_RUN] = now_utc().isoformat()  # `due` offers the next run DUE_DAYS after this one
        save_project(folder, data)
    for mark, group in fresh:
        record_signals(project.name, mark, group)
    print(f"added {len(lines)} record(s) to {path}" if path else "no new records", file=out)
    for line in lines:
        print(line, file=out)
    return 0


def finding_records(result):
    """The `Finding`s of a window, in the order of `findings_of`."""
    found = []
    for key, count in result["repeats"].most_common():
        if count < REPEAT_MIN:
            break
        name, tool_input = result["first_input"][key]
        lines = [result["first_line_of"][key]] if key in result.get("first_line_of", {}) else []
        found.append(Finding("repeated call", f"{name} x{count}: {short(json.dumps(tool_input, ensure_ascii=False))}", lines,
                             lines[0] if lines else None, name, f"x{count}"))
    if result["errors"] >= ERRORS_MIN:
        tools = ", ".join(f"{name} x{count}" for name, count in result["error_tools"].most_common())
        lines = list(result.get("error_lines", []))
        detail = f"{result['errors']} ({tools})"
        found.append(Finding("failed calls", detail, lines, lines[0] if lines else None,
                             result["error_tools"].most_common(1)[0][0], detail))
    by_reason = defaultdict(list)
    for number, event, reason, _ in result.get("refusals", []):
        by_reason[(event, " ".join(reason.split())[:DETAIL_CHARS])].append(number)
    for (event, reason), numbers in by_reason.items():
        if len(numbers) >= HOOK_REFUSALS_MIN:
            found.append(Finding("hook refusal", f"{event} x{len(numbers)}: {short(reason)}", numbers, numbers[0], event,
                                 f"x{len(numbers)}"))
    if result["calls"] >= MANY_CALLS:
        detail = f"{result['calls']} tool calls"
        found.append(Finding("many calls", detail, [], None, None, detail))
    for (name, minutes), number in zip(result["slow"], result["slow_lines"]):
        detail = f"{name} took {minutes:.0f} min"
        found.append(Finding("slow call", detail, [], number, name, detail))
    if result["pauses"]:
        longest = max(result["pauses"])
        detail = f"{len(result['pauses'])} pause(s) before the next reply, longest {longest:.0f} min"
        found.append(Finding("long pause", detail, [], result["pause_lines"][result["pauses"].index(longest)], None, detail))
    for (name, text), count in result["app"].most_common():  # no threshold: one failure of the app is a fact
        times = f" x{count}" if count > 1 else ""
        found.append(Finding(CLAUDE_APP_KIND, f"{name}{times}: {text}", [], result["app_lines"][(name, text)], name,
                             f"x{count}"))
    return found


def findings_of(result, with_lines=False):
    """`(kind, detail)` of each finding of a window; with `with_lines`, `(kind, detail, lines)`: the lines that lay a
    `repeated call`, `failed calls` or `hook refusal` to a part (empty for the other kinds)."""
    return [(found.kind, found.detail, found.lines)[:3 if with_lines else 2] for found in finding_records(result)]


def record_finding(found, project, session, agent, times):
    """The problem line of one `Finding` for the store of records (module doc, "Problem records")."""
    kind = found.kind.replace(" ", "_")
    key = f"{agent or session}|{kind}" + (f"|{found.at}" if found.at else "")
    record_events.problem(kind, key, RECORD_SOURCE, ts=times.get(found.at), project=project, session=session,
                          agent=agent.removeprefix("agent-") or None, place_kind="tool" if found.place else None,
                          place=found.place, detail=found.note)


def record_corrections(found, project, session, times):
    """One problem line per re-ask, with the key the spend plugin's scan gives to the same message."""
    for number, _ in found:
        record_events.problem("reask", f"reask|{session}|{number}", RECORD_SOURCE, ts=times.get(number),
                              project=project, session=session)


def record_talk(hits, ref, project, session, times):
    """One problem line per reply that breaks one talk check (`ref`: where the rule stands)."""
    for hit in hits:
        record_events.problem("talk_check", f"{session}|talk_check|{hit['line']}|{hit['check']}", RECORD_SOURCE,
                              ts=times.get(hit["line"]), project=project, session=session, place_kind="rule",
                              place=f"{ref.set}: {ref.rel or ref.path} ({ref.section})", detail=hit["check"])


def record_script_candidate(command, sessions, projects):
    """The problem line of one Bash command run in several sessions; the command itself is only hashed into the key."""
    record_events.problem("script_candidate", f"script_candidate|{text_hash(command)}", RECORD_SOURCE,
                          project=next(iter(projects)) if len(projects) == 1 else None, place_kind="tool", place="Bash",
                          detail=f"{sessions} sessions, {len(projects)} project(s)")


def record_signals(project, mark, lines):
    """The problem lines of one new record of `rules-kit signals`: a weak code spot, or each spend sign of the run."""
    if mark.startswith("weak:"):
        counted = re.search(r": (x\d+ bug-fix commits in [\d.]+ days)", lines[0])
        record_events.problem("weak_code", f"{project}|{mark}", RECORD_SOURCE, project=project, place_kind="file",
                              place=mark[len("weak:"):].rpartition("@")[0], detail=counted.group(1) if counted else None)
        return
    for line in lines:
        detail = line.split(" | ", 3)[-1]
        named = re.match(r"(?:biggest consumer: )?(helper|skill) (.+?)(?: costs more per run:|, [\d.]+% of)", detail)
        what = re.split(r" costs more|:", detail, maxsplit=1)[0]
        record_events.problem("spend_sign", f"{project}|{mark}|{what}", RECORD_SOURCE, project=project,
                              place_kind=named.group(1) if named else None,
                              place=named.group(2).partition(" · ")[0] if named else None, detail=detail)


def record_packet(data, project, session, agent, number, stamp, signs):
    """The problem line of one packet: its signs, and as its place the candidate sets."""
    record_events.problem("packet", f"{agent or session}|packet|{number}", RECORD_SOURCE, ts=stamp, project=project,
                          session=session, agent=agent.removeprefix("agent-") or None, place_kind="rule",
                          place=", ".join(data["candidates"]) or None, detail=", ".join(signs))


def text_hash(text):
    return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()[:12]


def spend_set():
    """The set that gets the experiment lines and a copy of every critical token line: the name of the plugin that
    fills the paid-api slot (its rule set has its name), or None when there is none."""
    return slot_plugin.name("paid-api")


def spend_plugin_findings(transcript=None):
    """`(findings, table lines)` from the spend plugin's command `findings` (a process, never an import): the token
    findings no scan has taken yet, each `{"session", "title", "cwd", "line"}`, and the `## Spend` table of a full scan.
    Both empty when no spend plugin is installed or its command fails (the retro then has no token findings)."""
    args = ["findings"] + (["--transcript", transcript] if transcript else [])
    done = slot_plugin.run("paid-api", args, SPEND_TIMEOUT_TRANSCRIPT_S if transcript else SPEND_TIMEOUT_FULL_S)
    if not done or done.returncode != 0:
        return [], []
    try:
        data = json.loads(done.stdout)
    except ValueError:
        return [], []
    found = data.get("findings") if isinstance(data, dict) else None
    table = data.get("table") if isinstance(data, dict) else None
    return ([entry for entry in found if isinstance(entry, dict) and isinstance(entry.get("line"), str)]
            if isinstance(found, list) else []), ([line for line in table if isinstance(line, str)]
                                                   if isinstance(table, list) else [])


def finding_kind(line):
    """The kind of a finding line `- <project> | <title> | <kind> | <detail>` ('' when it has none)."""
    fields = line.split(" | ")
    return fields[2].strip() if len(fields) > 2 else ""


def is_critical(line):
    """Whether a finding line is critical (module doc, "Due"): an experiment alarm, a refusal to move to a
    fresh context, or a token line the spend plugin marked `critical`."""
    return any(f" | {kind} | " in line for kind in CRITICAL_KINDS) or bool(CRITICAL_TOKEN.search(line))


def critical_lines(routed):
    """`{set name: its first critical line}` of the lines just routed (`set name -> lines`)."""
    found = {}
    for name, lines in routed.items():
        line = next((line for line in lines if is_critical(line)), None)
        if line:
            found[name] = line
    return found


def critical_label(line):
    """A critical line in a few words for the `critical` detail: its kind and its session title (else the line)."""
    fields = [field.strip() for field in (line[2:] if line.startswith("- ") else line).split(" | ")]
    text = f"{fields[2]}: {fields[1]}" if len(fields) > 2 else line
    return " ".join(text.split())[:CRITICAL_LABEL_CHARS]


def critical_waiting(names):
    """`[(mark, line)]` of the critical lines in the `new/` of the sets `names`, mark `<set>/<file>#<line number>`
    (each file is written once, so a mark stays): a line `is_critical` says so of, or any line of an `add --critical`
    file (CRITICAL_FILE_END)."""
    found = []
    for name in names:
        for path in sorted((set_dir(name) / "new").glob("*.md")):
            for number, line in enumerate(read_lines(path), 1):
                if path.name.endswith(CRITICAL_FILE_END) or is_critical(line):
                    found.append((f"{name}/{path.name}#{number}", line))
    return found


def retro_projects():
    """`(Project, its state folder)` of every known retro project (its state folder records a `root` that still is
    a retro project)."""
    for state_file in sorted(retro_dir(create=False).glob("*/state.json")):
        folder = state_file.parent
        root = load_project(folder).get("root")
        if isinstance(root, str) and root and is_retro_project(root):
            yield Project(Path(root), Path(root).name, folder.name), folder


def scan(days=1, force=False, out=None, transcript=None):
    """The full scan, or with `transcript` only that transcript and its subagents (see the module doc)."""
    out = out or sys.stdout
    folder = retro_dir()
    with scan_lock(folder, LOCK_WAIT_TRANSCRIPT_S if transcript else LOCK_WAIT_FULL_S) as held:
        if not held:
            if not transcript:
                print("scan busy: another scan holds scan.lock", file=out)
            return 0
        return scan_locked(folder, days, force, out, transcript)


def scan_locked(folder, days, force, out, transcript):
    state = load_state(folder)
    day = today()
    if not transcript and state["last_scan"] == day and not force:
        print("already scanned today", file=out)
        return 0
    root = projects_dir()
    started = now_utc()
    since = parse_time(state.get("scan_started", ""))
    first = not state["last_scan"] and not transcript
    cutoff = time.time() - days * 86400
    known = state.setdefault("titles", {})  # a title is written once, often in an earlier scan's lines
    windows = {}  # (project, session, subagent type, run) -> counters; a subagent run (its file) counts alone, never summed
    homes = {}  # (project, session) -> the retro project of the transcripts read
    names = {}  # the same key -> the project name of the problem records (any project, not only a retro one)
    mapper = Mapper()
    if transcript:
        main_file = Path(transcript)
        root = main_file.parent.parent  # the project folder is its parent: the same labels as in the full scan
        paths = [main_file] + sorted((main_file.with_suffix("") / "subagents").rglob("*.jsonl"))
    else:
        paths = sorted(root.rglob("*.jsonl")) if root.is_dir() else []
    index = {os.path.normcase(known_key): known_key for known_key in state["offsets"]}  # a hook's path may differ in case
    line_counts = state.setdefault("lines", {})  # path -> the lines before its offset
    hooks = parts.HookIndex()
    for path in paths:
        key = index.get(os.path.normcase(str(path)), str(path))
        try:
            size = path.stat().st_size
            mtime = path.stat().st_mtime
        except OSError:
            continue
        offset = state["offsets"].get(key, 0)
        if key not in state["offsets"] and first and mtime < cutoff:
            state["offsets"][key] = size
            continue
        if offset > size:  # the file was rewritten; read it again
            offset = 0
        if offset == size:
            continue
        if not transcript and time.time() - mtime < RUNNING_S:  # a running «Retro:»/«Docs:» session waits (offset kept)
            label_project, label_session, _ = session_label(path, root)
            if background_set(known.get(f"{label_project}/{label_session}")):
                continue
        owner = mapper.project_of_transcript(path)  # None: not a retro project; its findings stay in the log only
        base = line_counts.get(key) if offset else 0
        if not isinstance(base, int):
            base = lines_before(path, offset)
        lines, state["offsets"][key] = read_new_lines(path, offset)
        if not lines:
            continue
        line_counts[key] = base + len(lines)
        project, session, sub = session_label(path, root)
        homes[(project, session)] = owner
        names[(project, session)] = mapper.name_of_transcript(path)
        result = analyse(lines, since, first_line=base + 1, at_start=offset == 0, hooks=hooks)
        if sub and result["parts"]:  # a subagent's file is a part of that agent
            agent = sub[len("subagent"):].strip() or "subagent"
            result["parts"][0].kind, result["parts"][0].name = "agent", agent
            result["parts"][0].plugin = parts.plugin_of(agent)
        if result["title"] and not sub:
            known[f"{project}/{session}"] = result["title"]
        window = (project, session, sub, path.stem if sub else "")  # the same file in a later scan is the same run
        merged = windows.get(window)
        windows[window] = merge(merged, result) if merged else result
    titles = {(project, session): known[f"{project}/{session}"] for project, session, _, _ in windows
              if known.get(f"{project}/{session}")}
    out_lines = []
    routed = defaultdict(list)  # set name -> its finding lines
    commands = defaultdict(set)
    registry = prepare(mapper, out)

    def own_set(project):
        """The set of a session's own project: a finding that names no other set is the project's own."""
        return project_set_name(registry, project)

    def background(project, session):
        """The set a «Retro:» or «Docs:» session's findings go to (`background_set`), None for another session."""
        return background_set(titles.get((project, session), ""))

    def route(project, session, line):
        """A finding line to the scan log, and to the project of its session when that is a retro project."""
        out_lines.append(line)
        if homes[(project, session)]:
            routed[own_set(homes[(project, session)])].append(line)

    devkit = project_sets(registry, mapper).get(DEVKIT_NAME)  # None: ClaudeDevKit is not a known project, the log only
    if devkit and FACTS_SET in registry.sets:
        devkit = FACTS_SET  # the facts file is the dev-kit set's: its keeper takes the `claude app` lines

    def route_app(line):
        """A `claude app` line to the scan log and to the set of the Claude app facts, whatever project its
        transcript belongs to."""
        out_lines.append(line)
        if devkit:
            routed[devkit].append(line)

    shared = shared_sets(registry)
    refs = None

    def route_to(project, session, line, target):
        """A finding laid to a set: a plugin or the global set from any project, a project's own set as `route` does."""
        if target in shared:
            out_lines.append(line)
            routed[target].append(line)
        else:
            route(project, session, line)

    for (project, session, sub, run), result in windows.items():
        name = names[(project, session)]
        label = f"{titles[(project, session)]} ({session[:8]})" if (project, session) in titles else session
        if sub:
            label += " / " + sub
        target = background(project, session)
        if target:  # only to its set (reviewed by ClaudeDevKit), never the project's own or the global set
            if target in registry.sets:
                for finding in finding_records(result):
                    line = f"- {project} | {label} | {finding[0]} | {finding[1]}"
                    out_lines.append(line)
                    routed[target].append(line)
            continue
        home = homes[(project, session)]
        own = own_set(home) if home else None
        for finding in finding_records(result):
            record_finding(finding, name, session, run, result["times"])
            kind, detail, anchors = finding[:3]
            line = f"- {project} | {label} | {kind} | {detail}"
            part = busiest(result["parts"], anchors) if kind in PART_FINDINGS else None
            if kind == CLAUDE_APP_KIND:
                route_app(line)
            elif part is None:
                route(project, session, line)
            else:
                unknown_hook = kind == "hook refusal" and part.kind == "hook" and not part.plugin
                target = own if unknown_hook else parts.target(part, registry, own)
                line += f" | part: {part.label()} | sets: {', '.join(parts.candidates(part, registry, own))}"
                route_to(project, session, line, target)
        found = [] if sub else corrections(
            result, titles.get((project, session), "").strip().startswith(talk.STARTED_BY_SESSION))
        if found:
            route(project, session, f"- {project} | {label} | {REASK_SIGN} | {correction_detail(found)}")
            record_corrections(found, name, session, result["times"])
        title = titles.get((project, session), "").strip()
        hits = [hit for hit in result["talk"] if not (hit["first_prompt"] and title.startswith(talk.STARTED_BY_SESSION))
                and (hit["check"] not in talk.DISCUSS_ONLY or title.startswith(talk.DISCUSS_PREFIXES))]
        if hits and not sub:
            refs = refs or talk.rule_refs(registry)
            for check in talk.CHECKS:
                found = [hit for hit in hits if hit["check"] == check]
                if found:
                    ref = refs[check]
                    line = (f"- {project} | {label} | talk {check} | {ref.set}: {talk.ref_text(ref)}: x{len(found)}; "
                            f"L{found[0]['line']}: {short(found[0]['excerpt'])}")
                    route_to(project, session, line, ref.set)
                    record_talk(found, ref, name, session, result["times"])
        for command in result["bash"]:
            commands[command].add((project, session))
    if not transcript:  # the same command in several sessions needs the sessions of all transcripts
        plugin = plugin_project(mapper)
        for command, sessions in sorted(commands.items()):
            if len(sessions) >= SCRIPT_SESSIONS:
                line = (f"- {len({p for p, _ in sessions})} project(s) | {len(sessions)} sessions | "
                        f"script candidate | {short(command)}")
                out_lines.append(line)
                record_script_candidate(command, len(sessions), {names[pair] for pair in sessions})
                owners = {own_set(homes[pair]) for pair in sessions if homes[pair]}
                if len(owners) == 1 and all(homes[pair] for pair in sessions):
                    routed[next(iter(owners))].append(line)
                elif plugin and owners:  # spread over several projects, one of them a retro project
                    routed[own_set(plugin)].append(line)
    checked = {home.folder: home for home in homes.values() if home}  # the Managers of these projects (module doc)
    if not transcript:
        for path in known_root_paths():
            home = mapper.project_of_cwd(str(path))
            if home:
                checked.setdefault(home.folder, home)
    for home in checked.values():
        found = no_result_records(home)
        if found and record_no_result(home, found):
            for mark, line in found:
                out_lines.append(line)
                routed[own_set(home)].append(line)
                what, _, ended = mark.partition(":")
                record_events.problem("no_result", f"no_result|{mark}", RECORD_SOURCE, project=home.name, session=ended,
                                      detail=what)
    spend_lines, table = spend_plugin_findings(transcript)
    spend_target = spend_set()
    for entry in spend_lines:  # the token findings (long session, opus coder, token spend and waste), see the spend plugin
        target = background_set(entry.get("title"))
        if target:
            if target in registry.sets:
                out_lines.append(entry["line"])
                routed[target].append(entry["line"])
            continue
        out_lines.append(entry["line"])
        if finding_kind(entry["line"]) in SPEND_SET_KINDS and spend_target in registry.sets:
            routed[spend_target].append(entry["line"])  # the experiments belong to the plugins, not to the session's project
            continue
        owner = mapper.project_of_cwd(entry.get("cwd"))
        if owner:
            routed[own_set(owner)].append(entry["line"])
        if CRITICAL_TOKEN.search(entry["line"]) and spend_target in registry.sets and not (
                owner and own_set(owner) == spend_target):
            routed[spend_target].append(entry["line"])  # a critical token problem is also the spend plugin's to look at
    if not transcript:
        newest = max(filter(None, (result["version"] for result in windows.values())), default=None)
        if newest:
            old = state.get("claude_version")
            if version_of(old) is None or newest > version_of(old):
                state["claude_version"] = ".".join(map(str, newest))
                if version_of(old):  # the first run stores the version silently
                    route_app(f"- ClaudeDevKit | - | {CLAUDE_APP_KIND} | updated {old} -> {state['claude_version']}")
        last = state.get("facts_recheck")  # the day the last weekly re-check line was routed
        if devkit and (not last or (datetime.date.fromisoformat(day) - datetime.date.fromisoformat(last)).days >= 7):
            state["facts_recheck"] = day
            route_app(f"- ClaudeDevKit | - | {CLAUDE_APP_KIND} | weekly re-check due")
        sort_notes(state, folder, registry, mapper, plugin, routed)
    for owner in {owner.folder: owner for owner in mapper.projects.values() if owner}.values():
        remember_root(owner)  # also without findings: the notes are sorted by the repository name of these roots
    clock = datetime.datetime.now().strftime("%H%M%S")
    if transcript:
        write_new_all(routed, lambda: f"{day}-{Path(transcript).stem[:8]}-{clock}.md")
    else:
        write_new_all(routed, lambda: f"scan-{day}-{clock}.md")
    if out_lines or table:
        report = folder / f"scan-{day}.md"
        header = "" if report.exists() else f"# Scan {day}\n\n"
        with open(report, "a", encoding="utf-8") as handle:
            handle.write(header + "".join(line + "\n" for line in out_lines))
            if table:
                handle.write(f"\n## Spend {started.astimezone().strftime('%H:%M')}\n\n" + "\n".join(table) + "\n\n")
    if not transcript:
        state["scan_started"] = started.isoformat()
        state["last_scan"] = day
    save_state(folder, state)
    print(f"scanned {len(windows)} transcript(s), {len(out_lines)} finding(s)", file=out)
    for name in critical_lines(routed):
        print(f"critical line in {name}: `rules-kit due` tells its reviewer's Lead", file=out)
    return 0


def lines_before(path, offset):
    """The number of lines before a byte offset of a file (a state from before the line counts was kept)."""
    count = 0
    try:
        with open(path, "rb") as handle:
            left = offset
            while left > 0:
                chunk = handle.read(min(left, 1 << 20))
                if not chunk:
                    break
                count += chunk.count(b"\n")
                left -= len(chunk)
    except OSError:
        pass
    return count


def busiest(found, lines):
    """The part at work on most of the lines (the first such on a tie), or None."""
    counts = Counter()
    order = []
    for number in lines:
        part = parts.innermost(found, number)
        if part is not None:
            counts[id(part)] += 1
            if part not in order:
                order.append(part)
    return max(order, key=lambda part: counts[id(part)]) if order else None


def shared_sets(registry):
    """The names of the sets that are no project's own: the plugin sets and the owner's global set."""
    plugins_root = subscriptions.fold(subscriptions.canon(subscriptions.plugins_dir()))
    global_root = subscriptions.fold(subscriptions.canon(subscriptions.global_dir()))
    return {found.name for found in registry.sets.values()
            if subscriptions.fold(subscriptions.canon(found.root)) == global_root
            or subscriptions.fold(subscriptions.canon(found.root.parent)) == plugins_root}


def write_new_all(routed, make_name):
    """One new file per set in `routed` (set name -> lines)."""
    for set_name, lines in routed.items():
        write_new(set_name, make_name(), lines)


def notes_offset(state, path):
    """The byte offset in `notes.md` where the unread lines begin: kept in the state; with none (an older state), after
    the lines an earlier version had marked reviewed (`reviewed.notes_lines`)."""
    if "notes_offset" in state:
        return state["notes_offset"]
    reviewed = state.get("reviewed")
    skip = reviewed.get("notes_lines", 0) if isinstance(reviewed, dict) else 0
    if not skip:
        return 0
    try:
        data = path.read_bytes()
    except OSError:
        return 0
    offset = 0
    for line in data.splitlines(keepends=True):
        if skip <= 0:
            break
        offset += len(line)
        skip -= line.decode("utf-8-sig", errors="replace").startswith("- ")  # an earlier version counted these
    return offset


def old_note_lines(state, new_path):
    """The unread complete lines of the OLD notes file (`notes.md` in dev-kit's old retro folder): the owner's global
    docs may still tell agents to write there. The offset is kept in the state (`old_notes_offset`). A line the
    one-time copy already put into the new file is skipped."""
    old = rules_dir.old_dir()
    if old is None:
        return []
    path = old / "notes.md"
    try:
        size = path.stat().st_size
    except OSError:
        return []
    offset = state.get("old_notes_offset", 0)
    if offset > size:
        offset = 0
    lines, state["old_notes_offset"] = read_new_lines(path, offset)
    if not lines:
        return []
    try:
        copied = {line.strip() for line in new_path.read_bytes().splitlines()}
    except OSError:
        copied = set()
    return [line for line in lines if line.strip() not in copied]


def sort_notes(state, folder, registry, mapper, plugin, routed):
    """Put the new lines of `notes.md` of the retro folder, then those of the old notes file (`old_note_lines`), into
    the own set of the project named in each line (a retro project; others dropped)."""
    path = folder / "notes.md"
    offset = notes_offset(state, path)
    lines = []
    try:
        size = path.stat().st_size
    except OSError:
        size = None
    if size is not None:
        if offset > size:
            offset = 0
        lines, state["notes_offset"] = read_new_lines(path, offset)
    lines = lines + old_note_lines(state, path)
    if not lines:
        return
    projects = project_sets(registry, mapper, plugin)
    for raw in lines:
        line = raw.decode("utf-8-sig", errors="replace").strip()
        fields = [field.strip() for field in line.split("|")]
        if line.startswith("- ") and len(fields) >= 5 and fields[1].lower() in projects:
            routed[projects[fields[1].lower()]].append(line)


def read_lines(path):
    """The `- ` lines of a findings file; agents may write it with a BOM or a non-UTF-8 code page."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return []
    return [line for line in text.splitlines() if line.startswith("- ")]


def project_for(directory):
    """The retro project of a folder (default the current one), or None.

    A bare name with no path part (`ClaudeDevKit`) is first looked up among the known retro projects by the repository
    folder name of their recorded main checkout, ignoring case; no such project, it is a folder name as any other."""
    mapper = Mapper()
    name = str(directory or "")
    if name and name not in (".", "..") and not any(char in name for char in "/\\:"):
        known = known_roots().get(name.lower())
        if known:
            return mapper.project_of_cwd(known[1])
    return mapper.project_of_cwd(str(Path(directory or Path.cwd()).resolve()))


def project_folder(project):
    return retro_dir() / project.folder


def no_project(directory, err=None):
    print(f"no retro project at {Path(directory or Path.cwd()).resolve()}: its main checkout needs a "
          f"`{PROFILE_LINE}` line in .claude/dev-kit.md or a .claude/{subscriptions.FILE_NAME}", file=err or sys.stderr)
    return 2


def state_busy():
    print("the project state is locked by another command; run this again", file=sys.stderr)
    return 1


def seen_cost(line):
    """The share of the weekly limit (in percent) that a `- seen:` line names (the spend plugin writes it into the detail of
    its rework, model and waste findings as `X% of the weekly limit`); 0 for none."""
    total = 0.0
    for number in WEEKLY_SHARE.findall(line):
        with contextlib.suppress(ValueError):
            total += float(number)
    return total


def read_item(path):
    """`(status, kind, sightings, cost)` of one item file; cost: the sum of `seen_cost` of its `- seen:` lines."""
    status = kind = "?"
    sightings = 0
    cost = 0.0
    for line in read_lines(path):
        if line.startswith("- status:"):
            status = fixes.status_word(line[len("- status:"):].strip() or "?")
        elif line.startswith("- kind:"):
            kind = line[len("- kind:"):].strip() or "?"
        elif line.startswith("- seen:"):
            sightings += 1
            cost += seen_cost(line)
    return status, kind, sightings, cost


def cost_text(cost):
    """`X.Y%` for a cost, `0%` for none."""
    return f"{cost:.1f}%" if cost else "0%"


def items(directory=None, out=None):
    """Print the project's new findings and items, and record which `new/` files were shown (see the module doc)."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    names = reviewed_sets(prepare(roots=[project.root], out=sys.stderr), project)
    for set_name, key in fixes.expire(retro_dir(), retro_dir() / SETS_FOLDER, names):
        print(f"expired: {set_name}/{key}", file=out)
    recent = fixes.recent_fixes(retro_dir() / SETS_FOLDER, names)
    folder = project_folder(project)
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        lines = {}  # set name -> its new findings
        shown = []
        for name in names:
            new = set_dir(name) / "new"
            files = sorted(new.glob("*.md")) if new.is_dir() else []
            lines[name] = [breakage_note(line, recent) for path in files for line in read_lines(path)]
            shown += [f"{name}/{path.name}" for path in files]
        state = load_project(folder)
        state["shown"] = shown
        save_project(folder, state)
    print(retro_dir(create=False) / SETS_FOLDER, file=out)
    print("sets: " + ", ".join(names), file=out)
    reviewed = parse_time(state.get("last_review", ""))
    print("last review: " + (reviewed.astimezone().strftime("%Y-%m-%d %H:%M") if reviewed else "never"), file=out)
    version = load_state(retro_dir(create=False)).get("claude_version")  # the global state, read only
    if version:
        print(f"claude code: {version}", file=out)
    print("\n## Priority: token problems (read first)", file=out)
    print_by_set(lines, out, lambda line: URGENT_LINE.search(line))
    print("\n## New findings", file=out)
    print_by_set(lines, out, lambda line: not URGENT_LINE.search(line))
    print("\n## Revert requests", file=out)
    print("\n".join(f"{set_name} | {key}" for set_name, key in fixes.requests(retro_dir(), names)) or "(none)", file=out)
    print("\n## Items", file=out)
    counts = []
    for name in names:
        found = []
        folder_items = set_dir(name) / "items"
        for path in sorted(folder_items.glob("*.md")) if folder_items.is_dir() else []:
            status, kind, sightings, cost = read_item(path)
            found.append((kind != fixes.DOCS_KIND, -cost, -sightings, path.stem,
                          f"{path.stem} | {status} | {kind} | sightings {sightings} | cost {cost_text(cost)}"))
        rows = [row for *_, row in sorted(found)]  # docs-run items, then the costliest, the most seen, by key
        print(f"### {name} ({folder_items})", file=out)
        print("\n".join(rows) or "(none)", file=out)
        counts.append(f"landed fixes in the last 7 days ({name}): "
                      f"{fixes.landed(retro_dir(), name)} of {FIXES_PER_WEEK}")
    print("\n" + "\n".join(counts), file=out)
    return 0


def breakage_note(line, recent):
    """The finding line, with `| possible breakage: <key>` when it names a file of a recent fix (`fixes.breakage`)."""
    key = fixes.breakage(line, recent)
    return f"{line} | possible breakage: {key}" if key else line


def print_by_set(lines, out, keep):
    """The lines of each set that `keep` accepts under a `### <set>` heading; `(none)` when no set has one."""
    shown = False
    for name, found in lines.items():
        chosen = [line for line in found if keep(line)]
        if chosen:
            print(f"### {name}\n" + "\n".join(chosen), file=out)
            shown = True
    if not shown:
        print("(none)", file=out)


def done(directory=None, out=None, branch=None):
    """Move the `new/` files the last `items` showed to `seen/`, stamp `last_review` and `retro_branch`, drop old files
    of `seen/`."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry_now = prepare(roots=[project.root], out=sys.stderr)
    names = reviewed_sets(registry_now, project)
    folder = project_folder(project)
    moved = 0
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        for entry in state.pop("shown", None) or []:
            name, _, file_name = str(entry).partition("/")  # `<set>/<file>`; an older entry with no set is dropped
            source = set_dir(name) / "new" / Path(file_name).name
            if name not in names or not file_name or not source.is_file():
                continue
            seen = set_dir(name) / "seen"
            seen.mkdir(parents=True, exist_ok=True)
            target = seen / source.name
            while target.exists():
                target = seen / f"{source.stem}-{secrets.token_hex(3)}{source.suffix}"
            os.replace(source, target)
            os.utime(target)  # the age counts from the review, not from the finding
            moved += 1
        state["last_review"] = now_utc().isoformat()
        pending = state.pop(MESSAGES_PENDING, None)
        pending_at = state.pop(MESSAGES_PENDING_AT, None)
        if isinstance(pending, dict):  # the lines `messages` gave this run's readers are read
            cursor = state.get(MESSAGES_CURSOR) if isinstance(state.get(MESSAGES_CURSOR), dict) else {}
            cursor = {key: value for key, value in {**cursor, **pending}.items() if Path(key).is_file()}
            state[MESSAGES_CURSOR] = cursor
            state[MESSAGES_AT] = pending_at or state["last_review"]
        state[MESSAGE_COUNT] = {key: [entry[0], 0] + entry[2:3] for key, entry in (state.get(MESSAGE_COUNT) or {}).items()
                                if isinstance(entry, list) and len(entry) >= 2}
        if branch:
            state["retro_branch"] = branch
        else:
            state.pop("retro_branch", None)
        save_project(folder, state)
        write_run_file(project, state, names, registry_now)
    limit = time.time() - SEEN_DAYS * 86400
    for name in names:
        seen = set_dir(name) / "seen"
        for old in seen.iterdir() if seen.is_dir() else []:
            with contextlib.suppress(OSError):
                if old.is_file() and old.stat().st_mtime < limit:
                    old.unlink()
    print(f"marked reviewed: {moved} file(s) moved to seen", file=out)
    return 0


def older(state, key, hours):
    """True when the stamp `key` is missing or at least `hours` old."""
    stamp = parse_time(state.get(key, ""))
    return not stamp or now_utc() - stamp >= datetime.timedelta(hours=hours)


def new_record_count(names):
    """The finding lines (`- `) waiting in the `new/` of the sets `names`."""
    return sum(len(read_lines(path)) for name in names for path in (set_dir(name) / "new").glob("*.md"))


def retro_reasons(names, state, registry=None):
    """Why a retro is due, one short English text per reason (empty: not due): the last review is at least
    REVIEW_HOURS old (or none) and, in the sets (`names`) the project reviews, RETRO_ENOUGH or more finding lines wait
    in `new/`, or a revert request waits, or a `reverted` item waits for its second try, or a `fixed` item of the
    retro's own fixes (not `Item.others_edit`: those are checked whenever the retro runs, and reading every project's
    sessions for each of them made `due` slow) has sessions
    started since its fix and the last review that its check has not read yet (`registry`: to place the fix in its
    repository; without it that last case is skipped). The messages details (`<N> new messages`, `3 days since
    review`, module doc "Due") need no REVIEW_HOURS wait."""
    found = []
    messages = message_total(state)
    if messages >= DUE_MESSAGES:
        found.append(f"{messages} new messages")
    elif messages and older(state, "last_review", DUE_DAYS * 24):
        found.append(f"{DUE_DAYS} days since review")
    if not older(state, "last_review", REVIEW_HOURS):
        return found
    count = new_record_count(names)
    if count >= RETRO_ENOUGH:
        found.append(f"{count} new records")
    found += [f"revert request {name}/{key}" for name, key in fixes.requests(retro_dir(), names)]
    since = parse_time(state.get("last_review", ""))
    mapper = Mapper()
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, names):
        status = item.status.lower()
        subscription = registry.sets.get(item.set) if registry else None
        if status == "reverted":
            found.append(f"second try waits {item.set}/{item.key}")
        elif status == "fixed" and not item.others_edit and fixes.has_new_sessions(item, subscription, projects_dir(), since,
                                                          sessions_of_set(subscription, mapper)):
            found.append(f"check waits {item.set}/{item.key}")
    return found


def sessions_of_set(subscription, mapper):
    """The sessions whose transcripts can show a set's problem, as `wanted(transcript path)` for `fixes.check` and
    `fixes.has_new_sessions`; None: every project's sessions. A project's own set (its root is a retro project's main
    checkout) is checked in that project's sessions only; a plugin set and the owner's global set in the sessions of
    every project (the global rules hold in all projects)."""
    if subscription is None:
        return None
    root = subscriptions.fold(subscriptions.canon(subscription.root))
    if root == subscriptions.fold(subscriptions.canon(subscriptions.global_dir())):
        return None
    project = mapper.project_of_cwd(str(subscription.root))
    if project is None or subscriptions.fold(subscriptions.canon(project.root)) != root:
        return None

    def wanted(path):
        found = mapper.project_of_transcript(path)
        return found is not None and subscriptions.fold(subscriptions.canon(found.root)) == root
    return wanted


def message_total(state):
    """The new messages of the project state's MESSAGE_COUNT (the transcripts of skipped sessions left out)."""
    total = 0
    for entry in (state.get(MESSAGE_COUNT) or {}).values():
        if isinstance(entry, list) and len(entry) >= 2 and isinstance(entry[1], int) and not (len(entry) > 2 and entry[2]):
            total += entry[1]
    return total


def count_messages(raw_lines, since):
    """`(count, skipped)` of raw transcript lines: the owner messages and the named sends dated at or after `since` (a
    line with no time counts), and whether a «Retro:» or «Docs:» title stands among them."""
    count, skipped, ids, mail = 0, False, set(), set()
    for raw in raw_lines:
        if b'"custom-title"' not in raw and b'"human"' not in raw and b'SendMessage' not in raw \
                and b'mail send' not in raw and b'mail sent' not in raw:
            continue  # most lines are neither: not parsed
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        if entry.get("type") == "custom-title":
            skipped = skipped or str(entry.get("customTitle") or "").strip().startswith(SKIP_TITLES)
            continue
        stamp = parse_time(entry.get("timestamp") or "")
        if stamp and stamp < since:
            continue
        if parts.prompt_kind(entry) == "owner":
            count += 1
        elif entry.get("type") == "assistant":
            for block in (entry.get("message") or {}).get("content") or []:
                if named_send(block) and block.get("id") not in ids:
                    ids.add(block.get("id"))
                    count += 1
                elif mail_call(block):
                    mail.add(block.get("id"))
        elif entry.get("type") == "user":
            for block in mail_results(entry, mail):
                mail.discard(block.get("tool_use_id"))
                count += 1
    return count, skipped


def update_message_count(project, state, mapper):
    """Add the messages written since the last `due` to the state's MESSAGE_COUNT (only the new bytes of each main
    transcript of the project are read; a transcript with no entry from the last review, else DUE_DAYS days back)."""
    since = parse_time(state.get("last_review") or "") or now_utc() - datetime.timedelta(days=DUE_DAYS)
    counted = state.get(MESSAGE_COUNT) if isinstance(state.get(MESSAGE_COUNT), dict) else {}
    paths = {str(path): path for path in project_transcripts(project, mapper, since.timestamp() - MTIME_MARGIN_S)}
    for key in list(counted):
        if key not in paths:
            if Path(key).is_file():
                paths[key] = Path(key)
            else:
                del counted[key]
    for key, path in paths.items():
        entry = counted.get(key)
        offset, count, skipped = (entry + [False])[:3] if isinstance(entry, list) and len(entry) >= 2 else (0, 0, False)
        try:
            if path.stat().st_size < offset:
                offset = 0  # rewritten: read again
        except OSError:
            continue
        lines, offset = read_new_lines(path, offset)
        found, skip = count_messages(lines, since)
        counted[key] = [offset, count + found, bool(skipped or skip)]
    state[MESSAGE_COUNT] = counted
    return state


def retro_due(names, state, registry=None):
    """Whether a retro is due (`retro_reasons` gives any reason); the run file's `retro_due`."""
    return bool(retro_reasons(names, state, registry))


def write_run_file(project, state, names, registry=None):
    """Write the project's run file from its state (see "Run file" in the module doc); `names`: the sets the project
    reviews. The caller holds the project lock. A write failure is ignored: the next start or review writes it again."""
    data = {"root": state.get("root"), "retro_started": state.get("retro_started"),
            "last_review": state.get("last_review"), "retro_branch": state.get("retro_branch"),
            "retro_due": retro_due(names, state, registry)}
    with contextlib.suppress(OSError):
        write_json(retro_dir() / RUNS_FOLDER / f"{project.folder}.json", data)


def docs_may_run(project):
    """Whether dev-kit's weekly docs session may still run: its `docs.json` (read as a file, never through an import;
    dev-kit's state folder of the project, env DEV_KIT_STATE_DIR else `~/.claude/dev-kit`) has `docs_started` younger
    than START_GUARD_HOURS and newer than `docs_done`. The retro session never starts beside it."""
    try:
        docs = json.loads((state_root() / project.folder / "docs.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    if not isinstance(docs, dict):
        return False
    started, finished = parse_time(docs.get("docs_started", "")), parse_time(docs.get("docs_done", ""))
    return bool(started and not older(docs, "docs_started", START_GUARD_HOURS) and (not finished or started > finished))


def add(text, sender=None, directory=None, out=None, set_name=None, packet=None, critical=False, owner_pointed=False):
    """Add one finding line to the `new/` of a set, as a file of its own. `set_name` names the set; otherwise the
    project (`--project`, see `project_for`) is the alias for the sets it reviews that the text names (a file or a
    skill or agent of that set), else for its own set. `packet`: the part reader's packet the finding came from; a set
    none of whose own signs fired for that part also gets a `sign-gap` line in the same file (`packets.gap_line`).
    `critical`: the line counts as critical whatever it says (a refusal to move to a fresh context is written
    `move refusal | <reason>`): its file name ends CRITICAL_FILE_END, so `rules-kit due` tells the Lead of every
    project that reviews the set."""
    out = out or sys.stdout
    registry = None
    project = None
    data = None
    if packet:
        data = packets.load(packet)
        if data is None:
            print(f"no packet at {packet} (its .json beside it is missing or broken)", file=sys.stderr)
            return 2
    if set_name:
        set_name = subscriptions.set_alias(set_name)
        registry = prepare(out=sys.stderr)
        if set_name not in registry.sets:
            print(f"no rule set named {set_name} (known: {', '.join(registry.sets) or 'none'})", file=sys.stderr)
            return 2
        names = [set_name]
    else:
        project = project_for(directory)
        if not project:
            return no_project(directory)
        registry = prepare(roots=[project.root], out=sys.stderr)
        reviewed = reviewed_sets(registry, project)
        named = [name for name in sets_of_text(str(text), registry, text_roots(project.root)) if name in reviewed]
        if FACT_LINE.match(str(text)) and FACTS_SET in reviewed:  # the scan routes its `claude app` lines the same way
            named = [FACTS_SET]
        names = named or [project_set_name(registry, project)]
    if not sender:
        origin = Mapper().root_of(str(Path.cwd().resolve()))
        sender = origin.name
    stamp = datetime.datetime.now()
    line = f"- {stamp.date().isoformat()} | from {sender} | {' '.join(str(text).split())}"
    if data and data.get(DEEP_KEY):  # a finding from a `pick` packet: `deep-cost` counts it
        line += f" | deep: {data[DEEP_KEY]}"
    if owner_pointed:  # the retro copies the line into the item's `seen:`, which makes the item owner-pointed
        line += f" | {fixes.OWNER_POINTED}"
    for name in names:
        file_name = f"add-{stamp.date().isoformat()}-{stamp.strftime('%H%M%S')}-{secrets.token_hex(3)}"
        if critical:  # its own file, so the sign-gap line is never critical
            print(f"added to {write_new(name, file_name + CRITICAL_FILE_END, [line])}", file=out)
        gap = packets.gap_line(data, name, stamp.date().isoformat()) if data else None
        lines = ([] if critical else [line]) + ([gap] if gap else [])
        if lines:
            print(f"added to {write_new(name, file_name + '.md', lines)}", file=out)
        if gap:
            print(f"sign gap recorded for {name}", file=out)
    record_events.problem("agent_report", f"agent_report|{stamp.date().isoformat()}|{text_hash(' '.join(str(text).split()))}",
                          RECORD_SOURCE, project=project.name if project else None,
                          session=os.environ.get("CLAUDE_CODE_SESSION_ID") or None, place_kind="rule",
                          place=", ".join(names), detail="critical" if critical else None)
    return 0


def parts_command(session=None, since=None, limit=PACKETS_MAX, out=None, directory=None):
    """Split the chosen transcripts into parts, write a packet per part with a sign and list them (module doc,
    "Parts"); `directory`: only the sessions of that project (None: every project's)."""
    out = out or sys.stdout
    only = None
    if directory:
        only = project_for(directory)
        if not only:
            return no_project(directory)
    root = projects_dir()
    if not session and not since:
        since = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    try:
        start = datetime.datetime.combine(datetime.date.fromisoformat(since), datetime.time()).timestamp() if since else None
    except ValueError:
        print(f"--since needs a date YYYY-MM-DD, not {since}", file=sys.stderr)
        return 2
    mains = []
    for path in root.glob("*/*.jsonl") if root.is_dir() else []:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if session and not path.stem.lower().startswith(session.lower()):
            continue
        if start is not None and mtime < start:
            continue
        mains.append((mtime, path))
    mapper = Mapper()
    registry = prepare(mapper, out=sys.stderr)
    takes = background_sets_of(registry, only)
    run_start = run_start_of(only) if takes else None
    folder = retro_dir() / PACKETS_FOLDER
    prune(folder, SEEN_DAYS)
    hooks = parts.HookIndex()
    kinds = Counter()
    written = capped = skipped = 0  # `capped`: the packets that count against the limit (a re-ask packet never does)
    for mtime, main in sorted(mains, reverse=True):
        entries = parts.read_file(main)
        title = parts.title_of(entries).strip()
        target = background_set(title)
        if target:  # read only by the project reviewing its set, once ended and older than this run
            if target not in takes or not background_ended(mtime, entries, run_start):
                continue
            project = mapper.project_of_transcript(main)
            own = target
        else:
            project = mapper.project_of_transcript(main)
            if only and (project is None or subscriptions.fold(subscriptions.canon(project.root))
                         != subscriptions.fold(subscriptions.canon(only.root))):
                continue
            own = project_set_name(registry, project) if project else None
        label = f"{title} ({main.stem[:8]})" if title else main.stem
        files = [(main, entries, "session", title, label)]
        for sub in sorted((main.with_suffix("") / "subagents").glob("*.jsonl")):
            agent = parts.agent_type(sub)
            files.append((sub, None, "agent", agent, f"{label} / subagent {agent}"))
        for path, found_entries, kind, name, part_label in files:
            found_entries = found_entries if found_entries is not None else parts.read_file(path)
            found = parts.split(found_entries, kind, name if kind == "agent" else "", hooks)
            kinds.update(part.kind for part in found)
            skip_first = kind == "session" and title.startswith(talk.STARTED_BY_SESSION)
            for marks in packets.mark(found_entries, found, registry, own, skip_first):
                reasked = REASK_SIGN in marks.general  # the owner's re-asks are never dropped
                if not reasked and capped >= limit:
                    skipped += 1
                    continue
                packet, data = packets.write(folder, path, part_label, found_entries, marks, registry, own)
                written += 1
                capped += not reasked
                signs = [item["sign"] for item in data["general"]] + [
                    f"{set_name}: {sign}" for set_name, names in data["own_signs"].items() for sign in names]
                first = min(marks.lines, default=marks.part.start)
                stamp = next((entry.get("timestamp") for number, entry in found_entries if number >= first
                              and entry.get("timestamp")), None)
                record_packet(data, mapper.name_of_transcript(main), main.stem, path.stem if kind == "agent" else "",
                              marks.part.start, stamp, signs)
                print(f"{packet} | {part_label} | {marks.part.label()} lines {marks.part.start}-{marks.part.end} | "
                      f"signs: {', '.join(signs)} | sets: {', '.join(data['candidates'])}", file=out)
    print("parts: " + (", ".join(f"{kind} {count}" for kind, count in sorted(kinds.items())) or "none")
          + f"; packets: {written}" + (f" ({skipped} more over the limit of {limit})" if skipped else ""), file=out)
    return 0


def prune(folder, days):
    """Delete the files of a folder older than `days` days."""
    limit = time.time() - days * 86400
    for old in folder.iterdir() if folder.is_dir() else []:
        with contextlib.suppress(OSError):
            if old.is_file() and old.stat().st_mtime < limit:
                old.unlink()


def named_send(block):
    """`(to, text)` of a SendMessage call to a named session (its `to` no subagent's hex id and no `uds:` pipe) whose
    message is a text (a protocol object is left out); None for any other block."""
    if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("name") != "SendMessage":
        return None
    tool_input = block.get("input")
    if not isinstance(tool_input, dict):
        return None
    to, text = tool_input.get("to"), tool_input.get("message")
    if not isinstance(to, str) or not isinstance(text, str) or not to.strip():
        return None
    to = to.strip()
    return None if NAMED_HEX.match(to) or to.startswith("uds:") else (to, text)


def mail_call(block):
    """Whether a block is a Bash or PowerShell call of `dev-kit-sessions mail send` (a letter if its result echoes)."""
    if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("name") not in MAIL_SHELLS:
        return False
    command = (block.get("input") or {}).get("command") if isinstance(block.get("input"), dict) else None
    return isinstance(command, str) and MAIL_COMMAND in command


def command_letter(command):
    """`(text, last)` of a shell command holding `mail send`: the letter text its arguments give (`--text <text>`, a
    heredoc fed to `--text -`, or a heredoc written to the `--text-file` file; None when the command does not show it)
    and whether the `mail send` part is the command's last (no other command after it or piped from it)."""
    heredocs = []

    def cut(match):
        heredocs.append((match.group(1) + match.group(4), match.group(5)))
        return match.group(1) + match.group(4)

    flat = HEREDOC.sub(cut, command)
    try:
        lexer = shlex.shlex(flat, posix=True, punctuation_chars=";&|\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:  # an unclosed quote (a PowerShell here-string): the output is all there is
        return None, True
    segments = [[]]
    for token in tokens:
        if token and set(token) <= set(";&|\n"):
            segments.append([])
        else:
            segments[-1].append(token)
    segments = [segment for segment in segments if segment]
    index = next((i for i, segment in enumerate(segments)
                  if any(segment[k:k + 2] == ["mail", "send"] for k in range(len(segment)))), None)
    if index is None:
        return None, True
    segment, last = segments[index], index == len(segments) - 1
    for k, token in enumerate(segment):
        option, _, value = token.partition("=")
        if option not in ("--text", "--text-file"):
            continue
        if not value and k + 1 < len(segment):
            value = segment[k + 1]
        shell = "$(" in value or "`" in value or value.lstrip().startswith("$")
        if option == "--text" and value != "-" and not shell:
            return value.strip(), last
        if option == "--text" and shell and "<<" not in value:
            return None, last  # a variable or command substitution: the text is not in the command
        if option == "--text" or not value:
            target = re.compile(MAIL_COMMAND)
        else:
            target = re.compile(r">\s*['\"]?" + re.escape(value) + r"['\"]?(\s|$)")
        body = next((text for head, text in heredocs if target.search(head)), None)
        return (body.strip() if body is not None else None), last
    return None, last


def mail_letter(block, command=None):
    """`{"to", "text", "wait"}` of a tool result whose text starts with the echo line of a sent letter (`wait` the
    stated minutes or '-'); None for any other block, a failed send (no echo line) included. The text is what the
    call's `command` gives (`command_letter`), else the echoed lines after the echo line when the `mail send` part is
    the command's last (a cut or chained output holds no or other text: then '')."""
    if not isinstance(block, dict) or block.get("type") != "tool_result" or block.get("is_error"):
        return None
    head, _, rest = result_text(block).lstrip().partition("\n")
    if not head.startswith(MAIL_ECHO):
        return None
    fields = dict(part.strip().partition("=")[::2] for part in head.split("|")[1:])
    to = fields.get("to", "").strip()
    if not to:
        return None
    text, last = command_letter(command) if isinstance(command, str) else (None, True)
    if text is None:
        text = rest.strip() if last else ""
    return {"to": to, "text": text, "wait": fields.get("wait", "").strip() or "-"}


def mail_commands(entries):
    """`{tool_use id: command}` of the `mail send` calls of a transcript's entries."""
    found = {}
    for _, entry in entries:
        content = (entry.get("message") or {}).get("content")
        for block in content if entry.get("type") == "assistant" and isinstance(content, list) else []:
            if mail_call(block) and block.get("id"):
                found[block["id"]] = block["input"]["command"]
    return found


def mail_results(entry, calls):
    """The tool result blocks of a user entry that answer one of the `mail send` calls `calls` (tool_use ids) with a
    sent letter's echo line."""
    content = (entry.get("message") or {}).get("content")
    return [block for block in content if isinstance(block, dict) and block.get("tool_use_id") in calls
            and mail_letter(block)] if isinstance(content, list) else []


def one_line(text, limit):
    """A text on one line, cut to `limit` characters."""
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def kind_word(text):
    """The kind word a message starts with (`ПИТАННЯ`, `ВЛАСНИК ВІДПОВІВ`), or `(no kind word)`."""
    found = KIND_WORD.match(str(text or ""))
    return found.group(1) if found else "(no kind word)"


def complete_entries(path):
    """`(entries, line count)` of the complete lines of a transcript (a line still being written waits)."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return [], 0
    end = data.rfind(b"\n")
    if end < 0:
        return [], 0
    lines = data[:end + 1].splitlines()
    return parts.read_entries(lines), len(lines)


def send_failed(block):
    """Whether a SendMessage result failed: marked as an error, or its JSON text has `"success": false`."""
    if block.get("is_error"):
        return True
    try:
        data = json.loads(result_text(block))
    except ValueError:
        return False
    return isinstance(data, dict) and data.get("success") is False


def message_items(entries, title):
    """`(owner, sends)` of one main transcript: each owner message `{"line", "time", "text", "before"}` (`before`: the
    session's last text since his previous message, '' for none) and each named send `{"line", "time", "to", "text",
    "failed", "wait"}` (`wait`: a `mail send` letter's stated wait, None for a SendMessage). The first owner message of an `M:`, `Discuss:` or `Interaction:` session is another session's brief: left out."""
    owner, sends = [], []
    reply = ""
    brief = title.strip().startswith(talk.STARTED_BY_SESSION)
    first = True
    pending = {}  # tool_use id -> its send, for the result
    mail = {}  # tool_use id -> command of the `mail send` calls whose result is not read yet
    for number, entry in entries:
        kind = entry.get("type")
        content = (entry.get("message") or {}).get("content")
        if kind == "assistant" and isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and str(block.get("text") or "").strip():
                    reply = str(block["text"])
                found = named_send(block)
                if found and not (block.get("id") and block.get("id") in pending):  # a block written twice counts once
                    item = {"line": number, "time": entry.get("timestamp"), "to": found[0], "text": found[1],
                            "failed": False, "wait": None}
                    sends.append(item)
                    pending[block.get("id") or f"line{number}"] = item
                elif mail_call(block) and block.get("id"):
                    mail[block["id"]] = block["input"]["command"]
        elif kind == "user":
            for block in mail_results(entry, mail):  # a letter's line is its result's: the echo names the receiver
                letter = mail_letter(block, mail.pop(block.get("tool_use_id"), None))
                sends.append({"line": number, "time": entry.get("timestamp"), "to": letter["to"],
                              "text": letter["text"], "failed": False, "wait": letter["wait"]})
            if parts.prompt_kind(entry) == "owner":
                if not (brief and first):
                    owner.append({"line": number, "time": entry.get("timestamp"), "text": parts.text_of(content),
                                  "before": reply})
                first = False
                reply = ""
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_result" and \
                            block.get("tool_use_id") in pending and send_failed(block):
                        pending[block["tool_use_id"]]["failed"] = True
    return owner, sends


def project_transcripts(project, mapper, floor=None):
    """The main transcripts (no subagent files) of a retro project changed at or after `floor` (a POSIX time)."""
    root = projects_dir()
    found = []
    for path in sorted(root.glob("*/*.jsonl")) if root.is_dir() else []:
        try:
            if floor is not None and path.stat().st_mtime < floor:
                continue
        except OSError:
            continue
        owner = mapper.project_of_transcript(path)
        if owner and owner.folder == project.folder:
            found.append(path)
    return found


def message_since(state):
    """Where `messages` starts in a transcript it has no cursor for: the time of the last reviewed `messages`, else the
    last review, else DUE_DAYS days back."""
    return (parse_time(state.get(MESSAGES_AT) or "") or parse_time(state.get("last_review") or "")
            or now_utc() - datetime.timedelta(days=DUE_DAYS))


def session_ref_label(title, path):
    """`<title> (<id8>)` of a main transcript, `(<id8>)` with no title; `|` made `/` so a reader's line splits."""
    clean = " ".join(str(title or "").split()).replace("|", "/")
    return f"{clean} ({Path(path).stem[:8]})" if clean else f"({Path(path).stem[:8]})"


def note_lines(project, days):
    """The lines of the owner's notes files (`notes.md` of the retro folder, then the old one) of the project dated on
    one of `days` (YYYY-MM-DD), each once."""
    found = []
    for folder in (retro_dir(create=False), rules_dir.old_dir()):
        if folder is None:
            continue
        try:
            text = (Path(folder) / "notes.md").read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for line in text.splitlines():
            fields = [field.strip() for field in line.strip().removeprefix("- ").split("|")]
            if line.startswith("- ") and len(fields) >= 5 and fields[0] in days and \
                    fields[1].lower() == project.name.lower() and line.strip() not in found:
                found.append(line.strip())
    return found


def local_day(stamp):
    found = parse_time(stamp or "")
    return found.astimezone().date().isoformat() if found else None


def chunks(items, size):
    return [items[start:start + size] for start in range(0, len(items), size)] if items else []


def owner_batch(project, number, total, chunk):
    """The text of one owner batch file: `chunk` is `[(session label, item)]` in order (module doc, "Messages")."""
    days = sorted({day for _, item in chunk for day in [local_day(item["time"])] if day})
    span = f"{days[0]} - {days[-1]}" if days else "no dates"
    lines = [f"# Owner messages, batch {number} of {total}: {project.name}, {span}",
             "Each item: its ref, the session's last reply before it (cut), the owner's message; per session in time order.",
             "The last section holds the process-mistake notes of these days: a find already noted there is not returned.",
             ""]
    heading = None
    for label, item in chunk:
        if label != heading:
            lines += [f"## Session {label}", ""]
            heading = label
        lines += [f"### {label} L{item['line']}", f"time: {item['time'] or '?'}",
                  "reply before: " + (one_line(item["before"], REPLY_CHARS) or "(none)"),
                  "owner: " + (one_line(item["text"], MESSAGE_CHARS) or "(empty)"), ""]
    notes = note_lines(project, set(days))
    lines += ["## Notes of these days", ""] + (notes or ["(none)"])
    return "\n".join(lines) + "\n"


def sends_batch(project, number, total, chunk):
    """The text of one sends batch file: `chunk` is `[(session label, item)]`, grouped by sender and receiver."""
    days = sorted({day for _, item in chunk for day in [local_day(item["time"])] if day})
    span = f"{days[0]} - {days[-1]}" if days else "no dates"
    lines = [f"# Messages between sessions, batch {number} of {total}: {project.name}, {span}",
             "Each item: its ref, its time, the message text (a failed send and a letter's stated wait are marked); "
             "grouped by sender and receiver.",
             "Groups and items in time order; counts per kind word and pair: counts.md beside this file.",
             ""]
    heading = None
    for label, item in chunk:
        if (label, item["to"]) != heading:
            lines += [f"## From {label} to {item['to']}", ""]
            heading = (label, item["to"])
        lines += [f"### {label} L{item['line']}", f"time: {item['time'] or '?'}" + (" | FAILED SEND" if item["failed"] else "")
                  + (f" | stated wait: {item['wait']} min" if item.get("wait") not in (None, "-") else ""),
                  "message: " + (one_line(item["text"], MESSAGE_CHARS) or "(empty)"), ""]
    return "\n".join(lines) + "\n"


def counts_text(project, owner_by_session, sends):
    """`counts.md`: owner messages per session, sends per kind word and per sender-receiver pair."""
    kinds = Counter(kind_word(item["text"]) for _, item in sends)
    pairs = Counter((label, item["to"]) for label, item in sends)
    lines = [f"# Message counts: {project.name}", "",
             f"Owner messages: {sum(owner_by_session.values())}; sends to named sessions: {len(sends)} "
             f"({sum(item['failed'] for _, item in sends)} failed).", "", "## Owner messages per session", "",
             "| Session | Messages |", "|---|---|"]
    lines += [f"| {label} | {count} |" for label, count in owner_by_session.most_common()] or ["| (none) | 0 |"]
    lines += ["", "## Sends per kind word", "", "| Kind word | Sends |", "|---|---|"]
    lines += [f"| {kind} | {count} |" for kind, count in kinds.most_common()] or ["| (none) | 0 |"]
    lines += ["", "## Sends per pair", "", "| From | To | Sends |", "|---|---|---|"]
    lines += [f"| {label} | {to} | {count} |" for (label, to), count in pairs.most_common()] or ["| (none) | - | 0 |"]
    return "\n".join(lines) + "\n"


def messages_command(directory=None, batch=None, out=None):
    """`rules-kit messages`: write the batch files of the owner messages and the named sends added since the cursor
    (module doc, "Messages"), print their paths and a count line, keep the new cursor as `messages_pending`."""
    out = out or sys.stdout
    if batch is not None and batch <= 0:
        print("--batch needs a number above 0", file=sys.stderr)
        return 2
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    state = load_project(folder)
    cursor = state.get(MESSAGES_CURSOR) if isinstance(state.get(MESSAGES_CURSOR), dict) else {}
    since = message_since(state)
    started = now_utc()
    pending = {}
    owner_items, send_items = [], []  # (first time of the session or pair, session label, item)
    owner_by_session = Counter()
    for path in project_transcripts(project, Mapper(), since.timestamp() - MTIME_MARGIN_S):
        entries, count = complete_entries(path)
        pending[str(path)] = count
        title = parts.title_of(entries).strip()
        if title.startswith(SKIP_TITLES):
            continue
        start = cursor.get(str(path))

        def fresh(item):
            if isinstance(start, int):
                return item["line"] > start
            stamp = parse_time(item["time"] or "")
            return stamp is None or stamp >= since  # a line with no time is read: nothing is missed

        owner, sends = message_items(entries, title)
        label = session_ref_label(title, path)
        owner = [item for item in owner if fresh(item)]
        sends = [item for item in sends if fresh(item)]
        owner_by_session[label] += len(owner)
        if not owner_by_session[label]:
            del owner_by_session[label]
        owner_items += [(owner[0]["time"] or "", label, item) for item in owner]
        groups = defaultdict(list)
        for item in sends:
            groups[item["to"]].append(item)
        for items_of_pair in groups.values():
            send_items += [(items_of_pair[0]["time"] or "", label, item) for item in items_of_pair]
    owner_items.sort(key=lambda row: (row[0], row[1], row[2]["line"]))
    send_items.sort(key=lambda row: (row[0], row[1], row[2]["to"], row[2]["line"]))
    owner_rows = [(label, item) for _, label, item in owner_items]
    send_rows = [(label, item) for _, label, item in send_items]
    base = retro_dir() / MESSAGES_FOLDER
    prune_folders(base, SEEN_DAYS)
    batch_dir = base / f"{project.folder}-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    while batch_dir.exists():
        batch_dir = batch_dir.with_name(batch_dir.name + "-" + secrets.token_hex(2))
    batch_dir.mkdir(parents=True)
    written = []
    owner_chunks = chunks(owner_rows, batch or OWNER_BATCH)
    for number, chunk in enumerate(owner_chunks, 1):
        path = batch_dir / f"owner-{number}.md"
        path.write_text(owner_batch(project, number, len(owner_chunks), chunk), encoding="utf-8")
        written.append(path)
    send_chunks = chunks(send_rows, batch or SENDS_BATCH)
    for number, chunk in enumerate(send_chunks, 1):
        path = batch_dir / f"sends-{number}.md"
        path.write_text(sends_batch(project, number, len(send_chunks), chunk), encoding="utf-8")
        written.append(path)
    counts = batch_dir / "counts.md"
    counts.write_text(counts_text(project, owner_by_session, send_rows), encoding="utf-8")
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        state[MESSAGES_PENDING] = pending
        state[MESSAGES_PENDING_AT] = started.isoformat()
        save_project(folder, state)
    for path in written:
        print(path, file=out)
    print(f"counts: {counts}", file=out)
    print(f"messages: {len(owner_rows)} owner in {len(owner_by_session)} session(s), {len(send_rows)} sends "
          f"({sum(item['failed'] for _, item in send_rows)} failed); batches: {len(owner_chunks)} owner, "
          f"{len(send_chunks)} sends", file=out)
    return 0


def prune_folders(folder, days):
    """Delete the subfolders of a folder last changed more than `days` days ago."""
    limit = time.time() - days * 86400
    for old in folder.iterdir() if folder.is_dir() else []:
        with contextlib.suppress(OSError):
            if old.is_dir() and old.stat().st_mtime < limit:
                shutil.rmtree(old, ignore_errors=True)


def parse_finds(text):
    """`([(ref, find kind, why)], malformed count, noted count)` of a reader's answer lines `<ref> | <find kind> |
    <why>[ | noted]`; `none`, `<ref> | ok` and blank lines are skipped, a find ending in `| noted` (a notes line of the
    batch already holds it) is counted, not returned; a line with no ref, an unknown kind or no why counts as
    malformed."""
    found, malformed, noted = [], 0, 0
    kinds = OWNER_FINDS + OWNER_LEVELS + SEND_FINDS
    for raw in text.splitlines():
        line = raw.strip().removeprefix("- ").strip()
        if not line or line.strip("`*. ").lower() == "none":
            continue
        fields = [field.strip().strip("`").strip() for field in line.split(" | ", 2)]
        if len(fields) >= 2 and fields[1].lower() in ("ok", "none") and MESSAGE_REF.search(fields[0]):
            continue
        if len(fields) == 3 and fields[2].lower().endswith("| noted") and fields[1].lower() in kinds:
            noted += 1
            continue
        if len(fields) < 3 or not fields[2] or fields[1].lower() not in kinds \
                or not MESSAGE_REF.search(fields[0]):
            malformed += 1
            continue
        found.append((fields[0], fields[1].lower(), fields[2]))
    return found, malformed, noted


def find_transcript(id8, project, mapper):
    """The main transcript whose id starts with `id8`, of the project when several match; None for none."""
    root = projects_dir()
    found = sorted(root.glob(f"*/{id8.lower()}*.jsonl")) if root.is_dir() else []
    own = [path for path in found if getattr(mapper.project_of_transcript(path), "folder", None) == project.folder]
    return (own or found or [None])[0]


def scan_reask_at(entries, title, line):
    """Whether the scan counts the owner message at `line` as a re-ask (`corrections`: the same check and brief)."""
    skip_first = title.strip().startswith(talk.STARTED_BY_SESSION)
    owner = [(number, talk.cleaned(parts.text_of((entry.get("message") or {}).get("content"))))
             for number, entry in entries if parts.prompt_kind(entry) == "owner"]
    before = []
    for number, clean in owner:
        if skip_first and number == owner[0][0]:
            continue
        if number == line:
            return packets.reask(clean, before[-packets.REPEAT_LOOKBACK:]) is not None
        before.append(clean)
    return False


def message_at(entry, commands=None):
    """`(text, to)` of the owner message or the first named send on a transcript line; ('', None) for neither.
    `commands`: the transcript's `mail_commands`, so a `mail send` letter's text comes from its call."""
    if parts.prompt_kind(entry) == "owner":
        return parts.text_of((entry.get("message") or {}).get("content")), None
    content = (entry.get("message") or {}).get("content")
    for block in content if isinstance(content, list) else []:
        found = named_send(block)
        if found:
            return found[1], found[0]
        letter = mail_letter(block, (commands or {}).get(block.get("tool_use_id")) if isinstance(block, dict) else None)
        # a `mail send` letter's line is its result's (`message_items`)
        if letter:
            return letter["text"], letter["to"]
    return "", None


def message_finds_command(directory=None, answers=None, out=None):
    """`rules-kit message-finds`: each find of the readers' answers becomes a finding line in `new/` of the project's
    own set, a problem record and a part packet (module doc, "Messages"); prints the packet lines."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    try:
        text = Path(answers).read_text(encoding="utf-8-sig", errors="replace")
    except (OSError, TypeError):
        print(f"no answers file at {answers}", file=sys.stderr)
        return 2
    finds, malformed, noted = parse_finds(text)
    registry = prepare(roots=[project.root], out=sys.stderr)
    own = project_set_name(registry, project)
    folder = project_folder(project)
    seen = load_project(folder).get(MESSAGE_FINDS_SEEN)
    seen = dict(seen) if isinstance(seen, dict) else {}
    mapper = Mapper()
    hooks = parts.HookIndex()
    files = {}  # path -> (entries by line, entries, parts, title)
    groups = {}  # (path, part start) -> [Marks, path, label, entries, {sign: [evidence]}]
    lines, keys = [], {}
    counts = Counter()
    day = today()
    for ref, find, why in finds:
        id8, number = MESSAGE_REF.search(ref).groups()
        number = int(number)
        path = find_transcript(id8, project, mapper)
        if path is None:
            counts["unresolved"] += 1
            continue
        if path not in files:
            entries = parts.read_file(path)
            files[path] = (dict(entries), entries, parts.split(entries, "session", "", hooks),
                           parts.title_of(entries).strip(), mail_commands(entries))
        by_line, entries, found, title, commands = files[path]
        message, to = message_at(by_line.get(number) or {}, commands)
        if not message and to is None:
            counts["unresolved"] += 1
            continue
        owner_find = find in OWNER_FINDS or find in OWNER_LEVELS
        key = f"{path.stem}|message|{number}|{find.replace(' ', '_')}"
        if key in seen or key in keys:
            counts["already written"] += 1
            continue
        if owner_find and scan_reask_at(entries, title, number):
            counts["already a scan re-ask"] += 1
            continue
        kind = REASK_SIGN if owner_find else NEEDLESS_KIND
        label = session_ref_label(title, path)
        words = one_line(message, QUOTE_CHARS).replace("|", "/")
        said = f"owner: «{words}»" if to is None else f"to {to.replace('|', '/')}: «{words}»"
        at = parts.innermost(found, number)
        part = parts.body(at) if at is not None else (found[0] if found else None)
        detail = f"L{number}: {find_label(find)}: {one_line(why, DETAIL_CHARS).replace('|', '/')}; {said}"
        lines.append(f"- {path.parent.name} | {label} | {kind} | {detail}"
                     + (f" | part: {part.label()}" if part is not None else ""))
        keys[key] = (kind, mapper.name_of_transcript(path), path.stem, by_line.get(number, {}).get("timestamp"), find)
        counts["written"] += 1
        if part is None:
            continue
        group = groups.get((path, part.start))
        if group is None:
            group = groups[(path, part.start)] = [packets.Marks(part), path, label, entries, defaultdict(list)]
        marks = group[0]
        marks.lines.add(number)
        marks.evidence.append(message)
        group[4][kind].append((f"L{number} {find_label(find)}: {why} («{words}»)", packets.pattern_of(message)))
    if lines:
        stamp = datetime.datetime.now()
        path = write_new(own, f"messages-{stamp.date().isoformat()}-{stamp.strftime('%H%M%S')}.md", lines)
        print(f"added {len(lines)} finding(s) to {path}", file=out)
    for key, (kind, name, session, stamp, find) in keys.items():
        record_events.problem(kind.replace(" ", "_"), key, RECORD_SOURCE, ts=stamp, project=name, session=session,
                              detail=find)
    packet_folder = retro_dir() / PACKETS_FOLDER / MESSAGE_PACKETS
    prune(packet_folder, SEEN_DAYS)
    for marks, path, label, entries, signs in groups.values():
        for sign, evidence in signs.items():
            marks.general[sign] = ("process", evidence[0][1], "; ".join(text for text, _ in evidence))
        packet, data = packets.write(packet_folder, path, label, entries, marks, registry, own)
        first = min(marks.lines)
        stamp = next((entry.get("timestamp") for number, entry in entries if number >= first and entry.get("timestamp")),
                     None)
        record_packet(data, mapper.name_of_transcript(path), path.stem, "", marks.part.start, stamp, list(signs))
        print(f"{packet} | {label} | {marks.part.label()} lines {marks.part.start}-{marks.part.end} | "
              f"signs: {', '.join(signs)} | sets: {', '.join(data['candidates'])}", file=out)
    if keys:
        with project_lock(folder) as held:
            if held:  # else a second run of the same answers may write them again: a repeat, never a loss
                data = load_project(folder)
                limit = (datetime.date.today() - datetime.timedelta(days=SEEN_DAYS)).isoformat()
                kept = {key: when for key, when in (data.get(MESSAGE_FINDS_SEEN) or {}).items()
                        if isinstance(when, str) and when >= limit}
                data[MESSAGE_FINDS_SEEN] = {**kept, **{key: day for key in keys}}
                save_project(folder, data)
    print(f"finds: {counts['written']} written, {counts['already a scan re-ask']} already a scan re-ask, "
          f"{counts['already written']} already written, {counts['unresolved']} unresolved, {noted} already a notes line; packets: {len(groups)}",
          file=out)
    if malformed:
        print(f"{malformed} malformed line(s) skipped (want `<ref> | <find kind> | <why>`)", file=sys.stderr)
    return 0


def find_label(find):
    """A find kind as a finding line shows it: an improvement sign is marked so (IMPROVEMENT_SIGNS)."""
    return f"{find} (improvement sign)" if find in IMPROVEMENT_SIGNS else find


def parse_levels(text):
    """`{ref: (level, why)}` of the owner-batch answer lines `<ref> | <level>[ | <why>][ | noted]` (`none` included; a
    ref given twice keeps its last line); every other line is ignored."""
    found = {}
    for raw in text.splitlines():
        fields = [field.strip().strip("`").strip() for field in raw.strip().removeprefix("- ").strip().split(" | ", 2)]
        if len(fields) >= 2 and fields[1].lower() in LEVEL_POINTS and MESSAGE_REF.search(fields[0]):
            why = fields[2] if len(fields) == 3 else ""
            found[fields[0]] = (fields[1].lower(), why.removesuffix("| noted").strip())
    return found


def talk_kind(title):
    """The session kind of a title (TALK_KINDS, the old prefixes too), or `other`."""
    title = str(title or "").strip()
    return next((kind for prefixes, kind in TALK_KINDS if title.startswith(prefixes)), "other")


def talk_score(levels):
    """The score of one conversation from the levels of its owner messages (plans/retro-talk.md, «Owner's approval»
    4): None under SCORE_MIN_MESSAGES messages, else 10 minus the points per 10 messages, at least 1, one decimal."""
    if len(levels) < SCORE_MIN_MESSAGES:
        return None
    points = sum(LEVEL_POINTS[level] for level in levels)
    return round(max(1.0, SCORE_MAX - points * 10 / len(levels)), 1)


def score_text(score):
    return "not scored" if score is None else f"{score:g}"


def read_history(path):
    rows = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return rows
    for line in text.splitlines():
        with contextlib.suppress(ValueError):
            row = json.loads(line)
            if isinstance(row, dict):
                rows.append(row)
    return rows


def session_notes(title):
    """The lines of the owner's notes files (both) whose session field is this title, each once."""
    found = []
    for folder in (retro_dir(create=False), rules_dir.old_dir()):
        if folder is None:
            continue
        for line in read_lines(Path(folder) / "notes.md"):
            fields = [field.strip() for field in line.strip().removeprefix("- ").split("|")]
            if line.startswith("- ") and len(fields) >= 5 and fields[2] == title and line.strip() not in found:
                found.append(line.strip())
    return found


EARLIER_FIX_STATUSES = ("fixed", "worked", "second-try")  # the items a talk packet lists under "Earlier fixes"


def earlier_fixes(sets):
    """`<item key> | <set> | <files> | <fix date> | <what>` per item of the sets with a status of EARLIER_FIX_STATUSES,
    from its last `fix:` line (fixes.py); `what` is that line's last field."""
    found = []
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, sets):
        lines = [line for line in item.lines if fixes.FIX_ANY.match(line)]
        if item.status.lower() not in EARLIER_FIX_STATUSES or not lines or not item.fixes():
            continue
        date, _, _, files = item.fixes()[-1]
        fields = [field.strip() for field in lines[-1].split("|")]
        what = fields[-1] if len(fields) >= 3 else ""
        found.append(f"{item.key} | {item.set} | {', '.join(files) or '-'} | {date or '-'} | {what or '-'}")
    return found


def talk_packet(folder, path, label, marks, registry, own):
    """Write the whole-conversation packet of a picked session: every owner message with its level and every agent
    text, the notes lines of the session and the rule lines of its candidate sets; returns its path."""
    entries = parts.read_file(path)
    title = parts.title_of(entries).strip()
    found = parts.split(entries, "session", "", parts.HookIndex())
    lines = [f"# Conversation packet: {label}", "", f"- transcript: {path}",
             f"- kind: {talk_kind(title)}; score: {marks['score']:g} of {marks['count']} owner messages this run"]
    sets = parts.candidates(found[0], registry, own) if found else []
    lines += [f"- candidate sets: {', '.join(sets) or 'none'}", "", "## Conversation", ""]
    for number, entry in entries:
        kind = parts.prompt_kind(entry)
        content = (entry.get("message") or {}).get("content")
        if kind == "owner":
            level = marks["levels"].get(number)
            mark = f" [{find_label(level[0])}: {level[1]}]" if level and level[0] != "none" else ""
            lines.append(f"{label} L{number} owner{mark}: {one_line(parts.text_of(content), MESSAGE_CHARS)}")
        elif entry.get("type") == "assistant" and isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text" and str(block.get("text") or "").strip():
                    lines.append(f"L{number} agent: {one_line(block['text'], MESSAGE_CHARS)}")
    lines += ["", "## Notes of this session", ""] + (session_notes(title) or ["(none)"])
    lines += ["", "## Earlier fixes", ""] + (earlier_fixes(sets) or ["none"])
    whys = [why for level, why in marks["levels"].values() if level != "none"]
    rules = packets.rule_lines(registry, sets, packets.chain_kinds(found[0], []), packets.keywords(whys)) \
        if found and whys else []
    lines += ["", "## Rule lines", ""] + ([] if rules else ["(none matched)"])
    for name, rule_path, rel, picked in rules:
        lines.append(f"### {name} | {rel or rule_path}")
        lines += ["..." if item is None else f"{item[0]}: {item[1]}" for item in picked] + [""]
    folder.mkdir(parents=True, exist_ok=True)
    packet = folder / f"{path.stem[:8]}-{datetime.datetime.now():%Y%m%d-%H%M%S}.md"
    packet.write_text("\n".join(lines) + "\n", encoding="utf-8")
    data = {"session": label, "transcript": str(path), "part": found[0].label() if found else "session",
            "lines": [found[0].start, found[0].end] if found else [1, len(entries)], "candidates": sets,
            "own_signs": {}, "general": []}  # what `packets.load` reads, so `add --packet` takes this packet
    packet.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return packet


def talk_scores_command(directory=None, answers=None, out=None):
    """`rules-kit talk-scores`: score each conversation of the owner-batch answers, append the scores to the history,
    write a packet for the lowest score under 10 per kind (module doc, "Talk scores"); prints the lines."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    try:
        text = Path(answers).read_text(encoding="utf-8-sig", errors="replace")
    except (OSError, TypeError):
        print(f"no answers file at {answers}", file=sys.stderr)
        return 2
    sessions = {}  # id8 -> {"label", "levels": {line: (level, why)}}
    for ref, (level, why) in parse_levels(text).items():
        id8, number = MESSAGE_REF.search(ref).groups()
        label = ref[:MESSAGE_REF.search(ref).start()].strip()
        session = sessions.setdefault(id8.lower(), {"label": f"{label} ({id8.lower()})".strip(), "title": label,
                                                      "levels": {}})
        session["levels"][int(number)] = (level, why)
    folder = project_folder(project)
    folder.mkdir(parents=True, exist_ok=True)
    history = folder / TALK_HISTORY
    earlier = read_history(history)
    day, run = today(), now_utc().isoformat()
    rows = []
    for id8, session in sessions.items():
        levels = [level for level, _ in session["levels"].values()]
        score = talk_score(levels)
        counts = Counter(levels)
        rows.append({"session": id8, "title": session["title"], "kind": talk_kind(session["title"]), "date": day,
                     "run": run, "score": score, "messages": len(levels),
                     "levels": {level: counts[level] for level in LEVEL_POINTS}})
        print(f"score | {rows[-1]['kind']} | {session['label']} | {score_text(score)} | messages {len(levels)} | "
              + " ".join(f"{level} {counts[level]}" for level in LEVEL_POINTS), file=out)
    with project_lock(folder):  # appended even when the lock stays taken: a line is never lost
        with history.open("a", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    picks = {}
    for row in rows:
        if row["kind"] != "other" and row["score"] is not None and row["score"] < SCORE_MAX and \
                (row["kind"] not in picks or row["score"] < picks[row["kind"]]["score"]):
            picks[row["kind"]] = row
    registry = prepare(roots=[project.root], out=sys.stderr) if picks else None
    own = project_set_name(registry, project) if registry else None
    packet_folder = retro_dir() / PACKETS_FOLDER / TALK_PACKETS
    prune(packet_folder, SEEN_DAYS)
    mapper = Mapper()
    for kind, row in picks.items():
        session = sessions[row["session"]]
        path = find_transcript(row["session"], project, mapper)
        packet = talk_packet(packet_folder, path, session["label"], {"score": row["score"], "count": row["messages"],
                             "levels": session["levels"]}, registry, own) if path else "(no transcript)"
        print(f"pick | {kind} | {session['label']} | score {row['score']:g} | {packet}", file=out)
    for kind in sorted({row["kind"] for row in rows + earlier if row.get("score") is not None}):
        now = [row["score"] for row in rows if row["kind"] == kind and row["score"] is not None]
        old = [row["score"] for row in earlier if row.get("kind") == kind and isinstance(row.get("score"), (int, float))]
        print(f"average | {kind} | this run {average_text(now)} | earlier {average_text(old)}", file=out)
    print(f"talk-scores: {len(rows)} session(s), {sum(row['score'] is not None for row in rows)} scored, "
          f"{len(picks)} pick(s); history: {history}", file=out)
    return 0


def average_text(scores):
    return f"{sum(scores) / len(scores):.1f} ({len(scores)})" if scores else "- (0)"


# Pick: the whole-session sample of the deep analysis (module doc, "Pick")

PICK_KINDS = ("ask", "write", "misread", "work")  # the analysis kinds, in the order a session is given to one
RULE_EDIT_KIND = "rule-edit"
PICK_PER_KIND = 2
PICK_MIN_OWNER = 3  # a candidate has at least this many owner messages («Retro:»/«Docs:» ones for `work` excepted)
PICK_MIN_REPLIES = 3  # `write` counts a session with at least this many replies to the owner
PICK_CAP = 150000  # the default token cap over all packets of one `pick` run
PICK_EDIT_BEFORE = 10  # the owner messages before a rule edit its packet starts with
CHARS_PER_TOKEN = 4
PICK_PACKETS = "picks"  # in the packets folder
DEEP_KEY = "deep_kind"  # a pick packet's JSON: its kind; `add --packet` ends the finding `| deep: <kind>`
DEEP_EVERY = "deep_every"  # project state: `pick` runs every N retro runs (default 1)
DEEP_RUN = "deep_run"  # project state: `{"review": last_review seen, "index": run count, "picked": index of the last pick}`
DEEP_RUNS = "deep-runs.jsonl"  # in the project's retro folder: one line per `pick` run that wrote packets
DEEP_COST_RUNS = 5  # `deep-cost` reads the last this many pick runs
DEEP_ITEM = "deep-analysis-cost"  # the standing item of RETRO_SET on the deep analysis' frequency
DEEP_ITEM_TITLE = "Глибокий розбір сесій: як часто"
WEEKLY_LIMIT_UNITS = 690e6  # the seed of the spend plugin's weekly limit (docs/findings/token-weights-and-weekly-limit.md);
# a packet token counts as one unit (a fresh Sonnet input token), so a share here is a floor estimate
MISREAD_SIGNS = re.compile(r"^[\s?.!]*\?[\s?.!]*$|не зрозумів|не так|я ж казав|(?:^|\s)що\?|чому ти|^\s*ні,",
                           re.IGNORECASE)  # an owner message puzzled by or correcting the agent (kind `misread`)
LAUNCH_COMMAND = re.compile(r"dev-kit-sessions\s+start|\bclaude\b[^\n|;&]*\s-p\b")  # a session launched from a shell
RULE_CHANGE_COMMAND = re.compile(r"rules-kit\s+change\b")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}


def session_counts(entries, title, owns_rule):
    """The cheap counts of one main transcript for `pick`: `{"owner", "ask", "write", "misread", "work", "edits"}`.
    `owns_rule(path, cwd)`: whether a file is a rule file of a set. `edits`: the line numbers of the rule edits."""
    owner_items, _ = message_items(entries, title)
    owner_lines = {item["line"] for item in owner_items}
    asks = launches = 0
    replies, current, edits = [], None, []
    for number, entry in entries:
        kind = parts.prompt_kind(entry)
        if kind:
            if current:
                replies.append(current)
            current = [] if number in owner_lines else None
            continue
        content = (entry.get("message") or {}).get("content")
        if entry.get("type") != "assistant" or not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and str(block.get("text") or "").strip() and current is not None:
                current.append(str(block["text"]))
            if block.get("type") != "tool_use":
                continue
            name, tool_input = block.get("name"), block.get("input") or {}
            command = str(tool_input.get("command") or "") if isinstance(tool_input, dict) else ""
            if name in WAITING_TOOLS:
                asks += 1
            elif name == parts.AGENT_TOOL or (name in SHELL_TOOLS and LAUNCH_COMMAND.search(command)):
                launches += 1
            if name in SHELL_TOOLS and RULE_CHANGE_COMMAND.search(command):
                edits.append(number)
            elif name in EDIT_TOOLS and isinstance(tool_input, dict) and \
                    owns_rule(tool_input.get("file_path") or tool_input.get("notebook_path"), entry.get("cwd")):
                edits.append(number)
    if current:
        replies.append(current)
    texts = ["\n".join(reply) for reply in replies]
    asks += sum(1 for reply, text in zip(replies, texts)
                if talk.QUESTION_BLOCK.search(text) or reply[-1].rstrip().endswith("?"))
    words = sum(len(text.split()) for text in texts) / len(texts) if len(texts) >= PICK_MIN_REPLIES else 0
    misread = sum(1 for item in owner_items if MISREAD_SIGNS.search(item["text"].strip()))
    return {"owner": len(owner_items), "owner_lines": sorted(owner_lines), "ask": asks, "write": round(words),
            "misread": misread, "work": launches, "edits": edits}


def edit_ranges(owner_lines, edits):
    """`[(start, end)]` of the rule-edit parts: from the PICK_EDIT_BEFORE-th owner message before an edit through it;
    edits with no owner message between them are one part; an edit with no owner message before it is none."""
    found = []
    for line in sorted(edits):
        before = [number for number in owner_lines if number < line]
        if not before:
            continue
        if found and not any(found[-1][1] < number < line for number in owner_lines):
            found[-1] = (found[-1][0], line)
            continue
        found.append((before[-PICK_EDIT_BEFORE:][0], line))
    return found


def pick_body(entries, start, end, rule_edits):
    """The conversation lines of a pick packet between two transcript lines: owner messages, agent texts and the
    calls a reader judges (questions, launches, rule edits)."""
    body, owner_texts = [], []
    for number, entry in entries:
        if number < start or number > end:
            continue
        content = (entry.get("message") or {}).get("content")
        if parts.prompt_kind(entry) == "owner":
            text = parts.text_of(content)
            owner_texts.append(text)
            body.append(f"L{number} owner: {one_line(text, MESSAGE_CHARS)}")
        elif entry.get("type") == "assistant" and isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and str(block.get("text") or "").strip():
                    body.append(f"L{number} agent: {one_line(block['text'], MESSAGE_CHARS)}")
                elif block.get("type") == "tool_use":
                    name, tool_input = block.get("name"), block.get("input") or {}
                    if not isinstance(tool_input, dict):
                        continue
                    command = str(tool_input.get("command") or "")
                    if name in WAITING_TOOLS:
                        body.append(f"L{number} ask: {one_line(json.dumps(tool_input, ensure_ascii=False), REPLY_CHARS)}")
                    elif name == parts.AGENT_TOOL:
                        body.append(f"L{number} launch: {tool_input.get('subagent_type') or parts.DEFAULT_AGENT}: "
                                    f"{one_line(tool_input.get('description') or tool_input.get('prompt') or '', REPLY_CHARS)}")
                    elif name in SHELL_TOOLS and (LAUNCH_COMMAND.search(command) or RULE_CHANGE_COMMAND.search(command)):
                        body.append(f"L{number} shell: {one_line(command, REPLY_CHARS)}")
                    elif number in rule_edits and name in EDIT_TOOLS:
                        body.append(f"L{number} rule edit: {tool_input.get('file_path') or tool_input.get('notebook_path')}")
    return body, owner_texts


def pick_packet(folder, path, entries, label, kind, count, span, registry, own, room, cap, rule_edits):
    """Write one pick packet (.md and the .json `packets.load` reads) when it fits `room` tokens; a packet longer than
    `cap` alone is cut to its last lines that fit. Returns `(path, tokens)` or None when it is not written."""
    start, end = span
    found = parts.split(entries, "session", "", parts.HookIndex())
    sets = parts.candidates(found[0], registry, own) if found else []
    body, owner_texts = pick_body(entries, start, end, rule_edits)
    rules = packets.rule_lines(registry, sets, packets.chain_kinds(found[0], []), packets.keywords(owner_texts)) \
        if found and owner_texts else []
    head = [f"# Pick packet: {label}", "", f"Kind: {kind}", "", f"- transcript: {path} (lines {start}-{end})",
            f"- count: {count}", f"- candidate sets: {', '.join(sets) or 'none'}", "", "## Conversation", ""]
    tail = ["", "## Rule lines", ""] + ([] if rules else ["(none matched)"])
    for name, rule_path, rel, picked in rules:
        tail.append(f"### {name} | {rel or rule_path}")
        tail += ["..." if item is None else f"{item[0]}: {item[1]}" for item in picked] + [""]

    def size(lines):
        return -(-len("\n".join(head + lines + tail) + "\n") // CHARS_PER_TOKEN)

    if size(body) > room:
        if size(body) <= cap:
            return None
        marker = f"(cut: the first {len(body)} lines left out)"  # the longest marker: the kept lines fit with any
        free = room * CHARS_PER_TOKEN - len("\n".join(head + [marker] + tail) + "\n") - 1
        cut = len(body)
        while cut > 0 and free - len(body[cut - 1]) - 1 >= 0:
            free -= len(body[cut - 1]) + 1
            cut -= 1
        if cut >= len(body):
            return None
        body = [f"(cut: the first {cut} lines left out)"] + body[cut:]
    text = "\n".join(head + body + tail) + "\n"
    folder.mkdir(parents=True, exist_ok=True)
    packet = folder / f"{path.stem[:8]}-{kind}-L{start}-{datetime.datetime.now():%Y%m%d-%H%M%S}.md"
    packet.write_text(text, encoding="utf-8")
    data = {"session": label, "transcript": str(path), "part": found[0].label() if found else "session",
            "lines": [start, end], "candidates": sets, "own_signs": {}, "general": [], DEEP_KEY: kind}
    packet.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return packet, size(body)


def deep_turn(state):
    """Count this retro run for the deep analysis (a run: `last_review` changed since the last `pick`) and say whether
    `pick` is due: `(due, every, runs to the next)`. Changes `state` (the caller saves it)."""
    every = state.get(DEEP_EVERY) if isinstance(state.get(DEEP_EVERY), int) and state.get(DEEP_EVERY) > 0 else 1
    run = state.get(DEEP_RUN) if isinstance(state.get(DEEP_RUN), dict) else {}
    if "review" not in run or run.get("review") != state.get("last_review"):
        run = {**run, "review": state.get("last_review"), "index": int(run.get("index") or 0) + 1}
    picked = run.get("picked")
    due = picked is None or picked == run["index"] or run["index"] - picked >= every
    if due:
        run["picked"] = run["index"]
    state[DEEP_RUN] = run
    return due, every, 0 if due else every - (run["index"] - picked)


def pick_command(directory=None, cap=PICK_CAP, out_dir=None, out=None):
    """`rules-kit pick`: the whole-session sample of the deep analysis (module doc, "Pick")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    folder.mkdir(parents=True, exist_ok=True)
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        due, every, left = deep_turn(state)
        save_project(folder, state)
    if not due:
        print(f"pick: not this run (every {every} runs, next in {left})", file=out)
        return 0
    since = message_since(state)
    mapper = Mapper()
    registry = prepare(mapper, roots=[project.root], out=sys.stderr)
    takes = background_sets_of(registry, project)
    run_start = run_start_of(project) if takes else None
    owners = {}

    def owns_rule(name, cwd):
        if not name:
            return False
        path = Path(name) if Path(name).is_absolute() or not cwd else Path(cwd) / name
        if str(path) not in owners:
            owners[str(path)] = file_owner(registry, str(path))[0] is not None
        return owners[str(path)]

    candidates, seen = [], set()
    paths = [(None, path) for path in project_transcripts(project, mapper, since.timestamp() - MTIME_MARGIN_S)]
    if takes:
        paths += fixes.main_transcripts(projects_dir(), since.timestamp() - MTIME_MARGIN_S)
    for mtime, path in paths:
        if str(path) in seen:
            continue
        seen.add(str(path))
        entries, _ = complete_entries(path)
        title = parts.title_of(entries).strip()
        target = background_set(title)
        if target and (target not in takes or not background_ended(mtime or path.stat().st_mtime, entries, run_start)):
            continue
        counts = session_counts(entries, title, owns_rule)
        if not target and counts["owner"] < PICK_MIN_OWNER:
            continue
        begin = fixes.started(entries)
        candidates.append({"path": path, "entries": entries, "label": session_ref_label(title, path), "own": target
                           or project_set_name(registry, project), "background": bool(target), "counts": counts,
                           "start": begin.timestamp() if begin else 0})
    packet_folder = Path(out_dir) if out_dir else retro_dir() / PACKETS_FOLDER / PICK_PACKETS
    if not out_dir:
        prune(packet_folder, SEEN_DAYS)
    total, per_kind, files = 0, Counter(), []

    def emit(row, kind, count, span):
        nonlocal total
        made = pick_packet(packet_folder, row["path"], row["entries"], row["label"], kind, count, span, registry,
                           row["own"], cap - total, cap, set(row["counts"]["edits"]))
        if not made:
            print(f"pick | {kind} | {row['label']} | {count} | (over the cap, not written)", file=out)
            return False
        total += made[1]
        per_kind[kind] += 1
        files.append(str(made[0]))
        print(f"pick | {kind} | {row['label']} | {count} | {made[0]}", file=out)
        return True

    for row in candidates:
        if row["background"]:
            continue
        for span in edit_ranges(row["counts"]["owner_lines"], row["counts"]["edits"]):
            emit(row, RULE_EDIT_KIND, sum(1 for line in row["counts"]["edits"] if span[0] <= line <= span[1]), span)
    taken = set()
    for kind in PICK_KINDS:
        rows = [row for row in candidates if str(row["path"]) not in taken and row["counts"][kind] > 0
                and (not row["background"] or kind == "work")]
        rows.sort(key=lambda row: (-row["counts"][kind], -row["start"]))
        written = 0
        for row in rows:  # a row whose packet the cap kept out is not taken: the next one may still fit
            if written >= PICK_PER_KIND:
                break
            last = max((number for number, _ in row["entries"]), default=1)
            if emit(row, kind, row["counts"][kind], (1, last)):
                taken.add(str(row["path"]))
                written += 1
    print(f"pick total | {total} of {cap}", file=out)
    with (folder / DEEP_RUNS).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"date": today(), "run": now_utc().isoformat(), "packets": dict(per_kind),
                                 "tokens": total, "files": files}, ensure_ascii=False) + "\n")
    return 0


def deep_cost_command(directory=None, every=None, why="", saves=None, out=None):
    """`rules-kit deep-cost`: the cost check of the deep analysis, or with `every` its new frequency and a change line
    on the standing item DEEP_ITEM of RETRO_SET (module doc, "Pick")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    if every is not None:
        if every < 1 or not plain(why):
            print("--every needs a number of 1 or more and --why", file=sys.stderr)
            return 2
        with project_lock(folder) as held:
            if not held:
                return state_busy()
            state = load_project(folder)
            state[DEEP_EVERY] = every
            save_project(folder, state)
        path = retro_dir() / SETS_FOLDER / RETRO_SET / "items" / f"{DEEP_ITEM}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_text(f"# {DEEP_ITEM_TITLE}\n- status: worked\n", encoding="utf-8")
        item = fixes.Item(path, RETRO_SET)
        item.add(fixes.change_line(datetime.date.today(), "retro", f"Глибокий розбір сесій тепер раз на {every} ретро",
                                   why, "", saves, False))
        item.write()
        print(f"deep_every: {every}; change line on {RETRO_SET}/{DEEP_ITEM}", file=out)
        return 0
    runs = read_history(folder / DEEP_RUNS)[-DEEP_COST_RUNS:]
    tokens = 0
    for row in runs:
        tokens += int(row.get("tokens") or 0)
        kinds = ", ".join(f"{kind} {count}" for kind, count in sorted((row.get("packets") or {}).items())) or "none"
        print(f"deep run | {row.get('date')} | tokens {row.get('tokens')} | packets: {kinds}", file=out)
    registry = prepare(roots=[project.root], out=sys.stderr)
    found = landed = rejected = 0
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, reviewed_sets(registry, project)):
        if not any(line.startswith("- seen:") and "| deep: " in line for line in item.lines):
            continue
        found += 1
        landed += item.status.lower() in ("fixed", "worked")
        rejected += item.status.lower() == "rejected"
    share = tokens / WEEKLY_LIMIT_UNITS * 100
    print(f"deep findings | {found} | landed {landed} | rejected {rejected}", file=out)
    print(f"limit | {WEEKLY_LIMIT_UNITS / 1e6:g}M units (spend plugin seed); a packet token counts as one unit", file=out)
    state = load_project(folder)
    current = state.get(DEEP_EVERY) if isinstance(state.get(DEEP_EVERY), int) and state.get(DEEP_EVERY) > 0 else 1
    print(f"deep-cost: ~{share:.2g}% of the weekly limit over {len(runs)} runs, {found} findings, {landed} landed; "
          f"every {current} runs", file=out)
    return 0


# Spend table (module doc, "Spend table")

HOOK_CONTEXT = "hook_additional_context"  # the attachment type of a hook's added context in a transcript
UNKNOWN = "невідомо"


def api_log_paths():
    """The spend plugin's API spend logs, read as files (its `api_client.py` module doc): env DEV_KIT_API_LOG alone, else
    the one in its data folder (the paid-api slot's Data folder, `slot_plugin.data_dir`) and the old one in
    `~/.claude/dev-kit/`."""
    if os.environ.get("DEV_KIT_API_LOG"):
        return [Path(os.environ["DEV_KIT_API_LOG"])]
    found = slot_plugin.data_dir("paid-api")
    old = Path.home() / ".claude" / "dev-kit" / "api-calls.jsonl"
    return [Path(found) / "api-calls.jsonl", old] if found else [old]


def api_usd(project, since):
    """The USD of the project's paid API calls since `since`, or None when no line has a price; each line once."""
    total, priced, seen = 0.0, False, set()
    for path in api_log_paths():
        for row in read_history(path):
            key = json.dumps(row, sort_keys=True)
            stamp = parse_time(str(row.get("ts") or ""))
            if key in seen or str(row.get("project") or "").lower() != project.name.lower() or not stamp or stamp < since:
                continue
            seen.add(key)
            if isinstance(row.get("cost_usd"), (int, float)):
                total += row["cost_usd"]
                priced = True
    return total if priced else None


def first_turn_input(entries):
    """The prompt tokens (input + cache read + cache write) of a transcript's first assistant message, or 0."""
    for _, entry in entries:
        usage = (entry.get("message") or {}).get("usage") if entry.get("type") == "assistant" else None
        if isinstance(usage, dict):
            return sum(int(usage.get(key) or 0) for key in ("input_tokens", "cache_read_input_tokens",
                                                             "cache_creation_input_tokens"))
    return 0


def hook_context_tokens(entries):
    """The tokens of hook-added context carried by the turns after it: per hook context its chars times the assistant
    messages (by id) after it, over CHARS_PER_TOKEN."""
    chars, total, seen = 0, 0, set()
    for _, entry in entries:
        attachment = entry.get("attachment") if entry.get("type") == "attachment" else None
        if isinstance(attachment, dict) and attachment.get("type") == HOOK_CONTEXT:
            content = attachment.get("content")
            chars += sum(len(str(part)) for part in content) if isinstance(content, list) else len(str(content or ""))
        elif entry.get("type") == "assistant":
            message_id = (entry.get("message") or {}).get("id") or id(entry)
            if message_id not in seen:
                seen.add(message_id)
                total += chars
    return total // CHARS_PER_TOKEN


def context_move(entries):
    """Whether a session resumes earlier work from a handoff (a custom compact or a context move): its first prompt is
    a slash command and it has no owner prompt before it (`fixes.real_work` is false)."""
    first = next((parts.prompt_kind(entry) for _, entry in entries if parts.prompt_kind(entry)), None)
    return first == "command" and not fixes.real_work(entries)


def spend_table_command(directory=None, days=None, out=None):
    """`rules-kit spend-table`: the token table of the spend no session reads as talk (module doc, "Spend table")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    state = load_project(project_folder(project))
    since = now_utc() - datetime.timedelta(days=days) if days else (
        parse_time(state.get("last_review") or "") or now_utc() - datetime.timedelta(days=DUE_DAYS))
    hooks = moves = 0
    background, background_known = 0.0, True
    names = {f"{prefix} {project.name}".lower() for prefix in SKIP_TITLES}
    for path in project_transcripts(project, Mapper(), since.timestamp() - MTIME_MARGIN_S):
        entries = parts.read_file(path)
        if parts.title_of(entries).strip().lower() in names:
            _, share, _ = fixes.budget(path.stem)
            if share is None:
                background_known = False
            else:
                background += share
            continue
        hooks += hook_context_tokens(entries)
        if context_move(entries):
            moves += first_turn_input(entries)
    usd = api_usd(project, since)

    def share_of(tokens):
        return tokens / WEEKLY_LIMIT_UNITS * 100

    # (source, tokens text, share or None, USD text, note); a share None with no other figure is «невідомо»
    rows = [(f"пробудження: {UNKNOWN}", UNKNOWN, None, "-", "the spend plugin does not separate `claude -p` runs and watcher "
                                                            "resumes"),
            ("контекст хуків", str(hooks), share_of(hooks), "-", "chars per turn x turns / 4"),
            ("кастомний компакт, переїзди", str(moves), share_of(moves), "-", "first-turn input of resumed sessions"),
            ("сесії Retro: і Docs:", "-", background if background_known else None, "-", "spend plugin session share"),
            ("платні виклики API", "-", None, UNKNOWN if usd is None else f"{usd:.2f}", "USD, not in the limit")]
    rows.sort(key=lambda row: (row[2] is None, -(row[2] or 0)))
    print(f"spend-table | {project.name} | since {since.astimezone().date().isoformat()} | source | tokens | share of "
          f"the weekly limit | USD | note", file=out)
    for source, tokens, share, money, note in rows:
        print(f"{source} | {tokens} | {UNKNOWN if share is None and money == '-' else '-' if share is None else f'~{share:.2g}%'}"
              f" | {money} | {note}", file=out)
    top = next((row for row in rows if row[2] is not None), None)
    print(f"top | {top[0]} | ~{top[2]:.2g}%" if top else f"top | {UNKNOWN}", file=out)
    return 0


def item_or_error(key, set_name):
    """`(Item, registry)`, or `(None, None)` after printing why on stderr (no such item, or in several sets)."""
    registry = prepare(out=sys.stderr)
    item, error = fixes.find_item(retro_dir() / SETS_FOLDER, key, subscriptions.set_alias(set_name))
    if error:
        print(error, file=sys.stderr)
        return None, None
    return item, registry


def own_set_of(registry, mapper):
    """A function: a transcript's project set name, or None (for the replay packets' candidate sets)."""
    def find(path):
        project = mapper.project_of_transcript(path)
        return project_set_name(registry, project) if project else None
    return find


def replay_command(key, set_name=None, files=(), out=None):
    out = out or sys.stdout
    item, registry = item_or_error(key, set_name)
    if not item:
        return 2
    written = fixes.replay(item, registry, projects_dir(), retro_dir(), own_set_of(registry, Mapper()),
                           [str(Path(name).resolve()) for name in files])
    for role, path, label in written:
        print(f"{role} | {path} | {label}", file=out)
    problem = sum(role == "problem" for role, _, _ in written)
    if item.docs_run:
        print("docs run: good parts only", file=out)
    print(f"replay {item.set}/{item.key}: problem parts {problem}, good parts {len(written) - problem}", file=out)
    return 0


def fixed_command(key, commit, set_name=None, what="", sign=False, out=None, change=None):
    """`rules-kit fixed`: record a landed fix (`fixes.fixed`); `change`: the dict of `--change`, `--why`, `--effect`,
    `--saves`, `--visible` (a `change:` line with source `retro` when `--change` is given)."""
    out = out or sys.stdout
    item, registry = item_or_error(key, set_name)
    if not item:
        return 2
    subscription = registry.sets.get(item.set)
    repo = fixes.set_repo(subscription, subscriptions.global_dir())
    files = fixes.changed_files(repo, commit, subscription)
    if files is None:
        print(f"no commit {commit} in {repo}", file=sys.stderr)
        return 1
    refusal = fixes.self_fix_refusal(item, item.set, files, retro_dir() / SETS_FOLDER)
    if refusal:
        print(refusal, file=sys.stderr)
        return 3
    fixes.fixed(item, retro_dir(), item.set, commit, files, what, sign, change=change)
    print(f"fixed {item.set}/{item.key}: {commit[:8]} ({', '.join(files)}); landed in the last 7 days: "
          f"{fixes.landed(retro_dir(), item.set)} of {FIXES_PER_WEEK}", file=out)
    return 0


def self_check_command(key, files, set_name=None, out=None):
    """`rules-kit self-check`: the self-fix rules of `fixed` (`fixes.self_fix_refusal`) before any edit is made;
    `ok` (exit 0) or the refusal (exit 3). Files: relative to the set root or to the repository
    (`plugins/rules-kit/...`), as `fixed` sees them."""
    item, _ = item_or_error(key, set_name)
    if not item:
        return 2
    refusal = fixes.self_fix_refusal(item, item.set, [str(name) for name in files], retro_dir() / SETS_FOLDER)
    print(refusal or "ok", file=out or sys.stdout)
    return 3 if refusal else 0


def check_command(directory=None, out=None):
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    names = reviewed_sets(registry, project)
    shown = 0
    mapper = Mapper()
    for item in fixes.items_of(retro_dir() / SETS_FOLDER, names):
        if item.status.lower() != "fixed":
            continue
        subscription = registry.sets.get(item.set)
        text, sessions = fixes.check(item, subscription, projects_dir(),
                                     wanted=sessions_of_set(subscription, mapper))
        print(f"{item.set} | {item.key} | {text} | sessions after: {len(sessions)}", file=out)
        for line in sessions:
            print(f"  {line}", file=out)
        shown += 1
    if not shown:
        print("no fixed items to check", file=out)
    return 0


def file_owner(registry, name):
    """`(set, path relative to its root)` of a rule file a session edited, or `(None, None)`: the file as given (relative
    to the current folder), else its path in the main checkout (an edit in a worktree), else, for a
    `plugins/<plugin>/...` path, the plugin set of that name (the installed plugins are a copy of the plugin repo)."""
    path = Path(name) if Path(name).is_absolute() else Path.cwd() / name
    candidates = [path]
    code, top = fixes.git(path.parent if path.parent.is_dir() else Path.cwd(), "rev-parse", "--show-toplevel")
    main = folder_naming.main_checkout(path.parent) if path.parent.is_dir() else None
    if code == 0 and main is not None:
        rel = os.path.relpath(path, top)
        if not rel.startswith(".."):
            candidates.append(Path(main) / rel)
    for candidate in candidates:
        owner = registry.owner(candidate)
        if owner:
            return owner.set, owner.set.rel(candidate)
    match = re.search(r"/plugins/([\w.-]+)/(.+)$", subscriptions.canon(path))
    if match:
        plugins = subscriptions.fold(subscriptions.canon(subscriptions.plugins_dir()))
        for found in registry.sets.values():
            if found.root.name == match.group(1) and \
                    subscriptions.fold(subscriptions.canon(found.root.parent)) == plugins and found.rules_for(match.group(2)):
                return found, match.group(2)
    return None, None


def change_command(directory, files, commit, change, key=None, set_name=None, out=None):
    """`rules-kit change`: a session's rule edit becomes a check item per set (module doc, "Edits of other sessions";
    `fixes.edit_item`); with `key`, the retro item whose handed finding the edit builds gets the lines (source
    `handed`). A file no set owns: `no set: <file>`, skipped. `commit` is needed (exit 2 without) unless every file is
    in no git repository: then the item key ends a short hash of the file paths and the fix is date-only."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    commit = (commit or "").strip()
    if not commit:
        absolute = [Path(name) if Path(name).is_absolute() else Path.cwd() / name for name in files]
        if any(fixes.git(path.parent if path.parent.is_dir() else Path.cwd(), "rev-parse", "--git-dir")[0] == 0
               for path in absolute):
            print("--commit names the commit of the edit (the files are in a git repository)", file=sys.stderr)
            return 2
    registry = prepare(roots=[project.root], out=sys.stderr)
    today_date = datetime.date.today()
    by_set = {}
    for name in files:
        found, rel = file_owner(registry, name)
        if found is None:
            print(f"no set: {name}", file=out)
            continue
        by_set.setdefault(found.name, []).append(rel)
    sets_root = retro_dir() / SETS_FOLDER
    if key:
        item, error = fixes.find_item(sets_root, key, subscriptions.set_alias(set_name))
        if error:
            print(error, file=sys.stderr)
            return 2
        named = [rel for rels in by_set.values() for rel in rels] or list(files)
        fixes.edit_item(sets_root, item.set, item.key, item.title, commit or None, named, today_date, "handed", change,
                        item)
        print(f"handed item fixed: {item.set}/{item.key}", file=out)
        return 0
    short = commit[:7] or hashlib.sha1("\n".join(sorted(map(str, files))).encode("utf-8")).hexdigest()[:7]
    item_key = f"edit-{today_date.isoformat()}-{short}"
    for name, rels in by_set.items():
        fixes.edit_item(sets_root, name, item_key, change.get("change"), commit or None, rels, today_date, "session",
                        change)
        print(f"edit item: {name}/{item_key} | {', '.join(rels)}", file=out)
    return 0


def kebab(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def docs_key(file, passage):
    """The default key of a docs-run item (module doc, "Docs finding")."""
    words = kebab(passage).split("-")[:DOCS_KEY_WORDS]
    return "-".join(part for part in ["docs", kebab(Path(file).stem)] + words if part)


def docs_owner(registry, project, name):
    """`(set, rel)` of a file the docs run names: as given when absolute, else from the project's main checkout."""
    path = Path(name)
    return file_owner(registry, str(path if path.is_absolute() else Path(project.root) / path))


def read_docs_item(path):
    """`(title, status, seen text, {body label: text})` of a docs item of the weekly run (module doc, "Docs finding")."""
    title, status, seen, body = "", "", "", {}
    try:
        lines = Path(path).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        lines = []
    for line in lines:
        text = line.strip()
        if text.startswith("# ") and not title:
            title = text[2:].strip()
        elif text.startswith("- status:"):
            status = text[len("- status:"):].strip().split()[0].lower() if text[len("- status:"):].strip() else ""
        elif text.startswith("- seen:") and not seen:
            seen = text.split("|", 1)[1].strip() if "|" in text else ""
        else:
            for label in ("Було", "Це проблема, бо", "Виправлення", "Стане"):
                if text.startswith(label + ":"):
                    body[label] = text[len(label) + 1:].strip()
    return title, status, seen, body


def docs_finding_command(directory, file=None, passage="", change="", key=None, from_item=None, out=None):
    """`rules-kit docs-finding` (module doc, "Docs finding")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    sets_root = retro_dir() / SETS_FOLDER
    origin = Path(project.root).name
    if from_item:
        title, status, seen, body = read_docs_item(from_item)
        if status not in DOCS_OPEN:
            print(f"kept: {from_item} (status {status or 'none'})", file=out)
            return 0
        owned = next(((found, rel) for found, rel in (docs_owner(registry, project, name)
                                                       for name in DOCS_PATH.findall(seen)) if found), None)
        if not owned:
            print(f"kept: {from_item} (no set owns a file of: {seen or 'no seen line'})", file=out)
            return 0
        found, rel = owned
        key = Path(from_item).stem
        change = "; ".join(part for part in (body.get("Виправлення"), body.get("Стане") and
                                             f"стане: {body['Стане']}") if part)
        result = fixes.docs_finding(sets_root, found.name, key, title, rel, body.get("Було") or seen, change, origin)
        print(f"moved: {from_item} -> {found.name}/{key}" + (" (known)" if result == "known" else ""), file=out)
        return 0
    if not (file and passage and change):
        print("--file, --passage and --change are needed (or --from-item)", file=sys.stderr)
        return 2
    found, rel = docs_owner(registry, project, file)
    if found is None:
        print(f"no set: {file}", file=out)
        return 0
    key = kebab(key) if key else docs_key(rel, passage)
    result = fixes.docs_finding(sets_root, found.name, key, f"{rel}: {fixes.docs_passage(passage)}"[:120], rel,
                                passage, change, origin)
    print(f"{'known' if result == 'known' else 'docs item'}: {found.name}/{key}", file=out)
    return 0


# The retro's own commits: its fixes, their `git revert --no-edit` and the restore of a needless edit's files.
SWEEP_SKIP = ("retro-fix", 'Revert "retro-fix', "retro-revert")


def sweep_root(subscription, project):
    """`(git folder, its top)` to read a set's history: the set's root, else `<project>/plugins/<root name>` (the plugin
    repo holds the source of an installed plugin); `(None, None)` when neither is in git."""
    for folder in (subscription.root, Path(project.root) / "plugins" / subscription.root.name):
        if Path(folder).is_dir():
            code, top = fixes.git(folder, "rev-parse", "--show-toplevel")
            if code == 0:
                return Path(folder), Path(top)
    return None, None


def sweep_command(directory=None, out=None):
    """`rules-kit sweep`: a check item for every commit since the last review that touched a file of a set the project
    reviews and that no item names yet (module doc, "Sweep")."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    since = parse_time(load_project(project_folder(project)).get("last_review", "")) or \
        now_utc() - datetime.timedelta(days=REPORT_WEEK_DAYS)
    sets_root = retro_dir() / SETS_FOLDER
    made = 0
    for name in reviewed_sets(registry, project):
        found = registry.sets.get(name)
        if found is None:
            continue
        known = {fix[2][:7] for item in fixes.items_of(sets_root, [name]) for fix in item.fixes() if fix[2]}
        folder, top = sweep_root(found, project)
        if folder is None:
            made += sweep_dates(found, since, sets_root, out)
            continue
        # main when the repo has it (a worktree or a branch checkout would add unmerged commits), else HEAD
        ref = "main" if fixes.git(folder, "rev-parse", "--verify", "--quiet", "main")[0] == 0 else "HEAD"
        code, log = fixes.git(folder, "log", ref, f"--since={since.isoformat()}", "--no-merges",
                              "--format=%x1e%H%x1f%cs%x1f%s", "--name-only", "--", ".")
        for block in (log.split("\x1e") if code == 0 else []):
            head, _, names = block.strip().partition("\n")
            fields = head.split("\x1f")
            if len(fields) != 3:
                continue
            commit, when, subject = fields
            if subject.startswith(SWEEP_SKIP) or commit[:7] in known:
                continue
            rels = []
            for line in names.splitlines():
                rel = os.path.relpath(top / line.strip(), folder).replace("\\", "/") if line.strip() else ".."
                if not rel.startswith("..") and found.rules_for(rel):
                    rels.append(rel)
            key = f"check-{commit[:7]}"
            if not rels or (sets_root / name / "items" / f"{key}.md").is_file():
                continue
            fixes.edit_item(sets_root, name, key, subject, commit, rels, fixes.day(when) or datetime.date.today(),
                            "sweep", {"change": subject, "why": "-"})
            known.add(commit[:7])
            made += 1
            print(f"sweep item: {name}/{key} | {subject}", file=out)
    print(f"sweep: {made} new item(s) since {since.astimezone():%Y-%m-%d %H:%M}", file=out)
    return 0


def sweep_dates(subscription, since, sets_root, out):
    """The sweep of a set whose root is in no git repository: one item per listed file changed after `since` (its
    date, no hash); returns how many it made."""
    made = 0
    seen = set()
    for rule in subscription.files:
        for path in Path(subscription.root).glob(rule.pattern):
            rel = subscription.rel(path)
            if not path.is_file() or rel in seen or not rel:
                continue
            seen.add(rel)
            try:
                mtime = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
            except OSError:
                continue
            if mtime <= since:
                continue
            when = mtime.astimezone().date()
            key = f"check-{when.isoformat()}-{re.sub(r'[^A-Za-z0-9]+', '-', rel).strip('-').lower()}"
            if (Path(sets_root) / subscription.name / "items" / f"{key}.md").is_file():
                continue
            fixes.edit_item(sets_root, subscription.name, key, rel, None, [rel], when, "sweep",
                            {"change": f"Змінено {rel}", "why": "-"})
            made += 1
            print(f"sweep item: {subscription.name}/{key} | {rel}", file=out)
    return made


def revert_command(key, set_name=None, out=None, change=None, dry_run=False):
    """`rules-kit revert`: `fixes.revert` in the set's folder; `change`: as `fixed_command` (used for a `needless`
    item, whose removal is a change of the retro); `dry_run`: print the diff the revert would make, change nothing
    (the retro's approver reads it first)."""
    out = out or sys.stdout
    item, registry = item_or_error(key, set_name)
    if not item:
        return 2
    repo = fixes.set_repo(registry.sets.get(item.set), subscriptions.global_dir())
    recorded = item.fixes()
    refusal = None if dry_run or (recorded and recorded[-1][2] is None) else \
        fixes.revert_refusal(repo, subscriptions.global_dir())
    if refusal:  # (a date-only fix has nothing to revert: `fixes.revert` says so)
        print(refusal, file=sys.stderr)
        return 1
    ok, text = fixes.revert(item, retro_dir(), repo, ask=lambda parked, why: ask_owner(registry, parked, why),
                            change=change, dry_run=dry_run)
    print(text, file=out if ok else sys.stderr)
    return 0 if ok else 1


def ask_owner(registry, item, why):
    """Leave the owner a question about `item` (`fixes.revert` parked it): a record `{"item": "<set>/<key>", "why",
    "date"}` in QUESTIONS of the state of every retro project that reviews its set, once per item; `due` shows it as
    `question` until `due --mark question`. A state that stays locked gets none (said on stderr)."""
    key = f"{item.set}/{item.key}"
    for project, folder in retro_projects():
        if item.set not in reviewed_sets(registry, project):
            continue
        with project_lock(folder) as held:
            if not held:
                print(f"question not recorded for {project.name}: its state is locked", file=sys.stderr)
                continue
            state = load_project(folder)
            asked = [entry for entry in state.get(QUESTIONS) or [] if isinstance(entry, dict)]
            if any(entry.get("item") == key for entry in asked):
                continue
            state[QUESTIONS] = asked + [{"item": key, "why": why, "date": today()}]
            save_project(folder, state)
        write_due_file(project, folder, registry)  # a Lead that starts now reads the question at once


def global_command(action, files, message="", out=None):
    """`rules-kit global check|commit|restore --file F ...`: the owner's global folder is a git repository edited in
    place, so a fix there needs a clean start and touches only its own files. `check`: `clean`, or the files with
    uncommitted changes (exit 1: the fix is not made, the closing ГОТОВО says so); `commit`: `git commit -- <files>`
    prints the hash for `fixed --commit`; `restore`: undo the edit of those files only (a rejected fix)."""
    out = out or sys.stdout
    repo = subscriptions.global_dir()
    names = [str(Path(name).resolve().relative_to(Path(repo).resolve())) if Path(name).is_absolute() else name
             for name in files]
    if action == "check":
        dirty = fixes.uncommitted(repo, names)
        if dirty is None:
            print(f"git cannot read {repo}", file=sys.stderr)
            return 1
        if dirty:
            print("uncommitted changes, do not edit: " + ", ".join(dirty), file=sys.stderr)
            return 1
        print("clean", file=out)
        return 0
    if action == "commit":
        commit, error = fixes.commit_files(repo, names, message or "retro-fix")
        if not commit:
            print(error, file=sys.stderr)
            return 1
        print(commit, file=out)
        return 0
    ok, error = fixes.restore_files(repo, names)
    print("restored: " + ", ".join(names) if ok else error, file=out if ok else sys.stderr)
    return 0 if ok else 1


def mark_command(key, status, set_name=None, note="", out=None):
    item, _ = item_or_error(key, set_name)
    if not item:
        return 2
    fixes.mark(item, retro_dir(), status, note)
    print(f"{item.set}/{item.key}: status {status}", file=out or sys.stdout)
    return 0


def request_command(key, set_name=None, sender="", out=None):
    item, _ = item_or_error(key, set_name)
    if not item:
        return 2
    path = fixes.request(item, retro_dir(), sender)
    print(f"revert requested: {item.set}/{item.key} ({path}); the next retro of the set's reviewer carries it out",
          file=out or sys.stdout)
    return 0


def list_command(days=None, out=None):
    out = out or sys.stdout
    lines = fixes.list_lines(retro_dir(create=False), days)
    print("\n".join(lines) if lines else "(nothing)", file=out)
    return 0


def share_text(share):
    """A share of the weekly limit with at most one decimal (a few days of one project are often under 1%): `8.7%`,
    `20%`, `<0.1%` for a share above 0 that rounds to 0."""
    value = float(share or 0)
    if 0 < value < 0.05:
        return "<0.1%"
    text = f"{value:.1f}"
    return f"{text[:-2] if text.endswith('.0') else text}%"


def count_word(number, one, few, many):
    """`number` with the Ukrainian form of its noun: `one` (1, 21), `few` (2-4, 22-24) or `many` (the rest)."""
    if number % 10 == 1 and number % 100 != 11:
        return f"{number} {one}"
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return f"{number} {few}"
    return f"{number} {many}"


def days_word(days):
    """`N день`, `N дні` or `N днів` (a fraction: `N дня`)."""
    if days != int(days):
        return f"{days:g} дня"
    return count_word(int(days), "день", "дні", "днів")


def report_since(state, days=None):
    """The start of the report's window, a local aware datetime (module doc, "Report"): `days` days back with `days`,
    else the moment of the last offer (`report_offered`), else REPORT_WEEK_DAYS days back."""
    now = now_utc()
    stamp = None if days else parse_time(state.get(REPORT_OFFERED, ""))
    return (stamp or now - datetime.timedelta(days=days or REPORT_WEEK_DAYS)).astimezone()


def report_changes(names, since):
    """The changes of the report (module doc, "Report"): `[fixes.Change]` of the items of the sets `names` in the
    window that starts at `since` (a local aware datetime), oldest first. A `retro` change counts while its item is
    `fixed`, `worked` or `needless`, by the moment of its line. A change of any other source counts once its item is
    `worked`, by the moment of that verdict (its `mark:` line; none: the change's own moment), so a verdict that comes
    after the next offer still shows. A line with no time counts from the start of its day. A fixed item with a `fix:`
    line in the window and no `change:` line (a fix recorded without `--change`) is one small hidden change."""
    found = []
    for item in fixes.items_of(retro_dir(create=False) / SETS_FOLDER, names):
        status = item.status.lower()
        changes = item.changes()
        worked = item.worked_at() if status == "worked" else None
        for change in changes:
            if change.at is None:
                continue
            if change.source == "retro":
                if status in ("fixed", "worked", fixes.NEEDLESS) and change.at >= since:
                    found.append(change)
            elif status == "worked" and (worked or change.at) >= since:
                found.append(change)
        dates = [when for when in item.fix_dates() if when and fixes.moment(when.isoformat()) >= since]
        if not changes and dates and status in REPORT_RETRO_STATUSES:
            found.append(fixes.Change(max(dates), "retro", False, None, item.title, "", "",
                                      fixes.moment(max(dates).isoformat())))
    return sorted(found, key=lambda change: change.at)


def report_period(days):
    """`за тиждень`, or `за N днів` for `--days` other than REPORT_WEEK_DAYS."""
    return "за тиждень" if not days or days == REPORT_WEEK_DAYS else f"за {days_word(days)}"


def plain(text):
    """A text with no closing dot, for a sentence the report ends itself."""
    return " ".join(str(text).split()).rstrip(".")


def change_text(change):
    """One interesting change of the report: `<change>. Навіщо: <why>. Ефект: ~X% ліміту на тиждень менше.` and/or
    `Лагодить: <effect>.`"""
    words = [f"{plain(change.change)}."]
    if plain(change.why):
        words.append(f"Навіщо: {plain(change.why)}.")
    if change.saves:
        words.append(f"Ефект: ~{share_text(change.saves)} ліміту на тиждень менше.")
    if plain(change.effect):
        words.append(f"Лагодить: {plain(change.effect)}.")
    return " ".join(words)


def retro_cost(project, since):
    """The share of the weekly limit the project's «Retro: <project>» sessions (the old title too) started on or after
    `since` (the report window's start) spent (the spend plugin's `session --id`, as `fixes.budget`); 0 for none, None when one
    is unknown."""
    start = since
    names = {f"{prefix} {project.name}".lower() for prefix in session_titles.RETRO_PREFIXES}
    total = 0.0
    for _, main in fixes.main_transcripts(projects_dir(), start.timestamp()):
        try:
            raw = main.read_bytes()
        except OSError:
            continue
        if not any(prefix.encode("utf-8") in raw or json.dumps(prefix).encode("ascii") in raw
                   for prefix in session_titles.RETRO_PREFIXES):
            continue  # most transcripts are no retro: not parsed
        entries = parts.read_entries(raw.splitlines())
        if parts.title_of(entries).strip().lower() not in names:
            continue
        begin = fixes.started(entries)
        if begin and begin < start:
            continue
        _, share, _ = fixes.budget(main.stem)
        if share is None:
            return None
        total += share
    return total


def report_lines(name, days, changes, cost):
    """The report of `rules-kit report` as lines (module doc, "Report")."""
    lines = [f"# Ретро {name} {report_period(days)}", ""]
    shown = [change for change in changes if change.interesting]
    small = [change for change in changes if not change.interesting]
    lines += [f"{number}. {change_text(change)}" for number, change in enumerate(shown, 1)]
    if small:
        saved = sum(change.saves or 0 for change in small)
        lines.append(f"Ще {count_word(len(small), 'дрібна зміна', 'дрібні зміни', 'дрібних змін')}"
                     + (f", разом ~{share_text(saved)} ліміту." if saved > 0 else "."))
    if not changes:
        lines.append("Змін немає.")
    lines += ["", "Ціна ретро: невідомо." if cost is None else
              f"Ціна ретро: {'~' if cost > 0 else ''}{share_text(cost)} ліміту."]
    return lines


def report_offer(name, days, changes):
    """The Lead's question for the report (module doc, "Report"), or `none` with no interesting change."""
    shown = [change for change in changes if change.interesting]
    if not shown:
        return "none"
    count = count_word(len(shown), "зміна", "зміни", "змін")
    saved = sum(change.saves or 0 for change in shown)
    effect = f"{count}, ~{share_text(saved)} ліміту на тиждень менше" if saved > 0 else f"{count} у роботі сесій"
    return f"Ретро {name} {report_period(days)}: {effect}. Показати?"


def report_command(directory=None, days=None, out_path=None, out=None):
    """`rules-kit report`: write the project's report of the changes since the last offer (or of the last `days` days)
    to `out_path`, print that path and the line `offer: <the Lead's question or none>` (module doc, "Report"). Exit 2
    for bad arguments or no retro project."""
    out = out or sys.stdout
    if days is not None and days <= 0:
        print("--days needs a number above 0", file=sys.stderr)
        return 2
    if not out_path:
        print("--out names the report file", file=sys.stderr)
        return 2
    project = project_for(directory)
    if not project:
        return no_project(directory)
    registry = prepare(roots=[project.root], out=sys.stderr)
    since = report_since(load_project(project_folder(project)), days)
    changes = report_changes(reviewed_sets(registry, project), since)
    lines = report_lines(project.name, days, changes, retro_cost(project, since))
    path = Path(out_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(path, file=out)
    print(f"offer: {report_offer(project.name, days, changes)}", file=out)
    return 0


def budget_command(session_id, out=None):
    word, _, text = fixes.budget(session_id)
    print(f"{word}: {text}", file=out or sys.stdout)
    return 0 if word == "under" else 1  # `unknown` stops the run like `over` (fail closed)


def spawn(argv, cwd=None):
    """Start a command detached from this process (no window, no console, outlives the caller)."""
    options = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
               "close_fds": True, "cwd": cwd}
    if not WINDOWS:
        subprocess.Popen(argv, start_new_session=True, **options)
        return
    # Not DETACHED_PROCESS: with it CREATE_NO_WINDOW is ignored and every console child (git) opens a window. The
    # breakaway lets the child outlive the session's job object; a job that forbids it makes Popen raise: retry without.
    flags = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen(argv, creationflags=flags | CREATE_BREAKAWAY_FROM_JOB, **options)
    except OSError:
        subprocess.Popen(argv, creationflags=flags, **options)


def script_command(*args):
    return [sys.executable, "-X", "utf8", str(Path(__file__).resolve()), *args]


def hook_end(payload):
    """SessionEnd: scan the ending session's transcript when its project is a retro project."""
    transcript = payload.get("transcript_path")
    if not isinstance(transcript, str) or not transcript or not Path(transcript).is_file():
        return
    if Mapper().project_of_cwd(payload.get("cwd")):
        spawn(script_command("scan", "--transcript", transcript))


def hook_start(payload):
    """SessionStart in a retro project: record the root, start the daily scan, write the run file (module doc)."""
    project = Mapper().project_of_cwd(payload.get("cwd"))
    title = str(payload.get("session_title") or "").strip()
    if title.startswith(SKIP_TITLES) or not project:
        return
    folder = project_folder(project)
    retro = retro_dir()
    if load_state(retro)["last_scan"] != today() and lock_free(retro):
        spawn(script_command("scan"))
    with project_lock(folder) as held:
        if not held:
            return
        state = load_project(folder)
        state["root"] = str(project.root)
        save_project(folder, state)
        registry = load_registry(roots=[project.root])
        write_run_file(project, state, reviewed_sets(registry, project), registry)  # dev-kit's docs session reads it


def retro_session_alive(project):
    """Whether a session named `Retro: <project>` is in `claude agents --json` (live sessions only); None when the
    list cannot be read."""
    try:
        source = os.environ.get(AGENTS_ENV)
        if source:
            text = Path(source).read_text(encoding="utf-8-sig")
        else:
            claude = claude_path.find_claude()
            if not claude:
                return None
            result = subprocess.run([claude, "agents", "--json"], capture_output=True, text=True, encoding="utf-8",
                                    timeout=60)
            if result.returncode != 0:
                return None
            text = result.stdout
        data = json.loads(text)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if not isinstance(data, list):
        return None
    name = f"{RETRO_TITLE} {project.name}"
    return any(isinstance(item, dict) and str(item.get("name") or "").strip() == name for item in data)


def retro_running(state, project=None):
    """Whether a retro of the project started less than START_GUARD_HOURS ago and has not finished: its
    `retro_started` is newer than its `last_review` (the retro's `done` stamps that). Past START_GRACE_MINUTES a stamp
    counts only while a `Retro: <project>` session is live (or the session list cannot be read): a start cut off
    before its spawn leaves a stamp with no session, which must not block the next start."""
    if older(state, "retro_started", START_GUARD_HOURS):
        return False
    reviewed = parse_time(state.get("last_review", ""))
    if reviewed and parse_time(state.get("retro_started", "")) <= reviewed:
        return False
    if project is None or not older(state, "retro_started", START_GRACE_MINUTES / 60):
        return True
    return retro_session_alive(project) is not False


def retro_command(claude, project):
    """The command line of the retro session of `project` (module doc, "Start")."""
    return [claude, "--bg", "--name", f"{RETRO_TITLE} {project.name}", "--settings", str(NO_REMOTE_CONTROL),
            "--model", "sonnet", "--effort", "medium", "--permission-mode", "bypassPermissions", "--", "/rules-kit:retro"]


def start_command(directory=None, out=None):
    """`rules-kit start`: the Lead starts its project's retro session now (module doc, "Start"). Exit 1 with the reason
    when a docs session may still run, a retro still runs, no `claude` command is found or the state stays locked."""
    out = out or sys.stdout
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    if docs_may_run(project):
        print(f"not started: the docs session of {project.name} may still run; try again after it ends", file=out)
        return 1
    claude = claude_path.find_claude()
    if not claude:
        print("not started: no claude command found", file=out)
        return 1
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        if retro_running(state, project):
            print(f"not started: the retro of {project.name} started at {state.get('retro_started')} still runs",
                  file=out)
            return 1
        state["root"] = str(project.root)
        state["retro_started"] = now_utc().isoformat()
        save_project(folder, state)
        registry = load_registry(roots=[project.root])
        write_run_file(project, state, reviewed_sets(registry, project), registry)  # dev-kit's docs session reads it
    name = f"{RETRO_TITLE} {project.name}"
    if os.environ.get(NO_START_ENV) == "1":
        print(f"not started: {NO_START_ENV}=1 (stamped)", file=out)
        return 0
    spawn(retro_command(claude, project), cwd=str(project.root))
    print(f"started: {name}", file=out)
    return 0


def due_reasons(project, folder, state, registry):
    """`[(reason, detail)]` due for the project now, in DUE_REASONS order (module doc, "Due")."""
    names = reviewed_sets(registry, project)
    found = []
    if not retro_running(state, project) and not docs_may_run(project):
        details = retro_reasons(names, state, registry)
        if details:
            found.append(("retro", "; ".join(details)))
    announced = set(state.get(CRITICAL_SEEN) or [])
    critical = [(mark, line) for mark, line in critical_waiting(names) if mark not in announced]
    if critical:
        found.append(("critical", f"{len(critical)} new; first: {critical_label(critical[0][1])}"))
    for entry in state.get(QUESTIONS) or []:
        if isinstance(entry, dict):
            found.append(("question", f"{entry.get('item')}: {entry.get('why')}"))
    if older(state, REPORT_OFFERED, REPORT_WEEK_DAYS * 24):
        shown = [change for change in report_changes(names, report_since(state)) if change.interesting]
        if shown:
            stamp = parse_time(state.get(REPORT_OFFERED, ""))
            found.append(("report", f"{len(shown)} interesting change(s); last offer "
                          + (f"{stamp.astimezone():%Y-%m-%d}" if stamp else "never")))
    if older(state, SIGNALS_RUN, DUE_DAYS * 24):
        stamp = parse_time(state.get(SIGNALS_RUN, ""))
        found.append(("signals", f"last {stamp.astimezone():%Y-%m-%d}" if stamp else "never"))
    return found


def write_due_file(project, folder, registry, reasons=None):
    """Write the project's due flag file `<retro folder>/due/<project folder>.json` (module doc, "Due"); `reasons`:
    `due_reasons` when None. A write failure is ignored: the next `due` writes it again."""
    if reasons is None:
        reasons = due_reasons(project, folder, load_project(folder), registry)
    data = {"root": str(project.root), "checked": now_utc().isoformat(),
            "reasons": [{"reason": reason, "detail": detail} for reason, detail in reasons]}
    with contextlib.suppress(OSError):
        write_json(retro_dir() / DUE_FOLDER / f"{project.folder}.json", data)


def mark_due(project, folder, registry, reason, out):
    """`due --mark REASON`: stamp the announcement so it is not repeated; 1 when the state stays locked."""
    with project_lock(folder) as held:
        if not held:
            return state_busy()
        state = load_project(folder)
        if reason == "critical":
            state[CRITICAL_SEEN] = [mark for mark, _ in critical_waiting(reviewed_sets(registry, project))]
        elif reason == "report":
            state[REPORT_OFFERED] = now_utc().isoformat()
        else:
            state[QUESTIONS] = []
        save_project(folder, state)
    write_due_file(project, folder, registry)
    print(f"marked: {reason} | {project.folder}", file=out)
    return 0


def due_command(directory=None, as_json=False, mark=None, run_signals=False, out=None):
    """`rules-kit due`: the due reasons of every known retro project (or the one of `directory`), one line each, and
    each project's flag file (module doc, "Due")."""
    out = out or sys.stdout
    if mark and not directory:
        print("--mark needs --project", file=sys.stderr)
        return 2
    if directory:
        project = project_for(directory)
        if not project:
            return no_project(directory)
        projects = [(project, project_folder(project))]
    else:
        projects = list(retro_projects())
    registry = load_registry(roots=[project.root for project, _ in projects])
    if mark:
        return mark_due(projects[0][0], projects[0][1], registry, mark, out)
    rows = []
    mapper = Mapper()
    for project, folder in projects:
        with project_lock(folder) as held:
            state = update_message_count(project, load_project(folder), mapper)
            if held:  # else the count waits for the next `due` (it reads the same bytes again)
                save_project(folder, state)
        reasons = due_reasons(project, folder, state, registry)
        if run_signals and any(reason == "signals" for reason, _ in reasons):
            with contextlib.redirect_stdout(sys.stderr):
                code = signals_command(str(project.root), out=sys.stderr)
            if code == 0:
                reasons = [(reason, detail) for reason, detail in reasons if reason != "signals"]
        write_due_file(project, folder, registry, reasons)
        rows += [{"project": project.folder, "root": str(project.root), "reason": reason, "detail": detail}
                 for reason, detail in reasons]
    if as_json:
        print(json.dumps(rows, ensure_ascii=False), file=out)
    else:
        for row in rows:
            print(f"due | {row['project']} | {row['root']} | {row['reason']} | {' '.join(row['detail'].split())}",
                  file=out)
    return 0


# A background session the owner need not open starts with no Remote Control, so it stays out of the app: the
# owner's `remoteControlAtStartup` would give it one (plugins/dev-kit/claude-facts.md, "`remoteControlAtStartup: true`
# gives every new session Remote Control, with or without `--remote-control`"). A Manager, unlike these, keeps the link.
NO_REMOTE_CONTROL = Path(__file__).resolve().parent.parent / "no-remote-control.json"


def hook_main(kind):
    """Run a hook from the JSON on stdin; never fails and prints nothing."""
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if isinstance(payload, dict):
            (hook_start if kind == "start" else hook_end)(payload)
    except Exception:  # a hook must never block a session
        pass
    return 0


def change_arguments(command, required=False):
    """The flags of a `change:` line (`fixed`, `revert`, `change`)."""
    command.add_argument("--change", default="", required=required, help="what changed, plain Ukrainian, one line")
    command.add_argument("--why", default="", required=required,
                         help="the problem in plain words: what broke or ate the limit")
    command.add_argument("--effect", default="", help="which mechanic of a session, helper or skill it fixes")
    command.add_argument("--saves", type=float, help="estimated share of the weekly limit saved per week")
    command.add_argument("--visible", action="store_true", help="it changes what the owner sees or does")


def change_of(args):
    return {"change": args.change, "why": args.why, "effect": args.effect, "saves": args.saves, "visible": args.visible}


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # transcripts hold any language; a Windows console code page cannot
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="rules-kit")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("scan")
    command.add_argument("--days", type=float, default=1)
    command.add_argument("--force", action="store_true")
    command.add_argument("--transcript")
    for name in ("items", "done", "add", "check"):
        command = sub.add_parser(name)
        command.add_argument("--project", help="any folder of the project (default: the current folder)")
        if name == "done":
            command.add_argument("--branch")
        if name == "add":
            command.add_argument("--text", required=True)
            command.add_argument("--from", dest="sender")
            command.add_argument("--set", dest="set_name", help="the rule set that gets the finding (instead of --project)")
            command.add_argument("--packet", help="the part packet the finding came from (adds a sign-gap line)")
            command.add_argument("--critical", action="store_true",
                                 help="the line is critical: `due` tells the Lead of the sets' reviewers")
            command.add_argument("--owner-pointed", action="store_true", dest="owner_pointed",
                                 help="the finding comes from the owner's correction or puzzlement")
    command = sub.add_parser("change")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--file", action="append", required=True, dest="files", help="a rule file the edit changed")
    command.add_argument("--commit", default="", help="the edit's commit (needed unless the files are in no git repo)")
    command.add_argument("--item", help="the retro item whose handed finding this edit builds")
    command.add_argument("--set", dest="set_name", help="the set of --item (when the key is in several)")
    change_arguments(command, required=True)
    command = sub.add_parser("docs-finding")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--file", help="the rule file of the finding")
    command.add_argument("--passage", default="", help="the passage, short")
    command.add_argument("--change", default="", help="the proposed change, plain")
    command.add_argument("--key", help="the item key (default: from the file and the passage)")
    command.add_argument("--from-item", dest="from_item", help="a docs item of the weekly run to move")
    command = sub.add_parser("sweep")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command = sub.add_parser("self-check")
    command.add_argument("--item", required=True, help="the item's cause key")
    command.add_argument("--set", dest="set_name", help="the set of the item (when the key is in several)")
    command.add_argument("--file", action="append", required=True, dest="files", help="a file the fix will edit")
    command = sub.add_parser("lines")
    command.add_argument("--transcript", required=True, help="a transcript path, or a session id or its start")
    command.add_argument("--lines", required=True, dest="spec", help="line numbers and ranges, e.g. 120-140,201")
    command.add_argument("--full", action="store_true", help="do not cut long lines")
    command = sub.add_parser("parts")
    command.add_argument("--project", help="only the sessions of this project (default: every project's)")
    command.add_argument("--session", help="the start of a session id")
    command.add_argument("--since", help="a date YYYY-MM-DD (default: yesterday)")
    command.add_argument("--limit", type=int, default=PACKETS_MAX)
    sub.add_parser("sets")
    command = sub.add_parser("messages")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--batch", type=int, help=f"items per batch file (default {OWNER_BATCH} owner, {SENDS_BATCH} sends)")
    command = sub.add_parser("message-finds")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--file", required=True, dest="answers", help="the message readers' answer lines")
    command = sub.add_parser("talk-scores")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--file", required=True, dest="answers", help="the message readers' owner-batch answer lines")
    command = sub.add_parser("pick")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--cap", type=int, default=PICK_CAP, help="the token cap over all packets of the run")
    command.add_argument("--out", dest="out_dir", help="the folder of the packets (default: packets/picks)")
    command = sub.add_parser("deep-cost")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--every", type=int, help="run `pick` every N retro runs from now on")
    command.add_argument("--why", default="", help="why the frequency changes (with --every)")
    command.add_argument("--saves", type=float, help="the share of the weekly limit saved per week (with --every)")
    command = sub.add_parser("spend-table")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--days", type=float, help="the last N days (default: since the last review)")
    command = sub.add_parser("signals")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--days", type=float, default=SIGNALS_DAYS, help="the spend window in days")
    for name in ("replay", "fixed", "revert", "mark"):
        command = sub.add_parser(name)
        command.add_argument("--item", required=True, help="the item's cause key")
        command.add_argument("--set", dest="set_name", help="the set of the item (when the key is in several)")
        if name == "replay":
            command.add_argument("--file", action="append", default=[], help="a file the fix edits")
        if name == "fixed":
            command.add_argument("--commit", required=True)
            command.add_argument("--what", default="", help="what the fix removed or merged")
            command.add_argument("--sign", action="store_true", help="the fix adds a sign to the subscription")
        if name in ("fixed", "revert"):
            change_arguments(command)
        if name == "revert":
            command.add_argument("--dry-run", action="store_true", dest="dry_run",
                                 help="print the diff the revert would make; change nothing")
        if name == "mark":
            command.add_argument("--status", required=True)
            command.add_argument("--note", default="")
    command = sub.add_parser("revert-request")
    command.add_argument("key")
    command.add_argument("--set", dest="set_name")
    command.add_argument("--from", dest="sender", default="")
    command = sub.add_parser("global")
    command.add_argument("action", choices=("check", "commit", "restore"))
    command.add_argument("--file", action="append", required=True, help="a file of the global folder the fix edits")
    command.add_argument("--message", default="")
    command = sub.add_parser("list")
    command.add_argument("--days", type=int)
    command = sub.add_parser("due")
    command.add_argument("--project", help="only this project (any folder of it, or its repository folder name)")
    command.add_argument("--json", action="store_true", dest="as_json")
    command.add_argument("--mark", choices=DUE_MARKS, help="stamp this announcement of --project so it is not repeated")
    command.add_argument("--run-signals", action="store_true", help="run a due `signals` now instead of a line")
    command = sub.add_parser("start")
    command.add_argument("--project", required=True, help="any folder of the project")
    command = sub.add_parser("report")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--days", type=float, help="the last N days (default: since the last offer, else 7 days)")
    command.add_argument("--out", required=True, dest="out_path", help="the report file to write")
    command = sub.add_parser("budget")
    command.add_argument("--session-id", required=True)
    sub.add_parser("hook-start")
    sub.add_parser("hook-end")
    args = parser.parse_args(argv)
    if args.command in ("hook-start", "hook-end"):
        return hook_main(args.command[len("hook-"):])
    if args.command == "scan":
        return scan(days=args.days, force=args.force, transcript=args.transcript)
    if args.command == "items":
        return items(args.project)
    if args.command == "check":
        return check_command(args.project)
    if args.command == "replay":
        return replay_command(args.item, args.set_name, args.file)
    if args.command == "fixed":
        return fixed_command(args.item, args.commit, args.set_name, args.what, args.sign,
                             change=change_of(args))
    if args.command == "revert":
        return revert_command(args.item, args.set_name, change=change_of(args), dry_run=args.dry_run)
    if args.command == "change":
        return change_command(args.project, args.files, args.commit, change_of(args), args.item, args.set_name)
    if args.command == "sweep":
        return sweep_command(args.project)
    if args.command == "docs-finding":
        return docs_finding_command(args.project, args.file, args.passage, args.change, args.key, args.from_item)
    if args.command == "self-check":
        return self_check_command(args.item, args.files, args.set_name)
    if args.command == "mark":
        return mark_command(args.item, args.status, args.set_name, args.note)
    if args.command == "revert-request":
        return request_command(args.key, args.set_name, args.sender)
    if args.command == "global":
        return global_command(args.action, args.file, args.message)
    if args.command == "list":
        return list_command(args.days)
    if args.command == "budget":
        return budget_command(args.session_id)
    if args.command == "due":
        return due_command(args.project, args.as_json, args.mark, args.run_signals)
    if args.command == "start":
        return start_command(args.project)
    if args.command == "report":
        return report_command(args.project, args.days, args.out_path)
    if args.command == "add":
        return add(args.text, args.sender, args.project, set_name=args.set_name, packet=args.packet,
                   critical=args.critical, owner_pointed=args.owner_pointed)
    if args.command == "parts":
        return parts_command(args.session, args.since, args.limit, directory=args.project)
    if args.command == "lines":
        return lines_command(args.transcript, args.spec, args.full)
    if args.command == "sets":
        return list_sets()
    if args.command == "messages":
        return messages_command(args.project, args.batch)
    if args.command == "message-finds":
        return message_finds_command(args.project, args.answers)
    if args.command == "talk-scores":
        return talk_scores_command(args.project, args.answers)
    if args.command == "signals":
        return signals_command(args.project, args.days)
    if args.command == "pick":
        return pick_command(args.project, args.cap, args.out_dir)
    if args.command == "deep-cost":
        return deep_cost_command(args.project, args.every, args.why, args.saves)
    if args.command == "spend-table":
        return spend_table_command(args.project, args.days)
    return done(args.project, branch=args.branch)


def parse_line_spec(spec):
    """The sorted line numbers of `120-140,201`; ValueError on a bad part."""
    numbers = set()
    for piece in spec.split(","):
        piece = piece.strip()
        if not piece:
            continue
        low, _, high = piece.partition("-")
        first, last = int(low), int(high or low)
        if first < 1 or last < first:
            raise ValueError(piece)
        numbers.update(range(first, last + 1))
    if not numbers:
        raise ValueError(spec)
    return sorted(numbers)


def transcript_by_name(name):
    """The transcript path of a path or a session id (or its start) under the projects folder; None if not one."""
    path = Path(name)
    if path.is_file():
        return path
    root = projects_dir()
    found = sorted(root.glob(f"*/{name}*.jsonl")) if root.is_dir() and name else []
    found += sorted(root.glob(f"*/*/subagents/{name}*.jsonl")) if root.is_dir() and name else []
    return found[0] if len(found) == 1 else None


def lines_command(name, spec, full=False, out=None):
    """Print the chosen lines of a transcript as a packet renders them (module doc, `lines`)."""
    out = out or sys.stdout
    try:
        wanted = parse_line_spec(spec)
    except ValueError:
        print(f"--lines needs numbers and ranges like 120-140,201, not {spec}", file=sys.stderr)
        return 2
    path = transcript_by_name(name)
    if not path:
        print(f"no single transcript found for {name}", file=sys.stderr)
        return 2
    entries = dict(parts.read_file(path))
    print(f"# {path}", file=out)
    for number in wanted:
        entry = entries.get(number)
        if entry is None:
            print(f"L{number} (no entry)", file=out)
            continue
        text = packets.render(number, entry, width=None if full else packets.LINE_CHARS)
        print(text or f"L{number} ({entry.get('type') or 'entry'}, nothing to show)", file=out)
    return 0


def list_sets(out=None):
    """Print every rule set found: name, reviewer, root, and the subscription files that did not parse."""
    out = out or sys.stdout
    registry = prepare(out=sys.stderr)
    for found in registry.sets.values():
        print(f"{found.name} | reviewed by {found.reviewer} | {found.root} | {len(found.files)} file rows", file=out)
    for message in registry.errors:
        print(f"error: {message}", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
