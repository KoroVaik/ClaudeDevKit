# Progress

## Built

- `dev-kit` 0.1.163 - the store of records (`dev-kit-records`), the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the per-project retro and the weekly docs upkeep, cost stated as a share of the weekly limit, plugin updates timed by a critical or routine mark, the Windows shell-traps hook, the hook that refuses long foreground commands, the shared Claude API client with its spend log (`dev-kit-api`).
- `web-kit` 0.4.8 - browser checks and the two-stage screen design.
- `unity-kit` 0.2.7 - the Unity bridge, user check, scene sketch, GIFs.
- `pc-kit` 0.1.57 - the PC's machinery (logon start, the Watcher, session start and stop) and the PC Service phone emergency session: leads started at logon, the watcher that wakes sessions only on an event, the lead's custom compact, the status page.
- `rules-kit` 0.1.9 - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` 0.1.12 - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Closer wait estimates: the check in Zhratva after a few new waits, [plans/wait-estimates.md](plans/wait-estimates.md) point 5.
- Mailbox between sessions: watch the first real batches; open doubts in [plans/mailbox.md](plans/mailbox.md), «Build».
- The leftover `plugins/pult` folder in the main checkout (the untracked stub `hooks/owner-scripts.py`, which running sessions still call) is deleted once every Lead has restarted on dev-kit 0.1.185; then check the owner's phone list shows «PC Service».
- Agreed 2026-12-07: the retro scores every conversation with the owner 1-10 (a Haiku helper marks each owner message high/medium/low/hint), keeps the score history, reads the worst new conversation of each session kind whole, catches what the process-mistake flow missed, checks earlier fixes and improves the flow only where a loss shows twice. Next: a Manager builds it from [plans/retro-talk.md](plans/retro-talk.md), «Owner's approval».
- Agreed 2026-12-08: the owner answers only a session's questions; a bare «так» goes to the last open question; news from helpers and sessions is one line, held while a question is open; every named session carries its link. Next: a Manager builds it from [plans/answer-overlap-talk.md](plans/answer-overlap-talk.md), «Owner's approval», started by the Lead once «M: Організація правил» is merged (both edit the global rules and the project-lead skill). Its point 2 settles the old question «поки твоє питання відкрите, сесія мовчить» (removed from the queue 2026-12-08).
- Agreed 2026-12-08: fewer «сесія чекає» pushes: a «Discuss:»/«Interaction:» session pushes itself once after 40 minutes of the owner's silence (not 5), the Lead pushes for it only when that push failed; «Без змін» after a push stays. Next: a Manager builds it from [plans/push-talk.md](plans/push-talk.md), «Owner's approval» (touches the project-lead skill, like «M: Організація правил»).
- Cleanup due 2026-12-19: drop the old forms kept for old messages and logs: the `Pult server watcher:` event line, the `Pult`/`Пульт` session name in `records/serverlog.py`, the old wake-state keys in `watch-servers.ps1`, the `pult` set alias in rules-kit and the `~/.claude/pult` fallbacks (every place marked «remove after 2026-12-19»).
- Open 2026-12-07, from «Discuss: Тести з тобою поза чатом Lead»: a process-mistake idea for a small rule edit (reviewer, then the owner's yes): «Обговорення не вирішуватиме саме питання, що міняють правила чи твою роботу, а питатиме тебе» (cause: project-lead SKILL.md, Short plan, «settles itself what the owner's words already answer» has no limit).
- Open 2026-12-05: a phone push came when the Lead started «M: Слова питань у перевірці розмов» (opus/medium, fresh worktree, no `--remote-control`); test sessions 7-10 (haiku, main or fresh worktree) gave none; cause unknown, no screenshot. Owner 2026-12-05: «Не проси. Якщо проблема повториться я дам знать» - do not ask; wait for his report.

- Done 2026-12-08: rules organisation built (dev-kit 0.1.206): global rules name no plugin, base rules and message templates in dev-kit, add-on slots, install check; leftovers in BACKLOG.md.

Agreed tasks and defects, in order: [BACKLOG.md](BACKLOG.md).

## Open questions

- 2026-12-11 · «Lead»: Записати: повтор нагадування раз на 10 годин, поки сесія чекає на відповідь? (одразу в інструментах; може прийти вночі) Рекомендую: так - лише коли без відповіді робота стоїть. Context: owner 2026-12-11 said «так» to reminder pushes only in the first 60 min of a wait (plugins/dev-kit/scripts/sessions.py:1468 STALE_MAX_MINUTES=60, project-lead SKILL.md Reminder push), adding «якщо питання дійсно потребує вирішення то можна повторювати кожні 10 годин потім». Build both in one Manager after this answer.
- 2026-12-11 · «Lead»: Зробиш: у Claude на телефоні відкрий нову сесію на RosPC через пункт «PC New»? (так перевіримо, що це працює) Рекомендую: так - одна дія, а без неї не знаємо, чи працює. Context: plans/phone-new-sessions.md (merged); on «-» start a fresh Manager with the owner's words.

