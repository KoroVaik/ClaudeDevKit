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
                                                  the batch files of the owner messages, the messages between
                                                  sessions and the talks with helpers since the last run, for `rules-kit:message-reader`;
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
    rules-kit deep-cost [--project DIR] [--every N --why TEXT [--saves PCT] [TEXTS]]
                                                  the cost check of the deep analysis over the last pick runs; with
                                                  --every: `pick` every N retro runs and a change line (see "Pick")
    rules-kit spend-table [--project DIR] [--days N]
                                                  the token table of the spend outside the talks with the owner
                                                  (see "Spend table")
    rules-kit auto-picks [--project DIR] [--days N]
                                                  random automatic actions for the reader (`retro_samples.py`)
    rules-kit sets                                the sets found, their reviewers, and subscription files that fail
    rules-kit signals [--project DIR] [--days N]  the project's `weak code spot` and `spend sign` records (see Kinds),
                                                  N (default 3) the spend window; for the watcher, every 3 days
    rules-kit replay --item KEY [--set S] [--file PATH ...]
                                                  write the replay packets of an item: its problem parts and up to 5
                                                  good parts (`scripts/fixes.py`, "Replay"); one line per packet
    rules-kit fixed --item KEY --commit HASH [--set S] [--what TEXT] [--sign]
                    [--change TEXT --why TEXT [--saves PCT] [--visible] [TEXTS]]
                                                  record a landed fix: `fix:` line with the set, the hash and the
                                                  commit's files, status `fixed`, a done-list line; with --change also
                                                  a `change:` line, source `retro` (`scripts/fixes.py`), for the
                                                  report: --change the solution, --why the cause, PCT the estimated
                                                  share of the weekly limit saved per week, --visible: it changes what
                                                  the owner sees or does, TEXTS (here and below): [--title TEXT]
                                                  [--where TEXT] [--case TEXT] [--details TEXT] [--what-fixed TEXT] (see
                                                  "Report"; --effect is accepted, shown nowhere); exit 3 with the
                                                  reason for a refused self-fix (`scripts/fixes.py`, "Self-fix")
    rules-kit describe --item KEY [--set S] [--at "YYYY-MM-DD HH:MM"] [--change TEXT] [--why TEXT] [TEXTS] [--asked] [--project DIR]
                                                  fill or rewrite the given texts of one recorded change, in every set
                                                  that holds it (`scripts/fixes.py`); an empty text clears it; --asked
                                                  as in `change`; several changes on the item: exit 2 lists what --at takes
    rules-kit self-check --item KEY [--set S] --file F [--file F ...]
                                                  before a fix is made: the self-fix rules of `fixed`
                                                  (`scripts/fixes.py`, "Self-fix"); prints `ok` (exit 0) or the
                                                  refusal (exit 3)
    rules-kit change [--project DIR] --file F [--file F ...] [--commit HASH] --change TEXT --why TEXT
                     [--saves PCT] [--visible] [TEXTS] [--asked | --item KEY [--set S]]
                                                  (--commit is needed unless the files are in no git repo: exit 2;
                                                  without it the key ends a short hash of the file paths)
                                                  any session after a rule edit: per set owning a file (the file, its
                                                  main-checkout path, or `plugins/<plugin>/...`), item
                                                  `edit-<date>-<hash7>` status `fixed` with a `fix:` line and a
                                                  `change:` line, source `session`; --item: that retro item gets them,
                                                  source `handed`; --asked: source `owner` (`scripts/fixes.py`), never in the
                                                  report; a file of no set: `no set: <file>` (see "Sweep")
    rules-kit rule-files [--project DIR] [--checked PATH ...]
                                                  the rule files the retro searches for repeats this run, or stamp them
                                                  as checked (see "Rule files")
    rules-kit docs-finding [--project DIR] --file F --passage TEXT --change TEXT [--key KEY] [--repeat]
                                                  the weekly docs run's rule-text finding as a retro item of the set
                                                  owning F (see "Docs finding"); `docs item: <set>/<key>`, `known:
                                                  <set>/<key>`, or `no set: <file>` (exit 0)
    rules-kit docs-finding [--project DIR] --from-item PATH [--repeat]
                                                  move an open docs item (`docs-items/<key>.md`) to the retro:
                                                  `moved: <path> -> <set>/<key>` or `kept: <path> (<why>)`
    rules-kit benefits [--plan "Max 5x"]          the temporary Claude benefits known; sets the plan (`claude_benefits.py`)
    rules-kit news-copies --into CHECKOUT         bring the saved Claude news copies into
                                                  `docs/claude-news/` of CHECKOUT, one commit per day of changes not
                                                  there yet (`claude_news.py`)
    rules-kit sweep [--project DIR]               an item `check-<hash7>` per commit since the last review that
                                                  touched a file of a set the project reviews (see "Sweep")
    rules-kit link [--project DIR] [--flag]       `linked: <set>/<key> | <hash8> | <subject>` per main-branch commit
                                                  with a `Retro-Item: <set>/<key>` line (60 days) not yet in the
                                                  item's `fix:` lines, then `link: <N> new link(s)`, then `stale
                                                  handed: <set>/<key> | <days> | <task note>`; --flag marks those
                                                  once (`fixes.py` module doc, "Handed links", "Stale handed")
    rules-kit check [--project DIR]               the post-change check of the fixed items of the sets the project
                                                  reviews: in main since when, and the sessions started after that
                                                  (title and id; one table at the end gives each id's transcript);
                                                  per item `returns:` and `figure:` lines (`fixes.py`, "Fix impact");
                                                  a `worked` item too when its problem came back after that verdict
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
    rules-kit report --out PATH.html [--project DIR] [--days N]
                                                  the project's retro report of the changes since the last offer
                                                  (none: the last 7 days; N: the last N days) as an HTML page;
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
`questions`, `report_offered`, `signals_run`, `message_count`), of "Report" (`report_from`, `report_to`,
`report_built`), of "Messages" (`messages_cursor`, `messages_at`,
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
finding lines wait in `new/`, or a revert request waits, or an item is `reverted` (its second try waits); a `fixed`
item whose check waits makes no retro due by itself (`waiting_checks`); or, with no REVIEW_HOURS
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
- `retro`: `retro_reasons` gives any (as `retro_due` above; detail e.g. `7 new records; check waits <set>/<key>`, the check only beside another reason; one Claude
  news line is enough: `Claude news waits`), no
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
  Lead builds the report (`rules-kit report`) and asks its `offer:` line unless it is `none`. `--mark report` (PC
  Service runs it once the line is delivered, so mostly before the report is built) keeps the window ("Report"); a
  second mark within REPORT_WEEK_DAYS days changes nothing;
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
Control, so it stays out of the app), in the main checkout, and prints `started: Retro: <repo folder>` (the start
is detached, so no session id is known here; the pc-memory slot's command starts it, later when the PC's memory is short). Env RULES_KIT_NO_START=1: the stamp and the run file, no session,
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
docs-run items first (kind `docs run`, see "Docs finding") and the repeats last (kind `repeat`: a real problem goes
before them under the spend cap), in each group the costliest, then the most seen, then by key (the
retro fixes in that order); and per set `landed fixes in the last 7 days (<set>): <N> of FIXES_PER_WEEK`
(`fixes.landed`, docs-run and repeat fixes left out). It records the `new/` file names it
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
  a watcher a lead on dev-kit before 0.1.78 re-arms after each exit is by design; plan updates and headless browser steps too:
  `packets.repeatable`);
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
  once a day, when ClaudeDevKit is known, it also runs the check of the official Claude news sources
  (`scripts/claude_news.py`): a `- ClaudeDevKit | - | claude app | news <source>: <N> new line(s) in <file>` per
  changed source;
- `hook refusal`: one hook's reason HOOK_REFUSALS_MIN or more times (an error result `<Event>:<Tool> hook error:
  <reason>`), detail `<event> x<N> (<plugin>): <reason>`;
- `talk <check>` (not for a subagent's file; `scripts/talk.py`): the replies to the owner that break a talk rule, one
  line per check and window, detail `<set>: <file>:<line> (<section>): x<N>; L<reply line>: <excerpt>` (`talk.HINT_ONLY`: not recorded);
- `owner correction` (not for a subagent's file): the owner's messages that are a re-ask (`packets.reask`, the same
  check as the sign of `parts`; the first owner message of an `M:`, `Discuss:` or `Interaction:` session is its brief and left out;
  messages older than the previous scan are compared with, not counted), one line per window, detail `x<N>; L<line>:
  <his words>; ...` (the first QUOTES_MAX, each cut to QUOTE_CHARS, `|` made `/`). Recorded only, never fixed. A
  model's find in his messages comes as the same kind from `message-finds` (see "Messages");
- `needless message` (from `message-finds` only, see "Messages"): a message to a named session that a model judged
  needless, an order in it or in a helper's brief badly given, a misread report or an automatic action (the detail says which); routed to the project's own set;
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
  (a bug fix: the subject says it fixes something, not only has the word; no `retro-fix:` commit, no
  release bump, no docs, plans, tests or sweeps), one
  line per file, `<file>: x<N> bug-fix commits in 30 days, maybe weak code structure here; <hash7> <subject>; ...`;
- `spend sign`, from the spend plugin's `stats --days N --project NAME --compare --json` (a spend plugin that is
  missing or fails: none): the project's share of the weekly limit when it rose against the N days before, each helper whose cost per run
  grew (3 or more runs in both periods), and always the biggest consumer with `look for one saving here, test with a
  two-variant experiment`. A record is made once: the project state key `signals_seen` (mark -> day) keeps the mark of a
  weak code spot as `weak:<file>@<hash7 of its newest fix commit>` (a new fix makes a new record) and of the spend lines of
  a run as `spend:<day>:<N>`, marks older than SIGNALS_KEEP_DAYS are dropped (when that state stays locked, `signals` exits
  1 and records nothing); also one per wasted automatic session move, mark `move:<new id>` (`retro_spend.py`, module doc);
and across transcripts:
- `script candidate`: the same Bash command of SCRIPT_MIN_CHARS or more in SCRIPT_SESSIONS or more sessions (subagents
  count with their session).
The plugin's own commands (`packets.own_call`) count for neither repeats nor script candidates: rules run them.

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

Report (docs/features/fix-agent-problems-in-the-retro.md, "What you see": changes only, interesting ones by name, one project, at most weekly): `rules-kit report --out PATH.html [--project DIR] [--days N]` writes one HTML page (`report_page.py`) and
prints its absolute path, then the line `offer: <question>` or `offer: none`. There is no report across projects.
Window: `due --mark report` stamps the offer (`report_offered`) and the window it covers (`report_from` to
`report_to`). Within REPORT_WEEK_DAYS days of it the report shows that same window; later, the next one, from
`report_to` to now. A report with an offer built before its mark leaves its end in `report_built` and the mark ends the
window there, so what came in between waits for the next offer. Never offered: from `report_from`, set by the first
`due` to REPORT_WEEK_DAYS days back. A state with only `report_offered` (before 2026-12-18): the REPORT_WEEK_DAYS days
before it. Ends are whole minutes, as the item lines are. `--days N`: the last N days, nothing stamped. One change on
several items (same text) shows and counts once. Changes: the `change:` lines (`scripts/fixes.py`; written with the
time of day, a line with none counts from the start of its day) of the items of the sets the project reviews; one with
source `retro` counts by its own moment while its item is `fixed`, `worked`, `settled` or `needless` (the removal of a needless
edit, `revert --change`), one of any other source (`session`, `handed`, `sweep`) only once its item is `worked` or `settled`, by the
moment of that verdict (its `mark:` line), so a verdict after the next offer still shows; one with source `owner` (he asked for it himself) never; a `fixed`, `worked` or `settled` item with a `fix:` line in the window and no `change:` line is
one small hidden change with no saving. The page, plain Ukrainian, every recorded text escaped, a missing one left out:
- the heading `Ретро <repo folder> за тиждень` (`за N днів` for `--days` other than 7);
- each interesting change: the title line `<n>. <title>` bold and ` (<where>)` not bold (no title: `<n>.` before the
  first label), `Причина: <why>`, `Рішення: <change>`, `Економія: ~X% ліміту на тиждень.` with a saving, and with a
  case, details or what_fixed a closed «Детальніше»: `Випадок`, `Що змінилось`, `Що поправили` and `Чи допомогло`: `так,
  перевірено 15 грудня` when every item with the change is `worked` (the latest verdict date; no date: no line), `ще
  перевіряється` while one is `fixed`, else no line;
- `Ще N дрібних змін, разом ~X% ліміту.` for the rest (no `разом` part when they save nothing); `Змін немає.` with no
  change at all;
- `Ціна ретро: ~X% ліміту.`: the share of the weekly limit spent by the project's `Retro: <repo
  folder>` sessions (the old title too) started in the window, each by the spend plugin's `session --id` (as `fixes.budget`),
  summed; `Ціна ретро: невідомо.` when one is unknown.
Offer: `Ретро <repo folder> за тиждень: N змін, ~X% ліміту на тиждень менше. Показати?` (N the interesting changes, X
their summed saving), `... за тиждень: N змін у роботі сесій. Показати?` when they save nothing, `none` with no
interesting change. `report` exits 2 with no `--out` or one not ending in `.html`, `--days` not above 0, or no retro project.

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
`rules-kit messages` reads the main transcripts of the project (subagent files only for the talks with helpers; «Retro:» and «Docs:» sessions left
out, the old titles too) changed since `message_since` (the last reviewed `messages`, `messages_at`, else
`last_review`, else DUE_DAYS days back): a transcript in `messages_cursor` (`{path: line count}`) from the line after
its count, another one from the lines dated since that time (a line with no time is read). It collects each owner
message (`parts.prompt_kind` "owner"; the first one of an `M:`, `Discuss:` or `Interaction:` session is its brief, left out) with the
session's last text since his previous message (`reply before`, cut to REPLY_CHARS), and each SendMessage call to a
named session (`to` no bare hex subagent id and no `uds:` pipe; a `message` that is no text is left out) with whether
it failed (an error result or `"success": false`), and each letter sent by a Bash or PowerShell `mail send` call (its
result starts with the echo line MAIL_ECHO; the item's line, receiver and stated wait come from that result, its text
from the call's command or the file an earlier call wrote (`command_letter`, `written_files`), else from the result
when the `mail send` part ends the command, else it is the kind word and LETTER_UNSEEN; a
send with no echo line failed and is no letter). Each item has the ref `<session title> (<id8>) L<line>` (`|` in a
title made `/`; no title: `(<id8>) L<line>`). It writes `<retro folder>/messages/<project folder>-<YYYYMMDD-HHMMSS>/`
(folders older than SEEN_DAYS deleted): `owner-<n>.md` (OWNER_BATCH items each, or `--batch`), the sessions in the time
order of their first item, each `## Session <label>` with its items `### <ref>`, `time:`, `reply before:`, `owner:`,
and at the end `## Notes of these days`: the lines of the owner's notes files (both) of the project dated on a day
of the batch's items; `sends-<n>.md` (SENDS_BATCH items each, or `--batch`), the pairs of sessions in the time order of
their first send, both directions together in time order (`pair_chunks`) under `## From <label> to <to>`, items
`### <ref>`, `time:` (`| FAILED SEND`), `message:`; texts are on one line, cut to MESSAGE_CHARS. Each batch file starts with a 3-line header (what it holds). `counts.md`: owner messages per
session, sends per kind word (`kind_word`) and per pair. It prints each batch path, `counts: <path>` and `messages: <N>
owner in <S> session(s), <M> sends (<F> failed); batches: <a> owner, <b> sends`, and keeps the line counts of the
transcripts it read as `messages_pending` (its start time as `messages_pending_at`); `done` moves them into
`messages_cursor` and `messages_at`, so an aborted run reads the same lines again.
It also writes `helpers-<n>.md` with its own count line before that one: talks with helpers (`retro_samples.py`).
`rules-kit message-finds --file ANSWERS` reads the readers' lines `<ref> | <find kind> | <why>` (a `- ` before it and
backticks around a field are allowed; `none`, `<ref> | ok`, `<ref> | none[ | <why>]` and blank lines skipped; a find ending in `| noted`, which a
notes line of the batch already holds, is only counted; any other line is malformed: counted on stderr). Find kinds:
the owner levels OWNER_LEVELS (`high`, `medium`, `low`, `hint`; `none` is recorded nowhere) and the old OWNER_FINDS
make an `owner correction` finding, a level of IMPROVEMENT_SIGNS shown as `<level> (improvement sign)`; SEND_FINDS, HELPER_FINDS and AUTO_FINDS a
`needless message`. The ref is
resolved by its `(<id8>) L<line>` to the main transcript (of the project when several match) and its owner message,
named send, helper's brief or (AUTO_FINDS) the line that opened a turn. A find is skipped when the transcript cannot be resolved, when its record key is in the project
state's `message_finds_seen` (key -> day, kept SEEN_DAYS days) or twice in the file, and an owner find when the scan
counts that message as a re-ask (`scan_reask_at`: the scan's own `owner correction` line and record have it). Each
other find becomes the line `- <project folder> | <title> (<id8>) | <kind> | L<line>: <find kind>: <why>; owner:
«<words>»` (a send: `to <to>: «<words>»`) `| part: <part>` in a new `new/messages-<date>-<HHMMSS>.md` of the project's
own set, a problem record (see "Problem records") and, per part holding finds (`parts.body` of the part at work on
the line), one part packet (`packets.write`, general sign = the finding kind, its evidence the finds) under
`<retro folder>/packets/messages/` (older than SEEN_DAYS deleted), printed like the lines of `parts`, then `finds: <N>
written, ...; packets: <P>`. The packets go to `rules-kit:part-reader` as the ones of `parts` do.

Talk scores (docs/features/fix-agent-problems-in-the-retro.md, "The worst conversation of each kind is read whole"): `rules-kit talk-scores --file ANSWERS` reads the same
owner-batch answers, every line `<ref> | <level>[ | <why>]` with a level of LEVEL_POINTS (`none` included; other lines
ignored; a ref twice keeps its last line). Per session (the ref's id8) the owner messages are the refs answered; under
SCORE_MIN_MESSAGES it is not scored, else score = max(1, 10 - points * 10 / messages), one decimal, points high 3,
medium 2, low 1, hint and none 0. The levels that are improvement signs are IMPROVEMENT_SIGNS, the one place to add a
criterion. The kind comes from the title prefix (TALK_KINDS: `L:`, `M:`, `Discuss:`, `Design:`, `Interaction:`, `Retro:`,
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

Sweep (docs/features/fix-agent-problems-in-the-retro.md, "Every change is checked by later sessions and reverted when
it failed"; replaces the hand-written `check-<slug>` items of ClaudeDevKit, in
every project): `rules-kit sweep` reads, per set the project reviews, `git log --no-merges --since=<last review>` (no
review: REPORT_WEEK_DAYS days back) of the set's root, else of `<project>/plugins/<root folder>` (an installed plugin's
source in the plugin repo). A commit that changed a file the set lists gets an item `check-<hash7>` (status `fixed`, a
`fix:` line ending `sweep edit`, a `change:` line from its subject with why `-`), unless an item of that set already
names its hash or its subject starts SWEEP_SKIP (the retro's `retro-fix` commits and their reverts). A set root in no git
repository: one date-only item per listed file changed after the last review, `check-<date>-<file slug>`. Printed:
`sweep item: <set>/<key> | <subject>` per item, then `sweep: <N> new item(s) since <time>`. `rules-kit change` does the
same for one edit, at once (`fixes.edit_item`). These items are checked like any fixed item (`check`; a plugin or
global set's item in every project's sessions) and never count to the weekly cap.

Docs finding (docs/features/fix-agent-problems-in-the-retro.md, "The docs cleanup's rule findings are fixed at once"): the weekly docs run (`Docs: <project>`) hands a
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
caller closes it. `--repeat`: the finding is a rule written twice or two rules that disagree (kind `repeat`, default key
`repeat-...`, `scripts/fixes.py`, "Repeats"); the docs run and the retro's own search both write it so.

Rule files (docs/features/fix-agent-problems-in-the-retro.md, "The retro looks for repeats in old rules"): `rules-kit
rule-files` prints the RULE_FILES `.md` files of the sets the project reviews that no run has checked for the longest
(never checked first), `<path> | never checked` or `<path> | checked <date>`, then `rule files: <shown> of <all>`. Left
out: a file of type `technical` and one the set's `special editor` names. `--checked PATH ...` stamps files as checked
now, a worktree's path counting as the main checkout's; the stamps are `rules_checked` in the project's `state.json`,
`<set>/<path in the set>` -> ISO time, and a file that is gone is dropped.

Pick (docs/features/fix-agent-problems-in-the-retro.md, "Whole sessions are read for what could be better"):
`rules-kit pick` picks the sessions a `rules-kit:talk-reader` reads whole, by counts with no model. Window: the one of
`messages` (`message_since`). Candidates: the project's main transcripts changed in it with PICK_MIN_OWNER or more owner messages (as `messages`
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
`deep findings | F | landed L | rejected R` (the items of the reviewed sets with a `seen:` line carrying `| deep: ` or the place of a finding with it;
landed: status `fixed` or `worked`), the limit used, and `deep-cost: ~X% of the weekly limit over N runs, F findings, L
landed; every K runs`. X: the packets' tokens over WEEKLY_LIMIT_UNITS (the spend plugin's seed, a token as one unit: a floor,
the reader's own output and prompt not counted). `--every N --why TEXT [--saves PCT] [TEXTS]` sets DEEP_EVERY and adds a
`change:` line (source `retro`, «Глибокий розбір сесій тепер раз на N ретро») to the item DEEP_ITEM of RETRO_SET,
made with status `worked` when missing.

Spend table (point 8): `rules-kit spend-table` prints `spend-table | <project> | since <date> | ...`, then one row
`<source> | <tokens> | <share of the weekly limit> | <USD> | <note>` per source, the largest share first, unknown ones
last, then (with the store of records) `без повідомлення власника | ...` and `top | <source> | ~<share>`. Window:
`--days`, else since the last review (none: DUE_DAYS days). Sources: wakes and custom compacts, both in units from the
store (`retro_spend.py`, module doc; no store: «пробудження: невідомо», and the first message's prompt tokens of each
`context_move` session); hook context (per hook-added context attachment of the project's transcripts its chars times
the assistant messages after it, / CHARS_PER_TOKEN); the project's «Retro:» and «Docs:» sessions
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
import random  # noqa: F401  this and textwrap: for retro_samples.py, whose functions run on this module's names
import re
import secrets
import shlex
import shutil
import sqlite3
import subprocess
import sys
import textwrap  # noqa: F401
import time
import types
from collections import Counter, defaultdict, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the launcher runs this file with runpy, which adds nothing
import claude_benefits  # noqa: E402  the phone pushes about temporary Claude benefits
import claude_news  # noqa: E402  the daily check of the official Claude news sources, no model
import claude_path  # noqa: E402  the `claude` command (a copy of dev-kit's, no plugin imports another's code)
import fixes  # noqa: E402  the fix loop on the item files: expiry, cap, replay, check, revert, done list
import later_bugs  # noqa: E402  the bugs fixed after the task that made them was accepted, from git and the store
import folder_naming  # noqa: E402  the project's folder name and main checkout (a copy of dev-kit's `dev_kit_state`)
import packets  # noqa: E402  the parts with a sign and their packets for the part reader
import parts  # noqa: E402  a transcript split into parts by the skill, agent or hook at work
import rules_dir  # noqa: E402  the data folder and the one-time copy from dev-kit's retro folder
import session_titles  # noqa: E402  the new and the old session title prefixes
import report_page  # noqa: E402  the HTML of the `report`
import record_events  # noqa: E402  the problem lines for the store of records
import record_signs  # noqa: E402  the weak code spot and spend sign records of `rules-kit signals` (not the spend plugin's)
from autostart_stop import autostart_stopped  # noqa: E402  the owner's full stop
import slot_plugin  # noqa: E402  runs the paid-api slot's command (token spend), no import of its code
import subscriptions  # noqa: E402  the rule sets, their subscription files and who owns a file
import talk  # noqa: E402  the talk rules checked on every reply to the owner
import retro_analyse  # noqa: E402  stage: transcript counters, owner re-asks, Managers without a result, `lines`
import retro_items  # noqa: E402  stage: `items`, `done`, the due reasons, `add` and the item commands (fixed, sweep, ...)
import retro_messages  # noqa: E402  stage: mail letters, the `messages` batches and `message-finds`
import retro_talk  # noqa: E402  stage: `talk-scores`, `pick` and `deep-cost`
import retro_spend  # noqa: E402  stage: `spend-table` and the `report` of changes
import retro_samples  # noqa: E402  stage: the talks with helpers of `messages`, and `auto-picks`

# The stage modules hold code only: each of their functions is bound here to this module's names, so they call the
# shared helpers below and a test's patch of `retro.<name>` (today, spawn, WINDOWS, the lock waits) reaches them.
for _stage in (retro_analyse, retro_items, retro_messages, retro_talk, retro_spend, retro_samples):
    for _name, _value in vars(_stage).items():
        if _name.startswith("__") or isinstance(_value, types.ModuleType):
            continue
        if isinstance(_value, types.FunctionType):
            _bound = types.FunctionType(_value.__code__, globals(), _name, _value.__defaults__, _value.__closure__)
            _bound.__doc__, _bound.__kwdefaults__ = _value.__doc__, _value.__kwdefaults__
            _value = _bound
        globals()[_name] = _value
del _stage, _name, _value, _bound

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
KIND_ORDER = {fixes.DOCS_KIND: 0, fixes.REPEAT_KIND: 2}  # the order of `items`; any other kind: 1
RULE_FILES = 5  # `rule-files` gives this many, as many old docs as the weekly docs run takes
RULES_CHECKED = "rules_checked"  # project state: rule file -> when its last search for repeats was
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
REPORT_FROM = "report_from"  # project state: the start of the last offer's window (never offered: of the first one)
REPORT_TO = "report_to"  # project state: the end of the last offer's window, where the next one starts
REPORT_BUILT = "report_built"  # project state: the end of a report built before its offer was marked
SIGNALS_RUN = "signals_run"  # project state: when `rules-kit signals` last ran for the project
CRITICAL_FILE_END = "-critical.md"  # an `add --critical` file: every line in it is critical
CRITICAL_LABEL_CHARS = 100  # the first critical line's kind and title in the `critical` detail
REPORT_WEEK_DAYS = 7  # the report's window with no offer yet, and how old the last offer must be for `due` `report`
SPEND_SET_KINDS = ("experiment alarm", "experiment result")  # the spend plugin's kinds for `spend_set()` whatever cwd
CRITICAL_KINDS = ("experiment alarm", "move refusal")  # a finding of these kinds is critical (`due`: `critical`)
REPORT_RETRO_STATUSES = ("fixed", "worked", fixes.SETTLED)  # a `retro` change counts in the report while its item has one of these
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
NEEDLESS_KIND = "needless message"  # a needless message or a bad order between sessions (`message-finds`)
# The find kinds of `rules-kit:message-reader` (module doc, "Messages"): an owner kind becomes REASK_SIGN, a send kind
# NEEDLESS_KIND.
OWNER_FINDS = ("owner re-asks", "owner says wrong", "session re-asks", "session misread")  # old kinds, still parsed
# The level the reader gives every owner message (docs/features/fix-agent-problems-in-the-retro.md, "The worst conversation of each kind is read whole") and its score points.
LEVEL_POINTS = {"high": 3, "medium": 2, "low": 1, "hint": 0, "none": 0}
# The levels that are improvement signs (ibid. 8): the one place to add a new criterion; they cost no score points.
IMPROVEMENT_SIGNS = ("hint",)
OWNER_LEVELS = tuple(level for level in LEVEL_POINTS if level != "none")  # the levels that are finds
TALK_KINDS = ((session_titles.LEAD_PREFIXES, "L:"), (session_titles.MANAGER_PREFIXES, "M:"),
              (session_titles.DISCUSS_PREFIXES, "Discuss:"), (session_titles.DESIGN_PREFIXES, "Design:"),
              (session_titles.INTERACTION_PREFIXES, "Interaction:"),
              (session_titles.RETRO_PREFIXES, "Retro:"), (session_titles.DOCS_PREFIXES, "Docs:"))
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
TASK_PLACEHOLDERS = {"", "none", "-", "0"}  # registry tasks that name no task: never a repeat
NO_RESULT_SEEN ="no_result_seen"  # the project state key: the `stopped:<id>` and `repeat:<id>` marks already recorded
SIGNALS_SEEN = "signals_seen"  # the project state key: mark -> day of each `rules-kit signals` record already made
SIGNALS_DAYS = 3  # the default spend window of `signals`, and how often the watcher runs it
SIGNALS_KEEP_DAYS = 60  # a mark older than this is dropped (a weak code spot looks back only 30 days)
SPEND_STATS_TIMEOUT_S = 120  # the spend plugin's `stats` call of `signals`
WAITING_TOOLS = {"AskUserQuestion"}
SCRIPT_MIN_CHARS = 30  # shorter Bash commands (git status, ls) are not worth a script
DETAIL_CHARS = 160
CLAUDE_APP_KIND = "claude app"  # a finding about the Claude app itself, not about the session: routed to DEVKIT_NAME
NEWS_LINE = f" | {CLAUDE_APP_KIND} | news "  # in a finding line of the daily Claude news check (claude_news.py)
DEVKIT_NAME = "claudedevkit"  # the retro project (lower-case repository folder name) that gets every `claude app` line
MAIL_SHELLS = {"Bash", "PowerShell"}  # the tools a `dev-kit-sessions mail send` letter is sent with
MAIL_COMMAND = "mail send"  # in the call's command
LETTER_UNSEEN = "(the letter was sent, its text is not in the transcript)"  # never shown as an empty message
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
    the spend lines of this run together, a line per wasted session move."""
    found = [(f"weak:{spot['file']}@{spot['newest']}", [record_signs.weak_line(project.name, spot)])
             for spot in record_signs.weak_spots(project.root, now_utc())]
    stats = spend_stats(project, days)
    if stats is None:
        print("the paid-api slot's plugin gave no stats: no spend signs this time", file=sys.stderr)
    else:
        lines = record_signs.spend_lines(project.name, stats, days)
        if lines:
            found.append((f"spend:{today()}:{days:g}", lines))
    return found + move_records(project, days)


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
    rebuilt = defaultdict(set)  # (helper type, extension, opening shape) -> the sessions whose helper wrote it whole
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
                if found := [hit for hit in hits if hit["check"] == check]:
                    ref = refs[check]
                    line = (f"- {project} | {label} | talk {check} | {ref.set}: {talk.ref_text(ref)}: x{len(found)}; "
                            f"L{found[0]['line']}: {short(found[0]['excerpt'])}{talk.HINT_ONLY.get(check, '')}")
                    route_to(project, session, line, ref.set)
                    if check not in talk.HINT_ONLY:
                        record_talk(found, ref, name, session, result["times"])
        for command in result["bash"]:
            commands[command].add((project, session))
        if sub:
            for ext, opening in result.get("writes", ()):
                rebuilt[(sub[len("subagent"):].strip() or "subagent", ext, opening)].add((project, session))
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
        for (agent, ext, opening), sessions in sorted(rebuilt.items()):
            if len(sessions) >= SCRIPT_SESSIONS:  # the same helper builds the same kind of file again in each session
                line = (f"- {len({p for p, _ in sessions})} project(s) | {len(sessions)} sessions | rebuilt artifact | "
                        f"{agent} writes {ext} from scratch: {short(opening)}")
                out_lines.append(line)
                record_events.problem("rebuilt_artifact", f"rebuilt_artifact|{agent}|{ext}|{text_hash(opening)}",
                                      RECORD_SOURCE, place_kind="helper", place=agent,
                                      detail=f"{len(sessions)} sessions, {ext}")
                owners = {own_set(homes[pair]) for pair in sessions if homes[pair]}
                target = parts.plugin_of(agent)
                if target and target in registry.sets:  # a plugin's helper: its plugin's set fixes it
                    routed[target].append(line)
                elif len(owners) == 1 and all(homes[pair] for pair in sessions):
                    routed[next(iter(owners))].append(line)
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
        if devkit:  # the daily check of the official Claude news sources (claude_news.py): its changes, for the facts
            try:
                for line in claude_news.check(folder, day=day, out=out):
                    route_app(line)
            except Exception as error:  # never let the news check break the scan
                print(f"news check failed: {str(error)[:160]}", file=out)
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
    title = session_titles.bare(payload.get("session_title"))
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
    """Whether a session named `Retro: <project>` (a mark before the name aside) is in `claude agents --json` (live sessions only); None when the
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
    return any(isinstance(item, dict) and session_titles.bare(item.get("name")) == name for item in data)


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


def start_command(directory=None, out=None):
    """`rules-kit start`: the Lead starts its project's retro session now (module doc, "Start"). Exit 1 with the reason
    when a docs session may still run, a retro still runs, no `claude` command is found or the state stays locked."""
    out = out or sys.stdout
    if autostart_stopped():
        print("not started: the owner stopped everything automatic (dev-kit-autostart); not stamped, it stays due", file=out)
        return 1
    project = project_for(directory)
    if not project:
        return no_project(directory)
    folder = project_folder(project)
    if docs_may_run(project):
        print(f"not started: the docs session of {project.name} may still run; try again after it ends", file=out)
        return 1
    name = f"{RETRO_TITLE} {project.name}"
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
        if retro_session_alive(project):  # one that waited long for memory starts long after its stamp
            print(f"not started: a session «{name}» is open; close it first when it is done", file=out)
            return 1
        state["root"] = str(project.root)
        state["retro_started"] = now_utc().isoformat()
        save_project(folder, state)
        registry = load_registry(roots=[project.root])
        write_run_file(project, state, reviewed_sets(registry, project), registry)  # dev-kit's docs session reads it
    if os.environ.get(NO_START_ENV) == "1":
        print(f"not started: {NO_START_ENV}=1 (stamped)", file=out)
        return 0
    memory = slot_plugin.command("pc-memory")
    spawn(retro_command(claude, project, memory), cwd=str(project.root))
    print(f"started: {name}" + (" (or it waits for the PC's memory: pc-memory status)" if memory else ""), file=out)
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
        shown = [change for change in report_changes(names, report_window(state)) if change.interesting]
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
            mark_report(state)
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
            if not state.get(REPORT_OFFERED) and not state.get(REPORT_FROM):  # the first window keeps its start
                state[REPORT_FROM] = (now_utc() - datetime.timedelta(days=REPORT_WEEK_DAYS)).isoformat()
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
    asked_argument(command)
    command = sub.add_parser("docs-finding")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--file", help="the rule file of the finding")
    command.add_argument("--passage", default="", help="the passage, short")
    command.add_argument("--change", default="", help="the proposed change, plain")
    command.add_argument("--key", help="the item key (default: from the file and the passage)")
    command.add_argument("--from-item", dest="from_item", help="a docs item of the weekly run to move")
    command.add_argument("--repeat", action="store_true", help="a rule written twice, or two rules that disagree")
    command = sub.add_parser("rule-files")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--checked", metavar="PATH", nargs="+", action="extend", default=[],
                         help="rule files this run searched for repeats")
    sub.add_parser("benefits").add_argument("--plan", help="set the owner's Claude plan, e.g. \"Max 5x\"")
    command = sub.add_parser("news-copies")
    command.add_argument("--into", required=True)
    command = sub.add_parser("sweep")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command = sub.add_parser("link")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--flag", action="store_true", help="mark each stale handed item so it is listed once")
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
    text_arguments(command)
    describe_arguments(sub.add_parser("describe"))
    command = sub.add_parser("spend-table")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--days", type=float, help="the last N days (default: since the last review)")
    command = sub.add_parser("signals")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--days", type=float, default=SIGNALS_DAYS, help="the spend window in days")
    command = sub.add_parser("auto-picks")
    command.add_argument("--project", help="any folder of the project (default: the current folder)")
    command.add_argument("--days", type=float, help="the last N days (default: since the last review)")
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
    command.add_argument("--out", required=True, dest="out_path", help="the .html file to write")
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
    if args.command == "describe":
        return describe_command(args.item, {"change": args.change, "why": args.why, "asked": args.asked or None,
                                            **texts_of(args)}, args.set_name, args.at, args.project)
    if args.command == "revert":
        return revert_command(args.item, args.set_name, change=change_of(args), dry_run=args.dry_run)
    if args.command == "change":
        return change_command(args.project, args.files, args.commit, {**change_of(args), "asked": args.asked}, args.item,
                              args.set_name)
    if args.command == "news-copies":
        return claude_news.copy_into(retro_dir(), args.into)
    if args.command == "benefits":
        return claude_benefits.command(retro_dir(), args.plan)
    if args.command == "sweep":
        return sweep_command(args.project)
    if args.command == "link":
        return link_command(args.project, args.flag)
    if args.command == "docs-finding":
        return docs_finding_command(args.project, args.file, args.passage, args.change, args.key, args.from_item,
                                    repeat=args.repeat)
    if args.command == "rule-files":
        return rule_files_command(args.project, args.checked)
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
        return deep_cost_command(args.project, args.every, args.why, args.saves, texts=texts_of(args))
    if args.command == "spend-table":
        return spend_table_command(args.project, args.days)
    if args.command == "auto-picks":
        return auto_picks_command(args.project, args.days)
    return done(args.project, branch=args.branch)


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
