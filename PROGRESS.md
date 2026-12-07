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
- Agreed 2026-12-07: brainstorm becomes a conversation mode used in any session for a new idea or a non-trivial solution, ending in a decision; `BACKLOG.md` becomes «Ідеї» (raw ideas) and a new «Беклог» holds one queue of agreed tasks and defects, ordered by the Lead toward the owner's «Поточна ціль» in the product overview. Next: a Manager builds it from [plans/brainstorm-talk.md](plans/brainstorm-talk.md), «Owner's approval».
- Agreed 2026-12-07: the retro scores every conversation with the owner 1-10 (a Haiku helper marks each owner message high/medium/low/hint), keeps the score history, reads the worst new conversation of each session kind whole, catches what the process-mistake flow missed, checks earlier fixes and improves the flow only where a loss shows twice. Next: a Manager builds it from [plans/retro-talk.md](plans/retro-talk.md), «Owner's approval».
- Cleanup due 2026-12-19: drop the old forms kept for old messages and logs: the `Pult server watcher:` event line, the `Pult`/`Пульт` session name in `records/serverlog.py`, the old wake-state keys in `watch-servers.ps1`, the `pult` set alias in rules-kit and the `~/.claude/pult` fallbacks (every place marked «remove after 2026-12-19»).
- Open 2026-12-05: a phone push came when the Lead started «M: Слова питань у перевірці розмов» (opus/medium, fresh worktree, no `--remote-control`); test sessions 7-10 (haiku, main or fresh worktree) gave none; cause unknown, no screenshot. Owner 2026-12-05: «Не проси. Якщо проблема повториться я дам знать» - do not ask; wait for his report.
- Open 2026-12-06, from L: Zhratva with the owner's words: the Lead talks tasks over with the owner in its own chat instead of first opening a «Discuss:» or another session to talk and test there («скажи дев кіт ліду, щоб пофіксив те що ти зараз засмічуєш чат ліда зі мною спілкуючись про задачим замість того щоб попередньо відкрити обговорення або ще якусь сесію де ми б спілкувались і тестили»). Next: triage, then a Manager for project-lead «Push test with the owner» and the hand steps.

Open work of the features: `dev-kit-check-docs --open`.

## Open questions

- 2026-12-06 · «Lead»: Запустити нову сесію «Discuss: Ретро розбирає розмови з тобою»? (ретро знайде, до чого ти придирався) Рекомендую: так - зараз ретро бачить лише окремі репліки, не всю розмову.
- 2026-12-06 · «Lead»: Запустити нову сесію «M: Перевірка довжини відповідей»? (сесії обговорень писатимуть коротше) Рекомендую: так - розбір Zhratva знайшов, що одне правило довжину не тримає.
- 2026-12-07 · «Lead»: Запустити нову сесію «Discuss: Організація правил»? (правила посилатимуться одне на одне, без розкиду) Рекомендую: так - зараз одне правило розкидане по п'яти файлах.
- 2026-12-07 · «Lead»: Запустити нову сесію «Discuss: Питання під час твоєї відповіді»? (сесія не перепитуватиме твоє «так» на вже поставлене питання) Рекомендую: так - нове повідомлення сесії збиває, на що саме ти відповів.

