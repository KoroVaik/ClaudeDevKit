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

- Logging into one queryable store: discussed with the owner in «Discuss: Логування в базу» (started 2026-12-02, plans/logging-db.md on c/logging-db). The wake-up part of [plans/logging-and-wakes.md](plans/logging-and-wakes.md) is built (2026-11-30).

Open work of the features: `dev-kit-check-docs --open`.

## Open questions

- 2026-12-02 · «Lead»: Коли тижневого ліміту лишилось менше 10%, питати тебе перед стартом довгої роботи? (вона може зупинитись посередині) Рекомендую: так - ти вирішиш сам, поки нічого не почато. (owner, 2026-12-02, in place of the importance label: «може лід має перед стартом перепитать чи дійсно стартувать виконання той чи іншой роботи бо потенцій робота зупиниться через ліміти?»; owner, 2026-12-02: «1 не кожной, а по енційно довгой роботи (бо ліміти паралельно будуть їмти інші сесії або ця сама сесія)»)
- 2026-12-02 · «Lead»: Не робити, щоб чат сам помічав довгі перевірки, через які він мовчить? (список таких перевірок доповнюємо вручну) Рекомендую: так - потрібна нова розробка, а такий випадок лише один. (owner, 2026-12-02: «поясни», «що за пошук?»; BACKLOG «Long commands: suggest new rows from slow runs»)
- 2026-12-02 · «Lead»: Додати правило: перед «сесія впала» Lead перевіряє, чи вона справді мертва? (список сесій вручну він не править) Рекомендую: так - без правила я зупинив живу сесію. (текст правки: plans/false-gone.md)
- 2026-12-02 · «Lead»: Оновити у твоїх загальних правилах посилання на план про назви ролей? (план видалено, пояснення переїхало) Рекомендую: так - інакше посилання веде в нікуди. (у `C:/Users/korov/.claude/CLAUDE.md`: plans/role-names.md -> docs/features/hand-work-to-the-project-lead.md, «Roles»)
- 2026-12-02 · «Lead»: Вносити готову роботу в основну версію, якщо в іншому файлі є чужа незбережена зміна? (зараз вона чекає на тебе) Рекомендую: так - перевірив: чужа зміна лишається на місці. (from L: Prishch, 2026-12-02, owner: «Тікищо була проьлема. Передай її девкіт ліду нехай розбереться»; checked in a scratch repo: `git merge --ff-only` keeps an unrelated dirty file and refuses when the branch changes it; place: project-lead SKILL «Acceptance and merge»)
- 2026-12-02 · «Lead»: Показувати готову, але не внесену сесію як «чекає на тебе», її питання першим? (зараз ти його не бачиш) Рекомендую: так - інакше незрозуміло, що вона стоїть. (from L: Prishch, same request; places: project-lead SKILL «Message templates» states, «Owner queue», urgent)
