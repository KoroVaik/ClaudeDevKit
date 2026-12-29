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
- [ ] Defect: the question-reader asks for a picture on some questions about nothing a screen shows (a release to прод, how a list behaves),
  against its own text; costs a needless drawing. Seen in its test runs, 2026-12-25. [The Lead's messages to the owner](docs/features/lead-messages-to-the-owner.md)
- [ ] Check live (dev-kit 0.1.352 or later): a session that works alone (M, Retro, Docs) writes its chat in English until the owner types there, then
  in his language. First case, 2026-12-25, a Manager he did not write to: English throughout; its first prompt also said so. Still to see: a Retro, a
  Docs, and the switch after he types. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Later, not now (owner, 2026-12-25): propose how to spend less on upkeep that is not work on his projects: the leads, the retros, the docs checks,
  the vacancies schedule. Together about 10% of the weekly limit on 2026-12-24 (an estimate); the leads are the biggest part. Figures and his words:
  [plans/limit-reset.md](plans/limit-reset.md), "For the Lead: cheaper upkeep". Nothing is switched off without his yes.
- [ ] Build after 2026-12-30 16:00, agreed with the owner: reminders of an expiring limit reset that come more often as its end gets near, the alarm
  line in the Leads' chats, the stop word «натиснув», and the defect that offers listed before the first check are never judged. All points:
  [plans/limit-reset.md](plans/limit-reset.md), "Owner's approval". [Claude updates news](docs/features/claude-updates-news.md)
- [ ] After the weekly reset (2026-12-30 16:00), asked by the owner on 2026-12-26: a full token-saving mode, looked through in great detail. All works as
  usual, but no expensive automatic start; only critical or very cheap ones run («щоб все працювало нормально, але не було автоматичних дорогих
  запусків, а були тільки ті, що як критичні або дуже дешеві»). Go through every starter of `plugins/dev-kit/autostart.json` with its cost from the
  store of records. The base that works now: the stop with kept leads, their own custom compact, the token-saving note.
  Also in this mode (owner, 2026-12-28): the Lead gives code and tests longer than a minute to a Sonnet helper and stays free to answer him; the
  mode's note («in as few calls as you can») now pulls it to do them itself. Measured: the Lead's own build of a small fix on 2026-12-28 took about
  0.08% of the weekly limit, an average Sonnet helper run since 2026-12-10 takes 0.01-0.04% (`spend_rollup`; not the same tasks).
  Part of it, the owner's question of 2026-12-27: why the Lead, in this mode, did a large change itself right after his «так» (a session's number
  only for a real question: code, tests and docs in its own context), with no word on its size and no offer to put it off. Find the cause (the note bans
  only work he did not ask for) with the spend of that turn from the store, and decide how the mode treats a large job he agreed to: do it, put it in
  BACKLOG.md until the reset, or a cheaper way.
  Part of it, the owner on 2026-12-27: a session he uses must not go out in this mode. «Discuss: Ідеї» (91be21be, MyLife) was closed by Claude Code at
  2026-12-27 03:58Z (`daemon.log`: `settled, idle 8h`). Cause, checked: L: MyLife started it with `pc-memory session` and no `--task`, as it was to live
  apart from the Lead until the reset, so it stood in no registry and nothing pinned it (`start-session.ps1` and the watcher's `Add-TaskPins` pin; plain
  `pc-memory session` does not). The stop does not switch pinning off, but it holds the watcher's bring-back of closed task sessions (`Test-HeldFor` in
  `watch-servers.ps1`), so a session closed in the mode stays closed. To do: `pc-memory session` pins every session it starts, registered or not;
  decide which sessions the mode brings back. Stopgap done: pinned and respawned by hand.
  [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Defect, not urgent (owner, 2026-12-27): a session whose background commands only stand shows `(>)` as if it worked. Seen in «Discuss: Навчальна
  гра»: its game server and `node learning-game/watch.mjs` (it waits for his «Done»). Two causes, both checked: after a custom compact the launch of
  a command stands in the older transcript, while `standing_runs.launches` reads only the newest, so its description is not found; and that description,
  «Start the watcher for finished levels», says nothing of a wait for the owner, so `standing_runs.stands` would still take it for work. Guessing by
  words missed again: look for a sign that needs none, such as a command that runs for hours while the session stands.
  [Session titles show open questions](docs/features/session-titles-show-state.md)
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
- [ ] Defect (owner, 2026-12-27; passed on by «Discuss: Компакт відкриває новий чат»; fix later): a session writes the owner step notes between tool
  calls, in English too. His words: «Чому ти пишеш мені ці проміжні тексти ще англійською? Чому ігноруються правила?», «Я не розумію, що змінилось.
  Раніше ж не було цієї проблеми.» Seen in that session (job 84cc91ce, claude-opus-5-6, medium, Claude Code 2.1.358) on 2026-12-27 at 21:49-21:50,
  3 such texts by its report, though agent-kit's rule «No service text, on every turn and also between tool calls» was in its context. That
  session found no hook for it in `plugins/agent-kit/hooks/` (searched by the rule's name only); the Lead has a nudge, `hooks/lead-reply-form.py` of dev-kit.
  First the cause, not known yet: compare how often such texts come in the transcripts by date, model and Claude Code version. An idea the owner has
  not agreed to: a reminder hook; it would act only after the first text, and whether it helps is not checked.
- [ ] Defect (owner, 2026-12-28; fix later): a screenshot sent from the PC in the message that starts a custom compact is lost; only the text reaches
  the new chat. Seen in L: ClaudeDevKit on 2026-12-28 at 19:03: the Lead answered that it found no picture, and he had to send it again.
  Cause, checked: `uploads` in `plugins/dev-kit/scripts/compact_pause.py` looks only in `~/.claude/uploads/<session>`. This picture lay in
  `%LOCALAPPDATA%/Temp/claude/<folder>/<old session id>/images/1.png`, written at 19:03 with the same size (33860 bytes) as the one he sent again.
  To do: look in that folder too for files newer than `paused_at`, copy them to a place that lives past the move, and test it live from the PC and
  from the phone (the phone photo is still the open check above). [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Defect, agreed with the owner on 2026-12-29, after the weekly reset (2026-12-30 16:00): the desktop Claude app lists the old chats a custom
  compact leaves («L: ClaudeDevKit» 3 extra rows, «Discuss: Технічна співбесіда Google» 7 rows), one more after each compact; closed sessions and
  throwaway test sessions stay there too. They must not show in the list.
  Checked: the app lists the chat files of `~/.claude/projects` by their `customTitle`: the rows of ClaudeDevKit matched the files by name and order, and
  the 56 «Test: link check» rows went after their files were moved away and the app was restarted. All those sessions were already archived on the
  server, so `dev-kit-sessions archive` does not help. Not checked: that it began with app version 20.3155.2 (first start 2026-12-28 06:53), and
  that the «Технічна співбесіда Google» rows come from compacts.
  To do: first look for a mark or an app setting that hides a chat (none found in the app's config files or by one web search; the filter icon by the
  project name was not looked at). Moving the files is the last way: the retro and the store of records read them. Throwaway test sessions: their files
  can go at the clean-up step of `dev-kit:manager`. Write the app's behaviour into `plugins/dev-kit/claude-facts.md`.
  The moved test chats lie in `~/.claude/hidden-test-chats/2026-12-29-link-check`; delete them when this is done.
  [Catch wasted work](docs/features/catch-wasted-work.md)
