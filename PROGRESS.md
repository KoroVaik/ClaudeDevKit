# Progress

## Built

- `agent-kit` 0.2.9 - the common agent rules for every project (user scope): the session-start line with the commit and push settings, the Windows shell-traps hook, the hook that refuses long foreground commands, the scripts folder for console steps, small guards against wasted or risky commands.
- `dev-kit` 0.1.255 - the store of records (`dev-kit-records`), the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the per-project retro and the weekly docs upkeep, cost stated as a share of the weekly limit, plugin updates timed by a critical or routine mark, the shared Claude API client with its spend log (`dev-kit-api`).
- `web-kit` 0.4.18 - browser checks and the two-stage screen design.
- `unity-kit` 0.2.9 - the Unity bridge, user check, scene sketch, GIFs.
- `pc-kit` 0.1.79 - the PC's machinery (logon start, the Watcher, session start and stop) and the PC Service phone emergency session: leads started at logon, the watcher that wakes sessions only on an event, the lead's custom compact, the status page.
- `rules-kit` 0.1.31 - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` 0.1.20 - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Closer wait estimates: the check in Zhratva after a few new waits, [plans/wait-estimates.md](plans/wait-estimates.md) point 5.
- Mailbox between sessions: watch the first real batches; open doubts in [plans/mailbox.md](plans/mailbox.md), «Build».
- The leftover `plugins/pult` folder in the main checkout (the untracked stub `hooks/owner-scripts.py`, which running sessions still call) is deleted once every Lead has restarted on dev-kit 0.1.185; then check the owner's phone list shows «PC Service».
- Watch the first runs of `rules-kit pick` and `sweep` ([plans/discuss-retro-review.md](plans/discuss-retro-review.md)).
- Silent Lead event turns ([plans/discuss-english-labels.md](plans/discuss-english-labels.md)): the retro watches misses and false catches until 2026-12-27.
- Cleanup due 2026-12-19: drop the old forms kept for old messages and logs: the `Pult server watcher:` event line, the `Pult`/`Пульт` session name in `records/serverlog.py`, the old wake-state keys in `watch-servers.ps1`, the `pult` set alias in rules-kit and the `~/.claude/pult` fallbacks (every place marked «remove after 2026-12-19»).
- Open 2026-12-07, from «Discuss: Тести з тобою поза чатом Lead»: a process-mistake idea for a small rule edit (reviewer, then the owner's yes): «Обговорення не вирішуватиме саме питання, що міняють правила чи твою роботу, а питатиме тебе» (cause: project-lead SKILL.md, Short plan, «settles itself what the owner's words already answer» has no limit).
- Open 2026-12-05: a phone push came when the Lead started «M: Слова питань у перевірці розмов» (opus/medium, new worktree, no `--remote-control`); test sessions 7-10 (haiku, main or new worktree) gave none; cause unknown, no screenshot. Owner 2026-12-05: «Не проси. Якщо проблема повториться я дам знать» - do not ask; wait for his report.

Agreed tasks and defects, in order: [BACKLOG.md](BACKLOG.md).

## In flight

- 2026-12-13 · Task time in the Lead's statuses agreed ([plans/discuss-task-time.md](plans/discuss-task-time.md), «Owner's approval»): next: build it (Manager progress reports, Watcher check of a missed report, time left in status lines).
- 2026-12-13 · Mailbox without waits built (dev-kit 0.1.252, pc-kit 0.1.77; plans/discuss-mailbox-wait.md): ГОТОВО is no longer held by a talk, 20 s talk window, 5 s look; next: live check of its criterion («Build» in the plan).
- 2026-12-15 · PC Service is kept short by the built-in auto compact (lower window for its server only), owner «Так»; next: «M: Кастомний компакт PC Service» builds it from «Owner's approval» in [plans/pc-service-idle-move.md](plans/pc-service-idle-move.md).
- 2026-12-11 20:36 · owner does the phone check of one PC entry (in «RosPC korov» press «+», a new PC session must open); owner said «так»; remove when he reports it done or says it failed.

- 2026-12-16 · owner «так»: start «M: Ретро бачить повторну роботу» (IDEAS «Retro sees work rebuilt from scratch across sessions») on the weekly limit reset notice (16:00).
- 2026-12-16 · owner «Так»: start «Retro: ClaudeDevKit» (`rules-kit start`) on the same reset notice.
- 2026-12-16 · defect from L: Job (owner's ask «нехай дев кіт розбереться з цими відключеннями сесій, бо набридло»): a waiting background session is retired after 8 h idle (daemon.log «bg retire e4c20c1f: idle-prompt / settled, idle 8h», 2026-12-14/15), was revived twice, the third time not; its Lead learned only at start. Lead starts «M: Сесії, що зникають без дій» (fix-bug) on the same reset notice. Addition (L: Job, owner «НЕ потрапляють», «я на проблему вказав!!!!»): a session Claude retired after 8 h idle does not show in the Claude app list of stopped sessions, it just vanishes, so the owner cannot resume it himself; L: Job archived the old a12ce66f itself after starting b34b4dea, so what the list showed before is not checked.
- 2026-12-16 · 14 IDEAS entries without a Verdict: one Manager reviews the batch (plugin-backlog.md) on the same reset notice.

## Open questions

- 2026-12-16 · Lead: Запустити сесію «M: Помічник для пошуку витрат» о 16:00? (сесії відповідатимуть про ціну кроку коротко, цифрою з минулих записів) Рекомендую: так - зараз сесії пишуть «не виміряно» або довго шукають самі. (Request from L: Job on the owner's ask, 2026-12-16: a cheap helper for spend-record searches and a rule: the cost of a proposed step comes from past records of the same step; «не виміряно» only for time with no records.)
