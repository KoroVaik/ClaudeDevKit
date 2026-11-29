# Progress

## Built

- `dev-kit` 0.1.153 - the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the per-project retro and the weekly docs upkeep, cost stated as a share of the weekly limit, plugin updates timed by a critical or routine mark, the Windows shell-traps hook, the hook that refuses long foreground commands, the shared Claude API client with its spend log (`dev-kit-api`).
- `web-kit` 0.4.8 - browser checks and the two-stage screen design.
- `unity-kit` 0.2.7 - the Unity bridge, user check, scene sketch, GIFs.
- `pult` 0.1.44 - the hub: leads started at logon, the watcher that wakes sessions only on an event, the lead's move to a fresh session, the status page.
- `rules-kit` 0.1.5 - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` 0.1.9 - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Retro per project, no weekly retro session (owner, 2026-11-29, «Discuss: weekly-retro-owner»: «якщо все ок - даю згоду на виконання», independent review «ok with small fixes»): each project collects its own signs, its Lead starts and closes its retro when records pile up, causes in other projects' rules go to their owner with urgency, the owner sees only questions in the Lead's status, every 3 days the Lead offers a project report (Pult: all projects), spend signs by cost growth and the biggest consumer. Next: build, large, in steps. Plan: [plans/weekly-retro-owner.md](plans/weekly-retro-owner.md) «Owner's approval».

Open work of the features: `dev-kit-check-docs --open`.

## Open questions

- 2026-11-29 · «Lead»: Сесія одразу з першої відповіді дивиться в код, коли обговорюємо, як щось працює? (не чекатимеш після свого «так») Рекомендую: так - ти не чекатимеш, поки сесія почне перевіряти.
- 2026-11-29 · «Lead»: Виправляємо опис: після оновлення будь-якого інструменту (набору правил для веб- чи Unity-проєктів) Lead перезапускається так само, як після оновлення основного? (опис збігатиметься з тим, що робить Pult) Рекомендую: так - Pult уже так робить, хибний лише опис.
- 2026-11-29 · «Lead»: Показати звіт ретро за 3 дні? (файл з тим, що ретро знайшло й виправило) Рекомендую: так - звіту ще не було жодного разу.
