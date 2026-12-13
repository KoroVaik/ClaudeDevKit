# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Check live the first idle move of PC Service (it schedules `/clear` and the load line by `send_later`): the phone entry «RosPC korov» stays and PC Service answers after it (plans/pc-service-idle-move.md).
  Result 2026-12-13: failed - the `send_later` `/clear` arrived as plain text, the context was not cleared; PC Service's idle move is off as a stopgap until a route is found. [Catch wasted work](docs/features/catch-wasted-work.md)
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
- [ ] Defect: the retro's talk check pairs an owner question with a later event reply (a wake marked `isMeta` opens no turn, `parts.py:158`) and misses «якому» in `talk.py:97`; under `plugins/rules-kit/scripts/`.
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Rules organisation leftovers (code, not rule text): dev-kit scripts still call rules-kit, spend-kit and pc-kit by name (`sessions.py`, `records/`); add-on to add-on links (rules-kit <-> spend-kit, pc-kit -> web-kit/unity-kit); the web-kit entry of `migrations.md`; add-on pointers inside `claude-facts.md` entries.
  [plans/rules-org-talk.md](plans/rules-org-talk.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (plans/compact-too-slow.md; tested only by replay, 2026-12-10).
- [ ] Not checked: over-cap replies of «Discuss:» sessions (60f646c0 L247) may get no word-caps hint (`plugins/agent-kit/hooks/word-caps.py`).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
