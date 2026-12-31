"""Keep the registry of the background task sessions (Managers) that a project lead session (the Lead) started, and show how
full their context is.

    dev-kit-sessions add --id <id> --name <name> --worktree <path> --task <file or text> [--parent <id>] [--predecessor <id>] [--owner]
                         [--task-id <plan file or BACKLOG id>] [--reason new|fresh|retro|docs|owner|other] [--estimate <min>]
    dev-kit-sessions end --id <id or 8+ char short id> [--status done|replaced|stopped] [--outcome accepted|redone|cancelled [--task-id <id>]]
    dev-kit-sessions archive --id <id or 8+ char short id> | --bridge <Remote Control id>
    dev-kit-sessions list
    dev-kit-sessions fill [--limit 0.33] [--window N] [--over-only]
    dev-kit-sessions others [--self <id>] [--json]
    dev-kit-sessions state [--id <id> ...]
    dev-kit-sessions answers [--id <id> ...]
    dev-kit-sessions watch [--id <id> ...] [--interval 60] [--max-minutes 120] [--stale-minutes 40]
    dev-kit-sessions check [--id <id> ...] [--stale-minutes 40] [--fill-limit 0.33]
    dev-kit-sessions mark --kind gone|finished|limited|stale|fill|restart|handoff|missed [--id <id>] --key <key>
    dev-kit-sessions estimate-basis [--project <folder or name>]
    dev-kit-sessions size --id <id> [--id <id> ...] [--wakes <state file>]
    dev-kit-sessions limited --id <id> [--id <id> ...]
    dev-kit-sessions stopped --id <id> [--id <id> ...]
    dev-kit-sessions turn --id <id> --evt <event id> [--push-text <text>]
    dev-kit-sessions restart request --version <V> [--clean] | ready [--version <V>] | status | clear
    dev-kit-sessions handoff save --file <name.md> [--go | --pause] | go | line | request | status | clear  [--session <id>]
    dev-kit-sessions handoff refuse --reason "<text>" [--session <id>]
    dev-kit-sessions rekey --old <session id> --new <session id>
    dev-kit-sessions unchanged [--self <id>]
    dev-kit-sessions now
    dev-kit-sessions fill --self [<id>] [--limit 0.33] [--window N] [--over-only]
    dev-kit-sessions release --from <V|older> --to <V> [--started <ISO time>] [--file <releases.json>]  (prints a `clean` line too)
    dev-kit-sessions quiet --id <session id> [--minutes 5]
    dev-kit-sessions ended --id <session id>
    dev-kit-sessions mail send --to <name> (--text <t> | --text-file <path> | --text -) [--wait <min> --why <reason> | --at-once] [--next <min>] [--self <id>]
    dev-kit-sessions mail read [--self <id>] | due | ids | done --ids <id,id> | talk --id <session id>
    dev-kit-sessions mail late [--wake-failed <epoch>] [--now <ISO time>] | late-mark --id <sender id> --key <key>
    dev-kit-sessions schedule due [--now <ISO time>] [--state <json file>] [--no-run] | word --file <transcript> --word <text> --after <ISO time>

The registry is `sessions.json` in the project state folder (see dev_kit_state.py; the same folder for all worktrees
of one repository). Ids (`--id`, `--parent`, `--predecessor`, `--self`) and the registry's ids are trimmed of spaces and
line ends (plugins/dev-kit/claude-facts.md, "`claude --bg` prints only a short id"). `add --predecessor` marks the replaced session `replaced`. `add --owner` marks a session the
owner started and the lead took over (the record gets `"owner": true`; the UserPromptSubmit hook
hooks/owner-session-note.py reads it). `add --task-id` (the plan file or BACKLOG id of the task) and `--reason` (a code:
new, fresh, retro, docs, owner, other; anything else exits 2) are stored in the record as `task_id` and `reason`; `--task`
stays free text. `end --outcome accepted|redone|cancelled` also appends the Lead's live `outcome` record (and, when not
accepted, the `problem` record `task_<outcome>`, as `dev-kit-records outcome`; the task id is `--task-id`, else the one
`add` stored). `add --estimate <min>` (the Lead's estimate of the task's work minutes) starts the session's report clock
(report_clock.py, `report-clock.json` next to the registry: the first ПРОГРЕС is due after 10 minutes of work) and
appends a live `estimate` record (source `lead`). With no `--estimate`, a Manager session (`M:`) takes the project's
`estimate-basis` median as its estimate (no data: no estimate, as before).

`estimate-basis` prints `estimate basis <project>: median ~N min of active work over K past Manager tasks`, or
`estimate basis <project>: no data (...)`: the median active time (own turns, helper runs and background runs, overlaps
counted once: the view `active_spans`) of the project's sessions titled `M:` (or the old `C:`) in the records store; the
seed of the Lead's first estimate.
`--project` here may follow the action; a folder counts as its main repository's name, anything else as a name. Exit 0.

Live records: the facts no file keeps are appended as one JSON line each to `live.jsonl` of the records store
(scripts/records/events.py; folder env RECORDS_DIR, else ~/.claude/records; nothing in a throwaway run: env
DEV_KIT_STATE_DIR set and no RECORDS_DIR). Kinds written here, source `sessions`: `registry` (every status change of
sessions.json: `add` with the `replaced` predecessor, the predecessor's own change to `replaced`, `end`, `rekey` with
`old_session`), `handoff` and `restart` (`save`, `go`, `request`, `ready`, `clear` of a marker that existed), `size_state`
(`size --wakes`: the offset before and after, tokens, the turn starts and units, per session); and `estimate` with
source `lead` (`add --estimate`) or `manager` (a ПРОГРЕС letter): session, name, minutes, reason (the words after
«виросло:»). No message text, no full command. A write that fails is ignored.

A session's transcript, wherever one is read by id: the `linkScanPath`
file of its background job (`<jobs>/*/state.json` whose `sessionId` or `resumeSessionId` is the id; jobs folder = env
DEV_KIT_JOBS_DIR, else ~/.claude/jobs; the newest such file when several jobs match) when that file exists, since a
`/clear` keeps the job and its `sessionId` but writes a new transcript file (plugins/dev-kit/claude-facts.md, "A resume
with `/clear` as its prompt clears the context and keeps the job and the Remote Control link"); else the newest
`<projects>/*/<id>.jsonl` (projects folder = env DEV_KIT_PROJECTS_DIR, else ~/.claude/projects). So the job's first
id and the new transcript's own id (the one `claude agents` shows as the sessionId after a /clear) both lead to the
live file. `fill` finds the transcript of every active record and
prints its context size: input + cache creation + cache read tokens of the last assistant message that has usage.
The window comes from the transcript's model (see `window_for`) unless `--window` is given. A line ends with OVER when the
percent reaches the limit. `--over-only` prints only the OVER rows (nothing else, not even "no active sessions"). Lines
of a side chain (`"isSidechain": true`, a subagent's) are not counted as the session's context.

`others` lists the live sessions of this repository (any worktree) other than the caller, for the overlap check
before a task starts. Source: `claude agents --json` (background sessions and running interactive ones, the desktop
Code tab included; env DEV_KIT_AGENTS_JSON names a file to read instead). The claude command is taken from PATH, else
from the usual install places (see `claude_candidates`), since a subagent's shell may lack the npm folder. The caller is `--self`, else env
CLAUDE_CODE_SESSION_ID. Lead sessions (name starts with `L:`, or the old `P:`) and the hook-started retro and docs
sessions (`Retro:`, `Docs:`, or the old `Ретро:`, `Документація:`) are left out: no owner started them and the lead
merges their work (the prefixes: `session_titles.py`). For each: name,
state, who started it (`lead` when the registry holds its id, else `owner`), branch, cwd, the first task messages
(owner or peer messages of its transcript, cut to TASK_CHARS) and the files it changed (the branch against the base
branch, plus uncommitted ones). Reads no code. Prints `no other sessions` when there are none.

`state` prints one line per active registry record (or per `--id`, full or 8+ char prefix): `name | id | working|
waiting|limited|finished|closed|gone | gist`. The gist is the tail (at most GIST_CHARS) of the last assistant text message of the
transcript, read from the end of the file. Status comes from `claude agents --json --all` (an entry matches a
registry id by `id`, `sessionId` or a sessionId prefix): `finished` when that last reply has a line that, trimmed and
without trailing punctuation, is one of FINISHED_MARKERS and no owner message came after it, and only for a record
added with `--owner` (a Manager never reports finished); else `gone` when no
matching entry has a `pid` (a session with none is closed, see `watch`), but `closed` (gist starting `no process,
the watcher may respawn it;`) while such a session, not an owner one, is still in the list and `check` has not yet seen it closed for
CLOSED_GRACE seconds (`check-closed.json`, read only): after a PC reboot the watcher brings it back meanwhile,
and a lead must not end it on `state` alone; `limited` when its transcript ends with
Claude Code's usage-limit notice (see `usage_limit`; the gist then starts with `resets <YYYY-MM-DD HH:MM>;`, local
time, or `resets unknown;`): the session list cannot tell it (plugins/dev-kit/claude-facts.md, "Other sessions
listed as `blocked` or `done` in `claude agents --json`");
`working` when the status is busy (not when only a server or a wait for the owner runs, agent_busy); else `waiting`. Exit 3 when the list cannot be read.

`answers` shows, per active registry record (or per `--id`, as in `state`), what the owner wrote in that session
since its last question or report to a peer: the owner's own messages (peer messages left out) after the session's
last SendMessage call (or Bash/PowerShell `mail send` call whose result starts with the `mail sent | ` echo), oldest first, each cut to ANSWER_CHARS, then the gist of the session's last text after them.
Head line: `name | id | after report <YYYY-MM-DD HH:MM> | N owner messages` (local time); a session that never
called SendMessage (an owner session taken over) shows its last ANSWER_FALLBACK owner messages instead. The lead
reads it before it asks the owner about a session or writes its status, so it never asks what the owner already
answered there. Exit 3 when the list cannot be read.

`watch` waits in silence while the watched sessions live and exits with one line when one is gone, finished (the
last reply has the finished marker, see `state`), limited (stopped on the usage limit, see `state`) or stale (waiting
`--stale-minutes` since its last reply), so a caller that
runs it in the background wakes only then. Watched: the `--id` sessions (full or 8+ char short ids), else the
registry's active records, read again each round (a Manager added later is watched too; one ended with `end` is not).
Every `--interval` seconds it reads `claude agents --json --all`: a session is live while an entry with its id has a
`pid`; one with no `pid` is not live. A session not in the list is gone at once. An entry in the list with no
`pid`, whatever its state (done, stopped and blocked all occur: plugins/dev-kit/claude-facts.md, "Claude closes an
idle background session after 8 h of waiting, 1 h without Remote Control" and "A low-memory spell closes idle background sessions"), is reported gone only after it stayed without a `pid` for CLOSED_GRACE seconds (300, counted by the
watcher across rounds; a `pid` again clears it), so the watcher can bring it back with `claude respawn`
first. Lines and exit codes:
`gone: <name> | <id> | <state or 'not in the session list'>` (one per gone session) and
`finished: <name> | <id>` (one per finished session, also one that is gone) and `limited: <name> | <id> | resets
<time or unknown>` (one per live session that stopped on the usage limit, see `state`; each stop is reported once:
LIMITS in the state folder keeps the stop already reported, so the re-armed watcher stays quiet until the session
goes on and stops again) and `stale: <name> | <id> | waiting <N> min` (one per live session in `waiting` whose last
assistant entry, see `wait_started`, began long enough ago that a push is due by `push_schedule.py`: for a
Manager `--stale-minutes` (default 40), then 5 hours after, then about daily; for a `Discuss:`, `Design:` or `Interaction:`
session (which pushes itself) 5 hours, then daily; each push is reported once, key `<wait start>` for the first and
`<wait start>#s<n>` for the n-th, for the lead to push; the line of a paused talk whose own push waits (self_push.py
`pause_push`) ends with ` | push: <the text to push>`, here and in the detail of `check`, and that push counts as sent; the
schedule moves a push off the night hours (23:00-08:00 local) by itself; each wait is reported once:
STALE in the state folder keeps the wait start already reported, so the re-armed watcher stays quiet until the
session answers again and a new wait passes the threshold; the lead decides whether the wait is on the owner and
pushes a reminder, since the cache of a waiting session runs out: plugins/dev-kit/claude-facts.md, "A main session's prompt cache lives about one hour") exit 0; `time limit: <N> min,
all alive` exit 4 (re-arm it); `nothing to watch` exit 5 (on the first round, or at the time limit when the registry
has emptied meanwhile: a watcher whose last Manager ended keeps quiet); `already watching: pid <N>` exit 6 (in registry
mode one watcher per project runs: a lock file in the state folder with a heartbeat; a new watcher waits until the
heartbeat moves, then exits 6, or until it is stale after 3 intervals, then takes the lock of the killed watcher;
a lock whose pid is not a live process is taken at once);
the registry or the session list unreadable WATCH_FAILURES rounds in a row: exit 3; `restart requested: <V>` exit 7
(each round, before the other checks and also on the first round with nothing to watch, only once per request:
`restart.json` holds an open request that is neither ready nor notified yet; the exit sets `"notified"`, so the
re-armed watcher stays quiet, see the next paragraph).

`check` is one round of `watch` for the watcher (no lead keeps a watcher any more): it reads the session list
once and prints one line per event not delivered yet, `<kind> | <name> | <id> | <detail> | <key>`, nothing when there is
none; exit 0, exit 3 when the session list cannot be read, no lock. Watched: the `--id` sessions, else the registry's
active records. Kinds (detection is the same code as `watch`): `gone` (detail = state; key = the timestamp of the
last transcript entry, or `none`, so a session that came back and went again reports again; the CLOSED_GRACE of a
closed session works across calls: `check-closed.json` next to the registry keeps the epoch each closed session was
first seen, moved on while the owner's full stop stands (autostart.py); besides it `check` writes the size in a `fill` mark (fill_due) and the registry, for follow_jobs and for the Remote Control ids
fill_bridges stores; a call with `--id` keeps the clocks of the other ids); `finished` (owner
sessions; key = timestamp of the last assistant reply); `limited` (detail `resets <time or unknown>`; key = the limit
key; delivered when LIMITS holds it); `stale` (detail `waiting <N> min`; key = wait start, `#s<n>` added for the n-th push; delivered when STALE holds
it); `fill` (an active registry record that is not an owner session and whose context reaches `--fill-limit` of its
window; detail like `65% of 1000000`; key `fill`; again once it grew by FILL_GROW of the window since the last one
taken, or passed the limit anew after a compaction, see fill_due); `restart` (an open, not ready, not notified
request of `restart.json`: `restart | - | - | <version> | <version>`; the detail reads `<version> clean` for a clean request); `handoff` (a saved handoff that was asked for
with `handoff request`, is not `go` and not notified: `handoff | - | - | <file> | <file>`); `missed` (an active
non-owner record whose report clock ran out: `missed | <name> | <id> | no report for N min of work (last estimate ~M min), no activity
| <due key>`; key = `start:<add time>` or the id of the last ПРОГРЕС letter, `#m<n>` added for the n-th miss of the same
silence; delivered when `delivered.json` holds it; a session that shows activity, see shows_activity, is reported only at
the third miss in a row); `held` (a live session that has stood on Claude Code's permission prompt, its own or a helper's, for
held_prompt.TELL_SEC: `held | <name> | <id> | <N> min, approve Bash: <command> | <start>`; it is neither stale nor missed
meanwhile). For `missed`, `check` runs each clock down by the time its session
worked since the last call (session_works: a busy turn, or idle on its own background run or helper with no ПИТАННЯ,
ЗАСТРЯГ or ЧЕКАЮ sent last; not while gone, finished, limited or with a saved handoff marker), arms a marked clock again
and drops the clocks of records no longer active: so it writes `report-clock.json`. `check` never writes LIMITS,
STALE, the restart file, the handoff file or the delivered marks, save the size in a `fill` mark, which it lowers after a compaction. `mark --kind K [--id X] --key KEY` records the
delivery after the caller got the message: limited writes LIMITS and stale writes STALE (the same files `watch` keeps),
restart sets `notified` on the open request when its version is KEY (else prints `not marked restart - ...`, exit 0),
handoff sets `notified` on the saved handoff when its file is KEY (else `not marked handoff - ...`, exit 0), gone,
finished, fill, missed and held write `delivered.json` next to the registry (`{id: {kind: key}}`; for fill `fill:<tokens now>`; ids of ended records are dropped);
it prints `marked <kind> <id>` (`marked restart -`, `marked handoff -`). `check` leaves out what is marked.

`size --id <full session id> ...` prints `<id> | <tokens> | <window> | <model>` for each id that has a transcript (the
tokens as `fill`; 0 and the default window when it has no usage; at the end ` | limit=0.4` when the chat past the plain limit has the
higher one, see fill_limit), no registry and no session list. With `--wakes
<state file>` (json id -> byte offset in the transcript) it reads each transcript from the stored offset and appends
` | owner=N peer=N notify=N | units=U`: the turn starts since (owner: a user entry with text and no `origin`, or a
human one; peer: `origin.kind` peer; notify: any other user entry with text, a task notification or a meta note) and the
units (the paid-api slot's command `units`, run as a process, each message id once; 0 when no plugin fills it) of the new assistant entries; the offsets are saved to the file, and the
first call for an id stores the end and counts nothing.

`limited` prints `<id> | <resets> | <key>` for each `--id` (a full session id) whose transcript ends with the
usage-limit notice, nothing for the others; it reads transcripts only, no session list and no project state (the
watcher calls it once per round with the live leads and task sessions). Exit 0.

`stopped` prints `<id> | <key> | <epoch seconds of the notice> | <error text>` for each `--id` (a full session id) whose
transcript ends with an error notice other than the usage limit (an API error, a compact that keeps refilling), nothing
for the others; the text is one line of at most STOP_TEXT_CHARS, the time is 0 when the notice has none. With `--started
<id>=<epoch seconds its process began>` it also prints `<id> | cut-<epoch> | <that epoch> | cut: <turn|background|restart>`
for a session whose earlier process ended and left work undone (`cut_by_exit`); `--asked <id>=<epoch>`: it was asked then
to stop for a restart of the PC. `turn` prints
one line for the message with `[EVT-<event id>]` in the session `--id`: `<taken> | <pushed> | <error key or ->`. taken:
`yes` when the message is in the transcript (a queued message not yet given to the session is not); pushed: `yes` when
after it the session called PushNotification and that call has a result (with `--push-text` only a call made before the
next peer or owner message, or a later one with that text, runs of whitespace read as one space); the error key (`limit`
for the usage limit) when the transcript now ends with a stop notice after the message. Both read transcripts only, as `limited`. Exit 0.

`restart` is the file handshake for a lead's restart on a new dev-kit version (the watcher does the restart).
`restart.json` in the project state folder holds `{"version": V, "asked": <epoch>, "ready": <epoch>, "notified":
<epoch>, "clean": true}`; the last four keys are optional. The lead itself runs `ready --version V` when it sees a newer version
than its own and is at a safe point; `restart-leads.ps1 -Ask` writes a request for a busy lead with `request
--version V`. `request --version V` writes `{"version", "asked"}` (a request for another version replaces the old
one, the same version keeps it, ready and notified marks included); `--clean` adds `"clean": true`: the release
needs a clean context (see `release`), so the lead answers with `handoff save` and `handoff go` instead of `ready`
(a request that is already open for V keeps its own mark, `--clean` or not); `ready` marks the open request ready (exit 1
and a message when none is open); `ready --version V` needs no request: it creates one that is ready, or marks
the open one ready when it is for V (one for another version is replaced); `status` prints `none`, `asked <V>
<seconds>` or `ready <V> <seconds>` (the seconds since the request was asked or marked ready), with ` clean` after
the seconds for a clean request; `clear` removes the
file (fine when absent). A ready, notified or absent request does not stop `watch`.

`fill --self [<id>]` reports the caller's own context instead of the registry rows (the id defaults to env
CLAUDE_CODE_SESSION_ID; none: stderr, exit 1; the registry is not read): `self | <id> | N tokens | window W | P%` (with
OVER at the limit) or `self | <id> | no transcript`; `--over-only` prints only the OVER line.

`handoff` is the file handshake for a full lead (the watcher moves it to a fresh context that loads the
handoff file; works with an unreadable registry). `handoff.json` next to the registry holds `{"file": NAME, "saved":
<epoch>, "go": bool, "go_at": <epoch>, "asked": <epoch>, "notified": <epoch>}`; the last three keys are optional.
`save --file NAME [--go]` writes it (NAME is a bare file name ending in .md of letters, digits, dot, underscore,
hyphen, starting with a letter or digit, else exit 1; `--go` sets `go_at` to now; a re-save keeps `go`, `go_at`,
`asked` and `notified`: the request is about the move, not the file); `go` sets `go` and `go_at` to now (the lead
wrote its 30-second warning just before; exit 1 when nothing is saved); `request` (the watcher, for a lead that is not
quiet) sets `asked` and prints `handoff asked: NAME`, or `handoff already asked: NAME` when it was set before (exit 1
when nothing is saved); `status` prints `none`, `saved NAME <seconds>` (since the save) or `go NAME <seconds>` (since
`go_at`, else since the save); `clear` removes the file (fine when absent). `line` prints the line a lead warns the owner with
right before its `go`, with the size of its own context now, in Ukrainian and under it in English; it reads no marker.
`save --pause` (the watcher's idle ask) leaves the session paused until its next message (compact_pause.py): the marker gets
`"go": false, "paused": true, "paused_at": <epoch>, "session": <env CLAUDE_CODE_SESSION_ID>`, and the command prints the
text the session ends with: the pause line, above it the count line while a question to the owner is open
(`title_count.open_line`). With no such env, or with the file `compact-pause-off` in the state root, it acts as `--go`.
`status` prints `paused NAME <seconds>` (since `paused_at`); `go` on a paused marker wakes it as a message does; a save
with no `--pause` ends the pause.

`handoff ready|stopping --id <session id>` is the Watcher's look right before it stops a session to move it
(compact_talk.py): `wait <seconds> unanswered` (his last message has no answer yet), `wait 0 ended` (only with `--by-watcher`, the go answers an ask of the Watcher and is not the owner's own compact: the talk is at its end, compact_talk.ended: the marker and the `fill` mark are removed, no move comes), `wait <seconds> reading` (he reads the
reply), else `ready`; `stopping --name N` then also turns the marker into a woken one, so a message that comes during the move
is held and answered in the new chat; `--force` skips the look. `unstop` takes that back (`unstopped`; `held` when a message
is held already: the marker stays and the move goes on). `carry --id I --since <epoch> [--cut]` prints what was said
after the go, or after the handoff file was written when that is earlier, for the load prompt (nothing: no output).

`handoff ... --session <id>` is the same handshake for a registry session (a Manager, a `Discuss:` session), which the
watcher moves to a fresh context when it has been idle about 50 minutes (the watcher asks it; docs/features/catch-wasted-work.md):
the marker is `handoff-<id>.json` in the same state folder, the same fields; without `--session` everything is as above
(the lead's `handoff.json`). The id is the session's own id, a full id of letters, digits and hyphens (else exit 1); `save` exits 1
when no running session of the list has it (an unreadable list only warns). The
watcher reads the marker under the registry id and under the id its session list shows. `request` and `go` work too.

`handoff refuse --reason "<text>" [--session <id>]` is a session's refusal to move: only for a move that would lose work or
a decision the handoff cannot carry. It appends `{"time", "session", "name", "reason"}` to `refusals.jsonl` in the state
folder (name: the registry record of `--session`, else `L: <repository folder name>` for a lead) and reports it as
critical to the retro by running the retro slot's command as a process (slot_plugin.py: `add --set <the watcher slot's
plugin> --critical --from <name> --text "move refusal | <name>: <reason>"`); a failure of that report prints a warning on stderr and never fails the
command. When `refusals.jsonl` already holds a refusal of the same session (and name) from the last REFUSAL_REPEAT_HOURS
(12) hours, the line is still appended but the retro is not told again. An empty reason is refused (exit 2). The reason
is one line (white space folded).

`now` prints the owner's local time HH:MM, the time a Lead writes in brackets after its message's first title
(«**Статуси сесій:** на 14:05»); `unchanged` later names that same time (unchanged_line.py).
`unchanged [--self <id>]` prints the Lead's forced-output line (the owner's local time; unchanged_line.py): while the
question window the Lead showed last waits, that window's count line with its message's time, «**Чекаю на тебе (6!):** ...
(з HH:MM)» (the old «**Чекаю на тебе:** відповідь на N питання (з HH:MM)» for a window with no count line); else «**Без змін:** з HH:MM»
with the time of its last real message, or «**Без змін:**» when the transcript holds no real message yet. A message
opening with «**Готово:**», «**Не вийшло:**» or «**Відповідь:**» with no window ends the wait; with 4 or more messages
after the window's message it prints that window again in full, its title time now. It prints the look of chat text: the count
line with its dot, the no-change line in grey (agent-kit's `scripts/question_count.py`).
The id defaults to env CLAUDE_CODE_SESSION_ID (none: stderr, exit 1); no transcript: «**Без змін:**». The Lead writes
exactly what it prints (dev-kit:project-lead, "Message templates"). The registry is not read.

`add`, `check` (for each active record without one or with an old one) and `end` store the session's Remote Control
session id (`bridge`:
the `bridgeSessionId` of its newest job state, else the newest `remote_session_change` url in its transcript) in the
record, since `claude rm` deletes the job folder; `add --predecessor` stores the replaced record's too. A new id (a
respawn, a move) keeps the earlier ones in `bridges`. `archive --id` (run after `claude rm`) archives every Remote Control
session the session had (the record's ids, its jobs' and its transcript's, and each entry of the app's list,
GET /v1/code/sessions?limit=100, with its exact title, created since it began, disconnected and held by no other session)
so the closed session leaves no line in the app's list. It also takes a throwaway session with no record, stopped and
before its `claude rm` (else exit 1); a session just stopped may show as connected for a while, so it waits up to 90 s
(env DEV_KIT_DISCONNECT_WAIT_SEC, tests). `archive --bridge <id>` archives one id with no record (a test `claude remote-control` server's session,
its `bridgeSessionId` in `~/.claude/sessions/<pid>.json`). Per id: GET /v1/code/sessions/<bridge>, and when its status is not
"archived", POST .../archive with {} and read the status back (plugins/dev-kit/claude-facts.md, "A background job
retired by Claude and then removed with `claude rm` keeps its Remote Control session active"). Auth: the owner's Claude
login (~/.claude/.credentials.json, or env DEV_KIT_CREDENTIALS_FILE); base URL env DEV_KIT_SESSIONS_API (tests). One
line per id: `ARCHIVED`, `ARCHIVE-OK` (already archived), `ARCHIVE-FAILED`, `ARCHIVE-REFUSED`, `ARCHIVE-KEPT` (still connected; exit 1) or `ARCHIVE-SKIP` (exit 4: no id in the record, the job or the transcript, so the session may
stay in the app's list).

`rekey --old <session id> --new <session id>` gives the registry record of the old id (full, or 8+ char short id as in
`end`) the new id, keeping every other field: a `/clear` resume gives the background job a new session id (plugins/dev-kit/claude-facts.md,
"A resume with `/clear` as its prompt clears the context and keeps the job and the Remote Control link"), which the
watcher writes into the registry after a move. Exit 1 when the old id is not registered or the new id belongs to another
record; the same id twice changes nothing.

A record also keeps `job`, the 8-char short id of its background job (`add` takes it from the job state; `check`, `state`
and `watch` fill it in for an older record while its id still finds the job). The job's short id is stable; its session
id is not, and after two changes neither id the job state keeps is the record's. So `check`, `state` and `watch` first
carry every active record whose id finds no entry of its job, while the session list shows the job under another
session id, to that id (as `rekey`, with the live `registry` record `reason: job`): a moved or refreshed Manager is not
reported gone, and the watcher can still respawn a closed one (see `follow_jobs`).

`release` tells the watcher whether a lead that runs an older plugin must restart the same day. The release
marks are `releases.json` in the dev-kit plugin folder; `--file` names another plugin's own file (the watcher asks
once per changed plugin the lead loads): a JSON object, version -> `{"kind":
"critical"|"routine", "date": "YYYY-MM-DD" (local date of the release), "reason": one line}`; the agent that bumps the
version adds its entry in the same commit. It prints `critical <version>: <reason>` for the newest critical entry
with `--from` < version <= `--to` (versions compared as dotted numbers), else `routine`. `--from older` (or any
`--from` that is not a version: the watcher does not know the version the process started on) counts a critical
entry with version <= `--to` whose date is on or after the local date of `--started` (the process start, ISO time);
with no `--started` as well nothing is known about the start, so it prints `routine`. An entry may also hold
`"clean": true` (missing or false: not clean; any other value counts as not clean, with a warning): the release renames
or changes something a running lead holds in its context, so the lead restarts with a clean context. When any entry
in the same range as above (any kind) is clean, a second line `clean` follows the kind line. A missing file counts as
routine; a file or an entry that is not as above counts as routine with a one-line warning on stderr (an entry: that
entry only). Exit 0 always.

`quiet --id <session id>` tells whether a lead's chat is quiet enough for a silent restart (transcript only, no
registry, no session list). It prints `active no transcript` when the session has none; `active owner <N>s ago` when
the owner's own last message (a user entry with text, no `origin` or a human one, not a meta note, side chain, tool
result or peer message) is less than `--minutes` old (default QUIET_MINUTES); `active open question` when the
session's last main-chain assistant text came after the owner's last message and asks a question: its last non-empty
line, with trailing emphasis marks and spaces removed, ends with `?` or with `?` and one bracketed part (the
example of the owner's question form); trailing recommendation lines (RECOMMENDATION_LINE: `(бо ...)`,
`(раджу так, бо ...)`, the old `Рекомендую:`, `Recommend:`, `немає рекомендації`, `no recommendation`, list marks allowed) are skipped first, since a question
always ends with one; else `quiet`. At most ANSWER_ENTRIES entries are read back from the end. Exit 0.

`ended --id <session id>` tells from the last reply whether a talk is at its end (compact_talk.ended): `asked` (its one open
question is whether it ends), `closed` (over, or a Manager's whole work handed in), else `open` (an unreadable transcript too).
`fill` marks no such session OVER and `check` prints no `fill` line for it. Exit 0.

The project of a command (`project_of`): `--project`; without it, for `handoff` and `mail` the folder the session list
gives for the session (`--session`, `--self`, else env CLAUDE_CODE_SESSION_ID; a repository before a plain folder), else the current folder when it is in a
git repository; for the other commands the current folder first, then the session's. The user's Claude folder (env
CLAUDE_CONFIG_DIR, else ~/.claude, a repository of its own) and any folder inside it is never a project: no watcher reads
its state folder. With no project told, a command that writes project state, and `mail read`, exit 1 (`mail send`:
below); the read-only ones go on with the folder given.

`mail` is the session mailbox (session_mailbox.py; docs/tech/project-lead.md, "Mailbox"): letters live in `mail/<receiver
session id>/` of the state folder of the receiver's project (`receiver_store`: the sender's project when its registry has the
receiver, else the project of the folder the session list gives for the receiver; exit 2 when it cannot be told or two
projects have a receiver of that name), and every `mail` call first deletes done letters older than 14 days. `send`
checks the form as the SendMessage hook does (message_kinds.py; exit 2 also for a `--wait`/`--why` missing on ПИТАННЯ or
ЗАСТРЯГ or given on another kind, a wait under 1 minute, a receiver with no live entry in the session list, a list or
registry that cannot be read), then exits 3 with «send this with SendMessage: <why>» for a direct kind, a
`<KIND> терміново - ` letter, a letter passing the owner's ask or a receiver the watcher cannot wake (not a lead title,
not an active non-owner registry record); with `--at-once` (a sender whose SendMessage cannot reach the receiver, such as
a scheduled task session; no `--wait`/`--why` with it) only the last of these is refused and the letter is stored with
wait 0, so it comes at once; else it stores the letter and prints `mail sent | to=<name> | id=<letter id> | kind=<KIND> | wait=<min or ->`
and the text. The sender is `--self`, else env CLAUDE_CODE_SESSION_ID, named from the session list. A `ПРОГРЕС` letter
must give its time left (`лишилось ~N хв` or `~N год`, else exit 2); `--next <min>` (at least 10, ПРОГРЕС only) stretches
the next due over a long background wait. It sets the sender's report clock (its active registry record: by id, else by
name) to max(10 min, 30% of the time left, `--next`) of work and prints `next report due after ~N min of work` after the
text (or `no report clock: ...` for a sender outside the registry); a time left of 1.5 times the previous estimate or
more, or a text with «виросло:», stores the letter with wait 0 (`wait=0`), so a talk does not hold it. Each one appends a
live `estimate` record (source `manager`, minutes, reason = the words after «виросло:»). `read` prints the
caller's letters whole and moves them to done (`no letters` when none). `due` first moves the letters of a receiver id
that is no longer live to the one live lead or registry session of the same name, then prints one JSON line
`{"to", "to_id", "ids", "text"}` per live receiver with no saved handoff marker (a ГОТОВО whose plain case a script accepts is staged by `send` and comes only with the
result: acceptance.py, `due` starts it, `accept --letter` does it) whose letters are due (no talk, or a
short or expired wait, or a ГОТОВО, which a talk never holds), then, when a letter is still held, one line
`next-due <epoch seconds>`: the earliest time a held letter's wait runs out or the talk ends (a talk on an owner
message with no reply yet: TALK_AFTER_REPLY seconds from now), for the watcher's 5-second look. `ids` prints every
waiting letter id; `done --ids` moves letters to done; `talk --id` prints `talk` or `free`. `late` looks at the newest
ГОТОВО letter (waiting or done) of each active registry session sent at least LATE_MIN (5) minutes ago and prints one
JSON line `{"to", "to_id", "key", "text"}` per sender whose reason key `<letter id>|<reason>` differs from the one
`mail-late.json` keeps; text = LATE_HEAD + the reason line (session_mailbox.late_reason: `down` when `--wake-failed`
is given, `owner` when the Lead's running turn answers an owner message, `busy` when it runs and the letter is unread,
else `unknown`); `merged` (the sender's last commit before the letter is on main: a part of a task that goes on) and
`answered` (the Lead sent that sender a ВКАЗІВКА after the letter) print nothing and are recorded at once. Senders no longer active are dropped from the file. `late-mark` records a key after the watcher delivered its
line. Exit 0 unless named above.

`schedule` is the scheduled wakes (scheduled_wakes.py; docs/features/scheduled-wakes.md), needs no registry. `due` reads the
`## schedule` section of `<--project>/.claude/dev-kit.md` and prints one line per due item: `wake | <session> | <slot> | <wake
text>` (the newest slot never woken, also one missed while the PC was off) and `check | <session> | <slot> | <word> | <wake
time>` (a woken slot whose check delay passed) and `unwoken | <session> | <slot>` (a slot of the state never woken whose
check delay passed from the slot time or its `created`), then one `move | <session> | yes|no` per session (yes: the
watcher may send it the idle move; no while a slot of it is not woken or checked yet, or starts within 30 min). `--state` is the json file {"<session>|<slot>": {"woke": ISO,
"checked": bool, "created": ISO}} the caller keeps; `--now` is for tests. An `every` line runs its script here
(scheduled_scripts.py): a `wake` line when it printed something, `failed | <session> | <slot> | <reason>` while it fails;
`--no-run` runs none. A bad line is reported on stderr and skipped. `word` prints `found` (exit 0) or
`missing` (exit 1): the assistant wrote the word in the transcript at or after the wake time (no model call).

Exit code: 0 done (fill too, whatever the transcripts), 1 unknown or duplicate id (restart: `ready` with no
request), 2 registry unreadable, 3 the session list could not be read.
"""
import argparse
import contextlib
import importlib.util
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dev_kit_state  # noqa: E402
import session_mailbox as mailbox  # noqa: E402  the session mailbox (`mail`)
import held_prompt  # noqa: E402
import standing_runs  # noqa: E402  the background commands that are no work
import message_kinds  # noqa: E402  the message form shared with hooks/message-form.py
import autostart  # noqa: E402  the owner's full stop
import compact_talk  # noqa: E402  the compact in a talk: its notice, gate and carry-over
import compact_pause  # noqa: E402  the pause after an idle handoff (`handoff save --pause`)
import slot_plugin  # noqa: E402  the plugins that fill the retro, paid-api and watcher slots
import scheduled_wakes  # noqa: E402  the scheduled wakes (`schedule`)
import acceptance  # noqa: E402  a script accepts a Manager's finished work
import scheduled_scripts  # noqa: E402  the script lines of the schedule
import push_schedule  # noqa: E402  when a waiting session is pushed
import report_clock  # noqa: E402  the due time of a Manager's next progress report
from release_marks import RELEASES, local_day, read_releases, version_key  # noqa: E402
from session_transcripts import (CHUNK, assistant_text, complete_end, counts_as_end, cut_by_exit, delivers,  # noqa: E402,F401
                                 is_error_notice, is_limit_notice, is_task_notification, last_counted, last_reply,
                                 last_reply_timestamp, last_timestamp, last_usage, message_text, notice_key, reload_size,
                                 read_new_lines, tail_entries, turn_kind)
import session_titles  # noqa: E402  the new and the old session title prefixes
import unchanged_line  # noqa: E402  the forced line «**Без змін:** з HH:MM» or «**Чекаю на тебе:** ...»

REGISTRY = "sessions.json"
START_REASONS = ("new", "fresh", "retro", "docs", "owner", "other")  # why `add` started a session (the reason code)
OUTCOMES = ("accepted", "redone", "cancelled")  # a task's outcome (`end --outcome`)
RESTART = "restart.json"
HANDOFF = "handoff.json"
HANDOFF_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\.md")  # a bare file name: the watcher puts it on a command line
SESSION_ID = re.compile(r"[0-9A-Za-z-]+")  # a session id: part of a marker file name and of a command line
SHORT_ID = re.compile(r"[0-9a-f]{8}")  # the short id `claude --bg` prints
REFUSALS = "refusals.jsonl"  # the move refusals of the state folder (`handoff refuse`)
RETRO_TIMEOUT = 60  # seconds the report of a refusal to the retro slot's command may take
REFUSAL_REPEAT_HOURS = 12  # a session refusing again within this is logged but not reported to the retro again
PROJECTS_ENV = "DEV_KIT_PROJECTS_DIR"
JOBS_ENV = "DEV_KIT_JOBS_DIR"
DEFAULT_WINDOW = 200000
NATIVE_1M_WINDOW = 1000000
AGENTS_ENV = "DEV_KIT_AGENTS_JSON"
# Sessions no owner started, so `others` leaves them out: the lead, the background retro session the retro slot's
# plugin starts from its SessionStart hook and the docs session the dev-kit SessionStart hook starts
# (dev-kit:maintain-project-docs); each with its old prefix too.
SKIPPED_PREFIXES = session_titles.LEAD_PREFIXES + session_titles.RETRO_PREFIXES + session_titles.DOCS_PREFIXES
TASK_MESSAGES = 2
TASK_CHARS = 700
FILES_SHOWN = 40
WATCH_LOCK = "watch.lock"
WATCH_FAILURES = 5
ID_KEYS = ("id", "parent", "predecessor")
LIMITS = "limits.json"
STALE = "stale.json"
STALE_KEEP_DAYS = 7
CLOSED = "check-closed.json"  # id -> epoch when `check` first saw the session closed (the grace spans calls)
DELIVERED = "delivered.json"  # id -> {kind: key} of the gone, finished and fill events already delivered
FILL_LIMIT = 0.33  # a third of the window: past it a long session costs more than a fresh one (owner, 2026-11-23)
# A chat whose reload after a move is heavy gets more room: at a third it was moved again after some 40 calls, at no smaller cost
# (docs/findings/custom-compact-payback.md, a trial since 2026-12-31).
HEAVY_LIMIT, HEAVY_CALLS, HEAVY_TOKENS = 0.40, 20, 200_000
FILL_GROW = 0.10  # a session told of its fill is told again after this much more of the window ($FillGrow of the watcher)
MARK_KINDS = ("gone", "finished", "limited", "stale", "fill", "restart", "handoff", "missed", "held")
NOT_WORKING_KINDS = ("ПИТАННЯ", "ЗАСТРЯГ", "ЧЕКАЮ", "ГОТОВО")  # the last message sent was one of these: an idle wait is
# not work (after ГОТОВО the Manager waits on the merge or a review, IDEAS.md «no `missed` line for a done Manager»)
ACTIVE_S = 600  # a session with an own or a helper's transcript entry younger than this shows activity (`missed`)
NEW_GRACE = 120  # seconds a just-registered session missing from the list stays unreported: the list may predate it
CLOSED_GRACE = 300  # seconds a session with no pid stays unreported: the watcher may bring it back meanwhile
# A reply line (trimmed, emphasis marks and trailing punctuation removed, case ignored) that says the session is done.
# The new line in the one template of service lines «**Готово:** роботу завершено» (bold marks dropped before the
# compare), and the old bare «Роботу завершено» of earlier transcripts.
FINISHED_MARKERS = ("Готово: роботу завершено", "Done: work finished", "Роботу завершено", "Work finished")
GIST_CHARS = 120
STOP_TEXT_CHARS = 80  # the error text in a line of `stopped`
ANSWER_CHARS = 400  # an owner message in `answers` is cut to this
ANSWER_FALLBACK = 3  # owner messages `answers` shows for a session that never sent a SendMessage
ANSWER_SCAN = 50  # owner messages read back while looking for that SendMessage
ANSWER_ENTRIES = 2000  # transcript entries read back at most (a long Manager transcript is not read whole)
SUBAGENT_ID = re.compile(r"^a?[0-9a-f]{16,}$")  # a SendMessage `to` that names a subagent, not a session
QUIET_MINUTES = 5  # the owner wrote to the lead less than this ago: not quiet (owner's rule, 2026-11-23)
# A line that follows the owner's question in the reply format (the question's recommendation), list marks allowed.
# An advice line: the new «(бо ...)», «(раджу так, бо ...)» under a question, or the old «Рекомендую: ...».
RECOMMENDATION_LINE = re.compile(r"^[-*>\s]*[*_]*(\((бо|раджу так, бо|because|I advise yes, because)(?!\w)"
                                 r"|(Рекомендую|Recommend|немає рекомендації|no recommendation)\b)", re.I)
QUESTION_END = re.compile(r"\?\s*(\([^()]*\))?$")  # `?`, or `?` and the bracketed example of the question form

class Unreadable(Exception):
    """The registry cannot be read: exit code 2."""


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def registry_path(project, create=True):
    return dev_kit_state.project_state_dir(project, create) / REGISTRY


_EVENTS = []


def records_events():
    """records/events.py of this plugin, loaded by its file path (no import name that another package could take), or
    None when it cannot be loaded: a live record is never worth a failed command."""
    if not _EVENTS:
        module = None
        try:
            spec = importlib.util.spec_from_file_location("dev_kit_live_events", Path(__file__).resolve().parent / "records" / "events.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception:  # a broken or missing events.py
            module = None
        _EVENTS.append(module)
    return _EVENTS[0]


def live(kind, project=None, source="sessions", **fields):
    """Append one live record (source `sessions`) to the store's live.jsonl; `project` is a path of the repository (the
    record gets the main repository's folder name). Never raises, and does nothing in a throwaway run (events.live_path)."""
    try:
        events = records_events()
        if events is None or events.live_path() is None:
            return
        main = dev_kit_state.main_checkout(project) if project else None
        events.append(kind, source=source, project=main.name if main else None, **fields)
    except Exception:
        pass


def plan_word(text):
    """`text` when it is one plan or BACKLOG path (records/events.py `plan_word`), else None: the live line keeps no task
    words."""
    try:
        events = records_events()
        return events.plan_word(text) if events is not None else None
    except Exception:
        return None


def live_outcome(session, outcome, project=None, name=None, task_id=None):
    """The Lead's task outcome (records/events.py `outcome`): the `outcome` line and, when not accepted, the `problem` line."""
    try:
        events = records_events()
        if events is None or events.live_path() is None:
            return
        main = dev_kit_state.main_checkout(project) if project else None
        events.outcome(session, outcome, project=main.name if main else None, name=name, task_id=task_id)
    except Exception:
        pass


def load(path):
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise Unreadable(f"{path} is unreadable: {exc}")
    if not isinstance(data, list):
        raise Unreadable(f"{path} is not a list of records")
    for record in data:  # trim ids (plugins/dev-kit/claude-facts.md, "`claude --bg` prints only a short id")
        if isinstance(record, dict):
            for key in ID_KEYS:
                if isinstance(record.get(key), str):
                    record[key] = record[key].strip()
    return data


def save(path, records):  # records: the registry list, or the restart request dict
    temp = path.with_name(path.name + f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for attempt in range(6):  # on Windows a reader that has the file open makes the replace fail for a moment
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.05 * (attempt + 1))


def find(records, session_id):
    return next((record for record in records if record.get("id") == session_id), None)


def resolve(records, session_id):
    """The record whose id is session_id, else the only one whose id starts with it (the 8-hex short id that
    `claude --bg` prints, so at least 8 characters), else the only one of the background job with that short id (`job`:
    a `/clear` or a move gives the record a new id, the job keeps its own); None if there is none or several."""
    exact = find(records, session_id)
    if exact is not None or len(session_id) < 8:
        return exact
    matches = [record for record in records if str(record.get("id", "")).startswith(session_id)] \
        or [record for record in records if record.get("job") == session_id]
    return matches[0] if len(matches) == 1 else None


def projects_dir():
    return Path(os.environ[PROJECTS_ENV]) if os.environ.get(PROJECTS_ENV) else Path.home() / ".claude" / "projects"


def jobs_dir():
    return Path(os.environ[JOBS_ENV]) if os.environ.get(JOBS_ENV) else Path.home() / ".claude" / "jobs"


def job_states(session_id):
    """(short id, state) of each background job whose sessionId or resumeSessionId is session_id."""
    for state in jobs_dir().glob("*/state.json"):
        try:
            text = state.read_text(encoding="utf-8-sig")
        except OSError:
            continue
        if session_id not in text:  # most jobs are someone else's: skip the parse
            continue
        try:
            data = json.loads(text)
        except ValueError:
            continue
        if isinstance(data, dict) and session_id in (data.get("sessionId"), data.get("resumeSessionId")):
            yield str(data.get("daemonShort") or state.parent.name), data


def job_transcript(session_id):
    """The live transcript (`linkScanPath`) of the background job of session_id (see job_states), the newest when
    several match; None when no such job has an existing file."""
    best = None
    for _, data in job_states(session_id):
        link = data.get("linkScanPath")
        if not isinstance(link, str) or not link:
            continue
        try:
            mtime = Path(link).stat().st_mtime
        except OSError:
            continue
        if best is None or mtime > best[0]:
            best = (mtime, Path(link))
    return best[1] if best else None


def find_transcript(session_id):
    """The live transcript of a session id (see the module doc): its job's linkScanPath, else <projects>/*/<id>.jsonl."""
    if not session_id:
        return None
    live = job_transcript(session_id)
    if live is not None:
        return live
    found = sorted(projects_dir().glob(f"*/{session_id}.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return found[0] if found else None


def positive_minutes(value):
    """An argparse type: a whole number of minutes, 1 or more."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a whole number of minutes: {value!r}")
    if number < 1:
        raise argparse.ArgumentTypeError("minutes must be 1 or more")
    return number


def cmd_add(args, path, records):
    if find(records, args.id):
        print(f"dev-kit-sessions: id {args.id} is already registered", file=sys.stderr)
        return 1
    if args.predecessor:
        old = resolve(records, args.predecessor)
        if old is None:
            print(f"dev-kit-sessions: predecessor {args.predecessor} is not registered", file=sys.stderr)
            return 1
        old.update(status="replaced", ended=now())
        remember_bridge(old, find_bridge(old["id"]))
    job = next((short for short, _ in job_states(args.id)), None)
    records.append({"id": args.id, "name": args.name, "worktree": args.worktree, "task": args.task,
                    "parent": args.parent, "predecessor": old["id"] if args.predecessor else None, "status": "active",
                    "started": now(), "ended": None, **({"owner": True} if args.owner else {}),
                    **({"task_id": args.task_id} if args.task_id else {}), **({"reason": args.reason} if args.reason else {}),
                    **({"job": job} if job else {})})
    remember_bridge(records[-1], find_bridge(args.id))
    save(path, records)
    if args.estimate is None and args.name.startswith(session_titles.MANAGER_PREFIXES):
        _, args.estimate, _ = estimate_basis(args.project)
        if args.estimate is not None:
            print(f"estimate: the project median ~{args.estimate} min (no --estimate given)")
    if args.estimate is not None:
        clock = report_clock.read(path.with_name(report_clock.FILE))
        report_clock.start(clock, args.id, args.estimate, time.time(), f"start:{records[-1]['started']}")
        try:
            report_clock.write(path.with_name(report_clock.FILE), clock)
        except OSError as exc:  # the record is saved: the add stands
            print(f"warning: the report clock could not be written ({exc})")
        live("estimate", args.project, session=args.id, name=args.name, source="lead", minutes=args.estimate)
    if args.predecessor:
        live("registry", args.project, action="status", session=old["id"], name=old.get("name"), status="replaced",
             replaced_by=args.id)
    live("registry", args.project, action="add", session=args.id, name=args.name, status="active", worktree=args.worktree,
         task=plan_word(args.task), task_id=args.task_id, reason=args.reason, parent=args.parent,
         predecessor=old["id"] if args.predecessor else None, replaced=old["id"] if args.predecessor else None,
         owner=True if args.owner else None)
    print(f"added {args.name} ({args.id})")
    return 0


def cmd_end(args, path, records):
    record = resolve(records, args.id)
    if record is None:
        print(f"dev-kit-sessions: id {args.id} is not registered (or the short id fits several)", file=sys.stderr)
        return 1
    record.update(status=args.status, ended=now())
    remember_bridge(record, find_bridge(record["id"]))
    save(path, records)
    live("registry", args.project, action="end", session=record["id"], name=record.get("name"), status=args.status,
         task_id=record.get("task_id"), outcome=args.outcome)
    if args.outcome:
        live_outcome(record["id"], args.outcome, args.project, record.get("name"), args.task_id or record.get("task_id"))
    print(f"{args.status}: {record['name']} ({record['id']})")
    return 0


def session_link(record):
    """The claude.ai link of a session's Remote Control session, or "no link" (started without Remote Control)."""
    bridge = record.get("bridge") or find_bridge(record["id"])
    if not bridge:
        return "no link"
    return "https://claude.ai/code/session_" + bridge_key(bridge)


def remember_bridge(record, bridge):
    """Store bridge as the record's Remote Control id; an earlier, different id moves to `bridges` (a respawn or a move
    gives the session a new id, and `archive` archives every one of them, so no old entry stays in the phone list)."""
    if not bridge:
        return
    old = record.get("bridge")
    if old and old != bridge:
        kept = record.setdefault("bridges", [])
        if old not in kept:
            kept.append(old)
    record["bridge"] = bridge


def all_bridges(record):
    """Every Remote Control id known for the record, oldest first: its stored ones, its job states', its transcript's."""
    found = list(record.get("bridges") or [])
    if record.get("bridge"):
        found.append(record["bridge"])
    jobs = sorted(((str(d.get("updatedAt") or ""), d.get("bridgeSessionId")) for _, d in job_states(record["id"])),
                  key=lambda job: job[0])
    found += [b for _, b in jobs if isinstance(b, str) and b]
    found += transcript_bridges(record["id"])
    return list(dict.fromkeys(found))


def job_bridge(session_id):
    """The Remote Control session id (`bridgeSessionId`) of the newest background job of session_id, or None."""
    best = None
    for _, data in job_states(session_id):
        bridge = data.get("bridgeSessionId")
        if isinstance(bridge, str) and bridge and (best is None or str(data.get("updatedAt") or "") > best[0]):
            best = (str(data.get("updatedAt") or ""), bridge)
    return best and best[1]


def transcript_bridge(session_id):
    """The Remote Control session id of session_id from its transcript (the newest `remote_session_change` attachment,
    its url .../code/session_<id>), or None. The transcript outlives `claude rm`, which deletes the job folder."""
    found = transcript_bridges(session_id)
    return found[-1] if found else None


def transcript_bridges(session_id):
    """Every Remote Control session id in session_id's transcript (`remote_session_change` urls), oldest first."""
    transcript = find_transcript(session_id)
    if transcript is None:
        return []
    found = []
    try:
        with open(transcript, encoding="utf-8", errors="replace") as f:
            for line in f:
                if "remote_session_change" not in line:
                    continue
                try:
                    url = (json.loads(line).get("attachment") or {}).get("url")
                except (ValueError, AttributeError):
                    continue
                if isinstance(url, str) and "/session_" in url:
                    found.append("session_" + url.rsplit("/session_", 1)[1].split("?")[0])
    except OSError:
        return []
    return list(dict.fromkeys(found))


def find_bridge(session_id):
    """The Remote Control session id of session_id: its job state, else its transcript; None when neither has one."""
    return job_bridge(session_id) or transcript_bridge(session_id)


def bridge_key(bridge):
    """A Remote Control id without its `cse_` or `session_` prefix: both forms name one session."""
    return bridge.split("_", 1)[-1] if bridge else None


def fill_bridges(path, records):
    """Store the Remote Control id of each active record that has none yet or a new one (a respawn), so its link opens the
    live session and a later `archive` finds every id after the job is retired and removed. Reads only job states (cheap
    each round); `end` and `archive` also read the transcript.
    Re-reads the registry before saving, as follow_jobs does, so an `end` or `add` run meanwhile is not overwritten."""
    found = {}
    for record in active(records):
        bridge, old = job_bridge(record.get("id")), record.get("bridge")
        if bridge and bridge_key(bridge) != bridge_key(old):
            found[record.get("id")] = (old, bridge)
            remember_bridge(record, bridge)
    if not found:
        return
    try:
        fresh = load(path)
    except Unreadable:
        return
    for record in fresh:
        old, bridge = found.get(record.get("id"), (None, None))
        if bridge and record.get("bridge") == old:  # else another run stored one meanwhile
            remember_bridge(record, bridge)
    save(path, fresh)


def service_bridge_key():
    """The key of the live PC Service conversation (pc-kit's service-session.json), or None."""
    try:
        file = Path.home() / ".claude" / "pc-kit" / "service-session.json"
        return bridge_key(json.loads(file.read_text(encoding="utf-8-sig")).get("session"))
    except (OSError, ValueError, AttributeError):
        return None


SESSIONS_API_ENV = "DEV_KIT_SESSIONS_API"
CREDENTIALS_ENV = "DEV_KIT_CREDENTIALS_FILE"


def remote_call(method, bridge, token, suffix="", body=None):
    import urllib.request
    api = (os.environ.get(SESSIONS_API_ENV) or "https://api.anthropic.com").rstrip("/")
    req = urllib.request.Request(f"{api}/v1/code/sessions{'/' + bridge if bridge else ''}{suffix}", method=method,
                                 data=None if body is None else json.dumps(body).encode("utf-8"), headers={
        "Authorization": "Bearer " + token, "anthropic-version": "2023-06-01", "Content-Type": "application/json",
        "anthropic-beta": "ccr-byoc-2025-07-29,oauth-2025-04-20", "User-Agent": "claude-cli (dev-kit)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read() or b"{}")


def remote_status(bridge, token):
    """The Remote Control session's status ("active", "archived"): GET answers {"response_shape": {"status": ...}}."""
    data = remote_call("GET", bridge, token)
    return (data.get("response_shape") or data).get("status")


LIST_PAGES = 30  # of 100 entries, the newest `updated_at` first: a bound, the loop ends at the session's start time
DISCONNECT_WAIT_ENV = "DEV_KIT_DISCONNECT_WAIT_SEC"


def app_entries(token, since):
    """The entries of the app's session list changed at or after `since` (epoch), archived ones too."""
    from urllib.parse import quote
    found, cursor = [], None
    for _ in range(LIST_PAGES):
        # No slash before `?`: with one the server answers 404.
        page = remote_call("GET", "", token, "?limit=100" + (f"&cursor={quote(cursor)}" if cursor else ""))
        if not isinstance(page.get("data"), list):  # else a changed answer reads as an empty list, so as "all gone"
            raise ValueError("the answer has no list")
        rows = [row for row in page["data"] if isinstance(row, dict)]
        found += rows
        cursor = page.get("next_cursor")
        if not cursor or not rows or (parse_time(rows[-1].get("updated_at")) or since) < since:
            return found
    raise RuntimeError(f"the app's list did not reach the session's start in {LIST_PAGES} pages")


def unregistered(wanted):
    """A record-like dict of a background session the registry does not hold (a throwaway one), from its job state;
    None when no job, or several, match the session id or its short id."""
    found = {}
    for state in jobs_dir().glob("*/state.json"):
        try:
            data = json.loads(state.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        ids = [i for i in (data.get("sessionId"), data.get("resumeSessionId")) if isinstance(i, str) and i]
        if ids and (wanted == state.parent.name or (len(wanted) >= 8 and any(i.startswith(wanted) for i in ids))):
            found[ids[0]] = {"id": ids[0], "name": session_titles.bare(data.get("name")), "started": data.get("createdAt")}
    return next(iter(found.values())) if len(found) == 1 else None


def held_bridges(session_id, records):
    """The keys of the Remote Control ids another session holds: every other job's (a stopped or paused session keeps its
    job), every other process entry's (`~/.claude/sessions/<pid>.json`) and every other active record's."""
    held = set()
    for file in [*jobs_dir().glob("*/state.json"), *(jobs_dir().parent / "sessions").glob("*.json")]:
        try:
            data = json.loads(file.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and session_id not in (data.get("sessionId"), data.get("resumeSessionId")):
            held.add(bridge_key(data.get("bridgeSessionId")))
    for record in active(records):
        if record.get("id") != session_id:
            held.update(bridge_key(b) for b in [record.get("bridge"), *(record.get("bridges") or [])])
    return held - {None}


def started_at(record):
    """When the session began (epoch): the earliest of its record and its jobs; None when neither says."""
    times = [record.get("started"), *(data.get("createdAt") for _, data in job_states(record["id"]))]
    return min((t for t in map(parse_time, times) if t is not None), default=None)


def lost_entries(record, own, rows, since, records):
    """The entries of the app's list the session left with no local trace (a killed and resumed session gets a new entry
    per process, its job keeps only the last id): its exact title without marks, created since it began, held by no other
    session, not PC Service. A title alone may be a real session's, so every one of these must hold."""
    skip = held_bridges(record["id"], records) | {bridge_key(b) for b in own} | {service_bridge_key()}
    title = session_titles.bare(record.get("name"))
    return [row for row in rows if title and title != "PC Service" and row.get("id") and row.get("status") != "archived"
            and session_titles.bare(row.get("title")) == title and bridge_key(row["id"]) not in skip
            and (parse_time(row.get("created_at")) or 0) >= since]


def cmd_archive(args, path, records):
    """Archive the Remote Control sessions of an ended session, so they leave the app's session list: `claude rm` does
    that only for a job that had not settled yet (plugins/dev-kit/claude-facts.md, "A background job retired by Claude
    and then removed with `claude rm` keeps its Remote Control session active"). Every id the session had is archived:
    the record's (`add`, `check` and `end` store it, earlier ones in `bridges`), its jobs', its transcript's, and the
    entries only the app's list still has (lost_entries). `--id` also takes a session with no record (a throwaway test
    session) while its job exists, once it is stopped. `--bridge <id>` archives one Remote Control id with no record (a
    test `claude remote-control` server's session). Exit 0 all archived or already archived, 1 one failed, refused or
    kept, 4 no id found (the session may stay in the app's list: the Lead tells the owner). The PC Service conversation
    itself is refused with exit 1: archiving it once ended the live server and lost the owner his phone entry."""
    record, throwaway = None, False
    if args.bridge:
        name, bridges = args.bridge, [args.bridge]
    else:
        if not args.id:
            print("dev-kit-sessions: archive needs --id or --bridge", file=sys.stderr)
            return 1
        record = resolve(records, args.id)
        if record is None:
            record, throwaway = unregistered(args.id), True
        if record is None:
            print(f"dev-kit-sessions: id {args.id} is not registered and is no one background job (or the short id fits "
                  "several); a session with no record is archived before its `claude rm`", file=sys.stderr)
            return 1
        name, bridges = record["name"], all_bridges(record)
    service = service_bridge_key()
    if service and service in [bridge_key(b) for b in bridges]:
        print(f"ARCHIVE-REFUSED {name}: this is the live PC Service conversation")
        return 1
    creds = Path(os.environ.get(CREDENTIALS_ENV) or Path.home() / ".claude" / ".credentials.json")
    try:
        token = json.loads(creds.read_text(encoding="utf-8"))["claudeAiOauth"]["accessToken"]
    except Exception as exc:  # a missing or broken credentials file
        print(f"ARCHIVE-FAILED {name}: credentials: {type(exc).__name__}: {exc}")
        return 1
    code = 0
    since = started_at(record) if record else None
    if record and since is None:
        print(f"ARCHIVE-FAILED {name}: no start time, so the app's list was not searched for more entries")
        if throwaway:
            return 1
        code = 1
    elif record:
        own = {bridge_key(b) for b in bridges}
        until = time.monotonic() + float(os.environ.get(DISCONNECT_WAIT_ENV) or 90)
        while True:  # the app may show a session that was just stopped as connected for a while
            try:
                rows = app_entries(token, since)
            except Exception as exc:  # network, an expired token, an answer of another shape
                print(f"ARCHIVE-FAILED {name}: the app's session list: {type(exc).__name__}: {exc}")
                if throwaway:  # whether it is stopped is unknown
                    return 1
                rows, code = [], 1
            if throwaway and own and not own & {bridge_key(row.get("id")) for row in rows}:
                print(f"ARCHIVE-FAILED {name}: its entry is not in the app's list, so whether it is stopped is unknown")
                return 1
            lost = lost_entries(record, bridges, rows, since, records)
            running = [row for row in rows if throwaway and bridge_key(row.get("id")) in own
                       and row.get("status") != "archived" and row.get("connection_status") != "disconnected"]
            linked = [row for row in lost if row.get("connection_status") != "disconnected"]
            if not (running or linked) or time.monotonic() >= until:
                break
            time.sleep(5)
        if running:
            print(f"ARCHIVE-REFUSED {name}: still connected; run `claude stop` on it first")
            return 1
        for row in linked:
            print(f"ARCHIVE-KEPT {name} ({row['id']}): connected, so it may be a running session with the same title")
            code = 1
        bridges += [row["id"] for row in lost if row not in linked]
    if not bridges:
        print(f"ARCHIVE-SKIP {name}: no Remote Control session id in the record, the job, the transcript or the app's list")
        return code or 4
    for bridge in bridges:
        try:
            if remote_status(bridge, token) == "archived":
                print(f"ARCHIVE-OK {name} ({bridge})")
                continue
            remote_call("POST", bridge, token, "/archive", {})
            status = remote_status(bridge, token)
        except Exception as exc:  # network, 401 of an expired token, 404 of an unknown id
            print(f"ARCHIVE-FAILED {name} ({bridge}): {type(exc).__name__}: {exc}")
            code = 1
            continue
        if status != "archived":
            print(f"ARCHIVE-FAILED {name} ({bridge}): status {status} after the archive call")
            code = 1
            continue
        print(f"ARCHIVED {name} ({bridge})")
    return code


def cmd_rekey(args, path, records):
    """A `/clear` resume gave the job a new session id: the record of the old id takes the new one, all else kept."""
    record = resolve(records, args.old)
    if record is None and find(records, args.new) is not None:  # check or watch already followed the job
        print(f"unchanged: {find(records, args.new)['name']} ({args.new})")
        return 0
    if record is None:
        print(f"dev-kit-sessions: id {args.old} is not registered (or the short id fits several)", file=sys.stderr)
        return 1
    if record["id"] == args.new:
        print(f"unchanged: {record['name']} ({record['id']})")
        return 0
    if find(records, args.new) is not None:
        print(f"dev-kit-sessions: id {args.new} is already registered", file=sys.stderr)
        return 1
    old = record["id"]
    record["id"] = args.new
    save(path, records)
    carry_keys(path, old, args.new)
    live("registry", args.project, action="rekey", session=args.new, name=record.get("name"), old_session=old,
         status=record.get("status"))
    print(f"rekeyed: {record['name']} ({old} -> {args.new})")
    return 0


def active(records):
    return [record for record in records if record.get("status") == "active"]


def job_of(agents, session_id):
    """The short id of the background job a session id belongs to: from its job state, else from its list entry."""
    for short, _ in job_states(session_id):
        return short
    for agent in agent_entries(agents, session_id):
        if agent.get("id") and agent.get("kind") != "interactive":
            return str(agent["id"])
    return None


def follow_jobs(project, path, records, agents):
    """Keep each active record on its background job. The job's short id is stable, its session id is not: a `/clear`,
    a move or a refresh gives a new one, and after two of them neither id the job state keeps is the record's
    (Zhratva, 2026-12-07: a live Manager reported gone, a closed one never respawned). So the record keeps `job` (filled
    in while its id still finds the job), and when its id finds no entry of that job but the list shows the job under
    another session id, the record takes that id, as `rekey` does (with its event marks, see carry_keys). The changes are
    applied to a fresh read of the registry right before the save, so a command that started earlier writes back no
    stale list. Returns {old id: new id} of the records it moved."""
    moved, jobs = {}, {}
    for record in active(records):
        wanted = str(record.get("id") or "")
        job = record.get("job") or (job_of(agents, wanted) if wanted else None)
        if not job:
            continue
        if record.get("job") != job:
            record["job"] = jobs[wanted] = job
        if any(str(agent.get("id") or "") == job for agent in agent_entries(agents, wanted)):
            continue  # its id still finds the job: no churn while the list flips between the job's ids
        listed = [agent for agent in agents if str(agent.get("id") or "") == job and agent.get("sessionId")]
        if not listed:
            continue
        new = str(next((agent for agent in listed if agent.get("pid")), listed[0])["sessionId"])
        if new == wanted or find(records, new) is not None:
            continue
        record["id"] = moved[wanted] = new
        live("registry", project, action="rekey", session=new, name=record.get("name"), old_session=wanted,
             status=record.get("status"), reason="job")
    if not (moved or jobs):
        return moved
    try:
        fresh = load(path)
    except Unreadable:
        return moved  # the next round tries again; this round still uses the moved ids
    for record in fresh:
        old = str(record.get("id") or "")
        if old in jobs:
            record["job"] = jobs[old]
        if old in moved and find(fresh, moved[old]) is None:
            record["id"] = moved[old]
    save(path, fresh)
    for old, new in moved.items():
        carry_keys(path, old, new)
    return moved


def carry_keys(path, old, new):
    """Move a session's event marks (delivered, limit, stale wait) and its closed clock from its old id to the new one,
    so a moved session neither repeats an event already delivered nor restarts its grace. The `fill` mark stays behind:
    a new id is a fresh context, which must be told again when it fills up."""
    for name in (DELIVERED, LIMITS, STALE, CLOSED, report_clock.FILE):
        data = read_map(path.with_name(name))
        if old in data and new not in data:
            kept = data.pop(old)
            if name == DELIVERED and isinstance(kept, dict):
                kept = {kind: key for kind, key in kept.items() if kind != "fill"}
            if kept != {}:
                data[new] = kept
            write_map(path.with_name(name), data)


def moved_id(moved, given):
    """The id a watched id (full, or 8+ char short) now goes by, after follow_jobs moved records."""
    return next((new for old, new in moved.items() if matches(old, given)), given)


def cmd_list(args, path, records):
    rows = active(records)
    for record in rows:
        print(f"{record['name']} | {record['id']} | {record['worktree']} | {record['task']} | {record['started']}"
              f" | {session_link(record)}")
    if not rows:
        print("no active sessions")
    return 0


def window_for(model):
    """Context window of a model id as Claude Code runs it by default.

    The windows by model: plugins/dev-kit/claude-facts.md, "Context window by model".
    """
    name = (model or "").lower()
    if "[1m]" in name:
        return NATIVE_1M_WINDOW
    if os.environ.get("CLAUDE_CODE_DISABLE_1M_CONTEXT") == "1":
        return DEFAULT_WINDOW
    if "fable" in name or name in ("opus", "sonnet", "haiku"):
        return NATIVE_1M_WINDOW
    match = re.search(r"(opus|sonnet|haiku)-(\d+)-(\d+)", name)
    if match:
        family, version = match.group(1), (int(match.group(2)), int(match.group(3)))
        if (family == "sonnet" and version >= (5, 0)) or (family == "haiku" and version >= (5, 5)) \
                or (family == "opus" and version >= (4, 7)):
            return NATIVE_1M_WINDOW
    return DEFAULT_WINDOW


def fill_limit(transcript, tokens, window, limit=FILL_LIMIT):
    """The share of the window at which this chat is to move: HEAVY_LIMIT when it held over HEAVY_TOKENS at its answer number
    HEAVY_CALLS after a move, else `limit`; a limit other than the default stands. The chat's start is read only past `limit`."""
    if limit != FILL_LIMIT or tokens < limit * window:
        return limit
    loaded = reload_size(transcript, HEAVY_CALLS)
    return HEAVY_LIMIT if loaded is not None and loaded > HEAVY_TOKENS else limit


def talk_end(transcript):
    """How the chat of a transcript ends: 'asked', 'closed' (compact_talk.ended), or '' when it goes on or cannot be read."""
    try:
        return compact_talk.ended(itertools.islice(tail_entries(transcript, attachments=True), ANSWER_ENTRIES)) if transcript else ""
    except OSError:
        return ""


def cmd_ended(args, path, records):
    print(talk_end(find_transcript(args.id)) or "open")
    return 0


def cmd_fill_self(args):
    own = args.self or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    if not own:
        print("dev-kit-sessions: no session id: pass --self <id> or set CLAUDE_CODE_SESSION_ID", file=sys.stderr)
        return 1
    transcript = find_transcript(own)
    usage = last_usage(transcript) if transcript else None
    if usage is None:
        if not args.over_only:
            print(f"self | {own} | no transcript")
        return 0
    tokens, model = usage
    window = args.window or window_for(model)
    percent = tokens / window
    flag = " OVER" if percent >= fill_limit(transcript, tokens, window, args.limit) else ""
    if flag or not args.over_only:
        print(f"self | {own} | {tokens} tokens | window {window} | {percent:.0%}{flag}")
    return 0


def cmd_now(args, path, records):
    print(unchanged_line.now())
    return 0


def cmd_unchanged(args, path, records):
    own = args.self or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    if not own:
        print("dev-kit-sessions: no session id: pass --self <id> or set CLAUDE_CODE_SESSION_ID", file=sys.stderr)
        return 1
    transcript = find_transcript(own)
    entries = []
    if transcript:
        with open(transcript, encoding="utf-8", errors="replace") as handle:
            for raw in handle:
                try:
                    entry = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(entry, dict):
                    entries.append(entry)
    print(unchanged_line.line(entries))
    return 0


def cmd_fill(args, path, records):
    if args.self is not None:
        return cmd_fill_self(args)
    rows = active(records)
    for record in rows:
        transcript = find_transcript(record["id"])
        usage = last_usage(transcript) if transcript else None
        if usage is None:
            if not args.over_only:
                print(f"{record['name']} | {record['id']} | no transcript")
            continue
        tokens, model = usage
        window = args.window or window_for(model)
        percent = tokens / window
        over = percent >= fill_limit(transcript, tokens, window, args.limit)
        flag = " OVER" if over and not talk_end(transcript) else ""
        if args.over_only and not flag:
            continue
        print(f"{record['name']} | {record['id']} | {tokens} tokens | window {window} | {percent:.0%}{flag}")
    if not rows and not args.over_only:
        print("no active sessions")
    return 0


def claude_candidates():
    """The usual install places of the claude command, for a shell whose PATH lacks it (a subagent's or a hidden
    window's): the native installer, the npm global folders, Homebrew and /usr/local."""
    home = Path.home()
    places = [home / ".local" / "bin", home / ".claude" / "local", home / ".npm-global" / "bin",
              Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
    for env in ("APPDATA", "LOCALAPPDATA"):
        if os.environ.get(env):
            places.append(Path(os.environ[env]) / "npm")
    names = ("claude.exe", "claude.cmd", "claude") if os.name == "nt" else ("claude",)
    return [place / name for place in places for name in names]


def find_claude():
    """The claude command: on PATH (on Windows an npm install is claude.CMD, which a bare name misses), else the
    first usual install place that holds it; None when there is none."""
    found = shutil.which("claude")
    if found:
        return found
    return next((str(path) for path in claude_candidates() if path.is_file()), None)


def agents_list(include_ended=False):
    """The parsed `claude agents --json` array (`--all` adds ended sessions), each name without marks: a session brought
    back carries its app title's mark until its next prompt. RuntimeError when it cannot be read."""
    source = os.environ.get(AGENTS_ENV)
    try:
        if source:
            text = Path(source).read_text(encoding="utf-8-sig")
        else:
            claude = find_claude()
            if not claude:
                raise RuntimeError("the claude command is not on PATH or in the usual install places")
            command = [claude, "agents", "--json"] + (["--all"] if include_ended else [])
            result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                                    timeout=60)
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or f"exit code {result.returncode}")
            text = result.stdout
        data = json.loads(text)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise RuntimeError(str(exc))
    if not isinstance(data, list):
        raise RuntimeError("the session list is not an array")
    return [{**item, "name": session_titles.bare(item["name"])} if item.get("name") else item
            for item in data if isinstance(item, dict)]


def run_git(cwd, *args):
    """stdout of a git command, or None when it fails."""
    try:
        result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def norm(path):
    return os.path.normcase(os.path.realpath(str(path)))


def worktree_roots(project):
    """Normalized roots of all worktrees of the project's repository."""
    out = run_git(project, "worktree", "list", "--porcelain") or ""
    roots = [norm(line[len("worktree "):]) for line in out.splitlines() if line.startswith("worktree ")]
    return roots or [norm(project)]


def inside(path, roots):
    path = norm(path)
    return any(path == root or path.startswith(root.rstrip(os.sep) + os.sep) for root in roots)


def first_tasks(session_id):
    """Up to TASK_MESSAGES first owner or peer messages of the session, joined and cut to TASK_CHARS."""
    transcript = find_transcript(session_id) if session_id else None
    if transcript is None:
        return ""
    found = []
    try:
        with open(transcript, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if '"user"' not in line:
                    continue
                try:
                    text = message_text(json.loads(line))
                except ValueError:
                    continue
                if text:
                    found.append(" ".join(text.split()))
                    if len(found) >= TASK_MESSAGES:
                        break
    except OSError:
        return ""
    joined = " // ".join(found)
    return joined if len(joined) <= TASK_CHARS else joined[:TASK_CHARS] + "..."


def base_branch(cwd):
    for name in ("main", "master"):
        if run_git(cwd, "rev-parse", "--verify", "--quiet", name) is not None:
            return name
    return None


def changed_files(cwd):
    """(branch, files): the current branch and the files it changed against the base branch, plus uncommitted ones."""
    branch = (run_git(cwd, "branch", "--show-current") or "").strip()
    files = []
    base = base_branch(cwd)
    if base and branch and branch != base:
        files += (run_git(cwd, "diff", "--name-only", f"{base}...HEAD") or "").splitlines()
    for line in (run_git(cwd, "status", "--porcelain", "--untracked-files=all") or "").splitlines():
        path = line[3:].split(" -> ")[-1].strip().strip('"')
        if path and not (Path(cwd) / path / ".git").exists():  # a nested worktree is not a change of this one
            files.append(path)
    return branch, sorted(set(files))


def cmd_others(args, path, records):
    try:
        agents = agents_list()
    except RuntimeError as exc:
        print(f"dev-kit-sessions: the session list could not be read: {exc}", file=sys.stderr)
        return 3
    me = args.self or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    roots = worktree_roots(args.project)
    registered = {str(record.get("id")) for record in records}
    rows = []
    for agent in agents:
        session_id = str(agent.get("sessionId") or "")
        name = str(agent.get("name") or "")
        cwd = agent.get("cwd")
        skipped = name.startswith(SKIPPED_PREFIXES)
        if not cwd or not inside(cwd, roots) or (me and session_id == me) or skipped:
            continue
        branch, files = changed_files(cwd) if Path(cwd).is_dir() else ("", [])
        rows.append({"name": name, "sessionId": session_id, "kind": agent.get("kind"),
                     "status": agent.get("state") or agent.get("status"),
                     "startedBy": "lead" if session_id in registered else "owner", "cwd": cwd, "branch": branch,
                     "task": first_tasks(session_id), "files": files, "link": session_link({"id": session_id})})
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0
    for row in rows:
        files = row["files"]
        more = f" (+{len(files) - FILES_SHOWN} more)" if len(files) > FILES_SHOWN else ""
        print(f"{row['name'] or '(no name)'} | {row['kind']} {row['status']} | started by {row['startedBy']} | "
              f"branch {row['branch'] or '?'} | {row['cwd']} | {row['link']}")
        print(f"  task: {row['task'] or '(no transcript)'}")
        print(f"  files: {', '.join(files[:FILES_SHOWN]) + more if files else 'none'}")
    if not rows:
        print("no other sessions")
    return 0


def matches(agent_id, wanted):
    """Whether a session id from the list is the wanted full id or starts with a short id of 8+ characters."""
    return agent_id == wanted or (len(wanted) >= 8 and agent_id.startswith(wanted))


def agent_busy(agent):
    """Whether an entry of the session list works. The list says busy also when only a background command runs: one that
    serves something or waits for the owner is no work (standing_runs.py)."""
    if "busy" not in (agent.get("status"), agent.get("state")) and agent.get("state") != "working":
        return False
    session_id = str(agent.get("sessionId") or "")
    return not (session_id and agent.get("pid") and any(
        standing_runs.turn_over(agent, data) for _, data in job_states(session_id)))


def agent_entries(agents, wanted):
    """The entries of the session list for a registry id: its `id` or `sessionId` is the wanted id or starts with it.
    When none of them is live, also the entries of the session's background job (see job_states): after a `/clear`
    the list shows the job under either of its two session ids (plugins/dev-kit/claude-facts.md, "A resume with
    `/clear` as its prompt clears the context and keeps the job and the Remote Control link")."""
    entries = [agent for agent in agents
               if matches(str(agent.get("sessionId") or ""), wanted) or matches(str(agent.get("id") or ""), wanted)]
    if any(agent.get("pid") for agent in entries):
        return entries
    shorts, ids = set(), set()
    for short, data in job_states(wanted):
        shorts.add(short)
        ids |= {data.get("sessionId"), data.get("resumeSessionId")} - {None, ""}
    return entries + [agent for agent in agents if agent not in entries
                      and (agent.get("id") in shorts or agent.get("sessionId") in ids)]


def usage_limit(path):
    """(key, resets_at) when the session stopped on the usage limit: the last entry of its transcript that is not a
    side chain, a meta note or a helper's report (task notification, which arrives after the notice and gets no
    reply) is the limit notice (any later reply, tool result, owner or peer message means it went on). key tells
    one stop from the next (the notice's uuid or time); resets_at is epoch seconds or None. Else None. The session
    list cannot tell it (plugins/dev-kit/claude-facts.md, "Other sessions listed as `blocked` or `done` in
    `claude agents --json`")."""
    entry = last_counted(path)
    if entry is None or not is_limit_notice(entry):
        return None
    info = ((entry.get("apiErrorParams") or {}).get("rate_limit_info") or entry.get("quotaLimits") or {})
    resets = info.get("resetsAt") if isinstance(info, dict) else None
    return notice_key(entry), resets if isinstance(resets, (int, float)) and not isinstance(resets, bool) else None


def reset_text(resets_at):
    if not resets_at:
        return "unknown"
    if resets_at > 1e11:  # milliseconds
        resets_at /= 1000
    try:
        return datetime.fromtimestamp(resets_at).strftime("%Y-%m-%d %H:%M")
    except (OverflowError, OSError, ValueError):
        return "unknown"


def is_marker_line(line):
    line = unchanged_line.question_count.old_form(line)
    line = re.sub(r"[*_`]", "", line).strip().strip("#> «»\"'").rstrip(".,;:!?…»\"' ")
    return line.casefold() in {marker.casefold() for marker in FINISHED_MARKERS}


def gist_of(text):
    """The reply as one line without marker lines, cut from the front to GIST_CHARS."""
    text = unchanged_line.question_count.old_form(text)
    flat = " ".join(" ".join(line for line in text.splitlines() if not is_marker_line(line)).split())
    if not flat:
        return " ".join(text.split()) or "(no reply text)"
    return flat if len(flat) <= GIST_CHARS else "..." + flat[-(GIST_CHARS - 3):]


def is_owner(records, wanted):
    """Whether the registry record of this id (full or 8+ char prefix) is an owner session."""
    record = resolve(records, wanted)
    return record is not None and record.get("owner") is True



def session_state(agents, wanted, owner):
    """(state, gist) of a registry id: finished, gone, limited, working or waiting (see the module docstring). Only an owner
    session can be finished: a Manager reports through its own channel, so its reply lines never count."""
    entries = agent_entries(agents, wanted)
    session_id = next((str(agent["sessionId"]) for agent in entries if agent.get("sessionId")), wanted)
    transcript = find_transcript(session_id)
    try:
        text, pending = last_reply(transcript) if transcript else ("", False)
    except OSError:
        text, pending = "", False
    gist = gist_of(text) if text else "(no reply text)"
    if owner and text and not pending and any(is_marker_line(line) for line in text.splitlines()):
        return "finished", gist
    if not any(agent.get("pid") for agent in entries):
        return "gone", gist
    limit = usage_limit(transcript) if transcript else None
    if limit:
        return "limited", f"resets {reset_text(limit[1])}; {gist}"
    busy = any(agent_busy(agent) for agent in entries)
    return ("working" if busy else "waiting"), gist


def finished_sessions(watched, agents, records):
    """(name, id) of each watched (name, id) that is an owner session in the registry whose last reply says the work
    is finished."""
    return [(name or next((str(agent.get("name") or "") for agent in agent_entries(agents, wanted)), ""), wanted)
            for name, wanted in watched
            if is_owner(records, wanted) and session_state(agents, wanted, True)[0] == "finished"]


def cmd_state(args, path, records):
    try:
        agents = agents_list(include_ended=True)
    except RuntimeError as exc:
        print(f"dev-kit-sessions: the session list could not be read: {exc}", file=sys.stderr)
        return 3
    if args.id:
        wanted = [(record.get("name") if record else None, str(record["id"]) if record else given)
                  for given in args.id for record in [resolve(records, given)]]
    else:
        wanted = [(record.get("name"), str(record.get("id"))) for record in active(records)]
    moved = follow_jobs(args.project, path, records, agents)
    wanted = [(name, moved_id(moved, session_id)) for name, session_id in wanted]
    closed_since = read_map(path.with_name(CLOSED))  # read only: `check` alone keeps this clock (follow_jobs moves it)
    for name, session_id in wanted:
        name = name or next((str(agent.get("name") or "") for agent in agent_entries(agents, session_id)), "")
        owner = is_owner(records, session_id)
        state, gist = session_state(agents, session_id, owner)
        since = closed_since.get(session_id)
        if state == "gone" and not owner and is_closed(agents, session_id) and not (  # the watcher heals no owner session
                isinstance(since, (int, float)) and time.time() - since >= CLOSED_GRACE):
            state, gist = "closed", f"no process, the watcher may respawn it; {gist}"
        print(f"{name or '(no name)'} | {session_id} | {state} | {gist}")
    if not wanted:
        print("no active sessions")
    return 0


def mailed_ids(entry):
    """The tool_use ids whose tool_result in this user entry starts with the `mail send` echo `mail sent | `."""
    content = (entry.get("message") or {}).get("content")
    if entry.get("type") != "user" or not isinstance(content, list):
        return set()
    found = set()
    for part in content:
        if isinstance(part, dict) and part.get("type") == "tool_result" and not part.get("is_error"):
            text = part.get("content")
            if isinstance(text, list):
                text = "".join(item.get("text", "") for item in text if isinstance(item, dict))
            if isinstance(text, str) and text.lstrip().startswith("mail sent | "):
                found.add(part.get("tool_use_id"))
    return found


def sent_report(entry, mailed=()):
    """Whether an assistant transcript entry calls the SendMessage tool to a peer session (the session's question or
    report). A message to its own subagent (`to` is an agent id such as `a` + 16 hex digits) does not count. A
    Bash or PowerShell call whose command holds `mail send` counts too when its id is in `mailed` (its tool_result
    starts with the `mail sent | ` echo, see mailed_ids)."""
    content = (entry.get("message") or {}).get("content")
    if entry.get("type") != "assistant" or entry.get("isSidechain") or not isinstance(content, list):
        return False
    for part in content:
        if not isinstance(part, dict) or part.get("type") != "tool_use":
            continue
        given = part.get("input") or {}
        if part.get("name") == "SendMessage" and not SUBAGENT_ID.match(str(given.get("to") or "").strip()):
            return True
        if (part.get("name") in message_kinds.SHELLS and "mail send" in str(given.get("command") or "")
                and part.get("id") in mailed):
            return True
    return False


def clock(value):
    """Local `YYYY-MM-DD HH:MM` of a transcript timestamp, else '?'."""
    epoch = parse_time(value)
    return datetime.fromtimestamp(epoch).strftime("%Y-%m-%d %H:%M") if epoch is not None else "?"


def owner_after_report(path):
    """(report_time, owner, reply) of a transcript: report_time is the timestamp of the session's last SendMessage
    call (None when it sent none); owner lists (timestamp, text) of the owner's own messages after it, oldest first
    (peer messages, the lead's own included, are left out; with no SendMessage, the last ANSWER_FALLBACK; at most
    ANSWER_ENTRIES entries are read back); reply is
    the session's last assistant text after the owner's last message, '' when none."""
    owner, reply, report_time, mailed = [], "", None, set()
    for scanned, entry in enumerate(tail_entries(path)):
        if scanned >= ANSWER_ENTRIES:
            break
        if entry.get("isSidechain"):
            continue
        mailed |= mailed_ids(entry)  # the echo comes after its call, so the walk back meets it first
        if sent_report(entry, mailed):
            report_time = entry.get("timestamp")
            break
        if entry.get("type") == "assistant":
            if not owner and not reply:
                reply = assistant_text(entry)
        elif (entry.get("origin") or {}).get("kind") != "peer":
            text = message_text(entry)
            if text:
                owner.append((entry.get("timestamp"), text))
                if report_time is None and len(owner) >= ANSWER_SCAN:
                    break
    if report_time is None:
        owner = owner[:ANSWER_FALLBACK]
    return report_time, owner[::-1], reply


def cmd_answers(args, path, records):
    try:
        agents = agents_list(include_ended=True)
    except RuntimeError as exc:
        print(f"dev-kit-sessions: the session list could not be read: {exc}", file=sys.stderr)
        return 3
    if args.id:
        wanted = [(record.get("name") if record else None, str(record["id"]) if record else given)
                  for given in args.id for record in [resolve(records, given)]]
    else:
        wanted = [(record.get("name"), str(record.get("id"))) for record in active(records)]
    for name, session_id in wanted:
        name = name or next((str(agent.get("name") or "") for agent in agent_entries(agents, session_id)), "")
        transcript = transcript_of(agents, session_id)
        try:
            report_time, owner, reply = owner_after_report(transcript) if transcript else (None, [], "")
        except OSError:
            report_time, owner, reply = None, [], ""
        since = f"after report {clock(report_time)}" if report_time else f"last {ANSWER_FALLBACK}, no report sent"
        count = f"{len(owner)} owner message{'s' if len(owner) != 1 else ''}" if owner else "no owner message"
        print(f"{name or '(no name)'} | {session_id} | {since} | {count}")
        for stamp, text in owner:
            flat = " ".join(text.split())
            print(f"  {clock(stamp)} owner: {flat if len(flat) <= ANSWER_CHARS else flat[:ANSWER_CHARS] + '...'}")
        if owner and reply:
            print(f"  session after it: {gist_of(reply)}")
    if not wanted:
        print("no active sessions")
    return 0


def limited_sessions(watched, agents):
    """(name, id, key, resets_at) of each watched (name, id) that is live in the session list (has a pid) but whose
    transcript ends with the usage-limit notice (see usage_limit)."""
    found = []
    for name, wanted in watched:
        entries = agent_entries(agents, wanted)
        if not any(agent.get("pid") for agent in entries):
            continue
        session_id = next((str(agent["sessionId"]) for agent in entries if agent.get("sessionId")), wanted)
        transcript = find_transcript(session_id)
        limit = usage_limit(transcript) if transcript else None
        if limit:
            found.append((name or str(entries[0].get("name") or ""), wanted, *limit))
    return found


def read_map(target):
    """The JSON object in a state file (LIMITS, STALE, ...), {} when the file is absent or not an object."""
    try:
        known = json.loads(target.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return known if isinstance(known, dict) else {}


def write_map(target, data):
    target.parent.mkdir(parents=True, exist_ok=True)
    save(target, data)


def new_limits(limited, path, watched_ids):
    """The limited items not reported yet, and remember them: LIMITS in the registry folder maps a session id to the
    key of the limit stop last reported, so a re-armed watcher does not report the same stop again. Watched ids no
    longer limited are dropped from it; entries of other ids (another watcher's `--id` sessions) are kept."""
    target = path.with_name(LIMITS)
    known = read_map(target)
    report = [item for item in limited if known.get(item[1]) != item[2]]
    current = {key: value for key, value in known.items() if key not in watched_ids}
    current.update({item[1]: item[2] for item in limited})
    if current != known:
        target.parent.mkdir(parents=True, exist_ok=True)
        save(target, current)
    return report


def parse_time(value):
    """Epoch seconds of a transcript `timestamp` (ISO 8601, `Z` allowed), else None."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def wait_started(path):
    """(key, epoch) of the start of a session's current wait: the timestamp of the last assistant entry of its
    transcript (side chains, meta notes and limit notices skipped). None when an owner or peer message came after it
    (the session was asked again), when there is no such entry or its time is unreadable."""
    try:
        for entry in tail_entries(path):
            if entry.get("isSidechain") or entry.get("isMeta"):
                continue
            if entry.get("type") == "user":
                if message_text(entry):
                    return None
                continue  # a tool result: the turn goes on
            if is_limit_notice(entry):
                continue
            at = parse_time(entry.get("timestamp"))
            return (entry["timestamp"], at) if at is not None else None
    except OSError:
        return None
    return None


def stale_sessions(watched, agents, minutes, at):
    """(name, id, key, waited minutes) of each watched (name, id) that is live, not busy, not stopped on the usage
    limit and whose wait (see wait_started) has a push due at `at` (epoch seconds) by push_schedule: urgent (first after
    `minutes`) for a Manager, quiet (first after 5 hours) for an owner-talk session (`Discuss:`, `Design:`, `Interaction:`)."""
    found = []
    for name, wanted in watched:
        entries = agent_entries(agents, wanted)
        if not any(agent.get("pid") for agent in entries):
            continue
        if any(agent_busy(agent) for agent in entries):
            continue
        session_id = next((str(agent["sessionId"]) for agent in entries if agent.get("sessionId")), wanted)
        transcript = find_transcript(session_id)
        if not transcript or usage_limit(transcript):
            continue
        title = name or str(entries[0].get("name") or "")
        start = wait_started(transcript)
        if not start:
            continue
        urgent = not title.startswith(session_titles.TALK_PREFIXES)
        number, _due = push_schedule.latest_due(start[1], urgent, at, wanted, first_sec=minutes * 60)
        if not number:
            continue
        waited = int((at - start[1]) // 60)
        found.append((title, wanted, start[0] if number == 1 else f"{start[0]}#s{number}", waited))
    return found


def waiting_detail(name, wanted, waited, agents, at):
    """The detail of a stale line: `waiting <N> min`, with ` | push: <text>` for a paused talk (self_push.pause_push)."""
    detail = f"waiting {waited} min"
    try:
        import self_push  # here only: few calls need it
        ids = [wanted] + [str(agent["sessionId"]) for agent in agent_entries(agents, wanted) if agent.get("sessionId")]
        text = self_push.pause_push(name or "", list(dict.fromkeys(ids)), at)
    except Exception as exc:  # the line itself must still come
        print(f"dev-kit-sessions: warning: no push text for {wanted}: {exc}", file=sys.stderr)
        text = ""
    return f"{detail} | push: {text}" if text else detail


is_night = push_schedule.is_night
NIGHT_ENV = push_schedule.NIGHT_ENV


def prune_stale(known):
    """The STALE map without the entries whose wait started over STALE_KEEP_DAYS ago."""
    cutoff = time.time() - STALE_KEEP_DAYS * 86400
    return {key: value for key, value in known.items() if (parse_time(str(value).split("#")[0]) or 0) >= cutoff}


def new_stale(stale, path):
    """The stale items not reported yet, and remember them: STALE in the registry folder maps a session id to the
    start of the wait last reported, so a re-armed or restarted watcher does not report the same wait again. An entry
    stays while its session is not stale (a round with no pid or a busy flicker must not let the same wait fire
    twice; a new wait has a new key anyway) and is dropped once its wait started over STALE_KEEP_DAYS ago."""
    target = path.with_name(STALE)
    known = read_map(target)
    report = [item for item in stale if known.get(item[1]) != item[2]]
    current = prune_stale(known)
    current.update({item[1]: item[2] for item in stale})
    if current != known:
        target.parent.mkdir(parents=True, exist_ok=True)
        save(target, current)
    return report


def cmd_limited(args, path, records):
    """One line per --id session whose transcript ends with the usage-limit notice: `<id> | <resets> | <key>`.
    Reads transcripts only, not the session list (the watcher already has it)."""
    for wanted in args.id:
        transcript = find_transcript(wanted)
        limit = usage_limit(transcript) if transcript else None
        if limit:
            print(f"{wanted} | {reset_text(limit[1])} | {limit[0]}")
    return 0


def cmd_held(args, path, records):
    """One line per background session that stands on a permission prompt: `held-<short id>-<start> | <the push text>`."""
    now = time.time()
    try:
        agents = agents_list()
    except RuntimeError as exc:
        print(f"dev-kit-sessions: the session list could not be read: {exc}", file=sys.stderr)
        return 3
    for agent in agents:
        held = held_prompt.of_agent(agent, now)
        if held:
            print(f"held-{agent['id']}-{int(held[0])} | {held_prompt.push_text(agent.get('name'), held[0], now)}")
    return 0


def content_parts(entry, kind):
    """The parts of one type (text, tool_use, tool_result) in a transcript entry's message."""
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    return [part for part in content or [] if isinstance(part, dict) and part.get("type") == kind]


def one_line(text):
    """The text with every run of whitespace made one space, trimmed."""
    return " ".join(str(text or "").split())


def cmd_stopped(args, path, records):
    """One line per --id session whose transcript ends with an error notice that is not the usage limit:
    `<id> | <key> | <epoch seconds> | <error text>`, and with --started one per session cut by the end of its process.
    Reads transcripts only."""
    started, asked = (dict(pair.rsplit("=", 1) for pair in pairs) for pairs in (args.started, args.asked))
    for wanted in args.id:
        transcript = find_transcript(wanted)
        entry = last_counted(transcript) if transcript else None
        if entry is None or not is_error_notice(entry):
            began = float(started.get(wanted) or 0)
            cut = cut_by_exit(transcript, began, float(asked.get(wanted) or 0)) if transcript and began else ""
            if cut:
                print(f"{wanted} | cut-{int(began)} | {int(began)} | cut: {cut}")
            continue
        text = one_line(" ".join(str(part.get("text") or "") for part in content_parts(entry, "text")))
        text = text.replace(" | ", " / ")[:STOP_TEXT_CHARS].rstrip()
        print(f"{wanted} | {notice_key(entry)} | {int(parse_time(entry.get('timestamp')) or 0)} | {text}")
    return 0


def turn_result(path, event, push_text=None):
    """(taken, pushed, error) of the message with `[EVT-<event>]` in a transcript (see `turn` in the module doc), read
    from the end back to the newest such message."""
    last, pushed, results = None, False, set()
    in_turn = False  # a push (any text) after the message being read towards, before the next one
    try:
        for entry in tail_entries(path, attachments=True):
            if delivers(entry, f"[EVT-{event}]"):
                pushed = pushed or in_turn
                if last is None:
                    return True, pushed, "-"
                return True, pushed, "limit" if is_limit_notice(last) else notice_key(last) if is_error_notice(last) else "-"
            if delivers(entry, ""):
                in_turn = False
            if entry.get("isSidechain") or entry.get("type") == "attachment":
                continue
            if last is None and counts_as_end(entry):
                last = entry
            if entry.get("type") == "user":
                results |= {part.get("tool_use_id") for part in content_parts(entry, "tool_result")}
                continue
            for call in content_parts(entry, "tool_use"):
                if call.get("name") != "PushNotification" or call.get("id") not in results:
                    continue
                in_turn = True
                message = (call.get("input") or {}).get("message")
                if push_text is None or one_line(message) == one_line(push_text):
                    pushed = True
    except OSError:
        pass
    return False, False, "-"


def cmd_turn(args, path, records):
    """One line `<taken> | <pushed> | <error key, limit or ->` for the event --evt in the session --id."""
    transcript = find_transcript(args.id)
    taken, pushed, error = turn_result(transcript, args.evt.strip(), args.push_text) if transcript else (False, False, "-")
    print(f"{'yes' if taken else 'no'} | {'yes' if pushed else 'no'} | {error}")
    return 0


def gone_sessions(watched, agents):
    """(name, id, state) of each watched (name, id) with no live entry in the session list."""
    gone = []
    for name, wanted in watched:
        entries = agent_entries(agents, wanted)
        if any(agent.get("pid") for agent in entries):
            continue
        state = next((agent.get("state") or agent.get("status") for agent in entries), None)
        gone.append((name or str(entries[0].get("name") or "") if entries else name, wanted,
                     state or "not in the session list"))
    return gone


def not_new(gone, agents, records, at):
    """The gone items minus a session missing from the list whose record started under NEW_GRACE seconds before
    `at` (epoch): the watcher reads the list before the registry, so a session registered in between looks gone."""
    started = {str(record.get("id")): parse_time(record.get("started")) for record in records}
    return [item for item in gone
            if agent_entries(agents, item[1]) or started.get(item[1]) is None or at - started[item[1]] >= NEW_GRACE]


def is_closed(agents, wanted):
    """Whether a watched session is in the list with no `pid`, whatever its state: Claude Code may have closed it
    (low memory, idle retire) and the state does not tell (done, stopped and blocked all occur)."""
    entries = agent_entries(agents, wanted)
    return bool(entries) and not any(agent.get("pid") for agent in entries)


def after_grace(gone, agents, closed_since, at):
    """The gone items to report now. A closed session (see is_closed) is held back until it has stayed without a
    pid for CLOSED_GRACE seconds: `closed_since` (wanted id -> when first seen closed, same clock as `at`) keeps
    that across rounds and forgets a session that is no longer closed."""
    report, closed = [], set()
    for item in gone:
        if is_closed(agents, item[1]):
            closed.add(item[1])
            if at - closed_since.setdefault(item[1], at) < CLOSED_GRACE:
                continue
        report.append(item)
    for wanted in set(closed_since) - closed:
        del closed_since[wanted]
    return report


def pid_alive(pid):
    """Whether a process with this pid exists. No psutil: ctypes on Windows (os.kill would end the process there),
    signal 0 elsewhere."""
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return kernel32.GetLastError() == 5  # access denied: it exists
        try:
            code = ctypes.c_ulong()
            return bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def read_lock(lock):
    """(pid, beat) of the watcher that holds the lock; None when there is no readable lock."""
    try:
        held = json.loads(lock.read_text(encoding="utf-8"))
        return held.get("pid"), float(held.get("beat", 0))
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def take_lock(lock, interval):
    """Write this watcher's heartbeat. If another watcher holds the lock, wait: its pid as soon as its heartbeat
    moves (it lives), or take the lock once the heartbeat is stale (that watcher was killed). A holder whose pid
    is not a live process (killed, e.g. on low memory) loses the lock at once."""
    stale = max(3 * interval, 10)
    held = read_lock(lock)
    if held is not None and held[0] != os.getpid() and not pid_alive(held[0]):
        held = None
    if held is not None and held[0] != os.getpid():
        first_beat = held[1]
        while held is not None and time.time() - held[1] < stale:
            time.sleep(min(max(interval, 1), stale))
            held = read_lock(lock)
            if held is not None and held[1] != first_beat:
                return held[0]
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({"pid": os.getpid(), "beat": time.time()}), encoding="utf-8")
    return None


def read_restart(path):
    """The open restart request (dict with a `version`) of the project, else None; an unreadable file counts as none."""
    try:
        data = json.loads(path.with_name(RESTART).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("version") else None


def cmd_restart(args, path, records):
    target = path.with_name(RESTART)
    request = read_restart(path)
    if args.restart_action == "request":
        if request is None or str(request["version"]) != args.version:
            data = {"version": args.version, "asked": time.time()}
            if args.clean:
                data["clean"] = True
            save(target, data)
            live("restart", args.project, action="request", version=args.version, clean=True if args.clean else None)
        print(f"asked {args.version}")
    elif args.restart_action == "ready":
        if args.version and (request is None or str(request["version"]) != args.version):
            request = {"version": args.version}  # no request for this version: the lead noticed the bump itself
        elif request is None:
            print("dev-kit-sessions: no restart request is open", file=sys.stderr)
            return 1
        request["ready"] = time.time()
        save(target, request)
        live("restart", args.project, action="ready", version=str(request["version"]),
             clean=True if request.get("clean") is True else None, session=os.environ.get("CLAUDE_CODE_SESSION_ID"))
        print(f"restart ready: {request['version']}")
    elif args.restart_action == "status":
        if request is None:
            print("none")
        else:
            ready = request.get("ready")
            since = ready if ready else request.get("asked")
            age = int(max(0, time.time() - float(since))) if isinstance(since, (int, float)) else 0
            clean = " clean" if request.get("clean") is True else ""
            print(f"{'ready' if ready else 'asked'} {request['version']} {age}{clean}")
    else:
        try:
            target.unlink()
            live("restart", args.project, action="clear", version=str(request["version"]) if request else None)
        except FileNotFoundError:
            pass
        print("restart cleared")
    return 0


def handoff_file_name(session=""):
    """The marker file of the lead (`handoff.json`) or, for a registry session id, `handoff-<id>.json`."""
    return f"handoff-{session}.json" if session else HANDOFF


def read_handoff(path, session=""):
    """The saved handoff (dict with a valid `file`) of the project (of the session id, when given), else None; an
    unreadable file counts as none."""
    try:
        data = json.loads(path.with_name(handoff_file_name(session)).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    if isinstance(data, dict) and isinstance(data.get("file"), str) and HANDOFF_NAME.fullmatch(data["file"]):
        return data
    return None


def refuse_name(args, path):
    """The name a refusal is logged under: the registry record of the session id, else (a lead) `L: <repository folder>`."""
    if args.session:
        try:
            record = resolve(load(path.with_name(REGISTRY)), args.session)
        except Unreadable:
            record = None
        return str(record.get("name")) if record and record.get("name") else args.session
    main = dev_kit_state.main_checkout(args.project)
    return f"L: {main.name}" if main else "lead"


def refused_lately(log, session, name):
    """Whether `log` (refusals.jsonl) already holds a refusal of this session (and name) from the last
    REFUSAL_REPEAT_HOURS hours; unreadable lines and times are skipped."""
    try:
        lines = log.read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    limit = datetime.now().astimezone().timestamp() - REFUSAL_REPEAT_HOURS * 3600
    for line in lines:
        try:
            entry = json.loads(line)
            when = datetime.fromisoformat(entry["time"]).timestamp()
        except (ValueError, KeyError, TypeError):
            continue
        if isinstance(entry, dict) and entry.get("session") == session and entry.get("name") == name and when >= limit:
            return True
    return False


def cmd_refuse(args, path):
    """`handoff refuse`: log the refusal and report it as critical to the retro (see the module doc)."""
    reason = " ".join(str(args.reason).split())
    if not reason:
        print("dev-kit-sessions: a refusal needs a reason", file=sys.stderr)
        return 2
    name = refuse_name(args, path)
    entry = {"time": now(), "session": args.session, "name": name, "reason": reason}
    repeated = refused_lately(path.with_name(REFUSALS), args.session, name)
    with open(path.with_name(REFUSALS), "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if repeated:  # the retro has this session's refusal already: a session asked again and refusing again is not a new finding
        print(f"refusal logged: {name} (reported to the retro within the last {REFUSAL_REPEAT_HOURS} hours)")
        return 0
    rule_set = slot_plugin.name("watcher") or "dev-kit"  # the watcher's rule set: it asked for the move
    done = slot_plugin.run("retro", ["add", "--set", rule_set, "--critical", "--from", name, "--text",
                                     f"move refusal | {name}: {reason}"], RETRO_TIMEOUT)
    if done is None or done.returncode != 0:
        said = " ".join(((done.stdout + done.stderr) if done else "the retro command was not found or did not answer").split())
        print(f"dev-kit-sessions: warning: the refusal was logged but not reported to the retro: {said}", file=sys.stderr)
    print(f"refusal logged: {name}")
    return 0


def in_claude_folder(project):
    """Whether `project` is the user's Claude folder (env CLAUDE_CONFIG_DIR, else ~/.claude) or a folder inside it."""
    root = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").resolve()
    where = Path(project).resolve()
    return where == root or root in where.parents


def session_folder(agents, session_id):
    """The folder the session list gives for a live session, when it is there and can be a project, else None."""
    for agent in agent_entries(agents, session_id):
        folder = agent.get("cwd")
        if agent.get("pid") and folder and Path(folder).is_dir() and not in_claude_folder(folder):
            return str(folder)
    return None


def project_of(args):
    """The project folder a command works on, None when it cannot be told (see the module doc)."""
    if args.project is not None:
        return None if in_claude_folder(args.project) else args.project
    here = "." if not in_claude_folder(".") and dev_kit_state.git_common_dir(".") else None
    if here and args.action not in ("handoff", "mail"):
        return here
    wanted = getattr(args, "session", None) or getattr(args, "self", None) or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not wanted:
        return here
    try:
        own = session_folder(agents_list(), wanted)
    except RuntimeError:
        return here
    # A session started in a plain folder (the home folder) that works in a repository: the repository is the project.
    return here if here and own and not dev_kit_state.git_common_dir(own) else own or here


def needs_project(args):
    """Whether the command must not run on a folder that is no project: it writes state the watcher or the Lead reads, or
    (`mail read`) would say `no letters` of the wrong mailbox. Not `archive`: it writes no state, and pc-kit's
    service_session.py runs `archive --bridge` from any folder."""
    if args.action == "handoff":
        return args.handoff_action not in ("status", "line", "ready", "carry")
    if args.action == "restart":
        return args.restart_action != "status"
    if args.action == "mail":
        return args.mail_action in ("read", "done", "late", "late-mark")
    return args.action in ("add", "end", "rekey", "mark")


# Bug 2026-12-09: a session kept polling after --go, stayed busy, and called the pending move a failure.
GO_NOTE = ("the move starts within about a minute (a message of the owner that comes first is answered here, the move waits; "
           "a compact he asked for himself does not wait): "
           "end your turn now with no more calls; a pending move is not a failure. Until the move the very last line of every reply, "
           "below the count line and grey lines, is «{}» (in an English chat «{}»)")


def go_note(own, session):
    """GO_NOTE with the notice line of the session that moves: the caller, or the one it saved the marker for."""
    moves = own if own_marker(own, session) else session
    return GO_NOTE.format(*compact_talk.sized(compact_talk.SOON, compact_talk.size(find_transcript(moves))))


# A Lead has its own warning line, not the notice.
LEAD_GO_NOTE = "end your turn now with no more calls; a pending move is not a failure"
PAUSE_OFF_NOTE = "the pause is off or this session's own id is unknown: the move starts now, as with --go"


def pause_note(session):
    """What a session does after a `save --pause` that paused it."""
    clear = "dev-kit-sessions handoff clear" + (f" --session {session}" if session else "")
    return ("this session is paused: its chat is not cleared, and its next message starts the move. If a message came during "
            f"this turn, answer it first, then run `{clear}` and do not write the text below. Otherwise end your turn now "
            f"with no more calls; its last text is exactly what stands below:\n{pause_text()}")


def pause_text():
    """The last text of a session that pauses: the count line of its open questions, if any, then the pause line."""
    own = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    try:
        import title_count
        waits = title_count.open_line(own, find_transcript(own))
    except Exception:  # the pause itself must not fail
        waits = ""
    return (waits + "\n\n" if waits else "") + compact_pause.PAUSE_LINE


def no_live_session(session_id):
    """Whether the session list was read and shows no running session under this id. An unreadable list says nothing
    about the id: a warning, and the save goes on."""
    try:
        agents = agents_list()
    except RuntimeError as exc:
        print(f"dev-kit-sessions: warning: the session list is unreadable, {session_id} was not checked: {exc}", file=sys.stderr)
        return False
    # A cut id ("f25655f8-6c7c") finds its session too, but the watcher never reads a marker under it.
    return not any(agent.get("pid") and (agent.get("id") == session_id or agent.get("sessionId") == session_id
                                         or not str(agent.get("sessionId") or "").startswith(session_id))
                   for agent in agent_entries(agents, session_id))


def marker_id(path, given):
    """The id the watcher reads the handoff marker of session `given` under: the id of its active registry record, found
    by that id, by a short id (`resolve`) or, for an id its job had before a move, by the job. A full id with no such
    record stays as given; None for a short id that finds none or several. Raises Unreadable only for a short id."""
    short = SHORT_ID.fullmatch(given)
    try:
        records = active(load(path.with_name(REGISTRY)))
    except Unreadable:
        if short:
            raise
        return given
    record = resolve(records, given) if short else find(records, given)
    if record is None and not short:
        jobs = {job for job, _ in job_states(given)}
        same = [entry for entry in records if entry.get("job") in jobs]
        record = same[0] if len(same) == 1 else None
    if record is not None:
        return str(record["id"])
    return None if short else given


def own_marker(own, session):
    """Whether the marker of `session` ('' for a lead's) is the caller's own: a Lead may save one for another session."""
    if not own:
        return False
    ids = {own} | {str(state.get(key) or "") for _short, state in job_states(own) for key in ("sessionId", "resumeSessionId")}
    return not session or session in ids


def handoff_written(file):
    """The write time of a handoff file by its bare name (its folder is the project's, `~/.claude/handoffs/<project>`), else None."""
    found = []
    for path in (compact_pause.claude_home() / "handoffs").glob(f"*/{file}"):
        try:
            found.append(path.stat().st_mtime)
        except OSError:
            continue
    return max(found) if found else None


def long_carry(target, session, text):
    """A carry-over too long for a command line, put into a file beside the marker; the words that send the new chat to it.
    Such files older than two weeks are removed."""
    for old in target.parent.glob("carry-*.md"):
        with contextlib.suppress(OSError):
            if time.time() - old.stat().st_mtime > 14 * 86400:
                old.unlink()
    path = target.with_name(f"carry-{session}.md")
    path.write_text(text, encoding="utf-8")
    return (compact_talk.NOTE + "the talk went on after the handoff file was written, and what was said is long. Before your first text "
            f"read this whole file and do what it says: {path.as_posix()}")


def cmd_move_step(args, target, saved):
    """`handoff ready`, `stopping`, `unstop` and `carry`: the Watcher's steps of one move (see the module doc)."""
    at = time.time()
    transcript = find_transcript(args.id) if getattr(args, "id", "") else None

    def rows():
        return tail_entries(transcript, attachments=True) if transcript else []

    if args.handoff_action == "carry":
        written = handoff_written(saved["file"]) if saved else None
        since = min(args.since, written) if written else args.since
        text = compact_talk.carry(itertools.islice(rows(), ANSWER_ENTRIES), since, args.cut)
        if len(text) > compact_talk.CARRY_CHARS:
            text = long_carry(target, args.id, text)
        if text:
            print(text)
        return 0
    if saved is None:
        print("dev-kit-sessions: no handoff is saved", file=sys.stderr)
        return 1
    if args.handoff_action == "unstop":
        if not compact_talk.began(saved):
            print("unstopped")
        elif any(row.get("pause") == saved.get("paused_at") for row in autostart.held()):
            print("held")  # a message already waits for the new chat: the move goes on at the next round
        else:
            save(target, compact_talk.unstopped(saved))
            print("unstopped")
        return 0
    woken = compact_pause.state_of(saved) == "woken" and not compact_talk.began(saved)  # a message waits for this move
    if getattr(args, "by_watcher", False) and not (woken or getattr(args, "force", False)) and target.stem != "handoff" and talk_end(transcript):
        # The go came before the talk's end: nothing is left to move for. New work of his is told of the limit again.
        target.unlink(missing_ok=True)
        marks = read_map(target.with_name(DELIVERED))
        for sid in {args.id, str(saved.get("session") or ""), target.stem.removeprefix("handoff-")}:
            if isinstance(marks.get(sid), dict) and marks[sid].pop("fill", None):
                write_map(target.with_name(DELIVERED), marks)
        print("wait 0 ended")
        return 0
    if not (woken or getattr(args, "force", False)):
        left, why = compact_talk.wait(itertools.islice(rows(), ANSWER_ENTRIES), at)
        if why:
            print(f"wait {left:.0f} {why}")
            return 0
    if args.handoff_action == "stopping" and not compact_pause.is_off():
        save(target, compact_talk.stopping(saved, args.id, session_titles.bare(args.name), at))
    print("ready")
    return 0


def cmd_handoff(args, path, records):
    given = args.session
    if args.session and not SESSION_ID.fullmatch(args.session):
        print(f"dev-kit-sessions: {args.session!r} is not a session id (letters, digits and hyphens)", file=sys.stderr)
        return 1
    if args.session:
        # Bug 2026-12-10: a short id was used as the marker name (handoff-f25655f8.json), a file the watcher never reads.
        try:
            found = marker_id(path, args.session)
        except Unreadable:
            if args.handoff_action != "refuse":
                raise
            found = None
        if found is None and args.handoff_action != "refuse":  # a refusal is logged under any id
            print(f"dev-kit-sessions: no single registered session starts with {args.session!r} "
                  "(unknown or ambiguous): pass the full session id", file=sys.stderr)
            return 1
        args.session = found or args.session
    if args.handoff_action == "refuse":
        return cmd_refuse(args, path)
    if args.handoff_action == "line":
        moves = args.session or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
        print("\n".join(compact_talk.lead_lines(compact_talk.size(find_transcript(moves)))))
        return 0
    target = path.with_name(handoff_file_name(args.session))
    saved = read_handoff(path, args.session)
    if args.handoff_action in ("ready", "stopping", "unstop", "carry"):
        return cmd_move_step(args, target, saved)
    if args.handoff_action == "save":
        if not HANDOFF_NAME.fullmatch(args.file):
            print(f"dev-kit-sessions: {args.file!r} is not a bare file name like handoff-1.md", file=sys.stderr)
            return 1
        if args.session and no_live_session(args.session):
            # Bug 2026-12-17 (Job): the marker of an id no session has is never read, so the compact silently did not run.
            print(f"dev-kit-sessions: no live session has the id {args.session}: nothing saved, the move would never run. "
                  "Pass your own session id (env CLAUDE_CODE_SESSION_ID)", file=sys.stderr)
            return 1
        own = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
        pause = args.pause and bool(own) and not compact_pause.is_off()
        go = args.go or (args.pause and not pause)
        data = {"file": args.file, "saved": time.time(), "go": not pause and bool(go or (saved and saved.get("go")))}
        for key in ("go_at", "asked", "notified"):  # the move's marks outlive a new file name
            if saved and saved.get(key) is not None:
                data[key] = saved[key]
        if go and not (saved and saved.get("go")):
            data["go_at"] = data["saved"]
        if own_marker(own, args.session):
            data["session"] = own  # the notice hook finds the marker by it (compact_talk.go_marker)
        if pause:
            data.pop("go_at", None)
            job = next((state for _short, state in job_states(own)), {})
            data.update(paused=True, paused_at=data["saved"], session=own, name=session_titles.bare(str(job.get("name") or "")))
        save(target, data)
        live("handoff", args.project, action="save", session=args.session or os.environ.get("CLAUDE_CODE_SESSION_ID"),
             marker_session=args.session or None, file=args.file, go=data["go"])
        print(f"handoff saved: {args.file}")
        if pause:
            print(pause_note(args.session))
        elif go and (args.session or args.pause):  # a Lead's own --go has its own warning flow
            print(go_note(own, args.session) if args.session else LEAD_GO_NOTE)
            if args.pause:
                print(PAUSE_OFF_NOTE)
    elif args.handoff_action in ("go", "request"):
        if saved is None:
            print("dev-kit-sessions: no handoff is saved", file=sys.stderr)
            return 1
        if args.handoff_action == "go":
            own = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
            if saved.get("paused"):
                saved = compact_pause.woken(saved, time.time())
            else:
                saved["go"] = True
                saved["go_at"] = time.time()
                if own_marker(own, args.session):
                    saved["session"] = own
            save(target, saved)
            live("handoff", args.project, action="go", session=args.session or os.environ.get("CLAUDE_CODE_SESSION_ID"),
                 marker_session=args.session or None, file=saved["file"])
            print(f"handoff go: {saved['file']}")
            if args.session:  # not the Lead: its move has its own warning flow
                print(go_note(own, args.session))
        elif saved.get("asked"):
            print(f"handoff already asked: {saved['file']}")
        else:
            saved["asked"] = time.time()
            save(target, saved)
            live("handoff", args.project, action="request", session=args.session or None, file=saved["file"])
            print(f"handoff asked: {saved['file']}")
    elif args.handoff_action == "status":
        if saved is None:
            print("none")
        else:
            word = "paused" if saved.get("paused") else "go" if saved.get("go") else "saved"
            since = saved.get({"paused": "paused_at", "go": "go_at"}.get(word, "saved"))
            since = since if isinstance(since, (int, float)) else saved.get("saved")
            age = int(max(0, time.time() - float(since))) if isinstance(since, (int, float)) else 0
            print(f"{word} {saved['file']} {age}")
    else:
        # Bug 2026-12-24: after a move the old id resolves to the new one, so the marker under the old id stayed for good.
        if given and given != args.session:
            path.with_name(handoff_file_name(given)).unlink(missing_ok=True)
        try:
            target.unlink()
            live("handoff", args.project, action="clear", session=args.session or None, file=saved["file"] if saved else None)
        except FileNotFoundError:
            pass
        print("handoff cleared")
    return 0


def transcript_of(agents, wanted):
    """The transcript path of a registry id: by the sessionId of its list entry, else by the id itself."""
    entries = agent_entries(agents, wanted)
    return find_transcript(next((str(agent["sessionId"]) for agent in entries if agent.get("sessionId")), wanted))


def last_sent_kind(path, words):
    """The kind word of the last message the session sent another session (a SendMessage to a peer, or a Bash or
    PowerShell call whose command holds `mail send` and a kind word), else None. A letter given by --text-file shows
    no kind and is passed over."""
    try:
        for count, entry in enumerate(tail_entries(path)):
            if count >= ANSWER_ENTRIES:
                return None
            content = (entry.get("message") or {}).get("content")
            if entry.get("type") != "assistant" or entry.get("isSidechain") or not isinstance(content, list):
                continue
            for part in reversed(content):
                if not isinstance(part, dict) or part.get("type") != "tool_use":
                    continue
                given = part.get("input") or {}
                if part.get("name") == "SendMessage" and not SUBAGENT_ID.match(str(given.get("to") or "").strip()):
                    kind = message_kinds.kind_of(str(given.get("message") or ""), words)
                    if kind:
                        return kind
                command = str(given.get("command") or "")
                if part.get("name") in message_kinds.SHELLS and "mail send" in command:
                    found = sorted((command.find(word), word) for word in words if word in command)
                    if found:
                        return found[0][1]
    except OSError:
        return None
    return None


def session_works(agents, wanted, name, state_dir):
    """Whether a registry session works now, for the report clock: it is live, not stopped on the usage limit, has no
    saved handoff marker, and its turn runs (busy in the session list) or, idle, it waits on a background shell run or
    helper of its own (message_kinds.own_runs) and its last message sent is not a ПИТАННЯ, ЗАСТРЯГ, ЧЕКАЮ or ГОТОВО. Waiting
    idle, on the owner, an answer, a merge or a review, stuck, out of limit or moving to a fresh context is not work."""
    entries = agent_entries(agents, wanted)
    if not any(agent.get("pid") for agent in entries):
        return False
    session_id = next((str(agent["sessionId"]) for agent in entries if agent.get("sessionId")), wanted)
    transcript = find_transcript(session_id)
    if transcript and usage_limit(transcript):
        return False
    if mailbox.handoff_saved(state_dir, name or "", [wanted, session_id], paused=True):
        return False
    if any(agent_busy(agent) for agent in entries):
        return True
    if not transcript:
        return False
    try:
        with open(transcript, encoding="utf-8", errors="replace") as handle:
            runs = message_kinds.own_runs(handle)
    except OSError:
        return False
    return bool(runs) and last_sent_kind(transcript, message_kinds.kinds()) not in NOT_WORKING_KINDS


def shows_activity(transcript, at):
    """Whether a working session does something by its records, never by its words: its last own entry (a reply, a tool
    call or a tool result) or the last entry of one of its helpers is younger than ACTIVE_S, or a background shell run
    of its own goes on. A helper with no fresh entry is no activity: it may hang."""
    if not transcript:
        return False

    def fresh(stamp):
        moment = parse_time(stamp) if stamp else None
        return moment is not None and at - moment < ACTIVE_S

    try:
        for entry in tail_entries(transcript):
            content = (entry.get("message") or {}).get("content")
            if entry.get("type") == "assistant" or (isinstance(content, list) and any(
                    isinstance(part, dict) and part.get("type") == "tool_result" for part in content)):
                if fresh(entry.get("timestamp")):
                    return True
                break
        for path in transcript.with_suffix("").glob("subagents/**/*.jsonl"):
            if at - path.stat().st_mtime < ACTIVE_S and fresh(last_timestamp(path)):
                return True
        with open(transcript, encoding="utf-8", errors="replace") as handle:
            return bool(message_kinds.own_runs(handle, "shell"))
    except OSError:
        return False


def missed_reports(records, agents, path, watched_ids, only_ids, ended, at):
    """(name, id, detail, key) of each active non-owner record whose report clock ran out (report_clock.py). Runs every
    clock down by the time the session worked since the last call, arms again a clock whose `missed` was marked
    delivered, passes over the first misses of a session that shows activity (report_clock.pass_quietly), drops the
    clocks of records no longer active, and writes the clock file when anything changed."""
    target = path.with_name(report_clock.FILE)
    clock = report_clock.read(target)
    if not clock:
        return []
    before = json.dumps(clock, sort_keys=True)
    read_before = json.loads(before)
    live_ids = {str(record.get("id")) for record in active(records)}
    clock = {key: value for key, value in clock.items() if key in live_ids}
    delivered = read_map(path.with_name(DELIVERED))
    found = []
    for record in active(records):
        wanted = str(record.get("id"))
        entry = clock.get(wanted)
        if entry is None or record.get("owner") is True or (only_ids and wanted not in watched_ids):
            continue
        name = record.get("name")
        working = wanted not in ended and session_works(agents, wanted, name, path.parent)
        report_clock.run_down(entry, at, working)
        if not report_clock.overdue(entry):
            continue
        marks = delivered.get(wanted)
        if isinstance(marks, dict) and marks.get("missed") == entry.get("due_key"):
            report_clock.rearm(entry)
            continue
        acts = shows_activity(transcript_of(agents, wanted), at)
        if acts and report_clock.pass_quietly(entry):
            continue
        found.append((name, wanted, report_clock.missed_detail(entry, acts), str(entry.get("due_key"))))
    if json.dumps(clock, sort_keys=True) != before:
        merged = report_clock.merge(read_before, clock, report_clock.read(target))  # a report sent meanwhile wins
        found = [item for item in found if merged.get(item[1]) is clock.get(item[1])]
        try:
            report_clock.write(target, merged)
        except OSError as exc:
            print(f"dev-kit-sessions: the report clock could not be written: {exc}", file=sys.stderr)
    return found


def event_line(kind, name, wanted, detail, key):
    return f"{kind} | {name or '(no name)'} | {wanted} | {detail} | {key}"


def fill_due(mark, tokens, window, limit):
    """(whether the fill event of a session at `tokens` is due, the size its mark must be lowered to or None). `mark`: its
    delivered mark, `fill:<tokens>` (the lowest size since the last ask), the older bare `fill`, or None. Due again
    after FILL_GROW of the window more, or past the limit anew once a compaction brought the size under it. Why: a session
    that did not move on its one ask ran compaction after compaction unasked (2026-12-25, 12.6% of the weekly limit)."""
    if mark is None:
        return tokens >= limit * window, None
    size = str(mark).partition(":")[2]
    low = int(size) if size.isdigit() else limit * window
    if tokens < low:
        return False, tokens
    return tokens >= limit * window and (low < limit * window or tokens >= low + FILL_GROW * window), None


def cmd_check(args, path, records):
    """One round of `watch` with no side effects but the closed-session clock, follow_jobs, fill_bridges and the size in a `fill` mark: one line per event not delivered yet
    (see `mark`): `<kind> | <name> | <id> | <detail> | <key>`."""
    at = time.time()
    if args.id:
        found = [(resolve(records, given), given) for given in args.id]
        watched = [(record.get("name"), str(record["id"])) if record else (None, given) for record, given in found]
    else:
        watched = [(record.get("name"), str(record.get("id"))) for record in active(records)]
    agents = []
    if watched:
        try:
            agents = agents_list(include_ended=True)
        except RuntimeError as exc:
            print(f"dev-kit-sessions: the session list could not be read: {exc}", file=sys.stderr)
            return 3
        moved = follow_jobs(args.project, path, records, agents)
        watched = [(name, moved_id(moved, wanted)) for name, wanted in watched]
    fill_bridges(path, records)
    watched_ids = {wanted for _, wanted in watched}
    delivered = read_map(path.with_name(DELIVERED))
    limits, waits = read_map(path.with_name(LIMITS)), read_map(path.with_name(STALE))

    def fresh(kind, wanted, key):
        marks = delivered.get(wanted)
        return not (isinstance(marks, dict) and marks.get(kind) == key)

    lines = []
    request = read_restart(path)
    if request is not None and not request.get("ready") and not request.get("notified"):
        clean = " clean" if request.get("clean") is True else ""
        lines.append(f"restart | - | - | {request['version']}{clean} | {request['version']}")
    handoff = read_handoff(path)
    if (handoff is not None and handoff.get("asked") and not handoff.get("go") and not handoff.get("notified")
            and not handoff.get("paused")):
        lines.append(f"handoff | - | - | {handoff['file']} | {handoff['file']}")
    finished = finished_sessions(watched, agents, records)
    done = {wanted for _, wanted in finished}
    gone = not_new([item for item in gone_sessions(watched, agents) if item[1] not in done], agents, records, at)
    closed = read_map(path.with_name(CLOSED))
    mine = {wanted: since for wanted, since in closed.items() if wanted in watched_ids}
    # Closed by the watcher for a saving mode, or it brings nothing back now: the grace starts when that ends.
    none_back = autostart.mode(at) in (autostart.FULL, autostart.SUPER)
    shut = {row["short"] for row in autostart.closed_sessions()}
    mine.update({item[1]: at for item in gone if is_closed(agents, item[1])
                 and (none_back or any(str(agent.get("id")) in shut for agent in agent_entries(agents, item[1])))})
    gone = after_grace(gone, agents, mine, at)  # forgets the ids that are not closed any more
    others = {wanted: since for wanted, since in closed.items() if wanted not in watched_ids} if args.id else {}
    remembered = {**others, **mine}  # a call for some --id sessions keeps the clocks of the others
    if remembered != closed:
        write_map(path.with_name(CLOSED), remembered)
    for name, wanted, state in gone:
        transcript = transcript_of(agents, wanted)
        key = (last_timestamp(transcript) if transcript else None) or "none"
        if fresh("gone", wanted, key):
            lines.append(event_line("gone", name, wanted, state, key))
    for name, wanted in finished:
        transcript = transcript_of(agents, wanted)
        key = (last_reply_timestamp(transcript) if transcript else None) or "none"
        if fresh("finished", wanted, key):
            lines.append(event_line("finished", name, wanted, "finished", key))
    ended = done | {item[1] for item in gone}
    limited = [item for item in limited_sessions(watched, agents) if item[1] not in ended]
    for name, wanted, key, resets in limited:
        if limits.get(wanted) != key:
            lines.append(event_line("limited", name, wanted, f"resets {reset_text(resets)}", key))
    ended |= {item[1] for item in limited}
    for name, wanted in watched:
        held = next(filter(None, (held_prompt.of_agent(agent, at) for agent in agent_entries(agents, wanted))), None)
        if held and wanted not in ended:
            ended.add(wanted)
            key = str(int(held[0]))
            if fresh("held", wanted, key):
                lines.append(event_line("held", name, wanted, f"{int((at - held[0]) // 60)} min, {held[1] or 'permission prompt'}", key))
    for name, wanted, key, waited in stale_sessions(watched, agents, args.stale_minutes, at):
        if wanted not in ended and waits.get(wanted) != key:
            lines.append(event_line("stale", name, wanted, waiting_detail(name, wanted, waited, agents, at), key))
    for name, wanted, detail, key in missed_reports(records, agents, path, watched_ids, bool(args.id), ended, at):
        lines.append(event_line("missed", name, wanted, detail, key))
    lowered = {}
    for record in active(records):
        wanted = str(record.get("id"))
        if (args.id and wanted not in watched_ids) or record.get("owner") is True:
            continue
        transcript = find_transcript(wanted)
        usage = last_usage(transcript) if transcript else None
        if usage is None:
            continue
        window = window_for(usage[1])
        marks = delivered.get(wanted)
        due, low = fill_due(marks.get("fill") if isinstance(marks, dict) else None, usage[0], window,
                            fill_limit(transcript, usage[0], window, args.fill_limit))
        if low is not None:
            lowered[wanted] = f"fill:{low}"
        if due and not talk_end(transcript):  # a talk at its end is not moved for one «так»
            lines.append(event_line("fill", record.get("name"), wanted, f"{usage[0] / window:.0%} of {window}", "fill"))
    if lowered:
        known = read_map(path.with_name(DELIVERED))  # read anew: a mark may have come since
        for wanted, key in lowered.items():
            if isinstance(known.get(wanted), dict):
                known[wanted]["fill"] = key
        write_map(path.with_name(DELIVERED), known)
    for line in lines:
        print(line)
    return 0


def cmd_mark(args, path, records):
    """Record that an event line of `check` reached the lead, so `check` stops printing it."""
    if args.kind == "restart":
        request = read_restart(path)
        if request is None or str(request["version"]) != args.key:
            print(f"not marked restart - (no open request for {args.key})")
            return 0
        request["notified"] = time.time()
        save(path.with_name(RESTART), request)
        print("marked restart -")
        return 0
    if args.kind == "handoff":
        saved = read_handoff(path)
        if saved is None or saved["file"] != args.key:
            print(f"not marked handoff - (no open request for {args.key})")
            return 0
        saved["notified"] = time.time()
        save(path.with_name(HANDOFF), saved)
        print("marked handoff -")
        return 0
    if not args.id:
        print("dev-kit-sessions: mark needs --id for this kind", file=sys.stderr)
        return 1
    wanted = args.id
    if args.kind in ("limited", "stale"):
        target = path.with_name(LIMITS if args.kind == "limited" else STALE)
        known = read_map(target)
        if args.kind == "stale":
            known = prune_stale(known)
        known[wanted] = args.key
    else:
        target = path.with_name(DELIVERED)
        known = read_map(target)
        ended = {str(record.get("id")) for record in records if record.get("status") != "active"}
        known = {key: value for key, value in known.items() if key not in ended}
        marks = known.get(wanted)
        key = args.key
        if args.kind == "fill":  # with its size now: fill_due counts the growth from it
            transcript = find_transcript(wanted)
            usage = last_usage(transcript) if transcript else None
            key = f"fill:{usage[0]}" if usage else key
        known[wanted] = {**(marks if isinstance(marks, dict) else {}), args.kind: key}
    write_map(target, known)
    print(f"marked {args.kind} {wanted}")
    return 0


def spend_units(path, start, end):
    """The units of the assistant messages on the transcript lines in the byte range [start, end), counted by the
    command `units` of the paid-api slot's plugin (a process: dev-kit holds no copy of its weights and imports none of
    its code). 0 when no plugin fills the slot or the command fails."""
    if end <= start:
        return 0.0
    done = slot_plugin.run("paid-api", ["units", "--path", str(path), "--from", str(start), "--to", str(end)], 10)
    try:
        return float(done.stdout.strip()) if done and done.returncode == 0 else 0.0
    except ValueError:
        return 0.0


def count_wakes(path, offset):
    """(counts, units, new offset) of the transcript lines after `offset`: turn starts by kind (see turn_kind) and the
    units (the paid-api slot's command `units`) of the assistant messages, each message id once."""
    lines, end = read_new_lines(path, offset)
    counts = {"owner": 0, "peer": 0, "notify": 0}
    for raw in lines:
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        kind = turn_kind(entry) if isinstance(entry, dict) else None
        if kind:
            counts[kind] += 1
    return counts, spend_units(path, offset, end), end


def cmd_size(args, path, records):
    """`<id> | <tokens> | <window> | <model>` per --id session that has a transcript; with --wakes also the turn
    starts and units since the last call (the offsets live in that file; the first call counts nothing)."""
    offsets = read_map(Path(args.wakes)) if args.wakes else {}
    saved = dict(offsets)
    for wanted in args.id:
        transcript = find_transcript(wanted)
        if transcript is None:
            continue
        usage = last_usage(transcript)
        tokens, model = usage if usage else (0, "")
        line = f"{wanted} | {tokens} | {window_for(model)} | {model}"
        if args.wakes:
            offset = offsets.get(wanted)
            if not isinstance(offset, int) or isinstance(offset, bool) or not 0 <= offset <= transcript.stat().st_size:
                counts, units, end = {"owner": 0, "peer": 0, "notify": 0}, 0.0, complete_end(transcript)
            else:
                counts, units, end = count_wakes(transcript, offset)
            saved[wanted] = end
            line += (f" | owner={counts['owner']} peer={counts['peer']} notify={counts['notify']}"
                     f" | units={round(units)}")
            if end != offsets.get(wanted):  # the size-state history: no other file keeps it
                live("size_state", session=wanted, offset_from=offsets.get(wanted), offset_to=end, tokens=tokens,
                     window=window_for(model), model=model or None, owner=counts["owner"], peer=counts["peer"],
                     notify=counts["notify"], units=round(units), first=True if offsets.get(wanted) is None else None)
        limit = fill_limit(transcript, tokens, window_for(model))
        if limit != FILL_LIMIT:
            line += f" | limit={limit}"
        print(line)
    if args.wakes and saved != offsets:
        write_map(Path(args.wakes), saved)
    return 0


def cmd_release(args, path, records):
    entries, warnings = read_releases(Path(args.file) if args.file else RELEASES)
    to = version_key(args.to)
    if to is None:
        warnings.append(f"--to {args.to!r} is not a version, counted as routine")
        entries = []
    start = version_key(args.from_version)
    if start is not None:
        pending = [entry for entry in entries if start < entry[0] <= to]
    else:  # the start version is unknown: a release dated on or after the start day may be missing
        day = local_day(args.started)
        pending = [entry for entry in entries if entry[0] <= to and entry[3] >= day] if day else []
    hits = [entry for entry in pending if entry[2] == "critical"]
    for warning in warnings:
        print(f"dev-kit-sessions: {warning}", file=sys.stderr)
    if hits:
        newest = max(hits)
        print(f"critical {newest[1]}: {newest[4]}")
    else:
        print("routine")
    if any(entry[5] for entry in pending):
        print("clean")
    return 0


def asks_question(text):
    """Whether a reply ends with a question: its last non-empty line that is not a recommendation line, without
    trailing emphasis marks and spaces, ends with `?` (a bracketed example after it allowed). A dot line asks, whatever
    grey lines stand under it."""
    reader = unchanged_line.question_count
    if reader.dots(text):
        return bool(reader.count_line(text).n)
    lines = [line for line in text.splitlines() if line.strip() and not reader.is_grey(line)]
    while lines and RECOMMENDATION_LINE.match(lines[-1]):
        lines.pop()
    return bool(lines) and bool(QUESTION_END.search(lines[-1].rstrip(" \t*_`")))


def chat_activity(path, minutes, at):
    """`quiet`, `active owner <N>s ago` or `active open question` for a transcript (see `quiet` in the module
    docstring), reading back at most ANSWER_ENTRIES entries."""
    question = None  # whether the last assistant text (with no owner message after it) asks a question
    for scanned, entry in enumerate(tail_entries(path)):
        if scanned >= ANSWER_ENTRIES:
            break
        if entry.get("isSidechain"):
            continue
        if entry.get("type") == "assistant":
            text = assistant_text(entry) if question is None else ""
            if text:
                question = asks_question(text)
            continue
        if (entry.get("origin") or {}).get("kind") == "peer" or not message_text(entry):
            continue
        sent = parse_time(entry.get("timestamp"))
        if sent is not None and at - sent < minutes * 60:
            return f"active owner {max(0, int(at - sent))}s ago"
        break
    return "active open question" if question else "quiet"


def cmd_quiet(args, path, records):
    transcript = find_transcript(args.id)
    if transcript is None:
        print("active no transcript")
        return 0
    try:
        print(chat_activity(transcript, args.minutes, time.time()))
    except OSError as exc:
        print(f"dev-kit-sessions: {transcript} is unreadable: {exc}", file=sys.stderr)
        print("active no transcript")
    return 0


def mail_text(args):
    """The letter text of `mail send`: --text-file, `--text -` (stdin) or --text. Files and stdin are UTF-8 (a BOM
    allowed); a file with a UTF-16 BOM is read as UTF-16. ValueError when the bytes are neither."""
    if args.text_file:
        raw = Path(args.text_file).read_bytes()
    elif args.text == "-":
        stream = getattr(sys.stdin, "buffer", None)
        raw = stream.read() if stream is not None else sys.stdin.read().encode("utf-8")
    else:
        return args.text
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("the text is not UTF-8 (save it as UTF-8)")


def live_entries(agents):
    """The entries of the session list that have a process."""
    return [agent for agent in agents if agent.get("pid") and agent.get("sessionId")]


def receiver_store(targets, name, state_dir, explicit):
    """(live entry, state folder) of the receiver among the live sessions of its name, or (None, why). The sender's
    `state_dir` (None when unknown) keeps a receiver its registry has, and one whose folder the list does not tell when
    `--project` named that project. Any other goes to the project of its own folder.

    Bug 2026-12-23: the store followed the sender's current folder, so letters sent from ~/.claude/jobs/<id>/tmp lay in
    the state folder of ~/.claude, which no watcher reads, and the command said `mail sent`."""
    record = mailbox.registry_session(name, mailbox.registry(state_dir)) if state_dir else None
    if record:
        return next((agent for agent in targets if str(agent.get("sessionId")) == str(record.get("id"))),
                    targets[0]), state_dir
    found = []
    for agent in targets:
        folder = session_folder([agent], str(agent["sessionId"]))
        if folder:
            found.append((agent, dev_kit_state.project_state_dir(folder, create=False)))
        elif explicit and state_dir:
            found.append((agent, state_dir))
    if not found:
        return None, f"the project of {name!r} cannot be told, nothing sent: pass --project <its project folder>"
    own = [pair for pair in found if state_dir and pair[1] == state_dir]
    if not own and len({str(store) for _, store in found}) > 1:
        return None, f"sessions of several projects are named {name!r}, nothing sent: pass --project <the project folder>"
    return (own or found)[0]


def mail_send(args, state_dir, at):
    """`state_dir`: the state folder of the sender's project (its registry and report clock), None when unknown."""
    def bad(why, code=2):
        if code == 2:
            print(f"dev-kit-sessions: {why}", file=sys.stderr)
        else:  # not an error: the caller sends the same text with SendMessage
            print(f"send this with SendMessage: {why}")
        return code
    try:
        text = mail_text(args)
    except (OSError, ValueError) as exc:  # UnicodeDecodeError is a ValueError
        return bad(f"the letter text cannot be read: {exc}")
    me = args.self or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    words = message_kinds.kinds()
    own = find_transcript(me) if me else None
    why = message_kinds.problem(text, words) or message_kinds.own_run_problem(text, str(own) if own else None)
    if why:
        return bad(why)
    kind = message_kinds.kind_of(text, words)
    direct = kind not in message_kinds.MAILBOX_KINDS + message_kinds.WAIT_KINDS
    owner = message_kinds.owner_ask(text, words)
    urgent = message_kinds.urgent(text, kind)
    if args.at_once and (args.wait is not None or args.why):
        return bad("--at-once takes no --wait or --why: the letter comes at once")
    if not args.at_once:
        if direct:
            return bad(f"{kind} carries the owner's words or an order and goes direct", 3)
        if owner:
            return bad(message_kinds.OWNER_ASK_HINT, 3)
        if urgent:
            return bad("a letter marked «терміново» cannot wait and goes direct", 3)
    waits = kind in message_kinds.WAIT_KINDS and not args.at_once
    if waits and (args.wait is None or not (args.why or "").strip()):
        return bad(f"{kind} needs --wait <minutes> and --why <reason> (or «{kind} терміново - » and SendMessage)")
    if not waits and (args.wait is not None or args.why):
        return bad(f"{kind} takes no --wait or --why: it waits until the talk ends")
    if waits and args.wait < 1:
        return bad(f"--wait must be at least 1 minute; a letter that cannot wait starts «{kind} терміново - »")
    progress = kind == message_kinds.PROGRESS
    next_min = getattr(args, "next", None)
    if next_min is not None and not progress:
        return bad(f"--next is for a {message_kinds.PROGRESS} letter only")
    if next_min is not None and next_min < report_clock.MIN_NEXT:
        return bad(f"--next must be at least {report_clock.MIN_NEXT} minutes")
    left = message_kinds.progress_left(text) if progress else None
    if progress and left is None:
        return bad(f"a {message_kinds.PROGRESS} letter gives the time left: «{message_kinds.PROGRESS} - лишилось ~N хв: "
                   "<що роблю>» (or «~N год»)")
    try:
        agents = agents_list()
    except RuntimeError as exc:
        return bad(f"the session list could not be read: {exc}")
    args.to = session_titles.bare(args.to)
    targets = [agent for agent in live_entries(agents) if agent.get("name") == args.to]
    if not targets:
        return bad(f"no live session is named {args.to!r}")
    try:
        records = mailbox.registry(state_dir) if state_dir else []
        target, store = receiver_store(targets, args.to, state_dir, args.project is not None)
        if target is None:
            return bad(store)
        if not mailbox.wakeable(args.to, store):
            return bad(f"the watcher cannot wake {args.to!r} (not a lead and not a session of its project's registry)", 3)
    except (OSError, ValueError) as exc:
        return bad(f"the registry is unreadable: {exc}")
    sender = next((str(agent.get("name") or "") for agent in agents if me and str(agent.get("sessionId")) == me), "")
    sender = sender or next((str(r.get("name") or "") for r in records if me and r.get("id") == me), "") or "?"
    clock_file = Path(state_dir) / report_clock.FILE if state_dir else None
    clock = report_clock.read(clock_file) if progress and clock_file else {}
    own = None
    if progress:
        own = next((r for r in records if me and str(r.get("id")) == me and r.get("status") == "active"), None)
        own = own or mailbox.registry_session(sender, records)
    own_id = str(own["id"]) if own else None
    reason = message_kinds.growth_reason(text) if progress else None
    grown = progress and not args.at_once and (reason is not None or (own_id and report_clock.grew(clock, own_id, left)))
    wait = 0 if args.at_once or grown else args.wait if waits else None
    letter = mailbox.new_letter(at, sender, me or None, args.to, str(target["sessionId"]), kind, text.strip(), wait,
                                "sent at once by a session whose SendMessage cannot reach the receiver" if args.at_once
                                else "the estimate grew: the owner sees the new time left at once" if grown
                                else args.why.strip() if waits else None)
    if kind == mailbox.READY and store == state_dir and by_script(letter, records, state_dir, args.sender_project, find_transcript(me), at):
        acceptance.stage(state_dir, letter)
    else:
        mailbox.store(store, letter)
    print(f"mail sent | to={args.to} | id={letter['id']} | kind={kind} | wait={'-' if wait is None else wait}")
    for line in letter["text"].splitlines():
        print(line)
    if autostart.wakes_nobody(letter["text"], at):
        print(autostart.WAKES_NOBODY)
    if kind == "ГОТОВО" and not acceptance.PART.search(letter["text"]):  # the Manager copies this line instead of writing the time itself
        merge_by = time.strftime("%H:%M", time.localtime(at + 300))
        grey = unchanged_line.question_count.grey
        print(f"closing line: «{grey(f'Done: Lead merges, closes (by {merge_by})')}»")
        print(f"closing line in a Ukrainian chat: «{grey(f'Готово: Lead зіллє роботу (до {merge_by})')}»")
    if progress:
        live("estimate", args.sender_project, session=own_id or me or None, name=sender, source="manager", minutes=left,
             reason=reason or None)
        if own_id:
            clock = report_clock.read(clock_file)  # the newest copy: a check may have written it meanwhile
            seconds = report_clock.report(clock, own_id, left, at, letter["id"], next_min)
            try:
                report_clock.write(clock_file, clock)
                print(f"next report due after ~{round(seconds / 60)} min of work")
            except OSError as exc:  # the letter is stored: a lost clock update must not fail the send
                print(f"warning: the report clock could not be written ({exc}); the letter is sent")
        else:
            print("no report clock: the sender is not an active session of this project's registry")
    return 0


def by_script(letter, records, state_dir, project, transcript, at):
    """Whether the script accepts this finished work (acceptance.py): a plain case to the project's own Lead."""
    if not mailbox.is_lead(letter["to"]) or autostart.mode(at) in (autostart.FULL, autostart.SUPER):
        return False
    try:
        return not acceptance.reason(state_dir, project, letter, find(records, letter["from_id"]), transcript, at)
    except Exception as exc:  # the letter must reach the Lead whatever fails here
        print(f"warning: the finished work goes to the Lead unmerged ({type(exc).__name__}: {exc})")
        return False


def mail_accept(args, state_dir, at):
    """Accept one staged letter (started detached by mail_due)."""
    letter = next((item for item in acceptance.staged(state_dir) if item["id"] == args.letter), None)
    if letter is None:
        print(f"dev-kit-sessions: no staged letter {args.letter}", file=sys.stderr)
        return 1
    acceptance.stage(state_dir, {**letter, "pid": os.getpid()})
    record = find(mailbox.registry(state_dir), letter["from_id"])

    def entry():
        return next((agent for agent in live_entries(agents_list()) if str(agent["sessionId"]) == letter["from_id"]), {})

    print(acceptance.accept(state_dir, args.project, letter, record, find_transcript(letter["from_id"]), entry().get("id"),
                            find_claude(), at, lambda: agent_busy(entry())))
    return 0


def start_acceptance(args, state_dir, agents, at):
    """Give back late staged letters and start the acceptance of the next one, outside this process."""
    def idle(sender):
        entry = next((agent for agent in live_entries(agents) if str(agent["sessionId"]) == sender), None)
        return entry is not None and not agent_busy(entry)

    letter = acceptance.due(state_dir, at, idle, pid_alive, autostart.mode(at) not in (autostart.FULL, autostart.SUPER))
    if letter:
        import docs_weekly  # late: only a start needs it
        docs_weekly.spawn([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "--project", str(args.project), "mail",
                           "accept", "--letter", letter["id"]], cwd=str(args.project))


def mail_post(args, state_dir, at):
    """A letter from a script of the PC, not from a session: to a lead of the project, live or not (its letters move to its
    session id once it is live, `mailbox.rekeys`), or to a live session of the project's registry."""
    try:
        text = mail_text(args).strip()
        words = message_kinds.kinds()
        why = message_kinds.problem(text, words)
        if why:
            raise ValueError(why)
        receiver, args.to = args.to_id, session_titles.bare(args.to)
        if not receiver:
            live = [agent for agent in live_entries(agents_list()) if agent.get("name") == args.to]
            receiver = next((str(agent["sessionId"]) for agent in live), "")
        if not mailbox.wakeable(args.to, state_dir):
            raise ValueError(f"the watcher cannot wake {args.to!r}")
        if not receiver and not mailbox.is_lead(args.to):
            raise ValueError(f"no live session is named {args.to!r}")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"dev-kit-sessions: {exc}", file=sys.stderr)
        return 1
    letter = mailbox.new_letter(at, args.sender, None, args.to, receiver or "not-live", message_kinds.kind_of(text, words), text,
                                None if args.quiet else 0, None)
    if args.quiet:
        letter["quiet"] = True
    mailbox.store(state_dir, letter)
    print(f"mail posted | to={args.to} | id={letter['id']}")
    return 0


def mail_due(args, state_dir, at):
    try:
        agents = agents_list()
    except RuntimeError as exc:
        print(f"dev-kit-sessions: the session list could not be read: {exc}", file=sys.stderr)
        return 3
    try:
        records = mailbox.registry(state_dir)
    except (OSError, ValueError) as exc:
        print(f"dev-kit-sessions: the registry is unreadable: {exc}", file=sys.stderr)
        return 2
    start_acceptance(args, state_dir, agents, at)
    live = live_entries(agents)
    receivers = [(str(agent.get("name") or ""), str(agent["sessionId"])) for agent in live
                 if mailbox.is_lead(agent.get("name")) or mailbox.registry_session(agent.get("name"), records)]
    for old, new in mailbox.rekeys(mailbox.folders(state_dir), receivers).items():
        mailbox.rekey(state_dir, old, new)
    soonest = None
    for receiver_id, letters in mailbox.folders(state_dir).items():
        entry = next((agent for agent in live if str(agent["sessionId"]) == receiver_id), None)
        if entry is None:
            continue
        name = str(entry.get("name") or "")
        record = mailbox.registry_session(name, records)
        if mailbox.handoff_saved(state_dir, name, [receiver_id, str(record.get("id")) if record else ""]):
            continue
        transcript = find_transcript(receiver_id)
        try:
            end = mailbox.talk_end(tail_entries(transcript, attachments=True), at, ANSWER_ENTRIES) if transcript else None
        except OSError:
            end = None
        if autostart.mode(at) == autostart.SAVING:  # a letter no work stands on wakes nobody: it comes along with one that does
            letters = [{**letter, "quiet": True} if autostart.wakes_nobody(letter["text"], at) else letter for letter in letters]
        ids = mailbox.due_ids(letters, end is not None, at)
        if ids:
            chosen = [letter for letter in letters if letter["id"] in ids]
            print(json.dumps({"to": name, "to_id": receiver_id, "ids": ids, "text": mailbox.delivery_text(chosen)},
                             ensure_ascii=False))
        held = mailbox.next_due(letters, ids, end, at)
        if held is not None and (soonest is None or held < soonest):
            soonest = held
    if soonest is not None:
        print(f"next-due {int(soonest) + 1}")
    return 0


def work_merged(record, project, sent):
    """Whether the session's last commit made before its ГОТОВО (epoch `sent`) is on main. False when it made no commit of
    its own since it was registered, or git does not say."""
    folder = Path(project or ".") / str(record.get("worktree") or "")
    started = mailbox.epoch(record.get("started"))
    if not record.get("worktree") or not folder.is_dir() or started is None:
        return False
    last = (run_git(folder, "log", "-1", f"--before={int(sent)}", "--format=%H %ct", "HEAD") or "").split()
    base = base_branch(folder)
    return bool(len(last) == 2 and base and int(last[1]) >= int(started)
                and run_git(folder, "merge-base", "--is-ancestor", last[0], base) is not None)


def mail_late(args, state_dir, at):
    try:
        agents = agents_list()
    except RuntimeError as exc:
        print(f"dev-kit-sessions: the session list could not be read: {exc}", file=sys.stderr)
        return 3
    try:
        records = mailbox.registry(state_dir)
    except (OSError, ValueError) as exc:
        print(f"dev-kit-sessions: the registry is unreadable: {exc}", file=sys.stderr)
        return 2
    active_ids = {str(record.get("id")): record for record in records if record.get("status") == "active"}
    shown = mailbox.late_state(state_dir)
    kept = {sender: key for sender, key in shown.items() if sender in active_ids}
    for sender, (letter, waiting) in sorted(mailbox.ready_letters(state_dir).items()):
        sent = mailbox.epoch(letter.get("sent"))
        if sender not in active_ids or sent is None or at - sent < mailbox.LATE_MIN * 60:
            continue
        lead_id, lead_name = str(letter.get("to_id") or ""), str(letter.get("to") or "")
        entries = [agent for agent in agents if agent.get("pid") and (str(agent.get("sessionId")) == lead_id
                                                                      or agent.get("name") == lead_name)]
        busy = any(agent_busy(agent) for agent in entries)
        lead_sid = next((str(agent["sessionId"]) for agent in entries if agent.get("sessionId")), lead_id)
        transcript = find_transcript(lead_sid)
        owner_since = busy_since = None
        answered_it = False
        if transcript:
            try:
                names = [str(active_ids[sender].get("name") or ""), sender, str(letter.get("from") or "")]
                answered_it = mailbox.answered(tail_entries(transcript, attachments=True), names, sent, ANSWER_ENTRIES)
                owner_since = mailbox.answering_owner(tail_entries(transcript, attachments=True), at, ANSWER_ENTRIES)
                busy_since = mailbox.turn_start(tail_entries(transcript, attachments=True), ANSWER_ENTRIES)
            except OSError:
                pass
        key, line = mailbox.late_reason(letter, waiting, at, busy, owner_since, busy_since, answered_it,
                                        args.wake_failed, work_merged(active_ids[sender], args.project, sent))
        key = f"{letter['id']}|{key}"
        if kept.get(sender) == key:
            continue
        if line is None:  # nothing to show: recorded now, so a later reason is a change
            kept[sender] = key
            continue
        sender_name = str(active_ids[sender].get("name") or letter.get("from") or "")
        print(json.dumps({"to": sender_name, "to_id": sender, "key": key, "text": mailbox.LATE_HEAD + line},
                         ensure_ascii=False))
    if kept != shown:
        mailbox.save_late_state(state_dir, kept)
    return 0


def mail_late_mark(args, state_dir):
    shown = mailbox.late_state(state_dir)
    shown[args.id] = args.key
    mailbox.save_late_state(state_dir, shown)
    return 0


def mail_read(args, state_dir, at):
    me = args.self or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    if not me:
        print("dev-kit-sessions: no session id (--self or env CLAUDE_CODE_SESSION_ID)", file=sys.stderr)
        return 1
    acceptance.give_late(state_dir, at, pid_alive)
    letters = mailbox.folders(state_dir).get(me, [])
    if not letters:
        print("no letters")
        return 0
    print(mailbox.full_block(letters))
    mailbox.done(state_dir, [letter["id"] for letter in letters], at)
    return 0


def cmd_mail(args, path, records):
    state_dir = path.parent if path else None  # None: `mail send` with the sender's project unknown
    at = time.time()
    if state_dir:
        mailbox.cleanup(state_dir, at)
    if args.mail_action == "send":
        return mail_send(args, state_dir, at)
    if args.mail_action == "post":
        return mail_post(args, state_dir, at)
    if args.mail_action == "due":
        return mail_due(args, state_dir, at)
    if args.mail_action == "accept":
        return mail_accept(args, state_dir, at)
    if args.mail_action == "read":
        return mail_read(args, state_dir, at)
    if args.mail_action == "ids":
        for letter_id in mailbox.pending_ids(state_dir):
            print(letter_id)
        return 0
    if args.mail_action == "done":
        mailbox.done(state_dir, [item.strip() for item in args.ids.split(",") if item.strip()], at)
        return 0
    if args.mail_action == "late":
        if args.now:
            at = mailbox.epoch(args.now)
            if at is None:
                print(f"dev-kit-sessions: --now is not an ISO time: {args.now}", file=sys.stderr)
                return 2
        return mail_late(args, state_dir, at)
    if args.mail_action == "late-mark":
        return mail_late_mark(args, state_dir)
    transcript = find_transcript(args.id)
    try:
        print("talk" if transcript and mailbox.talk(tail_entries(transcript, attachments=True), at, ANSWER_ENTRIES) else "free")
    except OSError:
        print("free")
    return 0


BASIS_SQL = "SELECT session_id, SUM(minutes) FROM active_spans WHERE project = ? AND ({names}) GROUP BY session_id"


def records_db():
    """records/db.py of this plugin loaded by its file path (as records_events), or None."""
    try:
        spec = importlib.util.spec_from_file_location("dev_kit_records_db", Path(__file__).resolve().parent / "records" / "db.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None


def median(values):
    ordered = sorted(values)
    middle = len(ordered) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def estimate_basis(given):
    """(project name, median whole minutes or None, task count): the median active minutes (the view `active_spans`:
    own turns, helper runs and background runs, overlaps once) of the project's past Manager sessions (title `M:` or the
    old `C:`) in the records store. A store whose views were not rebuilt yet (no import since the update) gives no data."""
    given = str(given)
    main = dev_kit_state.main_checkout(given) if Path(given).is_dir() else None
    project = main.name if main else Path(given).name if Path(given).is_dir() else given
    names = " OR ".join("name LIKE ?" for _ in session_titles.MANAGER_PREFIXES)
    db = records_db()
    rows = []
    if db is not None:
        import sqlite3
        try:
            conn = db.connect_read()
            try:
                rows = conn.execute(BASIS_SQL.format(names=names),
                                    [project, *(f"{prefix}%" for prefix in session_titles.MANAGER_PREFIXES)]).fetchall()
            finally:
                conn.close()
        except sqlite3.Error:
            rows = []
    minutes = [row[1] for row in rows]
    return project, (max(1, round(median(minutes))) if minutes else None), len(minutes)


def cmd_estimate_basis(args):
    """The seed of the Lead's first estimate. One line; exit 0, also with no store or no data."""
    project, mid, count = estimate_basis(args.project)
    if mid is None:
        print(f"estimate basis {project}: no data (no past Manager task of this project in the records store)")
        return 0
    print(f"estimate basis {project}: median ~{mid} min of active work over {count} past Manager tasks")
    return 0


def wake_taken(name, slot):
    """Whether the scheduled wake of `slot` shows in the transcript of the live session `name`; True when it cannot be told."""
    try:
        entry = next((agent for agent in live_entries(agents_list()) if session_titles.bare(agent.get("name")) == name), None)
        transcript = find_transcript(str(entry["sessionId"])) if entry else None
        return transcript is None or f"Scheduled wake {slot}" in transcript.read_text(encoding="utf-8", errors="replace")
    except (RuntimeError, OSError):
        return True


def cmd_schedule(args, path, records):
    if args.schedule_action == "word":
        try:
            found = scheduled_wakes.word_after(args.file, args.word, scheduled_wakes.parse_time(args.after))
        except ValueError:
            print(f"dev-kit-sessions: bad --after time: {args.after}", file=sys.stderr)
            return 2
        print("found" if found else "missing")
        return 0 if found else 1
    try:
        now = scheduled_wakes.parse_time(args.now) if args.now else datetime.now().astimezone()
        state = json.loads(Path(args.state).read_text(encoding="utf-8-sig")) if args.state else {}
    except (ValueError, OSError) as exc:
        print(f"dev-kit-sessions: schedule: {exc}", file=sys.stderr)
        return 2
    entries, bad = scheduled_wakes.parse(scheduled_wakes.read_profile(args.project))
    for line in bad:
        print(f"dev-kit-sessions: schedule: bad line skipped: {line}", file=sys.stderr)
    for item in scheduled_wakes.due(entries, state, now):
        print(" | ".join(item))
    try:  # after the lines above: a script must not hold up a wake by time
        for item in scheduled_scripts.due(args.project, state, now, not args.no_run, wake_taken):
            print(" | ".join(item))
    except OSError as exc:
        print(f"dev-kit-sessions: schedule: the scripts' state could not be written: {exc}", file=sys.stderr)
    for item in scheduled_wakes.movable(entries, state, now) + scheduled_scripts.movable(
            args.project, {entry.session for entry in entries}):
        print(" | ".join(("move",) + item))
    return 0


def cmd_watch(args, path, records):
    lock = None if args.id else path.with_name(WATCH_LOCK)
    deadline = time.monotonic() + args.max_minutes * 60
    failures = 0
    first = True
    closed_since = {}  # wanted id -> time.monotonic() when first seen closed
    watched = [(None, wanted) for wanted in args.id]
    try:
        while True:
            problem = None
            if lock is not None:
                holder = take_lock(lock, args.interval)
                if holder is not None:
                    lock = None  # not ours: leave it
                    print(f"already watching: pid {holder}")
                    return 6
                try:
                    records = load(path)
                    watched = [(record.get("name"), str(record.get("id"))) for record in active(records)]
                except Unreadable as exc:  # e.g. caught mid-replace on Windows; counted like a list failure
                    problem = exc
            request = read_restart(path)
            if request is not None and not request.get("ready") and not request.get("notified"):
                request["notified"] = time.time()  # once per request: the lead's re-armed watcher stays quiet
                save(path.with_name(RESTART), request)
                print(f"restart requested: {request['version']}")
                return 7
            if problem is None and not watched and first:
                print("nothing to watch")
                return 5
            first = False
            agents = None
            if problem is None and watched:
                try:
                    agents = agents_list(include_ended=True)
                except RuntimeError as exc:
                    problem = exc
            if agents is not None:
                moved = follow_jobs(args.project, path, records, agents)
                watched = [(name, moved_id(moved, wanted)) for name, wanted in watched]
                for old, new in moved.items():  # the in-memory closed clock follows too
                    if old in closed_since:
                        closed_since.setdefault(new, closed_since.pop(old))
            if problem is not None:
                failures += 1
                if failures >= WATCH_FAILURES:
                    print(f"dev-kit-sessions: the session list could not be read: {problem}", file=sys.stderr)
                    return 3
            else:
                failures = 0
            finished = finished_sessions(watched, agents, records) if agents is not None else []
            done = {wanted for _, wanted in finished}
            gone = [item for item in gone_sessions(watched, agents) if item[1] not in done] if agents is not None else []
            limited, stale = [], []
            if agents is not None:
                gone = not_new(gone, agents, records, time.time())
                gone = after_grace(gone, agents, closed_since, time.monotonic())
                ended = done | {item[1] for item in gone}
                limited = new_limits([item for item in limited_sessions(watched, agents) if item[1] not in ended],
                                     path, {wanted for _, wanted in watched})
                ended |= {item[1] for item in limited}
                stale = new_stale([item for item in stale_sessions(watched, agents, args.stale_minutes, time.time())
                                   if item[1] not in ended], path)
            if gone or finished or limited or stale:
                for name, wanted, state in gone:
                    print(f"gone: {name or '(no name)'} | {wanted} | {state}")
                for name, wanted in finished:
                    print(f"finished: {name or '(no name)'} | {wanted}")
                for name, wanted, _key, resets in limited:
                    print(f"limited: {name or '(no name)'} | {wanted} | resets {reset_text(resets)}")
                for name, wanted, _key, waited in stale:
                    detail = waiting_detail(name, wanted, waited, agents, time.time())
                    print(f"stale: {name or '(no name)'} | {wanted} | {detail}")
                return 0
            if time.monotonic() + args.interval > deadline:
                if not watched:
                    print("nothing to watch")
                    return 5
                print(f"time limit: {args.max_minutes:g} min, all alive")
                return 4
            time.sleep(args.interval)
    finally:
        if lock is not None:
            try:
                lock.unlink()
            except OSError:
                pass


def cmd_owner_wrote(args):
    """Exit 0 when the owner wrote to the session after --since, 3 when not (1 would also be a crash; the Watcher, before a saving mode closes it)."""
    import saving_modes
    return 0 if saving_modes.last_words(args.id) > args.since else 3


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="dev-kit-sessions", description=__doc__.splitlines()[0])
    parser.add_argument("--project", help="the project folder or a folder inside it (default: the current one, or the session's own)")
    sub = parser.add_subparsers(dest="action", required=True)
    add = sub.add_parser("add")
    for flag in ("--id", "--name", "--worktree", "--task"):
        add.add_argument(flag, required=True)
    add.add_argument("--parent")
    add.add_argument("--predecessor")
    add.add_argument("--owner", action="store_true", help="a session the owner started and the lead took over")
    add.add_argument("--task-id", help="the plan file or BACKLOG id of the task (--task stays free text)")
    add.add_argument("--reason", choices=START_REASONS, help="why the session was started")
    add.add_argument("--estimate", type=positive_minutes,
                     help="the Lead's estimate of the task's work minutes: starts the report clock (first report after 10 min of work)")
    end = sub.add_parser("end")
    end.add_argument("--id", required=True)
    end.add_argument("--status", choices=["done", "replaced", "stopped"], default="done")
    end.add_argument("--outcome", choices=OUTCOMES, help="the task's outcome: also appends the live outcome record")
    end.add_argument("--task-id", help="the plan file or BACKLOG id of the task (default: the one `add` stored)")
    archive = sub.add_parser("archive")
    archive.add_argument("--id")
    archive.add_argument("--bridge", help="archive this Remote Control id with no record (a test remote-control server)")
    sub.add_parser("list")
    fill = sub.add_parser("fill")
    fill.add_argument("--limit", type=float, default=FILL_LIMIT)
    fill.add_argument("--window", type=int, default=0)
    fill.add_argument("--over-only", action="store_true", help="print only the OVER rows, nothing else")
    fill.add_argument("--self", nargs="?", const="", default=None,
                      help="the caller's own context instead of the registry rows (id default: env CLAUDE_CODE_SESSION_ID)")
    others = sub.add_parser("others")
    others.add_argument("--self", default="", help="the caller's session id (default: env CLAUDE_CODE_SESSION_ID)")
    others.add_argument("--json", action="store_true")
    state = sub.add_parser("state")
    state.add_argument("--id", action="append", default=[], help="a session to show (repeatable; default: the registry)")
    answers = sub.add_parser("answers", help="what the owner wrote in a session after its last SendMessage")
    answers.add_argument("--id", action="append", default=[], help="a session to show (repeatable; default: the registry)")
    watch = sub.add_parser("watch")
    watch.add_argument("--id", action="append", default=[], help="a session to watch (repeatable; default: the registry)")
    watch.add_argument("--interval", type=float, default=60, help="seconds between reads of the session list")
    watch.add_argument("--max-minutes", type=float, default=120, help="exit with the time-limit line after this")
    watch.add_argument("--stale-minutes", type=float, default=40,
                       help="report a session waiting this long since its last assistant entry")
    check = sub.add_parser("check", help="one round of watch: the events not delivered yet, one line each; marks nothing")
    check.add_argument("--id", action="append", default=[], help="a session to check (repeatable; default: the registry)")
    check.add_argument("--stale-minutes", type=float, default=40,
                       help="report a session waiting this long since its last assistant entry")
    check.add_argument("--fill-limit", type=float, default=FILL_LIMIT,
                       help="report an active Manager whose context reaches this share of its window")
    mark = sub.add_parser("mark", help="record that an event line of check was delivered")
    mark.add_argument("--kind", required=True, choices=MARK_KINDS)
    mark.add_argument("--id", default="", help="the session id (not for restart or handoff)")
    mark.add_argument("--key", required=True, help="the last field of the event line")
    size = sub.add_parser("size", help="context size, and with --wakes the turn starts and units since the last call")
    size.add_argument("--id", action="append", default=[], help="a full session id (repeatable)")
    size.add_argument("--wakes", help="a state file (json id -> transcript offset) that the call reads and updates")
    limited = sub.add_parser("limited", help="which sessions stopped on the usage limit (transcripts only)")
    limited.add_argument("--id", action="append", default=[], help="a full session id (repeatable)")
    stopped = sub.add_parser("stopped", help="which sessions stopped on an error other than the usage limit (transcripts only)")
    stopped.add_argument("--id", action="append", default=[], help="a full session id (repeatable)")
    stopped.add_argument("--started", action="append", default=[], help="<id>=<epoch seconds its process began> (repeatable)")
    stopped.add_argument("--asked", action="append", default=[], help="<id>=<epoch it was asked to stop for a PC restart>")
    sub.add_parser("held", help="which background sessions stand on a permission prompt, with the push to the owner")
    turn = sub.add_parser("turn", help="whether a session got an event message and pushed after it (transcript only)")
    turn.add_argument("--id", required=True, help="a full session id")
    turn.add_argument("--evt", required=True, help="the event id, without `[EVT-` and `]`")
    turn.add_argument("--push-text", help="count only a push with this message")
    restart = sub.add_parser("restart", help="the restart request the watcher leaves for a lead")
    restart_sub = restart.add_subparsers(dest="restart_action", required=True)
    restart_request = restart_sub.add_parser("request")
    restart_request.add_argument("--version", required=True)
    restart_request.add_argument("--clean", action="store_true", help="the release needs a clean context (a handoff move)")
    restart_sub.add_parser("ready").add_argument("--version", help="mark ready even with no open request")
    for action in ("status", "clear"):
        restart_sub.add_parser(action)
    handoff = sub.add_parser("handoff", help="the handoff a full lead leaves for the watcher, which moves it to a fresh context")
    handoff_sub = handoff.add_subparsers(dest="handoff_action", required=True)
    handoff_save = handoff_sub.add_parser("save")
    handoff_save.add_argument("--file", required=True, help="the handoff file name (bare, ends in .md)")
    handoff_when = handoff_save.add_mutually_exclusive_group()
    handoff_when.add_argument("--go", action="store_true", help="move now: skip the quiet wait")
    handoff_when.add_argument("--pause", action="store_true", help="stand paused: the next message starts the move")
    handoff_refuse = handoff_sub.add_parser("refuse", help="refuse the move with a reason (logged, reported as critical)")
    handoff_refuse.add_argument("--reason", required=True, help="why the move would lose work or a decision")
    for action in ("go", "line", "request", "status", "clear"):
        handoff_sub.add_parser(action)
    for action in ("ready", "stopping", "unstop", "carry"):  # the Watcher's
        step = handoff_sub.add_parser(action)
        if action != "unstop":
            step.add_argument("--id", required=True, help="the full session id the list shows")
        if action == "stopping":
            step.add_argument("--name", required=True, help="the session's name")
            step.add_argument("--force", action="store_true", help="do not wait for an answer or its reading")
            step.add_argument("--by-watcher", action="store_true", help="the go answers an ask of the Watcher: drop it when the talk is at its end")
        if action == "carry":
            step.add_argument("--since", type=float, required=True, help="epoch of the go")
            step.add_argument("--cut", action="store_true", help="the stop broke a running turn")
    for action_parser in handoff_sub.choices.values():
        action_parser.add_argument("--session", default="", help="a registry session's id (default: the lead's marker)")
    rekey = sub.add_parser("rekey", help="the registry record of the old session id takes the new id (after a /clear move)")
    rekey.add_argument("--old", required=True)
    rekey.add_argument("--new", required=True)
    release = sub.add_parser("release", help="whether the releases of a plugin a lead lacks hold a critical one")
    release.add_argument("--from", dest="from_version", required=True,
                         help="the dev-kit version the lead process started on, or older when unknown")
    release.add_argument("--to", required=True, help="the installed version of the plugin")
    release.add_argument("--started", default="", help="the start time of the lead process (ISO), for --from older")
    release.add_argument("--file", default="", help="the release marks file (default: releases.json of dev-kit)")
    unchanged = sub.add_parser("unchanged", help="the Lead's forced line: «**Без змін:** з HH:MM», or the window's count line, «**Чекаю на тебе (N):** ... (з HH:MM)», while one waits, or the window again in full once it is 4 messages up")
    owner_wrote = sub.add_parser("owner-wrote", help="exit 0 when the owner wrote to the session after --since, else 3")
    owner_wrote.add_argument("--id", required=True)
    owner_wrote.add_argument("--since", type=float, required=True, help="epoch seconds")
    sub.add_parser("now", help="the local time HH:MM for the first title of a Lead message")
    unchanged.add_argument("--self", default="", help="the session id (default: env CLAUDE_CODE_SESSION_ID)")
    ended = sub.add_parser("ended", help="whether a chat is at its end: asked (only his yes to the end is open), closed, or open")
    ended.add_argument("--id", required=True, help="the full session id")
    quiet = sub.add_parser("quiet", help="whether a lead's chat is quiet: no recent owner message, no open question")
    quiet.add_argument("--id", required=True, help="the full session id")
    quiet.add_argument("--minutes", type=float, default=QUIET_MINUTES,
                       help="an owner message younger than this makes the chat active")
    mail = sub.add_parser("mail", help="the session mailbox: letters the watcher delivers when no talk goes on")
    mail_sub = mail.add_subparsers(dest="mail_action", required=True)
    mail_send_parser = mail_sub.add_parser("send")
    mail_send_parser.add_argument("--to", required=True, help="the receiver's session name")
    source = mail_send_parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="the letter text, or - to read it from stdin")
    source.add_argument("--text-file", help="a file with the letter text")
    mail_send_parser.add_argument("--wait", type=int, help="minutes the letter can wait (ПИТАННЯ, ЗАСТРЯГ)")
    mail_send_parser.add_argument("--why", help="why it can wait that long (ПИТАННЯ, ЗАСТРЯГ)")
    mail_send_parser.add_argument("--at-once", action="store_true",
                                  help="a sender whose SendMessage cannot reach the receiver (a scheduled task session): "
                                       "any kind, owner's asks and «терміново» included, stored to come at once")
    mail_send_parser.add_argument("--next", type=int,
                                  help="ПРОГРЕС only: minutes of work to the next report (at least 10), for a background "
                                       "wait longer than the next due report")
    mail_send_parser.add_argument("--self", default="", help="the sender's session id (default: env CLAUDE_CODE_SESSION_ID)")
    mail_sub.add_parser("read").add_argument("--self", default="", help="the session id (default: env CLAUDE_CODE_SESSION_ID)")
    mail_post_parser = mail_sub.add_parser("post", help="a letter from a script of the PC (pc-memory), not from a session")
    mail_post_parser.add_argument("--to", required=True, help="the receiver's session name")
    mail_post_parser.add_argument("--to-id", default="", help="its session id (default: the live session of that name)")
    mail_post_parser.add_argument("--from", dest="sender", required=True, help="the name shown as the sender")
    post_source = mail_post_parser.add_mutually_exclusive_group(required=True)
    post_source.add_argument("--text")
    post_source.add_argument("--text-file")
    mail_post_parser.add_argument("--quiet", action="store_true", help="wakes nobody: it comes with the receiver's next turn")
    mail_sub.add_parser("due")
    mail_sub.add_parser("accept", help="merge a Manager's staged finished work and close its session (started by `mail due`)"
                        ).add_argument("--letter", required=True, help="the letter id")
    mail_sub.add_parser("ids")
    mail_sub.add_parser("done").add_argument("--ids", required=True, help="letter ids, comma separated")
    mail_sub.add_parser("talk").add_argument("--id", required=True, help="the full session id")
    mail_late_parser = mail_sub.add_parser("late", help="the reason lines for senders whose ГОТОВО is not merged in 5 min")
    mail_late_parser.add_argument("--wake-failed", type=float, default=None,
                                  help="the last wake send to the Lead failed, failing since this epoch time")
    mail_late_parser.add_argument("--now", default="", help="the time to use (ISO; default: now), for tests")
    mail_late_mark_parser = mail_sub.add_parser("late-mark", help="record the reason shown to a sender")
    mail_late_mark_parser.add_argument("--id", required=True, help="the sender's session id")
    mail_late_mark_parser.add_argument("--key", required=True, help="the key of the `mail late` line delivered")
    basis = sub.add_parser("estimate-basis", help="median active minutes of the project's past Manager tasks (records store)")
    basis.add_argument("--project", default=argparse.SUPPRESS, help="the project folder (or its name in the records store)")
    schedule = sub.add_parser("schedule", help="the scheduled wakes of the project profile: what is due, the code-word check")
    schedule_sub = schedule.add_subparsers(dest="schedule_action", required=True)
    schedule_due = schedule_sub.add_parser("due")
    schedule_due.add_argument("--now", default="", help="the time to use (ISO; default: now), for tests")
    schedule_due.add_argument("--state", default="", help="a json file {\"<session>|<slot>\": {\"woke\": ISO, \"checked\": bool}}")
    schedule_due.add_argument("--no-run", action="store_true", help="run no script of an `every` line")
    schedule_word = schedule_sub.add_parser("word")
    schedule_word.add_argument("--file", required=True, help="the session transcript (jsonl)")
    schedule_word.add_argument("--word", required=True)
    schedule_word.add_argument("--after", required=True, help="the wake time (ISO): earlier text does not count")
    args = parser.parse_args(argv)
    for key in ("id", "parent", "predecessor", "self", "name", "worktree", "task", "old", "new", "session", "to"):  # ids pasted with a CR or spaces
        value = getattr(args, key, None)
        if isinstance(value, str):
            setattr(args, key, value.strip())
        elif isinstance(value, list):
            setattr(args, key, [item.strip() for item in value])
    try:
        if args.action == "estimate-basis":
            args.project = args.project or "."
            return cmd_estimate_basis(args)
        if args.action == "owner-wrote":
            return cmd_owner_wrote(args)
        stateless = args.action in ("limited", "stopped", "turn", "size", "release", "quiet", "ended", "unchanged", "now", "schedule", "held")  # no project state: transcripts or a file
        project = (args.project or ".") if stateless else project_of(args)
        if project is None and needs_project(args):
            print(f"dev-kit-sessions: {args.project or os.getcwd()!r} is in the Claude folder or in no repository, not in a "
                  "project: run this from the project folder or pass --project <project folder>", file=sys.stderr)
            return 1
        if args.action == "mail" and args.mail_action == "send":  # the receiver's project is told apart from the sender's
            args.sender_project = project
            path = registry_path(project, create=False) if project else None
        else:
            args.project = project or args.project or "."
            path = registry_path(args.project, create=not stateless)
        no_rows = args.action in ("restart", "handoff", "mail") or (args.action == "fill" and args.self is not None)
        records = [] if no_rows or stateless else load(path)  # the handshakes and `fill --self` work with a broken registry too
        return {"add": cmd_add, "end": cmd_end, "archive": cmd_archive, "rekey": cmd_rekey, "list": cmd_list, "fill": cmd_fill, "restart": cmd_restart, "handoff": cmd_handoff,
                "others": cmd_others, "state": cmd_state, "answers": cmd_answers, "watch": cmd_watch, "check": cmd_check, "mark": cmd_mark,
                "size": cmd_size, "limited": cmd_limited, "stopped": cmd_stopped, "held": cmd_held, "turn": cmd_turn, "release": cmd_release,
                "quiet": cmd_quiet, "ended": cmd_ended, "unchanged": cmd_unchanged, "now": cmd_now, "mail": cmd_mail, "schedule": cmd_schedule}[args.action](args, path, records)
    except Unreadable as exc:
        print(f"dev-kit-sessions: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
