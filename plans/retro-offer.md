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
