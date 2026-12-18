# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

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
- [ ] Run a 20-call batch of the catalogue judge in Zhratva with the hook on and count the failed shell calls, the live half of the check that the refusals cut the failures; needs a Zhratva run.
  [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (tested only by replay, 2026-12-10).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] Check live that a button question answered from the phone shows its count in the session title and clears it after
  the answer.
  [Session titles show state](docs/features/session-titles-show-state.md)
- [ ] From 2026-12-19: drop the old `pult` forms kept for old messages and logs. Marked places: grep «remove after
  2026-12-19» (`records/serverlog.py`, `watch-servers.ps1`, `test_records_sources.py`). Unmarked: the `pult` set alias
  in rules-kit `subscriptions.py` (`SET_ALIASES`), the `~/.claude/pult` fallbacks in agent-kit `owner-scripts.py`
  (`old_ledger_paths`), dev-kit `records/sources.py` (`watcher_path`), pc-kit `state-lib.ps1` and `status-page.py`
  (`DEFAULT_OUT`), the one-off scripts of finished moves `plugins/pc-kit/scripts/move-from-pult.ps1` and
  `tools/enable-rules-spend-kit.py` with its test, and the `Pult server watcher:` event form in pc-kit `rules/hub.md` (three places).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check in Zhratva, on a few helper waits in sessions started with dev-kit 0.1.295 or later, that the stated time is
  within about 2 times of the real one ([plans/wait-estimates.md](plans/wait-estimates.md), point 5). On 2026-12-18 shell
  waits were, helper waits were said 2-16 times too long: they got no hint (fixed in 0.1.295).
- [ ] Check the mailbox live: a ГОТОВО sent while the owner talks with the Lead gives only the one line «**Злито:**» in the
  Lead's chat while the talk is still on (the merge within about a minute is seen: 10-13 s, three cases). Watch three open doubts: the talk window follows only the first reply after the owner's last
  message (a later reply on an event opens none); when `mail send` fails on an unreadable session list, the hook still
  refuses a SendMessage of ГОТОВО, ЧЕКАЮ or ПРОДОВЖУЮ; one watcher test run once failed on two mail tests, cause unknown.
  [Session mailbox](docs/features/session-mailbox.md)
- [ ] Watch the first real runs of `rules-kit pick` and `sweep`: do the counts pick the right sessions
  (`sweep` ran on 2026-12-16, 17 and 18; `pick` was skipped each time).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] The retro watches the silent Lead event turns for misses and false catches until 2026-12-27.
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Defect: a phone push came when the Lead started a Manager without `--remote-control` (seen once, 2026-12-05; four
  test sessions gave none, cause unknown). The owner reports it himself if it repeats: do not ask him.
  [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check live that a session changes its kind (Discuss to Design or back): the new chat picks up the talk and the old
  one ends with its link. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live that «Беру айтем» comes before the fix in a «Design:» session started after dev-kit 0.1.296, and that the
  reminder brings no extra message while an item is tuned. [Design a screen](docs/features/design-a-screen.md)
- [ ] Defect: the retro counts every problem at a tool-only place (any Bash refusal) as a return of a fixed item, so working fixes read "not better" (`plugins/rules-kit/scripts/fixes.py`, return count).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: repeated headless browser steps of testers are logged as "repeated call" problems (`plugins/rules-kit/scripts/packets.py`, next to the background exclusion).
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: helper runs that differ only by a number word ("batch one", "batch two") are counted as redone work (`plugins/spend-kit/scripts/signals.py` compares digits only).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live in the next «Design:» session (dev-kit 0.1.297 or later): after a second place gets a slider, `hidden` in
  the state file holds the first place's keys, the popup no longer shows them and their values still work.
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live in the next «Discuss:» session (dev-kit 0.1.299 or later) whose closing check finds an open point on the
  rules or the owner's own work: the owner is asked about it. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Split `tools/tests/test_watch_servers_wake.py`: it runs 481 s of the 600 s allowed (2026-12-18).
  [Wind down work near a usage limit](docs/features/wind-down-at-weekly-limit.md)
- [ ] Defect: `dev-kit-self-push mark` with a Cyrillic session name ends with a UnicodeEncodeError after it set the mark
  (`plugins/dev-kit/scripts/self_push.py`, the print in `main`; the other commands of the plugin set UTF-8 output).
  [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check live (dev-kit 0.1.303): a talk session that showed a result and asks nothing has «(1)» in its title; one that
  waits for another session has «(Z)» and sends no reminder ([plans/discuss-verdict-mark.md](plans/discuss-verdict-mark.md)).
  [Session titles show state](docs/features/session-titles-show-state.md)
