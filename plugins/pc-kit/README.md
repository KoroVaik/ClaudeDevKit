# pc-kit

The plugin `pc-kit` and the session "PC Service" are different things: the plugin holds the PC's machinery, the session is the one you open from the phone.

The machinery of this PC, a plugin of the `korov-dev` marketplace: it starts the project leads at Windows logon,
runs the Watcher (`scripts/watch-servers.ps1`, which brings sessions back and wakes the leads), starts and stops
sessions, and runs the PC Service session, one Remote Control server. When you open it and what it does for you:
[Run all projects from the phone](../../docs/epics/run-all-projects-from-the-phone.md). It passes a request to a project's lead, and
on your ask a message to any live session, with `scripts/send-to-lead.ps1`.

## How it works

- The plugin is enabled at user scope, so it loads in every session on the machine. Its PC Service rules act only in
  the PC Service session and in a session you start by hand in the home folder: the SessionStart hook `hooks/hub-rules.py` adds
  them (`rules/hub.md`) to the context. In a session opened with «+» on the phone and everywhere else (any project folder, including those under
  home) the hook prints nothing.
- The hook that keeps the `.cmd` files agents write for you in the folder `Claude` on your desktop moved to the
  `agent-kit` plugin (`plugins/agent-kit/hooks/owner-scripts.py`; rules:
  [Clean up scripts made for the owner](../../docs/features/clean-up-scripts-made-for-the-owner.md)).
- The Remote Control server "PC Service" runs with cwd = the home folder, so its own session gets these rules.
- The project list is the lead entries of `scripts/servers.psd1`. To add a project, add one row there.
- One permission mode: every session the plugin starts (leads, PC Service, `start-session.ps1`) is started in
  `bypassPermissions`. Claude Code runs PC Service's own session in `auto` all the same
  (`plugins/dev-kit/claude-facts.md`), so the watcher sends to it in default mode. A project with no hard-ban deny lines on its trunk (`main`, or `master` when it has no `main`) starts no sessions: its
  lead is not started (log NO-BANS), PC Service tells you which project lacks them and asks your «так» to the exact
  lines; on it PC Service writes `.claude/hard-bans.json` in the project and adds them itself with
  `dev-kit-bans add-approved` (one commit on the trunk, adding only). No agent runs `dev-kit-bans add` or `undo`, and
  no agent removes or edits a ban; `undo` (the latest add only) you run yourself, from a `.cmd` file PC Service puts in the folder `Claude` on your desktop.
- Logs: `~/.claude/pc-kit/logs/servers.log` (written by `start-servers.ps1` and `watch-servers.ps1`; nothing is
  written inside the plugin folder). `start-servers.ps1` also sets each lead's title in the Claude app to its
  name, and the PC Service server's own session title to its name (`scripts/sync-app-titles.py`, log TITLE <old> ->
  <new> <job or session id> or TITLE-FAILED).
- The Watcher (`scripts/watch-servers.ps1`, started at logon) checks every minute. The rules of what it
  brings back, how often, and what a stop on purpose does are in the feature
  [Start leads at logon and heal them](../../docs/features/start-leads-at-logon-and-heal-them.md); this
  file holds its logs, files and parameters. A lead or server of `servers.psd1` that is down is brought back
  the same way as at logon (log HEAL; GIVEUP when it gave up; a start still running after 5 minutes is stopped:
  HEAL-TIMEOUT, a failed try). A task session a project lead registered,
  closed by Claude Code (no process, not stopped on purpose), comes back with `claude respawn` (`plugins/dev-kit/claude-facts.md`, "`claude respawn <id>` brings back a session Claude Code closed"; log HEAL-TASK; HEAL-TASK-TIMEOUT when it hangs past the same bound).
  So does a session started with `scripts/start-session.ps1`, listed as a file `~/.claude/pc-kit/started/<short id>` (`-KeepId` adds a running
  one, `-DropId` takes one off), and a session of a project's `## schedule` section. All of these and the leads ask `pc-memory` first (below) and
  come back in one round, as many as fit (one per round only when `pc-memory` gives no answer; log HEAL-WAIT with the largest memory users; HEAL-WAIT-LONG for a lead after 30 minutes only when that script fails). A live lead or task session that stopped on the
  usage limit is logged once per stop (LIMIT, with the reset time; LIMIT-END when it goes on). After the reset the
  watcher sends it a «go on» message by the one-shot sender of the wakes (LIMIT-RESUME; then LIMIT-RESUME-TAKEN or
  LIMIT-END; a send the account refuses: LIMIT-RESUME-FAILED; the give-up: LIMIT-RESUME-GIVEUP, and only then the
  lead's `limited:` event line); when and how often: the feature, «A session stopped by the usage limit goes on
  after the reset». A session back in a new process with work left undone gets a «go on» message too (the feature, «Work cut by a restart
  of the PC or a close goes on by itself»; the ERROR-* log lines with the text `cut: turn`, `cut: background` or `cut: restart`;
  `send-to-lead.ps1 -ForRestart` notes the sessions asked to stop for a restart in `~/.claude/pc-kit/restart-asked/`). It also removes
  dev-kit lock files whose owner is gone (log UNLOCK). It restarts a lead that runs on an older dev-kit version
  than the installed `plugins/dev-kit/.claude-plugin/plugin.json`, with no message from PC Service; when: the
  feature, «A lead on an old version is restarted when the update allows», by the release's mark in
  `plugins/dev-kit/releases.json`. A routine release not yet due is logged RESTART-DEFERRED; the quiet check is
  `sessions.py quiet`; a restart is RESTART-LEAD. For a critical release and a lead that is not quiet the
  watcher writes a restart request (`restart.json` in the project's dev-kit state folder, RESTART-ASKED) and
  sends it to the lead as a `restart requested: <V>` event message; the lead runs
  `dev-kit-sessions restart ready --version <V>` right after its 30-second warning; the watcher restarts it 30
  seconds after the mark (RESTART-LEAD with `ready`), or clears an expired mark (READY-EXPIRED). A release
  marked `"clean": true` makes the watcher write a clean request (`restart requested: <V> clean`); the lead
  saves a handoff and runs `handoff go`, and the watcher
  moves it to a clean context as for its own move (HANDOFF-CLEAR; the fall-back to the plain restart:
  CLEAN-FALLBACK). `scripts/restart-leads.ps1 -Ask`
  is the fast path on your ask: it restarts the idle leads now and writes a request for each busy one
  (`Asked: <name>`), which reaches the lead the same way (an older lead: its session watcher exits 7 once with
  `restart requested: <V>`). A
  failure is logged as RESTART-LEAD-FAILED; a hung restart as RESTART-LEAD-TIMEOUT, with its pause lifted
  (HOLD-STALE). A leftover `restart.json` of a lead already on the new version
  is cleared (RESTART-CLEARED). The versions the lead processes started on (by pid and start time) are kept
  in `~/.claude/pc-kit/lead-versions.json` (log LEAD-VERSION). Updates of the extension plugins a
  project enables in its `.claude/settings.json` restart the lead under the same routine
  and critical release rules as dev-kit, by the marks in the plugin's own `releases.json` (the log line names
  the changed plugins). The watcher also takes its own new code: when `watch-servers.ps1`, a script it loads
  or the list `servers.psd1` changed on disk and stayed the same for two checks, it checks that the new file parses (the list: loads) and starts a fresh
  copy of itself; once the new copy has written its own "WATCH started" line it logs WATCH-RESTART and exits
  (a broken file, or a new copy that dies at start-up, is logged once as WATCH-RESTART-SKIPPED and the old
  copy keeps running). A full `start-servers.ps1` run also registers the scheduled task "pc-kit watcher guard"
  (current user, every 5 minutes, hidden; log GUARD-TASK registered): it runs `ensure-watcher.ps1`, which starts a
  watcher that is gone (log WATCH-REVIVED, with the time of the last state write) and logs WARN watcher pid N silent
  since <time> once when one runs but its state files stopped changing for 10 minutes (it writes the file `heartbeat` there every round, also a quiet one). Every watcher start (logon,
  self-restart, guard) goes through WMI, so the watcher is never the child of a shell or a task. `stop-servers.ps1` and
  `restart-leads.ps1` pause it with a hold file (`~/.claude/pc-kit/hold`; log HOLD on, HOLD off) that a full
  `start-servers.ps1` run removes; a stale hold it removes itself (log HOLD-STALE; when: the feature, «A stop on
  purpose stays stopped»). The owner's full stop (`dev-kit-autostart`, read through `scripts/autostart-lib.ps1`; log
  STOP-ALL on, STOP-ALL off, STOP-ALL not started) pauses the same, save that PC Service, the kept sessions and the owner's talks still come back, and also holds for `start-servers.ps1` and
  `restart-leads.ps1`: [Stop everything automatic](../../docs/features/stop-everything-automatic.md). A saving mode for the weekly limit is a weaker
  form of the same switch: `scripts/saving-lib.ps1` starts the look at the limit every 5 minutes, closes the sessions the mode closes and brings them
  back, and holds the leads' restarts for a new version until the owner's yes or the reset (log RESTART-ASK-OWNER, SAVING-ASKED, SAVING-CLOSED, SAVING-FINISHED, SAVING-RETURN): [Save the weekly limit](../../docs/features/save-the-weekly-limit.md). To retire one project, remove its row from `servers.psd1`.
- No Claude session keeps a watcher of its own. Each minute the watcher also runs `dev-kit-sessions check`
  for every lead on dev-kit 0.1.78 or later and sends each new event (a task session gone, finished, on the
  usage limit, a waiting session's reminder moment ([Push fewer times](../../docs/features/fewer-pushes.md)), past the fill limit of its context, or a restart request) to the lead (a Manager or a `Discuss:`,
  `Design:` or `Interaction:` session past the fill limit of its context is told itself instead) as a
  cross-session message `[EVT-<id>] Watcher: ...`, by a one-shot `claude -p` (haiku, safe mode,
  only the SendMessage tool, `bypassPermissions`; `plugins/dev-kit/claude-facts.md`, "A one-shot `claude -p` delivers a message into a running session"). GIVEUP, GIVEUP-TASK, RETIRED-IDLE, HEAL-WAIT-LONG, RESTART-LEAD-FAILED, RESTART-LEAD-TIMEOUT, MOVE-FAILED, and a HANDOFF-FAILED or HANDOFF-TIMEOUT whose lead may be live with an empty context, go to
  your phone by a relay push (below). Every live session (a Manager, a
  `Discuss:` session, a lead, also while its task sessions work; not PC Service) idle 50 minutes, before its one-hour cache
  expires, that grew 50k tokens and holds at least 150k, is asked for a custom compact (log MOVE-ASKED; it is a message and is dropped, not pushed, when not taken): at a safe point it saves a
  handoff and runs `dev-kit-sessions handoff save --pause` (a task session with `--session <its id>`), then stays paused with its chat kept
  (MOVE-PAUSED) until a message, a due letter or a schedule slot starts the move (MOVE-WOKEN; a move that did not come in 5 minutes: MOVE-UNMOVED, one message that has it answer in its old chat; [A paused session](../../docs/features/catch-wasted-work.md)), or refuses with
  `dev-kit-sessions handoff refuse --reason "<critical reason>"`, which is logged and reported to the retro as critical. A lead past the fill limit of its own context that saved a handoff
  (`dev-kit-sessions handoff save`) is moved by a custom compact in the same session, a resume with `/clear`
  and then the handoff prompt, so no phone push; if that fails, a fresh session of the same name loads it (when:
  the feature above; HANDOFF-CLEAR, or HANDOFF-FALLBACK and HANDOFF, in the log; a move still running after 10
  minutes is stopped as HANDOFF-TIMEOUT and the old lead comes back by HEAL). A task session that saved a handoff
  (`handoff save --session <id>`) is moved the same way as a plain background job, no 30-second warning: stop, `/clear`,
  stop, resume with `/continue-work-in-another-context load <file>`, then its registry record takes the new session id
  (MOVE in the log); a failing `/clear` falls back to the load resume alone (MOVE-FALLBACK, nothing is lost).
  A session with only background commands running counts as idle for a move; they outlive it, and the load prompt names
  them. A go that waits 15 minutes is logged once as MOVE-WAITS and told to the lead (`move waits: <name> | <file> | <N> min, <why>`). A move
  that fails (the stop does not finish, the load resume fails, the job does not come back) is MOVE-FAILED: a problem
  that goes to PC Service and, as the event line `move failed: <session name> | <handoff file>`, to the session's lead, which
  starts a fresh session from that handoff. Letters between sessions (`dev-kit-sessions mail`, [Session mailbox](../../docs/features/session-mailbox.md)):
  each round the watcher runs `mail due` for each lead's project and sends each batch it prints as one message to its
  live lead or registry session; once taken, `mail done` closes those letters. A batch whose letters the receiver
  already read itself is dropped (MAIL-READ), one whose receiver moved to a new session id too (MAIL-MOVED); a batch
  not taken is never pushed to the phone, its letters come again. While you talk with a lead (`mail talk`), its
  non-urgent events (finished, limited, fill, limit notices, retro due) wait until the talk ends; gone, stale,
  restart, handoff and move lines go at once. A message counts as delivered once its id shows in the
  target's transcript; until then it is sent again, then pushed to your phone (for PC Service: «PC Service не піднявся -
  запусти його на комп'ютері»). A push also goes once per session when a conversation passes 0.7 of its
  window, and for each dated push another plugin left in `push-queue` of the dev-kit state folder when its time comes (log PUSH-QUEUED, PUSH-EXPIRED, PUSH-PRESSED; not at night, and none of a benefit the owner already pressed;
  [Claude updates news](../../docs/features/claude-updates-news.md)). Every live lead that works, or has a working Manager, gets a `ЛІМІТ:` line at each limit threshold, and the leads told get one more when that limit resets; a lead that was not live then gets the last notice, or the reset line, once it is, and an idle one with its next wake (the reset line at once when it got the weekly 90% or has an open Manager; [An idle lead is not woken](../../docs/features/wind-down-at-weekly-limit.md)) (log LIMIT-NOTICE, LIMIT-BACK, LIMIT-NOTICE-LATE, LIMIT-BACK-LATE; mark `limit-notices.json`; thresholds: [Wind down work near a usage limit](../../docs/features/wind-down-at-weekly-limit.md), «Thresholds»). The watcher cannot push by itself (a fresh session's push is refused: `plugins/dev-kit/claude-facts.md`,
  "A push from a fresh session is refused"), so every push is a message asking a relay session to push it: a live lead that is not paused first (an idle one first),
  then PC Service (also when the lead's send failed), then a paused lead. PC Service's own session is listed by `claude agents` under a system name, not "PC Service", so the
  watcher finds it as the session in the home folder (of several, the one kept in `service-session.json`, else the one the PC Service server started) and sends to that name. Its
  messages go in default mode, since its session holds a message from a bypassPermissions sender. It logs each live session's size every 10 minutes (log WAKE, WAKE-SENT, WAKE-TAKEN,
  WAKE-FAILED, WAKE-FALLBACK, WAKE-FALLBACK-NONE, PUSH-SIZE, SIZE, LIMIT-NOTICE, LIMIT-BACK, LIMIT-NOTICE-LATE, LIMIT-BACK-LATE, and for a session stopped on a Claude error ERROR-STOP, ERROR-RESUME, ERROR-RESUME-FAILED, ERROR-PUSH, ERROR-END, PUSH-DROPPED ([the rule](../../docs/features/start-leads-at-logon-and-heal-them.md)); every WAKE* line, HANDOFF-ASKED and HANDOFF-WAIT end with
  ` [<session id>]` of the session the message goes to when it is known). Its files in `~/.claude/pc-kit`: `wake-pending.json`,
  `wake-state.json`, `size-state.json`, `limit-notices.json`.
- It also writes live records for the one store of records (`dev-kit-records`): one JSON line each to `~/.claude/records/live.jsonl`
  (env `RECORDS_DIR` moves the folder; a test run with its own state folder writes nothing there): `wake_state`, `wake_pending`, `agent_state`,
  `agent_id_flip`, `decision` (a wait, skip or hold with its reason) and `send_usage` (the cost of each one-shot send, never its text; `send-lib.ps1`,
  `records-lib.ps1`). At the end of a round, at most every 5 minutes (every round while `servers.log` is within 10% of its 1 MB rotation), it runs
  `records.py import` of dev-kit, stopped after 60 s; a failure is one WARN and never breaks the round.
- A lead row in `servers.psd1` may set `Prompt`, `Model` and `Effort` (defaults: `/dev-kit:project-lead`,
  Opus, medium); a throwaway test lead uses a cheap model this way.

## The PC's memory

What it does for you: [Share the PC's memory between projects](../../docs/features/share-pc-memory-between-projects.md).

- The command `pc-memory` (`scripts/pc_memory.py`; its head lists every subcommand and exit code) fills dev-kit's slot `pc-memory`. Leads start sessions with
  `pc-memory session`; `scripts/start-session.ps1`, the Watcher and dev-kit's docs session ask it too. A project's own start
  script calls `pc_memory.py program` right before it starts a heavy program and `use` on each command that uses it. A raw
  `claude --bg` is caught by the hook `hooks/raw-session-start.py`.
- A project declares its programs in the section `## memory` of its profile ([format](../../docs/tech/project-profile.md)).
- The Watcher runs `pc_memory.py serve` each round in the background, with its own `-MinFreeMB` (1536 MB kept free; 0 turns the check off), and
  sends the push the script leaves (PUSH-QUEUED memory-<id>), first to a lead with a warm cache, else to the row marked `MemoryPush` in `scripts/servers.psd1`.
- `serve` keeps `pc_memory.py guard` running: a small process that looks at the free memory every second and takes back untouched memory below `LOW_MB` (log TRIMMED in
  `memory.log`; its start and end: GUARD). It ends when its code changes, or 25 minutes after the Watcher's last round. Off with `-MinFreeMB 0`.
- What a new session counts as, and for how long: `NEW_SESSION_MB` and `NEW_SESSION_SEC` in `scripts/pc_memory.py`.
- State in `~/.claude/pc-kit/memory`: `state.json` (the queue, promised memory, programs, asks), `uses.jsonl` (one line per ended run of a
  program: who started it, why, its peak), `memory.log`. `pc-memory status` prints the queue.

## Start at logon

Put a shortcut "pc-kit - project servers" in the Windows Startup folder (`shell:startup`) with the target:

    powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "<repo>/plugins/pc-kit/scripts/start-servers.ps1"

`<repo>` is this repository's folder. `scripts/stop-servers.ps1` stops everything gracefully (it refuses while
a session is busy, `-Force` overrides, `-CheckOnly` only lists).

## Commands for the phone flow

The steps of a day with a project lead (Lead) from the phone and the rules behind them are in the epic
[Run all projects from the phone](../../docs/epics/run-all-projects-from-the-phone.md) and the feature
[Hand work to the project lead](../../docs/features/hand-work-to-the-project-lead.md). The commands:

- Status page (not offered by PC Service any more; kept for a later remote client): `python -X utf8 scripts/status-page.py` writes `~/.claude/pc-kit/status.html` (`--out` for another file).
- All desktop-app sessions of all projects: `python -X utf8 scripts/list-sessions.py`.
- After a dev-kit plugin update the watcher restarts each Lead by itself (when: [Start leads at logon and heal them](../../docs/features/start-leads-at-logon-and-heal-them.md)); to hurry it, run `scripts/restart-leads.ps1 -Ask`. By hand: `scripts/restart-leads.ps1`, or `scripts/stop-servers.ps1` (graceful stop) and then `scripts/start-servers.ps1`, or restart Windows.
