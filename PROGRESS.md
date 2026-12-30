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

- 2026-12-30, 19:40 · «M: Чому закрився Lead без пам'яті» (branch `c/lead-memory`): why Claude closed leads for low memory at 16:07-16:20 past the memory queue ([plans/lead-closed-low-memory.md](plans/lead-closed-low-memory.md)).
- 2026-12-30, 19:15 · «M: Картинка під текстом» (branch `c/picture-order`): in a reply with pictures each stands right under its text ([plans/picture-order.md](plans/picture-order.md)).
- 2026-12-30, 19:35 · «Discuss: Як часто робити ретро» (branch `c/rare-retro`): step 1 of the cheaper upkeep, with the owner (the proposal: [plans/cheaper-upkeep.md](plans/cheaper-upkeep.md); its task file is on the branch).
- 2026-12-30 · Next to start, after «M: Чому закрився Lead без пам'яті» is merged (both touch the Watcher): step 2 of the cheaper upkeep, a script merges a Manager's finished work and closes its session. The owner: «Два, мабуть, окей, я не знаю, що ти там придумала»; the details are the Lead's.
- 2026-12-30 · Cheaper upkeep: counted and proposed, nothing built; each step waits for its answer in "Open questions" ([plans/cheaper-upkeep.md](plans/cheaper-upkeep.md), «Proposal»).
- Hand step, no hurry (reset offer ends 2027-03-09 08:59): the owner looks on the Claude site, Settings, Usage, whether one more Fable reset is there. The offer gives 1-3
  by length of subscription and he pressed one on 2026-12-25. Done when he says what he sees; if one is left: `python -X utf8 plugins/dev-kit/scripts/benefit_alarm.py list`,
  then `not-pressed <key>`, so its reminders run ([Claude updates news](docs/features/claude-updates-news.md)).
- 2026-12-30 · From the retro: the fixes `agent-kit/word-caps-hint-lost` and `dev-kit/lead-context-grows-long` stay with no revert (the
  Lead, 2026-12-30: the count adds unrelated cases).
- Title marks and the last line of a reply: built 2026-12-18; two live checks are left in [the backlog](BACKLOG.md)
  ([the approved section](plans/talk-title-unknown.md)).
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked), its numbers came by 2026-12-23; point 1 of the build order (quality signals are kept) built 2026-12-23; next, once its signals fill for a few retro runs (from 2026-12-23 to 2026-12-24 there was 1), the first step of the current goal: point 2 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md).

## Open questions

- 2026-12-30 · «M: Дешевше обслуговування»: Перевірка документів: зараз вона йде щотижня в кожному проєкті; рідше - застарілий документ простоїть на тиждень довше. Робити її раз на два тижні й повернути ~1% ліміту?
- 2026-12-30 · «M: Дешевше обслуговування»: Мовчазні сесії: Manager вчасно не написав - Lead прокидається, 122 рази зі 135 даремно; рідше - зайву роботу помітить пізніше. Будити Lead, лише коли Manager стоїть або промовчав тричі, і повернути ~0,5% ліміту?
- 2026-12-30 · «M: Дешевше обслуговування»: Запрошення на співбесіди: Lead проєкту Job щогодини шукає нове запрошення, 98 разів зі 100 його нема; зі скриптом нічого не втратиш. Віддати перевірку скрипту, а Lead будити лише на нове запрошення, і повернути ~0,5% ліміту?
- 2026-12-30 · Lead: Внутрішні питання: я двічі спитав, хто вливає роботу сесій, а ти цього ніколи не бачиш. Записати правило, що такі внутрішні речі Lead вирішує сам? (on «так»: the question reader and SKILL.md «The Lead decides alone»; the two questions «Мовчазні сесії» and «Запрошення на співбесіди» are then the Lead's too)
