# Watches the servers from servers.psd1 and writes every change to ~\.claude\pc-kit\logs\servers.log
# (the health log PC Service reads): STATE (first look), DOWN (with what is known about why), UP.
# It fixes four mechanical problems itself:
# - A lead or server of the list that is down (Test-LookAgain: mostly at once, else after a second look) is brought back by
#   start-servers.ps1 -Only <name> (the same resume as at logon): HEAL. At most $MaxHeals tries per
#   hour per entry, then GIVEUP until it is seen up again. A lead that is down with a handoff marker (`handoff status`
#   saved or go, a bare .md name; a cut move) is started with -Handoff <file> instead: a fresh lead with the handoff
#   prompt, not a resume of its emptied job; HEAL ends with ` handoff <file>`, and `Started lead: <name>` clears the
#   marker. A hold file (~\.claude\pc-kit\hold, left by
#   stop-servers.ps1 and restart-leads.ps1, removed by a full start-servers.ps1 run) pauses this: HOLD.
#   A HEAL run still going after $HealWaitSec s (a hung `claude --bg`) is stopped (Invoke-Bounded) and logged as
#   HEAL-TIMEOUT <name>; it counts as a failed try and the round goes on. The same bound holds for the
#   `claude respawn` of a HEAL-TASK (HEAL-TASK-TIMEOUT <name> <id>). A restart-leads.ps1 run (RESTART-LEAD below) still
#   going after $LeadRestartWaitSec s is stopped the same way and logged as RESTART-LEAD-TIMEOUT <name> (a failed restart:
#   no new try on the same versions); the hold it left is removed at once (HOLD-STALE) and the round goes on, so a
#   lead it had stopped comes back by HEAL. A handoff move (below) is bounded the same way: HANDOFF-TIMEOUT.
#   A hold file restart-leads.ps1 left (its text names its pid) whose process is gone, or is another process now
#   (started after the hold was written), is stale: the script crashed before its full start-servers.ps1 run. The
#   watcher removes it at the start of a round (not with -Once, not while a full start runs) and logs HOLD-STALE
#   (<its text>). A hold file of stop-servers.ps1, or one with no pid, stays until a full start as before.
#   The owner's full stop (dev-kit's scripts/autostart.py, `dev-kit-autostart stop`; autostart-lib.ps1) pauses all that
#   a hold file does, and no start script ends it: STOP-ALL on (...), STOP-ALL off. During it only PC Service, the
#   sessions it names as kept and the talks of the owner (Test-TaskHeld) are brought back, with no turn, and Send-Wake sends nothing but the move ask (and the
#   message on a failed move) of a kept session (Test-SendHeld).
#   The same file may hold a saving mode for the weekly limit instead: what goes on then is in Test-SendHeld and Test-WorkHeld, and
#   saving-lib.ps1 closes sessions for it and brings them back.
#   Other sessions it touches only as the next items say; never one the owner started himself.
#   A lead whose project has no hard-ban lines on main is never started (start-servers.ps1 prints NO-BANS): no
#   HEAL try is counted, no HEAL-FAILED or GIVEUP; the watcher logs NO-BANS <name> (<reason>) once and sends it to
#   PC Service (the hub prepares .claude/hard-bans.json on the owner's yes; then runs `dev-kit-bans add-approved`), looks again every $NoBansRetryMin minutes, and starts the
#   lead once the bans are on main. A version restart of a running lead (restart-leads.ps1) is skipped the same
#   way and the lead keeps running.
# - A task session that a project lead registered as active (<DevKitStateDir>\<repo>-<hash>\sessions.json,
#   not a lead) and that Claude Code closed is brought back by `claude respawn <id>`. It is closed when
#   it is in `claude agents --json --all` with no pid and its state is not stopped (plugins/dev-kit/claude-facts.md,
#   "Other sessions listed as `blocked` or `done` in `claude agents --json`"), or its state is stopped and
#   ~\.claude\daemon.log (last 2000 lines) has a `bg retire <id>` line after the last `bg spawned <id>`
#   line (plugins/dev-kit/claude-facts.md, "Claude closes an idle background session after 8 h of waiting, 1 h
#   without Remote Control": a plain `claude stop` writes no retire line, so it is left alone). Two rounds in a row:
#   HEAL-TASK (the same hold file pauses it; HEAL-TASK-FAILED when the command exits with an error). At
#   most $MaxHeals respawns per hour per session, then GIVEUP-TASK (once, until it is seen alive again).
#   A hold keeps the closed count. Every live such session is pinned (~\.claude\jobs\pins.json, -PinFile; PINNED), and one
#   still closed $RetiredTellMin minutes after a `bg retire` gets RETIRED-IDLE (once, a PC Service event).
#   Brought back and pinned the same way: a session PC Service started for the owner (a file <StateDir>\started\<short id>,
#   its text the name; start-session.ps1) and the session of a project's `## schedule` section, between its slots too. One a
#   registry holds is the lead's business, not theirs (a taken-over active one counts as not held). A started one that was
#   archived in the Claude app stays closed (sync-app-titles.py --status; an unknown status does not hold it back).
# - The PC's memory (docs/features/share-pc-memory-between-projects.md): pc_memory.py decides who starts; its state is in
#   <StateDir>\memory. Each round runs its `serve` in the background (its own log: memory\memory.log), and every bring-back
#   below asks it first (`return`). A push it leaves (sessions wait over 10 minutes, or 5 at once) goes to a relay with a text for that chat
#   (Invoke-MemoryPush, PUSH-QUEUED memory-<id>).
# - Every bring-back of a lead, a task, started or scheduled session waits until $MinFreeMB MB of memory stay free after it (Claude
#   closes idle sessions below about 1024), so a respawn does not make Claude close the others: HEAL-WAIT <name> [<id>]
#   (<why>, the largest memory users), once per wait. All that fit come back in one round: pc_memory.py promises each its
#   size. One per round only when that script gave no answer. A session down for $SureSec s by the daemon log
#   (Test-LookAgain) needs no second round, and a round comes within seconds when one is needed (Wait-NextRound). Order: leads, sessions the owner talks in, the
#   other tasks. PC Service's server does not wait. A session closed on low memory is never given up: after $MaxHeals tries
#   in an hour the next one waits for the hour to pass. A lead that waits $RetiredTellMin minutes gets HEAL-WAIT-LONG (once,
#   a PC Service event), a session RETIRED-IDLE, but not while pc_memory.py keeps it waiting, whose push names it; a waiting task's `gone` line is not sent to its lead, who would end it for good.
#   The lead's own watcher (dev-kit-sessions watch) waits 300 s before it calls such a session gone,
#   so this watcher gets its chance first.
# - A live lead of the list or active task session that stopped on the usage limit (5-hour or weekly) keeps
#   its process and shows as blocked (plugins/dev-kit/claude-facts.md, "Other sessions listed as `blocked` or `done` in `claude agents --json`"), so it looks alive: LIMIT <name> <session id> (resets <time>) once per
#   stop, LIMIT-END when it goes on or is no longer live (a new watcher run logs a stop again). Its transcript tells (`sessions.py limited`, one call per round).
#   A respawn or restart would hit the same limit, and the session would wait for a message until the owner writes.
#   So once the reset time has passed by $LimitGraceSec s (at once when it is unknown), the watcher sends it one
#   message by the one-shot sender of the wakes below: `[EVT-<id>] Watcher: the usage limit that stopped
#   you has reset. ...` (go on with the task). Logged: LIMIT-RESUME <name> <session id> <event id> (try N),
#   LIMIT-RESUME-TAKEN when the id shows in its transcript at once (else the LIMIT-END of a later round tells it went
#   on). Not seen within $WakeConfirmSec s: sent again, at most $WakeMaxTries sends per session, counted on over
#   a new stop that comes with no LIMIT-END between (the resume turn hit the limit again; an unknown reset time
#   then waits $LimitRetrySec s), then LIMIT-RESUME-GIVEUP. A send the sender could not make (the account
#   still limited, no answer) counts no try: LIMIT-RESUME-FAILED <reason> (logged again only when the reason
#   changes), tried again after $LimitRetrySec s; still stopped $LimitFailHours h after the reset: GIVEUP. A name
#   that more than one live session has is not sent to: LIMIT-RESUME-SKIPPED. Like a wake, it sets the target's last
#   wake time and waits while a lead is marked ready. Not with -Once, while on hold or during a full start; the
#   sends of a round stop after $WakeSendBudgetSec s. While a stop is being resumed (not given up), its `limited` event line is not sent to the
#   lead (Invoke-WakePass): the lead hears of it only when the resume gave up. The resume marks live in memory: a
#   new watcher run sends the message again.
# - Any live session of the list (PC Service and the owner's own ones too, not the one-shot senders) whose turn stopped on another
#   Claude error (`sessions.py stopped`, one call per round; Invoke-ErrorCheck, not with -Once): ERROR-STOP <name>
#   <session id> (<error>). A stop older than $ErrorMaxAgeHours h when first seen is only marked (`; old, only marked`).
#   Claude Code often goes on by itself seconds after such a notice, so a session the list does not show idle is left alone.
#   $ErrorGraceSec s after the stop it gets one message by the one-shot sender (ERROR-RESUME <name> <session id> <event id>);
#   a send the sender could not make is no message: ERROR-RESUME-FAILED <reason> (again only when the reason changes), tried
#   again every $LimitRetrySec s until $LimitFailHours h after the stop; the push below is queued beside it after the third.
#   Its turn ended with an error again (`sessions.py turn`), or no reply began within $WakeConfirmSec s: one phone push
#   through another session (a stopped one only when every relay is), ERROR-PUSH <name> <session id> (<why>). A session with
#   no name, or with a name more than one live session has, gets only the push. Several waiting stops share one push; a session that went on leaves it. Later errors
#   are the same stop (no message, no push) until a turn ended without one (not stopped and idle in two rounds in a row):
#   ERROR-END <name> <session id>. Kept in wake-state.json ErrorStops, so a new watcher run sends nothing twice. Waits for
#   a hold, a full start and a lead marked ready as the resume above; the usage limit keeps its own path.
# - The same check finds a session that came back in a new process and left work undone (text `cut: <what>`): cut in the middle of a
#   turn, its background command or helper died with the process (Claude Code's own notice of it), or asked to stop for a PC restart
#   (<state>/restart-asked/<session id>, written by send-to-lead.ps1 -ForRestart). It gets a «go on» message $CutGraceSec s after its
#   start, on the same path as above. None for one that ran a turn since, waits for the owner or was interrupted by him.
# - A dev-kit lock file whose owner is gone is removed: UNLOCK (see Clear-StaleLocks).
# - A lead that runs on an older dev-kit version than the one installed (<DevKitDir>\.claude-plugin\plugin.json)
#   is restarted so it loads the new skills. The same for the other plugins the lead loads (plugin-versions.ps1: the
#   <name>@korov-dev keys, except dev-kit, pc-kit and agent-kit, that are true in the enabledPlugins of
#   ~\.claude\settings.json (user scope) or <project Path>\.claude\settings.json; version from plugins\<name>\.claude-plugin\plugin.json
#   next to dev-kit): the plugins the project enables. Below "extension" means any of them. The versions each lead process
#   started on are kept by pid and
#   process start time in <StateDir>\lead-versions.json: "version" is the dev-kit one, "ext" holds name ->
#   version of the extensions (LEAD-VERSION on a new entry; a process that started after a plugin.json was
#   last written gets the installed version, else "older"). An old entry with no "ext" adopts the installed
#   extension versions (no restart on upgrade), and so does an extension that has no stored version yet.
#   A lead that started on dev-kit $WakeMinDevKit or later keeps no session watcher (see the wakes below); for it
#   "idle" below also needs no task session of its registry live and busy (a restart would lose that session's
#   reports; Get-BusyTask). Restarts go through restart-leads.ps1 (-Name, or -Ready for a ready mark): RESTART-LEAD
#   <name> (<changed plugins>, <how>).
#   A lead stale in any plugin follows the release rules below. The restart request and the `ready` mark always carry
#   V, the installed dev-kit version (the lead's handshake only echoes the version of the `restart requested` line),
#   whichever plugin changed; a busy lead also restarts when `restart status` says `ready V <seconds>` with
#   less than 10 minutes (how: ready; a ready mark older or for another version is cleared: READY-EXPIRED).
#   In the saving mode a routine release waits for its end, and a critical one is told once to the lead of the DevKit repo, which
#   asks the owner (RESTART-ASK-OWNER <lead> (<release>)); after his yes the rules below go on (saving-lib.ps1, Test-SavingHoldsRestart).
#   Stale in any plugin (owner's rules, docs/features/start-leads-at-logon-and-heal-them.md): each release is marked critical or routine in the
#   plugin's own releases.json (<DevKitDir>\releases.json, plugins\<name>\releases.json; the agent that bumps the
#   version adds it; missing counts as routine). Per lead, pid and installed versions the watcher asks, for each
#   changed plugin, `sessions.py release --from <started version> --to <installed> --file <its releases.json>
#   --started <process start>` once (RELEASE-KIND <name> (dev-kit X -> V; <plugin> X -> Y): critical <version>:
#   <reason> | routine, with `, clean` after it for a clean one, below); one critical mark makes the change critical,
#   and one `"clean": true` mark (the `clean` line of the answer) makes it clean. The entry keeps
#   "staleSince", the local date this watcher first saw that pid stale in any plugin (a new pid starts fresh).
#   - A `ready V <seconds>` mark for the installed V (the lead itself, or restart-leads.ps1 -Ask) is honoured
#     whatever the kind, with less than 10 minutes: the lead wrote its 30-second warning into its chat just before
#     it marked itself ready, so a mark younger than $ReadyWarnSec s is waited out inside the round first; then
#     -Ready (how: ready). An older mark or one for another version: cleared, READY-EXPIRED (a stale mark for V is
#     asked again with `restart request`).
#   - Quiet means: status idle, no busy task session (as above) and `sessions.py quiet --id <session id>` says
#     quiet (the owner wrote nothing to the lead for 5 minutes and its last text to the owner is no open question).
#   - Routine: no restart and no request on the staleSince day (RESTART-DEFERRED <name> (dev-kit X -> V, routine,
#     until a later day), once per lead and V). On a later day it is restarted at its first quiet round (how: quiet),
#     onto the newest version; until then it waits in silence. A routine release is never asked for.
#   - Critical: quiet: restarted at once, silently (how: critical, quiet). Not quiet: a lead woken by message with
#     no open request for V gets `restart request --version V` (RESTART-ASKED <name> (dev-kit X -> V, critical,
#     <busy | idle, <task> working | owner active | open question | no transcript>), once; the `restart` event of the
#     wakes then reaches it): it finishes its step, writes the 30-second warning into its chat and marks itself
#     ready, which the ready mark above handles. An older lead (below $WakeMinDevKit; its own session watcher
#     exits 7 on a request of -Ask) is restarted only when quiet.
#   - A critical release of any plugin (the user-scope ones and the plugins the project enables too) is asked of a lead that is not
#     quiet the same way; any restart takes the pending versions of every plugin with it.
#   - Clean (owner's rule, docs/features/lead-keeps-running.md): a pending release of any plugin marked `"clean": true` in its
#     releases.json (it renames or changes something a running lead holds in its context) makes the change clean.
#     The timing stays by the kind above (routine: not on the staleSince day, then at the first quiet round; critical:
#     the same day), but when the change is due the lead is never restarted directly: it is asked with `restart request
#     --version V --clean` also when it is quiet (RESTART-ASKED <name> (<changes>, <kind>, clean, <quiet | why it is not
#     quiet>), once per lead and V; the `restart` event of the wakes then reaches it as `restart requested: V clean`)
#     and answers with a handoff (`handoff save`, then `handoff go`) in place of `restart ready`; the handoff move below
#     does the rest, a new process on the new plugin versions with a clean context. While the lead has a handoff
#     marker the version check waits (Invoke-CleanRestart). Fallbacks, so the lead is never worse off than with a plain
#     restart: CLEAN-FALLBACK <name> (<reason>) drops clean for that lead process and those versions and the rules above
#     go on, when (a) the handoff move failed (a marker whose move was tried: HANDOFF-FAILED / HANDOFF-TIMEOUT), (c) no
#     handoff marker and no ready mark came $CleanWaitSec s (600) after the request, or the lead gets no event messages
#     (dev-kit before $WakeMinDevKit, which has no wake). A dropped clean request is cleared, so a critical release asks
#     again the plain way. (b) A `ready V` mark (an old skill that answers the plain way, or restart-leads.ps1 -Ask on
#     its own) is honoured as above whatever the clean mark. While a handoff marker waits for its move (not tried yet)
#     the version check does nothing for a clean change, even after a fallback or with a ready mark: either the move
#     or the plain restart acts, never both. A handoff move and a plain restart after a clean change also drop the
#     pending `restart requested` lines of the lead (Remove-RequestLines), so the new process starts no needless handoff.
#   restart.json is cleared after a restart and after a failure, and a lead already on the installed versions has a
#   left-over one cleared (RESTART-CLEARED; checked once per pid). One try per lead per combined version (dev-kit
#   plus extensions); a failure is logged as RESTART-LEAD-FAILED (RESTART-LEAD-TIMEOUT for a run cut at its bound, see
#   HEAL above). The hold file and a running full start pause it,
#   as for HEAL (staleSince is still recorded).
# - Wakes: no Claude session keeps a watcher of its own (plugins/dev-kit/claude-facts.md, "The host kills a
#   background Bash run after 2 hours"); this watcher wakes PC Service and the leads by a cross-session message only when
#   something needs them. A pass after the heal work each round (not with -Once):
#   - Lead events: for each lead of the list with a Path that is live and whose process started on dev-kit
#     $WakeMinDevKit or later (lead-versions.json; "older" counts as below), `sessions.py --project <Path> check`
#     (the round's session list passed in env DEV_KIT_AGENTS_JSON) prints the events not delivered yet (gone,
#     finished, limited, stale, fill, restart, handoff, held: a permission prompt (Invoke-HeldPush pushes it), missed: a Manager's progress report overdue by its work time,
#     docs/features/task-time-left.md); each becomes a line for that lead (as the old watcher printed
#     it, `<kind>: <name> | <id> | <detail>`, or `restart requested: <V>` (`<V> clean` for a clean request), or
#     `handoff requested: <file>`) with a
#     `sessions.py mark` call run after delivery. A lead below that version keeps its own watcher and is skipped.
#   - PC Service events: each GIVEUP, GIVEUP-TASK, RETIRED-IDLE, RESTART-LEAD-FAILED, RESTART-LEAD-TIMEOUT and MOVE-FAILED line (and a HANDOFF-FAILED or HANDOFF-TIMEOUT whose lead may be live with an empty context) also goes to PC Service (the session list entry
#     named exactly PC Service, kind interactive). Once ever (wake-state.json), when PC Service is live, it is told that its
#     log watcher (watch-log.py) is retired and must not be armed again.
#   - Move ask (docs/features/catch-wasted-work.md): every live session the watcher knows (not PC Service, see below) is asked to move to a fresh context when it has been idle
#     $MoveQuietMin (50) minutes, before its one-hour prompt cache expires. Targets: (a) a lead (version as above) that is
#     live and idle, also while a task session of its registry works, and (b) a live registry session (an active record that is not a lead and not
#     an owner session, as HEAL-TASK walks them; a Manager, a `Discuss:` session) that the list shows idle. Both: the
#     transcript's last write and the last wake sent to it are older than $MoveQuietMin minutes, no wake for or from it
#     is pending, no handoff marker (the lead's `handoff status`, a registry session's `handoff status --session`, not
#     saved, go or paused) and it is not still covered by an earlier ask or move (wake-state.json MoveAsked: the lead's name or
#     the registry id -> the epoch of the last ask, or of the end of the last move; Test-MoveAskDue): a session asked
#     again only when its transcript got a write more than $MoveWorkAfterSec (10 minutes) after that, real work after
#     the ask's own turn, and it has then been idle $MoveQuietMin minutes again. So a session that was moved, or
#     answered the ask (moved or refused) and stays idle, is not asked every 50 minutes. Also its context must have
#     grown $MoveGrowTokens (50k) over its baseline (Test-MoveGrown; wake-state.json MoveBase: session id -> the size the
#     first size check saw while it was idle after its start or last move, logged MOVE-BASE <name> <id> <tokens>; a
#     /clear move gives a new id and so a new baseline): one move per growth, not per idle hour. And it must hold at least
#     $MoveMinTokens (150k; Get-MoveSizeWhy): a smaller one goes cold with no ask. The ask is a wake item (cause move, kinds move)
#     with `$MoveLine`: at a safe point (no helper or build running) the session runs
#     `continue-work-in-another-context save`, then `dev-kit-sessions handoff save [--session <its session id>] --file
#     <name> --pause` and ends its turn: it is moved at its next message ("Pause" below). Or it refuses with `dev-kit-sessions handoff refuse [--session <id>] --reason "<critical reason>"`
#     (sessions.py logs the refusal in refusals.jsonl and reports it as critical to the retro; the watcher does nothing
#     for a refusal). Logged: MOVE-ASKED <name> <short id> idle <N> min, then WAKE ... cause=move kinds=move and the
#     usual WAKE-SENT / WAKE-TAKEN. A session whose name more than one live session has is not asked (a message names
#     the session): MOVE-SKIPPED <name> <id> once. A closed talk is not asked (Get-TalkEnd); one that waits for the owner's yes to its end is. An unsent ask lapses when the session's transcript gets a row after
#     it (the owner talked with it meanwhile; Test-MoveAskStillDue): MOVE-LAPSED <name> <id>. An ask not taken after $WakeMaxTries sends is dropped, never pushed to
#     the phone (as the PC Service note). A lead answers the same way, with its own marker. TIMING: the
#     round is 60 s plus its work, so the ask goes out at 50-51 minutes idle and the session's handoff turn must start
#     before the cache expires at about 60; lower $MoveQuietMin if real moves do not start their handoff turn before
#     60 minutes (not measured yet).
#     PC Service is never asked to move: Claude Code's built-in auto compact keeps it short.
#   - Size: each round one `sessions.py size` call for the live leads, live task sessions and PC Service. A session at
#     $SizePushShare of its window or more gets one phone push (once per session id, wake-state.json):
#     PUSH-SIZE; all the sessions that pass it in one round share one push. Every $SizeLogMin minutes the call takes `--wakes <StateDir>\size-state.json` and each session
#     is logged: SIZE <name> <session id> <tokens> owner=N peer=N notify=N units=U.
#   - Limit notices (docs/features/wind-down-at-weekly-limit.md): when the usage log of the
#     status line (usage-log.jsonl in the folder of env DEV_KIT_USAGE_LOG, else ~\.claude\<Data of the paid-api slot>) changed since the
#     last look, or $LimitNoticeSec s passed since the last call (the `back` lines are time based), one
#     `<SpendKitDir>\scripts\limit_notices.py notices --mark <StateDir>\limit-notices.json --log <usage log>` call
#     (the thresholds and the once-per-window marks are its own). Each `notice | <week|five> | <threshold> | <pct> |
#     <reset epoch> | <text>` line becomes an event line (kind limitnote, no `sessions.py mark`) for every lead of the
#     list with a Path that is live, passes the gate of the lead events (Test-WakeLead) and works now ("Held" below),
#     merged into its message like any lead event; the names are kept in wake-state.json LimitNotified under `<limit>|<reset epoch>`. Logged:
#     LIMIT-NOTICE <limit> <threshold> <pct> leads=<names|none>[ held=<names>]. After the reset each `back | <limit> |
#     <reset epoch> | <text>` line goes the same way, only to the leads kept under its key, and the key is removed:
#     LIMIT-BACK <limit> leads=<names|none>[ later=<names>]. A key more than 8 days past its reset with no `back` line is
#     dropped. A failing call is logged once as a WARN.
#     A lead that was not live misses nothing (Invoke-LimitCatchUp, every round, no script call): the last notice of a
#     limit whose reset is still ahead (wake-state.json LimitLast, its threshold per lead in LimitTold) goes to each live
#     lead that has not had that threshold yet, once: LIMIT-NOTICE-LATE <limit> <threshold> lead=<name>. A `back` line
#     for a lead that got a notice but is not live at the reset waits in LimitBack until that lead is live:
#     LIMIT-BACK-LATE <limit> lead=<name>. Both drop 8 days past the reset, like the LimitNotified keys.
#     Held: a limit line never wakes a live lead that does nothing. A lead works when it is busy or a Manager of its registry
#     is live and busy (Get-BusyTask -Managers); a line is queued only when it can also go now (Test-LimitOpen: no talk, no
#     cooldown, nothing in flight). Otherwise it waits in the same LimitLast / LimitBack and goes, only the newest one and
#     logged as LATE, inside the next event or mail message sent to the lead (Add-HeldLimitLines), as its own message once
#     the lead works (Invoke-LimitCatchUp), or at the owner's next message: the held lines of each live lead are written to
#     <registry folder>\limit-held.json ({<session id>: [{id, text, until}]}), dev-kit's hook lead-mail-inject.py shows them
#     and notes the ids in limit-shown.json, which Read-LimitShown takes as told. A notice still held at the reset is
#     dropped. A `back` line goes at once, also to an idle lead, when it got the weekly notice of $LimitHoldWorkAt (90) or
#     more (it may hold long work or a retro run; LimitBack `Now` for one not live) or has an active Manager in its registry (it may have paused it).
#   - Retro due (docs/features/fix-agent-problems-in-the-retro.md): every $RetroDueSec s (900), while a lead of the list is live, one
#     `<RulesKitDir>\scripts\retro.py due --run-signals` call (stopped after $RetroDueWaitSec s, 120). Each `due | <project
#     folder> | <project root> | <reason> | <detail>` line (reason retro, critical, report or question) whose root is the
#     Path of a live lead (Get-NoticeLeads) becomes the event line `retro due: <reason> - <detail>` (kind retrodue) for it,
#     once per project, reason and day (wake-state.json RetroDue, keys older than 3 days dropped); a project with no live
#     lead is skipped (the lead reads its flag file at start). The message of a critical, report or question line carries a
#     mark: after the lead took it (the usual delivery check, or the phone fallback) `retro.py due --project <root> --mark
#     <reason>` stamps it as announced. Logged: RETRO-DUE <lead> <reason> (<folder>). A failing call is logged once as a WARN.
#   - Scheduled wakes (docs/features/scheduled-wakes.md; Invoke-Schedule): for every project folder of the list with a
#     `## schedule` section in its .claude/dev-kit.md (the lead need not be live), every $ScheduleSec s (60) one
#     `sessions.py --project <Path> schedule due --state <file>` call. A `wake` line: the named session is live and idle ->
#     one Send-Wake with the wake text (SCHEDULE-WAKE); busy -> kept and sent when it is idle, the slot is never dropped
#     (only the newest slot is ever due, so a wake missed while the PC was off is caught up once); not live -> once per slot
#     the lead line `schedule: <session> не запущена (<slot>)`. A `check` line (the check delay after the wake passed):
#     `sessions.py schedule word` looks for the code word in the assistant text of the session transcript written after
#     the wake (no model call); missing -> the lead line `schedule missed: <session> <date> - немає слова <word>`
#     (SCHEDULE-MISSED). Lead lines (kind schedule) are kept in wake-state.json Schedule ("<project folder>|<session>|
#     <slot>": Woke, Checked, Told, Out, Created) and queued only while the lead of that project is live; records older
#     than 3 days are dropped. A failing call is logged once as a WARN.
#   - Mailbox delivery (docs/features/session-mailbox.md; docs/tech/project-lead.md, "Mailbox"): for each lead checked above
#     (same version gate, same session list file) one `sessions.py --project <Path> mail due` call. Each JSON line
#     {to, to_id, ids, text} becomes one message (cause mail, kind mail) for the live lead or live registry session
#     whose session id is to_id (the move ask's targets), with the text as given (not cut per line, no instruction line)
#     and one mark that runs `sessions.py --project <Path> mail done --ids <ids>` after delivery. A letter already queued
#     (key mail|<letter id>) is not queued again; a grown batch replaces its unsent message, one in flight waits until
#     taken. An unsent mail message is held (kept) while this round's `mail due` does not list all its ids for its
#     receiver (a talk began, a handoff marker was saved), and none goes in a round whose `mail due` failed. Before the
#     first send of a mail message, and in each round that holds it, `mail ids` (once per project per round) must still
#     list all its ids, else it is dropped (MAIL-READ <target> <id>: the receiver read them itself); a message whose receiver now has
#     another session id is dropped too (MAIL-MOVED; the letters come again under the new id). A mail message not taken
#     is dropped, never pushed to the phone: its letters stay in the mailbox and come with the next `mail due`. A failing
#     call is logged once as a WARN. The talk rule of the letters is applied by dev-kit itself. A `next-due <epoch>` line
#     of `mail due` (a held letter's wait runs out or the talk ends then) and a letter file written since the round began
#     (`<DevKitStateDir>\*\mail\<id>\*.json`, a file listing) start the next round early: both are looked at every
#     $GoPollSec s between rounds (Wait-NextRound, Test-MailWake; no python call). A mail message holding a ГОТОВО
#     letter (a line `ГОТОВО from «`) skips $WakeCooldownSec; other messages keep it.
#   - Late merge reasons (docs/features/session-mailbox.md): after the mail due call, one `sessions.py --project <Path>
#     mail late` call per project (`--wake-failed <epoch>` when the last wake send to its lead failed, kept in memory
#     from the first failure until a send succeeds). Each JSON line {to, to_id, key, text} becomes one message (cause
#     late, kind task) for the live registry session to_id, the text as given, logged LATE <target> <key>; after
#     delivery a mark runs `mail late-mark --id <to_id> --key <key>`. A key already queued is not queued again; an
#     unsent message with another key for the same session is replaced. Not taken: dropped like a mail message (the
#     next `mail late` lists it again).
#   - Talk gate (point 5): before the first send of an event message to a lead whose kinds are only finished, limited,
#     fill, limitnote or retrodue, `sessions.py --project <Path> mail talk --id <lead session id>` (at most once per lead
#     per round); `talk` holds it (kept, sent once the answer is free; other messages of that lead may go meanwhile).
#     The fill ask of a session the owner talks in ("FILL ask" below) is held by its own talk the same way.
#     Any other kind (gone, stale, held, restart, handoff, movefailed, movewaits, missed) goes at once; a failing call counts as free.
#     No lead event waits for the night: a `missed` report at 03:00 wakes the lead too (owner, 2026-12-13, point 13).
#   The lines of one target are merged into one message (`[EVT-<id>] Watcher:`, the lines, one fixed
#   instruction line; control characters removed, each line cut at 300 characters, at most about 1500 per
#   message, more lines wait for the next one), kept in <StateDir>\wake-pending.json until delivered. At most
#   one message per target per round and one in flight per target, none within $WakeCooldownSec s of the last
#   send to it, none while on hold or during a full start (the hold file is looked at again before each send),
#   none to a lead whose `restart status` says ready (its -Ready restart would cut the turn handling the message;
#   it waits until after the restart). The sends of a round stop after $WakeSendBudgetSec s; the rest wait for
#   the next round. The output of every python call is read as UTF-8 (Cyrillic names). Send-Wake runs one
#   hidden one-shot `claude -p` (haiku, safe mode, only the SendMessage tool, permission mode bypassPermissions, the
#   one mode of every session of the plugin; plugins/dev-kit/claude-facts.md, "A one-shot `claude -p` delivers a
#   message into a running session") in <StateDir>\wake, the
#   prompt by stdin; it is stopped after $WakeWaitSec s; its json `result` says sent or failed. Logged: WAKE
#   <target> <id> cause=event|move|fill|note|mail kinds=<kinds> (first send), WAKE-SENT, WAKE-FAILED <reason> (a blank answer:
#   `empty result`). A send that fails as not reachable is sent once more after $WakeUnreachableRetrySec s (30) in the same
#   round: WAKE-RETRY (a stopgap: a SendMessage failure in Claude Code, cause unknown). A message
#   is delivered when `[EVT-<id>]` shows in the tail of the target's transcript (Find-Transcript: the linkScanPath of
#   the session's job in <jobs>\*\state.json whose sessionId or resumeSessionId is the id, env DEV_KIT_JOBS_DIR or
#   ~\.claude\jobs: a /clear keeps the job but writes a new file, whose id the session list then shows; else <projects>\*\<session id>.jsonl, env DEV_KIT_PROJECTS_DIR or ~\.claude\projects;
#   sessions.py finds transcripts the same way): WAKE-TAKEN <target> <id> (<s> s), then the marks run. Every WAKE* line (WAKE,
#   WAKE-SENT, WAKE-FAILED, WAKE-TAKEN, WAKE-FALLBACK) ends with ` [<session id>]` of the session the message goes to (of the relay for a
#   phone message) when it is known, and with nothing when it is not (the HANDOFF-ASKED and HANDOFF-WAIT lines below the same). Not
#   seen within $WakeConfirmSec s: sent again, at most $WakeMaxTries times; a target not live sends nothing.
#   After that, or after $WakeDownSec s not live: WAKE-FALLBACK, and the event lines go to the phone (a lead's:
#   «<lead> не взяв повідомлення» or «<lead> не на зв'язку»; PC Service's: «PC Service не піднявся - запусти його на
#   комп'ютері»; and the events; under 200 characters). A phone push is never a one-shot's own PushNotification:
#   a fresh session's push is refused (plugins/dev-kit/claude-facts.md, "A push from a fresh session is
#   refused"). So it is a message (`[EVT-<id>] Watcher: phone push
#   request.`, then the instruction to call PushNotification once with the next line and write nothing else,
#   then the text) to a relay: a live lead (an idle one first, any version, its MODE line for the mode, not one
#   marked ready; a paused one last of all), PC Service only when no such lead is live or a lead's send of this item failed or was not taken
#   within the confirm window (the item keeps that lead as RelayFailed: the next try goes to PC Service, else to another lead); never the session that did not take the
#   original message (plugins/pc-kit/rules/hub.md, "Phone push"). Logged: WAKE-SENT / WAKE-FAILED phone <id> via <relay>, WAKE-TAKEN phone
#   <id> via <relay> once the relay called PushNotification for it and the call has a result (`sessions.py turn`;
#   then the marks run). The relay's turn ended with no such call: WAKE-FAILED, and another session gets the request; after
#   $WakeMaxTries turns that ended plainly with no push it is dropped (the marks run): PUSH-DROPPED <id> <text>. A session with
#   an open error stop (above) relays only when no other can. A
#   relay that has the request and still works is waited for, at most $PhoneRetrySec s. No relay live: WAKE-FALLBACK-NONE, tried again
#   after $PhoneRetrySec s. Not in the relay's transcript: sent again after $WakeConfirmSec s, after $WakeMaxTries sends every
#   $PhoneRetrySec s (a size push too); events are never dropped. A move ask, a mail message or the PC Service note that is
#   not taken is dropped (WAKE-FAILED).
#   Dated pushes of other plugins (Invoke-PushQueue): `<dev-kit state folder>\push-queue\*.json` = { id, text, at, expires
#   (epoch s), needs, covers }. A file whose time came becomes a phone item (cause queued), sent as above; its id and the
#   ids it covers are then in wake-state.json PushSent and never sent again, and their files are removed. Several files may
#   hold one id, each with the wording of its own stretch of time. One whose `needs` id was not sent waits. Nothing goes
#   from $PushNightFrom to $PushNightTo o'clock or while on hold or during the full stop; a file past `expires` is dropped.
#   None of a benefit the owner pressed (Test-BenefitPressed; one already on its way is dropped: PUSH-PRESSED <push id>).
#   Logged: PUSH-QUEUED <push id> <evt id>, PUSH-EXPIRED <push id>. Written by rules-kit's claude_benefits.py.
#   An event message PC Service took is kept until its turn on it ends (Invoke-EventOutcome): a turn ended by an error with
#   no PushNotification call, which the error message above did not cure, is lost, so its lines go to the phone
#   (WAKE-FALLBACK); a plain end drops it.
# - FILL ask: the size check (Invoke-SizeCheck, Invoke-FillAsk) queues a lead event line (Add-WakeLine, kind fillself:
#   held while the owner talks, retried like events, dropped from the queue when the lead moves) with `$FillLine` to a live lead (not a task session, not PC Service) whose context reached $FillLimit (0.33; 0.40 for a heavy chat, which `sessions.py size` names by `limit=`) of its window
#   and that has no handoff marker (`handoff status` none): once, and again after $FillGrow (0.10) of the window more, or past
#   the limit anew after a compaction (Test-FillDue; wake-state.json FillAsked: session id -> epoch, FillTokens: -> its lowest
#   size since; ids no longer live are dropped, a move gives a new id). For the sessions below `check` keeps the same rule. Logged FILL-ASKED <name> <id> <tokens>. The lead then
#   saves a handoff (no --go) and the move below runs; so the move no longer depends on its own `fill --self`.
#   A session the owner talks in ($TalkNamePattern: `Discuss:`, `Design:`, `Interaction:`) and a Manager
#   ($ManagerNamePattern: `M:`) are told themselves too: the `fill` line that `sessions.py check` prints for one becomes a
#   message to that session (cause fill, `$TalkFillLine` or `$ManagerFillLine`, Invoke-SessionFillAsks), never a line for
#   its lead; a Manager answers its lead with the handoff file's name, and the lead starts the fresh one. The `fill:` line
#   of a registry session with any other name still goes to the lead. Held while the owner
#   talks in it, dropped when it moved or saved a handoff meanwhile or its talk is at its end (Get-TalkEnd), and marked only once taken, so one that is not
#   taken is queued again, never pushed to the phone. Its own go then waits until it is at rest (Test-WatcherAskedGo, Test-SessionAtRest).
#   Logged FILL-ASKED <name> <registry id> <percent> of <window>.
# - Pause: a session that answered the idle move ask (`handoff save --pause`; `handoff status` says `paused <file> <s>`)
#   keeps its chat and does nothing until something needs it. MOVE-PAUSED <name> <file> once per marker (in this run). A
#   paused marker is not moved, asked, told as waiting (HANDOFF-WAIT, `move waits:`) or restarted, for hours if need be; a
#   paused lead that is down comes back by HEAL as a plain resume, its marker kept. The owner's message, or one from
#   another session, is kept by dev-kit's hook, which turns the marker into a go. A message of this watcher (letter, event
#   line, schedule slot, phone push with no other relay) does the same right before its send, with `handoff go`:
#   MOVE-WOKEN <name> <file> (<cause>), Invoke-PauseWake. It stays queued with no try counted and goes after the move, which
#   the next round makes at once (`go_at` lies 30 s back; no wait for idle, Read-Marker `woken`); a letter is then queued
#   anew for the new session id. Not woken for a move, fill, handoff or restart ask. A woken marker that still stands after
#   $PauseHoldSec s is a move that failed or never began: a live session with no other message on its way gets one
#   message ($UnmovedLine, cause unmoved), so dev-kit's hook gives it the kept messages in its old chat (Invoke-Unmoved).
# - A lead whose context reached that limit saves a handoff file and a marker (`sessions.py handoff save --file <name.md>
#   [--go]`, handoff.json next to its registry; the project-lead skill's "Restart the Lead"). A pass after its version check
#   each round (Invoke-HandoffCheck; not with -Once, not while the hold file or a full start runs, not while NO-BANS
#   blocks that lead) reads `handoff status` for each live lead: none (the in-memory marks of that lead are dropped) or
#   `saved <file> <s>` (seconds since the save) / `go <file> <s>` (seconds since `handoff go`). The move works like a
#   release restart, with no question to the owner (docs/features/lead-keeps-running.md; Get-HandoffWhy):
#   - `saved`: moved silently when the lead is quiet as for a release restart (status idle, no busy task session,
#     `sessions.py quiet` says quiet; Get-LeadActivity) and no message was sent to it for $HandoffWakeQuietSec s
#     (wake-state.json LastWake: a just-sent message is not handled yet). Busy or just woken: it waits. Not quiet for
#     another reason (a task working, owner active, open question, no transcript): a lead woken by message is asked
#     once (`sessions.py handoff request`; HANDOFF-ASKED <name> <file> (<reason>) [<session id>] when newly asked; the `handoff` event
#     of the wakes then reaches it as `handoff requested: <file>`): it brings its step to a safe point, writes its
#     30-second warning into its chat and runs `handoff go`. While the owner keeps writing, the move waits.
#     At rest here and below (Test-SessionAtRest): idle, or its turn over with only background commands running; they
#     outlive the move, and the load prompt names them (Get-ShellNote).
#   - `go` (the lead after its warning, or on the owner's word): moved once the lead is at rest and $ReadyWarnSec s have
#     passed since the go (the rest is waited out inside the round); the message quiet does not apply and a go never
#     expires. One that waits $MoveWaitTellSec s is told once: MOVE-WAITS <name> <file> (<why>, <N> min) and the event line
#     `move waits: <name> | <file> | <N> min, <why>` to that lead (Send-MoveWaits).
#   Not moved yet: HANDOFF-WAIT <name> <file> (<reason: the why above>) [<session id>] once per marker. To move: the hard-ban gate is checked first (resume-lib.ps1
#   Get-LeadPermissionMode; a lead that could not be started again is not stopped: NO-BANS as for a restart), then the
#   session list is read again right before the stop (a local copy; the lead must still be live with the same short id,
#   the job's, which stays while the sessionId the list shows changes with each move, and pass the same check), then
#   `claude stop <short id>` and a wait up to $HandoffStopWaitSec s until no background
#   entry of that name has a pid and no claude.exe process holds one of its ids (Get-SessionProcessIds,
#   Get-JobSessionIds). Then `start-servers.ps1 -Only <name> -Handoff <file> -HandoffSessionId <session id>` (the id the
#   list shows; start-servers.ps1 resumes by the job's own id) moves it
#   without a new session, so no phone push (docs/features/lead-keeps-running.md): /clear, then a resume with the handoff prompt; on
#   any failure it logs HANDOFF-FALLBACK <name> <reason> and starts a fresh lead (one push; see start-servers.ps1). No
#   session id: HANDOFF-FALLBACK <name> no session id, and the fresh start at once. `Resumed lead: <name>` (moved) or
#   `Started lead: <name>` (fresh): `handoff clear`, LastWake of the lead set to now, the `handoff requested` lines of
#   its pending messages dropped, sent but not seen ones too (Remove-RequestLines; the `restart requested` lines too), then HANDOFF-CLEAR <name> <session id before the move> <file> (moved; the
#   size push mark of that id is dropped, the list shows a new id from now on) or HANDOFF <name> <old session id> <file>
#   (fresh). Lookups by the list's sessionId (transcripts, size, quiet, limits) follow the new id through the job state.
#   `NO-BANS <name> `: Register-NoBans. Any other output: HANDOFF-FAILED <name>: <output> (Write-MoveProblem);
#   a stop that did not finish in time: HANDOFF-FAILED <name>: still running after the stop. A start-servers.ps1 run
#   still going after $HandoffMoveWaitSec s (a hung /clear, resume or fresh start) is stopped with its child processes
#   (Invoke-Bounded) and logged as HANDOFF-TIMEOUT <name> (Write-MoveProblem); it is a failed move.
#   A timed-out or failed run (not NO-BANS) may have been cut after its /clear, with the lead live in an empty
#   context: it gets one recovery (Invoke-HandoffRecover): every live entry of the lead is stopped and waited for,
#   then `start-servers.ps1 -Only <name> -Handoff <file>` (no session id: a fresh lead with the handoff prompt, same
#   bound). `Started lead: <name>` counts as a move (as above) and logs HANDOFF-RECOVERED <name> <session id> <file>;
#   else the HANDOFF-TIMEOUT or HANDOFF-FAILED line ends with `; recovery: <its output>`. A failed move keeps the marker and is
#   not tried again for that marker until the watcher restarts (in memory, key name and file; a new file name, or a
#   marker that was cleared and saved again, is a new try); the next round's HEAL brings a lead that is down back
#   with the handoff (HEAL above). After the stop the round's session list is read again, so the rest of the round sees
#   the new lead.
# - A registry session (Manager, `Discuss:` session) that left a marker (`sessions.py handoff save --session <id> --file
#   <name.md> [--go]`, `handoff-<id>.json` in its registry's folder; the answer to a fill ask, its own wish, or a woken pause) is
#   moved to a fresh context the same way, as a plain `--bg` job, by Invoke-TaskMoveCheck (once per round, after the
#   leads; not with -Once, not on hold or during a full start). Read under the registry id and under the id the list
#   shows (Get-TaskMarker; sessions.py runs for the record's worktree). Moved when it is at rest (above): `go` at once
#   (no 30-second warning, nobody talks to it), `saved` unless a message was sent to it less than $HandoffWakeQuietSec s
#   ago, and, unless the owner asked for the compact himself, once his last message is answered and read (Start-MoveHold;
#   from then on dev-kit's hook holds a message for the new chat, and what was said after the go goes into the load prompt,
#   Get-GoCarryOver); else HANDOFF-WAIT <name> <file> (<busy | just woken>) [<session id>] once per marker (a go: MOVE-WAITS too, its line to the Lead of the session's project). Then, the lead's way (the session list is
#   read again right before the stop: the same short id, still idle): `claude stop <short id>` and the wait
#   (Wait-HandoffStopped, bounded by $HandoffStopWaitSec), `claude --bg --resume <job id> -- /clear`, a wait up to
#   $HandoffClearWaitSec s until that turn ended (Test-ClearEnded) and the app link is back (Wait-LinkBack), stop and wait again, `claude --bg --resume <job id> --
#   "/continue-work-in-another-context load <file>"` (Get-TaskLoadArgs; no other flag on a resume; each resume bounded by
#   $TaskResumeWaitSec s, a copy `claude` started instead is stopped and removed), and the job must show in the session
#   list again within $TaskComeBackWaitSec s. Then `sessions.py rekey --old <registry id> --new <session id the list shows
#   now>` (a /clear gives the job a new session id), `handoff clear --session` for each id the marker may be under, its
#   LastWake set to now, the move asks still pending for it dropped, and MOVE <name> <old session id> <file>. The /clear
#   step failing (no job state, the resume failed, its turn did not end, the stop after it did not finish): MOVE-FALLBACK
#   <name> <reason>, the job is stopped and resumed with the load prompt only, so its old context stays and nothing is lost.
#   The first stop not finishing, the load resume failing or the job not coming back: Write-Critical MOVE-FAILED <name>:
#   <why> (PC Service gets it) and, once per marker, the Lead of the session's project (the servers.psd1 lead whose registry
#   folder is the session's) gets the event line `move failed: <session name> | <handoff file>` like its other event
#   lines (Write-MoveFailed), so it starts a fresh session from that handoff; the marker stays and is not tried again for that marker until the watcher restarts (in memory,
#   key registry id and file).
# - Live records (docs/tech/record-store.md, "Live records"; records-lib.ps1 Write-Record: one JSON line each, appended to
#   <records folder>\live.jsonl: env RECORDS_DIR, else ~\.claude\records; nothing in a test run, i.e. with its own
#   -StateDir or -DevKitStateDir and no RECORDS_DIR): kinds wake_state (a change of wake-state.json: per target, only the
#   changed keys), wake_pending (a wake message added, merged, dropped or turned into a phone push, with why), agent_state
#   and agent_id_flip (the round's `claude agents --json --all` against the last one: a session appeared, went, changed
#   its state or alive flag; the sessionId of one job changed), decision (a choice no log line explains: a wait, a skip, a
#   hold; the same reason of one target and decision is written once, a flipping wait at most once per
#   $DecisionGapSec s; a code in `reason`, the numbers in other keys), send_usage (send-lib.ps1: the cost and usage of
#   each one-shot send, never its text). sessions.py writes registry, handoff, restart and size_state the same way.
#   The import: at the end of a round (not with -Once, after the wake pass, so a wake is never held up) `python -I -X utf8
#   <DevKitDir>\scripts\records\records.py import --quiet --max-seconds 40` (Invoke-Bounded, stopped after
#   -RecordsImportWaitSec s, 60): at most every -RecordsImportSec s (300), but every round while servers.log is within 10%
#   of its 1 MB rotation, so a rotation loses no line. No script there, or a test run with no RECORDS_DIR: nothing. A
#   failure is a WARN once and never breaks the round.
# - Session titles (docs/features/session-titles-show-state.md): after the wake pass (not with -Once), at most every
#   -TitleSweepSec s (60), `python -I -X utf8 <DevKitDir>\scripts\title_count.py sweep` (Invoke-Bounded, stopped after
#   $TitleSweepWaitSec s; it bounds itself to 43 s) repairs the titles the Claude app shows. It wakes no session and calls
#   no model. Its `TITLE <old> -> <new> <bridge id>` lines go to the log; `TITLE-FAILED <name> <bridge id>: <reason>` and a
#   run that failed as a whole are a WARN once, until it succeeds again. No script there (an older dev-kit), or a test run
#   with no DEV_KIT_SESSIONS_API: nothing. A failure never breaks the round.
# - An empty PC Service session (service_session.py): hooks/hub-rules.py leaves one in service-session.json (`empty`) when
#   the old conversation came back, or when the server opened a spare one beside it at its start. After the title sweep, at most every $ServiceTidySec s, `service_session.py tidy`
#   archives it, so the phone lists one PC Service; never one with an owner message. Its SERVICE-EMPTY-* lines go to the
#   log, a failure as a WARN once. A test run with no DEV_KIT_SESSIONS_API: nothing.
# - Its own code and its list: it takes a fingerprint (SHA-256) of this script, the scripts it dot-sources
#   (plugin-versions.ps1, resume-lib.ps1, send-lib.ps1, records-lib.ps1, state-lib.ps1, proc-lib.ps1) and -ConfigFile (servers.psd1) at start. When the fingerprint differs and was the same in the previous round
#   (the file is stable, not in the middle of a git merge), the new files are parse-checked (the list
#   must also load and name a Session in every row): with an
#   error WATCH-RESTART-SKIPPED <reason> is logged once (it tries again only when the fingerprint changes
#   again); otherwise WATCH-RESTART <old pc-kit version> -> <new> (pc-kit plugin.json; version+short hash when
#   the versions are equal) is logged, a fresh copy is started the way start-servers.ps1 starts it (hidden,
#   the same parameters, detached through WMI: proc-lib.ps1 Start-Detached, so its parent pid is never this
#   process, which exits and whose pid a later child may get) and this one exits, but only after the new copy wrote its own "WATCH started" line
#   (waits up to 20 s; WATCH-RESTART is logged then, after that line). A copy that exits or stays silent is
#   stopped if it still runs and WATCH-RESTART-SKIPPED <reason> is logged: this copy keeps running the old
#   code and tries again only when the fingerprint changes. Checked at the end of a round, never while a full start-servers.ps1
#   run is going on; a hold file does not stop it. The watcher has no single-instance guard of its own
#   (start-servers.ps1 only looks for a running one), so nothing is released. State kept in memory only is
#   lost: HEAL/HEAL-TASK try counts and GIVEUP marks (a still-down entry gets up to $MaxHeals more tries), the
#   one-try-per-version marks of leads (a failed lead restart is tried once more), the usage-limit marks (LIMIT
#   is logged again) and the "seen" lists (STATE lines again, as at any start). The wake files stay on disk and
#   the new copy goes on with them: wake-pending.json (undelivered messages and their marks), wake-state.json
#   (the PC Service note, the size pushes, the last send per target), size-state.json (the `size --wakes` offsets) and
#   limit-notices.json (the limit notices already sent);
#   only the time of the last SIZE lines is lost (they are logged again at once).
# start-servers.ps1 starts it at logon in a hidden window. -Once: one check, then exit; -Rounds N:
# N checks, then exit (both for tests; -Once never restarts anything, touches restart.json or wakes anyone).
# A scheduled task (start-servers.ps1, "pc-kit watcher guard") runs ensure-watcher.ps1 every 5 minutes: a watcher that
# is gone is started again (WATCH-REVIVED), one whose state files stopped changing is logged (WARN ... silent since).
# A run stopped on its time bound (Invoke-Bounded) has its tree stopped by proc-lib.ps1 Stop-ProcessTree: only true
# descendants (created no earlier than their parent), never this watcher or its ancestors.
# -RestartExe: the program that starts the new copy (default powershell.exe; for tests).
# -WakeExe: the program of the one-shot sender (default: claude from PATH); -SessionsPy: the sessions.py it calls
# (default: <DevKitDir>\scripts\sessions.py); -WakeConfirmSec, -WakeCooldownSec, -WakeDownSec: the waits of the
# wakes; -HandoffStopWaitSec: the wait for a stopped lead to be gone; -HandoffClearWaitSec: the wait for the /clear turn
# of a handoff move to end (default 120; both passed on to start-servers.ps1); -ReadyWarnSec: the age a ready mark or a
# handoff go must reach before its restart or move (default 30, the lead's warning; all for tests). -HealWaitSec: the
# longest a HEAL or HEAL-TASK run may take (default 300; for tests). -LeadRestartWaitSec: the longest a restart-leads.ps1 run
# may take (default 600: its wait for the stopped lead, up to 60 s, plus a full start; for tests). -HandoffMoveWaitSec:
# the longest the start-servers.ps1 -Handoff run of a handoff move may take (default 600: the /clear wait, up to 120 s,
# two stop waits, up to 60 s each, and the fallback's fresh start; for tests).
# -ConfigFile / -StateDir / -DevKitStateDir / -DaemonLog: another server list, pc-kit state folder,
# dev-kit state folder and Claude Code daemon log (for tests with a throwaway lead).
# -LimitGraceSec: the wait after a usage-limit reset before the resume message (default 180; the reset time is cut to
# the minute); -LimitRetrySec: the wait after a resume send the sender could not make (default 900; both for tests).
# -ErrorGraceSec: the wait after a stop on a Claude error before its message (default 120; for tests).
# -CleanWaitSec: the wait for a lead's handoff or ready mark after a clean request before clean is dropped (default 600;
# for tests). -TaskResumeWaitSec: the longest one `claude --bg --resume` of a task session move may take (default 120);
# -TaskComeBackWaitSec: how long a task session resumed with its load prompt may take to show in the session list again
# (default 30; both for tests).
# -RecordsImportSec: the time between the imports of the records store (default 300); -RecordsImportWaitSec: the longest one
# may take (default 60; both for tests). -TitleSweepSec: the time between the session title sweeps (default 60; for tests).
# -DevKitDir: the dev-kit plugin folder (default: ..\..\dev-kit next to this plugin); it holds
# .claude-plugin\plugin.json (the installed version), scripts\sessions.py, scripts\title_count.py and scripts\records\records.py.
# -SpendKitDir: the folder of the plugin that fills the paid-api slot (default: Get-SlotPlugin in plugin-versions.ps1);
# it holds scripts\limit_notices.py, which the limit notices run.
# -RulesKitDir: the folder of the plugin that fills the retro slot (default: Get-SlotPlugin); it holds scripts\retro.py
# (its command; its plugin name is the Tool of a retro mark), which the retro due check runs. -RetroDueSec: the time between those checks (default 900); -RetroDueWaitSec: the longest one may take
# (default 120; both for tests). -ScheduleSec: the time between the scheduled-wake calls per project (default 60; for tests).
# -PushNightFrom / -PushNightTo: the hours with no queued push (defaults 23 and 8; the same number twice: none; for tests).
# -MinFreeMB: the free memory needed before a session is brought back (default 1536; 0, no wait, in a run with its own state folder).
# Keep this file saved as UTF-8 with BOM (plugins/dev-kit/claude-facts.md, "Windows PowerShell 5.1 misreads
# Cyrillic in a script saved without a BOM").
param([int]$IntervalSec = 60, [switch]$Once, [int]$Rounds = 0, [int]$MaxHeals = 3,
    [string]$ConfigFile, [string]$StateDir, [string]$DevKitStateDir, [string]$DaemonLog, [string]$DevKitDir,
    [string]$SpendKitDir, [string]$RulesKitDir, [int]$RetroDueSec = 900, [int]$RetroDueWaitSec = 120, [int]$ScheduleSec = 60,
    [string]$RestartExe = 'powershell.exe', [string]$WakeExe, [string]$SessionsPy,
    [int]$WakeConfirmSec = 120, [int]$WakeUnreachableRetrySec = 30, [int]$WakeCooldownSec = 120, [int]$WakeDownSec = 600, [int]$HandoffStopWaitSec = 60,
    [int]$ReadyWarnSec = 30, [int]$HandoffClearWaitSec = 120, [int]$HealWaitSec = 300, [int]$LeadRestartWaitSec = 600,
    [int]$HandoffMoveWaitSec = 600, [int]$LimitGraceSec = 180, [int]$LimitRetrySec = 900, [int]$ErrorGraceSec = 120, [int]$CleanWaitSec = 600,
    [int]$TaskResumeWaitSec = 120, [int]$TaskComeBackWaitSec = 30, [int]$RecordsImportSec = 300, [int]$RecordsImportWaitSec = 60, [int]$TitleSweepSec = 60, [int]$GoPollSec = 5, [string]$PinFile, [int]$RetiredTellMin = 30, [int]$MinFreeMB = 1536,
    [int]$PushNightFrom = 23, [int]$PushNightTo = 8, [int]$StartHoldSec = 30)

# A run with its own state folder is a test: its live records go nowhere unless env RECORDS_DIR says (records-lib.ps1).
$RecordsOff = $PSBoundParameters.ContainsKey('StateDir') -or $PSBoundParameters.ContainsKey('DevKitStateDir')
if ($RecordsOff -and -not $PSBoundParameters.ContainsKey('MinFreeMB')) { $MinFreeMB = 0 }  # a test does not hang on this PC's memory
$MemoryPy = Join-Path $PSScriptRoot 'pc_memory.py'
. (Join-Path $PSScriptRoot 'plugin-versions.ps1')
. (Join-Path $PSScriptRoot 'resume-lib.ps1')  # Get-SessionProcessIds, Get-JobState, Get-LeadPermissionMode, $HandoffNamePattern
. (Join-Path $PSScriptRoot 'records-lib.ps1')  # Write-Record, Test-RecordsOn
. (Join-Path $PSScriptRoot 'send-lib.ps1')  # Get-CleanLine, New-WakeId, Send-Wake
. (Join-Path $PSScriptRoot 'state-lib.ps1')  # Get-PcKitStateDir
. (Join-Path $PSScriptRoot 'proc-lib.ps1')  # Stop-ProcessTree, Start-Detached, Get-WatcherCommandLine
. (Join-Path $PSScriptRoot 'autostart-lib.ps1')  # Get-AutostartStop, Test-AutostartStopped, Test-AutostartBlocks, $TalkNamePattern
. (Join-Path $PSScriptRoot 'saving-lib.ps1')  # Invoke-SavingTick, Invoke-SavingSweep, Invoke-SavingReturn
$scriptParams = @{} + $PSBoundParameters  # what the new copy gets on a WATCH-RESTART
$CodeFiles = @($PSCommandPath, (Join-Path $PSScriptRoot 'plugin-versions.ps1'), (Join-Path $PSScriptRoot 'resume-lib.ps1'),
    (Join-Path $PSScriptRoot 'records-lib.ps1'), (Join-Path $PSScriptRoot 'send-lib.ps1'),
    (Join-Path $PSScriptRoot 'state-lib.ps1'), (Join-Path $PSScriptRoot 'proc-lib.ps1'),
    (Join-Path $PSScriptRoot 'autostart-lib.ps1'), (Join-Path $PSScriptRoot 'saving-lib.ps1'))  # this script and what it dot-sources

if (-not $DaemonLog) { $DaemonLog = Join-Path $env:USERPROFILE '.claude\daemon.log' }
if (-not $DevKitDir) { $DevKitDir = Join-Path $PSScriptRoot '..\..\dev-kit' }
$DevKitDir = [IO.Path]::GetFullPath($DevKitDir)
$SpendSlot = Get-SlotPlugin 'paid-api'  # the plugin that fills the paid-api slot (plugin-versions.ps1), or $null
if (-not $SpendKitDir) { $SpendKitDir = if ($SpendSlot) { $SpendSlot.Dir } else { Join-Path $PSScriptRoot '..\..\paid-api-none' } }
$SpendKitDir = [IO.Path]::GetFullPath($SpendKitDir)
if (-not $RulesKitDir) {
    $retroSlot = Get-SlotPlugin 'retro'
    $RulesKitDir = if ($retroSlot) { $retroSlot.Dir } else { Join-Path $PSScriptRoot '..\..\retro-none' }
}
$RulesKitDir = [IO.Path]::GetFullPath($RulesKitDir)
$RetroTool = Get-PluginName $RulesKitDir  # the Tool of a retro due mark (Invoke-RetroDue, Invoke-WakeMarks)
if (-not $SessionsPy) { $SessionsPy = Join-Path $DevKitDir 'scripts\sessions.py' }
if (-not $WakeExe) {  # an Application: claude.exe or claude.cmd, never the npm claude.ps1 that Start-Process cannot run
    $WakeExe = [string](Get-Command claude -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
}
# The claude program for `claude respawn` (Invoke-Bounded needs a file, not the PowerShell command lookup).
$ClaudeExe = [string](Get-Command claude -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if (-not $ClaudeExe) { $ClaudeExe = 'claude' }
$WakeMinDevKit = '0.1.78'  # a lead that started on this dev-kit or later keeps no session watcher: it is woken by message
$NoBansRetryMin = 10       # a lead blocked by missing hard bans is looked at again after this
$WakeMode = 'bypassPermissions' # the one permission mode of every session of the plugin (the sender's too)
# PC Service's own session runs in auto mode, whatever the server's --permission-mode, and holds (never takes) a
# message from a bypassPermissions sender; one from a default-mode sender it takes (seen 2026-11-23, plugins/dev-kit/claude-facts.md).
$ServiceWakeMode = 'default'
$WakeMaxTries = 3         # sends of one message before the phone fallback
$TalkHoldKinds = @('restartask', 'finished', 'limited', 'fill', 'limitnote', 'retrodue', 'retrocritical')  # event kinds held while the owner talks with the lead
$WakeWaitSec = 60          # a one-shot sender still running after this is stopped
$PhoneRetrySec = 600       # a failed phone push is tried again after this
$WakeSendBudgetSec = 180   # the sends of one round stop after this; the rest wait for the next round
$LimitFailHours = 12       # a usage-limit resume whose sender made no send this long after the reset gives up
$CutGraceSec = 20          # a session back in a new process gets its «go on» message this long after its start
$ErrorMaxAgeHours = 1      # a stop on a Claude error older than this when first seen is only marked as handled
$HandoffWakeQuietSec = 120 # a lead that saved a handoff (not go) is moved only when it was last sent a message at least this long ago (a just-sent one is not handled yet)
$LimitHoldWorkAt = 90      # from this weekly notice on a lead may hold long work or a retro run: its reset line goes at once (docs/features/wind-down-at-weekly-limit.md)
$SizePushShare = 0.7       # a conversation at this share of its window gets one phone push
$SizeLogMin = 10           # minutes between the SIZE lines
$LimitNoticeSec = 300      # the limit notices script is called at least this often (its `back` lines are time based)
$RetroMarkWaitSec = 60     # the longest one `retro.py due --mark` call may take
$DecisionGapSec = 600      # a wait that flips with every turn (Write-Decision -Gap) is written at most this often per target
$ServiceTidySec = 600      # the time between two tries to archive an empty PC Service session
$TitleSweepWaitSec = 50    # the longest one title sweep may take (it stops itself after 43 s)
$RecordsLogShare = 0.9    # the import runs every round while servers.log is at this share of its rotation size or more
# A session idle this long is asked to move to a fresh context before its one-hour prompt cache expires (plugins/dev-kit/
# claude-facts.md, "A main session's prompt cache lives about one hour"). The ask starts at 50-51 minutes (the round is
# 60 s plus its work); the session's handoff turn must start before the 60. Lower this when real moves do not start
# their handoff turn before 60 minutes (not measured yet). {P}: ` --project "<project folder>"`, before the subcommand
# (the lead's folder, a registry session's worktree; a session that runs the command from its handoffs folder would
# leave the marker where the watcher never looks, L: Zhratva 2026-11-30); {S}: ` --session <id>` for a registry session.
$MoveQuietMin = 50
$MoveColdMin = 58   # during the owner's full stop a kept session idle this long is not asked: its cache is about to expire
$MoveWorkAfterSec = 600  # a session asked or moved is asked again only after a transcript write this long after that (real work), then 50 idle minutes again
# A session is asked to move only when its context grew this many tokens over its baseline: the size the first SIZE
# check saw while the session was idle after its start or last move (wake-state.json MoveBase, by session id; a /clear
# move gives a new id, so a new baseline). One move per growth, not per idle hour (docs/features/lead-keeps-running.md).
$MoveGrowTokens = 50000
# No session is asked to move while its context holds fewer tokens than this: a fresh one holds about 120k itself, so such a
# move mostly costs more than it saves (docs/findings/custom-compact-payback.md). It goes cold with no ask and no pause.
$MoveMinTokens = 150000
$MoveWaitTellSec = 900  # a go that waits this long is told once (Send-MoveWaits)
$MoveGoAnswerSec = 900  # a go within this long after a move ask of the watcher answers that ask (Test-WatcherAskedGo)
$PauseHoldSec = 300  # after the wake of a paused session dev-kit's hook still keeps its messages this long (compact_pause.py)
$UnmovedAgainSec = 1800
$UnmovedLine = 'The compact of your pause did not happen (handoff file: {0}). The messages written to you meanwhile were kept and come with this one: answer them now. Only if this chat is empty, first run continue-work-in-another-context load {0}.'
$PauseAskKinds = @('fillself', 'handoff', 'restart')  # event kinds that only ask a lead to move or restart: they do not wake a paused one
$MoveLine = 'MOVE idle: you have been idle 50 min and your cache expires at 60. At a safe point (no helper or build running; leave a server or watcher running in the background: it survives the move) run continue-work-in-another-context save, then dev-kit-sessions{P} handoff save{S} --file <its file name> --pause, and end the turn with exactly the last text that command prints (one line or two): the watcher moves you at your next message, not now. Refuse only when the move would lose work or a decision the handoff cannot carry: dev-kit-sessions{P} handoff refuse{S} --reason "<that reason>".'
# A lead whose context reaches this share of its window is told to save a handoff, again after $FillGrow more ($FillLine,
# Invoke-SizeCheck), so its move no longer waits for the lead's own `dev-kit-sessions fill --self` (owner, 2026-11-23:
# past a third a long session costs more than a fresh one). {0}: percent, {1}: window, {P}: as in $MoveLine.
$FillLimit = 0.33  # a chat with a heavy reload has a higher one: fill_limit of sessions.py, given by `size` as `limit=`
$FillGrow = 0.10  # as FILL_GROW of sessions.py
$FillLine = 'FILL self: your context passed the fill limit of its window ({0}% of {1}). Do "Restart the Lead" step 1 now with no OVER needed: continue-work-in-another-context save, then dev-kit-sessions{P} handoff save --file <its file name> (no --go); the watcher moves you when quiet or sends handoff requested.'
# The same for a session the owner talks in ($TalkNamePattern, autostart-lib.ps1), which moves by its own marker. {0}: `<percent> of <window>`; {P}, {S}: as in $MoveLine.
$TalkFillLine = 'FILL self: your context passed the fill limit of its window ({0}). Start no new helper or run; once none runs (leave a server or watcher running in the background: it survives the move) run continue-work-in-another-context save, then dev-kit-sessions{P} handoff save{S} --file <its file name> --go. Your Lead is not told of this line.'
# The same for a Manager (its prefixes: MANAGER_PREFIXES there), which its lead replaces by a fresh one: the save order the
# lead wrote by hand before (dev-kit:project-lead, restarts.md, "Refresh an overfull Manager"). No `handoff save`: that
# marker would make the watcher move the session itself. {0}: `<percent> of <window>`.
$ManagerNamePattern = '^(M|C):'
$ManagerFillLine = 'FILL save: your context passed the fill limit of its window ({0}). If you sent ГОТОВО and nothing is left for you (no review of your screen going on, no branch sent back), do nothing. This stands for your Lead''s order: at the nearest checkpoint between steps (never mid-step) commit your work, run continue-work-in-another-context save, send your Lead by SendMessage "ВІДПОВІДЬ - контекст заповнений, handoff: <its file name>" and end the turn. Do not run dev-kit-sessions handoff save. Your Lead then starts a fresh Manager from that file in this worktree.'
$NoteLine = 'Note: your log watcher (watch-log.py) is retired. Events now arrive as messages from the server watcher, like this one, so do not arm it again.'

if (-not $ConfigFile) { $ConfigFile = Join-Path $PSScriptRoot 'servers.psd1' }
$CodeFiles += $ConfigFile  # a new list restarts the watcher as new code does
if (-not $StateDir) { $StateDir = Get-PcKitStateDir }  # outside the plugin folder
$ownRegistry = [bool]$DevKitStateDir -or [bool]$env:DEV_KIT_STATE_DIR  # a test's own registry: no real pins (Add-TaskPins)
if (-not $DevKitStateDir) {
    $DevKitStateDir = if ($env:DEV_KIT_STATE_DIR) { $env:DEV_KIT_STATE_DIR } else { Join-Path $env:USERPROFILE '.claude\dev-kit' }
}
$servers = (Import-PowerShellDataFile $ConfigFile).Servers
$logDir = Join-Path $StateDir 'logs'
New-Item -ItemType Directory -Force $logDir | Out-Null
$log = Join-Path $logDir 'servers.log'
$hold = Join-Path $StateDir 'hold'
$memoryDir = Join-Path $StateDir 'memory'
if ($PSBoundParameters.ContainsKey('StateDir')) { $env:PC_MEMORY_DIR = $memoryDir }  # a test's own state
$AutostartRoot = $DevKitStateDir  # autostart-lib.ps1: where the owner's full stop is

# True while nothing may be started, sent or moved: the hold file, or the owner's full stop (see the header, STOP-ALL).
function Test-Held { return [bool]((Test-Path -LiteralPath $hold) -or (Test-AutostartStopped)) }

# The same for what work stands on (going on after a limit or an error, sessions that wait for memory): the saving mode lets it go on.
function Test-WorkHeld { return [bool]((Test-Path -LiteralPath $hold) -or (Test-AutostartHoldsWork)) }

# The same for bringing back the session $Name with no turn: during a full stop a kept session and a server ($Server: PC
# Service, which runs no turn of its own) still come back.
function Test-HeldFor([string]$Name, [bool]$Server = $false) {
    if (Test-Path -LiteralPath $hold) { return $true }
    return [bool](-not $Server -and (Test-AutostartBlocks $Name))
}

# The same for bringing back the session of the record $Record. The owner's full stop does not hold one he talks in: a
# respawn runs no turn, save sometimes one that was cut in its middle (plugins/dev-kit/claude-facts.md, "`claude respawn <id>` brings back a session Claude Code closed").
function Test-TaskHeld($Record) {
    if (($Record.ByStarted -or [string]$Record.name -cmatch $TalkNamePattern) -and (Get-AutostartMode) -cne 'super') { return (Test-Path -LiteralPath $hold) }
    return (Test-HeldFor ([string]$Record.name))
}

# The same for the custom compact of the session $Name. The owner's full stop lets one kind through: a kept session's
# `go` marker, written by a turn he started or by dev-kit's hook when he wrote to it in its pause. Without
# $Kind: whether its marker need not be read at all.
function Test-MoveHeld([string]$Name, [string]$Kind = 'go') {
    if (Test-Path -LiteralPath $hold) { return $true }
    return [bool]((Test-AutostartBlocks $Name) -or ($Kind -cne 'go' -and (Test-AutostartHoldsWork)))
}

# Whether the full stop stands and names the session $Name as kept.
function Test-KeptInStop([string]$Name) { return [bool]((Test-AutostartStopped) -and -not (Test-AutostartBlocks $Name)) }

# The same for sending the wake item $Item. During a full stop only a kept session's idle move ask goes (one turn while its
# cache is warm costs less than the owner's return to a cold, grown chat), and the message that ends a failed move.
# The saving modes also let through their own pushes (Saving) and the compact of a session they close (cause close); the saving mode
# besides everything work stands on, so only $SavingOffCauses and events of only $SavingOffKinds wait there (Get-SavingOffKinds).
$SavingOffCauses = @('size', 'queued', 'late', 'note')
$SavingOffKinds = @('retrodue', 'schedule', 'restart')
function Test-SendHeld($Item) {
    if (Test-Path -LiteralPath $hold) { return $true }
    $mode = Get-AutostartMode
    if ($mode -cin 'saving', 'super' -and ($Item.Saving -or $Item.Cause -ceq 'close')) { return $false }
    if ($mode -ceq 'saving') {
        if ($SavingOffCauses -ccontains $Item.Cause) { return $true }
        $off = @(Get-SavingOffKinds)
        return [bool]($Item.Cause -ceq 'event' -and @($Item.Kinds).Count -and -not @($Item.Kinds | Where-Object { $off -cnotcontains $_ }).Count)
    }
    return [bool]((Test-AutostartStopped) -and -not ($Item.Cause -cin 'move', 'unmoved' -and (Test-KeptInStop $Item.Target)))
}

function Write-Log($msg) {
    if ((Test-Path $log) -and (Get-Item $log).Length -gt 1MB) {
        Move-Item -Force $log "$log.old"
    }
    Add-Content -LiteralPath $log -Encoding UTF8 -Value ('{0} {1}' -f (Get-Date -Format s), $msg)
}

# The parsed session list, or $null; $script:agentsText keeps the text as read (the wakes pass it to sessions.py).
function Get-Agents([switch]$All) {
    $script:agentsText = $null
    $script:agentsAt = Get-Now  # for Test-TurnOver
    # UTF-8, or a name with Cyrillic letters comes in mangled under a hidden console (IBM437) and no -ceq matches it.
    try { $oldEnc = [Console]::OutputEncoding; [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
    try {
        $out = if ($All) { claude agents --json --all } else { claude agents --json }
        $text = $out | Out-String
        $list = @($text | ConvertFrom-Json)
        $script:agentsText = $text
        return $list
    } catch {
        Write-Log "WARN cannot list background sessions: $_"
        return $null
    } finally {
        if ($oldEnc) { try { [Console]::OutputEncoding = $oldEnc } catch { } }
    }
}

# Logs "WARN <text>" unless the same text was the last one logged for $Key (a failure repeated every round).
function Write-WarnOnce([string]$Key, [string]$Text) {
    if ($warnedOnce[$Key] -cne $Text) { Write-Log "WARN $Text"; $warnedOnce[$Key] = $Text }
}

# ` [<id>]` for the end of a WAKE*, HANDOFF-ASKED or HANDOFF-WAIT line: the session id when it is known, else nothing.
function Get-IdSuffix([string]$Id) { if ($Id) { return " [$Id]" } else { return '' } }

# One live record of kind decision (records-lib.ps1) for a choice of the watcher that no log line explains: a wait, a skip,
# a hold, or what was done instead. $Reason is a short code (never a number: counts and times go into $Extra); the same
# reason for the same $MemoKey (default target and decision) is written once, a new one when it comes. $Gap: a new reason
# within that many seconds of the key's last row is not written yet (looked at again next round), for waits that flip with
# every turn of a session. Never throws.
function Write-Decision([string]$Target, [string]$Decision, [string]$Reason, [string]$Session = '', [hashtable]$Extra = @{}, [string]$MemoKey = '', [int]$Gap = 0) {
    try {
        if (-not (Test-RecordsOn)) { return }
        $k = if ($MemoKey) { $MemoKey } else { "$Target|$Decision" }
        $m = $decisionMemo[$k]
        if ($m -and $m.Reason -ceq $Reason) { return }
        if ($m -and $Gap -gt 0 -and (Get-Age $m.At) -lt $Gap) { return }
        if ($decisionMemo.Count -gt 3000) { $decisionMemo.Clear() }
        $decisionMemo[$k] = @{ Reason = $Reason; At = (Get-Now) }
        $f = @{} + $Extra
        $f.source = 'watcher'; $f.name = $Target; $f.session = $Session; $f.reason = $Reason; $f.decision = $Decision
        Write-Record 'decision' $f
    } catch { }
}

# The live records of the session list $List (the round's read, or the read after a handoff or task move) against the last
# one: kind agent_state (action appeared | gone | changed: a session or job came, went, or changed its state, its alive flag
# (a pid) or its sessionId; at the first list only the live ones, action seen) and kind agent_id_flip (the sessionId of the
# same job changed: old_session, session). A job is its short id. The first list is the baseline. Never throws; an
# unreadable list ($null) changes nothing.
function Write-AgentRecords($List) {
    try {
        if ($null -eq $List -or -not (Test-RecordsOn)) { return }
        $cur = @{}
        foreach ($a in @($List)) {
            if (-not $a) { continue }
            $key = if ($a.id) { [string]$a.id } else { [string]$a.sessionId }
            if (-not $key) { continue }
            $cur[$key] = @{ Name = [string]$a.name; SessionId = [string]$a.sessionId; State = [string]$a.state; Alive = [bool]$a.pid
                Kind = [string]$a.kind; Status = [string]$a.status; Cwd = [string]$a.cwd }
        }
        $old = $script:agentsPrev
        $script:agentsPrev = $cur
        $write = {
            param($Action, $Key, $N, $O)
            $f = @{ source = 'watcher'; action = $Action; name = $N.Name; session = $N.SessionId; job = $Key; state = $N.State
                alive = $N.Alive; agent_kind = $N.Kind; status = $N.Status; cwd = $N.Cwd }
            if ($O) { $f.old_state = $O.State; $f.old_alive = $O.Alive }
            Write-Record 'agent_state' $f
        }
        if ($null -eq $old) {
            foreach ($key in $cur.Keys) { if ($cur[$key].Alive) { & $write 'seen' $key $cur[$key] $null } }
            return
        }
        foreach ($key in $cur.Keys) {
            $n = $cur[$key]; $o = $old[$key]
            if (-not $o) { & $write 'appeared' $key $n $null; continue }
            if ($o.SessionId -cne $n.SessionId -and $o.SessionId -and $n.SessionId) {
                Write-Record 'agent_id_flip' @{ source = 'watcher'; name = $n.Name; session = $n.SessionId; old_session = $o.SessionId; job = $key
                    agent_kind = $n.Kind; cwd = $n.Cwd }
            }
            if ($o.State -cne $n.State -or $o.Alive -ne $n.Alive -or $o.SessionId -cne $n.SessionId) { & $write 'changed' $key $n $o }
        }
        foreach ($key in $old.Keys) { if (-not $cur.ContainsKey($key)) { & $write 'gone' $key $old[$key] $null } }
    } catch { }
}

# The records import (see the header): `records.py import --quiet --max-seconds 40` bounded by -RecordsImportWaitSec, at most
# every -RecordsImportSec s, but every round while servers.log is within 10% of its rotation size (so a rotation loses no
# line). No script, or a test run with no RECORDS_DIR (Test-RecordsOn): nothing. A failure is a WARN once; the caller
# catches everything else.
function Invoke-RecordsImport {
    $py = Join-Path $DevKitDir 'scripts\records\records.py'
    if (-not (Test-Path -LiteralPath $py) -or -not (Test-RecordsOn)) { return }
    $nearRotation = (Test-Path -LiteralPath $log) -and ((Get-Item -LiteralPath $log).Length -ge $RecordsLogShare * 1MB)
    if (-not $nearRotation -and (Get-Age $script:lastRecordsImport) -lt $RecordsImportSec) { return }
    $script:lastRecordsImport = Get-Now
    $r = Invoke-Bounded 'python' @('-I', '-X', 'utf8', $py, 'import', '--quiet', '--max-seconds', '40') $RecordsImportWaitSec
    if ($r.TimedOut) { Write-WarnOnce 'records import' "records import timed out after $RecordsImportWaitSec s, stopped"; return }
    if ($r.Code -ne 0) { Write-WarnOnce 'records import' ("records import failed (exit {0}): {1}" -f $r.Code, (Get-CleanLine $r.Out 300)); return }
    $warnedOnce.Remove('records import')
}

# Archives the empty PC Service session the old conversation took over from (see the header). The caller catches errors.
function Invoke-ServiceTidy {
    $file = Join-Path $StateDir 'service-session.json'
    if (-not (Test-Path -LiteralPath $file)) { return }
    # A test run must never archive a real session.
    if ($RecordsOff -and -not $env:DEV_KIT_SESSIONS_API) { return }
    if ((Get-Age $script:lastServiceTidy) -lt $ServiceTidySec) { return }
    if (-not @((Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json).empty |
            Where-Object { $_ -and [double]$_.after -le (Get-Now) }).Count) { return }  # `after`: not looked at before it
    $script:lastServiceTidy = Get-Now
    $r = Invoke-Bounded 'python' @('-I', '-X', 'utf8', (Join-Path $PSScriptRoot 'service_session.py'), 'tidy',
        '--dev-kit', $DevKitDir, '--state-dir', $StateDir) 50
    foreach ($line in @($r.Out -split '\r?\n')) {
        if ($line -cmatch '^SERVICE-EMPTY-(ARCHIVED|KEPT) ') { Write-Log (Get-CleanLine $line 300) }
    }
    if ($r.TimedOut -or $r.Code -ne 0) {
        # Once until it works again: the reason may differ each time.
        if (-not $warnedOnce.ContainsKey('service tidy')) { Write-WarnOnce 'service tidy' "empty PC Service session not archived: $(Get-CleanLine $r.Out 300)" }
    }
    else { $warnedOnce.Remove('service tidy') }
}

# WARN <text> once per $Key until Invoke-TitleSweep clears the key: the reason may differ each minute, so the text is
# not compared (Write-WarnOnce would log every new reason).
function Write-TitleWarn([string]$Key, [string]$Text) {
    if (-not $warnedOnce.ContainsKey("title $Key")) { Write-WarnOnce "title $Key" $Text }
}

# The session title sweep (see the header). The keys of Write-TitleWarn: a bridge id, or `sweep` for the run as a whole;
# a TITLE line clears its id, a run with exit 0 clears all. The caller catches everything else.
function Invoke-TitleSweep {
    $py = Join-Path $DevKitDir 'scripts\title_count.py'
    if (-not (Test-Path -LiteralPath $py)) { return }
    # A test run must never change the owner's real titles.
    if ($RecordsOff -and -not $env:DEV_KIT_SESSIONS_API) { return }
    if ((Get-Age $script:lastTitleSweep) -lt $TitleSweepSec) { return }
    $script:lastTitleSweep = Get-Now
    $oldState = $env:DEV_KIT_STATE_DIR; $oldEnc = $null; $oldHold = $env:DEV_KIT_HOLD
    $env:DEV_KIT_STATE_DIR = $DevKitStateDir
    # On hold no dead session is brought back, so the sweep must not call one broken.
    $env:DEV_KIT_HOLD = $(if (Test-Held) { '1' } else { $null })
    try { $oldEnc = [Console]::OutputEncoding; [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
    try { $r = Invoke-Bounded 'python' @('-I', '-X', 'utf8', $py, 'sweep') $TitleSweepWaitSec }
    finally {
        if ($oldEnc) { try { [Console]::OutputEncoding = $oldEnc } catch { } }
        $env:DEV_KIT_STATE_DIR = $oldState
        $env:DEV_KIT_HOLD = $oldHold
    }
    $named = $false
    foreach ($line in @($r.Out -split '\r?\n')) {
        if ($line -cmatch '^TITLE .* -> .* (\S+)\s*$') {
            $id = $Matches[1]
            Write-Log (Get-CleanLine $line 300)
            $warnedOnce.Remove("title $id")
        } elseif ($line -cmatch '^TITLE-FAILED ') {
            $named = $true
            # A name holds ": " itself ("L: X"), so the id is found by its prefix.
            $id = if ($line -cmatch ' ((?:cse|session)_[^\s:]+): ') { $Matches[1] } else { 'sweep' }
            Write-TitleWarn $id (Get-CleanLine $line 300)
        }
    }
    if ($r.TimedOut) { Write-TitleWarn 'sweep' "title sweep timed out after $TitleSweepWaitSec s, stopped"; return }
    if ($r.Code -ne 0) {
        if (-not $named) { Write-TitleWarn 'sweep' ("title sweep failed (exit {0}): {1}" -f $r.Code, (Get-CleanLine $r.Out 300)) }
        return
    }
    foreach ($k in @($warnedOnce.Keys | Where-Object { $_ -clike 'title *' })) { $warnedOnce.Remove($k) }
}

# Logs a critical line (GIVEUP, GIVEUP-TASK, RETIRED-IDLE, RESTART-LEAD-FAILED, RESTART-LEAD-TIMEOUT, MOVE-FAILED, and a HANDOFF-FAILED or HANDOFF-TIMEOUT by Write-MoveProblem); the wake pass of the round sends it to PC Service.
function Write-Critical([string]$Msg) {
    Write-Log $Msg
    [void]$serviceEvents.Add($Msg)
}

# Logs a failed handoff move of a lead. It is critical only when the recovery could not stop the lead: it may then be live
# with an empty context. Else HEAL brings the lead back, and a GIVEUP is the critical line when it cannot.
function Write-MoveProblem([string]$Recovery, [string]$Msg) {
    if ($Recovery -clike 'not run*') { Write-Critical $Msg } else { Write-Log $Msg }
}

# A lead blocked because its project has no hard-ban lines on main (start-servers.ps1 and restart-leads.ps1 print
# `NO-BANS <name> (<reason>)`): not an error and not a HEAL failure. No start or restart of it is tried for
# $NoBansRetryMin minutes (then the gate runs again, so bans added meanwhile let it start). The owner is told once
# (Write-Critical: log line and a message to PC Service), until the lead is started or restarted again.
function Register-NoBans([string]$Name, [string]$Said) {
    $reason = if ($Said -cmatch ('NO-BANS ' + [regex]::Escape($Name) + ' \(([^)]*)\)')) { $Matches[1] } else { 'no hard-ban lines on the trunk branch' }
    $noBansUntil[$Name] = (Get-Date).AddMinutes($NoBansRetryMin)
    if (-not $noBansTold[$Name]) {
        $noBansTold[$Name] = $true
        # The hub prepares the set and shows it; on the owner's yes it writes .claude/hard-bans.json in the project's
        # main checkout and runs this command itself.
        $path = [string](@($servers | Where-Object { $_.Session -ceq $Name } | Select-Object -First 1).Path)
        $bin = ($DevKitDir -replace '\\', '/') + '/bin/dev-kit-bans'
        $cmd = if ($path) { "python `"$bin`" add-approved `"$($path -replace '\\', '/')`"" } else { "python `"$bin`" add-approved <project path>" }
        Write-Critical "NO-BANS $Name ($reason): not started. Hub: show the owner the exact lines, on his yes write .claude/hard-bans.json in the project's main checkout and run: $cmd"
    }
}

# Runs python with $PyArgs and returns @{ Code; Out } (stdout, and stderr unless -NoStderr). The output is read as
# UTF-8 (env PYTHONIOENCODING and [Console]::OutputEncoding, both restored after; plugins/dev-kit/claude-facts.md,
# "Windows PowerShell decodes a native program's output with the console code page").
function Invoke-Python([string[]]$PyArgs, [switch]$NoStderr) {
    $oldEnc = $null; $oldIo = $env:PYTHONIOENCODING
    $env:PYTHONIOENCODING = 'utf-8'
    try { $oldEnc = [Console]::OutputEncoding; [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
    try {
        if ($NoStderr) { $out = & python @PyArgs 2>$null | Out-String } else { $out = & python @PyArgs 2>&1 | Out-String }
        $code = $LASTEXITCODE
    } catch { $out = "$_"; $code = -1 } finally {
        if ($oldEnc) { try { [Console]::OutputEncoding = $oldEnc } catch { } }
        $env:PYTHONIOENCODING = $oldIo
    }
    return @{ Code = $code; Out = [string]$out }
}

# Runs sessions.py (-SessionsPy) with env DEV_KIT_STATE_DIR = the dev-kit state folder of this watcher and, when
# given, DEV_KIT_AGENTS_JSON = a file with the session list. Returns @{ Code; Out } (stdout and stderr, trimmed).
function Invoke-Sessions([string[]]$Words, [string]$AgentsFile) {
    $oldState = $env:DEV_KIT_STATE_DIR; $oldAgents = $env:DEV_KIT_AGENTS_JSON
    $env:DEV_KIT_STATE_DIR = $DevKitStateDir
    if ($AgentsFile) { $env:DEV_KIT_AGENTS_JSON = $AgentsFile }
    try { $r = Invoke-Python (@($SessionsPy) + $Words) }
    finally { $env:DEV_KIT_STATE_DIR = $oldState; $env:DEV_KIT_AGENTS_JSON = $oldAgents }
    return @{ Code = $r.Code; Out = $r.Out.Trim() }
}

function Test-PidAlive([int]$Id, [string]$NameLike = '*') {
    $p = Get-Process -Id $Id -ErrorAction SilentlyContinue
    return [bool]($p -and $p.ProcessName -like $NameLike)
}

# One argument for a Windows command line (the quoting CommandLineToArgvW reads back).
function ConvertTo-ArgText([string]$Text) {
    if ($Text -and $Text -notmatch '[\s"]') { return $Text }
    $q = $Text -replace '(\\*)"', '$1$1\"'
    $q = $q -replace '(\\+)$', '$1$1'
    return '"' + $q + '"'
}

# Runs $File with $ArgList and waits up to $WaitSec s: @{ Out; Code; TimedOut } (Out: stdout and stderr). A run
# still going then is stopped (Stop-ProcessTree). The output goes to temp files, not a pipe: a child process that
# outlives the run and keeps the handle cannot hold the call open.
function Invoke-Bounded([string]$File, [string[]]$ArgList, [int]$WaitSec) {
    $outFile = [IO.Path]::GetTempFileName(); $errFile = [IO.Path]::GetTempFileName()
    try {
        $line = (@($ArgList | ForEach-Object { ConvertTo-ArgText $_ }) -join ' ')
        $p = Start-Process -FilePath $File -ArgumentList $line -NoNewWindow -PassThru `
            -RedirectStandardOutput $outFile -RedirectStandardError $errFile
        $null = $p.Handle  # Windows PowerShell 5.1 leaves ExitCode empty unless the handle was taken
        $timedOut = -not $p.WaitForExit([Math]::Max(1, $WaitSec) * 1000)
        if ($timedOut) { Stop-ProcessTree $p.Id; $null = $p.WaitForExit(5000) }  # gone before the caller looks at it
        # Shared read: a child that outlives the run may still hold the file open. The child writes in the console's
        # code page, as the old pipe read it.
        $out = (@($outFile, $errFile | ForEach-Object {
            try {
                $fs = [IO.File]::Open($_, 'Open', 'Read', 'ReadWrite')
                try { (New-Object IO.StreamReader($fs, [Console]::OutputEncoding)).ReadToEnd() } finally { $fs.Dispose() }
            } catch { '' } }) -join "`n")
        return @{ Out = $out; Code = $(if ($timedOut) { -1 } else { [int]$p.ExitCode }); TimedOut = $timedOut }
    } finally { Remove-Item -LiteralPath $outFile, $errFile -Force -ErrorAction SilentlyContinue }
}

# Removes the hold file when restart-leads.ps1 left it and its process is gone (see the header: HOLD-STALE).
function Clear-StaleHold {
    if (-not (Test-Path -LiteralPath $hold)) { return }
    $text = ''
    try { $text = (Get-Content -Raw -LiteralPath $hold -ErrorAction Stop).Trim() } catch { return }
    if ($text -cnotmatch '^restart-leads\.ps1 (\S+) pid (\d+)$') { return }
    $at = [datetime]::MinValue
    if (-not [datetime]::TryParseExact($Matches[1], 's', [Globalization.CultureInfo]::InvariantCulture,
            [Globalization.DateTimeStyles]::None, [ref]$at)) { return }
    $proc = Get-Process -Id ([int]$Matches[2]) -ErrorAction SilentlyContinue
    if ($proc) {
        $started = $null
        try { $started = $proc.StartTime } catch { return }  # cannot tell: leave it
        if ($started -le $at.AddSeconds(1)) { return }  # the script still runs
    }
    Remove-Item -LiteralPath $hold -Force -ErrorAction SilentlyContinue
    if (-not (Test-Path -LiteralPath $hold)) { Write-Log "HOLD-STALE ($text): removed, its restart-leads.ps1 run is gone" }
}

# The owner's full stop (dev-kit's autostart.py): STOP-ALL on (until <time | the owner>[; keep <names>]) once per stop seen,
# which `dev-kit-autostart check` reads as this watcher's answer; a stop whose end has passed is ended with
# `autostart.py expire`. STOP-ALL off when none stands any more.
function Invoke-AutostartState {
    $s = Get-AutostartStop
    if ($s) {
        if (Test-AutostartHoldsWork) { $wakeState.LastStopped = Get-Now }  # not in the saving mode, where work goes on; what fell due during the stop is judged from its end (Get-IdleInfo, Invoke-LimitResume)
        Save-WakeState
        $until = if ($s.Until) { [DateTimeOffset]::FromUnixTimeSeconds([long]$s.Until).LocalDateTime.ToString('s') } else { 'the owner' }
        $text = "$((Get-Item -LiteralPath (Get-AutostartFile) -ErrorAction SilentlyContinue).LastWriteTimeUtc.Ticks)|until $until$(if ($s.Keep.Count) { "; keep $($s.Keep -join ', ')" })"
        $what = switch ($s.Mode) { 'saving' { 'saving mode, no costly automatic start' } 'super' { 'super saving mode, only the kept sessions' } default { 'nothing automatic starts' } }
        if ($text -cne $script:stopLogged) { Write-Log "STOP-ALL on ($($text -replace '^\d*\|')): $what"; $script:stopLogged = $text }
        return
    }
    if (Test-Path -LiteralPath (Get-AutostartFile)) {
        $old = $env:DEV_KIT_STATE_DIR
        $env:DEV_KIT_STATE_DIR = $DevKitStateDir
        try { $r = Invoke-Python @((Join-Path $DevKitDir 'scripts\autostart.py'), 'expire') } finally { $env:DEV_KIT_STATE_DIR = $old }
        if ($r.Code -ne 0) { Write-WarnOnce 'autostart expire' "autostart expire failed: $($r.Out -replace '\s+', ' ')" }
    }
    if ($script:stopLogged) { Write-Log 'STOP-ALL off'; $script:stopLogged = '' }
}

# Lock files dev-kit leaves in <DevKitStateDir>\<repo>-<hash>\ (dev_kit_state.py). Each is removed
# only when its owner is surely gone; the dev-kit code itself takes most of them over later anyway.
# - watch.lock {"pid", "beat"} (sessions.py watch): its python process is gone and the beat is older
#   than 180 s (the code's own stale age for the default interval).
# - app.lock {"worktree", ...} (run_app.py): its worktree folder no longer exists. The pid in it is
#   the short-lived `dev-kit-app start` process, so it says nothing; a lock of a live worktree is
#   left to the code's own age limit.
# - app.lock.takeover: older than 60 s (the code's own limit).
# - *.<pid>.tmp (half-written app.lock or sessions.json): the pid is gone and the file is older
#   than 5 minutes.
function Clear-StaleLocks {
    if (-not (Test-Path $DevKitStateDir)) { return }
    $now = Get-Date
    foreach ($dir in Get-ChildItem -LiteralPath $DevKitStateDir -Directory -ErrorAction SilentlyContinue) {
        $f = Join-Path $dir.FullName 'watch.lock'
        if (Test-Path -LiteralPath $f) {
            try {
                $j = Get-Content -Raw -LiteralPath $f | ConvertFrom-Json
                $age = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000 - [double]$j.beat
                if ($age -gt 180 -and -not (Test-PidAlive ([int]$j.pid) 'python*')) {
                    Remove-Item -LiteralPath $f -Force
                    Write-Log ("UNLOCK {0}\watch.lock (pid {1} gone, beat {2:N0} s old)" -f $dir.Name, $j.pid, $age)
                }
            } catch { Write-Log "WARN cannot read $f : $_" }
        }
        $f = Join-Path $dir.FullName 'app.lock'
        if (Test-Path -LiteralPath $f) {
            try {
                $j = Get-Content -Raw -LiteralPath $f | ConvertFrom-Json
                if ($j.worktree -and -not (Test-Path -LiteralPath $j.worktree)) {
                    Remove-Item -LiteralPath $f -Force
                    Write-Log "UNLOCK $($dir.Name)\app.lock (worktree $($j.worktree) is gone)"
                }
            } catch { Write-Log "WARN cannot read $f : $_" }
        }
        $f = Get-Item -LiteralPath (Join-Path $dir.FullName 'app.lock.takeover') -ErrorAction SilentlyContinue
        if ($f -and ($now - $f.LastWriteTime).TotalSeconds -gt 60) {
            Remove-Item -LiteralPath $f.FullName -Force
            Write-Log "UNLOCK $($dir.Name)\app.lock.takeover (older than 60 s)"
        }
        foreach ($t in Get-ChildItem -LiteralPath $dir.FullName -Filter '*.tmp' -File -ErrorAction SilentlyContinue) {
            if ($t.Name -notmatch '^(app\.lock|sessions\.json)\.(\d+)\.tmp$') { continue }
            if (($now - $t.LastWriteTime).TotalMinutes -gt 5 -and -not (Test-PidAlive ([int]$Matches[2]))) {
                Remove-Item -LiteralPath $t.FullName -Force
                Write-Log "UNLOCK $($dir.Name)\$($t.Name) (pid gone, older than 5 min)"
            }
        }
    }
}

function Test-IdMatch([string]$AgentId, [string]$Wanted) {  # as sessions.py `matches`
    return ($AgentId -ceq $Wanted) -or ($Wanted.Length -ge 8 -and $AgentId.StartsWith($Wanted, [StringComparison]::Ordinal))
}

# The entries of the round's session list for a registry id (as sessions.py `agent_entries`): its `id` or `sessionId`
# is the id or starts with it; when none of them is live, also the entries of the session's background job
# (Get-JobState), which the list shows under either of its two session ids after a /clear; and the entries of the
# record's `job` short id (-JobShort), which stays when the session id moved past both ids the job state keeps.
function Get-RegistryEntries([string]$Wanted, [string]$JobShort = '') {
    $entries = @($agents | Where-Object {
            $_ -and ((Test-IdMatch ([string]$_.sessionId) $Wanted) -or (Test-IdMatch ([string]$_.id) $Wanted) -or
                ($JobShort -and [string]$_.id -ceq $JobShort)) })
    if (@($entries | Where-Object { $_.pid }).Count) { return $entries }
    $job = Get-JobState $Wanted
    if (-not $job) { return $entries }
    $ids = @([string]$job.sessionId, [string]$job.resumeSessionId | Where-Object { $_ })
    return @($agents | Where-Object { $_ -and ($entries -contains $_ -or [string]$_.id -ceq [string]$job.jobShort -or
                ($ids -ccontains [string]$_.sessionId)) })
}

# Free physical memory in MB; -1 when it cannot be read.
function Get-FreeMB {
    if ($env:PC_MEMORY_TEST_FREE) { return [int](Get-Content -LiteralPath $env:PC_MEMORY_TEST_FREE) }  # the fake figure pc_memory.py takes too
    try { return [int]((Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreePhysicalMemory / 1024) } catch { return -1 }
}

# The programs that hold the most memory now: "Unity 5120 MB (3), chrome 3000 MB (40)".
function Get-MemoryUsers {
    try {
        $top = @(Get-Process | Group-Object ProcessName | ForEach-Object {
                [pscustomobject]@{ Name = $_.Name; N = $_.Count; MB = [int64](($_.Group | Measure-Object WorkingSet64 -Sum).Sum / 1MB) } } |
                Sort-Object MB -Descending | Select-Object -First 4)
        return (@($top | ForEach-Object { "$($_.Name) $($_.MB) MB ($($_.N))" }) -join ', ')
    } catch { return 'unknown' }
}

# Logs why the closed session $Key is not brought back yet, once per reason.
function Write-HealWait([string]$Key, [string]$Label, [string]$Kind, [string]$Why) {
    if ($taskWaits[$Key] -ceq $Kind) { return }
    $taskWaits[$Key] = $Kind
    Write-Log "HEAL-WAIT $Label ($Why)"
}

# Runs one command of pc_memory.py (see the header, «The PC's memory») on this run's state; @{ Out; Code }.
function Invoke-Memory([string[]]$Words) {
    return Invoke-Python (@($MemoryPy) + $Words + @('--min-free', [string]$MinFreeMB))
}

# One round of pc_memory.py `serve`, not waited for: it starts queued sessions, frees memory and leaves push.json; during a hold or
# the full stop, which it looks at itself before each step, it only keeps its records. A round that
# still runs makes the next one end at once.
function Start-MemoryRound {
    if ($MinFreeMB -le 0) { return }
    $null = Start-Process -FilePath 'python' -WindowStyle Hidden -ArgumentList ('-X utf8 "{0}" serve --min-free {1}' -f $MemoryPy, $MinFreeMB)
}

# True when the session may not be brought back now: too little memory is free, or, when pc_memory.py gives no answer that counts
# the sessions just brought back, one was already this round (see the header).
# $Owner: a session the owner asked for goes first in the queue, as a lead and a session he talks in do by their name.
function Test-RespawnWait([string]$Key, [string]$Label, [string]$Name, [switch]$Owner) {
    $ask = @('return', '--name', $Name, '--id', $Key) + $(if ($Owner) { @('--owner') } else { @() })
    $script:memoryCounted = $false
    # Brought back earlier in this round by another step, whose list of sessions is as old as this one's: never twice.
    $job = if ($Key -cmatch '^[0-9a-f]{8}') { $Key.Substring(0, 8) } else { $Key }
    if ($script:roundTried[$job]) { return $true }
    if ($script:roundHealed) {
        if ($taskWaits[$Key] -cnotin 'memory', 'tries') { $taskWaits[$Key] = 'turn' }  # not logged, but its `gone` line is held back too
        if ($MinFreeMB -gt 0) { $null = Invoke-Memory ($ask + @('--wait-only')) }  # keeps its place before new sessions
        return $true
    }
    $memoryAsked.Remove($Key)
    if ($MinFreeMB -gt 0) {
        $r = Invoke-Memory $ask
        if ($r.Code -eq 0) { $script:memoryCounted = $true; $script:roundTried[$job] = $true; return $false }
        if ($r.Code -eq 75) {
            $script:refused[$Key] = $true
            $memoryAsked[$Key] = $true
            if ($taskWaits[$Key] -cne 'memory') {
                Write-HealWait $Key $Label 'memory' "$(Get-FreeMB) MB of memory free, $(([string]$r.Out).Trim()); most used by $(Get-MemoryUsers)"
            }
            return $true
        }
        Write-WarnOnce 'memory' "pc_memory.py return failed (exit $($r.Code)): $($r.Out -replace '\s+', ' ')"  # the plain check below stands in
    }
    if ($null -eq $script:roundFree) { $script:roundFree = Get-FreeMB }  # read once a round
    $free = $script:roundFree
    if ($free -lt 0 -or $free -ge $MinFreeMB) { $script:roundTried[$job] = $true; return $false }
    if ($taskWaits[$Key] -cne 'memory') {
        Write-HealWait $Key $Label 'memory' "$free MB of memory free, needs $MinFreeMB; most used by $(Get-MemoryUsers)"
    }
    return $true
}

# True when the session of the job $ShortId was archived in the Claude app (looked at again after 10 minutes). An
# unknown status is not archived.
function Test-AppArchived([string]$ShortId) {
    if ($taskArchived[$ShortId] -and (Get-Age $taskArchived[$ShortId]) -lt 600) { return $true }
    $taskArchived.Remove($ShortId)
    try {
        $job = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path (Get-JobsDir) "$ShortId\state.json") -ErrorAction Stop | ConvertFrom-Json
        if (-not $job.bridgeSessionId) { return $false }
        $r = Invoke-Python @((Join-Path $PSScriptRoot 'sync-app-titles.py'), '--status', [string]$job.bridgeSessionId)
        if ($r.Out -cmatch '(?m)^STATUS archived\s*$') { $taskArchived[$ShortId] = Get-Now; return $true }
    } catch { }
    return $false
}

# True when a registry holds the session of the job $Id, other than as a taken-over active one. $Known: every registry record.
function Test-RegistryHolds($Known, [string]$Id) {
    return [bool]($Known | Where-Object { (([string]$_.id).Trim().StartsWith($Id, [StringComparison]::Ordinal) -or [string]$_.job -ceq $Id) -and
            -not ($_.owner -eq $true -and $_.status -ceq 'active') })
}

# The sessions of the `## schedule` sections (the `move` lines of Invoke-Schedule, from the second round on), shaped as
# registry records with ByScheduled = $true: the live entry of that name, else the newest one.
function Get-ScheduledRecords($Known) {
    foreach ($name in @($scheduleMove.Keys)) {
        if ((Get-Age $scheduleMove[$name].At) -gt 5 * $ScheduleSec + 120) { continue }  # no longer in the section
        $e = @($agents | Where-Object { $_.kind -eq 'background' -and (Get-BareName $_.name) -ceq $name -and $_.id }) |
            Sort-Object { [bool]$_.pid }, { [int64]$_.startedAt } -Descending | Select-Object -First 1
        if (-not $e -or (Test-RegistryHolds $Known ([string]$e.id))) { continue }
        [pscustomobject]@{ id = [string]$e.id; job = [string]$e.id; name = $name; status = 'active'; owner = $false; ByScheduled = $true }
    }
}

# The sessions PC Service started for the owner (see the header), shaped as registry records with ByStarted = $true. Not named Started: a registry record has its own `started` (the names ignore case).
function Get-StartedRecords($Known) {
    foreach ($f in Get-ChildItem -LiteralPath (Join-Path $StateDir 'started') -File -ErrorAction SilentlyContinue) {
        $id = $f.Name
        if ($id -cnotmatch '^[0-9a-f]{8}$') { continue }
        if (Test-RegistryHolds $Known $id) { continue }
        $name = ''
        try { $name = [IO.File]::ReadAllText($f.FullName).Trim() } catch { }
        [pscustomobject]@{ id = $id; job = $id; name = $(if ($name) { $name } else { $id }); status = 'active'; owner = $false; ByStarted = $true }
    }
}

# What the tail of the daemon log says, read once a round: line numbers of the last `bg retire <id>` and `bg spawned <id>`,
# whether that retire was for low memory, the time of a job's last line, and the line of the daemon's last start that took
# over no live session (after a PC reboot; a plain restart of the daemon adopts them and writes no new `spawned` line).
function Get-DaemonRetires {
    if ($script:roundDaemon) { return $script:roundDaemon }
    $d = @{ Retired = @{}; Spawned = @{}; LowMemory = @{}; Last = @{}; LastKind = @{}; Start = 0 }
    if (Test-Path -LiteralPath $DaemonLog) {
        $n = 0
        try {
            foreach ($line in (Get-Content -LiteralPath $DaemonLog -Tail 2000 -Encoding UTF8)) {
                $n++
                if ($line -match '\[bg\] bg adopt: adopted=0 ') { $d.Start = $n }
                if ($line -match '^\[?([^\s\]]+)\]? \[bg\] bg (retire|spawned|settled) ([0-9a-f]{8})\b') { $d.Last[$Matches[3]] = $Matches[1]; $d.LastKind[$Matches[3]] = $Matches[2] }
                if ($line -match '\[bg\] bg (retire|spawned) ([0-9a-f]{8})\b') {
                    if ($Matches[1] -eq 'retire') { $d.Retired[$Matches[2]] = $n; $d.LowMemory[$Matches[2]] = $line.Contains('[low memory') } else { $d.Spawned[$Matches[2]] = $n }
                }
            }
        } catch { Write-Log "WARN cannot read $DaemonLog : $_" }
    }
    $script:roundDaemon = $d
    return $d
}

# True when Claude closed the job $ShortId on low memory and it was not started since.
function Test-LowMemoryClose([string]$ShortId) {
    $d = Get-DaemonRetires
    return [bool]($ShortId -and $d.LowMemory[$ShortId] -and $d.Retired[$ShortId] -gt [int]$d.Spawned[$ShortId])
}

# Whether the down job $ShortId needs one more look before it is brought back. By the daemon log: its last line is $SureSec s old
# or more - closed, with no restart or move in progress (these take under 10 s), as every session is after a PC reboot, so no;
# a fresher line - yes, however many rounds saw it down. Two rounds ($DownRounds) for a job the log does not name, one tried
# just now ($JustTried), and one whose last line is its start, with no reboot since: a stop drops the process
# 1-2 s before the log tells it (measured 2026-12-30).
function Test-LookAgain([string]$ShortId, [int]$DownRounds, [bool]$JustTried) {
    $at = [DateTimeOffset]::MinValue
    $age = -1
    $d = Get-DaemonRetires
    if ($ShortId -and [DateTimeOffset]::TryParse([string]$d.Last[$ShortId], [ref]$at)) { $age = ([DateTimeOffset]::Now - $at).TotalSeconds }
    if ($age -ge 0 -and $age -lt $SureSec) { return $true }
    if ($d.LastKind[$ShortId] -ceq 'spawned' -and $d.Spawned[$ShortId] -gt $d.Start) { $age = -1 }
    return $DownRounds -lt 2 -and ($JustTried -or $age -lt 0)
}

# True when the last of the tries $Times is under 2 minutes old: the next one keeps its two full rounds, so a short trouble (the
# network at a PC's start) does not use up all the tries at once.
function Test-JustTried($Times) {
    return [bool]@($Times | Where-Object { $_ -and ((Get-Date) - $_).TotalSeconds -lt 120 }).Count
}

# Respawns the task sessions (see the header) that Claude Code closed. Uses $agents of the round
# (claude agents --json --all); nothing is done when that list is unknown.
function Invoke-TaskHeal {
    if ($null -eq $agents -or -not (Test-Path -LiteralPath $DevKitStateDir)) { return }
    $daemon = Get-DaemonRetires
    $retired = $daemon.Retired; $spawned = $daemon.Spawned; $lowMemory = $daemon.LowMemory
    $seen = @{}
    $pinIds = @()  # short ids of the live active task sessions: pinned below, so Claude does not retire them when idle
    $registry = @()
    foreach ($dir in Get-ChildItem -LiteralPath $DevKitStateDir -Directory -ErrorAction SilentlyContinue) {
        $f = Join-Path $dir.FullName 'sessions.json'
        if (-not (Test-Path -LiteralPath $f)) { continue }
        try {
            $registry += @(Get-Content -Raw -Encoding UTF8 -LiteralPath $f | ConvertFrom-Json | ForEach-Object { $_ })
        } catch { Write-Log "WARN cannot read $f : $_" }
    }
    # The sessions the owner talks in first: they get the memory first.
    $talks = @($registry | Where-Object { [string]$_.name -cmatch $TalkNamePattern })
    $extra = @(Get-StartedRecords $registry); $extraIds = @($extra | ForEach-Object { $_.id })
    $extra += @(Get-ScheduledRecords $registry | Where-Object { $extraIds -cnotcontains $_.id })
    foreach ($r in $talks + $extra + @($registry | Where-Object { [string]$_.name -cnotmatch $TalkNamePattern })) {
        if ($r.status -cne 'active' -or -not $r.id -or $r.owner -eq $true -or (Test-LeadName ([string]$r.name))) { continue }
        $wid = ([string]$r.id).Trim()  # an id pasted with a CR would match no session
        $seen[$wid] = $true
        $entries = @(Get-RegistryEntries $wid ([string]$r.job))
        $states = @($entries | ForEach-Object { if ($_.state) { $_.state } else { $_.status } })
        $live = $entries | Where-Object { $_.pid -and $_.sessionId } | Select-Object -First 1
        if ($live -and -not $r.ByStarted -and -not $r.ByScheduled) { $liveSessions[[string]$live.sessionId] = [string]$r.name }
        if ($entries | Where-Object { $_.pid }) {  # alive
            $pinIds += @($entries | Where-Object { $_.pid -and $_.id } | ForEach-Object { [string]$_.id })
            $taskClosed.Remove($wid); $taskRetiredTold.Remove($wid); $taskGaveUp.Remove($wid); $taskWaits.Remove($wid); $taskArchived.Remove($wid); $decisionMemo.Remove("$($r.name)|heal_task|$wid"); continue
        }
        if ($r.ByStarted -and $entries.Count -eq 0) { $taskClosed.Remove($wid); $taskWaits.Remove($wid); continue }  # removed with `claude rm`
        $hk = "$($r.name)|heal_task|$wid"
        $talk = [bool]($r.ByStarted -or [string]$r.name -cmatch $TalkNamePattern)  # the owner talks in it
        $shortId = ($entries | Where-Object { $_.id } | Select-Object -First 1).id
        if (-not $shortId -and $wid.Length -ge 8) { $shortId = $wid.Substring(0, 8) }
        $shortId = [string]$shortId
        # Stopped is also what a deliberate `claude stop` leaves: closed only if the daemon log shows a retire.
        $retiredByClaude = $retired.ContainsKey($shortId) -and $retired[$shortId] -gt [int]$spawned[$shortId]
        if ($entries.Count -eq 0 -or ($states -contains 'stopped' -and -not $retiredByClaude)) {
            Write-Decision $r.name 'heal_task' $(if ($entries.Count -eq 0) { 'not_listed' } else { 'stopped_on_purpose' }) $wid -MemoKey $hk -Gap $DecisionGapSec
            $taskClosed.Remove($wid); $taskWaits.Remove($wid); continue  # not in the list, or stopped on purpose: not ours to bring back
        }
        # Retired by Claude, or waiting for memory, and still closed $RetiredTellMin minutes later (a hold, failed respawns): the owner is
        # told once (PC Service), so he can resume it himself; the app's stopped list does not show a retired job.
        if (-not $talk -and (Test-AutostartBlocks ([string]$r.name))) { $taskRetiredSeen.Remove($wid) }  # closed for the owner's full stop: nothing to tell
        elseif ($retiredByClaude -or $taskWaits[$wid]) {
            if (-not $taskRetiredSeen[$wid]) { $taskRetiredSeen[$wid] = Get-Date }
            # Waiting for memory: the push of pc_memory.py names it (Invoke-MemoryPush).
            if (-not $taskRetiredTold[$wid] -and -not $memoryAsked[$wid] -and ((Get-Date) - $taskRetiredSeen[$wid]).TotalMinutes -ge $RetiredTellMin -and
                -not ($talk -and (Test-AppArchived $wid))) {
                $whyClosed = if (-not $retiredByClaude) { 'its process ended' } elseif ($lowMemory[$shortId]) { 'Claude closed it on low memory' } else { 'Claude closed it after idle hours' }
                $next = if ($taskWaits[$wid]) { "it comes back by itself once memory allows: $(Get-FreeMB) MB free, needs $MinFreeMB; most used by $(Get-MemoryUsers)" } else { "resume it: claude respawn $shortId" }
                Write-Critical "RETIRED-IDLE $($r.name) $shortId ($whyClosed and it is still closed; $next)"
                $taskRetiredTold[$wid] = $true
            }
        }
        # A hold keeps the closed-round count: zeroing it left a session retired during a hold closed for good (2026-12-15).
        if ($startHolds) { Write-Decision $r.name 'heal_task' 'starting' $wid -MemoKey $hk; continue }  # the leads that run starts get the memory first
        if ((Test-TaskHeld $r) -or $Once) { if (-not $Once) { Write-Decision $r.name 'heal_task' 'hold' $wid -MemoKey $hk }; continue }
        $taskClosed[$wid] = [int]$taskClosed[$wid] + 1
        if (-not $taskGaveUp[$wid] -and -not $taskWaits[$wid]) { $taskWaits[$wid] = 'round' }
        $justTried = Test-JustTried $taskHeals[$wid]
        if ($taskGaveUp[$wid] -or (Test-LookAgain $shortId $taskClosed[$wid] $justTried)) {
            if (-not $taskGaveUp[$wid] -and -not $justTried) { $script:lookAgain = $true }
            Write-Decision $r.name 'heal_task' $(if ($taskGaveUp[$wid]) { 'gave_up' } else { 'waiting_second_round' }) $wid -MemoKey $hk -Extra @{ rounds = $taskClosed[$wid] }
            continue
        }
        if (Test-TaskHeld $r) { Write-Decision $r.name 'heal_task' 'hold_file' $wid -MemoKey $hk; continue }  # a stop began during this round
        $tries = @($taskHeals[$wid] | Where-Object { $_ -and ((Get-Date) - $_).TotalHours -lt 1 })
        $label = "$($r.name) $shortId"
        if ($tries.Count -ge $MaxHeals -and (Test-LowMemoryClose $shortId)) {
            Write-HealWait $wid $label 'tries' "closed on low memory again after $MaxHeals tries in the last hour"
            continue
        }
        if ($tries.Count -ge $MaxHeals) {
            Write-Critical "GIVEUP-TASK $($r.name) $wid ($MaxHeals respawns in the last hour did not keep it up; respawn it by hand)"
            $taskGaveUp[$wid] = $true; $taskWaits.Remove($wid)
            continue
        }
        # Before the ask for memory: one that stays closed must not hold a place in the queue.
        if ($talk -and (Test-AppArchived $wid)) { Write-HealWait $wid $label 'archived' 'archived in the Claude app: it stays closed'; continue }
        if (Test-RespawnWait $wid $label ([string]$r.name) -Owner:([bool]$r.ByStarted)) { continue }
        $script:roundTried[$shortId] = $true  # the other steps ask by the job, not by the registry's id
        $taskHeals[$wid] = $tries + @(Get-Date)
        $taskWaits[$wid] = 'tried'  # this round's list still shows it closed: its `gone` line stays held back
        $script:roundHealed = -not $script:memoryCounted
        $rid = if ($entries[0].id) { [string]$entries[0].id } else { $wid }
        Write-Decision $r.name 'heal_task' 'healing' $wid -MemoKey $hk -Extra @{ state = [string]$states[0]; attempt = ($tries.Count + 1) }
        Write-Log ("HEAL-TASK {0} {1} (closed for {2} rounds, state {3}, try {4} of {5})" -f $r.name, $rid, $taskClosed[$wid], $states[0], ($tries.Count + 1), $MaxHeals)
        $res = Invoke-Bounded $ClaudeExe @('respawn', $rid) $HealWaitSec
        if ($res.TimedOut) {
            Write-Log ("HEAL-TASK-TIMEOUT {0} {1} (no end in {2} s, stopped): {3}" -f $r.name, $rid, $HealWaitSec, ($res.Out.Trim() -replace '\s+', ' '))
        } elseif ($res.Code -ne 0) {
            Write-Log ("HEAL-TASK-FAILED {0} {1} (exit {2}): {3}" -f $r.name, $rid, $res.Code, ($res.Out.Trim() -replace '\s+', ' '))
        }
        $taskClosed[$wid] = 0  # give the respawn two rounds before the next try
    }
    foreach ($k in @($taskClosed.Keys)) { if (-not $seen[$k]) { $taskClosed.Remove($k) } }  # no longer active
    foreach ($k in @($taskRetiredSeen.Keys)) { if (-not $seen[$k] -or -not $taskClosed.ContainsKey($k)) { $taskRetiredSeen.Remove($k) } }
    if (-not $Once) { Add-TaskPins $pinIds }
}

# Adds the short ids to ~/.claude/jobs/pins.json (the list start-servers.ps1 pins the leads in; plugins/dev-kit/claude-facts.md,
# "Pinned sessions are not closed when idle"), so a task session waiting on the owner is not retired after 8 h. Only live
# active records come here: a session its Lead ended or removed is never pinned. Pins of gone sessions are left: harmless.
function Add-TaskPins([string[]]$Ids) {
    $Ids = @($Ids | Where-Object { $_ } | Select-Object -Unique)
    if (-not $Ids) { return }
    # A run with its own registry folder is a test: it pins only in -PinFile, never in the real list.
    $pinFile = if ($PinFile) { $PinFile } elseif ($ownRegistry) { return } else { Join-Path $env:USERPROFILE '.claude\jobs\pins.json' }
    try {
        $pins = @()
        if (Test-Path -LiteralPath $pinFile) { $pins = @(Get-Content -Raw -LiteralPath $pinFile | ConvertFrom-Json) | Where-Object { $_ } }
        $new = @($Ids | Where-Object { $pins -notcontains $_ })
        if (-not $new) { return }
        $json = '[' + ((@($pins) + $new | ForEach-Object { '"' + $_ + '"' }) -join ',') + ']'
        [IO.File]::WriteAllText($pinFile, $json, (New-Object System.Text.UTF8Encoding $false))
        Write-Log "PINNED $($new -join ', ')"
    } catch { Write-Log "WARN cannot pin task sessions: $_" }
}

# Logs the live sessions in $liveSessions (session id -> name: the leads and task sessions of this round) that
# stopped on the usage limit and wakes them after the reset (see the header). $limitSeen keeps the stop already
# logged per session id, $limitResume its resume state.
function Invoke-LimitCheck {
    $ids = @($liveSessions.Keys)
    $now = @{}
    if ($ids.Count) {
        $words = @('limited') + @($ids | ForEach-Object { '--id', $_ })
        $r = Invoke-Python (@($SessionsPy) + $words)
        $out = $r.Out
        if ($r.Code -ne 0) { Write-Log ("WARN usage-limit check failed (exit {0}): {1}" -f $r.Code, ($out.Trim() -replace '\s+', ' ')); return }
        foreach ($line in ($out -split "`r?`n")) {
            $parts = @($line -split ' \| ')
            if ($parts.Count -eq 3) { $now[$parts[0].Trim()] = @{ Resets = $parts[1].Trim(); Key = $parts[2].Trim() } }
        }
    }
    foreach ($id in $now.Keys) {
        if ($limitSeen[$id] -cne $now[$id].Key) {
            Write-Log ("LIMIT {0} {1} (resets {2})" -f $liveSessions[$id], $id, $now[$id].Resets)
            $limitSeen[$id] = $now[$id].Key
            $old = $limitResume[$id]  # a new stop with no LIMIT-END between: the resume turn hit the limit again
            $limitResume[$id] = @{ Name = $liveSessions[$id]; Due = (Get-LimitDue $now[$id].Resets); NextTry = 0.0
                Tries = 0; EvtIds = @(); Sent = 0.0; Done = $false; GaveUp = $false; LastFail = '' }
            if ($old) {  # the sends count on, so a session that keeps hitting the limit is not messaged forever
                $limitResume[$id].Tries = $old.Tries; $limitResume[$id].GaveUp = $old.GaveUp; $limitResume[$id].Done = $old.GaveUp
                if ($now[$id].Resets -eq 'unknown') { $limitResume[$id].Due = (Get-Now) + $LimitRetrySec }
            }
        }
    }
    foreach ($id in @($limitSeen.Keys)) {
        if ($now.ContainsKey($id)) { continue }
        $how = if ($liveSessions.ContainsKey($id)) { $liveSessions[$id] } else { '(no longer live)' }
        Write-Log ("LIMIT-END {0} {1}" -f $how, $id)
        $limitSeen.Remove($id)
        $limitResume.Remove($id)
    }
    if (-not $Once -and -not (Test-WorkHeld) -and -not $starting) { Invoke-LimitResume }
}

# Epoch seconds when a stop whose reset time is $Resets (`sessions.py limited`: local 'yyyy-MM-dd HH:mm' or
# 'unknown') is due for its resume message: a minute after it (the text is cut to the minute) plus $LimitGraceSec;
# now when the time is unknown.
function Get-LimitDue([string]$Resets) {
    $t = [datetime]::MinValue
    if (-not [datetime]::TryParseExact($Resets, 'yyyy-MM-dd HH:mm', [Globalization.CultureInfo]::InvariantCulture,
            [Globalization.DateTimeStyles]::AssumeLocal, [ref]$t)) { return Get-Now }
    return ([DateTimeOffset]$t).ToUnixTimeSeconds() + 60 + $LimitGraceSec
}

# The resume messages of a round (see the header): per stop not done yet, the message is seen, sent (again) or given up.
function Invoke-LimitResume {
    $passStart = Get-Now
    foreach ($id in @($limitResume.Keys)) {
        $st = $limitResume[$id]
        if ($st.Done) { continue }
        $taken = @($st.EvtIds | Where-Object { Test-TranscriptHas $id "[EVT-$_]" }) | Select-Object -First 1
        if ($taken) {
            Write-Log ("LIMIT-RESUME-TAKEN {0} {1} {2} ({3:N0} s)" -f $st.Name, $id, $taken, (Get-Age $st.Sent))
            $st.Done = $true
            continue
        }
        $t = Get-Now
        if ($t -lt $st.Due -or $t -lt $st.NextTry) {
            Write-Decision $st.Name 'limit_resume' $(if ($t -lt $st.Due) { 'not_due' } else { 'retry_wait' }) $id -Extra @{ due = [int64]$st.Due; tries = $st.Tries }
            continue
        }
        if ($st.Tries -ge $WakeMaxTries) {
            Write-Log ("LIMIT-RESUME-GIVEUP {0} {1} (not taken after {2} sends)" -f $st.Name, $id, $st.Tries)
            $st.Done = $true; $st.GaveUp = $true
            continue
        }
        if ($t - [Math]::Max([double]$st.Due, [double]$wakeState.LastStopped) -ge $LimitFailHours * 3600) {
            Write-Log ("LIMIT-RESUME-GIVEUP {0} {1} (still stopped {2} h after the reset; last failed send: {3})" -f $st.Name, $id, $LimitFailHours, $st.LastFail)
            $st.Done = $true; $st.GaveUp = $true
            continue
        }
        # A lead that marked itself ready is about to be restarted, which would cut the turn: wait (as Invoke-WakePass).
        $row = $servers | Where-Object { $_.Lead -and $_.Session -ceq $st.Name } | Select-Object -First 1
        if ($row -and $row.Path -and (Invoke-LeadRestartFile $row.Path @('status')) -match '^ready ') { Write-Decision $st.Name 'limit_resume' 'lead_ready' $id; continue }
        if ($t - $passStart -ge $WakeSendBudgetSec -or (Test-WorkHeld)) {
            Write-Decision $st.Name 'limit_resume' $(if (Test-WorkHeld) { 'hold' } else { 'budget' }) $id
            break
        }
        $same = @($agents | Where-Object { $_.pid -and (Test-LeadEntryName ([string]$_.name) $st.Name) }).Count
        if ($same -gt 1) {
            Write-Log ("LIMIT-RESUME-SKIPPED {0} {1} ({2} live sessions have this name)" -f $st.Name, $id, $same)
            $st.Done = $true; $st.GaveUp = $true
            continue
        }
        $evt = New-WakeId
        $text = "[EVT-$evt] Watcher: the usage limit that stopped you has reset. Go on with your task " +
            "from where you stopped. If it was already done, answer with your usual status only."
        if ($errorNoPush[$id]) { $text += $NoPushLine }
        $wakeState.LastWake[$st.Name] = Get-Now  # the move ask and the handoff "just woken" check see it
        Save-WakeState
        # A message names the session as it is called now: a lead may still have its old name (Test-LeadEntryName).
        $liveNow = $agents | Where-Object { $_.pid -and (Test-LeadEntryName ([string]$_.name) $st.Name) } | Select-Object -First 1
        Write-Decision $st.Name 'limit_resume' 'sending' $id -Extra @{ evt = $evt; tries = $st.Tries }
        $res = Send-Wake $(if ($liveNow) { [string]$liveNow.name } else { $st.Name }) $text $WakeMode $id
        if (-not $res.Ok) {
            if ($res.Reason -cne $st.LastFail) { Write-Log ("LIMIT-RESUME-FAILED {0} {1} {2}" -f $st.Name, $id, $res.Reason) }
            $st.LastFail = $res.Reason
            $st.NextTry = (Get-Now) + $LimitRetrySec
            continue
        }
        $errorNoPush.Remove($id)
        $st.Tries++
        $st.EvtIds += $evt
        $st.Sent = Get-Now
        $st.NextTry = $st.Sent + $WakeConfirmSec
        Write-Log ("LIMIT-RESUME {0} {1} {2} (try {3})" -f $st.Name, $id, $evt, $st.Tries)
        if (Test-TranscriptHas $id "[EVT-$evt]") {
            Write-Log ("LIMIT-RESUME-TAKEN {0} {1} {2} ({3:N0} s)" -f $st.Name, $id, $evt, (Get-Age $st.Sent))
            $st.Done = $true
        }
    }
}

# True when the usage-limit stop of the session $Wanted (a full id or an 8+ character prefix) is being resumed by
# Invoke-LimitResume under any id of its job (Get-JobSessionIds), not given up: its `limited` event line is then not sent to the lead.
function Test-LimitResuming([string]$Wanted) {
    if (-not $limitResume.Count) { return $false }
    $ids = @(Get-JobSessionIds $Wanted.Trim())
    foreach ($id in $limitResume.Keys) {
        if (@($ids | Where-Object { Test-IdMatch $id $_ }).Count -and -not $limitResume[$id].GaveUp) { return $true }
    }
    return $false
}

# The live sessions the error check looks at: session id -> @{ Name; Send; Idle }. Send: the name a message must use, ''
# when the session has none; Name: the key of the wakes (a lead's and PC Service's fixed name). Not $liveSessions: every
# session of the list counts, only the watcher's own one-shot senders (they run in <StateDir>\wake) are left out.
function Get-ErrorSessions {
    $own = Get-FolderKey (Join-Path $StateDir 'wake')
    $service = Find-ServiceAgent $agents
    $serviceId = if ($service) { [string]$service.Agent.sessionId } else { '' }
    $found = @{}
    foreach ($a in @($agents)) {
        if (-not $a -or -not $a.pid -or -not $a.sessionId -or ($a.cwd -and (Get-FolderKey $a.cwd) -ceq $own)) { continue }
        $id = [string]$a.sessionId
        $name = if ($id -ceq $serviceId) { 'PC Service' } elseif ($liveSessions[$id]) { $liveSessions[$id] } elseif ($a.name) { Get-BareName $a.name }
            else { "Сесія $($id.Substring(0, [Math]::Min(8, $id.Length)))" }
        $found[$id] = @{ Name = $name; Send = [string]$a.name; Idle = ($a.status -eq 'idle'); Started = [Math]::Floor([double]$a.startedAt / 1000) }
    }
    return $found
}

# The phone item that carries the stop of the session $Id, or $null.
function Get-ErrorItem([string]$Id) {
    return $wakePending | Where-Object { $_.Cause -ceq 'error' -and $_.EventKeys -ccontains $Id } | Select-Object -First 1
}

# True while a relay session has, or may still get, the push request $Item (a failed send leaves Relay as RelayFailed).
function Test-PhoneInFlight($Item) {
    return [bool]($Item.Tries -and $Item.SessionId -and $Item.RelayFailed -cne $Item.Relay)
}

function Set-ErrorPushText($Item) {
    $max = if (@($Item.EventKeys).Count -gt 1) { 40 } else { 80 }  # several stops share the 200 characters
    $Item.Text = Get-PhoneText '' @($Item.EventKeys | ForEach-Object {
            $st = $wakeState.ErrorStops[$_]
            if ($st.Text -clike 'cut: *') { "$($st.Name) не продовжила роботу після закриття" }
            else { "$($st.Name) зупинилась з помилкою: $(Get-CleanLine $st.Text $max)" } })
    $script:wakeDirty = $true
}

# Takes the session $Id out of its waiting push; the push goes when it was the last one.
function Remove-ErrorPush([string]$Id) {
    $item = Get-ErrorItem $Id
    if (-not $item) { return }
    $item.EventKeys = @($item.EventKeys | Where-Object { $_ -cne $Id })
    $script:wakeDirty = $true
    if (-not $item.EventKeys.Count) { Remove-WakeItem $item 'session went on' }
    elseif (-not (Test-PhoneInFlight $item)) { Set-ErrorPushText $item }
}

# Queues the one push of a stop, once: into the push that still waits for a relay, else a new one. -Beside: its message is
# still tried, so the phase stays.
function Add-ErrorPush([string]$Id, [string]$Why, [switch]$Beside) {
    $st = $wakeState.ErrorStops[$Id]
    if (-not $Beside) { $st.Phase = 'pushed' }
    if ($st.Pushed) { return }
    $st.Pushed = $true
    Write-Log "ERROR-PUSH $($st.Name) $Id ($Why)"
    $item = $wakePending | Where-Object { $_.Cause -ceq 'error' -and -not (Test-PhoneInFlight $_) } | Select-Object -First 1
    if (-not $item) {
        $item = New-WakeItem 'phone' 'phone' 'error'
        $item.Kinds = @('error'); $item.From = $st.Name
        Add-PendingItem $item
    }
    $item.EventKeys = @($item.EventKeys) + $Id
    Set-ErrorPushText $item
}

# The stopped session $Id had a push request that now goes to another session: its message says not to send it.
$NoPushLine = ' Do not send the phone push you were asked for: another session sends it.'
function Set-NoPush([string]$Id) {
    if ($wakeState.ErrorStops.ContainsKey($Id)) { $wakeState.ErrorStops[$Id].NoPush = $true; Save-WakeState }
    else { $errorNoPush[$Id] = $true }
}

# The sessions stopped on a Claude error other than the usage limit (see the header). wake-state.json ErrorStops keeps
# each stop: Phase wait (its message is due) -> sent (the outcome is awaited) -> pushed; old: only marked. Pushed: its push
# was queued (also in wait: the message cannot be sent yet). Tries: the sends that failed.
function Invoke-ErrorCheck {
    $script:wakeDirty = $false
    $asked = @{}
    $sessions = Get-ErrorSessions
    $stops = $wakeState.ErrorStops
    $now = @{}
    if ($sessions.Count) {
        $words = @('stopped') + @($sessions.Keys | ForEach-Object { '--id', $_ }) +
            @($sessions.Keys | Where-Object { $sessions[$_].Started -gt 0 } | ForEach-Object { '--started', "$_=$($sessions[$_].Started)" })
        $asked = @{}  # the sessions asked to stop for a restart of the PC (send-to-lead.ps1 -ForRestart)
        foreach ($f in Get-ChildItem -LiteralPath (Join-Path $StateDir 'restart-asked') -File -ErrorAction SilentlyContinue) {
            $askedAt = ([DateTimeOffset]$f.LastWriteTimeUtc).ToUnixTimeMilliseconds() / 1000.0
            if ((Get-Age $askedAt) -ge 86400) { Remove-Item -LiteralPath $f.FullName -Force -ErrorAction SilentlyContinue; continue }
            if (-not $sessions.ContainsKey($f.Name)) { continue }
            $asked[$f.Name] = @{ File = $f.FullName; At = $askedAt }
            $words += @('--asked', "$($f.Name)=$([int64]$askedAt)")
        }
        $r = Invoke-Sessions $words
        if ($r.Code -ne 0) { Write-WarnOnce 'error stops' ("error-stop check failed (exit {0}): {1}" -f $r.Code, ($r.Out -replace '\s+', ' ')); return }
        $warnedOnce.Remove('error stops')
        foreach ($line in ($r.Out -split "`r?`n")) {
            $p = @($line -split ' \| ', 4)
            if ($p.Count -lt 4 -or -not $sessions.ContainsKey($p[0].Trim())) { continue }
            $at = [double]($p[2].Trim() -as [double])
            $now[$p[0].Trim()] = @{ Key = $p[1].Trim(); At = $(if ($at -gt 0) { $at } else { Get-Now }); Text = (Get-CleanLine $p[3] 80) }
        }
    }
    # The ask is used up once the session runs in a new process and is not cut by it: it works again, or waits for the owner.
    foreach ($id in @($asked.Keys)) {
        if ($sessions[$id].Started -gt $asked[$id].At -and -not $now.ContainsKey($id)) { Remove-Item -LiteralPath $asked[$id].File -Force -ErrorAction SilentlyContinue }
    }
    $before = ConvertTo-Json -InputObject $stops -Depth 4 -Compress
    foreach ($id in $now.Keys) {
        if ($stops.ContainsKey($id)) { continue }
        $old = (Get-Age $now[$id].At) -ge $ErrorMaxAgeHours * 3600
        $stops[$id] = @{ Key = $now[$id].Key; Name = $sessions[$id].Name; Text = $now[$id].Text; At = $now[$id].At
            Phase = $(if ($old) { 'old' } else { 'wait' }); Evt = ''; Sent = 0.0; NextTry = 0.0; Tries = 0; LastFail = ''; Pushed = $false; NoPush = [bool]$errorNoPush[$id] }
        $errorNoPush.Remove($id)
        Write-Log ("ERROR-STOP {0} {1} ({2}){3}" -f $stops[$id].Name, $id, $stops[$id].Text, $(if ($old) { '; old, only marked' } else { '' }))
    }
    foreach ($id in @($stops.Keys)) {
        $st = $stops[$id]; $s = $sessions[$id]; $cur = $now[$id]
        if (-not $s) {  # kept a while: a session brought back goes on with the same transcript
            if ((Get-Age $st.At) -ge $ErrorMaxAgeHours * 3600 -and -not (Get-ErrorItem $id)) {
                Write-Log "ERROR-END $($st.Name) $id (no longer live)"
                $stops.Remove($id); $errorCalm.Remove($id)
            }
            continue
        }
        $st.Name = $s.Name
        if ($limitSeen.ContainsKey($id)) { $errorCalm.Remove($id); continue }  # its own path; not a turn ended without an error
        if (-not $cur) {
            # It went on: a push no relay has yet is taken back until that turn ends.
            $item = Get-ErrorItem $id
            if ($item -and -not (Test-PhoneInFlight $item)) {
                Remove-ErrorPush $id
                $st.Pushed = $false; $st.Tries = 0
                if ($st.Phase -ceq 'pushed') { $st.Phase = 'sent' }  # in wait it never got its message
            }
            if (-not $s.Idle) { $errorCalm.Remove($id); continue }
            # Two rounds: the list is read before the transcript, so one idle round may be a turn that just began.
            $errorCalm[$id] = [int]$errorCalm[$id] + 1
            if ($errorCalm[$id] -lt 2) { continue }
            if ($st.Evt) { $o = Get-TurnOutcome $id $st.Evt; if ($o -and $o.Error -ceq 'limit') { continue } }
            Write-Log "ERROR-END $($st.Name) $id"
            Remove-ErrorPush $id
            $stops.Remove($id); $errorCalm.Remove($id)
            continue
        }
        $errorCalm.Remove($id)
        $again = $st.Key -cne $cur.Key
        if ($again) {
            $st.Key = $cur.Key; $st.At = $cur.At; $st.Text = $cur.Text
            if ($st.Phase -ceq 'old') { $st.Phase = 'wait' }  # it never got its message
            if ($cur.Key -clike 'cut-*') {  # its process ended once more: a new stop, not the outcome of the message before
                Remove-ErrorPush $id
                $st.Phase = 'wait'; $st.Evt = ''; $st.Sent = 0.0; $st.NextTry = 0.0; $st.Tries = 0; $st.LastFail = ''; $st.Pushed = $false
            }
        }
        if ($st.Phase -cne 'sent') { continue }
        # Claude Code often goes on by itself seconds after the notice: judged only idle in a list read after it.
        # A background shell shows as busy too, so busy holds the judgment for $PhoneRetrySec at most.
        $since = [Math]::Max([double]$st.At, [double]$st.Sent)
        if ($agentsAt -le $st.At -or (-not $s.Idle -and (Get-Age $since) -lt $PhoneRetrySec)) { Write-Decision $st.Name 'error_outcome' 'stopped_busy' $id; continue }
        # `stopped` prints the old notice until the session's first reply: only `turn` tells an error after the message.
        $o = if ($st.Evt) { Get-TurnOutcome $id $st.Evt } else { $null }
        if ($o -and $o.Taken -and $o.Error -cne '-') { Add-ErrorPush $id 'stopped with an error again' }
        elseif ($again -and -not $st.Evt) { Add-ErrorPush $id 'stopped with an error again' }  # no message could be sent to it
        elseif ((Get-Age $st.Sent) -ge $WakeConfirmSec) {
            Add-ErrorPush $id $(if ($o -and $o.Taken) { 'no reply to the message' } else { 'message not taken' })
        }
    }
    if (-not (Test-WorkHeld) -and -not $starting) { Invoke-ErrorResume $sessions $now }
    if ($wakeDirty) { Save-WakePending }  # before the state: a stop marked as pushed always has its push
    if ((ConvertTo-Json -InputObject $stops -Depth 4 -Compress) -cne $before) { Save-WakeState }
}

# The messages of a round to the sessions in phase wait whose $ErrorGraceSec passed (see the header).
function Invoke-ErrorResume($Sessions, $Now) {
    $passStart = Get-Now
    foreach ($id in @($wakeState.ErrorStops.Keys)) {
        $st = $wakeState.ErrorStops[$id]; $s = $Sessions[$id]
        if ($st.Phase -cne 'wait' -or -not $s -or -not $Now.ContainsKey($id) -or $limitSeen.ContainsKey($id)) { continue }
        $t = Get-Now
        $cut = $st.Text -clike 'cut: *'  # the end of its process, not an error: nothing goes on by itself, so no long wait
        if ($cut -and $t -lt $st.At + $CutGraceSec) { $script:lookAgain = $true }
        if ($t -lt $st.At + $(if ($cut) { $CutGraceSec } else { $ErrorGraceSec }) -or $t -lt $st.NextTry) { Write-Decision $st.Name 'error_resume' 'not_due' $id; continue }
        # A send reported as failed (a sender stopped on its time) may still have arrived.
        if ($st.Evt -and (Test-TranscriptHas $id "[EVT-$($st.Evt)]")) { $st.Phase = 'sent'; $st.Sent = $t; continue }
        # It may go on by itself; a background shell shows as busy too, so not longer than $PhoneRetrySec.
        if (-not $s.Idle -and $t - $st.At -lt $PhoneRetrySec) { Write-Decision $st.Name 'error_resume' 'stopped_busy' $id; continue }
        if ($st.Tries -and $t - $st.At -ge $LimitFailHours * 3600) { Add-ErrorPush $id 'message could not be sent'; continue }
        if (-not $s.Send) { Add-ErrorPush $id 'the session has no name'; continue }
        $same = @($agents | Where-Object { $_.pid -and ((Get-BareName $_.name) -ceq (Get-BareName $s.Send) -or (Test-LeadEntryName ([string]$_.name) $st.Name)) }).Count
        if ($same -gt 1) { Add-ErrorPush $id "$same live sessions have this name"; continue }
        # A lead that marked itself ready is about to be restarted, which would cut the turn: wait (as Invoke-WakePass).
        $row = $servers | Where-Object { $_.Lead -and $_.Session -ceq $st.Name } | Select-Object -First 1
        if ($row -and $row.Path -and (Invoke-LeadRestartFile $row.Path @('status')) -match '^ready ') { Write-Decision $st.Name 'error_resume' 'lead_ready' $id; continue }
        if ($t - $passStart -ge $WakeSendBudgetSec -or (Test-WorkHeld)) {
            Write-Decision $st.Name 'error_resume' $(if (Test-WorkHeld) { 'hold' } else { 'budget' }) $id
            break
        }
        if (-not $st.Evt) { $st.Evt = New-WakeId }
        $text = "[EVT-$($st.Evt)] Watcher: your last turn was cut by a Claude error: $($st.Text). Finish what was cut. " +
            "If nothing was left to do, answer with your usual status only."
        if ($cut) {
            $what = switch -CaseSensitive ($st.Text) {
                'cut: turn' { 'in the middle of your turn' }
                'cut: background' { 'and the background command or helper you waited for died with it' }
                default { 'after you were asked to stop for that restart' }
            }
            $text = "[EVT-$($st.Evt)] Watcher: this session is back; its process had ended (a PC restart, or a close) $what. Go on with the work by yourself: " +
                'check what is already done, start again what died. What you were told not to start or to wait for stays so. ' +
                'If nothing was left to do, answer with your usual status only.'
        }
        $asked = @($wakePending | Where-Object { $_.Kind -eq 'phone' -and $_.Tries -and $_.SessionId -ceq $id -and $_.Sent -le $st.At + 1 }).Count
        if ($st.NoPush -or $asked) { $text += $NoPushLine }
        # Saved before the send: a watcher stopped in the middle of it does not send the message again.
        $st.Phase = 'sent'; $st.Sent = $t
        $wakeState.LastWake[$st.Name] = $t  # the move ask and the handoff "just woken" check see it
        if ($wakeDirty) { Save-WakePending }  # before the state, as in Invoke-ErrorCheck
        Save-WakeState
        $mode = $(if ($st.Name -ceq 'PC Service') { $ServiceWakeMode } else { $WakeMode })
        $res = Send-Wake $s.Send $text $mode $id
        if ($res.Ok) {
            $st.Sent = Get-Now
            Write-Log "ERROR-RESUME $($st.Name) $id $($st.Evt)"
            continue
        }
        if ($res.Reason -cne $st.LastFail) { Write-Log "ERROR-RESUME-FAILED $($st.Name) $id $($res.Reason)" }
        $st.Phase = 'wait'; $st.LastFail = $res.Reason; $st.Tries++; $st.NextTry = (Get-Now) + $LimitRetrySec
        if ($st.Tries -ge $WakeMaxTries) { Add-ErrorPush $id 'message could not be sent yet' -Beside }
    }
}

# The installed dev-kit version (plugin.json) or $null; sets $script:pluginTime to the file's last write time.
# A read error is logged once per error text.
function Get-DevKitVersion {
    $f = Join-Path $DevKitDir '.claude-plugin\plugin.json'
    try {
        $v = [string](Get-Content -Raw -Encoding UTF8 -LiteralPath $f -ErrorAction Stop | ConvertFrom-Json).version
        if (-not $v) { throw 'no version field' }
        $script:pluginTime = (Get-Item -LiteralPath $f).LastWriteTime
        $script:versionWarned = $null
        return $v
    } catch {
        if ("$_" -ne $script:versionWarned) {
            Write-Log "WARN cannot read the dev-kit version from $f : $_"
            $script:versionWarned = "$_"
        }
        return $null
    }
}

function Save-LeadVersions {
    $o = [ordered]@{}
    foreach ($k in $leadVer.Keys) {
        $o[$k] = [ordered]@{ pid = $leadVer[$k].Pid; started = $leadVer[$k].Started; version = $leadVer[$k].Version }
        if ($leadVer[$k].StaleSince) { $o[$k]['staleSince'] = [string]$leadVer[$k].StaleSince }
        if ($null -ne $leadVer[$k].Ext) {  # no "ext" at all: an old entry that adopts the installed ones
            $x = [ordered]@{}
            foreach ($n in ($leadVer[$k].Ext.Keys | Sort-Object)) { $x[$n] = [string]$leadVer[$k].Ext[$n] }
            $o[$k]['ext'] = $x
        }
    }
    $json = if ($o.Count) { $o | ConvertTo-Json -Depth 3 } else { '{}' }
    $tmp = "$versionFile.$PID.tmp"
    [IO.File]::WriteAllText($tmp, $json, (New-Object System.Text.UTF8Encoding $false))
    Move-Item -Force -LiteralPath $tmp -Destination $versionFile
}

# Runs `dev-kit-sessions --project <path> restart <args>` against the dev-kit state folder of this watcher;
# returns its trimmed output (stdout and stderr).
function Invoke-LeadRestartFile([string]$LeadPath, [string[]]$Words) {
    return (Invoke-Sessions (@('--project', $LeadPath, 'restart') + $Words)).Out
}

# Restarts one lead with restart-leads.ps1 (-Name, or -Ready when it marked itself ready). Returns 'busy' when
# the script skipped it as busy, 'ok' when it was resumed or started, else 'failed' (logged; RESTART-LEAD-TIMEOUT when
# the run went on past $LeadRestartWaitSec s and was stopped).
function Invoke-LeadRestart([string]$LeadName, [switch]$IsReady) {
    $cmd = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot 'restart-leads.ps1'))
    $cmd += $(if ($IsReady) { '-Ready' } else { '-Name' })
    $cmd += $LeadName
    $cmd += @('-ConfigFile', $ConfigFile, '-StateDir', $StateDir)
    $res = Invoke-Bounded 'powershell.exe' $cmd $LeadRestartWaitSec
    $said = ($res.Out.Trim() -replace '\s+', ' ')
    if ($res.TimedOut) {
        Write-Critical ("RESTART-LEAD-TIMEOUT {0} (no end in {1} s, stopped): {2}" -f $LeadName, $LeadRestartWaitSec, $said)
        try { Clear-StaleHold } catch { Write-Log "WARN stale hold check failed: $_" }  # its hold names the stopped run
        return 'failed'
    }
    if ($said -match 'Busy, skipped') { return 'busy' }
    # The success line is checked first and every match is scoped to this lead: the output of a run may also hold
    # the NO-BANS line of another lead.
    if ($said -match ('(Resumed|Started) lead: ' + [regex]::Escape($LeadName))) { $noBansTold.Remove($LeadName); return 'ok' }
    if ($said -cmatch ('NO-BANS ' + [regex]::Escape($LeadName) + ' ')) { Register-NoBans $LeadName $said; return 'nobans' }
    Write-Critical ("RESTART-LEAD-FAILED {0}: {1}" -f $LeadName, $said)
    return 'failed'
}

# critical or routine: the kind of the releases a lead process ($St, its lead-versions.json entry) lacks. $Items: one
# @{ Plugin; From; To; File } per changed plugin (dev-kit up to the installed version, an extension up to its own);
# each is asked with `sessions.py release` against that plugin's own releases.json (see the header), and one critical
# one makes the whole change critical, and one `clean` line (a release marked "clean": true) makes it clean. Returns
# @{ Kind; Clean; Said (`critical <plugin> <version>: <reason>` or `routine`) }. Asked once per lead, pid and $Key (the installed versions): RELEASE-KIND <name>
# (<changes>): <answer>[, clean]. A failed call counts as routine (WARN once) and is asked again next round.
function Get-ReleaseKind([string]$Name, $St, [string]$Key, $Items) {
    $key = "$Name|$($St.Pid)|$Key"
    if ($releaseKinds.ContainsKey($key)) { return $releaseKinds[$key] }
    $label = (@($Items | ForEach-Object { "$($_.Plugin) $($_.From) -> $($_.To)" })) -join '; '
    $verdict = 'routine'; $said = 'routine'
    $failed = $false
    $clean = $false
    foreach ($item in @($Items)) {
        $words = @('release', '--from', [string]$item.From, '--to', [string]$item.To, '--file', [string]$item.File)
        if ($St.Started) { $words += @('--started', [string]$St.Started) }  # an empty argument would be dropped
        $r = Invoke-Sessions $words
        $lines = @($r.Out -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        foreach ($w in @($lines | Where-Object { $_ -clike 'dev-kit-sessions:*' })) { Write-WarnOnce "release $w" $w }
        $one = @($lines | Where-Object { $_ -cmatch '^(critical .+|routine)$' }) | Select-Object -First 1
        if ($r.Code -ne 0 -or -not $one) {
            Write-WarnOnce "release $Name $($item.Plugin)" "cannot read the release kind of $($item.Plugin) for $Name, counted as routine: $($r.Out -replace '\s+', ' ')"
            $failed = $true
            continue
        }
        if ($one -clike 'critical *' -and $verdict -ceq 'routine') { $verdict = $one; $said = "critical $($item.Plugin) $($one.Substring(9))" }
        if ($lines -ccontains 'clean') { $clean = $true }
    }
    $kind = if ($verdict -clike 'critical *') { 'critical' } else { 'routine' }
    if ($failed -and $kind -ceq 'routine') { return @{ Kind = 'routine'; Clean = $clean; Said = $said } }  # asked again next round
    $info = @{ Kind = $kind; Clean = $clean; Said = $said }
    $releaseKinds[$key] = $info
    Write-Log "RELEASE-KIND $Name ($label): $verdict$(if ($clean) { ', clean' })"
    return $info
}

# Why a lead ($Entry: its session list entry) is not quiet enough for a silent restart, '' when it is: 'busy' (status
# not idle), 'idle, <task> working' ($BusyTask: only looked up for a lead woken by message), or what `sessions.py
# quiet` finds in its transcript: 'owner active' (the owner wrote within 5 minutes), 'open question', 'no transcript'.
# -AtRest: the caller checked it with Test-SessionAtRest (a handoff move), so the list's status is not asked.
function Get-LeadActivity($Entry, [string]$BusyTask, [switch]$AtRest) {
    $why = Get-LeadActivityText $Entry $BusyTask -AtRest:$AtRest
    $code = switch -Regex ($why) { '^$' { 'quiet' } '^busy$' { 'busy' } '^idle, ' { 'task_working' } '^no transcript$' { 'no_transcript' }
        '^owner active$' { 'owner_active' } '^open question$' { 'open_question' } '^unknown$' { 'unknown' } default { 'active' } }
    Write-Decision ([string]$Entry.name) 'lead_activity' $code ([string]$Entry.sessionId) -Extra @{ busy_task = $BusyTask } -Gap $DecisionGapSec
    return $why
}

function Get-LeadActivityText($Entry, [string]$BusyTask, [switch]$AtRest) {
    if (-not $AtRest -and $Entry.status -ne 'idle') { return 'busy' }
    if ($BusyTask) { return "idle, $BusyTask working" }
    $sid = [string]$Entry.sessionId
    if (-not $sid) { return 'no transcript' }
    $r = Invoke-Sessions @('quiet', '--id', $sid)
    $line = @($r.Out -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ -cmatch '^(quiet|active .+)$' }) |
        Select-Object -First 1
    if ($line -ceq 'quiet') { return '' }
    if ($line -clike 'active owner *') { return 'owner active' }
    if ($line -cmatch '^active (.+)$') { return $Matches[1] }
    Write-WarnOnce "quiet $sid" "cannot tell whether $($Entry.name) is quiet: $($r.Out -replace '\s+', ' ')"
    return 'unknown'
}

# What the release rules (see the header) say for a lead stale in any plugin ($s, $m as below, $St its lead-versions.json
# entry, $V the installed dev-kit version, $Key and $Items as in Get-ReleaseKind). Returns @{ How;
# Stop; Ask; Defer; Kind; Said }: How 'ready', 'quiet' or 'critical, quiet' to restart now, '' to wait; Stop when a
# ready mark expired (READY-EXPIRED, nothing else this round); Ask the reason a lead is not quiet for a critical
# release; Defer for a routine release on the day the lead turned stale; Kind 'critical' or 'routine' (empty before
# it was asked); Clean when a pending release is marked clean (for a ready mark: when its request was clean; it is
# honoured as it is, unless a handoff marker waits for its move);
# Said the lead's `restart status`. A clean change is due when How or Ask is set (Invoke-CleanRestart).
function Get-RestartPlan($s, $m, $St, [string]$V, [string]$BusyTask, [string]$Key, $Items) {
    $plan = @{ How = ''; Stop = $false; Ask = ''; Defer = $false; Kind = ''; Clean = $false; Said = '' }
    $said = Invoke-LeadRestartFile $s.Path @('status')
    $plan.Said = $said
    if ($said -match '^ready (\S+) (\d+)( clean)?$') {
        # Honoured whatever the kind (the owner may have asked with restart-leads.ps1 -Ask). The lead wrote its
        # 30-second warning into its chat just before it marked itself ready.
        $readyFor = $Matches[1]; $age = [int]$Matches[2]; $wasClean = [bool]$Matches[3]
        if ($readyFor -ceq $V -and $age -lt $ReadyMaxAgeSec) {
            if ($age -lt $ReadyWarnSec) { Start-Sleep -Seconds ($ReadyWarnSec - $age) }
            $plan.How = 'ready'
            $plan.Clean = $wasClean  # a clean request answered with ready: still waits for a handoff marker (Invoke-CleanRestart)
            return $plan
        }
        $null = Invoke-LeadRestartFile $s.Path @('clear')
        # A ready mark for this version that went stale (a long hold): the lead already noted the version, so ask
        # once more; its session watcher wakes it once (exit 7), or a wake message does.
        $again = ''
        if ($readyFor -ceq $V) { $null = Invoke-LeadRestartFile $s.Path @('request', '--version', $V); $again = '; asked again' }
        Write-Log "READY-EXPIRED $($s.Session) ($($said -replace '\s+', ' '), installed $V$again)"
        $plan.Stop = $true
        return $plan
    }
    $info = Get-ReleaseKind $s.Session $St $Key $Items
    $plan.Kind = $info.Kind
    $plan.Clean = $info.Clean
    if ($plan.Kind -ceq 'routine') {
        $today = (Get-Date).ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture)
        if ($St.StaleSince -ceq $today) { $plan.Defer = $true }
        elseif (-not (Get-LeadActivity $m $BusyTask)) { $plan.How = 'quiet' }
        else { Write-Decision $s.Session 'restart' 'routine_not_quiet' ([string]$m.sessionId) -Extra @{ stale_since = [string]$St.StaleSince; busy_task = $BusyTask } }
        return $plan  # not quiet on a later day: waits in silence, never a request
    }
    $why = Get-LeadActivity $m $BusyTask
    if ($why) { $plan.Ask = $why } else { $plan.How = 'critical, quiet' }
    return $plan
}

# A clean change (a pending release marked "clean": true, see the header): instead of a quiet restart the lead is asked
# with `restart request --version V --clean` (also when it is quiet; once per lead and V) and answers with a handoff,
# which the handoff move then does; while the lead has a handoff marker whose move was not tried yet the version check
# waits, whatever the plan (even after clean was dropped, or with a ready mark). $Plan: Get-RestartPlan's
# (a clean change is due when its How or Ask is set), $Changes the text of the log lines. Returns $true when this round
# is handled (asked, or waiting for the lead's answer or the handoff move) and $false when the plain rules go on: the
# change is not due yet, or clean was dropped for this lead process and these versions (CLEAN-FALLBACK <name>
# (<reason>), once): the lead gets no event messages (dev-kit before $WakeMinDevKit), its handoff move failed (the
# marker is still there and the move was tried), or no handoff marker and no ready mark came $CleanWaitSec s after the
# request. A dropped clean request is cleared, so the plain rules start from nothing (a critical release asks again).
function Invoke-CleanRestart($s, $Plan, [string]$Name, $ProcId, [string]$Key, [string]$V, [string]$Changes, [bool]$WokenByMessage) {
    $id = "$Name|$ProcId|$Key"
    $h = Invoke-Sessions @('--project', $s.Path, 'handoff', 'status')
    $marker = ''
    if ($h.Code -eq 0 -and $h.Out -cmatch '^(saved|go|paused) (\S+) \d+$') { $marker = $Matches[2] }
    $moveFailed = $marker -and $handoffTried[$Name] -ceq "$Name|$marker"
    # A handoff marker whose move was not tried yet: the move takes the pending versions with it, so the version check
    # never acts meanwhile (no plain restart either, a dropped clean or a ready mark included): one of them acts.
    if ($marker -and -not $moveFailed) {
        Write-Decision $Name 'clean_restart' 'marker_waits_move' -Extra @{ file = $marker; version = $V }
        return $true
    }
    if ($cleanDropped[$id] -or $Plan.How -ceq 'ready') { return $false }
    if (-not ($Plan.How -or $Plan.Ask)) { return $false }
    $drop = ''
    if ($moveFailed) {
        $drop = 'the handoff move failed'
    } elseif (-not $WokenByMessage) {
        $drop = 'the lead gets no event messages'
    } else {
        $said = $Plan.Said
        if ($said -match '^asked (\S+) (\d+)( clean)?$' -and $Matches[1] -ceq $V -and $Matches[3]) {
            if ([int]$Matches[2] -lt $CleanWaitSec) {
                Write-Decision $Name 'clean_restart' 'waiting_for_answer' -Extra @{ age_s = [int]$Matches[2]; version = $V }
                return $true
            }
            $drop = "no handoff and no ready mark in $CleanWaitSec s"
        } else {
            if ($said -cne 'none') { $null = Invoke-LeadRestartFile $s.Path @('clear') }  # a plain request for V, or one for another version
            $null = Invoke-LeadRestartFile $s.Path @('request', '--version', $V, '--clean')
            $why = if ($Plan.Ask) { $Plan.Ask } else { 'quiet' }
            Write-Log "RESTART-ASKED $Name ($Changes, $($Plan.Kind), clean, $why)"
            return $true
        }
    }
    $cleanDropped[$id] = $true
    if ($Plan.Said -cmatch ' clean$') { $null = Invoke-LeadRestartFile $s.Path @('clear'); $Plan.Said = 'none' }
    Write-Log "CLEAN-FALLBACK $Name ($drop)"
    return $false
}

# One live lead ($s: its servers.psd1 row, $m: its entry in the session list, $V: the installed dev-kit
# version): records the versions its process started on and restarts it when the dev-kit version is not $V or
# an extension it uses changed (see the header).
function Invoke-LeadVersionCheck($s, $m, [string]$V) {
    $name = $s.Session
    $procId = [int]$m.pid
    $st = $leadVer[$name]
    $ext = [ordered]@{}  # the extension plugins the project uses (plugin-versions.ps1); unreadable counts as none
    if ($s.Path) {
        try { $ext = Get-LeadExtensions $s.Path $DevKitDir } catch {
            if ("$_" -ne $extWarned[$name]) { Write-Log "WARN cannot read the extensions of $name : $_"; $extWarned[$name] = "$_" }
        }
    }
    $firstLook = $leadSeen[$name] -ne $procId  # first time this watcher run sees this pid
    if ($firstLook) {
        $p = Get-Process -Id $procId -ErrorAction SilentlyContinue
        if (-not $p) { return }  # gone since the list was read
        $started = $null
        try { $started = $p.StartTime.ToUniversalTime().ToString('o', [Globalization.CultureInfo]::InvariantCulture) } catch { return }
        $leadSeen[$name] = $procId
        # A pid alone can come back after a reboot: the process start time must match too.
        if (-not $st -or $st.Pid -ne $procId -or $st.Started -cne $started) {
            $ver = 'older'
            if ($p.StartTime -ge $pluginTime) { $ver = $V }
            $extStarted = @{}
            foreach ($n in $ext.Keys) { $extStarted[$n] = $(if ($p.StartTime -ge $ext[$n].Time) { $ext[$n].Version } else { 'older' }) }
            $st = @{ Pid = $procId; Started = $started; Version = $ver; Ext = $extStarted }
            $leadVer[$name] = $st
            $extNote = ($extStarted.Keys | Sort-Object | ForEach-Object { " $_ $($extStarted[$_])" }) -join ','
            Write-Log "LEAD-VERSION $name pid ${procId}: $ver$extNote"
            try { Save-LeadVersions } catch { Write-Log "WARN cannot save $versionFile : $_" }
        }
    }
    if (-not $st -or $st.Pid -ne $procId) { return }
    if ($Once -or -not $s.Path -or -not (Test-Path -LiteralPath $s.Path)) { return }
    # An entry saved before the extension check existed (no Ext), or an extension it has no version for yet,
    # adopts the installed version: no restart on upgrade, and none for a newly enabled extension.
    $adopted = $false
    if ($null -eq $st.Ext) { $st.Ext = @{}; $adopted = $true }
    foreach ($n in $ext.Keys) {
        if (-not $st.Ext.ContainsKey($n)) { $st.Ext[$n] = $ext[$n].Version; $adopted = $true }
    }
    if ($adopted) { try { Save-LeadVersions } catch { Write-Log "WARN cannot save $versionFile : $_" } }
    $devStale = $st.Version -cne $V
    $extList = @(Get-ExtChangeList $st.Ext $ext)
    $extChanges = @($extList | ForEach-Object { "$($_.Name) $($_.From) -> $($_.To)" })
    $anyStale = $devStale -or $extList.Count -gt 0
    # The day this watcher first saw the process stale in any plugin: a routine release waits until a later day.
    $staleDay = if ($anyStale) { (Get-Date).ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture) } else { $null }
    if (($anyStale -and -not $st.StaleSince) -or (-not $anyStale -and $st.StaleSince)) {
        $st.StaleSince = $staleDay
        try { Save-LeadVersions } catch { Write-Log "WARN cannot save $versionFile : $_" }
    }
    if (-not $anyStale) {
        # On the installed versions: a restart.json left by a HEAL, a crash or a manual restart is stale. Looked at once
        # per pid, right after the version is known, not every round.
        if ($firstLook) {
            $left = Invoke-LeadRestartFile $s.Path @('status')
            if ($left -cne 'none') {
                $null = Invoke-LeadRestartFile $s.Path @('clear')
                Write-Log "RESTART-CLEARED $name (left over: $($left -replace '\s+', ' '))"
            }
        }
        return
    }
    $msid = [string]$m.sessionId
    if ($starting -or (Test-Path -LiteralPath $hold) -or (Get-AutostartMode) -cin 'stop', 'super') {  # the saving mode: Test-SavingHoldsRestart
        Write-Decision $name 'restart' $(if ($starting) { 'starting' } else { 'hold' }) $msid -Extra @{ version = $V }
        return
    }
    if ($noBansUntil[$name] -and (Get-Date) -lt $noBansUntil[$name]) { Write-Decision $name 'restart' 'no_bans' $msid -Extra @{ version = $V }; return }  # no hard bans on main: asked a moment ago
    # The key of one try: the dev-kit version and the extension versions together.
    $tryKey = $V + (($ext.Keys | Sort-Object | ForEach-Object { "|$_=$($ext[$_].Version)" }) -join '')
    if ($leadTried[$name] -ceq $tryKey) { Write-Decision $name 'restart' 'already_tried' $msid -Extra @{ version = $V }; return }
    $changed = @()
    if ($devStale) { $changed += "dev-kit $($st.Version) -> $V" }
    $changed += $extChanges
    $how = ''
    # A lead woken by message keeps no session watcher (see the header): it is not restarted at once while one of
    # its task sessions works, and it gets the request below instead of noticing the version on a watcher exit.
    $wokenByMessage = Test-WakeLead $name $procId
    $busyTask = $null
    if ($wokenByMessage -and $m.status -eq 'idle') { $busyTask = Get-BusyTask $s.Path }
    $idleFree = $m.status -eq 'idle' -and -not $busyTask
    # Each changed plugin is judged by its own releases.json (Get-ReleaseKind); one critical mark makes the change critical.
    $items = @()
    if ($devStale) { $items += @{ Plugin = 'dev-kit'; From = [string]$st.Version; To = $V; File = (Join-Path $DevKitDir 'releases.json') } }
    foreach ($c in $extList) { $items += @{ Plugin = $c.Name; From = $c.From; To = $c.To; File = (Join-Path $ext[$c.Name].Dir 'releases.json') } }
    $written = @($(if ($devStale) { $pluginTime }) ; $extList | ForEach-Object { $ext[$_.Name].Time }) | Sort-Object | Select-Object -Last 1
    if (Test-SavingHoldsRestart $name $s.Path (Get-ReleaseKind $name $st $tryKey $items) $written) { return }
    $plan = Get-RestartPlan $s $m $st $V $busyTask $tryKey $items
    if ($plan.Stop) { return }  # a ready mark that expired (READY-EXPIRED)
    # A paused lead (see the header, "Pause") is neither asked nor restarted, for a plain change too: its move, at its next
    # message, is a new process on the new versions. The same between the wake and that move.
    if ($plan.How -or $plan.Ask) {
        $mk = Read-Marker (Get-RegistryDir ([string]$s.Path)) ''
        if ($mk -and ($mk.Paused -or ($mk.Woken -gt 0 -and $handoffTried[$name] -cne "$name|$($mk.File)"))) {
            Write-Decision $name 'restart' 'paused' $msid -Extra @{ version = $V; file = $mk.File }
            return
        }
    }
    # A clean change that is due goes the handoff way instead of a restart (a ready mark is honoured as it is).
    if ($plan.Clean -and (Invoke-CleanRestart $s $plan $name $procId $tryKey $V ($changed -join '; ') $wokenByMessage)) { return }
    $how = $plan.How
    if (-not $how) {
        # A critical release of any plugin and a lead that is not quiet: a lead woken by message is asked (the request
        # carries the installed dev-kit version V, which the lead echoes; it warns the owner in its chat, marks itself
        # ready, and the ready path above restarts it); an older one waits for quiet.
        $said = $plan.Said
        if ($plan.Ask -and $wokenByMessage -and ($said -ceq 'none' -or ($said -match '^asked (\S+) ' -and $Matches[1] -cne $V))) {
            $null = Invoke-LeadRestartFile $s.Path @('request', '--version', $V)
            Write-Log "RESTART-ASKED $name ($($changed -join '; '), critical, $($plan.Ask))"
        } elseif ($plan.Defer -and $deferLogged[$name] -cne "$procId|$tryKey") {
            $deferLogged[$name] = "$procId|$tryKey"
            Write-Log "RESTART-DEFERRED $name ($($changed -join '; '), routine, until a later day)"
        }
        return
    }
    Write-Decision $name 'restart' 'restarting' $msid -Extra @{ version = $V; how = $how; release_kind = $plan.Kind; changes = ($changed -join '; ') }
    Write-Log "RESTART-LEAD $name ($($changed -join '; '), $how)"
    $result = Invoke-LeadRestart $name -IsReady:($how -eq 'ready')
    if ($result -eq 'busy') { Write-Decision $name 'restart' 'busy_refused' $msid -Extra @{ version = $V }; return }  # turned busy meanwhile: the busy path handles it next round
    if ($result -eq 'nobans') { return }  # no hard bans on main: the lead was left running; tried again later (Register-NoBans)
    $leadTried[$name] = $tryKey
    if ($plan.Clean -and $result -eq 'ok') { Remove-RequestLines $name 'restart' }  # a clean request not delivered yet: the resumed lead must not start a handoff for it
    $cleared = Invoke-LeadRestartFile $s.Path @('clear')  # also after a failure: no stale ready mark stays
    if ($cleared -cne 'restart cleared') { Write-Log "WARN restart clear for $name failed: $($cleared -replace '\s+', ' ')" }
}

# ---- Wakes (see the header) ----

function Get-Now { return [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000.0 }  # epoch seconds

# Seconds since an epoch time; a very large number for 0 (never).
function Get-Age([double]$Since) { if ($Since -le 0) { return [double]::MaxValue }; return (Get-Now) - $Since }

# True when the lead's process (lead-versions.json, by pid) started on dev-kit $WakeMinDevKit or later.
function Test-WakeLead([string]$Name, $ProcId) {
    $st = $leadVer[$Name]
    if (-not $st -or $st.Pid -ne [int]$ProcId) { return $false }
    $v = $null
    if (-not [version]::TryParse([string]$st.Version, [ref]$v)) { return $false }  # "older" too
    return $v -ge [version]$WakeMinDevKit
}

# The dev-kit state folder of a project (the registry's folder), computed by dev_kit_state.py; cached per path.
function Get-RegistryDir([string]$ProjectPath) {
    if ($registryDirs.ContainsKey($ProjectPath)) { return $registryDirs[$ProjectPath] }
    $code = 'import sys; sys.path.insert(0, sys.argv[1]); import dev_kit_state; print(dev_kit_state.project_state_dir(sys.argv[2], False))'
    $old = $env:DEV_KIT_STATE_DIR
    $env:DEV_KIT_STATE_DIR = $DevKitStateDir
    try { $r = Invoke-Python @('-c', $code, (Join-Path $DevKitDir 'scripts'), $ProjectPath) -NoStderr }
    finally { $env:DEV_KIT_STATE_DIR = $old }
    $out = $r.Out
    if ($r.Code -ne 0 -or -not $out.Trim()) { Write-WarnOnce "registry $ProjectPath" "cannot find the dev-kit state folder of $ProjectPath"; return $null }
    $registryDirs[$ProjectPath] = $out.Trim()
    return $registryDirs[$ProjectPath]
}

# The name of an active task session of the project's registry (not a lead; -NonOwner: not an owner session either)
# that is live and busy in this round's session list (status busy or state working), else $null. -Managers: only the
# sessions the lead itself runs (no owner session, none of $TalkNamePattern); -Any: an active record is enough, live or not.
function Get-BusyTask([string]$ProjectPath, [switch]$NonOwner, [switch]$Managers, [switch]$Any) {
    if ($null -eq $agents -or -not $ProjectPath) { return $null }
    $dir = Get-RegistryDir $ProjectPath
    if (-not $dir) { return $null }
    $f = Join-Path $dir 'sessions.json'
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    try { $records = @(Get-Content -Raw -Encoding UTF8 -LiteralPath $f | ConvertFrom-Json | ForEach-Object { $_ }) }
    catch { Write-WarnOnce "registry read $f" "cannot read $f : $_"; return $null }
    foreach ($r in $records) {
        if ($r.status -cne 'active' -or -not $r.id -or (Test-LeadName ([string]$r.name))) { continue }
        if (($NonOwner -or $Managers) -and $r.owner -eq $true) { continue }
        if ($Managers -and ([string]$r.name) -cmatch $TalkNamePattern) { continue }
        if ($Any) { return [string]$r.name }
        $wid = ([string]$r.id).Trim()
        $hit = Get-RegistryEntries $wid ([string]$r.job) |
            Where-Object { $_.pid -and ($_.status -eq 'busy' -or $_.state -eq 'working') } | Select-Object -First 1
        if ($hit) { return [string]$r.name }
    }
    return $null
}

# The live transcript file of a session id, or $null: the linkScanPath of its job (resume-lib.ps1 Get-JobState; a /clear
# keeps the job and its session id but writes a new file) when that file exists, else the newest <projects>\*\<id>.jsonl.
function Find-Transcript([string]$SessionId) {
    if (-not $SessionId) { return $null }
    $job = Get-JobState $SessionId
    if ($job -and $job.linkScanPath) {
        $live = Get-Item -LiteralPath ([string]$job.linkScanPath) -ErrorAction SilentlyContinue
        if ($live) { return $live }
    }
    $dir =if ($env:DEV_KIT_PROJECTS_DIR) { $env:DEV_KIT_PROJECTS_DIR } else { Join-Path $env:USERPROFILE '.claude\projects' }
    if (-not (Test-Path -LiteralPath $dir)) { return $null }
    return Get-ChildItem -LiteralPath $dir -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { Get-Item -LiteralPath (Join-Path $_.FullName "$SessionId.jsonl") -ErrorAction SilentlyContinue } |
        Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
}

# True when $Text is in the last 512 KB of the session's transcript.
function Test-TranscriptHas([string]$SessionId, [string]$Text) {
    $f = Find-Transcript $SessionId
    if (-not $f) { return $false }
    try {
        $fs = [IO.File]::Open($f.FullName, 'Open', 'Read', 'ReadWrite')
        try {
            $start = [Math]::Max(0, $fs.Length - 512KB)
            $null = $fs.Seek($start, 'Begin')
            $tail = (New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)).ReadToEnd()
        } finally { $fs.Dispose() }
    } catch { return $false }
    return $tail.IndexOf($Text, [StringComparison]::Ordinal) -ge 0
}

# What became of the message $Evt in a session (`sessions.py turn`): @{ Taken; Pushed; Error }, Error '-' for none, or $null
# when the call failed (a WARN once). Taken: the session has read it (a queued message is not). Pushed: after it the session
# called PushNotification and the call has a result; with $PushText in the turn of the message, or later with that text.
function Get-TurnOutcome([string]$SessionId, [string]$Evt, [string]$PushText = '') {
    $words = @('turn', '--id', $SessionId, '--evt', $Evt)
    # Windows PowerShell passes a quote to a native program unescaped.
    if ($PushText) { $words += '--push-text=' + ($PushText -replace '(\\*)"', '$1$1\"' -replace '(\\+)$', '$1$1') }
    $r = Invoke-Sessions $words
    if ($r.Code -ne 0 -or $r.Out -cnotmatch '^(yes|no) \| (yes|no) \| (\S+)$') {
        Write-WarnOnce 'turn' ("turn check failed (exit {0}): {1}" -f $r.Code, ($r.Out -replace '\s+', ' '))
        return $null
    }
    $out = @{ Taken = ($Matches[1] -ceq 'yes'); Pushed = ($Matches[2] -ceq 'yes'); Error = $Matches[3] }
    $warnedOnce.Remove('turn')
    return $out
}

# True when the session is idle or gone in a session list read after $Since (epoch), so a turn it had then is over.
function Test-TurnOver([string]$SessionId, [double]$Since) {
    if ($null -eq $agents -or $agentsAt -le $Since) { return $false }
    return -not @($agents | Where-Object { $_ -and $_.pid -and [string]$_.sessionId -ceq $SessionId -and $_.status -ne 'idle' }).Count
}

function New-WakeItem([string]$Target, [string]$Kind, [string]$Cause) {
    return @{ Id = (New-WakeId); Target = $Target; Kind = $Kind; Cause = $Cause; Mode = ''; Lines = @(); Kinds = @()
        EventKeys = @(); Marks = @(); Tries = 0; Created = (Get-Now); Sent = 0.0; FirstSent = 0.0; SessionId = ''
        DownSince = 0.0; NextTry = 0.0; TakenAt = 0.0; Expires = 0.0; NoPushTurns = 0; Text = ''; Detail = ''; From = ''; Relay = ''; RelayFailed = ''; Saving = $false }
}

function ConvertTo-WakeItem($o) {
    $h = @{}
    foreach ($k in 'Id', 'Target', 'Kind', 'Cause', 'Mode', 'SessionId', 'Text', 'Detail', 'From', 'Relay', 'RelayFailed') { $h[$k] = [string]$o.$k }
    foreach ($k in 'Created', 'Sent', 'FirstSent', 'DownSince', 'NextTry', 'TakenAt', 'Expires') { $h[$k] = [double]$o.$k }
    # Not named "Keys": a hashtable's own Keys property would win over such an entry.
    foreach ($k in 'Lines', 'Kinds', 'EventKeys') { $h[$k] = @(@($o.$k) | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ }) }
    $h.Marks = @(@($o.Marks) | Where-Object { $null -ne $_ } |
        ForEach-Object { @{ Project = [string]$_.Project; Kind = [string]$_.Kind; Id = [string]$_.Id; Key = [string]$_.Key; Tool = [string]$_.Tool } })
    $h.Saving = $o.Saving -eq $true
    $h.Tries = [int]$o.Tries; $h.NoPushTurns = [int]$o.NoPushTurns
    return $h
}

function Save-WakeJson([string]$Path, $Value) {
    $json = ConvertTo-Json -InputObject $Value -Depth 6
    $tmp = "$Path.$PID.tmp"
    [IO.File]::WriteAllText($tmp, $json, (New-Object System.Text.UTF8Encoding $false))
    Move-Item -Force -LiteralPath $tmp -Destination $Path
}

function Save-WakePending {
    try { Save-WakeJson $wakePendingFile @($wakePending) } catch { Write-Log "WARN cannot save $wakePendingFile : $_" }
}

function Save-WakeState {
    try { Save-WakeJson $wakeStateFile $wakeState } catch { Write-Log "WARN cannot save $wakeStateFile : $_" }
    try { Write-WakeStateRecords } catch { }
}

# wake-state.json as one flat table for the live records: "<map>|<key>" -> the value as compact json (ServiceNote: "ServiceNote|PC Service").
function Get-WakeFlat {
    $flat = @{ 'ServiceNote|PC Service' = (ConvertTo-Json -InputObject ([bool]$wakeState.ServiceNote) -Compress) }
    foreach ($map in 'SizePushed', 'LastWake', 'LimitNotified', 'LimitLast', 'LimitTold', 'LimitBack', 'MoveAsked', 'RetroDue', 'MoveBase', 'FillAsked', 'FillTokens', 'RestartTold', 'PushSent', 'Schedule', 'ErrorStops') {
        foreach ($k in @($wakeState[$map].Keys)) { $flat["$map|$k"] = (ConvertTo-Json -InputObject $wakeState[$map][$k] -Compress) }
    }
    return $flat
}

# One live record of kind wake_state per target (a lead's name or a session id) whose keys changed since the last save:
# changes = { <map>: { old, new } }, only the changed keys. The state loaded at start is the first baseline.
function Write-WakeStateRecords {
    if (-not (Test-RecordsOn)) { return }
    $now = Get-WakeFlat
    $old = $script:wakeFlatPrev
    $script:wakeFlatPrev = $now
    if ($null -eq $old) { return }
    $by = @{}
    foreach ($fk in @($now.Keys) + @($old.Keys | Where-Object { -not $now.ContainsKey($_) })) {
        if ($old[$fk] -ceq $now[$fk]) { continue }
        $map, $target = $fk -split '\|', 2
        if (-not $by.ContainsKey($target)) { $by[$target] = @{} }
        $by[$target][$map] = @{ old = (ConvertFrom-RecordJson $old[$fk]); new = (ConvertFrom-RecordJson $now[$fk]) }
    }
    foreach ($target in $by.Keys) {
        $f = @{ source = 'watcher'; changes = $by[$target] }
        if ($target -match '^[0-9a-f]{8}-[0-9a-f]{4}-') { $f.session = $target } else { $f.name = $target }
        Write-Record 'wake_state' $f
    }
}

function ConvertFrom-RecordJson([string]$Text) {
    if (-not $Text) { return $null }
    try { return (ConvertFrom-Json -InputObject $Text) } catch { return $Text }
}

# One live record of kind wake_pending: a message of the wake queue added (reason = its cause), merged with a line of
# the event kind $Why, dropped or turned into a phone push ($Why: taken, ...).
function Write-PendingRecord([string]$Action, $Item, [string]$Why) {
    try {
        if (-not (Test-RecordsOn)) { return }
        Write-Record 'wake_pending' @{ source = 'watcher'; action = $Action; name = [string]$Item.Target; session = [string]$Item.SessionId
            reason = $Why; evt = [string]$Item.Id; cause = [string]$Item.Cause; item_kind = [string]$Item.Kind
            kinds = @($Item.Kinds); tries = [int]$Item.Tries; lines = @($Item.Lines).Count; age_s = [int](Get-Age ([double]$Item.Created)) }
    } catch { }
}

# Adds a message to the wake queue (and records it).
function Add-PendingItem($Item) {
    [void]$wakePending.Add($Item)
    Write-PendingRecord 'add' $Item ([string]$Item.Cause)
}

# Queues one event line for a target (a lead or PC Service): merged into its message that is not sent yet while that
# stays within about 1500 characters. $Key: an event already queued with it is not queued again (sessions.py
# check prints an event each round until it is marked). $Mark: the sessions.py mark to run after delivery.
function Add-WakeLine([string]$Target, [string]$Kind, [string]$Line, [string]$EventKind, [string]$Key, $Mark) {
    if ($Key -and ($wakePending | Where-Object { $_.EventKeys -ccontains $Key })) {
        Write-Decision $Target 'event_queue' 'already_pending' -MemoKey "$Target|event_queue|$Key" -Extra @{ event_kind = $EventKind }
        return
    }
    $Line = Get-CleanLine $Line 600  # a `stale:` line with its ready push text (up to 200) is longer than the default 300
    $offKinds = @(Get-SavingOffKinds)
    $off = $offKinds -ccontains $EventKind  # what the saving mode holds never shares a message with what it lets go
    $item = $wakePending | Where-Object { $_.Target -ceq $Target -and $_.Cause -eq 'event' -and -not $_.Tries -and
        [bool]@($_.Kinds | Where-Object { $offKinds -ccontains $_ }).Count -eq $off -and
        (($_.Lines -join "`n").Length + $Line.Length) -le 1500 } | Select-Object -First 1
    $isNew = -not $item
    if ($isNew) { $item = New-WakeItem $Target $Kind 'event'; [void]$wakePending.Add($item) }
    $item.Lines += $Line
    if ($item.Kinds -cnotcontains $EventKind) { $item.Kinds += $EventKind }
    if ($Key) { $item.EventKeys += $Key }
    if ($Mark) { $item.Marks += $Mark }
    $script:wakeDirty = $true
    Write-PendingRecord $(if ($isNew) { 'add' } else { 'merge' }) $item $EventKind
}

# The message of an item: the event id, its lines and, for events, the instruction for the target. A phone item
# asks its relay session to push its text (a fresh session's PushNotification is refused, see the header).
$LeadQuietLine = 'This turn: no text before or between tool calls, in any language; only the final message your rules allow (a launch line or the restart line is fine).'
function Get-WakeText($Item) {
    if ($Item.Kind -eq 'phone' -and $Item.Detail) {
        return "[EVT-$($Item.Id)] Watcher: phone push request with a chat text.`n" +
            "Call the PushNotification tool once with exactly the next line as its text, then write as your whole reply exactly the lines after it, unchanged.`n" +
            $Item.Text + "`n" + $Item.Detail
    }
    if ($Item.Kind -eq 'phone') {
        return "[EVT-$($Item.Id)] Watcher: phone push request.`n" +
            "Call the PushNotification tool once with exactly the next line as its text, then write nothing else.`n" + $Item.Text
    }
    $out = @("[EVT-$($Item.Id)] Watcher:") + $Item.Lines
    if ($Item.Cause -eq 'event') {
        $out += $(if ($Item.Kind -eq 'lead') { 'Act on these lines per your project-lead skill.' }
            else { 'Act on these lines per your hub rules, section "Phone push".' })
    }
    if ($Item.Kind -eq 'lead' -and ($Item.Cause -eq 'event' -or $Item.Cause -eq 'mail')) {  # a Lead's event turn: no step notes (project-lead "Forced output")
        $out += $LeadQuietLine
    }
    return $out -join "`n"
}

function Invoke-WakeMarks($Item) {
    foreach ($mk in $Item.Marks) {
        if ($mk.Tool -ceq $RetroTool) {  # a retro due line: `<retro plugin> due --project <root> --mark <reason>` (Invoke-RetroDue)
            $r = Invoke-RulesKit @('due', '--project', $mk.Project, '--mark', $mk.Kind) $RetroMarkWaitSec
            if ($r.Code -ne 0) { Write-Log ("WARN retro mark {0} {1} failed (exit {2}): {3}" -f $mk.Project, $mk.Kind, $r.Code, ($r.Out -replace '\s+', ' ')) }
            continue
        }
        if ($mk.Tool -ceq 'limit') {  # a held limit line that went with a mail message (Add-HeldLimitLines)
            Set-LimitTold $mk.Id @{ Key = $mk.Key; T = $mk.Kind }
            Save-WakeState
            continue
        }
        if ($mk.Tool -ceq 'push') {  # a queued push (Invoke-PushQueue): its id is never sent again
            $wakeState.PushSent[$mk.Id] = Get-Now
            Save-WakeState
            continue
        }
        if ($mk.Tool -ceq 'mail') {  # a mailbox batch (Invoke-MailDue): its letters are delivered
            $r = Invoke-Sessions @('--project', $mk.Project, 'mail', 'done', '--ids', $mk.Id)
            if ($r.Code -ne 0) { Write-Log ("WARN mail done {0} failed (exit {1}): {2}" -f $mk.Id, $r.Code, ($r.Out -replace '\s+', ' ')) }
            continue
        }
        if ($mk.Tool -ceq 'late') {  # a late reason (Invoke-MailLate): shown, so the same reason is not sent again
            $r = Invoke-Sessions @('--project', $mk.Project, 'mail', 'late-mark', '--id', $mk.Id, '--key', $mk.Key)
            if ($r.Code -ne 0) { Write-Log ("WARN mail late-mark {0} failed (exit {1}): {2}" -f $mk.Id, $r.Code, ($r.Out -replace '\s+', ' ')) }
            continue
        }
        $words = @('--project', $mk.Project, 'mark', '--kind', $mk.Kind)
        if ($mk.Id) { $words += @('--id', $mk.Id) }
        $r = Invoke-Sessions ($words + @('--key', $mk.Key))
        if ($r.Code -ne 0) { Write-Log ("WARN mark {0} {1} failed (exit {2}): {3}" -f $mk.Kind, $mk.Id, $r.Code, ($r.Out -replace '\s+', ' ')) }
    }
}

function Remove-WakeItem($Item, [string]$Why = '') {
    $wakePending.Remove($Item); $script:wakeDirty = $true
    Write-PendingRecord 'drop' $Item $Why
}

# A message seen in the target's transcript (a phone item: its push was made, Test-PhonePushed): logged, its marks run,
# removed. An event message to PC Service stays, with TakenAt, until its turn ended (Invoke-EventOutcome).
function Test-WakeTaken($Item) {
    if ($Item.Kind -eq 'phone') { if (-not (Test-PhonePushed $Item)) { return $false } }
    elseif ($Item.TakenAt) { return $true }
    elseif (-not (Test-TranscriptHas $Item.SessionId "[EVT-$($Item.Id)]")) { return $false }
    $via = if ($Item.Kind -eq 'phone') { " via $($Item.Relay)" } else { '' }
    Write-Log ("WAKE-TAKEN {0} {1}{2} ({3:N0} s){4}" -f $Item.Target, $Item.Id, $via, (Get-Age $Item.Sent), (Get-IdSuffix $Item.SessionId))
    Invoke-WakeMarks $Item
    if ($Item.Kind -eq 'service' -and $Item.Cause -eq 'event') { $Item.TakenAt = Get-Now; $script:wakeDirty = $true; return $true }
    Remove-WakeItem $Item 'taken'
    return $true
}

# True when the relay of a phone item made the push. A relay that has the request is waited for, at most $PhoneRetrySec s
# after the send; one whose turn on it ended with no push is a failed relay, so Send-PhoneItem asks another session.
function Test-PhonePushed($Item) {
    $here = Test-TranscriptHas $Item.SessionId "[EVT-$($Item.Id)]"
    $o = Get-TurnOutcome $Item.SessionId $Item.Id $Item.Text
    if (-not $o) { return $here }  # the outcome cannot be read: a delivered request counts as done
    if ($o.Pushed) { return $true }
    if (-not $here -and -not $o.Taken) { return $false }
    $Item.NextTry = $Item.Sent + $PhoneRetrySec
    $script:wakeDirty = $true
    if (-not $o.Taken) { return $false }  # queued, not read yet
    if (-not $Item.TakenAt) { $Item.TakenAt = Get-Now }
    # After an error notice Claude Code often goes on by itself; a usage limit ends the turn at once.
    if ($o.Error -cne 'limit' -and -not (Test-TurnOver $Item.SessionId $Item.TakenAt)) { return $false }
    Write-Log "WAKE-FAILED phone $($Item.Id) via $($Item.Relay) $(if ($o.Error -ceq '-') { 'its turn ended with no push' } else { 'its turn ended by an error with no push' })$(Get-IdSuffix $Item.SessionId)"
    if ($o.Error -cne '-') { Set-NoPush $Item.SessionId }
    else {  # not counted for an error: in an outage every relay ends so, and the push must outlast it
        $Item.NoPushTurns++
        if ($Item.NoPushTurns -ge $WakeMaxTries) {
            Write-Log "PUSH-DROPPED $($Item.Id) $($Item.Text)"
            Invoke-WakeMarks $Item  # else its events are listed, and pushed, again
            Remove-WakeItem $Item 'no relay made the push'
            return $false
        }
    }
    $Item.RelayFailed = $Item.Relay
    $Item.SessionId = ''  # not looked at again
    if ($Item.Tries -lt $WakeMaxTries) { $Item.NextTry = 0.0 }
    return $false
}

# An event message PC Service took: dropped when its turn ended plainly or a push was made after it. A turn ended by an
# error lost it, unless the message of Invoke-ErrorResume gets the session going: after that outcome its lines go to the phone.
function Invoke-EventOutcome($Item, $Targets, $Handled) {
    $o = Get-TurnOutcome $Item.SessionId $Item.Id
    if (-not $o -or -not $o.Taken) {  # unreadable, or queued and not read yet
        if ((Get-Age $Item.TakenAt) -ge $PhoneRetrySec) { Remove-WakeItem $Item 'taken, outcome unknown' }
        return
    }
    if ($o.Pushed) { Remove-WakeItem $Item 'pushed'; return }
    $st = $wakeState.ErrorStops[$Item.SessionId]
    if ($o.Error -ceq '-') {
        if (-not $st -and (Test-TurnOver $Item.SessionId $Item.TakenAt)) { Remove-WakeItem $Item 'taken' }
        return
    }
    $lost = $o.Error -ceq 'limit' -or ($st -and ($st.Phase -ceq 'pushed' -or $st.Pushed) -and $st.Key -ceq $o.Error)
    if (-not $lost) {
        $t = $Targets['PC Service']
        if ($t -and $t.Live -and $t.SessionId -ceq $Item.SessionId) { $Item.DownSince = 0.0; return }  # Invoke-ErrorCheck is at it
        if (-not $Item.DownSince) { $Item.DownSince = Get-Now; $script:wakeDirty = $true }
        if ((Get-Age $Item.DownSince) -lt $WakeDownSec) { return }
    }
    if ($st) { Set-NoPush $Item.SessionId }  # its message may still come (wait): the push is not its work any more
    Invoke-WakeFallback $Item 'its turn ended by an error' $Targets $Handled
}

function Send-WakeItem($Item, $T) {
    if (-not $Item.Tries) { Write-Log "WAKE $($Item.Target) $($Item.Id) cause=$($Item.Cause) kinds=$($Item.Kinds -join ',')$(Get-IdSuffix $T.SessionId)" }
    else { Write-Decision $Item.Target 'resend' 'not_in_transcript' ([string]$Item.SessionId) -MemoKey "$($Item.Target)|resend|$($Item.Id)|$($Item.Tries)" -Extra @{ evt = $Item.Id; tries = $Item.Tries } }
    $Item.Mode = $(if ($Item.Target -ceq 'PC Service') { $ServiceWakeMode } else { $WakeMode })
    $Item.SessionId = $T.SessionId
    $Item.Tries++
    $Item.Sent = Get-Now
    if (-not $Item.FirstSent) { $Item.FirstSent = $Item.Sent }
    $script:wakeDirty = $true
    $wakeState.LastWake[$Item.Target] = $Item.Sent
    Save-WakeState
    $OwnerAsk = -not (Test-SendHeld $Item)  # for send-lib.ps1: what the full stop lets through
    $r = Send-Wake $T.Name (Get-WakeText $Item) $Item.Mode $Item.SessionId  # the session name: for the hub its system name, not 'PC Service'
    # Stopgap (cause: a SendMessage failure in Claude Code, cause unknown; docs/features/session-mailbox.md): the tool now and then
    # says a live session is not reachable, and the same send goes through minutes later. One resend after
    # $WakeUnreachableRetrySec s in this round. WAKE-RETRY <target> <id> (<reason>).
    if (-not $r.Ok -and $r.Reason -match 'not reachable|is reachable|no agent named') {
        Write-Log "WAKE-RETRY $($Item.Target) $($Item.Id) ($($r.Reason))$(Get-IdSuffix $Item.SessionId)"
        if ($WakeUnreachableRetrySec -gt 0) { Start-Sleep -Seconds $WakeUnreachableRetrySec }
        $r = Send-Wake $T.Name (Get-WakeText $Item) $Item.Mode $Item.SessionId
    }
    if (-not $r.Ok) {
        if (-not $wakeFailedSince[$Item.Target]) { $wakeFailedSince[$Item.Target] = $Item.Sent }
        Write-Log "WAKE-FAILED $($Item.Target) $($Item.Id) $($r.Reason)$(Get-IdSuffix $Item.SessionId)"; return
    }
    $wakeFailedSince.Remove($Item.Target)
    Write-Log "WAKE-SENT $($Item.Target) $($Item.Id) (try $($Item.Tries), mode $($Item.Mode))$(Get-IdSuffix $Item.SessionId)"
    $null = Test-WakeTaken $Item  # usually already in the transcript; else looked for in the next rounds
}

# The session that pushes a phone item: a live lead (an idle one first, any version, not one whose `restart status`
# says ready), PC Service only when no such lead is live or a lead's send of this item failed ($Item.RelayFailed, set by
# Send-PhoneItem: then PC Service first, the failed lead last); never the session that did not take the original message.
# A session with an open error stop (Invoke-ErrorCheck) only when no other is left, also for the push of its own stop; never one
# whose message is still due (wait): a plain end after the push would pass for "it went on", and its cut work would be forgotten.
# A paused lead (Get-Pause) only when neither another lead nor PC Service can do it.
# $null: none.
function Get-PushRelay($Item, $Targets) {
    $stopped = @($wakeState.ErrorStops.Keys | Where-Object { $wakeState.ErrorStops[$_].Phase -cne 'old' })
    $relay = Get-RelayAmong $Item $Targets { param($sid) $stopped -cnotcontains $sid }
    $told = @($stopped | Where-Object { $wakeState.ErrorStops[$_].Phase -cne 'wait' })
    if (-not $relay -and $told.Count) { $relay = Get-RelayAmong $Item $Targets { param($sid) $told -ccontains $sid } }
    return $relay
}

# Get-PushRelay among the live sessions whose id $Fits says yes to.
function Get-RelayAmong($Item, $Targets, [scriptblock]$Fits) {
    $service = $Targets['PC Service']
    $from = if ($Item.Cause -ceq 'error') { '' } else { [string]$Item.From }  # an error push: From is only its first stop
    $serviceOk = $service -and $service.Live -and $from -cne 'PC Service' -and (& $Fits $service.SessionId)
    $failed = [string]$Item.RelayFailed
    if ($serviceOk -and $failed -and $failed -cne 'PC Service') { return 'PC Service' }
    $leads = @($servers | Where-Object { $_.Lead -and $_.Session -cne $from } | ForEach-Object { $_.Session } |
        Where-Object { $Targets[$_] -and $Targets[$_].Live -and (& $Fits $Targets[$_].SessionId) })
    $order = @($leads | Where-Object { $Targets[$_].Idle -and $_ -cne $failed }) + @($leads | Where-Object { -not $Targets[$_].Idle -and $_ -cne $failed }) +
        @($leads | Where-Object { $_ -ceq $failed })
    # The memory push goes with a text for the chat: to a lead whose prompt cache is still warm (its last row is younger than
    # $MoveQuietMin), an idle one first, else to the row marked MemoryPush, else as any push.
    if ($Item.Cause -ceq 'memory') {
        $warm = @($order | Where-Object { $_ -cne $failed } | Where-Object {
                $tr = Find-Transcript ([string]$Targets[$_].SessionId)
                $last = if ($tr) { Get-LastRowTime $tr } else { $null }
                $last -and ([datetime]::UtcNow - $last).TotalMinutes -lt $MoveQuietMin })
        $keeper = @($servers | Where-Object { $_.MemoryPush } | ForEach-Object { $_.Session } | Where-Object { $order -ccontains $_ -and $_ -cne $failed })
        $first = $warm + $keeper
        $order = $first + @($order | Where-Object { $first -cnotcontains $_ })
    }
    $paused = $null
    foreach ($name in $order) {
        $path = $Targets[$name].Row.Path
        if ($path -and (Invoke-LeadRestartFile $path @('status')) -match '^ready ') {
            Write-Decision $name 'phone_relay' 'relay_ready_skipped' ([string]$Targets[$name].SessionId) -Gap $DecisionGapSec
            continue
        }
        if (Get-Pause $name $Targets[$name]) {
            Write-Decision $name 'phone_relay' 'relay_paused_skipped' ([string]$Targets[$name].SessionId) -Gap $DecisionGapSec
            if (-not $paused) { $paused = $name }
            continue
        }
        return $name
    }
    if ($serviceOk) { return 'PC Service' }
    return $paused  # the last resort: Send-PhoneItem wakes it first
}

# A phone push (a size push, or event lines whose target did not take them), sent as a message asking a relay
# session (Get-PushRelay) to push it: a fresh session's PushNotification is refused (plugins/dev-kit/claude-facts.md,
# "A push from a fresh session is refused").
# Done when the relay made the push (Test-PhonePushed), then the marks run. Not in its transcript: sent
# again after $WakeConfirmSec s, after $WakeMaxTries sends every $PhoneRetrySec s; dropped only by Test-PhonePushed.
function Send-PhoneItem($Item, $Targets, $Handled) {
    if ($Item.NextTry -and (Get-Now) -lt $Item.NextTry) {
        Write-Decision 'phone' 'phone_send' 'retry_wait' -MemoKey "phone|phone_send|$($Item.Id)" -Extra @{ evt = $Item.Id; tries = $Item.Tries }
        return
    }
    # Still pending after a send: the relay did not take it within the confirm window (the round's delivery check ran
    # first), which counts as a failed send of that relay, so the next try goes to another one.
    if ($Item.Tries -and $Item.Relay) { $Item.RelayFailed = $Item.Relay }
    $relay = Get-PushRelay $Item $Targets
    if (-not $relay) {
        Write-Log "WAKE-FALLBACK-NONE phone $($Item.Id) (no live lead or PC Service to push it; next try in $PhoneRetrySec s)"
        Write-Decision 'phone' 'phone_send' 'no_relay' -MemoKey "phone|phone_send|$($Item.Id)" -Extra @{ evt = $Item.Id; tries = $Item.Tries }
        $Item.NextTry = (Get-Now) + $PhoneRetrySec
        $script:wakeDirty = $true
        return
    }
    if ($Handled[$relay]) {  # one message per target per round
        Write-Decision $relay 'phone_send' 'relay_busy_this_round' ([string]$Targets[$relay].SessionId) -MemoKey "phone|phone_send|$($Item.Id)" -Extra @{ evt = $Item.Id }
        return
    }
    $Handled[$relay] = $true
    $pause = Get-Pause $relay $Targets[$relay]
    if ($pause) { Invoke-PauseWake $relay $pause 'phone' ([string]$Targets[$relay].SessionId); return }  # sent after its move
    if (-not $Item.Tries -and -not $Item.From) { Write-Log "WAKE phone $($Item.Id) cause=$($Item.Cause) kinds=$($Item.Kinds -join ',')$(Get-IdSuffix $Targets[$relay].SessionId)" }
    $Item.Relay = $relay
    $Item.Mode = $(if ($relay -ceq 'PC Service') { $ServiceWakeMode } else { $WakeMode })
    $Item.SessionId = $Targets[$relay].SessionId
    $Item.Tries++
    $Item.Sent = Get-Now
    $Item.TakenAt = 0.0
    $Item.NextTry = $Item.Sent + $(if ($Item.Tries -lt $WakeMaxTries) { $WakeConfirmSec } else { $PhoneRetrySec })
    $script:wakeDirty = $true
    $wakeState.LastWake[$relay] = $Item.Sent
    Save-WakeState
    $OwnerAsk = -not (Test-SendHeld $Item)  # for send-lib.ps1, as in Send-WakeItem
    $r = Send-Wake $Targets[$relay].Name (Get-WakeText $Item) $Item.Mode $Item.SessionId  # the relay's session name (the hub's system name for 'PC Service')
    if (-not $r.Ok) {
        $Item.RelayFailed = $relay  # the next try goes to another relay (Get-PushRelay)
        Write-Log "WAKE-FAILED phone $($Item.Id) via $relay $($r.Reason)$(Get-IdSuffix $Item.SessionId)"; return
    }
    $Item.RelayFailed = ''  # in flight (Test-PhoneInFlight)
    Write-Log "WAKE-SENT phone $($Item.Id) via $relay (try $($Item.Tries), mode $($Item.Mode))$(Get-IdSuffix $Item.SessionId)"
    $null = Test-WakeTaken $Item
}

# True in the hours with no queued push.
function Test-PushNight {
    $h = (Get-Date).Hour
    if ($PushNightFrom -le $PushNightTo) { return $h -ge $PushNightFrom -and $h -lt $PushNightTo }
    return $h -ge $PushNightFrom -or $h -lt $PushNightTo
}

# Whether the owner pressed the benefit a queued push is about (dev-kit's scripts/benefit_alarm.py): its ids are `claude-<key>` and
# `claude-<key>-end-...`. Its files stay until they expire, so a wrong mark taken away brings the reminders back.
function Test-BenefitPressed([string]$Id) {
    $file = Join-Path $DevKitStateDir 'benefit-pressed.json'
    if ($Id -cnotlike 'claude-*' -or -not (Test-Path -LiteralPath $file)) { return $false }
    try { $keys = @(([IO.File]::ReadAllText($file, [Text.Encoding]::UTF8) | ConvertFrom-Json).PSObject.Properties.Name) } catch { return $false }
    return ($Id -creplace '^claude-', '' -creplace '-end-[0-9-]+$', '') -cin $keys
}

# The dated pushes other plugins left in the queue folder (see the header): the due ones become phone items.
# -SavingOnly: only those of a saving mode itself (dev-kit's saving_modes.py, "saving": true), which pass it. "detail": a text
# the relay writes into its chat; such a push goes to a warm relay, as the memory push (cause memory).
function Invoke-PushQueue([switch]$SavingOnly) {
    $dir = Join-Path $DevKitStateDir 'push-queue'
    if (-not (Test-Path -LiteralPath $dir)) { return }
    $old = @($wakeState.PushSent.Keys | Where-Object { (Get-Age ([double]$wakeState.PushSent[$_])) -gt 400 * 86400 })
    if ($old.Count) { foreach ($id in $old) { $wakeState.PushSent.Remove($id) }; Save-WakeState }
    $now = Get-Now
    foreach ($file in @(Get-ChildItem -LiteralPath $dir -Filter '*.json' -File | Sort-Object Name)) {
        try {
            $push = [IO.File]::ReadAllText($file.FullName, [Text.Encoding]::UTF8) | ConvertFrom-Json
            $id = [string]$push.id; $at = [double]$push.at; $expires = [double]$push.expires
            $text = Get-PhoneText '' @([string]$push.text)
            if ($id -cnotmatch '^[A-Za-z0-9_-]{1,100}$' -or -not $text -or $expires -le 0) { throw 'no id, text or expires' }
        } catch {
            if (Test-Path -LiteralPath $file.FullName) { Write-WarnOnce "push $($file.Name)" "queued push $($file.Name) unreadable: $_" }
            continue
        }
        if ($SavingOnly -and $push.saving -ne $true) { continue }
        if ($wakePending | Where-Object { $_.EventKeys -ccontains "push|$id" }) { continue }
        $sent = $wakeState.PushSent.ContainsKey($id)
        if ($sent -or $expires -le $now) {
            if (-not $sent) { Write-Log "PUSH-EXPIRED $id" }
            Remove-Item -LiteralPath $file.FullName -Force -ErrorAction SilentlyContinue
            continue
        }
        if ($at -gt $now -or (Test-PushNight) -or (Test-BenefitPressed $id)) { continue }
        if ($push.needs -and -not $wakeState.PushSent.ContainsKey([string]$push.needs)) { continue }
        $item = New-WakeItem 'phone' 'phone' 'queued'
        $item.Kinds = @('queued'); $item.Text = $text; $item.Expires = $expires; $item.EventKeys = @("push|$id")
        if ($push.saving -eq $true) { $item.Saving = $true }
        if ($push.detail) { $item.Cause = 'memory'; $item.Detail = [string]$push.detail }
        $item.Marks = @(@($id) + @($push.covers) | Where-Object { $_ } | ForEach-Object { @{ Project = ''; Kind = 'queued'; Id = [string]$_; Key = ''; Tool = 'push' } })
        Add-PendingItem $item
        $script:wakeDirty = $true
        Write-Log "PUSH-QUEUED $id $($item.Id)"
    }
}

# The push of pc_memory.py (push.json: id, text, detail), once per shortage: sessions wait for memory over 10 minutes. The file
# taken away tells the script that the push is on its way; at night it stays, and is written anew each round.
function Invoke-MemoryPush {
    $file = Join-Path $memoryDir 'push.json'
    if (-not (Test-Path -LiteralPath $file) -or (Test-PushNight)) { return }
    $push = [IO.File]::ReadAllText($file, [Text.Encoding]::UTF8) | ConvertFrom-Json
    $item = New-WakeItem 'phone' 'phone' 'memory'
    $item.Kinds = @('memory'); $item.Text = Get-PhoneText '' @([string]$push.text); $item.Detail = [string]$push.detail
    $item.Expires = (Get-Now) + 1800; $item.EventKeys = @("push|memory-$([string]$push.id)")
    Remove-Item -LiteralPath $file -Force -ErrorAction Stop
    Add-PendingItem $item
    $script:wakeDirty = $true
    Write-Log "PUSH-QUEUED memory-$($push.id) $($item.Id)"
}

# The push for a background session that stands on Claude Code's permission prompt, its own or a helper's, for 3 minutes
# (`sessions.py held`; docs/features/fewer-pushes.md): a phone item like a queued push, with the id
# held-<short id>-<start>, so each prompt is pushed once and none at night. One whose prompt is over before it went is
# dropped (HELD-OVER <id>). Python runs only while the session list shows such a prompt.
function Invoke-HeldPush {
    # One a relay may still push is left alone; past its next try it would go to another relay, so it is judged again.
    $waiting = @(@($wakePending) | Where-Object { $_ -and $_.Cause -ceq 'held' -and (-not (Test-PhoneInFlight $_) -or (Get-Now) -ge $_.NextTry) })
    $now = @{}
    if (@($agents | Where-Object { $_.id -and $_.pid -and $_.waitingFor -ceq 'permission prompt' }).Count) {
        New-Item -ItemType Directory -Force (Join-Path $StateDir 'wake') | Out-Null
        $file = Join-Path $StateDir 'wake\agents.json'
        [IO.File]::WriteAllText($file, [string]$agentsText, (New-Object System.Text.UTF8Encoding $false))
        $r = Invoke-Sessions @('held') $file
        if ($r.Code -ne 0) { Write-WarnOnce 'held prompts' ("held prompt check failed (exit {0}): {1}" -f $r.Code, ($r.Out -replace '\s+', ' ')); return }
        $warnedOnce.Remove('held prompts')
        foreach ($line in ($r.Out -split "`r?`n")) { if ($line -cmatch '^(held-[0-9A-Za-z]+-\d+) \| (.+)$') { $now[$Matches[1]] = $Matches[2] } }
    }
    foreach ($item in $waiting) {
        $id = ([string]@($item.EventKeys)[0]).Substring(5)
        if ($now.ContainsKey($id)) { $item.Text = Get-PhoneText '' @($now[$id]) }
        else { Write-Log "HELD-OVER $id"; Remove-WakeItem $item 'prompt over' }
    }
    foreach ($id in $now.Keys) {
        if ($wakeState.PushSent.ContainsKey($id) -or ($wakePending | Where-Object { $_.EventKeys -ccontains "push|$id" })) { continue }
        $item = New-WakeItem 'phone' 'phone' 'held'  # its own cause: work stands on it, so the saving mode lets it through
        $item.Kinds = @('held'); $item.Text = Get-PhoneText '' @($now[$id]); $item.Expires = (Get-Now) + 86400; $item.EventKeys = @("push|$id")
        $item.Marks = @(@{ Project = ''; Kind = 'queued'; Id = $id; Key = ''; Tool = 'push' })
        Add-PendingItem $item
        $script:wakeDirty = $true
        Write-Log "PUSH-QUEUED $id $($item.Id)"
    }
}

# Whether a queued push may be sent (again) now; one that expired while no session could push it is dropped. One a relay
# may still push is waited for, at most $PhoneRetrySec s after the send; a request that reached the relay then counts as
# sent, so the next wording of the same id does not double it.
function Test-QueuedPushDue($Item) {
    if ($Item.NextTry -and (Get-Now) -lt $Item.NextTry) { return $false }
    $id = ([string]@($Item.EventKeys)[0]).Substring(5)
    if (Test-BenefitPressed $id) { Write-Log "PUSH-PRESSED $id"; Remove-WakeItem $Item 'pressed'; return $false }
    if ($Item.Expires -le (Get-Now)) {
        if (Test-PhoneInFlight $Item) {
            if ((Get-Age $Item.Sent) -lt $PhoneRetrySec) { return $false }
            if (Test-TranscriptHas $Item.SessionId "[EVT-$($Item.Id)]") { Invoke-WakeMarks $Item }
        }
        Write-Log "PUSH-EXPIRED $id"
        Remove-WakeItem $Item 'expired'
        return $false
    }
    return -not (Test-PushNight)
}

function Get-PhoneText([string]$Head, [string[]]$Lines) {
    $t = Get-CleanLine ((@($Head) + $Lines | Where-Object { $_ }) -join '; ') 1000
    if ($t.Length -gt 199) { $t = $t.Substring(0, 196) + '...' }
    return $t
}

# A message the target did not take: event lines go to the phone (by a relay, see Send-PhoneItem); a move ask or a
# note is dropped.
function Invoke-WakeFallback($Item, [string]$Why, $Targets, $Handled) {
    if ($Item.Cause -ne 'event') {
        Write-Log "WAKE-FAILED $($Item.Target) $($Item.Id) $Why; a $($Item.Cause) is not pushed, dropped$(Get-IdSuffix $Item.SessionId)"
        Remove-WakeItem $Item "not_taken: $Why"
        return
    }
    $head = if ($Item.TakenAt) { "$($Item.Target) не обробив повідомлення" }  # Invoke-EventOutcome
        elseif ($Item.Kind -eq 'service') { "PC Service не піднявся - запусти його на комп'ютері" }
        elseif ($Why -eq 'not live') { "$($Item.Target) не на зв'язку" } else { "$($Item.Target) не взяв повідомлення" }
    Write-Log "WAKE-FALLBACK $($Item.Target) $($Item.Id) ($Why)$(Get-IdSuffix $Item.SessionId)"
    Write-PendingRecord 'fallback' $Item $Why
    $Item.From = $Item.Target; $Item.Target = 'phone'; $Item.Kind = 'phone'
    $Item.Text = Get-PhoneText $head $Item.Lines
    $Item.Tries = 0; $Item.Sent = 0.0; $Item.NextTry = 0.0; $Item.SessionId = ''; $Item.RelayFailed = ''; $Item.TakenAt = 0.0; $Item.NoPushTurns = 0
    $script:wakeDirty = $true
    Send-PhoneItem $Item $Targets $Handled
}

# The FILL ask of a live lead past $FillLimit of its window (Invoke-SizeCheck): task sessions and PC Service are not
# asked; a lead with a handoff marker (saved or go) is already on its way and is not asked either, nor marked, so it is
# asked if the marker goes and the same context stays. When it is due: Test-FillDue.
function Invoke-FillAsk($Targets, [string]$Name, [string]$SessionId, [int64]$Tokens, [int64]$Window) {
    $s = $servers | Where-Object { $_.Lead -and $_.Session -ceq $Name -and $_.Path } | Select-Object -First 1
    if (-not $s) { return }
    $t = $Targets[$Name]
    if (-not $t -or -not $t.Live -or -not (Test-WakeLead $Name $t.Agent.pid)) { return }
    if ($wakePending | Where-Object { $_.EventKeys -ccontains "$Name|fillself|$SessionId" }) { return }  # its last ask still waits
    if ((Invoke-Sessions @('--project', $s.Path, 'handoff', 'status')).Out -cmatch '^(saved|go|paused) ') { return }
    $line = $FillLine.Replace('{0}', [string][Math]::Floor(100 * $Tokens / $Window)).Replace('{1}', [string]$Window).Replace('{P}', $(if ($s.Path -notmatch '"') { " --project `"$($s.Path)`"" } else { '' }))
    # A lead event line (kind fillself): held while the owner talks and retried like the other events, never dropped.
    Add-WakeLine $Name 'lead' $line 'fillself' "$Name|fillself|$SessionId" $null
    $wakeState.FillAsked[$SessionId] = Get-Now
    $wakeState.FillTokens[$SessionId] = [double]$Tokens
    Save-WakeState
    Write-Log "FILL-ASKED $Name $SessionId $Tokens"
}

# Whether the fill ask of a session of this size is due: never asked, grown by $FillGrow of the window since the last ask, or
# past the limit anew after a compaction. The size kept is the lowest since the ask (the rule of fill_due in sessions.py).
function Test-FillDue([string]$SessionId, [int64]$Tokens, [int64]$Window, [double]$Share = $FillLimit) {
    if ($Window -le 0) { return $false }
    $limit = $Share * $Window
    if (-not $wakeState.FillAsked.ContainsKey($SessionId)) { return $Tokens -ge $limit }
    $low = if ($wakeState.FillTokens.ContainsKey($SessionId)) { [double]$wakeState.FillTokens[$SessionId] } else { $limit }
    if ($Tokens -lt $low) { $wakeState.FillTokens[$SessionId] = [double]$Tokens; Save-WakeState; return $false }
    return $Tokens -ge $limit -and ($low -lt $limit -or $Tokens -ge $low + $FillGrow * $Window)
}

# One `sessions.py size` call for the live leads, task sessions and PC Service: the size push and the SIZE lines.
function Invoke-SizeCheck($Targets) {
    $ids = [ordered]@{}
    foreach ($id in $liveSessions.Keys) { $ids[$id] = $liveSessions[$id] }
    $service = $Targets['PC Service']
    if ($service -and $service.Live -and $service.SessionId) { $ids[$service.SessionId] = 'PC Service' }
    foreach ($x in @(Get-ScheduleSessions @())) { if (-not $ids.Contains($x.Id)) { $ids[$x.Id] = $x.Name } }  # for Test-MoveGrown
    if (-not $ids.Count) { return }
    $logNow = (Get-Age $lastSizeLog) -ge $SizeLogMin * 60
    $words = @('size') + @($ids.Keys | ForEach-Object { '--id', $_ })
    if ($logNow) { $words += @('--wakes', (Join-Path $StateDir 'size-state.json')) }
    $r = Invoke-Sessions $words
    if ($r.Code -ne 0) { Write-WarnOnce 'size' ("size check failed (exit {0}): {1}" -f $r.Code, ($r.Out -replace '\s+', ' ')); return }
    $warnedOnce.Remove('size')
    if ($logNow) { $script:lastSizeLog = Get-Now }
    # No longer live (a move gives a new id). A live one not in $ids stays: a scheduled session is known only after the
    # first `schedule due` of a watcher run, and its baseline must outlive that start.
    $liveSids = @($agents | Where-Object { $_ -and $_.pid } | ForEach-Object { [string]$_.sessionId })
    $gone = @($wakeState.MoveBase.Keys | Where-Object { -not $ids.Contains($_) -and $liveSids -cnotcontains $_ })
    if ($gone.Count) { foreach ($old in $gone) { $wakeState.MoveBase.Remove($old) }; Save-WakeState }
    $gone = @($wakeState.FillAsked.Keys | Where-Object { -not $ids.Contains($_) })
    if ($gone.Count) { foreach ($old in $gone) { $wakeState.FillAsked.Remove($old); $wakeState.FillTokens.Remove($old) }; Save-WakeState }
    $due = @()  # (name, thousands of tokens) of the sessions that pass the share this round: one push for all
    foreach ($line in ($r.Out -split "`r?`n")) {
        $p = @($line -split ' \| ' | ForEach-Object { $_.Trim() })
        if ($p.Count -lt 4 -or -not $ids.Contains($p[0])) { continue }
        $tokens = 0L; $window = 0L
        if (-not [int64]::TryParse($p[1], [ref]$tokens) -or -not [int64]::TryParse($p[2], [ref]$window)) { continue }
        $sid = $p[0]; $name = $ids[$sid]
        if ($logNow) { Write-Log ("SIZE {0} {1} {2}{3}" -f $name, $sid, $tokens, $(if ($p.Count -ge 6) { " $($p[4]) $($p[5])" } else { '' })) }
        $sessionTokens[$sid] = $tokens
        if (-not $wakeState.MoveBase.ContainsKey($sid) -and
                ($agents | Where-Object { $_ -and [string]$_.sessionId -ceq $sid -and $_.status -eq 'idle' })) {
            $wakeState.MoveBase[$sid] = [double]$tokens  # the first size seen idle after a start or move (Test-MoveGrown)
            Save-WakeState
            Write-Log "MOVE-BASE $name $sid $tokens"
        }
        if ($window -gt 0 -and $tokens -ge $SizePushShare * $window -and -not $wakeState.SizePushed.ContainsKey($sid)) {
            $wakeState.SizePushed[$sid] = $tokens
            Save-WakeState
            Write-Log "PUSH-SIZE $name $sid $tokens"
            $due += , @($name, [Math]::Round($tokens / 1000))
        }
        $share = $FillLimit
        if ($line -match ' \| limit=(0\.\d+)\s*$') { $share = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture) }
        if (Test-FillDue $sid $tokens $window $share) { Invoke-FillAsk $Targets $name $sid $tokens $window }
    }
    if (-not $due.Count) { return }
    $item = New-WakeItem 'phone' 'phone' 'size'
    $item.Kinds = @('size')
    $item.Text = if ($due.Count -eq 1) { Get-PhoneText '' @("$($due[0][0]): розмова $($due[0][1]) тис. токенів - перенеси її в нову сесію") }
        else { Get-PhoneText '' @((($due | ForEach-Object { "$($_[0]): $($_[1]) тис." }) -join ', ') + ' токенів - перенеси ці розмови в нові сесії') }
    Add-PendingItem $item
    $script:wakeDirty = $true
}

# The names of the leads that get a limit notice now: a lead of the list with a Path that is live and passes the gate of
# the lead events (Test-WakeLead).
function Get-NoticeLeads($Targets) {
    $names = @()
    foreach ($s in $servers) {
        if (-not $s.Lead -or -not $s.Path -or -not (Test-Path -LiteralPath $s.Path)) { continue }
        $t = $Targets[$s.Session]
        if ($t -and $t.Live -and (Test-WakeLead $s.Session $t.Agent.pid)) { $names += [string]$s.Session }
    }
    return $names
}

# The limit notices (see the header): one `limit_notices.py notices` call when the usage log changed or $LimitNoticeSec s
# passed since the last call (the `back` lines are time based). A `notice` line goes to every live lead that works now
# (Test-LimitOpen; held for the others, see the header, "Held") (wake line of kind limitnote, no `sessions.py mark`), the names are kept in wake-state.json LimitNotified under <limit>|<reset epoch>; a
# `back` line goes to the leads kept under its key that are live and work or may wait for it (Test-LimitBackNow), then the
# key is removed. The thresholds and the
# once-per-window marks are the script's own. Keys more than 8 days past their reset are dropped. For the leads that
# were not live then: the last notice of each limit is kept in LimitLast, the threshold each lead got in LimitTold
# (<limit>|<reset epoch>|<name>), and a `back` line for a told lead that does not get it now waits in LimitBack
# (Invoke-LimitCatchUp sends both).
function Invoke-LimitNotices($Targets) {
    $usageLog = if ($env:DEV_KIT_USAGE_LOG) { Join-Path $env:DEV_KIT_USAGE_LOG 'usage-log.jsonl' }
        elseif ($SpendSlot -and $SpendSlot.Data -cne '-') { Join-Path $env:USERPROFILE ('.claude\' + $SpendSlot.Data + '\usage-log.jsonl') }
        else { $null }
    if (-not $usageLog) { return }
    $f = Get-Item -LiteralPath $usageLog -ErrorAction SilentlyContinue
    if (-not $f) { return }
    $written = [string]$f.LastWriteTimeUtc.Ticks
    if ($written -ceq $script:lastNoticeWrite -and (Get-Age $script:lastNoticeCall) -lt $LimitNoticeSec) { return }
    $script:lastNoticeWrite = $written
    $script:lastNoticeCall = Get-Now
    $py = Join-Path $SpendKitDir 'scripts\limit_notices.py'
    if (-not (Test-Path -LiteralPath $py)) { return }  # no paid-api plugin next to this plugin: no notices, no warning
    $r = Invoke-Python @($py, 'notices', '--mark', (Join-Path $StateDir 'limit-notices.json'), '--log', $usageLog) -NoStderr
    if ($r.Code -ne 0) { Write-WarnOnce 'notices' ("limit notices failed (exit {0}): {1}" -f $r.Code, ($r.Out -replace '\s+', ' ')); return }
    $warnedOnce.Remove('notices')
    $live = $null; $leads = $null  # $leads: the live ones that get a notice now
    $changed = $false
    foreach ($line in ($r.Out -split "`r?`n")) {
        $p = @($line -split ' \| ' | ForEach-Object { $_.Trim() })
        if ($p[0] -cin 'notice', 'back' -and $null -eq $live) {
            $live = @(Get-NoticeLeads $Targets)
            $leads = @($live | Where-Object { Test-LimitOpen $_ $Targets[$_] })
        }
        if ($p[0] -ceq 'notice' -and $p.Count -ge 6) {
            $limit = $p[1]; $key = "$limit|$($p[4])"
            $text = $p[5..($p.Count - 1)] -join ' | '
            foreach ($name in $leads) {
                Add-WakeLine $name 'lead' $text 'limitnote' "limitnote|$key|$($p[2])|$name" $null
                $wakeState.LimitTold["$key|$name"] = [double]$p[2]
            }
            foreach ($k in @($wakeState.LimitLast.Keys | Where-Object { $_.StartsWith("$limit|") -and $_ -cne $key })) {
                $wakeState.LimitLast.Remove($k)  # a moved reset opened a new window: the old one is never sent late
            }
            foreach ($k in @($wakeState.LimitBack.Keys | Where-Object { $_.StartsWith("$limit|") -and $_ -cne $key })) {
                $b = $wakeState.LimitBack[$k]  # the older window's reset line is out of date, save for a lead that holds or paused work
                $b.To = @(@($b.To) | Where-Object { $Targets[$_] -and (Test-LimitBackNow $_ $b.Now $Targets[$_]) })
                if (-not $b.To.Count) { $wakeState.LimitBack.Remove($k) }
            }
            $wakeState.LimitLast[$key] = @{ T = [double]$p[2]; Text = $text }
            $known = @(@($wakeState.LimitNotified[$key]) | Where-Object { $_ })  # @(...) twice: never a lone $null element
            $wakeState.LimitNotified[$key] = @($known) + @($leads | Where-Object { $known -cnotcontains $_ })
            if (-not $wakeState.LimitNotified[$key].Count) { $wakeState.LimitNotified.Remove($key) }
            $changed = $true
            $held = @($live | Where-Object { $leads -cnotcontains $_ })
            Write-Log ("LIMIT-NOTICE {0} {1} {2} leads={3}{4}" -f $limit, $p[2], $p[3], $(if ($leads.Count) { $leads -join ',' } else { 'none' }),
                $(if ($held.Count) { ' held=' + ($held -join ',') } else { '' }))
        } elseif ($p[0] -ceq 'back' -and $p.Count -ge 4) {
            $limit = $p[1]; $key = "$limit|$($p[2])"
            $text = $p[3..($p.Count - 1)] -join ' | '
            $told = @(@($wakeState.LimitNotified[$key]) | Where-Object { $_ })
            $now = @($told | Where-Object { $limit -ceq 'week' -and [double]$wakeState.LimitTold["$key|$_"] -ge $LimitHoldWorkAt })
            $send = @($live | Where-Object { $told -ccontains $_ -and ($leads -ccontains $_ -or (Test-LimitBackNow $_ $now $Targets[$_])) })
            foreach ($name in $send) { Add-WakeLine $name 'lead' $text 'limitnote' "limitnote|$key|back|$name" $null }
            $later = @($told | Where-Object { $send -cnotcontains $_ })  # told, not live or nothing to do now: they get it later
            if ($later.Count) { $wakeState.LimitBack[$key] = @{ Text = $text; To = @($later); Now = @($now | Where-Object { $later -ccontains $_ }) } }
            $wakeState.LimitNotified.Remove($key)
            $wakeState.LimitLast.Remove($key)
            foreach ($k in @($wakeState.LimitTold.Keys | Where-Object { $_.StartsWith("$key|") })) { $wakeState.LimitTold.Remove($k) }
            $changed = $true
            Write-Log ("LIMIT-BACK {0} leads={1}{2}" -f $limit, $(if ($send.Count) { $send -join ',' } else { 'none' }),
                $(if ($later.Count) { ' later=' + ($later -join ',') } else { '' }))
        }
    }
    $cutoff = (Get-Now) - 8 * 86400
    foreach ($key in @($wakeState.LimitNotified.Keys)) {
        $reset = 0L
        if (-not [int64]::TryParse(($key -split '\|')[-1], [ref]$reset) -or $reset -lt $cutoff) { $wakeState.LimitNotified.Remove($key); $changed = $true }
    }
    foreach ($map in 'LimitLast', 'LimitBack', 'LimitTold') {
        foreach ($key in @($wakeState[$map].Keys)) {
            $reset = 0L
            if (-not [int64]::TryParse(($key -split '\|')[1], [ref]$reset) -or $reset -lt $cutoff) { $wakeState[$map].Remove($key); $changed = $true }
        }
    }
    if ($changed) { Save-WakeState }
}

# True when the live lead $Name works now (busy, or a Manager of its registry is) and a limit line queued now would also go
# now: no message in flight to it or other than an event waiting (a mail message: the line goes inside it), no $WakeCooldownSec since its last one, no talk with the owner. A line queued earlier
# could wait in the queue until the lead sleeps again, and then wake it.
function Test-LimitOpen([string]$Name, $T) {
    if (-not ($T.Agent.status -eq 'busy' -or $T.Agent.state -eq 'working' -or (Get-BusyTask ([string]$T.Row.Path) -Managers))) { return $false }
    if ($wakePending | Where-Object { $_.Target -ceq $Name -and ($_.Tries -or $_.Cause -cne 'event') }) { return $false }
    if ((Get-Age ([double]$wakeState.LastWake[$Name])) -lt $WakeCooldownSec) { return $false }
    return -not (Test-RoundTalk $Name $T)
}

# True when the reset line must go to the lead $Name at once, idle or not: it may hold long work or a retro run ($Now: the leads
# told of the weekly limit at $LimitHoldWorkAt or more), or a Manager of its registry may be paused until the reset.
function Test-LimitBackNow([string]$Name, $Now, $T) {
    return (@($Now) -ccontains $Name) -or [bool](Get-BusyTask ([string]$T.Row.Path) -Managers -Any)
}

# The limit lines the lead $Name has not had: @{ Key (<limit>|<reset epoch>); T (the threshold, or 'back'); Text; Until }.
# The last notice of each limit whose reset is still ahead, unless LimitTold has that threshold, and the waiting `back`
# lines; not one already in a message on its way (a 'limit' mark). -Past: also a notice whose reset has just passed.
function Get-LimitHeld([string]$Name, [switch]$Past) {
    $found = @()
    foreach ($key in @($wakeState.LimitBack.Keys)) {
        $b = $wakeState.LimitBack[$key]
        if (@($b.To) -ccontains $Name) { $found += @{ Key = $key; T = 'back'; Text = [string]$b.Text; Until = 0 } }
    }
    $now = Get-Now
    foreach ($key in @($wakeState.LimitLast.Keys)) {
        $reset = 0L
        if (-not [int64]::TryParse(($key -split '\|')[1], [ref]$reset) -or ($reset -le $now -and -not $Past)) { continue }  # past the reset: the `back` line is due
        $last = $wakeState.LimitLast[$key]
        $had = $wakeState.LimitTold["$key|$Name"]
        if ($null -ne $had -and [double]$had -ge [double]$last.T) { continue }
        $found += @{ Key = $key; T = [string]$last.T; Text = [string]$last.Text; Until = $reset }
    }
    foreach ($h in $found) {
        $onWay = $wakePending | Where-Object { $_.Marks | Where-Object { $_.Tool -ceq 'limit' -and $_.Id -ceq $Name -and $_.Key -ceq $h.Key -and $_.Kind -ceq $h.T } }
        if (-not $onWay) { $h }
    }
}

# Notes that the lead $Name got the held line $Held (Get-LimitHeld): its threshold, and LimitNotified so it gets the `back`
# line; a `back` line no longer waits for it.
function Set-LimitTold([string]$Name, $Held) {
    $key = [string]$Held.Key
    $limit = ($key -split '\|')[0]
    if ([string]$Held.T -ceq 'back') {
        $b = $wakeState.LimitBack[$key]
        if ($b) {
            $b.To = @(@($b.To) | Where-Object { $_ -cne $Name })
            if (-not $b.To.Count) { $wakeState.LimitBack.Remove($key) }
        }
        Write-Log ("LIMIT-BACK-LATE {0} lead={1}" -f $limit, $Name)
        return
    }
    $wakeState.LimitTold["$key|$Name"] = [double]$Held.T
    $known = @(@($wakeState.LimitNotified[$key]) | Where-Object { $_ })
    if ($known -cnotcontains $Name) { $wakeState.LimitNotified[$key] = @($known) + @($Name) }
    Write-Log ("LIMIT-NOTICE-LATE {0} {1} lead={2}" -f $limit, $Held.T, $Name)
}

# The limit lines for the leads that did not get them (see the header), every round and with no script call: each live lead
# (Get-NoticeLeads) gets what it has not had (Get-LimitHeld) once it works (Test-LimitOpen), a `back` line it may wait for
# (Test-LimitBackNow) at once. A lead restarted under the same name got its notice already and is not told again.
function Invoke-LimitCatchUp($Targets) {
    if (-not $wakeState.LimitLast.Count -and -not $wakeState.LimitBack.Count) { return }
    $changed = $false
    foreach ($name in @(Get-NoticeLeads $Targets)) {
        $held = @(Get-LimitHeld $name)
        if (-not $held.Count) { continue }
        $open = Test-LimitOpen $name $Targets[$name]
        foreach ($h in $held) {
            if (-not $open -and -not ($h.T -ceq 'back' -and (Test-LimitBackNow $name $wakeState.LimitBack[$h.Key].Now $Targets[$name]))) { continue }
            Add-WakeLine $name 'lead' $h.Text 'limitnote' "limitnote|$($h.Key)|$($h.T)|$name" $null
            Set-LimitTold $name $h
            $changed = $true
        }
    }
    if ($changed) { Save-WakeState }
}

# Adds the held limit lines to an event or mail message about to be sent to a lead for the first time: it wakes the lead anyway.
# A mail message not taken is dropped, so its lines count as told only after delivery (a 'limit' mark).
function Add-HeldLimitLines($Item, $Targets) {
    if ($Item.Tries -or $Item.Cause -cnotin 'event', 'mail' -or @(Get-NoticeLeads $Targets) -cnotcontains $Item.Target) { return }
    Read-LimitShown $Targets  # the owner may have written since the round began
    $held = @(Get-LimitHeld $Item.Target)
    if (-not $held.Count) { return }
    foreach ($h in $held) {
        $Item.Lines += (Get-CleanLine $h.Text)
        if ($Item.Cause -ceq 'mail') { $Item.Marks += @{ Tool = 'limit'; Project = ''; Kind = [string]$h.T; Id = [string]$Item.Target; Key = [string]$h.Key } }
        else {
            $Item.EventKeys += "limitnote|$($h.Key)|$($h.T)|$($Item.Target)"
            Set-LimitTold $Item.Target $h
        }
    }
    if ($Item.Kinds -cnotcontains 'limitnote') { $Item.Kinds += 'limitnote' }
    $script:wakeDirty = $true
    Save-WakePending  # before the state that says they are told: a watcher killed between the two loses no line
    Save-WakeState
    Write-LimitHeld $Targets
}

# The held lines the owner's message already showed to a lead (limit-shown.json, written by dev-kit's hook
# lead-mail-inject.py: {<session id>: [<id>]}) count as told, also when the reset passed since: the `back` line is then due.
# Under any id of the lead's job: after a /clear the session list and the hook may name different ones.
function Read-LimitShown($Targets) {
    $changed = $false
    foreach ($name in @(Get-NoticeLeads $Targets)) {
        $held = @(Get-LimitHeld $name -Past)
        if (-not $held.Count) { continue }
        $dir = Get-RegistryDir ([string]$Targets[$name].Row.Path)
        if (-not $dir) { continue }
        $f = Join-Path $dir 'limit-shown.json'
        if (-not (Test-Path -LiteralPath $f)) { continue }
        try { $shown = Get-Content -Raw -Encoding UTF8 -LiteralPath $f -ErrorAction Stop | ConvertFrom-Json } catch { continue }  # being written: next round
        $ids = @(Get-JobSessionIds ([string]$Targets[$name].SessionId) | ForEach-Object { $shown.$_ })
        foreach ($h in $held) {
            if ($ids -ccontains "$($h.Key)|$($h.T)") { Set-LimitTold $name $h; $changed = $true }
        }
    }
    if ($changed) { Save-WakeState }
}

# Writes the held lines of the live leads to <registry folder>\limit-held.json ({<each id of its job>: [{id, text, until}]}) for
# dev-kit's hook lead-mail-inject.py, only when they changed; a folder with nothing held gets `{}` only over an existing file.
function Write-LimitHeld($Targets) {
    $byDir = @{}
    foreach ($name in @(Get-NoticeLeads $Targets)) {
        $dir = Get-RegistryDir ([string]$Targets[$name].Row.Path)
        if (-not $dir -or -not (Test-Path -LiteralPath $dir)) { continue }
        if (-not $byDir.ContainsKey($dir)) { $byDir[$dir] = @{} }
        $rows = @(Get-LimitHeld $name | ForEach-Object { [ordered]@{ id = "$($_.Key)|$($_.T)"; text = $_.Text; until = $_.Until } })
        if ($rows.Count) { foreach ($sid in @(Get-JobSessionIds ([string]$Targets[$name].SessionId))) { $byDir[$dir][$sid] = $rows } }
    }
    foreach ($dir in $byDir.Keys) {
        $f = Join-Path $dir 'limit-held.json'
        $text = ConvertTo-Json -InputObject $byDir[$dir] -Depth 4 -Compress
        if ($limitHeldText[$dir] -ceq $text -or (-not $byDir[$dir].Count -and -not (Test-Path -LiteralPath $f))) { continue }
        Save-WakeJson $f $byDir[$dir]
        $limitHeldText[$dir] = $text
    }
}

# Runs the retro slot plugin's retro.py (-RulesKitDir) with $Words and waits up to $WaitSec s (Invoke-Bounded): @{ Code; Out; TimedOut }.
# Env DEV_KIT_STATE_DIR = the dev-kit state folder of this watcher; the output is read as UTF-8 (see Invoke-Python).
function Invoke-RulesKit([string[]]$Words, [int]$WaitSec) {
    $oldState = $env:DEV_KIT_STATE_DIR; $oldIo = $env:PYTHONIOENCODING; $oldEnc = $null
    $env:DEV_KIT_STATE_DIR = $DevKitStateDir
    $env:PYTHONIOENCODING = 'utf-8'
    try { $oldEnc = [Console]::OutputEncoding; [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
    try { return Invoke-Bounded 'python' (@((Join-Path $RulesKitDir 'scripts\retro.py')) + $Words) $WaitSec }
    finally {
        if ($oldEnc) { try { [Console]::OutputEncoding = $oldEnc } catch { } }
        $env:DEV_KIT_STATE_DIR = $oldState; $env:PYTHONIOENCODING = $oldIo
    }
}

# The retro due check (see the header): every $RetroDueSec s one `retro.py due --run-signals` call (at most
# $RetroDueWaitSec s) while a lead of the list is live. Each `due | <folder> | <root> | <reason> | <detail>` line whose
# root is the Path of a live lead (Get-NoticeLeads) becomes an event line `retro due: <reason> - <detail>` (kind retrodue)
# for that lead, once per project, reason and day (wake-state.json RetroDue; keys older than 3 days are dropped). For
# critical, report and question the message carries a mark: once the lead took it, `retro.py due --project <root>
# --mark <reason>` stamps it as announced. A project with no live lead is skipped (the lead reads its flag file at start).
# Without retro.py in -RulesKitDir the check is skipped silently (PC Service can run without a retro plugin).
function Invoke-RetroDue($Targets) {
    if ((Get-Age $script:lastRetroCall) -lt $RetroDueSec) { return }
    if (-not (Test-Path -LiteralPath (Join-Path $RulesKitDir 'scripts\retro.py'))) { return }  # no retro plugin next to this plugin: nothing to check
    $leads = @(Get-NoticeLeads $Targets)
    if (-not $leads.Count) { return }
    $script:lastRetroCall = Get-Now
    $r = Invoke-RulesKit @('due', '--run-signals') $RetroDueWaitSec
    if ($r.TimedOut -or $r.Code -ne 0) {
        Write-WarnOnce 'retrodue' ("retro due failed ({0}): {1}" -f $(if ($r.TimedOut) { "timed out after $RetroDueWaitSec s" } else { "exit $($r.Code)" }), ($r.Out -replace '\s+', ' '))
        return
    }
    $warnedOnce.Remove('retrodue')
    $savingNow = (Get-AutostartMode) -cin 'saving', 'super'
    $byRoot = @{}
    foreach ($s in $servers) {
        if ($leads -ccontains [string]$s.Session) { $k = Get-FolderKey $s.Path; if ($k) { $byRoot[$k] = [string]$s.Session } }
    }
    $day = Get-Date -Format 'yyyy-MM-dd'
    $changed = $false
    foreach ($line in ($r.Out -split "`r?`n")) {
        $p = @($line -split ' \| ' | ForEach-Object { $_.Trim() })
        if ($p[0] -cne 'due' -or $p.Count -lt 5 -or @('retro', 'critical', 'news', 'report', 'question') -cnotcontains $p[3]) { continue }
        if ($savingNow -and $p[3] -cne 'critical') { continue }  # looked at again after the mode
        $name = $byRoot[(Get-FolderKey $p[2])]
        if (-not $name) { continue }
        $reason = $p[3]
        $key = "retrodue|$($p[1])|$reason|$day"
        if ($wakeState.RetroDue.ContainsKey($key)) { continue }
        $mark = if ($reason -cin 'retro', 'news') { $null } else { @{ Project = $p[2]; Kind = $reason; Id = ''; Key = $key; Tool = $RetroTool } }
        Add-WakeLine $name 'lead' ("retro due: $reason - " + ($p[4..($p.Count - 1)] -join ' | ')) $(if ($reason -ceq 'critical') { 'retrocritical' } else { 'retrodue' }) $key $mark
        $wakeState.RetroDue[$key] = Get-Now
        $changed = $true
        Write-Log "RETRO-DUE $name $reason ($($p[1]))"
    }
    $cutoff = (Get-Now) - 3 * 86400
    foreach ($key in @($wakeState.RetroDue.Keys)) {
        if ([double]$wakeState.RetroDue[$key] -lt $cutoff) { $wakeState.RetroDue.Remove($key); $changed = $true }
    }
    if ($changed) { Save-WakeState }
}

# The live background entry named $Name (a mark before the name aside, Get-BareName) in the round's session list (with a pid), else $null.
function Find-LiveEntry([string]$Name) {
    return @($agents | Where-Object { $_.kind -eq 'background' -and (Get-BareName $_.name) -ceq $Name -and $_.pid }) | Select-Object -First 1
}

# The session id whose transcript holds the answers of the scheduled session $Name: the live one, else the newest listed.
function Get-ScheduleSessionId([string]$Name) {
    $live = Find-LiveEntry $Name
    if ($live) { return [string]$live.sessionId }
    $e = @($agents | Where-Object { $_.kind -eq 'background' -and (Get-BareName $_.name) -ceq $Name -and $_.sessionId }) |
        Sort-Object { [int64]$_.startedAt } -Descending | Select-Object -First 1
    return $(if ($e) { [string]$e.sessionId } else { '' })
}

# A slot record of wake-state.json Schedule: Woke (epoch of the wake, 0 = not sent), Checked (epoch of the code-word
# check, 0 = not done), Told (the `not running` line was made), Out (lead lines made and not queued yet), Created.
function Get-ScheduleRecord([string]$Key) {
    if (-not $wakeState.Schedule.ContainsKey($Key)) {
        $wakeState.Schedule[$Key] = @{ Woke = 0.0; Checked = 0.0; Told = $false; Busy = $false; Respawned = $false; Out = @(); Created = Get-Now }
    }
    return $wakeState.Schedule[$Key]
}

# The scheduled wakes (see the header, docs/features/scheduled-wakes.md). For every project folder of the list with a
# `## schedule` section in .claude/dev-kit.md, at most every $ScheduleSec s one `sessions.py --project <Path> schedule due
# --state <file>` call (the state: this map's records of the project). `wake` line: the named session is live and idle ->
# Send-Wake with the wake text, record Woke; live but busy -> kept, sent in a later round as soon as it is idle (the slot is
# never dropped; only the newest slot is ever due); listed with no pid -> `claude respawn` once per slot, woken once live;
# not live (or the respawn failed) -> once per slot the lead line `schedule: <session> не
# запущена (<slot>)`, the wake still goes when the session is up. `check` line: `schedule word` reads the session
# transcript (no model call); the word missing -> the lead line `schedule missed: <session> <date> - немає слова <word>`.
# `unwoken` line (never woken by the check delay): once the lead line `schedule missed: <session> <date> - не розбуджено`.
# Lead lines are kept in the record (Out) and queued with Add-WakeLine (kind schedule, key per line) only while the
# lead of that project is live (Get-NoticeLeads), every round, so a lead that is down gets them when it is back. Records
# older than 3 days are dropped. `move` line: kept in $scheduleMove for the idle move of that session (Get-ScheduleSessions).
# An `every N min | run <command>` line: `schedule due` runs the script itself and prints a `wake` line only when it printed
# something; `failed` line (it fails) -> once per row of failures the lead line `schedule: скрипт для <session> не спрацював (<slot>): <reason>`.
# -MoveOnly: no script runs, only the `move` lines are read; nothing is woken or told (a full stop: a kept scheduled session still comes back).
function Invoke-Schedule($Targets, [switch]$MoveOnly) {
    $leadsLive = @(Get-NoticeLeads $Targets)
    $done = @{}
    $changed = $false
    foreach ($s in $servers) {
        if (-not $s.Path -or -not (Test-Path -LiteralPath $s.Path)) { continue }
        $pk = Get-FolderKey $s.Path
        if (-not $pk -or $done.ContainsKey($pk)) { continue }
        $done[$pk] = $true
        $lead = @($servers | Where-Object { $_.Lead -and (Get-FolderKey $_.Path) -ceq $pk } | ForEach-Object { [string]$_.Session }) | Select-Object -First 1
        # Held lead lines first: no script call, every round.
        foreach ($key in @($wakeState.Schedule.Keys | Where-Object { $_.StartsWith("$pk|", [StringComparison]::Ordinal) })) {
            $rec = $wakeState.Schedule[$key]
            if ($MoveOnly -or -not $lead -or $leadsLive -cnotcontains $lead -or -not @($rec.Out).Count) { continue }
            foreach ($line in @($rec.Out)) { Add-WakeLine $lead 'lead' $line 'schedule' "schedule|$key|$line" $null }
            $rec.Out = @(); $changed = $true
        }
        if ((Get-Age ([double]$scheduleLast[$pk])) -lt $ScheduleSec) { continue }
        $profileFile = Join-Path $s.Path '.claude\dev-kit.md'
        if (-not (Test-Path -LiteralPath $profileFile) -or -not (Select-String -LiteralPath $profileFile -Pattern '^##\s+schedule\s*$' -CaseSensitive -Quiet)) { continue }
        $scheduleLast[$pk] = Get-Now
        $state = @{}
        foreach ($key in @($wakeState.Schedule.Keys | Where-Object { $_.StartsWith("$pk|", [StringComparison]::Ordinal) })) {
            $rec = $wakeState.Schedule[$key]
            $state[$key.Substring($pk.Length + 1)] = @{ woke = $(if ([double]$rec.Woke -gt 0) { [DateTimeOffset]::FromUnixTimeMilliseconds([int64]([double]$rec.Woke * 1000)).ToString('o') } else { '' })
                checked = ([double]$rec.Checked -gt 0)
                created = [DateTimeOffset]::FromUnixTimeMilliseconds([int64]([double]$rec.Created * 1000)).ToString('o') }
        }
        New-Item -ItemType Directory -Force (Join-Path $StateDir 'wake') | Out-Null
        $stateFile = Join-Path $StateDir 'wake\schedule-state.json'
        [IO.File]::WriteAllText($stateFile, (ConvertTo-Json -InputObject $state -Depth 4), (New-Object System.Text.UTF8Encoding $false))
        $r = Invoke-Sessions (@('--project', [string]$s.Path, 'schedule', 'due', '--state', $stateFile) + $(if ($MoveOnly) { @('--no-run') } else { @() }))
        if ($r.Code -ne 0) { Write-WarnOnce "schedule $pk" ("schedule due of {0} failed (exit {1}): {2}" -f $s.Path, $r.Code, ($r.Out -replace '\s+', ' ')); continue }
        $warnedOnce.Remove("schedule $pk")
        foreach ($line in ($r.Out -split "`r?`n")) {
            if ($line -match '^dev-kit-sessions: schedule: bad line') { Write-WarnOnce "schedule line $pk" ($line -replace '\s+', ' '); continue }
            $p = @($line -split ' \| ' | ForEach-Object { $_.Trim() })
            if ($MoveOnly -and $p[0] -cne 'move') { continue }
            if ($p[0] -ceq 'wake' -and $p.Count -ge 4) {
                $session = $p[1]; $slot = $p[2]; $text = $p[3..($p.Count - 1)] -join ' | '
                $key = "$pk|$session|$slot"
                $rec = Get-ScheduleRecord $key
                $e = Find-LiveEntry $session
                if (-not $e -and $session -ceq $lead) { continue }  # a lead has its own restart; the wake waits for it
                if (-not $e) {
                    # Closed by Claude (no pid: a respawn left it unlisted-alive, or the 8 h idle retire): respawned once per
                    # slot, the wake goes in a later round once it is live (SCHEDULE-RESPAWN, -FAILED on an error).
                    $c = @($agents | Where-Object { $_.kind -eq 'background' -and (Get-BareName $_.name) -ceq $session -and -not $_.pid -and ($_.id -or $_.sessionId) }) |
                        Sort-Object { [int64]$_.startedAt } -Descending | Select-Object -First 1
                    if ($c -and -not $rec.Respawned -and -not $Once -and -not (Test-Held)) {
                        # The slot stays due: tried again next round.
                        $cid = if ($c.id) { [string]$c.id } else { [string]$c.sessionId }
                        if (Test-RespawnWait $cid "$session $cid" $session) { continue }
                        $script:roundHealed = -not $script:memoryCounted; $taskWaits.Remove($cid)
                        # It counts as a try of Invoke-TaskHeal too, which goes on when this one does not bring it back.
                        $taskHeals[$cid] = @($taskHeals[$cid] | Where-Object { $_ }) + @(Get-Date); $taskClosed[$cid] = 0
                        $rec.Respawned = $true; $changed = $true
                        $rid = if ($c.id) { [string]$c.id } else { [string]$c.sessionId }
                        Write-Log "SCHEDULE-RESPAWN $session ($slot) $rid status=$($c.status)"
                        $res = Invoke-Bounded $ClaudeExe @('respawn', $rid) $HealWaitSec
                        if ($res.TimedOut -or $res.Code -ne 0) { Write-Log ("SCHEDULE-RESPAWN-FAILED {0} ({1}) {2}" -f $session, $slot, ($res.Out.Trim() -replace '\s+', ' ')) }
                        else { continue }
                    }
                    if (-not $rec.Told) {
                        $rec.Told = $true
                        $rec.Out = @($rec.Out) + @("schedule: $session не запущена ($slot)")
                        # Why no live entry: the newest entry of that name (kind, status, pid), or none at all.
                        $n = @($agents | Where-Object { (Get-BareName $_.name) -ceq $session }) | Sort-Object { [int64]$_.startedAt } -Descending | Select-Object -First 1
                        $why = if ($n) { "kind=$($n.kind) status=$($n.status) pid=$(if ($n.pid) { $n.pid } else { 'none' })" } else { 'no entry' }
                        Write-Log "SCHEDULE-NOT-RUNNING $session ($slot) $why"
                    }
                    $changed = $true
                    continue
                }
                if ($e.status -ne 'idle') {
                    if (-not $rec.Busy) { $rec.Busy = $true; $changed = $true; Write-Log "SCHEDULE-BUSY $session ($slot) status=$($e.status)$(Get-IdSuffix ([string]$e.sessionId))" }
                    Write-Decision $session 'schedule_wake' 'busy' ([string]$e.sessionId) -Gap $DecisionGapSec; continue
                }
                # A paused session is moved first; the slot stays due and is sent after the move.
                $t = $Targets[$session]
                if (-not $t) {  # not in the round's targets: its `move` line is not known yet in this run
                    $t = @{ Kind = 'task'; X = @{ Id = [string]$e.sessionId; Entry = $e; Dir = (Get-RegistryDir ([string]$s.Path)); Record = @{ worktree = [string]$s.Path } } }
                }
                $pause = Get-Pause $session $t
                if ($pause) { Invoke-PauseWake $session $pause 'schedule' ([string]$e.sessionId); continue }
                $res = Send-Wake ([string]$e.name) (Get-CleanLine "Scheduled wake ${slot}: $text" 1000) $WakeMode ([string]$e.sessionId)
                if (-not $res.Ok) { Write-Log "SCHEDULE-WAKE-FAILED $session ($slot) $($res.Reason)"; continue }
                $rec.Woke = Get-Now; $changed = $true
                Write-Log "SCHEDULE-WAKE $session ($slot)$(Get-IdSuffix ([string]$e.sessionId))"
                Save-WakeState
            } elseif ($p[0] -ceq 'check' -and $p.Count -ge 5) {
                $session = $p[1]; $slot = $p[2]; $word = $p[3]; $woke = $p[4]
                $rec = Get-ScheduleRecord "$pk|$session|$slot"
                $f = Find-Transcript (Get-ScheduleSessionId $session)
                $found = 1
                if ($f) {
                    $w = Invoke-Sessions @('schedule', 'word', '--file', $f.FullName, '--word', $word, '--after', $woke)
                    $found = $w.Code
                }
                if ($found -ne 0 -and $found -ne 1) { Write-WarnOnce "schedule word $pk" "schedule word of $session failed (exit $found)"; continue }
                $rec.Checked = Get-Now; $changed = $true
                if ($found -eq 1) {
                    $rec.Out = @($rec.Out) + @("schedule missed: $session $($slot.Substring(0, 10)) - немає слова $word")
                    Write-Log "SCHEDULE-MISSED $session ($slot)"
                } else { Write-Log "SCHEDULE-WORD-OK $session ($slot)" }
            } elseif ($p[0] -ceq 'unwoken' -and $p.Count -ge 3) {
                $session = $p[1]; $slot = $p[2]
                $rec = Get-ScheduleRecord "$pk|$session|$slot"
                if ([double]$rec.Checked -gt 0) { continue }
                $rec.Checked = Get-Now; $changed = $true
                $rec.Out = @($rec.Out) + @("schedule missed: $session $($slot.Substring(0, 10)) - не розбуджено")
                Write-Log "SCHEDULE-MISSED-UNWOKEN $session ($slot)"
            } elseif ($p[0] -ceq 'failed' -and $p.Count -ge 4) {
                $rec = Get-ScheduleRecord "$pk|$($p[1])|$($p[2])"
                if ($rec.Told) { continue }
                $rec.Told = $true; $changed = $true
                $rec.Out = @($rec.Out) + @("schedule: скрипт для $($p[1]) не спрацював ($($p[2])): $($p[3])")
                Write-Log "SCHEDULE-SCRIPT-FAILED $($p[1]) ($($p[2])) $($p[3])"
            } elseif ($p[0] -ceq 'move' -and $p.Count -ge 3) {
                $scheduleMove[$p[1]] = @{ Project = [string]$s.Path; Ok = ($p[2] -ceq 'yes'); At = Get-Now }
            }
        }
    }
    $cutoff = (Get-Now) - 3 * 86400
    foreach ($key in @($wakeState.Schedule.Keys)) {
        if ([double]$wakeState.Schedule[$key].Created -lt $cutoff) { $wakeState.Schedule.Remove($key); $changed = $true }
    }
    if ($changed) { Save-WakeState }
}

# A folder path as one comparable string: resolved, no trailing slash, lower case. '' when it is empty or unreadable.
function Get-FolderKey($Path) {
    if (-not [string]$Path) { return '' }
    try {
        $full = [IO.Path]::GetFullPath([string]$Path)
        $r = Resolve-Path -LiteralPath $full -ErrorAction SilentlyContinue
        if ($r) { $full = [string]$r.ProviderPath }
        return $full.TrimEnd('\', '/').ToLowerInvariant()
    } catch { return '' }
}

# The session of PC Service in the session list $List: @{ Agent; Name } or $null. The hub's Remote Control session has
# a system name like "<user>-e9" there, not "PC Service" (plugins/dev-kit/claude-facts.md, "The Remote Control server's own
# session has a system name"; status-page.py treats a home-folder session as PC Service the same way): a session named
# "PC Service" first, else an interactive session with cwd = the home folder; of several, the one whose parent process is
# the server (a claude process with ` remote-control ` and "PC Service" in its command line, the test of hub.md), else the
# first; with the spawn server, the session kept in service-session.json (Get-KeptServiceSession) wins over both.
# Name is what a message must name as its target.
function Find-ServiceAgent($List) {
    $live = @($List | Where-Object { $_.kind -eq 'interactive' -and $_.pid })
    $named = $live | Where-Object { (Get-BareName $_.name) -ceq 'PC Service' } | Select-Object -First 1
    if ($named) { return @{ Agent = $named; Name = [string]$named.name } }
    $home1 = Get-FolderKey $(if ($env:USERPROFILE) { $env:USERPROFILE } else { [Environment]::GetFolderPath('UserProfile') })
    if (-not $home1) { return $null }
    $cands = @($live | Where-Object { (Get-FolderKey $_.cwd) -ceq $home1 })
    if (-not $cands.Count) { return $null }
    $pick = $cands[0]; $oldest = $null
    if ($cands.Count -gt 1) {
        # The kept PC Service session (hooks/hub-rules.py) first: «+» sessions of the spawn server run in the home folder too.
        $kept = Get-KeptServiceSession
        if ($kept) {
            foreach ($c in $cands) {
                try { $own = Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$c.pid)" -ErrorAction Stop } catch { continue }
                if ([string]$own.CommandLine -match "--session-id\s+$([regex]::Escape($kept))\b") { return @{ Agent = $c; Name = [string]$c.name } }
            }
        }
        foreach ($c in $cands) {
            try {
                $own = Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$c.pid)" -ErrorAction Stop
                $par = Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$own.ParentProcessId)" -ErrorAction Stop
            } catch { continue }
            if ($par.Name -in @('claude.exe', 'node.exe') -and [string]$par.CommandLine -match '\sremote-control\s' -and [string]$par.CommandLine -match 'PC Service') {
                # All sessions of the spawn server share this parent: take the oldest.
                if (-not $oldest -or $own.CreationDate -lt $oldest) { $pick = $c; $oldest = $own.CreationDate }
            }
        }
    }
    return @{ Agent = $pick; Name = [string]$pick.name }
}

# Whether a session ($Key: a lead's name or a task session's registry id; $Idle: Get-IdleInfo) may be asked to move now:
# it never was, or its transcript got a write more than $MoveWorkAfterSec s after the last ask or move (wake-state.json
# MoveAsked: epoch of that ask, or of the end of a move), i.e. it did real work after the ask's own turn. So a session
# that was moved, or answered the ask (moved or refused) and stays idle, is not asked every 50 minutes.
function Test-MoveAskDue([string]$Key, $Idle) {
    $asked = [double]$wakeState.MoveAsked[$Key]
    return ($asked -le 0) -or ($Idle.Written -gt $asked + $MoveWorkAfterSec)
}

# Whether the context of $SessionId grew at least $MoveGrowTokens over its baseline (wake-state.json MoveBase, set by
# Invoke-SizeCheck at the first size seen idle after a start or move). No baseline or no size yet: not grown.
function Test-MoveGrown([string]$SessionId) {
    if (-not $SessionId -or -not $wakeState.MoveBase.ContainsKey($SessionId) -or -not $sessionTokens.ContainsKey($SessionId)) { return $false }
    return [double]$sessionTokens[$SessionId] -ge [double]$wakeState.MoveBase[$SessionId] + $MoveGrowTokens
}

# Why the size of $SessionId rules out the idle move ask: 'not_grown' (Test-MoveGrown) or 'under_floor' (fewer than
# $MoveMinTokens); '' when its size allows the ask.
function Get-MoveSizeWhy([string]$SessionId) {
    if (-not (Test-MoveGrown $SessionId)) { return 'not_grown' }
    if ([double]$sessionTokens[$SessionId] -lt $MoveMinTokens) { return 'under_floor' }
    return ''
}

# True when the go marker that started at $GoAt answers an ask of the watcher (a move ask whose `--pause` acted as `--go`,
# or $TalkFillLine; never asked for the go of a woken pause, which a message waits for): wake-state.json MoveAsked under one of $Keys holds an ask from at most $MoveGoAnswerSec s
# before the go (or a minute after it). Such a go keeps the idle wait; only a go the owner asked is forced. A fill ask
# (FillAsked, by session id: when it was sent) counts with no such limit: the session may be at work, its safe point far.
function Test-WatcherAskedGo([string[]]$Keys, [double]$GoAt) {
    foreach ($k in $Keys) {
        if (-not $k) { continue }
        $asked = [double]$wakeState.MoveAsked[$k]
        if ($asked -gt 0 -and $asked -le $GoAt + 60 -and $GoAt - $asked -le $MoveGoAnswerSec) { return $true }
        $asked = [double]$wakeState.FillAsked[$k]
        if ($asked -gt 0 -and $asked -le $GoAt + 60) { return $true }
    }
    return $false
}

# ---- Pause (see the header, "Pause") ----

# The fields of a handoff marker file that `handoff status` does not print ($Dir: the registry folder; $Id: '' for the
# lead's own): @{ File; Paused; Woken (epoch of the wake of a paused marker, 0: none); Began (woken by Start-MoveHold, not by a
# message to a paused session: such a go still answers the ask it answered) }, $null when absent or unreadable.
function Read-Marker([string]$Dir, [string]$Id) {
    if (-not $Dir) { return $null }
    $f = Join-Path $Dir $(if ($Id) { "handoff-$Id.json" } else { 'handoff.json' })
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    try {
        $o = Get-Content -Raw -Encoding UTF8 -LiteralPath $f -ErrorAction Stop | ConvertFrom-Json
        return @{ File = [string]$o.file; Paused = ($o.paused -eq $true -and $o.go -ne $true); Woken = [double]$o.woken; Began = ($null -ne $o.before) }
    } catch { return $null }
}

# Where the marker of the wake target $T may lie: @{ Dir; Id ('' for a lead's own); Project } each.
function Get-PauseSpots($T) {
    if ($T.Kind -eq 'lead' -and $T.Row.Path) {
        @{ Dir = (Get-RegistryDir ([string]$T.Row.Path)); Id = ''; Project = [string]$T.Row.Path }
    } elseif ($T.Kind -eq 'task' -and $T.X) {
        @($T.X.Id, [string]$T.X.Entry.sessionId) | Where-Object { $_ } | Select-Object -Unique |
            ForEach-Object { @{ Dir = $T.X.Dir; Id = [string]$_; Project = [string]$T.X.Record.worktree } }
    }
}

# Whether the wake target $T ($Name: its key in the round's targets) is paused: @{ State; File; Id (the marker's, '' for a
# lead); Project }, else $null. State: paused, or woken for $PauseHoldSec s after its wake (dev-kit's hook still keeps
# every message to it, so none is sent before the move). Read once per target and round ($roundPause).
function Get-Pause([string]$Name, $T) {
    if ($roundPause.ContainsKey($Name)) { return $roundPause[$Name] }
    $found = $null
    foreach ($p in @(Get-PauseSpots $T)) {
        $mk = Read-Marker $p.Dir $p.Id
        if (-not $mk) { continue }
        $state = if ($mk.Paused) { 'paused' } elseif ($mk.Woken -gt 0 -and (Get-Age $mk.Woken) -lt $PauseHoldSec) { 'woken' } else { '' }
        if ($state) { $found = @{ State = $state; File = $mk.File; Id = $p.Id; Project = $p.Project }; break }
    }
    $roundPause[$Name] = $found
    return $found
}

# Something waits for a session whose pause stands ($Pause: Get-Pause): `handoff go`, so the next round moves it at once
# and the message goes after the move. $Cause: the wake item's cause, `schedule` or `phone`. A failing call is tried again
# next round.
function Invoke-PauseWake([string]$Name, $Pause, [string]$Cause, [string]$SessionId) {
    if ($Pause.State -cne 'paused') { Write-Decision $Name 'send' 'woken_waits_move' $SessionId -Extra @{ file = $Pause.File } -Gap $DecisionGapSec; return }
    $words = @('--project', $Pause.Project, 'handoff', 'go')
    if ($Pause.Id) { $words += @('--session', $Pause.Id) }
    $r = Invoke-Sessions $words
    if ($r.Code -ne 0) { Write-WarnOnce "pause wake $Name" "cannot wake the paused ${Name}: $($r.Out -replace '\s+', ' ')"; return }
    $warnedOnce.Remove("pause wake $Name")
    $Pause.State = 'woken'
    Write-Log "MOVE-WOKEN $Name $($Pause.File) ($Cause)"
}

# The file of the handoff whose move out of a pause did not happen: the target's marker is still woken after $PauseHoldSec
# s (dev-kit's hook takes `woken` away when the load prompt comes, the move clears the marker). '' when there is none.
function Get-UnmovedFile($T) {
    foreach ($p in @(Get-PauseSpots $T)) {
        $mk = Read-Marker $p.Dir $p.Id
        if ($mk -and $mk.Woken -gt 0 -and (Get-Age $mk.Woken) -ge $PauseHoldSec -and $mk.File -cmatch $HandoffNamePattern) { return $mk.File }
    }
    return ''
}

# The message that ends a failed move out of a pause (see the header, "Pause"): dev-kit's hook clears the marker when it
# comes, so a marker that still stands after $UnmovedAgainSec s means it was lost, and one more is sent. Any other message
# on its way does the same, so none is added beside it.
function Invoke-Unmoved($Targets) {
    foreach ($name in @($Targets.Keys)) {
        $t = $Targets[$name]
        if (-not $t.Live -or -not $t.SessionId) { continue }
        $file = Get-UnmovedFile $t
        if (-not $file) { $unmovedTold.Remove($name); continue }
        if ($unmovedTold.ContainsKey($name) -and (Get-Age $unmovedTold[$name]) -lt $UnmovedAgainSec) { continue }
        if (Test-MoveHeld $name) { continue }
        if ($wakePending | Where-Object { $_.Target -ceq $name -and -not (Test-SendHeld $_) }) { continue }
        $unmovedTold[$name] = Get-Now
        $item = New-WakeItem $name $t.Kind 'unmoved'
        $item.Lines = @($UnmovedLine.Replace('{0}', $file)); $item.Kinds = @('unmoved')
        Add-PendingItem $item
        $script:wakeDirty = $true
        Write-Log "MOVE-UNMOVED $name $file$(Get-IdSuffix $t.SessionId)"
    }
}

# The wake item $Item, about to be sent to the target $T whose pause $Pause stands: never sent now. A move or fill ask is
# dropped. An unsent event message holding only asks ($PauseAskKinds) waits: the move settles them. Anything else wakes
# the session. Returns $true when the target's next message may be looked at in this round.
function Invoke-PausedItem($Item, $T, $Pause) {
    $sid = [string]$T.SessionId
    if ($Item.Cause -in 'move', 'fill', 'close') { Remove-WakeItem $Item 'receiver paused'; return $true }
    if ($Item.Cause -eq 'event' -and -not $Item.Tries -and -not @($Item.Kinds | Where-Object { $PauseAskKinds -cnotcontains $_ }).Count) {
        Write-Decision $Item.Target 'send' 'paused_ask_held' $sid -Extra @{ evt = $Item.Id } -Gap $DecisionGapSec
        return $true
    }
    Invoke-PauseWake $Item.Target $Pause $Item.Cause $sid
    return $false
}

# A paused marker seen by the round's move check: MOVE-PAUSED <name> <file> once per marker. $Id: as in Send-MoveWaits;
# $Decision: the check's name in the decision records.
function Write-MovePaused([string]$Id, [string]$Name, [string]$File, [string]$SessionId, [string]$Decision) {
    if ($movePausedTold[$Id] -cne "$Id|$File") {
        $movePausedTold[$Id] = "$Id|$File"
        Write-Log "MOVE-PAUSED $Name $File"
    }
    Write-Decision $Name $Decision 'paused' $SessionId -Extra @{ file = $File }
}

# $Template ($MoveLine, $TalkFillLine) filled: {P} is ` --project "<folder>"` when the folder is known (a top-level option of sessions.py, so it
# goes before the subcommand: after it the command fails with exit 2), {S} is ` --session <id>` for a registry session.
function Get-MoveLine([string]$Project, [string]$SessionId, [string]$Template = $MoveLine) {
    $p = ''; $s = ''
    if ($Project -and $Project -notmatch '"') { $p = " --project `"$Project`"" }
    if ($SessionId) { $s = " --session $SessionId" }
    return $Template.Replace('{P}', $p).Replace('{S}', $s)
}

# How long a session has been idle, for the move ask: @{ Minutes; Written } or $null (woken or
# written to less than $MoveQuietMin minutes ago, or no transcript). Minutes is the smaller of the
# minutes since the last wake sent to $Key (a lead's or task session's name; the wake-state.json key) and since its
# transcript's last write (Find-Transcript); Written is that write time as epoch seconds.
function Get-IdleInfo([string]$Key, [string]$SessionId) {
    $sinceWake = (Get-Age ([double]$wakeState.LastWake[$Key])) / 60
    if ($sinceWake -lt $MoveQuietMin) {
        Write-Decision $Key 'idle_info' 'woken_lately' $SessionId -Gap $DecisionGapSec
        return $null
    }
    $tr = Find-Transcript $SessionId
    if (-not $tr) { Write-Decision $Key 'idle_info' 'no_transcript' $SessionId -Gap $DecisionGapSec; return $null }
    # The cache counts from the last turn, not the file's write time: Claude Code may touch the file with no new
    # row (L: Prishch, 2026-12-05: the write time moved 28 min past the last turn and the ask came 78 min idle).
    $last = Get-LastRowTime $tr
    if (-not $last) { $last = $tr.LastWriteTimeUtc }
    $sinceWrite = ([datetime]::UtcNow - $last).TotalMinutes
    # Its cache expired during the owner's full stop: a move now would only cost a turn.
    $cold = if (Test-KeptInStop $Key) { $sinceWrite -ge $MoveColdMin }
        else { ([DateTimeOffset]$last).ToUnixTimeSeconds() + $MoveQuietMin * 60 -le [double]$wakeState.LastStopped }
    if ($cold) {
        Write-Decision $Key 'idle_info' 'cold_after_stop' $SessionId -Gap $DecisionGapSec
        return $null
    }
    Write-Decision $Key 'idle_info' ('wake={0:N0} turn={1:N0} write={2:N0}' -f $sinceWake, $sinceWrite,
        ([datetime]::UtcNow - $tr.LastWriteTimeUtc).TotalMinutes) $SessionId -Gap $DecisionGapSec
    return @{ Minutes = [Math]::Min($sinceWake, $sinceWrite); Written = ([DateTimeOffset]$last).ToUnixTimeSeconds() }
}

# The UTC time of the session's last own work: the last transcript row of a model call (type assistant or api-request) in
# the file's last 256 KB, since only such a call refreshes the cache. A message a hook held back (the full stop) also
# leaves rows, with no call: counted as work, it moved the ask of L: ClaudeDevKit to 88 min idle (2026-12-27). With no
# such row: the last row that carries a "timestamp", or $null.
function Get-LastRowTime([System.IO.FileInfo]$File) {
    try {
        $fs = [System.IO.File]::Open($File.FullName, 'Open', 'Read', 'ReadWrite')
        try {
            $n = [Math]::Min($fs.Length, 262144); [void]$fs.Seek(-$n, 'End')
            $buf = New-Object byte[] $n; [void]$fs.Read($buf, 0, $n)
        } finally { $fs.Dispose() }
        $text = [Text.Encoding]::UTF8.GetString($buf)
        $calls = @($text -split "`n" | Where-Object { $_ -match '"type"\s*:\s*"(assistant|api-request)"' -and $_ -match '"timestamp"\s*:' })
        if ($calls.Count) { $text = $calls[-1] }
        $ms = [regex]::Matches($text, '"timestamp"\s*:\s*"([^"]+)"')
        if ($ms.Count -eq 0) { return $null }
        return ([DateTimeOffset]::Parse($ms[$ms.Count - 1].Groups[1].Value, [Globalization.CultureInfo]::InvariantCulture)).UtcDateTime
    } catch { return $null }
}

# The live task sessions of the dev-kit registries (the set Invoke-TaskHeal walks, only the live ones): active records
# that are not leads and not owner sessions, with a background entry of this round's list that has a pid. Each:
# @{ Record; Dir (the registry's folder); Id (the registry id, trimmed); Entry (the list entry); Name (the entry's
# name, which a message must name) }.
function Get-RegistrySessions {
    $found = @()
    if ($null -eq $agents -or -not (Test-Path -LiteralPath $DevKitStateDir)) { return $found }
    foreach ($dir in Get-ChildItem -LiteralPath $DevKitStateDir -Directory -ErrorAction SilentlyContinue) {
        $f = Join-Path $dir.FullName 'sessions.json'
        if (-not (Test-Path -LiteralPath $f)) { continue }
        try { $records = @(Get-Content -Raw -Encoding UTF8 -LiteralPath $f | ConvertFrom-Json | ForEach-Object { $_ }) }
        catch { Write-WarnOnce "registry read $f" "cannot read $f : $_"; continue }
        foreach ($r in $records) {
            if ($r.status -cne 'active' -or -not $r.id -or $r.owner -eq $true -or (Test-LeadName ([string]$r.name))) { continue }
            $wid = ([string]$r.id).Trim()
            $entry = Get-RegistryEntries $wid ([string]$r.job) |
                Where-Object { $_.kind -eq 'background' -and $_.pid -and $_.sessionId } | Select-Object -First 1
            if (-not $entry) { continue }
            $found += @{ Record = $r; Dir = $dir.FullName; Id = $wid; Entry = $entry; Name = (Get-BareName $entry.name) }
        }
    }
    return $found
}

# The live sessions of `## schedule` slots (Invoke-Schedule's `move` lines, $scheduleMove) that are not registry sessions,
# shaped as Get-RegistrySessions items so the idle move ask and the move itself treat them as task sessions: Id is the
# live session id (no registry record: a move rekeys nothing), Dir the project's registry folder (the marker's home),
# Record.worktree the project. Scheduled = $true; MoveOk = its last `move` line said yes and is at most
# 5 x $ScheduleSec + 120 s old (not near or during a slot's work, scheduled_wakes.movable).
function Get-ScheduleSessions($Registry) {
    $found = @()
    if ($null -eq $agents) { return $found }
    $taken = @($Registry | ForEach-Object { [string]$_.Entry.sessionId })
    foreach ($name in @($scheduleMove.Keys)) {
        $m = $scheduleMove[$name]
        $entry = @($agents | Where-Object { $_.kind -eq 'background' -and (Get-BareName $_.name) -ceq $name -and $_.pid -and $_.sessionId }) | Select-Object -First 1
        if (-not $entry -or $taken -ccontains [string]$entry.sessionId) { continue }
        $dir = Get-RegistryDir $m.Project
        if (-not $dir) { continue }
        $found += @{ Record = [pscustomobject]@{ worktree = $m.Project; name = $name }; Dir = $dir; Id = [string]$entry.sessionId
            Entry = $entry; Name = $name; Scheduled = $true; MoveOk = ($m.Ok -and (Get-Age $m.At) -le 5 * $ScheduleSec + 120) }
    }
    return $found
}

# The sessions the idle move ask and the task move walk: the registry sessions and the scheduled ones.
function Get-MoveSessions {
    $registry = @(Get-RegistrySessions)
    return @($registry) + @(Get-ScheduleSessions $registry)
}

# The handoff marker of a task session ($X: an item of Get-RegistrySessions), under its registry id or the sessionId its
# list entry shows (`handoff-<id>.json` of the registry's folder, sessions.py `handoff --session`): @{ Id (the one it
# is kept under); Kind (saved | go | paused); File; Age; Project; GoAt; AskKeys }, or $null when there is none. The marker
# file is looked for first, so a session without one costs no python call. sessions.py runs for the project of the
# record's worktree.
function Get-TaskMarker($X) {
    foreach ($id in @($X.Id, [string]$X.Entry.sessionId | Where-Object { $_ } | Select-Object -Unique)) {
        if ($id -cnotmatch '^[0-9A-Za-z-]+$' -or -not (Test-Path -LiteralPath (Join-Path $X.Dir "handoff-$id.json"))) { continue }
        $project = [string]$X.Record.worktree
        if (-not $project -or -not (Test-Path -LiteralPath $project)) {
            Write-WarnOnce "marker $($X.Id)" "$($X.Name) has a handoff marker but its worktree $project is gone: cannot read it"
            continue
        }
        $r = Invoke-Sessions @('--project', $project, 'handoff', 'status', '--session', $id)
        if ($r.Code -eq 0 -and $r.Out -cmatch '^(saved|go|paused) (\S+) (\d+)$') {
            $mk = @{ Id = $id; Kind = $Matches[1]; File = $Matches[2]; Age = [int]$Matches[3]; Project = $project; GoAt = (Get-Now) - [int]$Matches[3] }
            $raw = Read-Marker $X.Dir $id
            # The ids an ask of the watcher is looked up under (Test-WatcherAskedGo): none for a woken go, which answers no ask.
            $mk.AskKeys = @(if (-not $raw -or $raw.Woken -le 0 -or $raw.Began) { [string]$X.Id; [string]$X.Entry.sessionId })
            return $mk
        }
    }
    return $null
}

# The live task sessions as targets of this round (key: the session's name; a name that more than one live session has
# is no target and gets no ask: a message names the session, MOVE-SKIPPED once), and the move ask for each one that is
# idle, silent for $MoveQuietMin minutes (Get-IdleInfo), has nothing pending, no handoff marker and was not asked in
# this idle period (wake-state.json MoveAsked, keyed by the registry id). The ask is a wake item (cause move) that the
# send loop of Invoke-WakePass delivers; one not taken after the usual tries is dropped, never pushed to the phone.
# The sessions of `## schedule` slots (Get-ScheduleSessions) go the same way, and only while their slot allows (MoveOk).
function Invoke-TaskMoveAsks($Targets) {
    foreach ($x in @(Get-MoveSessions)) {
        $same = @($agents | Where-Object { $_.pid -and $_.kind -eq 'background' -and (Get-BareName $_.name) -ceq $x.Name }).Count
        if ($same -gt 1) {
            if ($taskMoveSkipped[$x.Id] -cne $x.Name) {
                $taskMoveSkipped[$x.Id] = $x.Name
                Write-Log ("MOVE-SKIPPED {0} {1} ({2} live sessions have this name)" -f $x.Name, $x.Id, $same)
            }
            continue
        }
        $taskMoveSkipped.Remove($x.Id)
        $Targets[$x.Name] = @{ Kind = 'task'; Live = $true; SessionId = [string]$x.Entry.sessionId; Idle = ($x.Entry.status -eq 'idle')
            Row = $null; Agent = $x.Entry; Name = [string]$x.Entry.name; X = $x }
        $tsid = [string]$x.Entry.sessionId
        $tx = @{ registry_id = $x.Id }
        if ($x.Entry.status -ne 'idle') { Write-Decision $x.Name 'move_ask' 'not_idle' $tsid -Extra $tx -Gap $DecisionGapSec; continue }
        if ($wakePending | Where-Object { ($_.Target -ceq $x.Name -or $_.From -ceq $x.Name) -and -not (Test-SendHeld $_) }) { Write-Decision $x.Name 'move_ask' 'message_pending' $tsid -Extra $tx -Gap $DecisionGapSec; continue }
        if ($x.Scheduled -and -not $x.MoveOk) { Write-Decision $x.Name 'move_ask' 'schedule_slot' $tsid -Extra $tx -Gap $DecisionGapSec; continue }
        $idle = Get-IdleInfo $x.Name $tsid
        if (-not $idle) { continue }  # Get-IdleInfo recorded why
        if ($idle.Minutes -lt $MoveQuietMin) { Write-Decision $x.Name 'move_ask' 'idle_short' $tsid -Extra ($tx + @{ minutes = [int]$idle.Minutes }) -Gap $DecisionGapSec; continue }
        if (-not (Test-MoveAskDue $x.Id $idle)) { Write-Decision $x.Name 'move_ask' 'ask_not_due' $tsid -Extra $tx -Gap $DecisionGapSec; continue }
        $sizeWhy = Get-MoveSizeWhy $tsid
        if ($sizeWhy) {  # one move per growth, none of a small context
            Write-Decision $x.Name 'move_ask' $sizeWhy $tsid -Extra ($tx + @{ tokens = [int64]$sessionTokens[$tsid]; baseline = [int64]$wakeState.MoveBase[$tsid] }) -Gap $DecisionGapSec
            continue
        }
        if (Get-TaskMarker $x) { Write-Decision $x.Name 'move_ask' 'marker_exists' $tsid -Extra $tx -Gap $DecisionGapSec; continue }
        # Closed: no message comes, so a pause would only cost. One that waits for his yes is paused: a late yes on a cold cache costs more
        # (docs/findings/custom-compact-payback.md, "A talk that waits only for its end").
        if ((Get-TalkEnd $tsid) -ceq 'closed') { Write-Decision $x.Name 'move_ask' 'talk_closed' $tsid -Extra $tx -Gap $DecisionGapSec; continue }
        $item = New-WakeItem $x.Name 'task' 'move'
        $item.Lines = @(Get-MoveLine ([string]$x.Record.worktree) ([string]$x.Entry.sessionId)); $item.Kinds = @('move')
        Add-PendingItem $item
        $script:wakeDirty = $true
        $wakeState.MoveAsked[$x.Id] = Get-Now
        Save-WakeState
        Write-Decision $x.Name 'move_ask' 'asked' $tsid -Extra ($tx + @{ minutes = [int]$idle.Minutes })
        Write-Log ("MOVE-ASKED {0} {1} idle {2:N0} min" -f $x.Name, ([string]$x.Entry.id), $idle.Minutes)
    }
}

# The fill asks of the sessions the owner talks in and of the Managers (see the header, "FILL ask"). $Fills: this round's `fill` lines of
# `check` for them, each @{ Name; Id (registry id); Detail; Mark }. A session with no target of its own (not live, or its
# name shared) or with a handoff marker is passed over; `check` prints the line again next round, as nothing was marked.
function Invoke-SessionFillAsks($Targets, $Fills) {
    if (-not @($Fills).Count) { return }
    $live = @(Get-RegistrySessions)
    foreach ($f in $Fills) {
        $x = $live | Where-Object { $_.Id -ceq $f.Id -or [string]$_.Entry.sessionId -ceq $f.Id } | Select-Object -First 1
        $sid = if ($x) { [string]$x.Entry.sessionId } else { '' }
        if (-not $x -or -not $Targets.ContainsKey($x.Name) -or [string]$Targets[$x.Name].SessionId -cne $sid) { Write-Decision $f.Name 'fill_ask' 'no_target' $f.Id -Gap $DecisionGapSec; continue }
        if ($wakePending | Where-Object { $_.Target -ceq $x.Name -and $_.Cause -in 'fill', 'move' }) { Write-Decision $x.Name 'fill_ask' 'already_pending' $sid -Gap $DecisionGapSec; continue }
        if (Get-TaskMarker $x) { Write-Decision $x.Name 'fill_ask' 'marker_exists' $sid -Gap $DecisionGapSec; continue }
        $item = New-WakeItem $x.Name 'task' 'fill'
        $template = if ($f.Name -cmatch $ManagerNamePattern) { $ManagerFillLine } else { $TalkFillLine }
        $item.Lines = @((Get-MoveLine ([string]$x.Record.worktree) $sid $template).Replace('{0}', $f.Detail)); $item.Kinds = @('fill')
        $item.SessionId = $sid
        $item.Marks = @($f.Mark)
        Add-PendingItem $item
        $script:wakeDirty = $true
        Write-Log "FILL-ASKED $($x.Name) $($f.Id) $($f.Detail)"
    }
}

# How the chat of a session ends (`sessions.py ended`: compact_talk.py): 'asked' (only the owner's yes to the end of the talk is open),
# 'closed' (over, or a Manager's work handed in), else '' (a failed call too).
function Get-TalkEnd([string]$SessionId) {
    $r = Invoke-Sessions @('ended', '--id', $SessionId)
    if ($r.Code -eq 0 -and $r.Out.Trim() -cmatch '^(asked|closed)$') { return $Matches[1] }
    return ''
}

# Whether the fill ask $Item may still go (a repeated send too): the session is the same one, has saved no handoff since and its talk is not at its end. Else it
# is dropped; `check` prints the line again while it still holds.
function Test-FillAskStillDue($Item, $T) {
    $why = ''
    if ([string]$T.SessionId -cne [string]$Item.SessionId) { $why = 'receiver moved' }
    else {
        $x = Get-RegistrySessions | Where-Object { [string]$_.Entry.sessionId -ceq [string]$T.SessionId } | Select-Object -First 1
        if ($x -and (Get-TaskMarker $x)) { $why = 'handoff saved' }
        elseif (Get-TalkEnd ([string]$T.SessionId)) { $why = 'talk ended' }
    }
    if (-not $why) { return $true }
    Remove-WakeItem $Item $why
    return $false
}

# Mailbox delivery (see the header): one `mail due` call per project of $Projects; each JSON line is one mail message
# for the target (a lead or a registry session of $Targets) whose session id is its to_id.
# $mailDueNow ("<project>|<to_id>" -> ids) and $mailDueFailed (projects) let the send loop hold a queued message whose
# letters this round's `mail due` no longer lists (a talk began, a handoff marker was saved).
function Invoke-MailDue($Targets, $Projects, [string]$AgentsFile) {
    foreach ($path in $Projects) {
        $r = Invoke-Sessions @('--project', $path, 'mail', 'due') $AgentsFile
        if ($r.Code -ne 0) { $mailDueFailed[$path] = $true; Write-WarnOnce "mail $path" ("mail due of {0} failed (exit {1}): {2}" -f $path, $r.Code, ($r.Out -replace '\s+', ' ')); continue }
        $warnedOnce.Remove("mail $path")
        foreach ($line in ($r.Out -split "`r?`n")) {
            if ($line.Trim() -match '^next-due (\d+(\.\d+)?)$') {
                $at = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture)
                if (-not $script:mailNextDue -or $at -lt $script:mailNextDue) { $script:mailNextDue = $at }
                continue
            }
            if (-not $line.Trim().StartsWith('{')) { continue }
            try { $d = ConvertFrom-Json -InputObject $line } catch { continue }
            $ids = @(@($d.ids) | Where-Object { $_ } | ForEach-Object { [string]$_ })
            $toId = [string]$d.to_id
            if (-not $ids.Count -or -not $toId) { continue }
            $mailDueNow["$path|$toId"] = @($mailDueNow["$path|$toId"]) + $ids | Where-Object { $_ }
            $key =@($Targets.Keys | Where-Object { $Targets[$_].Kind -in 'lead', 'task' -and $Targets[$_].Live -and
                [string]$Targets[$_].SessionId -ceq $toId }) | Select-Object -First 1
            if (-not $key) { Write-Decision ([string]$d.to) 'mail_queue' 'no_target' $toId -Gap $DecisionGapSec; continue }
            $keys = @($ids | ForEach-Object { "mail|$_" })
            $old = @($wakePending | Where-Object { $_.Cause -eq 'mail' -and @($_.EventKeys | Where-Object { $keys -ccontains $_ }).Count })
            if (@($old | Where-Object { $_.Tries }).Count) {  # in flight: the letters added since come after it is taken
                Write-Decision $key 'mail_queue' 'in_flight' $toId -MemoKey "$key|mail_queue|$($ids -join ',')"
                continue
            }
            $queued = @($old | ForEach-Object { $_.EventKeys })
            if (-not @($keys | Where-Object { $queued -cnotcontains $_ }).Count) {
                Write-Decision $key 'mail_queue' 'already_pending' $toId -MemoKey "$key|mail_queue|$($ids -join ',')"
                continue
            }
            foreach ($o in $old) { Remove-WakeItem $o 'mail batch grew' }
            $t = $Targets[$key]
            $item = New-WakeItem $key $t.Kind 'mail'
            $item.Lines = @(([string]$d.text) -split "`r?`n"); $item.Kinds = @('mail'); $item.EventKeys = $keys
            $item.SessionId = $toId
            $item.Marks = @(@{ Project = $path; Kind = 'mail'; Id = ($ids -join ','); Key = ''; Tool = 'mail' })
            Add-PendingItem $item
            $script:wakeDirty = $true
        }
    }
}

# A ГОТОВО not merged 5 minutes after it was sent (see the header): one `mail late` call per project of $Projects (with
# --wake-failed when the last wake send to its lead failed); each JSON line {to, to_id, key, text} becomes one message
# (cause late) for the live registry session to_id, with a mark that runs `mail late-mark` after delivery. A key
# already queued is not queued again; an unsent message of an older key for the same session is replaced.
function Invoke-MailLate($Targets, $Projects, [string]$AgentsFile) {
    foreach ($path in $Projects) {
        $words = @('--project', $path, 'mail', 'late')
        $lead = @($servers | Where-Object { $_.Lead -and $_.Path -ceq $path } | ForEach-Object { $_.Session }) | Select-Object -First 1
        if ($lead -and $wakeFailedSince[$lead]) {
            $words += @('--wake-failed', ([double]$wakeFailedSince[$lead]).ToString([Globalization.CultureInfo]::InvariantCulture))
        }
        $r = Invoke-Sessions $words $AgentsFile
        if ($r.Code -ne 0) { Write-WarnOnce "late $path" ("mail late of {0} failed (exit {1}): {2}" -f $path, $r.Code, ($r.Out -replace '\s+', ' ')); continue }
        $warnedOnce.Remove("late $path")
        foreach ($line in ($r.Out -split "`r?`n")) {
            if (-not $line.Trim().StartsWith('{')) { continue }
            try { $d = ConvertFrom-Json -InputObject $line } catch { continue }
            $toId = [string]$d.to_id; $lk = [string]$d.key
            if (-not $toId -or -not $lk) { continue }
            $key = @($Targets.Keys | Where-Object { $Targets[$_].Kind -eq 'task' -and $Targets[$_].Live -and
                [string]$Targets[$_].SessionId -ceq $toId }) | Select-Object -First 1
            if (-not $key) { Write-Decision ([string]$d.to) 'late_queue' 'no_target' $toId -Gap $DecisionGapSec; continue }
            $ek = "late|$toId|$lk"
            $old = @($wakePending | Where-Object { $_.Cause -eq 'late' -and $_.SessionId -ceq $toId })
            if (@($old | Where-Object { $_.EventKeys -ccontains $ek }).Count) { continue }
            foreach ($o in @($old | Where-Object { -not $_.Tries })) { Remove-WakeItem $o 'reason changed' }
            $item = New-WakeItem $key 'task' 'late'
            $item.Lines = @(([string]$d.text) -split "`r?`n"); $item.Kinds = @('late'); $item.EventKeys = @($ek)
            $item.SessionId = $toId
            $item.Marks = @(@{ Project = $path; Kind = 'late'; Id = $toId; Key = $lk; Tool = 'late' })
            Add-PendingItem $item
            Write-Log "LATE $key $lk$(Get-IdSuffix $toId)"
            $script:wakeDirty = $true
        }
    }
}

# True when the owner talks with the lead or task session $T now (`mail talk`); a failing call counts as free.
function Test-OwnerTalk($T) {
    $words = @('mail', 'talk', '--id', [string]$T.SessionId)
    if ($T.Row.Path) { $words = @('--project', [string]$T.Row.Path) + $words }
    $r = Invoke-Sessions $words
    if ($r.Code -ne 0) { Write-WarnOnce "talk $($T.Name)" ("mail talk of {0} failed (exit {1}): {2}" -f $T.Name, $r.Code, ($r.Out -replace '\s+', ' ')); return $false }
    $warnedOnce.Remove("talk $($T.Name)")
    return $r.Out.Trim() -ceq 'talk'
}

# Test-OwnerTalk of a lead or talk session, asked once per round.
function Test-RoundTalk([string]$Name, $T) {
    if (-not $roundTalk.ContainsKey($Name)) { $roundTalk[$Name] = [bool](Test-OwnerTalk $T) }
    return $roundTalk[$Name]
}

# Whether the unsent mail message $Item may still go: all its letters still wait (`mail ids`, once per project per
# round in $Cache) and its receiver still has the session id the letters were addressed to. Else it is dropped.
function Test-MailStillDue($Item, $T, $Cache) {
    if ([string]$T.SessionId -cne [string]$Item.SessionId) {
        Write-Log "MAIL-MOVED $($Item.Target) $($Item.Id) (now $($T.SessionId))$(Get-IdSuffix $Item.SessionId)"
        Remove-WakeItem $Item 'receiver moved'
        return $false
    }
    $path = [string]@($Item.Marks)[0].Project
    if (-not $Cache.ContainsKey($path)) {
        $r = Invoke-Sessions @('--project', $path, 'mail', 'ids')
        $Cache[$path] = @{ Ok = ($r.Code -eq 0); Ids = @($r.Out -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }) }
    }
    $known = $Cache[$path]
    if (-not $known.Ok) { return $true }  # unknown: sent; `mail done` ignores a letter already read
    $gone = @($Item.EventKeys | ForEach-Object { ([string]$_).Substring(5) } | Where-Object { $known.Ids -cnotcontains $_ })
    if (-not $gone.Count) { return $true }
    Write-Log "MAIL-READ $($Item.Target) $($Item.Id) ($($gone -join ','))$(Get-IdSuffix $Item.SessionId)"
    Remove-WakeItem $Item 'letters read'
    return $false
}

# Whether the unsent move ask $Item may still go: its target's transcript got no new row since the ask was queued. A
# turn after the ask (the owner talked with the session, Zhratva 2026-12-15: an ask held 47 min went out mid-talk and
# moved it) refreshed the cache the ask was about, so the ask lapses: MOVE-LAPSED <target> <id>. MoveAsked keeps its
# time, so Test-MoveAskDue asks again only after that work and a new idle period.
function Test-MoveAskStillDue($Item, $T) {
    if ([double]$Item.Created -le [double]$wakeState.LastStopped -and -not (Test-KeptInStop $Item.Target)) {
        Write-Log "MOVE-LAPSED $($Item.Target) $($Item.Id) (the full stop came after the ask)$(Get-IdSuffix $T.SessionId)"
        Remove-WakeItem $Item 'full stop after the ask'
        return $false
    }
    $tr = Find-Transcript ([string]$T.SessionId)
    if (-not $tr) { return $true }
    $last = Get-LastRowTime $tr
    if (-not $last) { $last = $tr.LastWriteTimeUtc }
    if (([DateTimeOffset]$last).ToUnixTimeSeconds() -le [double]$Item.Created) { return $true }
    Write-Log "MOVE-LAPSED $($Item.Target) $($Item.Id) (the session worked after the ask)$(Get-IdSuffix $T.SessionId)"
    Remove-WakeItem $Item 'session worked after the ask'
    return $false
}

# The wake pass of a round (see the header).
function Invoke-WakePass {
    $script:wakeDirty = $false
    $roundTalk.Clear(); $roundPause.Clear()
    # Targets of this round: key -> @{ Kind; Live; SessionId; Idle; Row; Agent; Name }. The key of a lead is its session
    # name, the key of the hub is always 'PC Service' (wake state, logs, items); Name is the session name a message is sent to.
    $targets = @{}
    if ($null -ne $agents) {
        foreach ($s in $servers) {
            if (-not $s.Lead) { continue }
            $m = $agents | Where-Object { $_.kind -eq 'background' -and (Test-LeadEntryName ([string]$_.name) $s.Session) -and $_.pid } | Select-Object -First 1
            # Name: the session as it is called now, which a message must name (an old "P: X" until the lead is renamed).
            $targets[$s.Session] = @{ Kind = 'lead'; Live = [bool]$m; SessionId = [string]$m.sessionId
                Idle = [bool]($m -and $m.status -eq 'idle'); Row = $s; Agent = $m; Name = $(if ($m) { [string]$m.name } else { $s.Session }) }
        }
        $pm = Find-ServiceAgent $agents
        $targets['PC Service'] = @{ Kind = 'service'; Live = [bool]$pm; SessionId = [string]$pm.Agent.sessionId
            Idle = [bool]($pm -and $pm.Agent.status -eq 'idle'); Row = $null
            Agent = $pm.Agent; Name = $(if ($pm) { $pm.Name } else { 'PC Service' }) }
    }

    # Messages in flight that reached their target.
    foreach ($item in @($wakePending)) {
        if ($item.Tries -and $item.SessionId) { $null = Test-WakeTaken $item }
    }

    # PC Service events of this round: queued even when the session list is unknown.
    foreach ($e in $serviceEvents) { Add-WakeLine 'PC Service' 'service' $e (([string]$e -split ' ')[0]) '' $null }
    $serviceEvents.Clear()
    # `move failed:` and `move waits:` lines (Write-MoveFailed, Send-MoveWaits): queued even when the list is unknown.
    foreach ($e in $moveFailedEvents) { Add-WakeLine $e.Lead 'lead' $e.Text $e.Kind $e.Key $null }
    $moveFailedEvents.Clear()

    if ($null -ne $agents) {
        # Before the move asks: they need this round's sizes and baselines (Test-MoveGrown).
        try { Invoke-SizeCheck $targets } catch { Write-Log "WARN size check failed: $_" }
        $agentsFile = $null
        $mailProjects = @()
        $ownFills = @()  # the `fill` lines of talk sessions and Managers: told to the session itself (Invoke-SessionFillAsks)
        $mailDueNow.Clear(); $mailDueFailed.Clear(); $script:mailNextDue = 0.0
        foreach ($s in $servers) {
            if (-not $s.Lead -or -not $s.Path -or -not (Test-Path -LiteralPath $s.Path)) { continue }
            $name = $s.Session
            $t = $targets[$name]
            if (-not $t.Live) { Write-Decision $name 'lead_check' 'not_live' -Gap $DecisionGapSec; continue }
            if (-not (Test-WakeLead $name $t.Agent.pid)) {
                Write-Decision $name 'lead_check' 'devkit_below_minimum' $t.SessionId -Extra @{ minimum = $WakeMinDevKit; version = [string]$leadVer[$name].Version } -Gap $DecisionGapSec
                continue
            }
            Write-Decision $name 'lead_check' 'checked' $t.SessionId
            if (-not $agentsFile) {
                New-Item -ItemType Directory -Force (Join-Path $StateDir 'wake') | Out-Null
                $agentsFile = Join-Path $StateDir 'wake\agents.json'
                [IO.File]::WriteAllText($agentsFile, [string]$agentsText, (New-Object System.Text.UTF8Encoding $false))
            }
            if ($mailProjects -cnotcontains $s.Path) { $mailProjects += $s.Path }
            $r = Invoke-Sessions @('--project', $s.Path, 'check') $agentsFile
            if ($r.Code -ne 0) {
                $why = if ($r.Code -eq 3) { 'the session list is unreadable' } else { "exit $($r.Code): $($r.Out -replace '\s+', ' ')" }
                Write-WarnOnce "check $name" "session check of $name failed ($why)"
                continue
            }
            $warnedOnce.Remove("check $name")
            foreach ($line in ($r.Out -split "`r?`n")) {
                $p = @($line -split ' \| ' | ForEach-Object { $_.Trim() })
                if ($p.Count -lt 5 -or $p[0] -cnotin @('gone', 'finished', 'limited', 'stale', 'fill', 'restart', 'handoff', 'missed', 'held')) { continue }
                $kind = $p[0]; $key = $p[$p.Count - 1]; $detail = $p[3..($p.Count - 2)] -join ' | '
                if ($kind -eq 'limited' -and (Test-LimitResuming $p[2])) {  # the watcher wakes it (see the header)
                    Write-Decision $name 'limited_event' 'watcher_resumes' $p[2] -MemoKey "$name|limited_event|$key"
                    continue
                }
                if ($kind -eq 'gone' -and $taskWaits[$p[2]]) {  # it comes back once memory is free, or at its turn
                    Write-Decision $name 'gone_event' 'waits_for_memory' $p[2] -MemoKey "$name|gone_event|$key"
                    continue
                }
                if ($kind -eq 'fill' -and ($p[1] -cmatch $TalkNamePattern -or $p[1] -cmatch $ManagerNamePattern)) {
                    $ownFills += @{ Name = $p[1]; Id = $p[2]; Detail = $detail; Mark = @{ Project = $s.Path; Kind = $kind; Id = $p[2]; Key = $key } }
                    continue
                }
                $text = if ($kind -in 'restart', 'handoff') { "$kind requested: $detail" } else { "${kind}: $($p[1]) | $($p[2]) | $detail" }
                $mark = @{ Project = $s.Path; Kind = $kind; Id = $(if ($p[2] -ceq '-') { '' } else { $p[2] }); Key = $key }
                Add-WakeLine $name 'lead' $text $kind "$name|$kind|$($p[2])|$key" $mark
            }
            # Idle, nothing pending for it, silent and not woken for 50 minutes: the ask to move to a fresh context,
            # also while a task session of its registry works.
            if (-not $t.Idle) { Write-Decision $name 'move_ask' 'not_idle' $t.SessionId -Gap $DecisionGapSec; continue }
            if ($wakePending | Where-Object { ($_.Target -ceq $name -or $_.From -ceq $name) -and -not (Test-SendHeld $_) }) { Write-Decision $name 'move_ask' 'message_pending' $t.SessionId -Gap $DecisionGapSec; continue }
            $idle = Get-IdleInfo $name $t.SessionId
            if (-not $idle) { continue }  # Get-IdleInfo recorded why
            if ($idle.Minutes -lt $MoveQuietMin) { Write-Decision $name 'move_ask' 'idle_short' $t.SessionId -Extra @{ minutes = [int]$idle.Minutes } -Gap $DecisionGapSec; continue }
            if (-not (Test-MoveAskDue $name $idle)) { Write-Decision $name 'move_ask' 'ask_not_due' $t.SessionId -Gap $DecisionGapSec; continue }  # asked or moved lately and not at work since
            $sizeWhy = Get-MoveSizeWhy $t.SessionId
            if ($sizeWhy) {  # one move per growth, none of a small context
                Write-Decision $name 'move_ask' $sizeWhy $t.SessionId -Extra @{ tokens = [int64]$sessionTokens[$t.SessionId]; baseline = [int64]$wakeState.MoveBase[$t.SessionId] } -Gap $DecisionGapSec
                continue
            }
            # A lead that left a handoff is about to be replaced (or the move failed): it is not asked again.
            if ((Invoke-Sessions @('--project', $s.Path, 'handoff', 'status')).Out -cmatch '^(saved|go|paused) ') { Write-Decision $name 'move_ask' 'handoff_marker' $t.SessionId -Gap $DecisionGapSec; continue }
            $item = New-WakeItem $name 'lead' 'move'
            $item.Lines = @(Get-MoveLine $s.Path ''); $item.Kinds = @('move')
            $wakeState.MoveAsked[$name] = Get-Now
            Save-WakeState
            Write-Decision $name 'move_ask' 'asked' $t.SessionId -Extra @{ minutes = [int]$idle.Minutes }
            Write-Log ("MOVE-ASKED {0} {1} idle {2:N0} min" -f $name, ([string]$t.Agent.id), $idle.Minutes)
            Add-PendingItem $item
            $script:wakeDirty = $true
        }
        try { Invoke-TaskMoveAsks $targets } catch { Write-Log "WARN move asks failed: $_" }
        # After the move asks: they add the registry sessions to the targets.
        try { Invoke-SessionFillAsks $targets $ownFills } catch { Write-Log "WARN fill asks failed: $_" }
        try { Invoke-MailDue $targets $mailProjects $agentsFile } catch { Write-Log "WARN mail delivery failed: $_" }
        try { Invoke-MailLate $targets $mailProjects $agentsFile } catch { Write-Log "WARN mail late failed: $_" }
        if ($targets['PC Service'].Live -and -not $wakeState.ServiceNote) {
            $item = New-WakeItem 'PC Service' 'service' 'note'
            $item.Lines = @($NoteLine); $item.Kinds = @('note')
            Add-PendingItem $item
            $wakeState.ServiceNote = $true
            Save-WakeState
            $script:wakeDirty = $true
        }
        try { Read-LimitShown $targets } catch { Write-Log "WARN limit lines shown failed: $_" }
        try { Invoke-LimitNotices $targets } catch { Write-Log "WARN limit notices failed: $_" }
        try { Invoke-LimitCatchUp $targets } catch { Write-Log "WARN limit catch-up failed: $_" }
        try { Write-LimitHeld $targets } catch { Write-Log "WARN limit lines held failed: $_" }
        try { Invoke-RetroDue $targets } catch { Write-Log "WARN retro due failed: $_" }
        $savingMode = (Get-AutostartMode) -cin 'saving', 'super' -and -not (Test-Path -LiteralPath $hold)
        if (-not $onHold -or $savingMode) { try { Invoke-PushQueue -SavingOnly:$savingMode } catch { Write-Log "WARN push queue failed: $_" } }
        if (-not (Test-WorkHeld)) { try { Invoke-MemoryPush } catch { Write-WarnOnce 'memory push' "memory push failed: $_" } }
        if (-not (Test-WorkHeld)) { try { Invoke-HeldPush } catch { Write-WarnOnce 'held push' "held prompt push failed: $_" } }
        # Not on hold: the wake goes once the hold ends (the newest slot only).
        $stopNow = Get-AutostartStop
        if (-not $onHold) { try { Invoke-Schedule $targets } catch { Write-Log "WARN schedule failed: $_" } }
        elseif ($stopNow -and (@($stopNow.Keep).Count -or $stopNow.Mode -ceq 'saving')) { try { Invoke-Schedule $targets -MoveOnly } catch { Write-Log "WARN schedule failed: $_" } }
        if (-not (Test-Path -LiteralPath $hold)) { try { Invoke-SavingSweep $targets } catch { Write-Log "WARN closing sessions for the saving mode failed: $_" } }
        # Last: any message queued above does its work.
        if (-not (Test-Path -LiteralPath $hold)) { try { Invoke-Unmoved $targets } catch { Write-Log "WARN failed pause moves not told: $_" } }
    }

    # Sends: one sender at a time; per target only its oldest message, at most one per round. The pass stops after
    # $WakeSendBudgetSec s (the rest waits for the next round) and when a hold file appears (a stop began).
    if ($null -ne $agents -and -not (Test-Path -LiteralPath $hold) -and -not $starting) {
        $handled = @{}
        $mailIds = @{}  # project -> the letters still waiting (Test-MailStillDue, once per project per round)
        $passStart = Get-Now
        foreach ($item in @($wakePending)) {
            $holdNow = Test-Path -LiteralPath $hold
            if ((Get-Now) - $passStart -ge $WakeSendBudgetSec -or $holdNow) {
                Write-Decision 'watcher' 'send_pass' $(if ($holdNow) { 'hold' } else { 'budget' }) -Extra @{ pending = $wakePending.Count } -Gap $DecisionGapSec
                break
            }
            if (-not $wakePending.Contains($item)) { continue }
            if (Test-SendHeld $item) { Write-Decision $item.Target 'send' 'full_stop' '' -Extra @{ evt = $item.Id } -Gap $DecisionGapSec; continue }
            if ($item.Cause -cin 'queued', 'memory', 'held' -and -not (Test-QueuedPushDue $item)) { continue }
            if ($item.Kind -eq 'phone') { Send-PhoneItem $item $targets $handled; continue }
            if ($item.TakenAt) { Invoke-EventOutcome $item $targets $handled; continue }  # holds up no later message
            $isid = [string]$targets[$item.Target].SessionId
            $sx = @{ evt = $item.Id; tries = $item.Tries }
            if ($handled[$item.Target]) { Write-Decision $item.Target 'send' 'one_per_round' $isid -Extra $sx -Gap $DecisionGapSec; continue }
            $t = $targets[$item.Target]
            # The talk gate: an unsent lead message of only non-urgent event kinds waits while the owner talks with
            # the lead; the lead's next message may go meanwhile. A fill ask waits the same way for its talk session.
            if ((($item.Cause -eq 'event' -and $item.Kind -eq 'lead') -or $item.Cause -eq 'fill') -and -not $item.Tries -and $t -and $t.Live -and $t.SessionId -and
                    $item.Kinds.Count -and -not @($item.Kinds | Where-Object { $TalkHoldKinds -cnotcontains $_ }).Count) {
                if (Test-RoundTalk $item.Target $t) { Write-Decision $item.Target 'send' 'owner_talk' $isid -Extra $sx -Gap $DecisionGapSec; continue }
            }
            # A queued mail message goes only while this round's `mail due` still lists all its letters for that
            # receiver (dev-kit's talk rule and handoff skip); held, not dropped. `mail due` failed: none goes. One whose
            # letters are read or whose receiver has a new session id is dropped here too: left queued, it blocked the
            # idle move ask of its receiver ('message_pending') for good.
            if ($item.Cause -eq 'mail' -and -not $item.Tries) {
                $mp = [string]@($item.Marks)[0].Project
                $now = @($mailDueNow["$mp|$($item.SessionId)"])
                if ($mailDueFailed[$mp] -or @($item.EventKeys | Where-Object { $now -cnotcontains ([string]$_).Substring(5) }).Count) {
                    if (-not $mailDueFailed[$mp] -and $isid -and $t.Live -and -not (Test-MailStillDue $item $t $mailIds)) { continue }
                    Write-Decision $item.Target 'send' 'mail_not_due' $isid -Extra $sx -Gap $DecisionGapSec
                    continue
                }
            }
            $handled[$item.Target] = $true
            if ($item.Tries) {
                if ((Get-Age $item.Sent) -lt $WakeConfirmSec) { Write-Decision $item.Target 'send' 'confirm_wait' $isid -Extra $sx -Gap $DecisionGapSec; continue }
                if ($item.Tries -ge $WakeMaxTries) { Invoke-WakeFallback $item "not taken after $($item.Tries) sends" $targets $handled; continue }
            }
            if (-not $t -or -not $t.Live) {
                if (-not $item.DownSince) { $item.DownSince = Get-Now; $script:wakeDirty = $true }
                Write-Decision $item.Target 'send' 'target_not_live' $isid -Extra $sx -Gap $DecisionGapSec
                if ((Get-Age $item.DownSince) -ge $WakeDownSec) { Invoke-WakeFallback $item 'not live' $targets $handled }
                continue
            }
            if ($item.DownSince) { $item.DownSince = 0.0; $script:wakeDirty = $true }
            # A mail message that carries a ГОТОВО skips the cooldown (the Lead merges it at once, even just after a wake).
            $ready = $item.Cause -eq 'mail' -and @($item.Lines | Where-Object { ([string]$_).StartsWith("$ReadyKind from «", [StringComparison]::Ordinal) }).Count
            if (-not $ready -and (Get-Age ([double]$wakeState.LastWake[$item.Target])) -lt $WakeCooldownSec) { Write-Decision $item.Target 'send' 'cooldown' $isid -Extra $sx -Gap $DecisionGapSec; continue }
            # A lead that marked itself ready is about to be restarted with -Ready, which would cut the turn handling
            # this message: it waits until after the restart (the restart clears the mark).
            if ($item.Kind -eq 'lead' -and $t.Row.Path -and (Invoke-LeadRestartFile $t.Row.Path @('status')) -match '^ready ') { Write-Decision $item.Target 'send' 'lead_ready' $isid -Extra $sx -Gap $DecisionGapSec; continue }
            if ($item.Cause -eq 'mail' -and -not $item.Tries -and -not (Test-MailStillDue $item $t $mailIds)) { continue }
            if ($item.Cause -eq 'move' -and -not $item.Tries -and -not (Test-MoveAskStillDue $item $t)) { continue }
            if ($item.Cause -eq 'fill' -and -not (Test-FillAskStillDue $item $t)) { continue }
            if ($item.Cause -eq 'unmoved' -and -not (Get-UnmovedFile $t)) { Remove-WakeItem $item 'pause over'; continue }
            $pause = Get-Pause $item.Target $t
            if ($pause) {
                if (Invoke-PausedItem $item $t $pause) { $handled.Remove($item.Target) }
                continue
            }
            Write-Decision $item.Target 'send' 'sending' $isid -Extra $sx
            try { Add-HeldLimitLines $item $targets } catch { Write-Log "WARN held limit lines failed: $_" }
            Send-WakeItem $item $t
            # For Test-WatcherAskedGo; a Manager's order asks for no go, so its later go (the owner's compact) answers none.
            if ($item.Cause -eq 'fill' -and -not @($item.Lines | Where-Object { ([string]$_).StartsWith('FILL save:') }).Count) { $wakeState.FillAsked[[string]$t.SessionId] = Get-Now; Save-WakeState }
        }
    }
    if ($wakeDirty) { Save-WakePending }
}

# ---- Handoff (see the header) ----

# Why the lead ($s: its servers.psd1 row, $Entry: its entry in a session list) cannot be moved for a handoff of kind
# $Kind now, '' when it can: 'busy' (not idle; also for go), 'just woken' (saved: a message was sent to it less than
# $HandoffWakeQuietSec s ago, not handled yet), else (saved) what Get-LeadActivity finds, as for a silent release
# restart: 'idle, <task> working', 'owner active', 'open question', 'no transcript', 'unknown'.
# $Woken: the go is the wake of a paused marker, so it answers no ask of the watcher (Test-WatcherAskedGo).
function Get-HandoffWhy($s, $Entry, [string]$Kind, [double]$Age = 0, [bool]$Woken = $false) {
    if ($Entry -and $Kind -eq 'go' -and $Age -ge $ReadyWarnSec -and ($Woken -or -not (Test-WatcherAskedGo @([string]$s.Session, [string]$Entry.sessionId) ((Get-Now) - $Age)))) { return '' }  # an owner-asked move is not postponed by a running turn
    if (-not (Test-SessionAtRest $Entry)) { return 'busy' }
    if ($Kind -eq 'go') { return '' }
    if ((Get-Age ([double]$wakeState.LastWake[[string]$s.Session])) -lt $HandoffWakeQuietSec) { return 'just woken' }  # keyed by the lead's name in the list, not the entry's (an old "P: X")
    return (Get-LeadActivity $Entry (Get-BusyTask $s.Path) -AtRest)
}

# Drops the `<kind> requested` lines (kind handoff or restart) of a lead's pending messages, sent but not seen yet ones
# too (the lead was moved: its fresh context must not get the request of the old one, so none is sent again), and
# their marks; a message left with no line is dropped.
function Remove-RequestLines([string]$Name, [string]$Kind, [string]$Prefix = "$Kind requested: ") {
    foreach ($item in @($wakePending)) {
        if ($item.Target -cne $Name -or $item.Kinds -cnotcontains $Kind) { continue }
        $item.Lines = @($item.Lines | Where-Object { -not ([string]$_).StartsWith($Prefix, [StringComparison]::Ordinal) })
        $item.Marks = @($item.Marks | Where-Object { $_.Kind -cne $Kind })
        $item.EventKeys = @($item.EventKeys | Where-Object { -not ([string]$_).StartsWith("$Name|$Kind|", [StringComparison]::Ordinal) })
        $item.Kinds = @($item.Kinds | Where-Object { $_ -cne $Kind })
        if (-not $item.Lines.Count) { $wakePending.Remove($item); Write-PendingRecord 'drop' $item "$Kind request lines dropped" }
        $script:wakeDirty = $true
    }
    if ($wakeDirty) { Save-WakePending }
}

# Waits up to $HandoffStopWaitSec s until no background entry with this name has a pid and no claude.exe process of
# the session is left (a start in the gap would find the session still "running", see resume-lib.ps1
# Get-SessionProcessIds; every id of the session, Get-JobSessionIds). $true when gone. The round's $agents and
# $agentsText are left as they were. A task session (Invoke-TaskMove) passes -ShortId (only the entry of that job counts:
# another session may share the name) and -KnownIds (ids it carried before a /clear, which a process may still hold).
function Wait-HandoffStopped([string]$Name, [string]$SessionId, [string]$ShortId = '', [string[]]$KnownIds = @()) {
    $ids = @(@(Get-JobSessionIds $SessionId) + @($KnownIds) | Where-Object { $_ } | Select-Object -Unique)
    $until = (Get-Date).AddSeconds($HandoffStopWaitSec)
    while ($true) {
        $keep = $script:agentsText
        $list = Get-Agents -All
        $script:agentsText = $keep
        $listed = $null -eq $list -or @($list | Where-Object { $_.kind -eq 'background' -and (Test-LeadEntryName ([string]$_.name) $Name) -and $_.pid -and
            (-not $ShortId -or [string]$_.id -ceq $ShortId) }).Count
        if (-not $listed -and -not (Get-SessionProcessIds $ids).Count) { return $true }
        if ((Get-Date) -gt $until) { return $false }
        Start-Sleep -Milliseconds 500
    }
}

# The one recovery of a cut handoff move (HANDOFF-TIMEOUT or HANDOFF-FAILED; the run may have ended after its /clear
# resume, leaving the lead live with an empty context): every live background entry of the lead is stopped
# (Wait-HandoffStopped), then start-servers.ps1 -Only <name> -Handoff <file> starts a fresh lead with the handoff prompt,
# bounded by $HandoffMoveWaitSec. Returns the start's output (one line), or why it was not run.
function Invoke-HandoffRecover([string]$Name, [string]$SessionId, [string]$File) {
    $keep = $script:agentsText
    $list = Get-Agents -All
    $script:agentsText = $keep
    foreach ($e in @($list | Where-Object { $_.kind -eq 'background' -and (Test-LeadEntryName ([string]$_.name) $Name) -and $_.pid })) {
        $null = claude stop $e.id 2>&1
    }
    if (-not (Wait-HandoffStopped $Name $SessionId)) { return 'not run, still running after the stop' }
    $res = Invoke-Bounded 'powershell.exe' @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
        (Join-Path $PSScriptRoot 'start-servers.ps1'), '-Only', $Name, '-Handoff', $File, '-ConfigFile', $ConfigFile,
        '-StateDir', $StateDir, '-HandoffClearWaitSec', $HandoffClearWaitSec, '-HandoffStopWaitSec', $HandoffStopWaitSec) $HandoffMoveWaitSec
    $out = ($res.Out.Trim() -replace '\s+', ' ')
    if ($res.TimedOut) { return "no end in $HandoffMoveWaitSec s, stopped: $out" }
    return $out
}

# One live lead ($s: its servers.psd1 row, $m: its entry in the round's session list) that may have left a handoff
# (`sessions.py handoff`): when it can be moved (Get-HandoffWhy) it is stopped and start-servers.ps1 -Handoff
# -HandoffSessionId moves it to a fresh context of the same session, or starts a fresh lead when that fails; a lead
# that is not quiet is asked once instead (`handoff request`). One try per marker (name and file) in this run.
function Invoke-HandoffCheck($s, $m) {
    $name = $s.Session
    if ($Once -or -not $s.Path -or -not (Test-Path -LiteralPath $s.Path)) { return }
    $hsid = [string]$m.sessionId
    # Not looked at (a marker may be waiting; the status is not read while the gate is shut).
    if ($starting -or (Test-MoveHeld $name)) { Write-Decision $name 'handoff' $(if ($starting) { 'not_looked_starting' } else { 'not_looked_hold' }) $hsid; return }
    if ($noBansUntil[$name] -and (Get-Date) -lt $noBansUntil[$name]) { Write-Decision $name 'handoff' 'not_looked_no_bans' $hsid; return }
    $r = Invoke-Sessions @('--project', $s.Path, 'handoff', 'status')
    if ($r.Code -eq 0 -and $r.Out -ceq 'none') {
        $handoffTried.Remove($name); $handoffWaited.Remove($name); $handoffAsked.Remove($name); $movePausedTold.Remove($name); $warnedOnce.Remove("handoff $name")
        $decisionMemo.Remove("$name|handoff")
        return
    }
    $parsed = ($r.Code -eq 0) -and ($r.Out -cmatch '^(saved|go|paused) (\S+) (\d+)$')
    if (-not $parsed) {
        Write-WarnOnce "handoff $name" "cannot read the handoff status of $name (exit $($r.Code)): $($r.Out -replace '\s+', ' ')"
        return
    }
    $warnedOnce.Remove("handoff $name")
    $kind = $Matches[1]; $file = $Matches[2]; $age = [int]$Matches[3]
    if ($file -cnotmatch $HandoffNamePattern) { Write-Decision $name 'handoff' 'bad_file_name' $hsid -Extra @{ file = $file }; return }  # goes on a command line: only a bare .md name
    if ($kind -ceq 'paused') { Write-MovePaused $name $name $file $hsid 'handoff'; return }
    if (Test-MoveHeld $name $kind) { Write-Decision $name 'handoff' 'hold' $hsid -Extra @{ file = $file }; return }
    $key = "$name|$file"
    if ($handoffTried[$name] -ceq $key) { Write-Decision $name 'handoff' 'already_tried' $hsid -Extra @{ file = $file }; return }
    $sid = [string]$m.sessionId
    $raw = Read-Marker (Get-RegistryDir ([string]$s.Path)) ''
    $woken = [bool]($raw -and $raw.Woken -gt 0 -and -not $raw.Began)
    $why = Get-HandoffWhy $s $m $kind $age $woken
    if ($why) {
        # Not quiet for another reason than a running turn or a message just sent: the lead is asked once, as for a
        # critical release (the `handoff` event of the wakes reaches it); it warns the owner and runs `handoff go`.
        if ($kind -eq 'saved' -and ($why -notin @('busy', 'just woken')) -and $handoffAsked[$name] -cne $key -and
                (Test-WakeLead $name $m.pid)) {
            $asked = Invoke-Sessions @('--project', $s.Path, 'handoff', 'request')
            if ($asked.Code -eq 0) {
                $handoffAsked[$name] = $key
                if ($asked.Out -clike 'handoff asked:*') { Write-Log "HANDOFF-ASKED $name $file ($why)$(Get-IdSuffix $sid)" }
            } else { Write-WarnOnce "handoff request $name" "cannot ask $name for its handoff: $($asked.Out -replace '\s+', ' ')" }
        }
        if ($handoffWaited[$name] -cne $key) { $handoffWaited[$name] = $key; Write-Log "HANDOFF-WAIT $name $file ($why)$(Get-IdSuffix $sid)" }
        if ($kind -eq 'go' -and $age -ge $MoveWaitTellSec) { Send-MoveWaits $name $name $name $file $why $age $sid }
        Write-Decision $name 'handoff' ('wait_' + ($why -replace '[^A-Za-z]+', '_').Trim('_').ToLowerInvariant()) $sid -Extra @{ file = $file; marker = $kind }
        return
    }
    # As restart-leads.ps1: a lead that could not be started again is not stopped.
    try { $gate = Get-LeadPermissionMode $s.Path } catch { Write-Log "WARN cannot check the hard bans for the handoff of ${name}: $_"; return }
    if (-not $gate.Start) { Register-NoBans $name "NO-BANS $name ($($gate.Reason))"; return }
    # A go lead wrote its 30-second warning right before `handoff go`: the rest of the 30 s is waited out here.
    if ($kind -eq 'go' -and $age -lt $ReadyWarnSec) { Start-Sleep -Seconds ($ReadyWarnSec - $age) }
    # Right before the stop: look again (a message may have woken the lead since the round's list was read).
    $keep = $script:agentsText
    $fresh = Get-Agents -All
    $script:agentsText = $keep
    $cur = $fresh | Where-Object { $_.kind -eq 'background' -and (Test-LeadEntryName ([string]$_.name) $name) -and $_.pid } | Select-Object -First 1
    # The same job by its short id (stable; the sessionId the list shows changes with each /clear move).
    if (-not $cur -or [string]$cur.id -cne [string]$m.id -or (Get-HandoffWhy $s $cur $kind ([Math]::Max($age, $ReadyWarnSec)) $woken)) {
        Write-Decision $name 'handoff' 'changed_since_list' $sid -Extra @{ file = $file; still_live = [bool]$cur }
        return
    }
    $askedByHim = $kind -eq 'go' -and ($woken -or -not (Test-WatcherAskedGo @($name, [string]$cur.sessionId) ((Get-Now) - $age)))
    $why = Start-MoveHold $s.Path @() $sid $name -Force:$askedByHim
    if (-not $why -and -not $askedByHim) {
        $cur = Get-AgentsQuiet | Where-Object { $_.kind -eq 'background' -and [string]$_.id -ceq [string]$m.id -and $_.pid } | Select-Object -First 1
        if (-not (Test-MoveHoldGood $s.Path @() $sid $(if ($cur) { Get-HandoffWhy $s $cur $kind ([Math]::Max($age, $ReadyWarnSec)) $woken } else { 'gone' }))) { $why = 'new message' }
    }
    if ($why) {
        Write-Decision $name 'handoff' ('wait_' + ($why -replace ' ', '_')) $sid -Extra @{ file = $file } -Gap $DecisionGapSec
        return
    }
    $handoffTried[$name] = $key
    if ($kind -eq 'go' -and -not (Test-SessionAtRest $cur)) { Write-Log "MOVE-FORCED $name $file (busy, go $([int]$age) s old)$(Get-IdSuffix $sid)" }
    Write-Decision $name 'handoff' 'moving' $sid -Extra @{ file = $file; marker = $kind }
    $null = claude stop $cur.id 2>&1
    $stopped = Wait-HandoffStopped $name $sid
    if ($stopped) {
        $words = @('-Only', $name, '-Handoff', $file, '-ConfigFile', $ConfigFile, '-StateDir', $StateDir,
            '-HandoffClearWaitSec', $HandoffClearWaitSec, '-HandoffStopWaitSec', $HandoffStopWaitSec)
        if ($sid) { $words += @('-HandoffSessionId', $sid) } else { Write-Log "HANDOFF-FALLBACK $name no session id" }
        $res = Invoke-Bounded 'powershell.exe' (@('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
            (Join-Path $PSScriptRoot 'start-servers.ps1')) + $words) $HandoffMoveWaitSec
        $said = ($res.Out.Trim() -replace '\s+', ' ')
        $moved = $said -cmatch ('Resumed lead: ' + [regex]::Escape($name))
        $recovered = ''
        $cut = -not ($moved -or $said -cmatch ('Started lead: ' + [regex]::Escape($name))) -and
            ($res.TimedOut -or $said -cnotmatch ('NO-BANS ' + [regex]::Escape($name) + ' '))
        if ($cut) {
            # A cut move may leave the lead live after its /clear with an empty context: one fresh start with the handoff.
            $recovered = Invoke-HandoffRecover $name $sid $file
            if ($recovered -cmatch ('Started lead: ' + [regex]::Escape($name))) { $recovered = $null }
        }
        if ($moved -or $null -eq $recovered -or $said -cmatch ('Started lead: ' + [regex]::Escape($name))) {
            $cleared = Invoke-Sessions @('--project', $s.Path, 'handoff', 'clear')
            if ($cleared.Out -cne 'handoff cleared') { Write-Log "WARN handoff clear for $name failed: $($cleared.Out -replace '\s+', ' ')" }
            $wakeState.LastWake[$name] = Get-Now
            $wakeState.MoveAsked[$name] = $wakeState.LastWake[$name]  # a moved lead is not asked to move again until it works (Test-MoveAskDue)
            # The old id's size push mark is of no use any more: the list shows the new transcript's id from now on.
            if ($moved) { $wakeState.SizePushed.Remove($sid) }
            Save-WakeState
            Remove-RequestLines $name 'handoff'
            Remove-RequestLines $name 'restart'  # a moved lead is on the installed versions: a clean restart request is moot
            Remove-RequestLines $name 'fillself' 'FILL self: '  # the old context's FILL ask
            Remove-RequestLines $name 'movewaits' "move waits: $name | "  # its own move is done
            $handoffWaited.Remove($name)  # the tried mark stays: a marker left by a failed clear is not moved again
            $handoffAsked.Remove($name)
            $noBansTold.Remove($name)
            if ($null -eq $recovered) { Write-Log "HANDOFF-RECOVERED $name $sid $file" }
            elseif ($moved) { Write-Log "HANDOFF-CLEAR $name $sid $file" } else { Write-Log "HANDOFF $name $sid $file" }
        } elseif ($res.TimedOut) {
            # The marker and the tried mark stay, as for a failed move; a lead left down comes back by HEAL (with the handoff).
            Write-MoveProblem $recovered ("HANDOFF-TIMEOUT {0} (no end in {1} s, stopped): {2}; recovery: {3}" -f $name, $HandoffMoveWaitSec, $said, $recovered)
        } elseif (-not $cut) {
            Register-NoBans $name $said
        } else {
            Write-MoveProblem $recovered "HANDOFF-FAILED ${name}: $said; recovery: $recovered"
        }
    } else {
        Write-Log "HANDOFF-FAILED ${name}: still running after the stop"
    }
    # The list of the round is out of date now: the old lead is gone and a new one may run.
    $script:agents = Get-Agents -All
    Write-AgentRecords $script:agents
}

# ---- Move of an idle task session (see the header) ----

# The parsed session list as `claude agents --json --all` shows it now ($null when unreadable); the round's $agents and
# $agentsText are left as they were.
function Get-AgentsQuiet {
    $keep = $script:agentsText
    $list = Get-Agents -All
    $script:agentsText = $keep
    return $list
}

# Why a task session ($Entry: its list entry) cannot be moved for a marker of kind $Kind now, '' when it can: 'busy' (the
# session is not at rest, Test-SessionAtRest: a turn or a helper is running; also for go) or, for saved, 'just woken'
# (a message was sent to it less than $HandoffWakeQuietSec s ago, not handled yet). Nobody is talking to a task session
# at this hour, so there is no open-question check and no 30-second warning, as for a lead; what the owner wrote last is looked at right before the stop (Start-MoveHold).
function Get-TaskMoveWhy($Entry, [string]$Kind, [string]$Name, [double]$GoAt = 0, [string[]]$AskKeys = @()) {
    # A go marker (the owner asked for the compact) 30 s old (ReadyWarnSec) is moved whatever the session does: each owner
    # message wakes it, so waiting for idle could postpone the move for ever. Invoke-TaskMove stops it first.
    if ($Entry -and $Kind -eq 'go' -and $GoAt -gt 0 -and (Get-Age $GoAt) -ge $ReadyWarnSec -and -not (Test-WatcherAskedGo $AskKeys $GoAt)) { return '' }
    if (-not (Test-SessionAtRest $Entry)) { return 'busy' }
    if ($Kind -ne 'go' -and (Get-Age ([double]$wakeState.LastWake[$Name])) -lt $HandoffWakeQuietSec) { return 'just woken' }
    return ''
}

# What was said in the old chat after the go ($GoAt: its epoch time), as the text the new session's first prompt carries
# (`handoff carry`, dev-kit's compact_talk.py): the owner's messages word for word, the answered ones with their replies.
# $Marker: the words that name the marker (`--session <id>`, none for a lead's). -Cut: the stop broke a running turn. ''
# when there is nothing. Read before the /clear, which points the job at a new transcript.
function Get-GoCarryOver([string]$Project, [string[]]$Marker, [string]$SessionId, [double]$GoAt, [switch]$Cut) {
    $since = $GoAt.ToString([Globalization.CultureInfo]::InvariantCulture)
    $words = @('--project', $Project, 'handoff', 'carry') + $Marker + @('--id', $SessionId, '--since', $since)
    if ($Cut) { $words += '--cut' }
    $r = Invoke-Sessions $words
    if ($r.Code -eq 0) { return $r.Out }
    Write-Log "WARN cannot read the transcript of $SessionId for the carry-over: $($r.Out -replace '\s+', ' ')"
    return ''
}

# The last look before the stop of a move (`handoff stopping`): '' when it may go on, and from then on a message to the session
# is held for the new chat; else why it waits: 'unanswered' (the owner's last message has no answer yet) or 'reading' (he
# reads the reply). -Force (a compact he asked for himself, 30 s old): no wait. -ByWatcher (the go
# answers an ask of the watcher): a talk at its end drops it ('ended'); the owner's own compact is never dropped. A failing call holds up no move.
function Start-MoveHold([string]$Project, [string[]]$Marker, [string]$SessionId, [string]$Name, [switch]$Force, [switch]$ByWatcher) {
    $words = @('--project', $Project, 'handoff', 'stopping') + $Marker + @('--id', $SessionId, '--name', $Name)
    if ($Force) { $words += '--force' }
    if ($ByWatcher) { $words += '--by-watcher' }
    $r = Invoke-Sessions $words
    if ($r.Code -ne 0) { Write-Log "WARN the hold before the move of $Name failed: $($r.Out -replace '\s+', ' ')"; return '' }
    if ($r.Out -cmatch '^wait \d+ (\w+)$') { return $Matches[1] }
    return ''
}

# After Start-MoveHold, with the session looked at once more ($Why: '' when still at rest): whether the move may go on. A
# message that came just before the hold is answered in the old chat: the hold is taken off and the move waits.
function Test-MoveHoldGood([string]$Project, [string[]]$Marker, [string]$SessionId, [string]$Why) {
    if (-not $Why) {
        $r = Invoke-Sessions (@('--project', $Project, 'handoff', 'ready') + $Marker + @('--id', $SessionId))
        if ($r.Code -ne 0 -or $r.Out -cnotmatch '^wait ') { return $true }
    }
    $null = Invoke-Sessions (@('--project', $Project, 'handoff', 'unstop') + $Marker)
    return $false
}

# One `claude --bg --resume` of a task session, bounded by $TaskResumeWaitSec: '' when it woke the session, else why not
# (a timeout, an exit code, or a copy it started instead, which is stopped and removed: plugins/dev-kit/claude-facts.md,
# "A just-stopped session keeps its processes for about 1 s").
function Invoke-TaskResume([string]$Name, [string[]]$ResumeArgs, [string]$Exe = $ClaudeExe) {
    try { $res = Invoke-Bounded $Exe $ResumeArgs $TaskResumeWaitSec } catch { return "claude did not start: $_" }
    $copy = Get-ResumeCopyId $res.Out
    if ($copy) {
        $null = claude stop $copy 2>&1
        $until = (Get-Date).AddSeconds(20)
        do { Start-Sleep -Seconds 1; $rm = (claude rm $copy 2>&1 | Out-String) } while ($rm -notmatch 'removed' -and (Get-Date) -lt $until)
        Write-Log "COPY-REMOVED $Name $copy (task move)"
        return "claude started a copy $copy"
    }
    if ($res.TimedOut) { return "no end in $TaskResumeWaitSec s" }
    if ($res.Code) {
        $first = @($res.Out -split "`r?`n" | Where-Object { $_.Trim() -and $_ -notlike 'note:*' }) | Select-Object -First 1
        return "exit $($res.Code) ($first)"
    }
    return ''
}

# The program and the carry-over text for the load resume of a forced move. `claude.cmd` (the npm wrapper) passes %* on
# and cuts an argument at its first line break, so the real claude.exe of the package (next to the wrapper) is run when
# it exists and the text goes in as it is; with no such file (or another wrapper) the text is made one line (line breaks
# become " // ", double quotes single, "%" "pct") and goes through the wrapper.
function Get-LoadResumeTarget([string]$Extra) {
    if (-not $Extra -or $ClaudeExe -notmatch '\.(cmd|bat)$') { return @{ Exe = $ClaudeExe; Extra = $Extra } }
    $native = Join-Path (Split-Path -Parent $ClaudeExe) 'node_modules\@anthropic-ai\claude-code\bin\claude.exe'
    if (Test-Path -LiteralPath $native) { return @{ Exe = $native; Extra = $Extra } }
    return @{ Exe = $ClaudeExe; Extra = (($Extra -replace '\s*\r?\n\s*', ' // ') -replace '"', "'" -replace '%', 'pct') }
}

# Stops the task session of the job with this short id and waits until it is gone. $true when stopped.
function Stop-TaskSession([string]$Name, [string]$JobId, [string]$Short, [string[]]$KnownIds) {
    $null = claude stop $Short 2>&1
    return (Wait-HandoffStopped $Name $JobId $Short $KnownIds)
}

# The /clear of a stopped task session's move, as start-servers.ps1 Invoke-HandoffClear does it for a lead: a resume with
# `/clear` as its prompt, a wait until that turn ended (Test-ClearEnded) and the app link is back (Wait-LinkBack), then the stop. $JobId: the job's first sessionId
# (Get-JobResumeId), the one id that stays across moves. '' when done, else why not.
function Invoke-TaskClear([string]$Name, [string]$JobId, [string[]]$KnownIds, [string]$Short) {
    $job = Get-JobState $JobId
    if (-not $job) { return 'no job state for the session' }
    $scanBefore = [string]$job.linkScanPath
    $why = Invoke-TaskResume $Name (Get-LeadClearArgs $JobId)
    if ($why) { return "the /clear resume failed: $why" }
    $until = (Get-Date).AddSeconds($HandoffClearWaitSec)
    while (-not (Test-ClearEnded $Name $JobId $scanBefore (Get-AgentsQuiet))) {
        if ((Get-Date) -gt $until) { return "the /clear turn did not end in $HandoffClearWaitSec s" }
        Start-Sleep -Seconds 1
    }
    if (-not (Wait-LinkBack $JobId ([string]$job.bridgeSessionId))) { Write-Log "WARN ${Name}: the app link did not come back after the /clear" }
    if (-not (Stop-TaskSession $Name $JobId $Short $KnownIds)) { return 'after the /clear: still running after the stop' }
    return ''
}

# A failed move of a task session ($X: an item of Get-RegistrySessions): Write-Critical MOVE-FAILED <name>: <why> (PC Service
# gets it) and, once per marker, the event line `move failed: <session name> | <handoff file>` for the Lead of the
# session's project (the servers.psd1 lead whose registry folder is the session's), which then starts a fresh session
# from that handoff. The line waits in $moveFailedEvents until the wake pass queues it like the other lead event lines.
function Write-MoveFailed($X, [string]$File, [string]$Why) {
    Write-Critical "MOVE-FAILED $($X.Name): $Why"
    $key = "$($X.Id)|$File"
    if ($moveFailedTold[$X.Id] -ceq $key) { return }
    $moveFailedTold[$X.Id] = $key
    $lead = Get-LeadOfDir $X.Dir
    if (-not $lead) { return }
    [void]$moveFailedEvents.Add(@{ Lead = $lead; Kind = 'movefailed'; Text = "move failed: $($X.Name) | $File"; Key = "$lead|movefailed|$($X.Id)|$File" })
}

# The name of the servers.psd1 lead whose registry folder is $Dir, '' when there is none.
function Get-LeadOfDir([string]$Dir) {
    $dirKey = Get-FolderKey $Dir
    $lead = @($servers | Where-Object { $_.Lead -and $_.Path -and (Get-FolderKey (Get-RegistryDir ([string]$_.Path))) -ceq $dirKey }) | Select-Object -First 1
    if ($lead) { return [string]$lead.Session }
    return ''
}

# A go that has waited $MoveWaitTellSec s: once per marker (in this run), MOVE-WAITS in the log and the event line
# `move waits: <session name> | <handoff file> | <N> min, <why>` for $Lead (the session's Lead; for a lead's own move,
# that lead), queued like `move failed:`. $Id: the session's key in $moveWaitTold.
function Send-MoveWaits([string]$Lead, [string]$Id, [string]$Name, [string]$File, [string]$Why, [int]$Age, [string]$SessionId) {
    $key = "$Id|$File"
    if ($moveWaitTold[$Id] -ceq $key) { return }
    $moveWaitTold[$Id] = $key
    $min = [Math]::Floor($Age / 60)
    Write-Log "MOVE-WAITS $Name $File ($Why, $min min)$(Get-IdSuffix $SessionId)"
    if ($Lead) { [void]$moveFailedEvents.Add(@{ Lead = $Lead; Kind = 'movewaits'; Text = "move waits: $Name | $File | $min min, $Why"; Key = "$Lead|movewaits|$key" }) }
}

# Moves one live task session ($X: an item of Get-RegistrySessions, $Mk: its marker, Get-TaskMarker) to a fresh context
# of the same job, as a plain `--bg` job: stop, `/clear` resume, stop, resume with `/continue-work-in-another-context
# load <file>` (no other flag on a resume). The /clear step failing: MOVE-FALLBACK, the job is resumed with the load
# prompt only (its old context stays, nothing is lost). The stop or the load resume failing, or the job not coming back:
# Write-Critical MOVE-FAILED (PC Service gets it), the marker stays, no new try for it in this run. Moved: the registry record
# takes the session id the list shows now (sessions.py rekey), the markers are cleared, MOVE.
function Invoke-TaskMove($X, $Mk) {
    $name = $X.Name; $file = $Mk.File; $oldSid = [string]$X.Entry.sessionId
    # Right before the stop: look again (a message may have woken the session since the round's list was read).
    $fresh = Get-AgentsQuiet
    $cur = $fresh | Where-Object { $_.kind -eq 'background' -and [string]$_.id -ceq [string]$X.Entry.id -and $_.pid } | Select-Object -First 1
    if (-not $cur -or (Get-TaskMoveWhy $cur $Mk.Kind $name $Mk.GoAt $Mk.AskKeys)) {
        Write-Decision $name 'task_move' 'changed_since_list' $oldSid -Extra @{ file = $file; registry_id = $X.Id; still_live = [bool]$cur }
        return
    }
    $forced = ($Mk.Kind -eq 'go' -and -not (Test-SessionAtRest $cur))
    # The owner's own compact, 30 s old, waits for nothing; any other waits until he has read the answer to his last message.
    $byWatcher = $Mk.Kind -eq 'go' -and (Test-WatcherAskedGo $Mk.AskKeys $Mk.GoAt)
    $askedByHim = $Mk.Kind -eq 'go' -and (Get-Age $Mk.GoAt) -ge $ReadyWarnSec -and -not $byWatcher
    $marker = @('--session', $Mk.Id)
    $why = Start-MoveHold $Mk.Project $marker $oldSid $name -Force:$askedByHim -ByWatcher:$byWatcher
    if (-not $why -and -not $askedByHim) {
        $cur = Get-AgentsQuiet | Where-Object { $_.kind -eq 'background' -and [string]$_.id -ceq [string]$X.Entry.id -and $_.pid } | Select-Object -First 1
        if (-not (Test-MoveHoldGood $Mk.Project $marker $oldSid $(if ($cur) { Get-TaskMoveWhy $cur $Mk.Kind $name $Mk.GoAt $Mk.AskKeys } else { 'gone' }))) { $why = 'new message' }
    }
    if ($why) {
        Write-Decision $name 'task_move' ('wait_' + ($why -replace ' ', '_')) $oldSid -Extra @{ file = $file; registry_id = $X.Id } -Gap $DecisionGapSec
        return
    }
    $taskMoveTried[$X.Id] = "$($X.Id)|$file"
    if ($forced) { Write-Log "MOVE-FORCED $name $file (busy, go $([int](Get-Age $Mk.GoAt)) s old)$(Get-IdSuffix $oldSid)" }
    Write-Decision $name 'task_move' 'moving' $oldSid -Extra @{ file = $file; registry_id = $X.Id; marker = $Mk.Kind }
    $short = [string]$cur.id
    $jobId = Get-JobResumeId $oldSid
    $known = @(@($oldSid) + @(Get-JobSessionIds $oldSid))
    $note = Get-ShellNote $oldSid
    if (-not (Stop-TaskSession $name $oldSid $short $known)) {
        Write-MoveFailed $X $file 'still running after the stop'
    } else {
        # Read before the /clear: it points the job at a new transcript file.
        $carry = if ($Mk.Kind -eq 'go') { Get-GoCarryOver $Mk.Project $marker $oldSid $Mk.GoAt -Cut:$forced } else { '' }
        $why = Invoke-TaskClear $name $jobId $known $short
        $stopped = $true
        if ($why) {
            Write-Log "MOVE-FALLBACK $name $why"
            $stopped = Stop-TaskSession $name $jobId $short $known  # the /clear step may have left it running
        }
        if (-not $stopped) {
            Write-MoveFailed $X $file 'still running after the stop that follows the failed /clear'
        } else {
            $target = Get-LoadResumeTarget (@($note, $carry | Where-Object { $_ }) -join "`n")
            $why = Invoke-TaskResume $name (Get-TaskLoadArgs $jobId $file $target.Extra) $target.Exe
            $back = $null
            if (-not $why) {
                $until = (Get-Date).AddSeconds($TaskComeBackWaitSec)
                while ($true) {
                    $back = @(Get-AgentsQuiet | Where-Object { $_ -and $_.kind -eq 'background' -and [string]$_.id -ceq $short -and $_.pid }) | Select-Object -First 1
                    if ($back -or (Get-Date) -gt $until) { break }
                    Start-Sleep -Milliseconds 500
                }
            }
            if ($why) { Write-MoveFailed $X $file "the load resume failed: $why" }
            elseif (-not $back) { Write-MoveFailed $X $file 'the session did not come back after the load resume' }
            else {
                $newSid = [string]$back.sessionId
                if ($newSid -and $newSid -cne $X.Id -and -not $X.Scheduled) {  # a scheduled session has no registry record
                    $rk = Invoke-Sessions @('--project', $Mk.Project, 'rekey', '--old', $X.Id, '--new', $newSid)
                    if ($rk.Code -ne 0) { Write-Log "WARN rekey of $name failed: $($rk.Out -replace '\s+', ' ')" }
                }
                foreach ($id in @($Mk.Id, $X.Id, $newSid | Where-Object { $_ } | Select-Object -Unique)) {
                    $cleared = Invoke-Sessions @('--project', $Mk.Project, 'handoff', 'clear', '--session', $id)
                    if ($cleared.Out -cne 'handoff cleared') { Write-Log "WARN handoff clear for $name ($id) failed: $($cleared.Out -replace '\s+', ' ')" }
                }
                $wakeState.LastWake[$name] = Get-Now
                $wakeState.SizePushed.Remove($oldSid); $wakeState.SizePushed.Remove($X.Id)
                $wakeState.MoveAsked[$X.Id] = Get-Now  # counted from the end of the move (Test-MoveAskDue), under both ids
                if ($newSid) { $wakeState.MoveAsked[$newSid] = $wakeState.MoveAsked[$X.Id] }
                Save-WakeState
                foreach ($item in @($wakePending | Where-Object { $_.Target -ceq $name -and $_.Cause -in 'move', 'fill', 'close' })) { Remove-WakeItem $item 'task moved' }  # the old context's asks
                $taskMoveWaited.Remove($X.Id)
                Write-Log "MOVE $name $oldSid $file"
            }
        }
    }
    # The list of the round is out of date now.
    $script:agents = Get-Agents -All
    Write-AgentRecords $script:agents
}

# The per-round check of the task sessions that left a handoff marker (`sessions.py handoff save --session`): a live one
# at rest (Test-SessionAtRest; go: at once; saved: not just woken, Get-TaskMoveWhy) is moved (Invoke-TaskMove); one that is not
# yet gets one HANDOFF-WAIT <name> <file> (<why>) per marker. Not with -Once, not on hold or during a full start. One
# try per marker (registry id and file) in this run.
function Invoke-TaskMoveCheck {
    if ($null -eq $agents -or $Once) { return }
    if ($starting -or (Test-Path -LiteralPath $hold)) {
        Write-Decision 'watcher' 'task_move' $(if ($starting) { 'not_looked_starting' } else { 'not_looked_hold' })
        return
    }
    foreach ($x in @(Get-MoveSessions)) {
        $mk = Get-TaskMarker $x
        if (-not $mk) { $taskMoveTried.Remove($x.Id); $taskMoveWaited.Remove($x.Id); $movePausedTold.Remove($x.Id); $decisionMemo.Remove("$($x.Name)|task_move"); continue }
        $xsid = [string]$x.Entry.sessionId
        if ($mk.File -cnotmatch $HandoffNamePattern) { Write-Decision $x.Name 'task_move' 'bad_file_name' $xsid -Extra @{ file = $mk.File; registry_id = $x.Id }; continue }  # goes on a command line: only a bare .md name
        if ($mk.Kind -ceq 'paused') { Write-MovePaused $x.Id $x.Name $mk.File $xsid 'task_move'; continue }
        if (Test-MoveHeld $x.Name $mk.Kind) { Write-Decision $x.Name 'task_move' 'hold' $xsid -Extra @{ file = $mk.File; registry_id = $x.Id }; continue }
        $key = "$($x.Id)|$($mk.File)"
        if ($taskMoveTried[$x.Id] -ceq $key) { Write-Decision $x.Name 'task_move' 'already_tried' $xsid -Extra @{ file = $mk.File; registry_id = $x.Id }; continue }
        $why = Get-TaskMoveWhy $x.Entry $mk.Kind $x.Name $mk.GoAt $mk.AskKeys
        if ($why) {
            if ($taskMoveWaited[$x.Id] -cne $key) { $taskMoveWaited[$x.Id] = $key; Write-Log "HANDOFF-WAIT $($x.Name) $($mk.File) ($why)$(Get-IdSuffix $xsid)" }
            if ($mk.Kind -eq 'go' -and $mk.Age -ge $MoveWaitTellSec) { Send-MoveWaits (Get-LeadOfDir $x.Dir) $x.Id $x.Name $mk.File $why $mk.Age $xsid }
            Write-Decision $x.Name 'task_move' ('wait_' + ($why -replace '[^A-Za-z]+', '_').Trim('_').ToLowerInvariant()) $xsid -Extra @{ file = $mk.File; registry_id = $x.Id; marker = $mk.Kind }
            continue
        }
        Invoke-TaskMove $x $mk
    }
}

# True when a go marker (the owner asked for a compact: `"go": true` in a handoff*.json of a registry folder) was written
# in the last 10 minutes; an older one is a leftover (its session is gone or tried) and does not speed the watcher up.
function Test-GoMarkerPending {
    if (-not $DevKitStateDir -or -not (Test-Path -LiteralPath $DevKitStateDir)) { return $false }
    $recent = (Get-Date).AddMinutes(-10)
    foreach ($dir in Get-ChildItem -LiteralPath $DevKitStateDir -Directory -ErrorAction SilentlyContinue) {
        foreach ($f in Get-ChildItem -LiteralPath $dir.FullName -Filter 'handoff*.json' -File -ErrorAction SilentlyContinue) {
            if ($f.LastWriteTime -lt $recent) { continue }
            try { if ((Get-Content -Raw -LiteralPath $f.FullName) -match '"go"\s*:\s*true') { return $true } } catch { }
        }
    }
    return $false
}

# The newest write time (UTC ticks) of a waiting letter file (`<state folder>\mail\<receiver id>\*.json`, not done/)
# of any project, 0 when none. A file listing, no python call.
function Get-MailNewest {
    $newest = [int64]0
    if (-not $DevKitStateDir -or -not (Test-Path -LiteralPath $DevKitStateDir)) { return $newest }
    foreach ($dir in Get-ChildItem -LiteralPath $DevKitStateDir -Directory -ErrorAction SilentlyContinue) {
        $mail = Join-Path $dir.FullName 'mail'
        if (-not (Test-Path -LiteralPath $mail)) { continue }
        foreach ($box in Get-ChildItem -LiteralPath $mail -Directory -ErrorAction SilentlyContinue) {
            foreach ($f in Get-ChildItem -LiteralPath $box.FullName -Filter '*.json' -File -ErrorAction SilentlyContinue) {
                if ($f.Name -notlike '*.json') { continue }
                if ($f.LastWriteTimeUtc.Ticks -gt $newest) { $newest = $f.LastWriteTimeUtc.Ticks }
            }
        }
    }
    return $newest
}

# Whether the mailbox needs a round now: a held letter became due (`next-due` of this round's `mail due`) or a letter
# file was written since the round began.
function Test-MailWake {
    if ($mailNextDue -gt 0 -and (Get-Now) -ge $mailNextDue) { return 'due' }
    if ((Get-MailNewest) -gt $mailSeen) { return 'new' }
    return ''
}

# Whether a session kept waiting this round fits by now: the next round need not wait its minute. Only those of this round: one
# nobody asks for any more keeps its place in the queue for minutes and would call round after round.
function Test-MemoryWake {
    if (-not $refused.Count) { return $false }
    return (Invoke-Memory (@('fits') + @($refused.Keys | ForEach-Object { '--id'; $_ }))).Code -eq 0
}

# The wait between two rounds: $IntervalSec s, but $GoPollSec s while a go marker exists, and cut short when one appears
# or the mailbox needs a round (Test-MailWake; both checked every $GoPollSec s), so an owner-asked compact or a letter
# is seen within seconds, not up to a minute later. Also when a waiting session fits
# (Test-MemoryWake), and after $LookAgainSec s when something down needs a second look.
function Wait-NextRound {
    $from = Get-Date
    $until = $from.AddSeconds($IntervalSec)
    do {
        $step = [Math]::Min($GoPollSec, [Math]::Max(0, ($until - (Get-Date)).TotalSeconds))
        if ($step -gt 0) { Start-Sleep -Milliseconds ([int]($step * 1000)) }
        if (Test-GoMarkerPending) { return }
        $why = Test-MailWake
        if ($why) { Write-Decision 'watcher' 'round' "mail_$why" -Gap $DecisionGapSec; return }
        if ($lookAgain -and ((Get-Date) - $from).TotalSeconds -ge $LookAgainSec) { return }
        if (Test-MemoryWake) { Write-Decision 'watcher' 'round' 'memory_free' -Gap $DecisionGapSec; return }
    } while ((Get-Date) -lt $until)
}

# SHA-256 (hex) over the files of $CodeFiles, or $null when one cannot be read (mid-merge, locked).
function Get-CodeFingerprint {
    try {
        $ms = New-Object IO.MemoryStream
        foreach ($f in $CodeFiles) { $b = [IO.File]::ReadAllBytes($f); $ms.Write($b, 0, $b.Length) }
        $sha = [Security.Cryptography.SHA256]::Create()
        return ([BitConverter]::ToString($sha.ComputeHash($ms.ToArray())) -replace '-', '').ToLowerInvariant()
    } catch { return $null }
}

# The pc-kit version (plugin.json next to this script's plugin folder) or '?'.
function Get-PcKitVersion {
    $info = Get-PluginInfo (Join-Path $PSScriptRoot '..')
    if ($info) { return $info.Version }
    return '?'
}

# $null when every file of $CodeFiles parses and the server list is usable, else the first problem as one line.
function Test-CodeParses {
    foreach ($f in $CodeFiles) {
        $tokens = $null; $errors = $null
        try { [void][System.Management.Automation.Language.Parser]::ParseFile($f, [ref]$tokens, [ref]$errors) }
        catch { return "cannot parse $(Split-Path -Leaf $f): $($_.Exception.Message)" }
        if ($errors -and $errors.Count) {
            return "$(Split-Path -Leaf $f) line $($errors[0].Extent.StartLineNumber): $($errors[0].Message)"
        }
    }
    $leaf = Split-Path -Leaf $ConfigFile
    try { $rows = @((Import-PowerShellDataFile $ConfigFile -ErrorAction Stop).Servers) }
    catch { return "cannot load ${leaf}: $($_.Exception.Message)" }
    if (-not $rows.Count -or @($rows | Where-Object { -not ($_ -is [hashtable]) -or -not $_.Session }).Count) {
        return "${leaf}: no Servers rows or a row without a Session"
    }
    return $null
}

# Starts a fresh copy of this script with the parameters this one got, hidden, as start-servers.ps1 does.
# Returns $null when the new copy is confirmed (a "WATCH started (pid N" line it wrote to the log, so it entered
# its loop), else the reason it was not. A copy that does not confirm within $RestartWaitSec is stopped when it
# still runs, so the caller can go on with the old code and never two watchers run.
$RestartWaitSec = 20
function Start-NewWatcher {
    $argList = @()
    foreach ($k in $scriptParams.Keys) {
        $v = $scriptParams[$k]
        if ($v -is [switch]) { if ($v) { $argList += "-$k" }; continue }
        $argList += "-$k"
        $argList += $(if ($v -is [string]) { "`"$v`"" } else { "$v" })
    }
    $before = if (Test-Path -LiteralPath $log) { (Get-Item -LiteralPath $log).Length } else { 0 }
    # Detached (proc-lib.ps1): the copy's parent pid is never this process, which exits and whose pid may be reused.
    try { $newId = Start-Detached (Get-WatcherCommandLine $PSCommandPath $argList $RestartExe) }
    catch { return "cannot start the new copy: $($_.Exception.Message)" }
    $proc = Get-Process -Id $newId -ErrorAction SilentlyContinue  # $null: it already exited
    if ($proc) { try { $null = $proc.Handle } catch { } }  # Windows PowerShell 5.1 leaves ExitCode empty unless the handle was taken
    $until = (Get-Date).AddSeconds($RestartWaitSec)
    while ($true) {
        $gone = (-not $proc) -or $proc.HasExited  # read before the log: a copy that wrote its line and exited still counts
        try {
            $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
            try {
                if ($fs.Length -lt $before) { $before = 0 }  # the log was rotated meanwhile
                $null = $fs.Seek($before, 'Begin')
                $text = (New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)).ReadToEnd()
            } finally { $fs.Dispose() }
            foreach ($m2 in [regex]::Matches($text, 'WATCH started \(pid (\d+),')) {
                if ([int]$m2.Groups[1].Value -ne $PID) { return $null }
            }
        } catch { }  # the new copy is writing: look again
        if ($gone -or (Get-Date) -ge $until) { break }
        Start-Sleep -Milliseconds 300
    }
    $reason = "the new copy did not confirm with a WATCH started line"
    if ($gone) { $reason += " and exited (code $(if ($proc) { $proc.ExitCode } else { 'unknown' }))" }
    else { $reason += " within $RestartWaitSec s, stopped it"; try { Stop-Process -Id $newId -Force -ErrorAction Stop } catch { $reason += " (cannot stop it: $($_.Exception.Message))" } }
    return $reason
}

Write-Log "WATCH started (pid $PID, every $IntervalSec s)"
$fpStart = Get-CodeFingerprint   # the code this run started with ($null: taken in the first round it can be read)
$fpPrev = $null                  # the fingerprint of the previous round
$fpSkipped = $null               # the fingerprint WATCH-RESTART-SKIPPED was logged for
$kitStart = Get-PcKitVersion
$versionFile = Join-Path $StateDir 'lead-versions.json'
$leadVer = @{}      # lead name -> @{ Pid; Started; Version; Ext }: the dev-kit version and the extension versions (name -> version) its process started on
$extWarned = @{}    # lead name -> the last error text logged for its extension list
try {
    if (Test-Path -LiteralPath $versionFile) {
        $saved = Get-Content -Raw -Encoding UTF8 -LiteralPath $versionFile -ErrorAction Stop | ConvertFrom-Json
        foreach ($e in $saved.PSObject.Properties) {
            $started = $e.Value.started
            if ($started -is [datetime]) { $started = $started.ToUniversalTime().ToString('o', [Globalization.CultureInfo]::InvariantCulture) }
            $x = $null  # no "ext" in the entry: saved before the extension check existed
            if ($e.Value.PSObject.Properties['ext']) {
                $x = @{}
                if ($e.Value.ext) { foreach ($q in $e.Value.ext.PSObject.Properties) { $x[$q.Name] = [string]$q.Value } }
            }
            $since = $e.Value.staleSince
            if ($since -is [datetime]) { $since = $since.ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture) }
            $leadVer[$e.Name] = @{ Pid = [int]$e.Value.pid; Started = [string]$started; Version = [string]$e.Value.version; Ext = $x
                StaleSince = [string]$since }
        }
    }
} catch { Write-Log "WARN cannot read $versionFile : $_" }
# An entry saved under a lead's old name "P: X" belongs to the lead "L: X": it describes the process (pid, start time,
# versions), not the name. Moved here in memory; the next save writes the new key.
foreach ($row in @($servers | Where-Object { $_.Lead })) {
    $oldKey = Get-LegacyLeadName ([string]$row.Session)
    if ($oldKey -and $leadVer.ContainsKey($oldKey)) {
        if (-not $leadVer.ContainsKey([string]$row.Session)) { $leadVer[[string]$row.Session] = $leadVer[$oldKey] }
        $leadVer.Remove($oldKey)
    }
}
$leadSeen = @{}    # lead name -> the pid whose start time was checked in this run
$ReadyMaxAgeSec = 600  # a ready mark older than this is not acted on (READY-EXPIRED)
$leadTried = @{}    # lead name -> the version a restart was tried for
$releaseKinds = @{} # "<lead>|<pid>|<installed versions>" -> @{ Kind; Clean }, critical or routine and clean or not (Get-ReleaseKind)
$cleanDropped = @{} # "<lead>|<pid>|<installed versions>" -> $true once clean was dropped for it (Invoke-CleanRestart)
$deferLogged = @{}  # lead name -> "<pid>|<installed dev-kit>" RESTART-DEFERRED was logged for
$handoffTried = @{}   # lead name -> "<name>|<file>" of the handoff a move was tried for (one try per marker)
$handoffWaited = @{}  # lead name -> "<name>|<file>" of the handoff HANDOFF-WAIT was logged for
$handoffAsked = @{}   # lead name -> "<name>|<file>" of the handoff `handoff request` was run for
$taskMoveTried = @{}  # task session registry id -> "<id>|<file>" of the marker its move was tried for (one try per marker)
$taskMoveWaited = @{} # task session registry id -> "<id>|<file>" of the marker HANDOFF-WAIT was logged for
$mailDueNow = @{}      # this round's `mail due`: "<project>|<to_id>" -> letter ids (Invoke-MailDue)
$mailDueFailed = @{}   # projects whose `mail due` failed this round
$ReadyKind = 'ГОТОВО'  # the letter kind of finished work (dev-kit messages.md): its mail message skips the cooldown
$mailNextDue = 0.0    # epoch a held letter becomes due (the smallest `next-due` of this round's `mail due`), 0: none
$mailSeen = [int64]0   # Get-MailNewest at the start of the round
$wakeFailedSince = @{} # target -> epoch of the first failed wake send in a row (Send-WakeItem), for `mail late`
$taskMoveSkipped = @{} # task session registry id -> the name MOVE-SKIPPED was logged for
$moveFailedTold = @{}  # task session registry id -> "<id>|<file>" of the marker its `move failed:` line was queued for
$moveFailedEvents = New-Object System.Collections.ArrayList  # @{ Lead; Kind; Text; Key } of this round, for the wake pass (Write-MoveFailed, Send-MoveWaits)
$moveWaitTold = @{}    # task session registry id or lead name -> "<id>|<file>" of the go marker its `move waits:` line was queued for
$movePausedTold = @{}  # task session registry id or lead name -> "<id>|<file>" of the marker MOVE-PAUSED was logged for
$unmovedTold = @{}     # wake target -> when the message on its failed move was queued (epoch s; Invoke-Unmoved)
$roundPause = @{}      # wake target -> its pause this round, $null: none (Get-Pause)
$lastVersion = $null
$versionWarned = $null
$pluginTime = $null
$prev = @{}
$downRounds = @{}   # name -> rounds in a row seen down
$noBansUntil = @{}  # name -> no start or restart is tried before this time (no hard bans on main)
$noBansTold = @{}   # name -> $true once the owner was told (Register-NoBans)
$heals = @{}        # name -> times of HEAL tries in the last hour
$gaveUp = @{}       # name -> $true after GIVEUP, until seen up
$taskClosed = @{}   # task session id -> rounds in a row seen closed
$taskHeals = @{}    # task session id -> times of HEAL-TASK tries in the last hour
$taskGaveUp = @{}   # task session id -> $true after GIVEUP-TASK, until seen alive
$taskRetiredSeen = @{}  # task session id -> when the watcher first saw it retired by Claude and closed
$taskWaits = @{}     # session id or lead name -> why it is not back yet ('round', 'turn', 'memory', 'tries', 'archived', 'tried'), until seen alive or given up
$memoryAsked = @{}   # session id or lead name -> $true while pc_memory.py keeps it waiting (Test-RespawnWait)
$leadWaits = @{}     # lead name -> @{ Since; Told } while it waits for memory (HEAL-WAIT-LONG)
$roundHealed = $false  # a session was brought back this round uncounted by pc_memory.py: the next one waits for the next round
$memoryCounted = $false  # pc_memory.py let the last asked session go and promised it its size
$refused = @{}  # the sessions pc_memory.py kept waiting this round
$roundTried = @{}  # the sessions brought back this round
$startSeen = $null  # when a full start-servers.ps1 run was first seen; $null when none runs
$startHolds = $false  # that run holds the task sessions back, for $StartHoldSec s at most: a hung one must not keep them closed
$lookAgain = $false  # something down needs a second look: the next round comes after $LookAgainSec s
$SureSec = 20
$LookAgainSec = 10
$roundFree = $null     # free memory in MB as read this round (Test-RespawnWait)
$roundDaemon = $null   # what the daemon log said this round (Get-DaemonRetires)
$taskArchived = @{}  # started session id -> when it was last seen archived in the Claude app
$taskRetiredTold = @{}  # task session id -> $true once RETIRED-IDLE was sent, until seen alive
$limitSeen = @{}    # session id -> key of the usage-limit stop already logged (LIMIT)
$limitResume = @{}  # session id -> resume state of that stop (Invoke-LimitResume)
$errorCalm = @{}    # session id -> rounds in a row an error-stopped session was seen idle and no longer stopped (Invoke-ErrorCheck)
$errorNoPush = @{}  # session id -> $true: its push request went to another session before its ERROR-STOP (Set-NoPush)
$agentsAt = 0.0     # epoch the last read of the session list began (Get-Agents)
$holdLogged = $false
$stopLogged = ''           # the last STOP-ALL on line, '' when no full stop stands
$lastCheck = Get-Date
$round = 0
$warnedOnce = @{}   # key -> the last WARN text logged for it (Write-WarnOnce)
$serviceEvents = New-Object System.Collections.ArrayList  # critical lines of this round, for PC Service (Write-Critical)
$registryDirs = @{} # project path -> its dev-kit state folder
$agentsText = $null # the session list of the round as read
$wakeDirty = $false
$lastSizeLog = 0.0  # epoch of the last SIZE lines
$wakePendingFile = Join-Path $StateDir 'wake-pending.json'
$wakeStateFile = Join-Path $StateDir 'wake-state.json'
$wakePending = New-Object System.Collections.ArrayList  # messages not delivered yet (New-WakeItem)
$lastNoticeWrite = $null  # the usage log's last write time at the last limit notices call (Invoke-LimitNotices)
$lastNoticeCall = 0.0     # epoch of that call
$lastRetroCall = 0.0      # epoch of the last retro due call (Invoke-RetroDue)
# SizePushed: session id -> tokens; LastWake: target -> epoch; LimitNotified: "<week|five>|<reset epoch>" -> lead names told;
# MoveAsked: lead name or task session registry id -> epoch of the transcript's last write when its move ask was queued;
# RetroDue: "retrodue|<project folder>|<reason>|<day>" -> epoch queued; MoveBase: session id -> its baseline tokens ($MoveGrowTokens)
# FillAsked: lead session id -> epoch its last $FillLine was queued; a talk session's id -> epoch its fill ask was sent
# FillTokens: lead session id -> its lowest size since that ask (Test-FillDue)
# RestartTold: a critical release the owner is asked about in the saving mode -> epoch (Test-SavingHoldsRestart)
# ErrorStops: session id -> its stop on a Claude error (Invoke-ErrorCheck), until a turn ended without one
# PushSent: id of a queued push -> epoch it was sent (Invoke-PushQueue)
$wakeState = @{ ServiceNote = $false; SizePushed = @{}; LastWake = @{}; LimitNotified = @{}; LimitLast = @{}; LimitTold = @{}; LimitBack = @{}; MoveAsked = @{}; RetroDue = @{}; MoveBase = @{}; FillAsked = @{}; FillTokens = @{}; RestartTold = @{}; PushSent = @{}; Schedule = @{}; ErrorStops = @{}; LastStopped = 0.0 }
$limitHeldText = @{}      # registry folder -> the limit-held.json text last written (Write-LimitHeld)
$roundTalk = @{}          # lead or talk session -> the owner talks with it this round (Test-RoundTalk)
$scheduleLast = @{}       # project folder key -> epoch of its last `schedule due` call (Invoke-Schedule)
$scheduleMove = @{}       # scheduled session name -> @{ Project; Ok (its `move` line said yes); At } (Get-ScheduleSessions)
$sessionTokens = @{}  # session id -> its context tokens at the last size check (Invoke-SizeCheck), for Test-MoveGrown
$decisionMemo = @{}   # "<target>|<decision>" -> @{ Reason; At }: the last reason Write-Decision wrote for it
$agentsPrev = $null   # job short id -> the last session list's entry, for the agent_state records (Write-AgentRecords)
$wakeFlatPrev = $null # wake-state.json as last seen, flat (Get-WakeFlat), for the wake_state records
$lastRecordsImport = 0.0  # epoch of the last records import (Invoke-RecordsImport)
$lastServiceTidy = 0.0    # epoch of the last run of Invoke-ServiceTidy
$lastTitleSweep = 0.0     # epoch of the last session title sweep (Invoke-TitleSweep)
try {
    if (Test-Path -LiteralPath $wakePendingFile) {
        $saved = Get-Content -Raw -Encoding UTF8 -LiteralPath $wakePendingFile -ErrorAction Stop | ConvertFrom-Json
        foreach ($o in @($saved)) { if ($o) { [void]$wakePending.Add((ConvertTo-WakeItem $o)) } }
    }
} catch { Write-Log "WARN cannot read $wakePendingFile : $_" }
try {
    if (Test-Path -LiteralPath $wakeStateFile) {
        $saved = Get-Content -Raw -Encoding UTF8 -LiteralPath $wakeStateFile -ErrorAction Stop | ConvertFrom-Json
        $wakeState.ServiceNote = [bool]$saved.ServiceNote
        $wakeState.LastStopped = [double]$saved.LastStopped
        foreach ($k in 'SizePushed', 'LastWake', 'LimitTold', 'MoveAsked', 'RetroDue', 'MoveBase', 'FillAsked', 'FillTokens', 'RestartTold', 'PushSent') {
            if ($saved.$k) { foreach ($q in $saved.$k.PSObject.Properties) { $wakeState[$k][$q.Name] = [double]$q.Value } }
        }
        if ($saved.Schedule) {
            foreach ($q in $saved.Schedule.PSObject.Properties) {
                $wakeState.Schedule[$q.Name] = @{ Woke = [double]$q.Value.Woke; Checked = [double]$q.Value.Checked; Told = [bool]$q.Value.Told; Busy = [bool]$q.Value.Busy; Respawned = [bool]$q.Value.Respawned
                    Created = [double]$q.Value.Created; Out = @(@($q.Value.Out) | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ }) }
            }
        }
        if ($saved.ErrorStops) {
            foreach ($q in $saved.ErrorStops.PSObject.Properties) {
                $e = @{ Tries = [int]$q.Value.Tries; Pushed = [bool]$q.Value.Pushed; NoPush = [bool]$q.Value.NoPush }
                foreach ($k in 'Key', 'Name', 'Text', 'Phase', 'Evt', 'LastFail') { $e[$k] = [string]$q.Value.$k }
                foreach ($k in 'At', 'Sent', 'NextTry') { $e[$k] = [double]$q.Value.$k }
                $wakeState.ErrorStops[$q.Name] = $e
            }
        }
        if ($saved.LimitNotified) {
            foreach ($q in $saved.LimitNotified.PSObject.Properties) {
                $wakeState.LimitNotified[$q.Name] = @(@($q.Value) | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ })
            }
        }
        if ($saved.LimitLast) {
            foreach ($q in $saved.LimitLast.PSObject.Properties) { $wakeState.LimitLast[$q.Name] = @{ T = [double]$q.Value.T; Text = [string]$q.Value.Text } }
        }
        if ($saved.LimitBack) {
            foreach ($q in $saved.LimitBack.PSObject.Properties) {
                $to = @(@($q.Value.To) | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ })
                # No Now: saved before idle leads were left asleep; every lead in it gets the line as soon as it is live.
                $now = if ($q.Value.PSObject.Properties['Now']) { @($q.Value.Now) } else { $to }
                if ($to.Count) { $wakeState.LimitBack[$q.Name] = @{ Text = [string]$q.Value.Text; To = $to; Now = @($now | Where-Object { $_ }) } }
            }
        }
    }
} catch { Write-Log "WARN cannot read $wakeStateFile : $_" }
$wakeFlatPrev = Get-WakeFlat  # the state at start is the first baseline of the wake_state records

# The command line of a run of this folder's start-servers.ps1 (any case, / or \), for $starting below.
$ownStartPattern = '*' + [Management.Automation.WildcardPattern]::Escape((Join-Path $PSScriptRoot 'start-servers.ps1')) + '*'
while ($true) {
    $round++
    # The sign of life of each round, also one with nothing else to save: ensure-watcher.ps1 and dev-kit's compact_pause.py
    # call the watcher dead when no file of the state folder changed for 10 minutes. A failed write: the next round's counts.
    if (-not $Once) { try { [IO.File]::WriteAllText((Join-Path $StateDir 'heartbeat'), (Get-Date -Format s)) } catch { } }
    $mailSeen = Get-MailNewest  # a letter written after this starts the next round early (Wait-NextRound)
    $procs = @(Get-CimInstance Win32_Process -Filter "Name='claude.exe' OR Name='node.exe'" |
        Where-Object { $_.CommandLine -match '\sremote-control\s' })
    $agents = Get-Agents -All  # also ended and closed sessions; the lead check below needs a pid, so it is unchanged
    Write-AgentRecords $agents
    # A full start-servers.ps1 run (logon, restart-leads.ps1) starts the leads itself: no restarts meanwhile. Only a
    # run of this folder's start-servers.ps1 counts: one of another copy (a test's temp folder) is not this one's.
    $starting = [bool](Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
        Where-Object { ([string]$_.CommandLine).Replace('/', '\') -like $ownStartPattern -and $_.CommandLine -notlike '*-Only*' })
    if (-not $starting) { $startSeen = $null } elseif (-not $startSeen) { $startSeen = Get-Date }
    $heldBefore = $startHolds
    $startHolds = $starting -and ((Get-Date) - $startSeen).TotalSeconds -lt $StartHoldSec
    if ($starting -and $heldBefore -and -not $startHolds) { Write-Log "START-LONG start-servers.ps1 runs for over $StartHoldSec s: the closed sessions come back beside it" }
    if (-not $Once -and -not $starting) { try { Clear-StaleHold } catch { Write-Log "WARN stale hold check failed: $_" } }
    Invoke-AutostartState
    $fileHold = Test-Path -LiteralPath $hold
    $onHold = Test-Held
    if ($fileHold -and -not $holdLogged) {
        Write-Log "HOLD on ($((Get-Content -Raw -LiteralPath $hold).Trim())): no restarts until start-servers.ps1 runs"
    } elseif (-not $fileHold -and $holdLogged) {
        Write-Log 'HOLD off'
    }
    $holdLogged = $fileHold
    $devKitVersion = Get-DevKitVersion
    $liveSessions = @{}  # session id -> name of each live lead and task session this round (for Invoke-LimitCheck)
    $roundHealed = $false; $refused = @{}; $roundTried = @{}; $lookAgain = $startHolds -or $round -eq 1; $roundFree = $null; $roundDaemon = $null
    if ($devKitVersion -and $devKitVersion -cne $lastVersion) { $leadTried.Clear(); $lastVersion = $devKitVersion }

    foreach ($s in $servers) {
        $name = $s.Session
        $procId = $null
        if ($s.Lead) {
            if ($null -eq $agents) { continue }  # unknown this round; logged as WARN
            # A lead that still runs under its old name "P: X" is alive as the lead "L: X": no HEAL start of a second one
            # (resume-lib.ps1, Test-LeadEntryName; start-servers.ps1 renames it when it is resumed).
            $m = $agents | Where-Object { $_.kind -eq 'background' -and (Test-LeadEntryName ([string]$_.name) $name) -and $_.pid } |
                Select-Object -First 1
            if ($m) { $procId = $m.pid; if ($m.sessionId) { $liveSessions[[string]$m.sessionId] = $name } }
        } else {
            # The exact --name, as start-servers.ps1 checks it (resume-lib.ps1, Test-ServerNameRunning).
            $m = $procs | Where-Object { Test-ServerNameRunning @([string]$_.CommandLine) $name } | Select-Object -First 1
            if ($m) { $procId = $m.ProcessId }
        }
        $alive = [bool]$procId
        $was = $prev[$name]

        if ($null -eq $was) {
            Write-Log ("STATE {0}: {1}" -f $name, $(if ($alive) { "up, pid $procId" } else { 'down' }))
        } elseif ($was.Alive -and -not $alive) {
            Write-Log ("DOWN {0} (was pid {1}, seen up at {2:s})" -f $name, $was.Pid, $lastCheck)
            if ($s.Lead) {
                $all = $agents
                $last = $all | Where-Object { Test-LeadEntryName ([string]$_.name) $name } |
                    Sort-Object { [int64]$_.startedAt } -Descending | Select-Object -First 1
                if ($last) { Write-Log "  session $($last.id) state: $($last.state)" }
            }
            try {
                Get-WinEvent -FilterHashtable @{ LogName = 'Application'; StartTime = $lastCheck.AddSeconds(-30) } -ErrorAction Stop |
                    Where-Object { $_.Message -match 'claude|node\.exe' } |
                    Select-Object -First 3 |
                    ForEach-Object { Write-Log ("  event {0} {1}: {2}" -f $_.Id, $_.ProviderName, ($_.Message -split "`n")[0].Trim()) }
            } catch { }  # no matching events
        } elseif (-not $was.Alive -and $alive) {
            Write-Log "UP $name, pid $procId"
        }
        $prev[$name] = @{ Alive = $alive; Pid = $procId }

        if ($s.Lead -and $alive -and $devKitVersion) {
            try { Invoke-LeadVersionCheck $s $m $devKitVersion } catch { Write-Log "WARN version check of $name failed: $_" }
        }
        if ($s.Lead -and $alive) {
            try { Invoke-HandoffCheck $s $m } catch { Write-Log "WARN handoff check of $name failed: $_" }
        }

        # Bring back an entry that is down for two rounds in a row (one round may be a start or a
        # restart in progress).
        # A planned stop or a running start resets the count, so the two rounds start after it.
        if ($alive -or (Test-HeldFor $name (-not $s.Lead)) -or $starting) {
            if ($alive) { $decisionMemo.Remove("$name|heal") } else { Write-Decision $name 'heal' $(if ($starting) { 'starting' } else { 'hold' }) }
            $downRounds[$name] = 0; if ($alive) { $gaveUp.Remove($name); $taskWaits.Remove($name) }; $leadWaits.Remove($name); continue
        }
        $downRounds[$name] = [int]$downRounds[$name] + 1
        $tries = @($heals[$name] | Where-Object { $_ -and ((Get-Date) - $_).TotalHours -lt 1 })
        $lastJob = ''
        if ($s.Lead) {
            $lastJob = [string](@($agents | Where-Object { $_.kind -eq 'background' -and $_.id -and (Test-LeadEntryName ([string]$_.name) $name) }) |
                Sort-Object { [int64]$_.startedAt } -Descending | Select-Object -First 1).id
        }
        $justTried = Test-JustTried $tries
        if ($Once -or $gaveUp[$name] -or (Test-LookAgain $lastJob $downRounds[$name] $justTried)) {
            if (-not $gaveUp[$name] -and -not $justTried) { $lookAgain = $true }
            if (-not $Once) { Write-Decision $name 'heal' $(if ($gaveUp[$name]) { 'gave_up' } else { 'waiting_second_round' }) -Extra @{ rounds = $downRounds[$name] } }
            continue
        }
        if (Test-HeldFor $name (-not $s.Lead)) { Write-Decision $name 'heal' 'hold_file'; continue }  # a stop began during this round
        if ($noBansUntil[$name] -and (Get-Date) -lt $noBansUntil[$name]) { Write-Decision $name 'heal' 'no_bans'; $downRounds[$name] = 0; continue }  # blocked, not broken
        $lowTries = $tries.Count -ge $MaxHeals -and (Test-LowMemoryClose $lastJob)  # never given up: the next try waits for the hour to pass
        if ($tries.Count -ge $MaxHeals -and -not $lowTries) {
            Write-Critical "GIVEUP $name ($MaxHeals restarts in the last hour did not keep it up; restart it by hand)"
            $gaveUp[$name] = $true
            continue
        }
        if ($lowTries) { Write-HealWait $name $name 'tries' "closed on low memory again after $MaxHeals tries in the last hour" }
        if ($s.Lead -and ($lowTries -or (Test-RespawnWait $name $name $name))) {
            Write-Decision $name 'heal' 'waits_memory_or_turn'
            if (-not $leadWaits[$name]) { $leadWaits[$name] = @{ Since = Get-Now; Told = $false } }
            if (-not $leadWaits[$name].Told -and -not $memoryAsked[$name] -and (Get-Age $leadWaits[$name].Since) -ge 60 * $RetiredTellMin) {
                $leadWaits[$name].Told = $true
                Write-Critical "HEAL-WAIT-LONG $name (down for $RetiredTellMin min, $(Get-FreeMB) MB of memory free, needs $MinFreeMB; most used by $(Get-MemoryUsers))"
            }
            continue
        }
        if ($s.Lead) { $roundHealed = -not $memoryCounted; $taskWaits.Remove($name); $leadWaits.Remove($name) }
        $heals[$name] = $tries + @(Get-Date)
        Write-Decision $name 'heal' 'healing' -Extra @{ rounds = $downRounds[$name]; attempt = ($tries.Count + 1) }
        # A lead left with a handoff marker (a cut move) starts fresh with the handoff, not by a resume of its emptied job.
        $healFile = ''
        # Not during the owner's full stop: a kept lead then comes back with no turn, and its handoff waits for the end.
        if ($s.Lead -and $s.Path -and (Test-Path -LiteralPath $s.Path) -and -not (Test-AutostartStopped)) {
            $hs = Invoke-Sessions @('--project', $s.Path, 'handoff', 'status')
            if ($hs.Code -eq 0 -and $hs.Out -cmatch '^(saved|go) (\S+) (\d+)$') {
                $f = $Matches[2]
                if ($f -cmatch $HandoffNamePattern) { $healFile = $f }
            }
        }
        Write-Log ("HEAL {0} (down for {1} rounds, try {2} of {3}){4}" -f $name, $downRounds[$name], ($tries.Count + 1), $MaxHeals,
            $(if ($healFile) { " handoff $healFile" } else { '' }))
        $healWords = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
            (Join-Path $PSScriptRoot 'start-servers.ps1'), '-Only', $name, '-ConfigFile', $ConfigFile, '-StateDir', $StateDir)
        if ($healFile) { $healWords += @('-Handoff', $healFile) }
        $res = Invoke-Bounded 'powershell.exe' $healWords $HealWaitSec
        $said = ($res.Out.Trim() -replace '\s+', ' ')
        if ($healFile -and -not $res.TimedOut -and $said -cmatch ('Started lead: ' + [regex]::Escape($name))) {
            $cleared = Invoke-Sessions @('--project', $s.Path, 'handoff', 'clear')
            if ($cleared.Out -cne 'handoff cleared') { Write-Log "WARN handoff clear for $name failed: $($cleared.Out -replace '\s+', ' ')" }
        }
        if ($res.TimedOut) {
            Write-Log ("HEAL-TIMEOUT {0} (no end in {1} s, stopped): {2}" -f $name, $HealWaitSec, $said)
            $downRounds[$name] = 0
            continue
        }
        $nameEsc = [regex]::Escape($name)
        if ($s.Lead -and $said -notmatch ('(Resumed|Started)( lead)?: ' + $nameEsc) -and $said -cmatch ('NO-BANS ' + $nameEsc + ' ')) {
            # Not a failed try: the lead is blocked until the owner says yes to the hard bans (Register-NoBans).
            $heals[$name] = $tries
            Register-NoBans $name $said
            $downRounds[$name] = 0
            continue
        }
        if ($said -match '(Resumed|Started)( lead)?: ') { $noBansTold.Remove($name) }
        if ($res.Code -ne 0 -or $said -notmatch '(Resumed|Started)( lead)?: ') {
            Write-Log ("HEAL-FAILED {0} (exit {1}): {2}" -f $name, $res.Code, $said)
        }
        $downRounds[$name] = 0  # give the start two rounds before the next try
    }

    try { Invoke-TaskMoveCheck } catch { Write-Log "WARN task move check failed: $_" }
    try { Invoke-TaskHeal } catch { Write-Log "WARN task session check failed: $_" }
    if ($null -ne $agents) {
        try { Invoke-LimitCheck } catch { Write-Log "WARN usage-limit check failed: $_" }
        if (-not $Once) { try { Invoke-ErrorCheck } catch { Write-Log "WARN error-stop check failed: $_" } }
    }
    if (-not $Once -and -not $starting) {
        try { Invoke-SavingTick } catch { Write-WarnOnce 'saving tick' "the look at the weekly limit did not start: $_" }
    }
    if (-not $Once -and -not $startHolds) { try { Invoke-SavingReturn } catch { Write-Log "WARN bringing back the closed sessions failed: $_" } }
    if (-not $Once -and -not $starting) { try { Start-MemoryRound } catch { Write-WarnOnce 'memory round' "pc_memory.py serve did not start: $_" } }
    try { Clear-StaleLocks } catch { Write-Log "WARN lock check failed: $_" }
    # The wakes (see the header): after the heal work, so a message never holds up a heal.
    if (-not $Once) {
        try { Invoke-WakePass } catch { Write-Log "WARN wake pass failed: $_" }
        try { Invoke-TitleSweep } catch { Write-TitleWarn 'sweep' "title sweep failed: $_" }
        try { Invoke-ServiceTidy } catch { Write-WarnOnce 'service tidy' "service session tidy failed: $_" }
        # The records import runs last: a message or a heal is never held up by it (bounded, and a failure only warns).
        try { Invoke-RecordsImport } catch { Write-WarnOnce 'records import' "records import failed: $_" }
    }

    # Its own code changed (see the header): at the end of a round, so no work of this round is cut. Not
    # during a full start-servers.ps1 run (it may look for a running watcher); the check is made again next round.
    if (-not $Once -and -not $starting) {
        $fp = Get-CodeFingerprint
        if ($fp) {
            if (-not $fpStart) { $fpStart = $fp }
            if ($fp -cne $fpStart -and $fp -ceq $fpPrev -and $fp -cne $fpSkipped) {
                $why = Test-CodeParses
                if (-not $why) {
                    $kitNow = Get-PcKitVersion
                    $label = if ($kitNow -cne $kitStart) { "$kitStart -> $kitNow" } else { "$kitStart+$($fpStart.Substring(0, 8)) -> $kitNow+$($fp.Substring(0, 8))" }
                    $why = Start-NewWatcher
                    if (-not $why) { Write-Log "WATCH-RESTART $label"; exit 0 }  # logged once the new copy is confirmed
                }
                Write-Log "WATCH-RESTART-SKIPPED $why"
                $fpSkipped = $fp
            }
            $fpPrev = $fp
        } else { $fpPrev = $null }
    }
    $lastCheck = Get-Date
    if ($Once -or ($Rounds -gt 0 -and $round -ge $Rounds)) { break }
    Wait-NextRound
}
