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
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked), its numbers came by 2026-12-23; point 1 of the build order (quality signals are kept) built 2026-12-23 ([plans/retro-quality-signals.md](plans/retro-quality-signals.md)); next, once its signals fill for a few retro runs: point 2 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md).
- 2026-12-23 · The weekly docs run only when the project changed ([plans/discuss-docs-idle.md](plans/discuss-docs-idle.md), «Owner's approval»): built 2026-12-23; next: look at the first run of an active project (`dev-kit-docs scope`), then drop the plan.
- 2026-12-23 · «Discuss: Увесь беклог» talks the backlog and the ideas over with the owner in its own chat ([plans/discuss-backlog.md](plans/discuss-backlog.md)).

- 2026-12-24 · «M: Пауза після компакту» builds the pause after an automatic compact ([plans/compact-waits-for-owner.md](plans/compact-waits-for-owner.md)).
- 2026-12-24 · Held until that merge, since both edit the same rule files: a Manager for the lists of what a compact must keep, by kind of
  session. Approved by the owner; the text for the builder is point 2 of «Owner's approval» in `plans/discuss-backlog.md` on the branch
  `c/discuss-backlog`. It closes the backlog item of [plans/compact-by-session-kind.md](plans/compact-by-session-kind.md); the part for learning sessions goes to L: Job.

## Open questions

- 2026-12-24 · Lead: Видалити на ПК 11 старих робочих папок закритих задач? (усі файли збережені в git) (раджу так, бо вони лише захаращують проєкт і плутають пошук)
  Folders of `.claude/worktrees` (checked by content, 2026-12-24): plain copies discuss-english-labels, pc-service-compact, relayed-status-line, docs-2026-11-29; worktrees retro-2026-12-02, -14, -15, -17, -18, -18-b, -19.
