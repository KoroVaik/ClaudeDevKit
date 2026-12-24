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
- 2026-12-23 · «Discuss: Увесь беклог» talks the backlog and the ideas over with the owner in its own chat ([plans/discuss-backlog.md](plans/discuss-backlog.md)). Idea 1 (the status page) is put off, ideas 2 (own sub-sessions of a task) and 3 (retro decisions shared across projects) are dropped, idea 4 is agreed as point 3 (the retro marks bad orders between sessions) and goes to the Lead to build; next: idea 5, then the live checks.
- 2026-12-24 · For the talk above when it comes to the live checks: 9 of the 11 that needed no owner are closed, with their evidence, in
  [plans/backlog-checks.md](plans/backlog-checks.md); both compact builds are in main. The rest of the backlog waits for an event or the owner.

## Open questions

- 2026-12-24 · Lead: Записати: тестова сесія після перевірки прибирає всі свої рядки зі списку на телефоні? (плагін dev-kit, окрема сесія) (раджу так, бо зараз прибирається лише останній рядок) ([Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md))
  Owner, 2026-12-24, on a screenshot of the phone list with 4 dead «M: Probe broken» lines (now archived): «Хтось наплодив смітника і не прибрав за собою». Cause: «M: Перевірки беклогу без тебе» killed and resumed two throwaway sessions; each new process made a new Remote Control entry, the job state keeps only the last id. `GET /v1/code/sessions?limit=100` lists the open entries with title and connection, so `dev-kit-sessions archive` can find a session's dead entries by title; the rule (`dev-kit:manager`, «A Manager that starts a test `claude remote-control` server») covers only test servers.
