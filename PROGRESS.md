# Progress

## Built

- `dev-kit` 0.1.163 - the store of records (`dev-kit-records`), the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the per-project retro and the weekly docs upkeep, cost stated as a share of the weekly limit, plugin updates timed by a critical or routine mark, the Windows shell-traps hook, the hook that refuses long foreground commands, the shared Claude API client with its spend log (`dev-kit-api`).
- `web-kit` 0.4.8 - browser checks and the two-stage screen design.
- `unity-kit` 0.2.7 - the Unity bridge, user check, scene sketch, GIFs.
- `pc-kit` 0.1.57 - the PC's machinery (logon start, the Watcher, session start and stop) and the PC Service phone emergency session: leads started at logon, the watcher that wakes sessions only on an event, the lead's custom compact, the status page.
- `rules-kit` 0.1.29 - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` 0.1.12 - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Closer wait estimates: the check in Zhratva after a few new waits, [plans/wait-estimates.md](plans/wait-estimates.md) point 5.
- Mailbox between sessions: watch the first real batches; open doubts in [plans/mailbox.md](plans/mailbox.md), «Build».
- The leftover `plugins/pult` folder in the main checkout (the untracked stub `hooks/owner-scripts.py`, which running sessions still call) is deleted once every Lead has restarted on dev-kit 0.1.185; then check the owner's phone list shows «PC Service».
- Agreed 2026-12-07: the retro scores every conversation with the owner 1-10 (a Haiku helper marks each owner message high/medium/low/hint), keeps the score history, reads the worst new conversation of each session kind whole, catches what the process-mistake flow missed, checks earlier fixes and improves the flow only where a loss shows twice. Next: a Manager builds it from [plans/retro-talk.md](plans/retro-talk.md), «Owner's approval».
- Agreed 2026-12-08: the owner answers only a session's questions; a bare «так» goes to the last open question; news from helpers and sessions is one line, held while a question is open; every named session carries its link. Next: a Manager builds it from [plans/answer-overlap-talk.md](plans/answer-overlap-talk.md), «Owner's approval», started by the Lead once «M: Організація правил» is merged (both edit the global rules and the project-lead skill). Its point 2 settles the old question «поки твоє питання відкрите, сесія мовчить» (removed from the queue 2026-12-08).
- Agreed 2026-12-08: fewer «сесія чекає» pushes: a «Discuss:»/«Interaction:» session pushes itself once after 40 minutes of the owner's silence (not 5), the Lead pushes for it only when that push failed; «Без змін» after a push stays. Next: a Manager builds it from [plans/push-talk.md](plans/push-talk.md), «Owner's approval» (touches the project-lead skill, like «M: Організація правил»).
- Agreed 2026-12-11: when sessions push: a quiet talk pushes after 5 hours then daily (no 40-minute push); a critical talk (the Lead marks it when someone waits on it) and a Manager waiting on the owner push after 40 minutes, 5 hours, then daily; night pushes shift; every critical item gets its own Lead push; one push format; «Надіслано пуш (час)» in the chat. Next: a Manager builds it from [plans/discuss-when-push.md](plans/discuss-when-push.md), «Owner's approval» (touches the project-lead skill, the self-push hook and the watcher).
- Agreed 2026-12-11, «Discuss: Нові сесії з телефона»: one phone entry «RosPC korov» - PC Service plus «+» for new sessions; «PC New» removed; build in [plans/discuss-phone-sessions.md](plans/discuss-phone-sessions.md), «Owner's approval».
- Built 2026-12-13 (rules-kit 0.1.29), «Discuss: Ретро і його сповіщення»: the retro report lists only changes, offered weekly per project with an interesting change; whole-session analysis in 4 kinds with its cost check; every rule edit a check item; «Retro:»/«Docs:» sessions and the spend no session reads are reviewed; self-fix limits ([plans/discuss-retro-review.md](plans/discuss-retro-review.md)). Next: watch the first runs of `rules-kit pick` and `sweep`; the `dev-kit:second-opinion` helper stays in the backlog.
- Built 2026-12-13 with the retro build, «Discuss: Ретро і прибирання документів»: the weekly docs run hands every rule-text finding to the retro, which fixes it in its next run with no repeat wait; docs items keep a waiting reason and old ones are raised again; the docs check covers every content kind of the standard ([plans/discuss-retro-docs.md](plans/discuss-retro-docs.md)).
- Cleanup due 2026-12-19: drop the old forms kept for old messages and logs: the `Pult server watcher:` event line, the `Pult`/`Пульт` session name in `records/serverlog.py`, the old wake-state keys in `watch-servers.ps1`, the `pult` set alias in rules-kit and the `~/.claude/pult` fallbacks (every place marked «remove after 2026-12-19»).
- Open 2026-12-07, from «Discuss: Тести з тобою поза чатом Lead»: a process-mistake idea for a small rule edit (reviewer, then the owner's yes): «Обговорення не вирішуватиме саме питання, що міняють правила чи твою роботу, а питатиме тебе» (cause: project-lead SKILL.md, Short plan, «settles itself what the owner's words already answer» has no limit).
- Open 2026-12-05: a phone push came when the Lead started «M: Слова питань у перевірці розмов» (opus/medium, fresh worktree, no `--remote-control`); test sessions 7-10 (haiku, main or fresh worktree) gave none; cause unknown, no screenshot. Owner 2026-12-05: «Не проси. Якщо проблема повториться я дам знать» - do not ask; wait for his report.

- Agreed 2026-12-11: a new user-scope plugin `agent-kit` takes the talk style and common process rules with their hooks (from dev-kit and pc-kit); the global rules become the owner's settings; cleanup of repeats and dated quotes. Next: a Manager builds it from [plans/discuss-rules-plugin.md](plans/discuss-rules-plugin.md), «Owner's approval», first checking that a line given at session start reaches helpers and survives compaction.
- Done 2026-12-08: rules organisation built (dev-kit 0.1.206): global rules name no plugin, base rules and message templates in dev-kit, add-on slots, install check; leftovers in BACKLOG.md.

- Agreed 2026-12-13, «Discuss: Написи в англійських відповідях»: on a turn woken by an event a Lead writes no text but the allowed final message (no mid-turn lines, in any language): a reminder line in each Watcher event message, the «Forced output» words cover the whole turn, `lead-reply-form.py` checks every text block, the retro watches misses and false catches. The original question on fixed English labels closed with no change. Next: build from [plans/discuss-english-labels.md](plans/discuss-english-labels.md), «Owner's approval».

Agreed tasks and defects, in order: [BACKLOG.md](BACKLOG.md).

## In flight

- 2026-12-13 · Mailbox without waits built (dev-kit 0.1.252, pc-kit 0.1.77; plans/discuss-mailbox-wait.md): ГОТОВО is no longer held by a talk, 20 s talk window, 5 s look; next: live check of its criterion («Build» in the plan).
- 2026-12-11 20:36 · owner does the phone check of one PC entry (in «RosPC korov» press «+», a new PC session must open); owner said «так»; remove when he reports it done or says it failed.

## Open questions

- 2026-12-13 · Lead: Повторювати питання повністю, коли після нього в чаті вже є 4 повідомлення, твої і мої разом? (цього разу повторилось би о 18:42) Рекомендую: так - твої повідомлення теж відсувають питання вгору. (owner 18:4x: «Давай не 3, а 4, можливо»; the 18:36 case had 5 messages before the waiting line: 3 Lead, 2 owner) (owner, 2026-12-13 18:4x: «треба зробити, щоб в залежності від кількості повідомлень і тексту в чаті питання повторювалось знову, щоб я його не шукав»; on yes: hand to «M: Рядок «Чекаю» після «Готово:»» as ВКАЗІВКА)
