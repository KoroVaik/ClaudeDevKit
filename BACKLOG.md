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
- [ ] Later, not now (owner, 2026-12-25): propose how to spend less on upkeep that is not work on his projects: the leads, the retros, the docs checks,
  the vacancies schedule. Together about 10% of the weekly limit on 2026-12-24 (an estimate); the leads are the biggest part. Figures and his words:
  [plans/limit-reset.md](plans/limit-reset.md), "For the Lead: cheaper upkeep". Nothing is switched off without his yes.
- [ ] Build after 2026-12-30 16:00, agreed with the owner: reminders of an expiring limit reset that come more often as its end gets near, the alarm
  line in the Leads' chats, the stop word «натиснув», and the defect that offers listed before the first check are never judged. All points:
  [plans/limit-reset.md](plans/limit-reset.md), "Owner's approval". [Claude updates news](docs/features/claude-updates-news.md)
- [ ] Defect: a talk opened during the owner's full stop gets no idle compact. The keep list is fixed when the stop starts, so `Test-AutostartBlocks` (`plugins/pc-kit/scripts/watch-servers.ps1`, `Test-SendHeld`, `Test-MoveHeld`, `Test-KeptInStop`) holds the move ask of a «Discuss:», «Design:» or «Interaction:» session that is not on it, while `Test-TaskHeld` already lets every talk come back (`$TalkNamePattern`). Seen 2026-12-29: «Discuss: Вигляд тексту в чаті», started at 15:58, silent from 17:38, no MOVE line in `servers.log`; the owner's «Ну і?» the next day wrote about 254k tokens to a cold cache. Fix: a talk counts as kept, in the watcher and in the hook `autostart-gate.py`. Check: a test with a stop and an unlisted talk idle 50 min gets the ask.
- [ ] Build after 2026-12-30 16:00: the new look of questions to the owner and short grey lines, by a Manager «M: Вигляд питань», agreed («виглядає ок.», «Давай.»), no new «так».
  When built, show him the section «Settled by the session, not shown to him» on real replies: [plans/question-context.md](plans/question-context.md).
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Defect: a talk the owner closed during the full stop stays open, and he cannot get rid of it. Owner, 2026-12-30: «треба з цим розібратися, бо це бісить, що лишаються сесії висіть».
  Case: «Discuss: Аналіз рецептів через API» (Zhratva), closed with his «Так» on 2026-12-27, still open on 2026-12-30. Checked in the code:
  1. `ЗАКРИТО` wakes no lead during the stop (`STANDS` and `cannot_wait` in `plugins/dev-kit/scripts/autostart.py`; the rule of 2026-12-26 in
     [Stop everything automatic](docs/features/stop-everything-automatic.md), "Sessions write to each other without waking anyone"). Settled: [plans/economy-modes.md](plans/economy-modes.md), "Closing a
     finished talk".
  2. On his «Напиши Ліду, нехай закриє.» the session refused three times: `SAVING_WORK` in `plugins/dev-kit/hooks/autostart-gate.py` does not say that his
     own ask goes as `ДОРУЧЕННЯ` and does wake the lead. Add it.
  Build with the saving modes ([plans/economy-modes.md](plans/economy-modes.md)), whose letter rules replace these.
- [ ] Build after 2026-12-30 16:00: two saving modes for the weekly limit, a saving and a super saving one, by a Manager «M: Режими економії» that works from the plan alone (the
  talk is over). His words, the costs and what is agreed:
  [plans/economy-modes.md](plans/economy-modes.md). [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Defect: a task's or session's share of the weekly limit is told about 1.5-2 times too high while Claude counts usage at half (2026-12-21 to 2027-01-04): spend-kit
  keeps one size of the limit. [plans/economy-modes.md](plans/economy-modes.md), «The doubled limits».
- [ ] A new form of picture captions in agent-kit, approved by the owner on 2026-12-27 (session «Discuss: Технічна співбесіда Google», project Job):
  one line in square brackets and italic, `*[Два комутатори з'єднані кабелем через port 49]*`, with no number and no word such as «Рисунок». A number
  stands in it only when the owner has to choose between several pictures of one set.
  Why: a numbered caption («2. Два комутатори ...») above a lesson text read as the number of a new task; italic alone was hard to notice, so the
  brackets.
  To change: the caption rule in `plugins/agent-kit/rules.md` («Every picture has a caption of one line: its number, ...») and its example label
  `caption_example` in `plugins/agent-kit/values.json` and in the owner's `C:/Users/korov/.claude/agent-kit.json`, which holds its own example;
  `plugins/agent-kit/hooks/picture-caption.py`, whose refusal text asks for a number and which prints the asterisks of `*...*` on the picture as they
  are: it must take them off and print the line in italic; its test `plugins/agent-kit/tests/test_picture_caption.py`; the descriptions of the
  caption in `docs/tech/hooks.md` («Picture caption») and in the feature below.
  Checked 2026-12-27 in the Claude app on his Android phone: `*text*` in the `caption` of `SendUserFile` shows in italic above the picture;
  `<u>text</u>` shows with its tags.
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Check live from 2027-01-05 (agent-kit 0.2.67 or later, Claude Code's reminder about silence off since 2026-12-29): count the step notes in
  the sessions the owner talks with by `plugins/agent-kit/hooks/step-notes.py` (`step_notes`), per message of his. Before, from 2026-12-23: a note
  after 30 of 1240 messages, the texts the reminder asked for left out; with them, 199 notes from 2026-12-18 to 29.
  [One look for service lines](docs/features/one-look-for-service-lines.md)
- [ ] Check live (pc-kit 0.1.119, dev-kit 0.1.369 or later): a talk Claude closed comes back during the owner's token-saving stop with no turn; a kept lead asks
  before large work whether to start now. [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Write through `dev-kit:facts-keeper` why the desktop Claude app showed a live session twice: it joins a chat with its Remote Control row by
  `bridgeSessionId` of `~/.claude/sessions/<pid>.json` and skips a record whose `updatedAt` is 24 hours old; `archived.json` takes the chat's row away
  and the Remote Control row stays (seen live, 2026-12-29, after an app restart). Not checked: that this row still opens the chat.
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Build: the retro itself looks for repeats and mismatches in old rules and fixes them with one check before the fix and no later tracking.
  Agreed 2026-12-30, starts after 2026-12-30 16:00 with no new «так», in a new Manager session (`M: Повтори в правилах`), not in the talk:
  [plans/rule-repeats.md](plans/rule-repeats.md), «Owner's approval». [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Defect: `tools/tests/test_no_addon.py` fails on main (4 failures, 2026-12-30): with an add-on plugin missing, `dev-kit-install-check` reports paths into that plugin (such as
  `plugins/pc-kit/scripts/resume-lib.ps1`, named in `claude-facts.md`) as not found, so its answer differs from the whole copy. [Tech: hooks](docs/tech/hooks.md)
- [ ] Defect (critical tokens): a session that answers the context-fill ask with «Без змін:» is never asked again, since `FillAsked` marks it once per id
  (`plugins/pc-kit/scripts/watch-servers.ps1`), so it runs compaction after compaction. Seen: «Interaction: Розробка додавання точок» (Prishch, e7138db9),
  6 compactions at about 370K, 12.6% of the weekly limit on 2026-12-25. Fix: store the tokens at the ask and ask again after growth of 10% of the window with no handoff;
  the ask says «Start no new helper or run; once none runs ...» instead of «At a safe point». Check: a watcher test with a grown session past an asked one. (retro)
- [ ] Defect: the spend table's `hook context` keeps adding hook text across compactions (`hook_context_tokens` in `plugins/rules-kit/scripts/retro_spend.py`
  never resets `chars`). Fix: reset on a `system` entry `compact_boundary`. Check: a test with a transcript that compacts. (retro)
- [ ] Defect: the re-ask sign counts plain phrases as a repeat question («не так кидається в очі», `plugins/rules-kit/scripts/packets.py`). Fix: match «не так» only
  before punctuation or the end of the message; keep the paid-api copy equal (`tools/tests/test_parts.py`). Check: a test with the phrase. (retro)
- [ ] Defect: the talk check flags a suggestion as a «why» question («чому б зараз не закрити сесію?», `plugins/rules-kit/scripts/talk.py`). Fix: skip when the
  word after «чому» is «б» or «би». Check: a test with the phrase. (retro)
