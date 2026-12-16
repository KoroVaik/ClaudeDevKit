# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Watch PC Service's first built-in auto compact (`compact_boundary` with `"trigger":"auto"` in its transcript) and that the phone entry stays; its idle move is removed (plans/pc-service-idle-move.md).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check the built-screen review by replaying the Prishch review prompt (needs a Unity run there; not tested live).
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live that archiving a real retired task session removes it from the phone list (only the read was tried).
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [x] Check a real relay from PC Service to a Lead (`ДОРУЧЕННЯ`): 2026-12-13 two relays reached L: ClaudeDevKit and were acted on.
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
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
- [ ] Rules organisation leftovers (code, not rule text): dev-kit scripts still call rules-kit, spend-kit and pc-kit by name (`sessions.py`, `records/`); add-on to add-on links (rules-kit <-> spend-kit, pc-kit -> web-kit/unity-kit); the web-kit entry of `migrations.md`; add-on pointers inside `claude-facts.md` entries.
  [plans/rules-org-talk.md](plans/rules-org-talk.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (plans/compact-too-slow.md; tested only by replay, 2026-12-10).
- [ ] Defect: the over-cap hint often never reaches the session; likely cause, not verified: `plugins/agent-kit/hooks/word-caps.py:283` reads the transcript at Stop before the last reply is written (`mistake-form.py` takes `last_assistant_message`).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: the talk scan counts bold or italic title lines (`**Питання:** (14:18)`, `*Lead*`) as sentences, so a 4-sentence reply reads as 6 (`plugins/rules-kit/scripts/talk.py:151-154`; `agent-kit/hooks/word-caps.py:30` already skips them).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: the talk yes-no check flags good replies: the «Відповідь:» label hides the yes or no, «яких», «скіки» and «як же» are not read as questions (`plugins/rules-kit/scripts/talk.py:96-100,200`).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: duplicate work counts daily runs and reads of shared rule docs as repeats (`plugins/spend-kit/scripts/signals.py:483-489`).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Defect: the retro check output lists the same sessions under every item, about 2000 lines for 48 sessions (`plugins/rules-kit/scripts/retro_items.py:476`).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: a watcher move ask stays pending after the owner writes in that session again, so the session is moved mid-talk (Zhratva, «Discuss: Картка нового типу страви», 2026-12-15: asked 13:38 UTC, owner wrote 13:40-14:15, moved 14:26). The ask must lapse once the owner writes after it (`plugins/pc-kit/scripts/watch-servers.ps1`, MoveAsked, `Test-MoveAskDue` ~2169).
  [Catch wasted work](docs/features/catch-wasted-work.md)
