# Progress

## Built

- `dev-kit` 0.1.163 - the store of records (`dev-kit-records`), the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the per-project retro and the weekly docs upkeep, cost stated as a share of the weekly limit, plugin updates timed by a critical or routine mark, the Windows shell-traps hook, the hook that refuses long foreground commands, the shared Claude API client with its spend log (`dev-kit-api`).
- `web-kit` 0.4.8 - browser checks and the two-stage screen design.
- `unity-kit` 0.2.7 - the Unity bridge, user check, scene sketch, GIFs.
- `pult` 0.1.48 - the hub: leads started at logon, the watcher that wakes sessions only on an event, the lead's move to a fresh session, the status page.
- `rules-kit` 0.1.9 - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` 0.1.12 - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- Built 2026-12-04: closer wait estimates (dev-kit 0.1.173). Left: the check in Zhratva after a few new waits, [plans/wait-estimates.md](plans/wait-estimates.md) point 5.
- Built 2026-12-04: one central API credit balance check before paid calls (dev-kit 0.1.177, spend-kit 0.1.13), [plans/api-balance.md](plans/api-balance.md).
- Built 2026-12-04: the retro reads the owner's and the sessions' messages with a model, runs after 100 messages or 3 days; bare messages between sessions are refused (dev-kit 0.1.176, rules-kit 0.1.11), [plans/retro-gaps.md](plans/retro-gaps.md).
- Built 2026-12-04: a Bash rm -rf with a variable path is refused at once (dev-kit 0.1.175); design review rules after the Zhratva pilot (dev-kit 0.1.178, web-kit 0.4.13); date-bound tests fixed.
- Next: a talk on messages between sessions through a mailbox (BACKLOG.md), if the owner agrees.

Open work of the features: `dev-kit-check-docs --open`.

## Open questions

- 2026-12-04 · «Lead»: Запустити сесію «Discuss: Скринька для повідомлень між сесіями», щоб звичайні повідомлення сесій не переривали роботу? (головна сесія проєкту отримуватиме їх пачкою) Рекомендую: так - ти сам це запропонував, а що саме ти отримаєш, ще не погоджено.

### Питання від ретро

- 2026-12-04 · «Ретро»: Дозволити Lead самому оновлювати робочу гілку сесії, коли основну гілку змінив лише він сам? (менше пересилань між сесіями) Рекомендую: так - зазвичай лише оновлення плану, без накладок.

