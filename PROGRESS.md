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

- Clean up the old `pult` forms, due 2026-12-19; live checks of the mailbox, the wait estimates, the retro's picks and
  the silent Lead event turns: each is an item of [the backlog](BACKLOG.md).

Agreed tasks and defects, in order: [BACKLOG.md](BACKLOG.md).

## In flight

- Title marks and the last line of a reply: built 2026-12-18; two live checks are left in [the backlog](BACKLOG.md)
  ([the approved section](plans/talk-title-unknown.md)).
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked); next: steps 2-6 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md) once step 1 gives numbers.
- 2026-12-11 20:36 · owner does the phone check of one PC entry (in «RosPC korov» press «+», a new PC session must open); owner said «так»; remove when he reports it done or says it failed.

## Open questions

- 2026-12-18 · «M: Дизайнер бачить зникле» (closed): Відкинути ідею давати дизайнеру виміряні розміри елементів на знімку екрана? (він судить, як зараз) (раджу так, бо порожнє місце в картці він помітив і без розмірів)
  On «так»: remove the entry «web-kit designer: sizes measured by the shot tool» from IDEAS.md.
- 2026-12-18 · «M: Дизайнер бачить зникле» (closed): Хай обговорення завжди питає тебе про зміни правил чи твоєї роботи? (якщо ти ще не сказав «так») (раджу так, бо раз обговорення вже вирішило таке саме)
  On «так»: build the entry «dev-kit discuss: a talk does not settle by itself ...» of IDEAS.md, narrowed as its verdict says. Reader check not done yet.

### Питання від ретро

- 2026-12-18 · «Ретро»: Показати звіт за тиждень: 8 змін у правилах, за якими працюють сесії? (раджу так, бо серед них ті, що виросли з твоїх зауважень)
  On «так»: send `C:/Users/korov/.claude/jobs/e173b177/tmp/retro-report.md` with SendUserFile (or rebuild: `rules-kit report --days 7.2`).
