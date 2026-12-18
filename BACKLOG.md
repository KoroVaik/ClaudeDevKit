# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Watch PC Service's first built-in auto compact (`compact_boundary` with `"trigger":"auto"` in its transcript) and that the phone entry stays; its idle move is removed.
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check the built-screen review by replaying the Prishch review prompt (needs a Unity run there; not tested live).
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live that archiving a real retired task session removes it from the phone list (only the read was tried).
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Zhratva lists its whole-store court commands in its profile's `## long commands`; needs the owner's yes to a migration entry or a Zhratva task.
  [Run long commands in the background](docs/features/run-long-commands-in-the-background.md)
- [ ] Check on the owner's phone how a picture stamped by the caption hook looks (the strip with its caption shows; not tested live).
  [Hooks](docs/tech/hooks.md#picture-caption-agent-kit-pretooluse-on-senduserfile)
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
  the owner's later messages verbatim (tested only by replay, 2026-12-10).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live that a session the owner opens himself in the desktop app shows `(M)` in the phone's list, and keeps it.
  [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] Check live that a button question answered from the phone shows its count in the session title and clears it after
  the answer, and how often the title shows `(?)` in real talks (about one free-text answer in four in the replay).
  [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] From 2026-12-19: drop the old `pult` forms kept for old messages and logs. Marked places: grep «remove after
  2026-12-19» (`records/serverlog.py`, `watch-servers.ps1`, `test_records_sources.py`). Unmarked: the `pult` set alias
  in rules-kit `subscriptions.py` (`SET_ALIASES`), the `~/.claude/pult` fallbacks in agent-kit `owner-scripts.py`
  (`old_ledger_paths`), dev-kit `records/sources.py` (`watcher_path`), pc-kit `state-lib.ps1` and `status-page.py`
  (`DEFAULT_OUT`), the one-off scripts of finished moves `plugins/pc-kit/scripts/move-from-pult.ps1` and
  `tools/enable-rules-spend-kit.py` with its test, and the `Pult server watcher:` event form in pc-kit `rules/hub.md` (three places).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check in Zhratva, on a few new waits, that the stated time is within about 2 times of the real one
  ([plans/wait-estimates.md](plans/wait-estimates.md), point 5).
- [ ] Check the mailbox live: a ГОТОВО sent while the owner talks with the Lead is merged within about a minute with one
  line in the Lead's chat. Watch three open doubts: the talk window follows only the first reply after the owner's last
  message (a later reply on an event opens none); when `mail send` fails on an unreadable session list, the hook still
  refuses a SendMessage of ГОТОВО, ЧЕКАЮ or ПРОДОВЖУЮ; one watcher test run once failed on two mail tests, cause unknown.
  [Session mailbox](docs/features/session-mailbox.md)
- [ ] Watch the first real runs of `rules-kit pick` and `sweep`: do the counts pick the right sessions
  (`sweep` ran on 2026-12-16, 17 and 18; `pick` was skipped each time).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: the fill notice of an overfull «Discuss:» session goes to its Lead, which only passes it on (seen 2026-12-10 in
  Job): `watch-servers.ps1` should send it to the session itself, as it does `FILL self` for a lead.
  [Session mailbox](docs/features/session-mailbox.md)
- [ ] Defect: `rules-kit check` counts the problems that came back only for items with status `fixed`; one that returns
  after `worked` is not counted there (`retro_items.py`). [The retro finds patterns](docs/features/retro-finds-patterns.md)
- [ ] The retro watches the silent Lead event turns for misses and false catches until 2026-12-27.
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Defect: a phone push came when the Lead started a Manager without `--remote-control` (seen once, 2026-12-05; four
  test sessions gave none, cause unknown). The owner reports it himself if it repeats: do not ask him.
  [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Hand to L: Zhratva (owner's yes 2026-12-16; its own session lands a web-kit change): saved `web-kit-shot` specs of
  app screens are reused. `browser-checks.md` ("the caller writes the spec") first looks in the profile's spec folder
  (Zhratva: `tools/shots/`), runs or extends the saved spec and saves a new one there; `agents/shot-taker.md` (step 1)
  does the same and reports whether the spec is new or changed. Open points: `web-kit-shot` resolves a relative
  password path from the working folder and has no port placeholder; selectors go stale, so "update", not "trust".
  Test: the next shot of the same screen reuses `tools/shots/admin-review-cards.json` in a few calls.
- [ ] Check that a deny rule with a leading `*` (`Bash(*api.anthropic.com*)`, the same for PowerShell) really blocks a
  call to the API host; the hard bans use a middle `*`.
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] The docs check reads `plugins/dev-kit/messages.md` and `plugins/dev-kit/claude-facts.md`: a `scan` row of the
  profile can name one file, not only a folder.
  [Tidy the docs once a week](docs/features/tidy-the-docs-once-a-week.md)
- [ ] Check live that a session changes its kind (Discuss to Design or back): the new chat picks up the talk and the old
  one ends with its link. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check on a real «Design:» session that each item gives two messages, each with its picture, and that the hook
  sends back no good reply (a session to read: Zhratva, transcript 235505e5).
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check that dev-kit works with an add-on plugin's folder missing: no test does it, the code paths were only read.
  [Map](docs/tech/map.md)
- [ ] Decide the rules-weight experiment: both variants passed about 100 launches (full 124, line 113 on 2026-12-18); in
  every helper type with runs of both, the settings line alone is cheaper with no more turns. The result goes to
  [model choice](docs/findings/model-choice-experiments.md) ([plan](plans/agent-start-rules-weight.md)).
