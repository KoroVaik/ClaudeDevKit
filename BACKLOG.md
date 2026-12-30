# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Check at the next week that reaches 98% of the weekly limit: the 2% left is enough for the owner's urgent requests.
  [Wind down at the weekly limit](docs/features/wind-down-at-weekly-limit.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (tested only by replay, 2026-12-10).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live (dev-kit 0.1.326, pc-kit 0.1.106 or later): a photo sent to a session that stands paused is known to its answer, and a paused Lead
  moves on a letter. Check a phone photo and also a screenshot sent from the PC (dev-kit 0.1.363 or later).
  Seen 2026-12-24: the owner's text gets the line about the compact at once, then its answer in the new chat
  ([plans/compact-waits-for-owner.md](plans/compact-waits-for-owner.md), «Status»). [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live: the start hook itself starts a docs run after a code change and starts none in an unchanged project, and the
  next scope names 5 other old docs. [Tidy the docs every two weeks](docs/features/tidy-the-docs-once-a-week.md)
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
- [ ] Check live: a session Claude closed for low memory comes back through the Watcher that brings back started sessions, and one closed by
  `claude stop` and opened again is active in the app. [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live: in a running `bypassPermissions` session a quoted heredoc body is moved into a temporary file and the command runs.
  [Tech: hooks](docs/tech/hooks.md)
- [ ] Check live: a real Manager past a third of its context gets the Watcher's `FILL save` order, saves the handoff and sends its Lead the file name.
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live: the first time the queue itself closes a Unity nobody uses in Prishch (all saved, a letter to its Lead), and `prishch.py` ends with
  exit code 75 and opens no editor when memory is really short; agreed with the Lead first. [Share the PC's memory between projects](docs/features/share-pc-memory-between-projects.md)
- [ ] Check live (dev-kit 0.1.343 or later): a «Discuss:» session talks, builds through helpers, shows the result and closes in one chat; the Lead merges
  its parts and starts no Manager for them. L: Prishch reports on its own try. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live (web-kit 0.4.35 or later): the next stage 2 show with three or more look variants sends at most four pictures of one screen, today's look
  first, each with a one-line caption. [Design a screen](docs/features/design-a-screen.md)
- [ ] Check from 2026-12-31 (leads on dev-kit 0.1.348 or later): of the leads' messages with no question and no request to act, how many got the app's
  «waits for you» dot (`blocked` in `~/.claude/jobs/*/timeline.jsonl`); 2026-12-18 to 24 it was 45 of 102 with a «Чекає на тебе» line on a talk, 8 of 158
  with other statuses. [The Lead's messages to the owner](docs/features/lead-messages-to-the-owner.md)
- [ ] Check live (dev-kit 0.1.352 or later): a session that works alone (M, Retro, Docs) writes its chat in English until the owner types there, then
  in his language. First case, 2026-12-25, a Manager he did not write to: English throughout; its first prompt also said so. Still to see: a Retro, a
  Docs, and the switch after he types. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live (dev-kit 0.1.364 or later): the title of «Discuss: Навчальна гра», whose game server and watcher only stand, loses `>` at the next
  minute check with no turn of it. [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Check live (agent-kit 0.2.75 or later): the next picture sent to the owner's phone shows its caption in square brackets and italic, above the picture and on it, with no
  asterisks. [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Check live from 2027-01-05 (agent-kit 0.2.67 or later, Claude Code's reminder about silence off since 2026-12-29): count the step notes in
  the sessions the owner talks with by `plugins/agent-kit/hooks/step-notes.py` (`step_notes`), per message of his. Before, from 2026-12-23: a note
  after 30 of 1240 messages, the texts the reminder asked for left out; with them, 199 notes from 2026-12-18 to 29.
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Check live (pc-kit 0.1.119, dev-kit 0.1.369 or later): a talk Claude closed comes back during the owner's token-saving stop with no turn; a kept lead asks
  before large work whether to start now. [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Check live (agent-kit 0.2.72 or later): a new background `M:` session starts with the short «Questions to the user» section and no «The count line» (its title in the start
  payload was seen only with `claude -p --name`). [Global rules plugin](docs/features/global-rules-plugin.md)
- [ ] Check live (rules-kit 0.1.77 or later): the next whole retro run searches old rule files for repeats and merges one with no detail lost (tried only step by
  step on a test project). [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check live (dev-kit 0.1.376, pc-kit 0.1.122 or later), the first time a saving mode is on: the push comes, `dev-kit-autostart check` names no turn the mode does not
  allow, a finished Manager still wakes its lead, and at the reset the closed sessions come back with no turn. Tried on 2026-12-30 only with `--dry-run`.
  [Save the weekly limit](docs/features/save-the-weekly-limit.md)
- [ ] Check live (unity-kit 0.2.14 or later): at the next usual operator run of over 3 minutes in Prishch, its record holds `unity-kit-wait` calls until `ENDED` and the session that
  started it got one notice, none «is waiting on its own background work». L: Prishch was asked on 2026-12-30 and reports.
  [Check and show Unity play](docs/epics/check-and-show-unity-play.md)
- [ ] Check live (agent-kit 0.2.76 or later), at the next reply with two or more pictures: on the owner's phone each stands right under its line, and the question is last.
  At the same look: whether the italic caption stands apart from the picture or only in the white strip on it. [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Check live at the next weekly reset (pc-kit 0.1.124 or later): new sessions start a few at a time, `memory.log` shows the others waiting, and `daemon.log` has no
  `bg retire ... [low memory, pinned]` line in that hour. [Share the PC's memory between projects](docs/features/share-pc-memory-between-projects.md)
- [ ] Write into dev-kit's rules for fixing a look or any other result after the owner's remark (owner approved, 2026-12-30, «Правило так.», «Discuss: Моніторинг Claude» in MyLife): a fix
  removes the defect he named, it does not move it elsewhere; before the new version is shown, check it for that defect in every part of the result, not only where he saw it.
  Why: a page confused him with a dark upper and a light lower half; the fix only swapped the halves: «Та блін, ти що знущаєшся? Поміняв шило на мило.» Likely place (picked through
  `rules-kit:edit-rules`): where the owner's remarks on a mockup are handled (`plugins/dev-kit/skills/project-lead/design.md`, `plugins/web-kit/skills/design-screen/stage2-sandbox.md`).
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Write into the rules for drawing a mockup (owner approved, 2026-12-30, «Давай.», «Discuss: Моніторинг Claude» in MyLife): a mockup starts from the page's purpose: before drawing, the
  session writes down what the page must answer for the person who opens it, and in which situation, and judges the result against that; it does not grow a mockup by carrying out the owner's
  remarks one by one. A mockup the session itself finds weak is not shown or advised; with the mockup it gives its own view: what the page answers and what is weak in it.
  Why: «Тобі це подобається? Я хочу просто зрозуміти, якою логікою ти керуєшся, коли готуєш мені мокапи. Бо, втупу виконувати мої прохання, це, ти як модель, 3-річної давнини, тупа як пробка.»
  Related: the same day he asked the ClaudeDevKit lead to think of a generic UI/UX designer usable in any session; this rule may land there. Likely place (picked through
  `rules-kit:edit-rules`): `plugins/web-kit/skills/design-screen/SKILL.md`, `plugins/dev-kit/skills/project-lead/discuss.md` ("The talk"). Done for pages outside web and Unity projects by `design-kit`; left: web-kit's own mockups.
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check live (dev-kit 0.1.383): the first letter of the script that merges a Manager's plain finished work: the merge, the closed session and the list of docs are right.
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check from 2027-01-06: what the cheaper upkeep saved, by the queries in [plans/cheaper-upkeep.md](plans/cheaper-upkeep.md), «After a week».
- [ ] Check live (agent-kit 0.2.80, rules-kit 0.1.82): a session changes a rule with no question, shows its one line «Правило змінено», and a real «поверни» takes out that edit only.
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check from 2027-01-13 (rules-kit 0.1.83): the retro in parts over its first two weeks, from the store of records and `rules-kit list`: units a week of all retro work with the daily
  read (expected ~30M, before ~60M), how many days later the fixes land (expected 2 at the median), finds from calm sessions. Over 35M a week, or a find he had to repeat to a session: look at the
  start conditions again. [What each part of the retro costs and gives](docs/findings/retro-parts-cost-and-yield.md)
- [ ] Check live (dev-kit 0.1.386, pc-kit 0.1.127): the next real compact of a full talk: the notice is the last line of every reply, his answer is not cleared before he read it, and a
  message typed on the phone during the clear is answered in the new chat ([plans/compact-process.md](plans/compact-process.md)). [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Look at the first full rounds by `design-kit` («Discuss: Моніторинг Claude», «Discuss: Меню на кілька днів», 2026-12-30): what the owner said of the variants, how many pictures and
  redraws a page took, whether he found an obvious flaw. Then ask him whether this way also replaces the mockups of web projects (`web-kit:design-screen`, stage 1); he was not asked it.
  [Design a page in any session](docs/features/design-a-page-in-any-session.md)
- [ ] Check live (pc-kit 0.1.131 or later), after the next real restart of the PC: the sessions cut in their work go on by themselves (ERROR-RESUME lines with `cut:` in `servers.log`), the
  finished ones stay silent, and about 5 minutes later the phone lists one PC Service (SERVICE-EMPTY-ARCHIVED). [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live (pc-kit 0.1.132 or later), at the next real growth of Unity with sessions open: `memory.log` has a TRIMMED line with the memory free before and after, and `daemon.log`
  has no `bg retire ... [low memory` line in that minute. Tried so far only on a throwaway process and in a replay; how much real sessions give back was assumed (0.5-0.9 GB).
  [Share the PC's memory between projects](docs/features/share-pc-memory-between-projects.md)
