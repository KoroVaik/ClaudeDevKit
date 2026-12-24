# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Check the built-screen review by replaying the Prishch review prompt (needs a Unity run there; not tested live).
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Zhratva lists its whole-store court commands in its profile's `## long commands`; needs the owner's yes to a migration entry or a Zhratva task.
  [Run long commands in the background](docs/features/run-long-commands-in-the-background.md)
- [ ] Check after a PC break of more than 4 hours: the owner writes in the old PC Service talk, it answers, the empty entry leaves the phone list, and an archived one does not come back (not tested live).
- [ ] Check a real PC reboot: the watcher brings the task sessions back (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check a real limit stop: the stopped session goes on by itself after the reset (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Run a 20-call batch of the catalogue judge in Zhratva with the hook on and count the failed shell calls, the live half of the check that the refusals cut the failures; needs a Zhratva run.
  [Stop the known Windows shell traps](docs/features/stop-the-known-windows-shell-traps.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (tested only by replay, 2026-12-10).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Check live that a button question answered from the phone shows its count in the session title and clears it after
  the answer.
  [Session titles show open questions](docs/features/session-titles-show-state.md)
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
- [ ] Check live in the next «Design:» session (dev-kit 0.1.297 or later): after a second place gets a slider, `hidden` in
  the state file holds the first place's keys, the popup no longer shows them and their values still work.
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live in the next «Discuss:» session (dev-kit 0.1.299 or later) whose closing check finds an open point on the
  rules or the owner's own work: the owner is asked about it. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live (dev-kit 0.1.303): a talk session that showed a result and asks nothing has «(1)» in its title; one that
  waits for another session has «(Z)» and sends no reminder ([plans/discuss-verdict-mark.md](plans/discuss-verdict-mark.md)).
  [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Check live from 2026-12-22 (pc-kit 0.1.98): read the ERROR-STOP, ERROR-PUSH and PUSH-DROPPED lines in `servers.log`; a real stop on a
  Claude error got one message, then at most one push ([plans/discuss-pc-service-compact.md](plans/discuss-pc-service-compact.md)).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] After an automatic compact the new session does not start by itself: it waits for the owner's first message, then loads
  the handoff file and answers; also find why the retro saw no problem in it and have it look
  more at automatic actions (owner, 2026-12-20; not now)
  ([plans/compact-waits-for-owner.md](plans/compact-waits-for-owner.md)).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Think over how the custom compact is organised: the session or its kind names what matters and what is secondary
  (owner, 2026-12-22, an idea: nothing is built before he agrees) ([plans/compact-by-session-kind.md](plans/compact-by-session-kind.md)).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live after the next logon with pc-kit 0.1.101 or later: a lead brought back by `claude respawn` is seen in the
  phone app and runs no turn; if it is not seen, the return goes back to the old way.
  [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Check live at the owner's next «вимкни все»: `dev-kit-autostart check` names no turn, ScheduleWakeup is held, and held
  messages show when the first turn after the stop is not the owner's.
  [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Check live: a real benefit or rumour push reaches the phone through the Watcher (the first weekly one is due on Sunday 2026-12-27, 12:00),
  and one help center article does not bring several pushes the owner finds needless (Holiday 2026 would have brought 3-4).
  [Claude updates news](docs/features/claude-updates-news.md)
- [ ] Check what `claude respawn` does to a session that is listed without a pid but still runs (a scheduled wake brings
  such a session back). [Schedule wakes for project sessions](docs/features/scheduled-wakes.md)
- [ ] Defect: the stored active time of a task counts a server left running in the background as work, while every clock
  should count the Manager's own work only, so the median estimate and the misses the retro sees come out too long; the
  view `active_spans` in `plugins/dev-kit/scripts/records/views.sql`.
  [Time left on each running task](docs/features/task-time-left.md)
- [ ] Defect: the weekly API credit check tells the Lead to record every `not logged` key as a defect, with no exception for
  the known key «Factorio»; `plugins/spend-kit/skills/spend/SKILL.md`, the weekly check.
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Check at the next week that reaches 98% of the weekly limit: the 2% left is enough for the owner's urgent requests.
  [Wind down at the weekly limit](docs/features/wind-down-at-weekly-limit.md)
- [ ] Defect: the word cap hook counts each sentence of a list item apart, so an item of two 15-word sentences passes; the
  rule is one sentence of at most 15 words per item, so it should count the whole item; `plugins/agent-kit/hooks/word-caps.py`.
  [Keep replies within the word caps](docs/features/keep-replies-within-the-word-caps.md)
- [ ] Check live: a session PC Service starts with `start-session.ps1` is pinned at once and still open after 8 h of waiting.
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live: the next weekly retro offer opens a report with the changes the offer named, not «Змін немає».
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check live: the start hook itself starts a docs run after a code change and starts none in an unchanged project, and the
  next scope names 5 other old docs. [Tidy the docs once a week](docs/features/tidy-the-docs-once-a-week.md)
- [ ] Check live: after the owner's answer in words the title shows `>` at once; after a reply of only a launch line it stays `>`
  while the helper runs, then the number returns. [Session titles show state](docs/features/session-titles-show-state.md)
