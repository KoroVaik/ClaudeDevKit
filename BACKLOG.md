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
- [ ] Check on the owner's phone how a picture stamped by the caption hook looks (the strip with its caption shows; not tested live).
  [Captions of pictures](plans/discuss-picture-captions.md)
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
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (plans/compact-too-slow.md; tested only by replay, 2026-12-10).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect, lost data: `message-finds` writes problem kinds `owner_correction` and `needless_message`
  (rules-kit `scripts/retro_messages.py`, `record_events.problem`), which the store's `PROBLEM_KINDS`
  (dev-kit `scripts/records/kinds.py`) refuses.
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect, lost work: `handoff save --session <full id> --go` accepts an id no live session has, and the custom
  compact then never runs (dev-kit `scripts/sessions.py`, only a short id is checked; seen in Job 2026-12-17).
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Defect: the retro's `figure:` line of an item with no linked problems counts all problems of all sessions
  (rules-kit `scripts/fixes.py`, `side`), so unrelated fixes read «not better» and would be reverted.
  [Retro finds patterns](docs/features/retro-finds-patterns.md)
- [ ] Defect: the docs check refuses a commit in a fresh worktree for missing gitignored paths (dev-kit
  `scripts/check_docs.py`, a plain existence check; 9 paths in Zhratva 2026-12-17).
  [Tidy the docs once a week](docs/features/tidy-the-docs-once-a-week.md)
