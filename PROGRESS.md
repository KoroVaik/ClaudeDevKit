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
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked); next: steps 2-6 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md) once step 1 gives numbers.
- 2026-12-23 · «M: Один вимикач для автоматичних запусків» works on [plans/automatic-starts-switch.md](plans/automatic-starts-switch.md).
- 2026-12-23 · The weekly docs run only when the project changed ([plans/discuss-docs-idle.md](plans/discuss-docs-idle.md), «Owner's approval»): built 2026-12-23; next: look at the first run of an active project (`dev-kit-docs scope`), then drop the plan.
- 2026-12-23 · Held until «M: Один вимикач для автоматичних запусків» merges (it edits the same files): a Manager on the structure of the often-fixed scripts: rules-kit `retro.py`, `fixes.py`; dev-kit `sessions.py`, `self_push.py`, `unchanged_line.py`; agent-kit `values.json` (3-7 fixes in 30 days) (item ClaudeDevKit/weak-code-scripts).
- 2026-12-23 · pc-kit 0.1.100 (read letters no longer block the Lead's idle compact): look for MAIL-READ / MAIL-MOVED lines after 16:32 in the watcher's log, then drop this line.

## Open questions

none
