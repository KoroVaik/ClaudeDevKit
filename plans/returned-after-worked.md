# The retro's check also counts a problem that returns after its fix worked

Task «M: Повторні проблеми після виправлення», 2026-12-18. From the defect in [the backlog](../BACKLOG.md).

## Now

`rules-kit check` counts the problems that came back only for items with status `fixed`. An item that already got
`worked` and whose problem returns later is not counted there (`plugins/rules-kit/scripts/retro_items.py`).

## Wanted

A problem that returns after `worked` is seen by `check` and shown as returned, so the retro looks at that fix again.
First confirm the defect in the code with one case; keep to [the feature](../docs/features/retro-finds-patterns.md).

## Success criterion

A test with a `worked` item and a later problem of the same cause: `check` counts it (fails before the change, passes
after); an item with no return stays `worked`.

## Not in scope

Steps 2-6 of the feature; any new kind of verdict.

## Status

Status: stopped by the 5-hour limit (until 17:40, 2026-12-18); goes on only after the Lead's `ВКАЗІВКА`.

Done:
- Defect confirmed: `check_command` in `plugins/rules-kit/scripts/retro_items.py` skipped every item not `fixed`.
- Fix: `returned_after_worked` in `fixes.py`; `check` lists a `worked` item again with a `returned after worked:` line
  when problems of its kind and place came after its last `worked` mark. Retro skill, feature doc, backlog line removed,
  rules-kit 0.1.50 with its release mark.
- The new test in `tools/tests/test_fix_impact.py` fails without the fix and passes with it; lint: 0 errors.
- Real data, read only: 3 of 96 `worked` items have returned problems.

Not done (both were stopped before a result):
1. Full test run: `python -I -X utf8 tools/run-tests.py` (background, ~7 min).
2. Rule review of the diff by `rules-kit:rule-reviewer` (`git diff db279154`); fix its confirmed findings.
3. Pull main, resolve conflicts, `python -I -X utf8 tools/release-number.py`.
4. Final commit, `rules-kit change` for the retro skill edit (`rules-kit:edit-rules`, step 7), the spend line here.
5. `ГОТОВО` to the Lead.

Not timed: a full `rules-kit check` on real data did not end within about 6 minutes; whether it was as slow before the
change is not checked.
