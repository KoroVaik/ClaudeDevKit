# Names that say what each part is: the watcher is not Pult

Status: talk done 2026-12-05, owner approved the plan; waits for a builder Manager.

Source: BACKLOG.md entry «Names that say what each part is: the watcher is not Pult».

Owner's words (2026-12-04, «Discuss: Скринька для повідомлень між сесіями»): «Мені не подобається, що пульт в
черговий раз фігурує як якийсь суперменеджер, а не точка доступу для телефону», «чому ти його називаєш пультом,
якщо це наглядач або watchdog», «заведи backlog item на те, щоб зробити адекватний неймінг».
Owner, 2026-12-05, to the Lead: «Давай обговоримо спочатку ці назви пульта.»

Success criterion: the owner approves a list of new names (the watcher script, its logs and event lines, any other
`pult` part that is not the phone hub) and whether the watcher moves out of the `pult` plugin; written in the
«Owner's approval» section below, detailed enough for a Manager to rename everything with no further questions.

Cheapest first look: `rg -n "Pult (server )?watcher"` over the repo lists every place that names the watcher «Pult».

## Agreed in the talk (before the final yes)

- 2026-12-05, scope grows from names to Pult's job: Pult becomes only the emergency entry from the phone for
  when a project's Lead is down. Owner: «Я хочу взагалі щоб пультом була сесія сервера через яку можна робити
  аварійні запити коли лід якогось проекта зламався», «мені не подобається, що там стільки відповідальностей у
  пульта. Я ним майже не користуюсь», «Так, давай тоді чистити цей список від того, що може робити самі лід сесії.»
- Pult's current jobs (`plugins/pult/rules/hub.md`): status of all projects; phone push relay for watcher give-ups
  (Pult when live, else a live lead: `plugins/pult/README.md`); lead-restart log; propose and apply fixes for a
  server or stuck session; pass owner requests to a live lead; write to a session on the owner's ask; start a
  session in a project whose lead is down; write a project's hard bans; start or stop servers and leads.
  Each is being sorted: stays in Pult, moves to the Leads, or is dropped.
- Pult's job, in the owner's words: emergencies a Lead cannot handle, or something wrong on the PC as a whole
  («аварійні ситуації якісь, які лід не може захендлити. Або це щось в загальному на компі сталося»).
- Phone push relay: a live Lead relays the watcher's pushes first; Pult relays only when no Lead is live
  (owner: «Так»).
- Pult keeps its emergency jobs: propose and, after the owner's yes, apply a fix for a server or a stuck session;
  start a session in a project whose Lead is down; write a project's hard bans so its Lead can start; start or
  stop servers and Leads after the owner's yes (owner: «Так»).
- «статус» of all projects is removed from Pult; the owner asks each project's Lead (owner: «Так»).
- Pult keeps writing to a Lead or another session when the owner asks it to (passing a request, his answer to a
  session's question): owner «Так, коли я попрошу, тоді напише». Nothing removed here.
- The lead-restart log after a plugin update is removed from Pult; a failed restart still comes as a push
  (owner: «Так»).
- The watcher is named «Watcher» in logs, event lines, code and docs (no «Pult» before it), «наглядач» in
  Ukrainian chat; e.g. the event line becomes `[EVT-<id>] Watcher: ...` (owner: «Okay»).
- The plugin `pult` is renamed `pc-kit` (owner on «Плагін пульта, також назва якась дивна», then «Так» to
  «pc-kit»): it mostly holds the machinery of this PC (logon start, the watcher, start and stop of sessions); the
  watcher stays in it, under its new name.

## Owner's approval

Approved by the owner 2026-12-05 («Так» to the short plan in «Discuss: Назви частин Pult»).

What the owner gets: «Pult» means only the phone emergency session; the rest of the machinery has names that say
what it is.

1. Pult's job (rewrite `plugins/pult/rules/hub.md`, the plugin README, `plugins/dev-kit/claude-facts.md` and the
   Lead skill where they describe the hub):
   - Pult is the emergency entry from the phone: a problem a Lead cannot handle (the Lead is down, will not start),
     or something wrong on the PC as a whole.
   - Kept: propose and, after the owner's yes, apply a fix for a server or a stuck session; start a session in a
     project whose Lead is down (`start-session.ps1`, after the owner's yes); write a project's hard bans so its
     Lead can start (as now); start or stop servers and Leads after the owner's yes; write to a Lead or any session
     when the owner asks (passing a request, his answer to a session's question).
   - Removed: the «статус» answer over all projects (the owner asks each project's Lead; the Lead skill keeps its
     own status); showing the lead-restart log after a plugin update: delete hub.md "Restart leads for a plugin
     update" (the watcher keeps logging RESTART-LEAD lines; RESTART-LEAD-FAILED and RESTART-LEAD-TIMEOUT stay in
     the pushed kinds, hub.md "Phone push"). `status-page.py` stays in the plugin (the backlog idea «Pult: own
     remote client for agents» builds on it) but Pult no longer offers it; the cross-project spend and limits view
     leaves Pult with «статус».
   - Phone push relay: the watcher asks a live Lead to push first, picked as today's fallback already picks one
     (any live Lead, an idle one first, not only the project's own; `watch-servers.ps1:234-236`, the phone relay); Pult relays only when no Lead is live or the Lead's send fails. Today the order
     is the reverse. Pushed kinds stay as now.
   - `send-to-lead.ps1` and the `hub-rules.py` hook stay as they are; only hub.md's text changes.
   - The session stays named «Pult» (servers.psd1 entry, prefix, the push «Pult не піднявся» stays: that is the hub).
2. The watcher's name: «Watcher» in code, logs, event lines, docs; «наглядач» in Ukrainian chat. Never «Pult
   watcher» / «Pult server watcher».
   - Event line `[EVT-<id>] Pult server watcher: ...` becomes `[EVT-<id>] Watcher: ...` (`watch-servers.ps1:43`
     and the other `Pult server watcher` strings there); update every parser and test: dev-kit
     `hooks/message-form.py`, `scripts/sessions.py`, `scripts/session_mailbox.py`, spend-kit `limit_notices.py`,
     `statusline.py`, rules-kit `retro.py`, `folder_naming.py`, `tools/tests/test_watch_servers_*.py`,
     `test_sessions.py`, `test_limit_notices.py`. Parsers accept the old line too until 2026-12-19 (sessions
     still hold old messages), then a cleanup removes the old form; note that cleanup in PROGRESS.md.
   - Record source `pult-watcher` becomes `watcher` (`send-lib.ps1:4,26`, `watch-servers.ps1`); queries of the
     records store read both values (old rows keep the old one).
   - Text: `project-lead/SKILL.md` (13 places), `manager/SKILL.md`, `messages.md`, `claude-facts.md`,
     `docs/tech/project-lead.md`, `docs/tech/map.md`, `record-store.md`, `hooks.md`, `docs/features`
     (lead-keeps-running, session-mailbox, fix-agent-problems-in-the-retro), BACKLOG.md. Plans already done keep
     their history.
3. The plugin `pult` becomes `pc-kit`:
   - Folder `plugins/pult` -> `plugins/pc-kit`, `plugin.json` name and description (describe the PC machinery and the
     phone emergency session), marketplace entry, `releases.json`, root README and PROGRESS.md plugin lines, the
     rules-kit subscription «set pult» and `sessions.py --set pult`, every `{PLUGIN}`-style path to `plugins/pult`.
   - The owner's settings: `pult@korov-dev` -> `pc-kit@korov-dev` in the user settings; done by the builder, with
     the old plugin disabled only after the new one loads.
   - State folder `~/.claude/pult/` -> `~/.claude/pc-kit/` (logs, hold file, json state, status page, owner-scripts
     state); scripts move it once on the first run so no state is lost.
   - Startup shortcut «Pult - project servers» -> «pc-kit - project servers», pointing at the new script path.
   - The release needs the Leads restarted on the new plugin (the usual restart after a plugin release); the
     builder checks no session is busy first.

## Build (M: Pult cut, 2026-12-05)

Spend: ~1.5% of the weekly limit, estimate; API: 0 USD (both builds together).

How the parts fit:
- `git mv plugins/pult plugins/pc-kit` first (Lead's yes asked), then every part edits the new paths.
- Event line: the watcher writes `[EVT-<id>] Watcher: ...`; every parser accepts it and the old
  `Pult server watcher:` / `Pult watcher:` forms until 2026-12-19 (cleanup noted in PROGRESS.md).
- State folder: one helper per language returns `~/.claude/pc-kit`; when `~/.claude/pult` exists and the new one
  does not, it renames the old one first (a rename that fails, e.g. a file held open, is retried at the next call; the
  old folder is then still read). Python readers of the state fall back to the old folder while the new one is missing.
- Record source `watcher` (old rows keep `pult-watcher`; record queries match both).
- rules-kit set `pult` becomes `pc-kit`; a problem filed with `--set pult` is taken as `pc-kit`.
- Push relay: a live Lead first (idle first, not ready, not the session that missed it), Pult only when no Lead is
  live or the Lead's send for that item failed or was not taken within the confirm window.
- Change-over, in this order: (1) before the merge the Lead runs `plugins/pc-kit/scripts/move-from-pult.ps1 -Prepare`
  from this branch's worktree: it writes `~/.claude/pult/hold` (a text the old watcher never takes as stale), so the old
  watcher does no heal, move or restart while the merge replaces its files; (2) the merge; (3) right after it, the full
  run of `move-from-pult.ps1` from the main checkout: a busy check of the old hub session (stops with nothing changed,
  unless `-Force`), installs `pc-kit@korov-dev`, checks it loaded, then disables `pult@korov-dev`; stops the old watcher
  (command line under `plugins\pult\scripts`), moves the state folder (the hold moves with it), replaces the Startup
  shortcut, stops the old `Pult` server gracefully (Ctrl-C helper of `stop-servers.ps1`), runs `start-servers.ps1` of
  pc-kit (starts the new watcher and PC Service, removes the hold; leads already live are left as they are). Running Leads move by the dev-kit release marked
  clean: the new watcher restarts each with a handoff and `/clear` at its usual time.

Parts: code of the watcher and PowerShell scripts + change-over script (dev-kit:coder, opus); Python readers, parsers,
rules-kit set and their tests (dev-kit:coder, opus); hub.md and Pult text (dev-kit:coder, opus); text renames across docs
and skills (dev-kit:mechanical-editor, haiku); claude-facts.md (dev-kit:facts-keeper); review (rules-kit:rule-reviewer
and dev-kit:reviewer, sonnet).
