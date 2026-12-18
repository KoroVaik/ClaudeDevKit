# The weekly retro report is offered with its changes

Task «M: Тижневий звіт ретро не порожній», 2026-12-18. Two defects the Lead met today.

## Now

1. The watcher sends `retro due: report - 10 interesting change(s)` and, once the Lead took the line, runs
   `due --mark report`, which stamps `report_offered` (`plugins/pc-kit/scripts/watch-servers.ps1`, `Invoke-WakeMarks`;
   `plugins/rules-kit/scripts/retro.py`, `REPORT_OFFERED`). The Lead then runs `rules-kit report`, whose window starts at
   that very stamp (`retro_spend.py`, `report_since`), so it is empty: «Змін немає», `offer: none`. The owner never gets the
   offer. Seen 2026-12-18 19:52; `--days 7.2` gave 10 changes.
2. The report lists the same change twice when one change was recorded on two items (points 4 and 5, 7 and 8 of that run),
   and the offer counts them twice.

## Wanted

- A report built after the mark covers the window the due line announced, whichever of the two comes first; a second
  run before the next offer gives the same report. A state written before this change still works.
- One change with the same text shows once and counts once (its share of the limit too).

## Success criterion

Tests: due, mark, report in this order gives the announced changes (fails before); report before the mark too; the next
week's window starts at the last offer, with no change lost or shown again; the same text on two items is one point.

## Also

`report_offered` of Job, Zhratva, Prishch and korov: say in ГОТОВО whether their last offers were lost the same way; change
no state by hand.

## Result (2026-12-18)

- `due --mark report` keeps the offered window (`report_from`, `report_to`); the report shows it until the next offer is
  due, a week later. A report built before its mark ends the window, the next one goes on from there. A second mark
  within the week moves nothing. The first window keeps the start the first `due` gave it.
- An old state (only `report_offered`) gives the 7 days before the stamp.
- The same text on several items is one change with one saving (the larger); a later verdict on the second item does not
  show it again.
- Checked: 5 new tests fail on the old scripts and pass now. Read-only on the real states, the new code gives Job 4
  changes, Zhratva 7, ClaudeDevKit 8 (10 with the doubles).
- Last offers: Job (12-17) and Zhratva (12-18) were lost the same way (`offer: none` after the mark), and come back with a
  plain `rules-kit report` after the merge. Prishch (12-11) was not lost: built with the old `--days 3` before its mark,
  `offer:` had 1 case. korov has never been offered one. No state was changed by hand.
- Limit: a `fix:` line with no `change:` line has only a date, so such a small fix made later on the day of an offer is
  in no report (as before).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD.
