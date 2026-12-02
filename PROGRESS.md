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


Open work of the features: `dev-kit-check-docs --open`.

## Open questions

- 2026-12-02 · Lead: Записати: на твої слова Lead прибирає питання лише коли ти прямо сказав, що з ним робити, інакше перепитує? (твоє: «нехай прибирає якщо на 100 відсотків впевнений») Рекомендую: так - сьогодні Lead був упевнений і помилився.
- 2026-12-02 · Lead: Заборонити сесіям у Job пушити, видаляти папки з твоїми даними та міняти налаштування дозволів? (без цього Lead у Job не стартує) Рекомендую: так - пуш там ти й так заборонив, а папки особисті. Show with the exact lines: `Bash(git push*)`, `PowerShell(git push*)`, `Bash(rm -rf applications*)`, `PowerShell(Remove-Item*applications*)`, the same pair for `backups`, `cv`, `data`, `profile`, `Edit(.claude/settings.json)`, `Edit(.claude/settings.local.json)`. After «так»: `.claude/hard-bans.json` in Job and `dev-kit-bans add-approved`, then the folder trust (owner's step), then the `L: Job` row in `servers.psd1`.
