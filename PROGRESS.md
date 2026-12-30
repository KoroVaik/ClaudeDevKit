# Progress

## Built

- `agent-kit` - the common agent rules for every project (user scope): the session-start line with the commit and push settings, the Windows shell-traps hook, the hook that refuses long foreground commands, the scripts folder for console steps, small guards against wasted or risky commands.
- `dev-kit` - the store of records (`dev-kit-records`), the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the weekly docs upkeep, plugin updates timed by a critical or routine mark.
- `web-kit` - browser checks and the two-stage screen design.
- `unity-kit` - the Unity bridge, user check, scene sketch, GIFs.
- `pc-kit` - the PC's machinery (logon start, the Watcher, session start and stop, one queue for the PC's memory) and the PC Service phone emergency session: leads started at logon, the watcher that wakes sessions only on an event, the lead's custom compact, the status page.
- `rules-kit` - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Live checks of the mailbox, the wait estimates, the retro's picks and
  the silent Lead event turns: each is an item of [the backlog](BACKLOG.md).

Agreed tasks and defects, in order: [BACKLOG.md](BACKLOG.md).

## In flight

- 2026-12-30, 16:48 · The new look of questions is merged and live ([plans/question-context.md](plans/question-context.md)); the plan and its script go once the owner
  has judged the look. The two saving modes ([plans/economy-modes.md](plans/economy-modes.md)) are built, their last tests run in «M: Режими економії».
- 2026-12-30, 16:47 · «M: Записані ідеї» (branch `c/ideas`): the entries of IDEAS.md with the owner's yes, a recommendation for the others. «M: Правки після ретро»
  (branch `c/retro-fixes`): the tasks and small defects the retro of 2026-12-30 handed over. Next, once one of them ends: the reset reminders
  ([plans/limit-reset.md](plans/limit-reset.md)).
- 2026-12-30, 16:37 · «Discuss: Режими економії» talks with the owner about what stays on in the saving modes (plans/economy-modes-talk.md on `c/economy-talk`). The build on
  `c/economy-modes` is merged only after that talk says his decisions on the list are in it.
- 2026-12-30 · From the retro, not started: a Manager for `unity-kit/operator-background-waits` (a live Unity run, agreed with L: Prishch first; trailer
  `Retro-Item: unity-kit/operator-background-waits`). The fixes `agent-kit/word-caps-hint-lost` and `dev-kit/lead-context-grows-long` stay with no revert (the
  Lead, 2026-12-30: the count adds unrelated cases).
- Title marks and the last line of a reply: built 2026-12-18; two live checks are left in [the backlog](BACKLOG.md)
  ([the approved section](plans/talk-title-unknown.md)).
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked), its numbers came by 2026-12-23; point 1 of the build order (quality signals are kept) built 2026-12-23; next, once its signals fill for a few retro runs (from 2026-12-23 to 2026-12-24 there was 1), the first step of the current goal: point 2 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md).

## Open questions

- 2026-12-30 · Lead: Новий вигляд питань: він уже працює, приклади з твоїх чатів стоять вище. Так добре? (show with the three replies of plans/question-context.md)
- 2026-12-30 · Lead: Твої знімки екрана: чат показав тобі новий вигляд рядків, не глянувши на знімки з твого телефона, і рядки не влізли. Записати правило, що спершу
  дивимось твої знімки? (place: dev-kit, `discuss.md`)
- 2026-12-30 · Lead: Теми в одному повідомленні: я змішав звіт, сесії та приклади, і ти не зрозумів, що до чого. Записати правило, що кожна тема в повідомленні Lead має
  свій заголовок? (place: dev-kit, `project-lead`, "Message templates")
