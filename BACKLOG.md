# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Write into the Lead's rules what it does on a `held:` line (a session stands on a permission prompt): the draft was rejected twice because other places clash with it; the draft and all
  the places to change together: [plans/held-command.md](plans/held-command.md), «Open». [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check at the next week that reaches 98% of the weekly limit: the 2% left is enough for the owner's urgent requests. Not settled by 2026-12-25, when the week stood at
  98-99%: about an hour later Claude's own count fell to 84%, so the rest of that week proves nothing. [Wind down at the weekly limit](docs/features/wind-down-at-weekly-limit.md)
- [ ] Check live: at a forced move of a busy session the new session gets the owner's later messages verbatim. The rest is seen: on 2026-12-27 a busy talk was moved 35 s
  after its go and answered in the new chat (`f869d5c6`), but he wrote nothing in between. [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live (dev-kit 0.1.326, pc-kit 0.1.106 or later): a photo sent to a session that stands paused is known to its answer, and a paused Lead
  moves on a letter. Check a phone photo and also a screenshot sent from the PC (dev-kit 0.1.363 or later).
  Seen 2026-12-24: the owner's text gets the line about the compact at once, then its answer in the new chat
  ([plans/compact-waits-for-owner.md](plans/compact-waits-for-owner.md), «Status»). [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live: the start hook starts no docs run in a project unchanged for over two weeks (none was due yet by 2026-12-31). The rest is seen on 2026-12-30: runs started by themselves in
  Prishch and Zhratva after changes, and Zhratva's scope named 5 old docs. [Tidy the docs every two weeks](docs/features/tidy-the-docs-once-a-week.md)
- [ ] Check the built-screen review at the next designed screen in Prishch (game shots, clips of moving states). It works on web screens: Zhratva,
  2026-12-17 and 2026-12-24. No Unity run only for this check (owner, 2026-12-24). [Design a screen](docs/features/design-a-screen.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Check after a PC break of more than 4 hours: the owner writes in the old PC Service talk, it answers, the empty entry leaves the phone list, and an archived one does not come back (not tested live).
- [ ] Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. Waits for a real crash that nothing brings back: Claude restarted a killed throwaway session within seconds
  ([plans/backlog-checks.md](plans/backlog-checks.md), item 8). [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Defect: a phone push came when the Lead started a Manager without `--remote-control` (seen once, 2026-12-05; four
  test sessions gave none, cause unknown). The owner reports it himself if it repeats: do not ask him.
  [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check live that a session changes its kind (Discuss to Design or back): the new chat picks up the talk and the old
  one ends with its link. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live (pc-kit 0.1.98 or later): a real stop on a Claude error gets one message, then at most one push (ERROR-STOP, ERROR-PUSH, PUSH-DROPPED lines in `servers.log`). None by 2026-12-31 and
  none was due: since 2026-12-22 sessions met only usage-limit errors, which have their own way ([plans/discuss-pc-service-compact.md](plans/discuss-pc-service-compact.md)).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live at the owner's next «вимкни все»: `dev-kit-autostart check` names no turn, ScheduleWakeup is held, and held messages show when the first turn after the stop is not the owner's.
  In the stop of 2026-12-25 to 30 three CronCreate calls were refused; the check of 2026-12-26 named four turns, all compacts of a talk he had kept on; no session called ScheduleWakeup.
  [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Check live after 2026-12-31, 08:00, and on Sunday 2027-01-03, 12:00: a real benefit and a rumour push reach the phone through the Watcher. None has gone yet: the owner's full stop covered
  2026-12-27, and the first benefits were found on 2026-12-31 at 00:04. Three pushes of one help center article (double use, a guest pass, stickers) wait for 08:00: does he find them needless?
  [Claude updates news](docs/features/claude-updates-news.md)
- [ ] Check what `claude respawn` does to a session that is listed without a pid but still runs (a scheduled wake brings
  such a session back). [Schedule wakes for project sessions](docs/features/scheduled-wakes.md)
- [ ] Check live: a session PC Service starts with `start-session.ps1` is pinned at once and still open after 8 h of waiting.
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live: the next weekly retro offer opens a report with the changes the offer named, not «Змін немає».
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check live: a session closed by `claude stop` and opened again is active in the app. (One Claude closed for low memory does come back: six on 2026-12-30, 22:42-22:50, 4-12 minutes after it.)
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live: the first time the queue itself closes a Unity nobody uses in Prishch (all saved, a letter to its Lead), and `prishch.py` ends with
  exit code 75 and opens no editor when memory is really short; agreed with the Lead first. [Share the PC's memory between projects](docs/features/share-pc-memory-between-projects.md)
- [ ] Check live (dev-kit 0.1.352 or later): a session that works alone goes over to the owner's language once he types there; he typed in none by 2026-12-31. English before that is seen: 8 Retro and
  2 Docs sessions and 48 of 54 Managers; on 2026-12-30 three Managers still wrote some lines in Ukrainian, mostly grey ones. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live from 2027-01-05 (agent-kit 0.2.67 or later, Claude Code's reminder about silence off since 2026-12-29): count the step notes in
  the sessions the owner talks with by `plugins/agent-kit/hooks/step-notes.py` (`step_notes`), per message of his. Before, from 2026-12-23: a note
  after 30 of 1240 messages, the texts the reminder asked for left out; with them, 199 notes from 2026-12-18 to 29.
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Check live (pc-kit 0.1.119, dev-kit 0.1.369 or later): a talk Claude closed comes back during the owner's token-saving stop with no turn; a kept lead asks
  before large work whether to start now. [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Check live (rules-kit 0.1.77 or later): the next whole retro run searches old rule files for repeats and merges one with no detail lost (tried only step by
  step on a test project). [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check live (dev-kit 0.1.376, pc-kit 0.1.122 or later), the first time a saving mode is on: the push comes, `dev-kit-autostart check` names no turn the mode does not
  allow, a finished Manager still wakes its lead, and at the reset the closed sessions come back with no turn. Tried on 2026-12-30 only with `--dry-run`.
  [Save the weekly limit](docs/features/save-the-weekly-limit.md)
- [ ] Check live (agent-kit 0.2.85 or later): in the talks the owner writes in, a single picture has a line over it, and sets go with no refusal. Before: 0 of 5 single
  pictures had one (2026-12-30). Count the replies with one picture and the refusals «Picture text hook:». [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Only the owner can see it, he is not asked: on the phone the caption in the app stands in square brackets and italic with no asterisks, apart from the picture. The caption printed on the picture is right
  (seen on a sent file, 2026-12-30). [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Check live at the next weekly reset (pc-kit 0.1.124 or later): new sessions start a few at a time, `memory.log` shows the others waiting, and `daemon.log` has no
  `bg retire ... [low memory, pinned]` line in that hour. [Share the PC's memory between projects](docs/features/share-pc-memory-between-projects.md)
- [ ] Write into the rules for drawing a mockup (owner approved, 2026-12-30, «Давай.», «Discuss: Моніторинг Claude» in MyLife): a mockup starts from the page's purpose: before drawing, the
  session writes down what the page must answer for the person who opens it, and in which situation, and judges the result against that; it does not grow a mockup by carrying out the owner's
  remarks one by one. A mockup the session itself finds weak is not shown or advised; with the mockup it gives its own view: what the page answers and what is weak in it.
  Why: «Тобі це подобається? Я хочу просто зрозуміти, якою логікою ти керуєшся, коли готуєш мені мокапи. Бо, втупу виконувати мої прохання, це, ти як модель, 3-річної давнини, тупа як пробка.»
  Related: the same day he asked the ClaudeDevKit lead to think of a generic UI/UX designer usable in any session; this rule may land there. Likely place (picked through
  `rules-kit:edit-rules`): `plugins/web-kit/skills/design-screen/SKILL.md`, `plugins/dev-kit/skills/project-lead/discuss.md` ("The talk"). Done for pages outside web and Unity projects by `design-kit`; left: web-kit's own mockups.
  [Design a screen](docs/features/design-a-screen.md)
- [ ] Check from 2027-01-06: what the cheaper upkeep saved, by the queries in [plans/cheaper-upkeep.md](plans/cheaper-upkeep.md), «After a week».
- [ ] Check live (agent-kit 0.2.80, rules-kit 0.1.82): a real «поверни» takes out that rule edit only; none by 2026-12-31. The change with no question and its one line «Правило змінено» are seen, after an
  approver's yes (`6d3a8e4d`, `4c1050c9`, 2026-12-30). [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check from 2027-01-13 (rules-kit 0.1.83): the retro in parts over its first two weeks, from the store of records and `rules-kit list`: units a week of all retro work with the daily
  read (expected ~30M, before ~60M), how many days later the fixes land (expected 2 at the median), finds from calm sessions. Over 35M a week, or a find he had to repeat to a session: look at the
  start conditions again. [What each part of the retro costs and gives](docs/findings/retro-parts-cost-and-yield.md)
- [ ] Check live (dev-kit 0.1.386, pc-kit 0.1.127): at a compact of a full talk the owner is writing in, his answer is not cleared before he read it, and a message typed on the phone during the clear is
  answered in the new chat ([plans/compact-process.md](plans/compact-process.md)). The notice as the last line is seen (`de040bc0`, 2026-12-30, 23:22 and 23:36), but he wrote nothing there then.
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Look at the end of the first full rounds by `design-kit` («Discuss: Моніторинг Claude», «Discuss: Меню на кілька днів»); neither was over on 2026-12-31. The facts so far:
  [plans/checks-by-records.md](plans/checks-by-records.md), «The design-kit rounds». Rounds with design-kit 0.1.2 or later also show whether he still finds a flaw the judge passed, and whether the stricter judge asks for
  needless redraws ([plans/judge-misses.md](plans/judge-misses.md)). Then ask the owner whether this way also replaces the mockups of web projects (`web-kit:design-screen`, stage 1); he was
  not asked it. [Design a page in any session](docs/features/design-a-page-in-any-session.md)
- [ ] Check live (pc-kit 0.1.131 or later), after the next real restart of the PC: the sessions cut in their work go on by themselves (ERROR-RESUME lines with `cut:` in `servers.log`), the
  finished ones stay silent, and about 5 minutes later the phone lists one PC Service (SERVICE-EMPTY-ARCHIVED). [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live (pc-kit 0.1.132 or later), at the next real growth of Unity with sessions open: `memory.log` has a TRIMMED line with the memory free before and after, and `daemon.log`
  has no `bg retire ... [low memory` line in that minute. Tried so far only on a throwaway process and in a replay; how much real sessions give back was assumed (0.5-0.9 GB).
  [Share the PC's memory between projects](docs/features/share-pc-memory-between-projects.md)
- [ ] Check the trial limit of 40% for chats with a heavy reload after 10 compacts of such chats (dev-kit 0.1.390 or later): the cost per call and the calls between compacts against those at 33%
  ([the finding](docs/findings/custom-compact-payback.md)), the owner's remarks on them and their mistakes. Worse: back to 33% (`HEAVY_LIMIT` in `sessions.py`). [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live, at the next rounds of the search for useful practice: a find wakes L: Zhratva or L: Prishch (none has passed there yet), and the sources that did not answer on 2026-12-31 (27 of 507,
  then 63 of 740, YouTube addresses among them, cause not checked) answer again; if not, find the cause. [Find useful practice](docs/features/find-useful-practice.md)
- [ ] Check live (dev-kit 0.1.391, pc-kit 0.1.134 or later): at the next real permission prompt in a background session the owner's phone gets one push after about 3 minutes and the title shows
  `(1!)`; not tried: two helpers of one session on prompts at once. [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check live with the owner (dev-kit 0.1.392 or later): after a custom compact the old chat's row leaves the desktop app's list within about two minutes with no app restart; first look: the row of
  «Discuss: Меню на кілька днів», hidden since the move of 2026-12-31, 12:25. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
