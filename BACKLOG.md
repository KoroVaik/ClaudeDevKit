# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Retro tasks of 2026-12-24, one Manager for all, right after «M: Ідеї не гаснуть» is merged (both touch the Watcher; owner is not asked):
  revert c5b0985c (revert of agent-kit/shell-traps-doc-never-read); `windows-traps.py` moves a quoted heredoc body into a temporary file by
  itself (refuses only an unquoted one) and the heredoc sentence leaves `hooks/session-line.py:55` (35 wasted commands a day) (item agent-kit/shell-traps-doc-never-read);
  `session_mailbox.py` holds a batch of only ПРОГРЕС letters with no growth until another letter (item dev-kit/progress-letter-wakes-lead);
  the script that prints the `fill:` line sends the save-a-handoff order itself (item dev-kit/fill-order-by-script); `question-reader` returns
  advice with the reason «не знайдено» only with how much was looked at (item global/unchecked-guess).
- [ ] Check at the next week that reaches 98% of the weekly limit: the 2% left is enough for the owner's urgent requests.
  [Wind down at the weekly limit](docs/features/wind-down-at-weekly-limit.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (tested only by replay, 2026-12-10).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live (dev-kit 0.1.326, pc-kit 0.1.106 or later): a photo sent to a session that stands paused is known to its answer, and a paused Lead
  moves on a letter. Seen 2026-12-24: the owner's text gets the line about the compact at once, then its answer in the new chat
  ([plans/compact-waits-for-owner.md](plans/compact-waits-for-owner.md), «Status»). [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live: the start hook itself starts a docs run after a code change and starts none in an unchanged project, and the
  next scope names 5 other old docs. [Tidy the docs once a week](docs/features/tidy-the-docs-once-a-week.md)
- [ ] Check the built-screen review at the next designed screen in Prishch (game shots, clips of moving states). It works on web screens: Zhratva,
  2026-12-17 and 2026-12-24. No Unity run only for this check (owner, 2026-12-24). [Design a screen](docs/features/design-a-screen.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Check after a PC break of more than 4 hours: the owner writes in the old PC Service talk, it answers, the empty entry leaves the phone list, and an archived one does not come back (not tested live).
- [ ] Check a real PC reboot: the watcher brings the task sessions back (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check a real limit stop: the stopped session goes on by itself after the reset (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. Waits for a real crash that nothing brings back: Claude restarted a killed throwaway session within seconds
  ([plans/backlog-checks.md](plans/backlog-checks.md), item 8). [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Check in Zhratva, from sessions started with dev-kit 0.1.329 and agent-kit 0.2.49 or later, that the time told for helper waits
  over a minute is within about 2 times of the real one ([plans/wait-estimates.md](plans/wait-estimates.md), «Check of 2026-12-24»); waits for about 20 such waits.
  [Run long commands in the background](docs/features/run-long-commands-in-the-background.md)
- [ ] Defect: a phone push came when the Lead started a Manager without `--remote-control` (seen once, 2026-12-05; four
  test sessions gave none, cause unknown). The owner reports it himself if it repeats: do not ask him.
  [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check live that a session changes its kind (Discuss to Design or back): the new chat picks up the talk and the old
  one ends with its link. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live from 2026-12-22 (pc-kit 0.1.98): read the ERROR-STOP, ERROR-PUSH and PUSH-DROPPED lines in `servers.log`; a real stop on a
  Claude error got one message, then at most one push ([plans/discuss-pc-service-compact.md](plans/discuss-pc-service-compact.md)).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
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
- [ ] Check live: a session PC Service starts with `start-session.ps1` is pinned at once and still open after 8 h of waiting.
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live: the next weekly retro offer opens a report with the changes the offer named, not «Змін немає».
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check live: after the owner's answer in words the title shows `>` at once; after a reply of only a launch line it stays `>`
  while the helper runs, then the number returns. [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Defect: the retro counts other projects' returns for a project's item (`returned_count`, `plugins/rules-kit/scripts/fixes.py`; 36 counted, 0 its own). (retro)
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: the pc-kit resume note is counted as an owner message (`plugins/rules-kit/scripts/parts.py`). (retro)
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: an unfinished check alone makes a retro due, a needless wake (`plugins/rules-kit/scripts/retro_items.py`). (retro)
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: a session letter is refused twice in a row, kind word and then mailbox; the first refusal should name both
  (`plugins/dev-kit/hooks/message-form.py`). (retro)
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
