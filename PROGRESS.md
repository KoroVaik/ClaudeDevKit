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

- 2026-12-30, 16:02 · Three agreed builds run in Manager sessions: the new look of questions ([plans/question-context.md](plans/question-context.md)), the two saving modes
  ([plans/economy-modes.md](plans/economy-modes.md)), the retro's search for repeats in rules ([plans/rule-repeats.md](plans/rule-repeats.md)). Next: a Manager for
  the new entries of IDEAS.md after the look of questions is merged (the same rule file), then the reset reminders ([plans/limit-reset.md](plans/limit-reset.md)).
- Title marks and the last line of a reply: built 2026-12-18; two live checks are left in [the backlog](BACKLOG.md)
  ([the approved section](plans/talk-title-unknown.md)).
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked), its numbers came by 2026-12-23; point 1 of the build order (quality signals are kept) built 2026-12-23; next, once its signals fill for a few retro runs (from 2026-12-23 to 2026-12-24 there was 1), the first step of the current goal: point 2 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md).

## Open questions

- 2026-12-30 · «M: Режими економії»: Лишити в режимі економії тільки ці автоматичні запуски? (решта чекає до скидання ліміту) (раджу так, бо все вимкнене може почекати до скидання)
  - працює: готова робота, питання чи збій сесії будять її Lead
  - працює: продовження сесії після 5-годинного ліміту чи помилки Claude
  - працює: кастомний компакт сесії, що мовчить 50 хвилин або переповнена
  - працює: попередження про близький ліміт і пуш про сам режим
  - вимкнено: ретро, щотижневе прибирання документів, пошук вакансій за розкладом, таймери сесій
  - вимкнено: новини Claude, нагадування про питання без відповіді, перезапуск Lead на нову версію
  - у суперекономії вимкнено все, крім кастомного компакту сесій, які він лишив

### Питання від ретро

- 2026-12-30 · «Ретро»: Ретро ClaudeDevKit за тиждень: 2 зміни у роботі сесій. Показати? (раджу так, бо побачиш, що змінилось у роботі сесій) (report: run `rules-kit report --project <root> --out <file>.html` again)
