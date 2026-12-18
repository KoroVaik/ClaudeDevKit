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
