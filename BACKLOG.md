# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [x] Check live: a real batch delivered to a Lead by the watcher, and how often the owner's typing is caught as a talk.
  [Session mailbox](docs/features/session-mailbox.md)
- [x] Defect: the watcher's wake of L: ClaudeDevKit failed 27 times («No agent named 'ClaudeDevKit' is reachable», servers.log 2026-12-09), so letters waited 14-44 min; suspected the one-shot sender drops the «L: » prefix (`watch-servers.ps1:227`), not checked.
  [Session mailbox](docs/features/session-mailbox.md)
- [x] Check whether PC Service (a Remote Control server session, not a `--bg` job) can move by a custom compact without
  losing the phone link; until then PC Service is not moved (Lead, 2026-11-27). [Catch wasted work](docs/features/catch-wasted-work.md)
  Result 2026-12-11: `/clear` then the handoff load line, typed in a Remote Control server session from the phone, keep the same phone entry and clear the context; the watcher's `--bg --resume` move cannot do it (plans/pc-service-compact.md).
- [ ] Check live the first idle move of PC Service (it schedules `/clear` and the load line by `send_later`): the phone entry «RosPC korov» stays and PC Service answers after it (plans/pc-service-idle-move.md).
  Result 2026-12-13: failed - the `send_later` `/clear` arrived as plain text, the context was not cleared; PC Service's idle move is off as a stopgap until a route is found. [Catch wasted work](docs/features/catch-wasted-work.md)
- [x] Check that the idle move's handoff turn ends before the cache expires at 60 minutes: all 6 real idle moves in servers.log ended 52-57 min after the last turn (plans/idle-move-timing.md).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [x] A script language writing the file (`python -c "open(...)"`) is not refused, and such a file is not recorded: now refused like a shell write (plans/script-write-python.md).
  [Clean up scripts made for the owner](docs/features/clean-up-scripts-made-for-the-owner.md)
- [ ] Check the built-screen review by replaying the Prishch review prompt (needs a Unity run there; not tested live).
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live that archiving a real retired task session removes it from the phone list (only the read was tried).
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check a real relay from PC Service to a Lead (`ДОРУЧЕННЯ`), not tested live.
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [x] Defect: the Console names the Zhratva key «Zhratva test Expired» while the log names it «Zhratva test», so reconcile shows «not logged» and «not in Console» for one key (30d to 2026-12-06: Console $95.08, log $64.14, about $31 not logged); `plugins/spend-kit/scripts/api_client.py` reconcile and the key name the Zhratva client logs.
- [x] Defect: the Console key «Factorio» spent $0.95 in 30d to 2026-12-12 with no line in the spend log; find which project calls the API with it around the logging client (`plugins/spend-kit/scripts/api_client.py`).
  Checked 2026-12-13: no repository on this PC uses the key; the only match is the Factorio mod ai-player-v3 (installed 2026-12-08 for the TEXAS multiplayer server), whose settings offer an `anthropic` provider through an outside bridge program. Its local settings hold no Anthropic key and no bridge runs here, so the bridge is likely on the TEXAS server or set up by the session «Factorio сервер з'єднання» (не перевірено). It is not a project's code, so it cannot log; Owner 2026-12-13: keep the key; it is a known source outside the logging client (about 1 USD a month).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Zhratva lists its whole-store court commands in its profile's `## long commands`; needs the owner's yes to a migration entry or a Zhratva task.
  [Run long commands in the background](docs/features/run-long-commands-in-the-background.md)
- [ ] Check a real PC reboot: the watcher brings the task sessions back (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check a real limit stop: the stopped session goes on by itself after the reset (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] The owner's one look at the session list of the Claude desktop app: the Lead names (`L: <project>`).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Whether Claude Code's check also holds a non-recursive `rm "$f"` or a PowerShell `Remove-Item -Recurse $x` is not checked; the hook lets both pass.
  [Stop an rm the safety check holds](docs/features/stop-an-rm-the-safety-check-holds.md)
- [ ] Whether Claude Code's check also holds a non-recursive `rmdir "$d"`, and such rm text only in a heredoc body or a `grep` pattern, is not checked; the hook refuses them, which costs only a rewrite.
  [Stop an rm the safety check holds](docs/features/stop-an-rm-the-safety-check-holds.md)
- [ ] Run a 20-call batch of the catalogue judge in Zhratva with the hook on and count the failed shell calls, the live half of the check that the refusals cut the failures; needs a Zhratva run.
  [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
  [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
- [x] Defect: `long-commands.py:34` still asks for a time limit «inside the command», which leads to the refused `timeout` utility; `plugins/dev-kit/hooks/long-commands.py`.
  [Run long commands in the background](docs/features/run-long-commands-in-the-background.md)
- [x] Defect: the `timeout` ban also refuses the word inside a quoted string (Job a102517b); `plugins/agent-kit/hooks/windows-traps.py` (`powershell_trap`).
  [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
  [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
- [ ] Defect: the retro's talk check pairs an owner question with a later event reply (a wake marked `isMeta` opens no turn, `parts.py:158`) and misses «якому» in `talk.py:97`; under `plugins/rules-kit/scripts/`.
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [x] Defect: the retro scan reads a sent mail as empty (`retro.py:2489`), counts `update_plan` advance calls as repeats (`retro.py:1459`) and flags questions with a question word inside as yes/no (`talk.py:154`); all under `plugins/rules-kit/scripts/`.
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [x] Defect: a scheduled session is sent to the mailbox, which refuses its `ДОРУЧЕННЯ`; `plugins/dev-kit/messages.md:38`, `plugins/dev-kit/scripts/sessions.py:2204`.
  [Session mailbox](docs/features/session-mailbox.md)
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Rules organisation leftovers (code, not rule text): dev-kit scripts still call rules-kit, spend-kit and pc-kit by name (`sessions.py`, `records/`); add-on to add-on links (rules-kit <-> spend-kit, pc-kit -> web-kit/unity-kit); the web-kit entry of `migrations.md`; add-on pointers inside `claude-facts.md` entries.
  [plans/rules-org-talk.md](plans/rules-org-talk.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (plans/compact-too-slow.md; tested only by replay, 2026-12-10).
- [x] Defect: `dev-kit-sessions archive` archives only the stored Remote Control id; a session whose id changed (respawn) leaves an old entry on the phone, and a `claude remote-control` test server a Manager starts is never archived (2026-12-11: «Interaction: Проба PC Service з телефона», «Проба PC Service» stayed in the phone list; archived by hand; «Проба PC Service» was still active after that hand archive, and the Lead's own move at 00:58 left its old «L: ClaudeDevKit» entry active beside the new one, both archived by the Lead at 01:00). `plugins/dev-kit/scripts/sessions.py` cmd_archive.

- [x] Defect: two wake tests expect `dev-kit-sessions handoff save --project ...` while the watcher writes `dev-kit-sessions --project ... handoff save`; `tools/tests/test_watch_servers_wake.py:543` and `:655`.

- [x] Defect: the retro scan takes a chained or piped command's output as the sent letter (`mail_letter`, `plugins/rules-kit/scripts/retro.py`; L: ClaudeDevKit 7253db7f L1467, d1ffad81 L736).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [x] Defect: a handoff skill part runs to the end of the session, so its findings name the wrong skill; end it at the next owner message (`plugins/rules-kit/scripts/parts.py:19-22`).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [x] Defect: a plain Lead resume with no handoff and no restart re-sends `/dev-kit:project-lead` (`plugins/pc-kit/scripts/resume-lib.ps1:126, 133-136`); check first that `lead-reply-form.py` and spend attribution still know the Lead.
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Not checked: over-cap replies of «Discuss:» sessions (60f646c0 L247) may get no word-caps hint (`plugins/agent-kit/hooks/word-caps.py`).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [x] New helper `dev-kit:second-opinion`: on the owner's phrase «Друга думка» (or «Друга думка х3» for several) the
  session launches it on the current question with the files it touches; it forms its own view first, then compares
  with the session's proposal and returns the ideas worth taking; the session merges them. No separate skill: one rule
  line for the trigger. Owner, 2026-12-13 («Okay»): he often asks for such a checker by hand.
  [Work through a project lead](docs/epics/work-through-a-project-lead.md)
