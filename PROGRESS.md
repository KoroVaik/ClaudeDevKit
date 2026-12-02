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

- Retro per project, no weekly retro session (owner, 2026-11-29, «Discuss: weekly-retro-owner»: «якщо все ок - даю згоду на виконання», independent review «ok with small fixes»): each project collects its own signs, its Lead starts and closes its retro when records pile up, causes in other projects' rules go to their owner with urgency, the owner sees only questions in the Lead's status, every 3 days the Lead offers a project report (Pult: all projects), spend signs by cost growth and the biggest consumer. Next: build, large, in steps. Feature: [fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md).
- Idle moves once per growth (owner, 2026-11-30, «Discuss: Логування і будження лідів», «Так» to the short plan): the watchdog moves a session only after it grew 50k tokens over its start, the same for Leads, Managers and «Discuss:» sessions, the failed moves of L: Zhratva and a Manager fixed, Pult included if a throwaway Remote Control session keeps the phone link. Next: build, medium. Plan: [plans/logging-and-wakes.md](plans/logging-and-wakes.md) «Owner's approval». The logging-into-a-database talk is its own «Discuss:» after the weekly limit resets (Wed 2026-12-02 16:00).

- Starts when c/finished-plans is merged (same files; Lead, 2026-12-02; no owner ask): (a) «M: Хибне «сесія зникла»», plans/false-gone.md on c/false-gone; (b) retro 2026-12-02 tasks: a coder cannot wait for a long test (no Monitor, sleep blocked), so a coder's brief gives tests up to 170 s or the caller runs the long test; the retro scan wrongly flags "opus coder" for the arms of the opus-low experiment, so it skips launches listed in experiments.jsonl.

Open work of the features: `dev-kit-check-docs --open`.

## Open questions

- 2026-12-02 · «Lead»: Писати важливість задачі, коли тижневого ліміту лишилось менше 10%? (біля нових і працюючих сесій, «можна і потім») Рекомендую: так - ти сам просив, і це лише підпис.
- 2026-12-02 · «Lead»: Відкласти підказки, які довгі запуски переводити у фон? (зараз нічого не зміниться) Рекомендую: так - потрібен новий код, а випадок лише один.
- 2026-12-02 · «Lead»: Додати правило: перед «сесія впала» Lead перевіряє, чи вона справді мертва? (список сесій вручну він не править) Рекомендую: так - без правила я зупинив живу сесію. (текст правки: plans/false-gone.md на c/false-gone)
- 2026-12-02 · «Lead»: Оновити у твоїх загальних правилах посилання на план про назви ролей? (план видалено, пояснення переїхало) Рекомендую: так - інакше посилання веде в нікуди. (у `C:/Users/korov/.claude/CLAUDE.md`: plans/role-names.md -> docs/features/hand-work-to-the-project-lead.md, «Roles»)
