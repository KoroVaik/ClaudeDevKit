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

- 2026-12-30, 21:10 · «M: Ретро по частинах» (branch `c/retro-parts`): the retro split into a daily cheap read, fixing runs only when needed and a weekly deep reading ([plans/discuss-rare-retro.md](plans/discuss-rare-retro.md), «Owner's approval», point 2; task file `plans/retro-in-parts.md` on the branch).
- 2026-12-30, 21:24 · Held by the Lead: this project's retro (`retro due: retro - 100 new messages`). The count of messages stops being a reason in the agreed design, and «M: Ретро по частинах» edits the retro's own files now. Start it once that is in main, if the new conditions say so; a `critical` line is not held.
- 2026-12-30, 20:42 · Owner: the custom compact in a talk with him is crooked, sort it out. The process is looked through; one question to him is open, then a Manager builds it ([plans/compact-process.md](plans/compact-process.md)).
- 2026-12-30, 20:55 · «Discuss: Дизайнер для будь-якої сесії» (branch `c/designer-any`): how a UI/UX designer works in any session; owner: «Друге так» ([plans/designer-in-any-session.md](plans/designer-in-any-session.md)).
- Hand step, no hurry (reset offer ends 2027-03-09 08:59): the owner looks on the Claude site, Settings, Usage, whether one more Fable reset is there. The offer gives 1-3
  by length of subscription and he pressed one on 2026-12-25. Done when he says what he sees; if one is left: `python -X utf8 plugins/dev-kit/scripts/benefit_alarm.py list`,
  then `not-pressed <key>`, so its reminders run ([Claude updates news](docs/features/claude-updates-news.md)).
- 2026-12-30 · From the retro: the fixes `agent-kit/word-caps-hint-lost` and `dev-kit/lead-context-grows-long` stay with no revert (the
  Lead, 2026-12-30: the count adds unrelated cases).
- Title marks and the last line of a reply: built 2026-12-18; two live checks are left in [the backlog](BACKLOG.md)
  ([the approved section](plans/talk-title-unknown.md)).
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked), its numbers came by 2026-12-23; point 1 of the build order (quality signals are kept) built 2026-12-23; next, once its signals fill for a few retro runs (from 2026-12-23 to 2026-12-24 there was 1), the first step of the current goal: point 2 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md).

## Open questions

- 2026-12-30 · Lead: Компакт у розмові: сам напис не зупинить компакт, поки ти ще пишеш. Ставити напис останнім рядком і починати компакт лише з твого повідомлення (відповідь за ~40 с)? (on a yes: [plans/compact-process.md](plans/compact-process.md))
