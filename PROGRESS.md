# Progress

## Built

- `dev-kit` 0.1.163 - the store of records (`dev-kit-records`), the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the per-project retro and the weekly docs upkeep, cost stated as a share of the weekly limit, plugin updates timed by a critical or routine mark, the Windows shell-traps hook, the hook that refuses long foreground commands, the shared Claude API client with its spend log (`dev-kit-api`).
- `web-kit` 0.4.8 - browser checks and the two-stage screen design.
- `unity-kit` 0.2.7 - the Unity bridge, user check, scene sketch, GIFs.
- `pc-kit` 0.1.57 - the PC's machinery (logon start, the Watcher, session start and stop) and the PC Service phone emergency session: leads started at logon, the watcher that wakes sessions only on an event, the lead's move to a fresh session, the status page.
- `rules-kit` 0.1.9 - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` 0.1.12 - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Built 2026-12-04: closer wait estimates (dev-kit 0.1.173). Left: the check in Zhratva after a few new waits, [plans/wait-estimates.md](plans/wait-estimates.md) point 5.
- Built 2026-12-04: one central API credit balance check before paid calls (dev-kit 0.1.177, spend-kit 0.1.13), [plans/api-balance.md](plans/api-balance.md).
- Built 2026-12-04: the retro reads the owner's and the sessions' messages with a model, runs after 100 messages or 3 days; bare messages between sessions are refused (dev-kit 0.1.176, rules-kit 0.1.11), [plans/retro-gaps.md](plans/retro-gaps.md).
- Built 2026-12-04: a Bash rm -rf with a variable path is refused at once (dev-kit 0.1.175); design review rules after the Zhratva pilot (dev-kit 0.1.178, web-kit 0.4.13); date-bound tests fixed.
- Built 2026-12-05: mailbox between sessions, delivered by Pult in one batch outside a talk with the owner; «Без змін з HH:MM»; no keep-warm ping, a quiet Lead gets a custom compact (dev-kit 0.1.184, pult 0.1.56, rules-kit 0.1.13), [plans/mailbox.md](plans/mailbox.md). Left: watch the first real batches; open doubts in its «Build».
- Built 2026-12-05: a retro start cut off no longer blocks the retro (rules-kit 0.1.12); word-cap hook hints once instead of blocking (dev-kit 0.1.179); no ЧЕКАЮ during a Manager's own run (dev-kit 0.1.180); the Lead updates a branch itself when main moved only by its plan edits (dev-kit 0.1.183).

- Built 2026-12-05: the phone session «Pult» is now «PC Service», only for emergencies and service on the PC; the watcher is «Watcher»; the plugin `pult` is `pc-kit` with its state folder `~/.claude/pc-kit` ([plans/pult-names.md](plans/pult-names.md), [plans/pult-session-name.md](plans/pult-session-name.md)). Change-over done 2026-12-05 by the Lead (watcher, PC Service, shortcut, owner's global rules). Left: the untracked stub `plugins/pult/hooks/owner-scripts.py` (the owner copied it back; running sessions still call the old hook path) is deleted with the leftover `plugins/pult` folder once every Lead has restarted on dev-kit 0.1.185; check the owner's phone list shows «PC Service».
- Agreed 2026-12-07: long phone tests and hand steps with the owner leave the Lead's chat for a new «Interaction:» session that talks with the task session directly; «Interaction:» and «Discuss:» push themselves after 5 minutes, the Lead after 40. Next: a Manager builds it from [plans/owner-tests-talk.md](plans/owner-tests-talk.md), «Owner's approval» (the owner's global CLAUDE.md model line needs his yes to the exact edit).
- Agreed 2026-12-06: a clearer retro report (summary of concrete cases, two-line title, two clean tables, plain problem names, the Lead's offer names the spend and the cases). Next: a Manager builds it from [plans/retro-report-talk.md](plans/retro-report-talk.md), «Owner's approval».
- Cleanup due 2026-12-19: drop the old forms kept for old messages and logs: the `Pult server watcher:` event line, the `Pult`/`Пульт` session name in `records/serverlog.py`, the old wake-state keys in `watch-servers.ps1`, the `pult` set alias in rules-kit and the `~/.claude/pult` fallbacks (every place marked «remove after 2026-12-19»).
- Open 2026-12-05: a phone push came when the Lead started «M: Слова питань у перевірці розмов» (opus/medium, fresh worktree, no `--remote-control`); test sessions 7-10 (haiku, main or fresh worktree) gave none; cause unknown, no screenshot. Owner 2026-12-05: «Не проси. Якщо проблема повториться я дам знать» - do not ask; wait for his report.

Open work of the features: `dev-kit-check-docs --open`.

## Open questions

- 2026-12-06 · «Lead»: Запустити нову сесію «Discuss: Тести з тобою поза чатом Lead»? (там обговоримо всі випадки) Рекомендую: так - є випадки без сесії задачі, їх треба продумати.
- 2026-12-06 · «Lead»: Запустити нову сесію «Discuss: Переосмислити брейншторм»? (брейншторм охопить і мокапи) Рекомендую: так - зміна торкається кількох правил, треба проговорити. (Від «Discuss: Відгуки в застосунку», Zhratva, слова власника: «Передай DevKit ліду, що треба переосмислити ідею брейнсторму, бо щось вона дуже обмежує все.», «брейншторм - це і є накидування ідей, і мокапи теж; дивно, що це не кавериться брейнштормом», «це ж основи, треба брейнстормити, як вона працюватиме».)
- 2026-12-06 · «Lead»: Запустити нову сесію «Discuss: Ретро розбирає розмови з тобою»? (ретро знайде, до чого ти придирався) Рекомендую: так - зараз ретро бачить лише окремі репліки, не всю розмову. (Owner, 2026-12-06: «Чи наше ретро покриває флоу в перевірки повної сесії, тобто стилю спілкування, що можна покращити в спілкуванні, до чого я придирався і так далі. Тобто, щоб виявлялася сесія із надмірною кількістю повідомлень або по якимось ключовим словам, не знаю. І така сесія детальніше перевірялася, ніж інші.» Checked: rules-kit flags single owner messages (packets.py:50-52, message-reader) and finds one rule line per part; no per-session score, no whole-conversation review, no swear words.) (Від L: Zhratva, слова власника: «скажи дев кіт ліду, щоб пофіксив те що ти зараз засмічуєш чат ліда зі мною спілкуючись про задачим замість того щоб попередньо відкрити обговорення або ще якусь сесію де ми б спілкувались і тестили»; triage branch 3, then a Manager for project-lead «Push test with the owner» and hand steps.)

