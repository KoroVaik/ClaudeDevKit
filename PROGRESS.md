# Progress

## Built

- `agent-kit` - the common agent rules for every project (user scope): the session-start line with the commit and push settings, the Windows shell-traps hook, the hook that refuses long foreground commands, the scripts folder for console steps, small guards against wasted or risky commands.
- `dev-kit` - the store of records (`dev-kit-records`), the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the weekly docs upkeep, plugin updates timed by a critical or routine mark.
- `web-kit` - browser checks and the two-stage screen design.
- `unity-kit` - the Unity bridge, user check, scene sketch, GIFs.
- `pc-kit` - the PC's machinery (logon start, the Watcher, session start and stop) and the PC Service phone emergency session: leads started at logon, the watcher that wakes sessions only on an event, the lead's custom compact, the status page.
- `rules-kit` - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Live checks of the mailbox, the wait estimates, the retro's picks and
  the silent Lead event turns: each is an item of [the backlog](BACKLOG.md).

Agreed tasks and defects, in order: [BACKLOG.md](BACKLOG.md).

## In flight

- Title marks and the last line of a reply: built 2026-12-18; two live checks are left in [the backlog](BACKLOG.md)
  ([the approved section](plans/talk-title-unknown.md)).
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked), its numbers came by 2026-12-23; point 1 of the build order (quality signals are kept) built 2026-12-23; next, once its signals fill for a few retro runs: point 2 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md).
- 2026-12-23 · «Discuss: Увесь беклог» talks the backlog and the ideas over with the owner in its own chat ([plans/discuss-backlog.md](plans/discuss-backlog.md)).
- 2026-12-24 · For the talk above when it comes to the live checks: 9 of the 11 that needed no owner are closed, with their evidence, in
  [plans/backlog-checks.md](plans/backlog-checks.md); both compact builds are in main. The rest of the backlog waits for an event or the owner.
- 2026-12-24 · «M: Прибирання тестових сесій» ([plans/clean-test-sessions.md](plans/clean-test-sessions.md)), agreed by the owner.

## Open questions

- 2026-12-24 · Lead: Записати: на твій знімок екрана я спершу шукаю, чи нема на ньому помилки? (правила Lead у плагіні dev-kit, пряма правка) (раджу так, бо знімок часто показує саме помилку) ([Lead messages to the owner](docs/features/lead-messages-to-the-owner.md))
  Owner, 2026-12-24, on a screenshot of «(1>) Discuss: Навчальна гра»: «Яка ткт активна задача?»; the Lead named the background programs and missed that the `>` was wrong; then «Ну і?», «Я питав про індикатор стану сесії». Place: `plugins/dev-kit/skills/project-lead/SKILL.md`, the third exception of "Message templates" («**Відповідь:**»).
- 2026-12-24 · Lead: Записувати в журнал на ПК кожну зміну позначки в назві сесії разом з причиною? (додам до задачі про стрілку) (раджу так, бо зараз журнал пише лише частину змін і без причин) ([Session titles show open questions](docs/features/session-titles-show-state.md))
  Owner, 2026-12-24: «То може додати логування до змін станів із вказанням причини зміну стану?». Checked: `servers.log` gets `TITLE <old> -> <new>` only from the Watcher's check, with no reason; a change sent by the hook (`title_count.py`, `send`) is not logged. On «так»: a `ВКАЗІВКА` to «M: Стрілка в назві сесії».
