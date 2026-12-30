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

- 2026-12-30, 17:54 · «M: Частка ліміту» (branch `c/limit-share`): the shares of the weekly limit told too high ([plans/limit-share.md](plans/limit-share.md)).
- Hand step, no hurry (reset offer ends 2027-03-09 08:59): the owner looks on the Claude site, Settings, Usage, whether one more Fable reset is there. The offer gives 1-3
  by length of subscription and he pressed one on 2026-12-25. Done when he says what he sees; if one is left: `python -X utf8 plugins/dev-kit/scripts/benefit_alarm.py list`,
  then `not-pressed <key>`, so its reminders run ([Claude updates news](docs/features/claude-updates-news.md)).
- 2026-12-30, 17:51 · The two saving modes are in main ([Save the weekly limit](docs/features/save-the-weekly-limit.md)); «Discuss: Режими економії» was told so and closes with the
  owner's word. After it: delete `plans/economy-modes.md` and the talk's `plans/economy-modes-talk.md`.
- 2026-12-30 · From the retro, not started: a Manager for `unity-kit/operator-background-waits` (a live Unity run, agreed with L: Prishch first; trailer
  `Retro-Item: unity-kit/operator-background-waits`). Settled with L: Prishch, 2026-12-30: no Unity run
  of our own (its editor waits for the owner's licence sign-in). The Manager finds in past transcripts how a run over 180 s ends in a helper, the fix is merged, and Prishch's next
  usual long run from a new session checks it: after the merge write L: Prishch what to look at in the helper's record. Starts after «M: Частка ліміту». The fixes `agent-kit/word-caps-hint-lost` and `dev-kit/lead-context-grows-long` stay with no revert (the
  Lead, 2026-12-30: the count adds unrelated cases).
- Title marks and the last line of a reply: built 2026-12-18; two live checks are left in [the backlog](BACKLOG.md)
  ([the approved section](plans/talk-title-unknown.md)).
- 2026-12-17 · The retro judges cost and quality together and first knows whether each change helped ([plans/discuss-retro-architecture.md](plans/discuss-retro-architecture.md), «Owner's approval»): step 1 built 2026-12-17 (how well a change worked), its numbers came by 2026-12-23; point 1 of the build order (quality signals are kept) built 2026-12-23; next, once its signals fill for a few retro runs (from 2026-12-23 to 2026-12-24 there was 1), the first step of the current goal: point 2 of [docs/features/retro-finds-patterns.md](docs/features/retro-finds-patterns.md).

## Open questions

- 2026-12-30 · Lead: Ранній компакт: з 27 кастомних компактів до 150 тисяч токенів окупились 5, а від 200 тисяч - майже всі. Не робити автоматичного компакту до 150 тисяч?
  (IDEAS.md, "When a custom compact pays off"; [the measurement](docs/findings/custom-compact-payback.md))
- 2026-12-30 · Lead: Картинка під текстом: ти хотів бачити картинку одразу під її текстом, але на телефоні текст перед нею може зникати. Надіслати сюди коротку пробу, щоб ти
  глянув з телефона? (IDEAS.md, "A picture goes under the text it belongs to")
