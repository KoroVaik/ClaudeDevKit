# Progress

## Built

- `dev-kit` 0.1.153 - the process skills, generic agents, the documentation standard and its checker, the project lead and its session tools (standard message kinds between sessions, one permission mode with hard bans), the per-project retro and the weekly docs upkeep, cost stated as a share of the weekly limit, plugin updates timed by a critical or routine mark, the Windows shell-traps hook, the hook that refuses long foreground commands, the shared Claude API client with its spend log (`dev-kit-api`).
- `web-kit` 0.4.8 - browser checks and the two-stage screen design.
- `unity-kit` 0.2.7 - the Unity bridge, user check, scene sketch, GIFs.
- `pult` 0.1.44 - the hub: leads started at logon, the watcher that wakes sessions only on an event, the lead's move to a fresh session, the status page.
- `rules-kit` 0.1.5 - the retro: rules checked per subscribed rule set, fixes checked by independent helpers, the rule-edit skill.
- `spend-kit` 0.1.11 - where the weekly limit goes (`spend-kit stats`, weekly totals kept), limit notices to the leads, the Claude API spend log and its weekly reconcile.
- Docs moved onto the documentation standard: [the docs index](docs/README.md).

## Top priorities

- One store of records (owner, 2026-12-02, «Discuss: Логування в базу», «Так» to the short plan): one local base of sessions, wakes, limits and spend of all projects, asked with any filters by any session, gaps recorded, no texts, kept forever with a weekly copy. Next: build, large. Plan: [plans/logging-db.md](plans/logging-db.md) «Owner's approval».

Open work of the features: `dev-kit-check-docs --open`.

## Open questions


### Питання від ретро

- 2026-12-02 · «Ретро»: Показати звіт про автоматичні виправлення за 3 дні? (що змінилось само, без твого запиту) Рекомендую: так - побачиш, які правила змінились без твого запитання.
