# A run stopped with TaskStop no longer counts as running

Task «M: Зупинений прогін не блокує звіт», 2026-12-18. From the defect in [the backlog](../BACKLOG.md).

## Now

`own_runs` in `plugins/dev-kit/scripts/message_kinds.py` counts a background run as finished only on a finish notice.
A run the session stopped itself with TaskStop seems to give none, so its `ЧЕКАЮ` is refused with nothing running (seen
2026-12-18, session `cbcc5048-c481-4aad-b93d-4d376e10e527`: its transcript shows the calls and their results).

## Wanted

A successful TaskStop ends the run for `own_runs`, for a shell run and an async helper. A failed TaskStop does not.

## Success criterion

A test with a transcript in the real form of these lines: started, stopped with TaskStop, no notice - `own_runs` is empty
(fails before the change); a failed stop and a run still going are still listed. Other users of `own_runs` (grep) still
behave right.

## Also

Remove from BACKLOG.md this defect and the item «Hand to L: Zhratva» (handed over by the Lead on 2026-12-18).

## Result

Done 2026-12-18, dev-kit 0.1.291 (routine). `own_runs` drops a run whose id a successful TaskStop result names. The new
test in `tools/tests/test_message_form.py` fails on the old code and passes now; on the real transcript of `cbcc5048` the
list went from one run to none. The other users (`own_run_problem`, `session_works`) read the same list, no change needed.

Spend: <0.1% of the weekly limit, estimate; API: 0 USD.
