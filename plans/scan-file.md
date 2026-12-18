# The docs check can read one named file

Task «M: Перевірка документів читає окремі файли», 2026-12-18. From [the backlog](../BACKLOG.md), a small follow-up of
[Tidy the docs once a week](../docs/features/tidy-the-docs-once-a-week.md).

## Now

The profile's `scan` row names only a folder with extensions (`plugins/dev-kit/scripts/check_docs.py`, `_parse_scan`,
`scan_plan`), so broken links and paths in `plugins/dev-kit/messages.md` and `plugins/dev-kit/claude-facts.md` are not
found.

## Wanted

A `scan` row may name one file. This repo's profile names those two files, and what the check then finds in them is
fixed. A row naming a missing file is reported the way a missing folder is.

## Success criterion

A test: a profile with a `scan` row for one file, a broken link in it is reported (not before the change), a neighbour
file is not scanned; folder rows work as before. `dev-kit-check-docs` on this repo gives 0 errors with the two rows.
The description of the row (the script's docstring, docs/tech/project-profile.md) says it.

## Also

Remove the item from BACKLOG.md.

## Result

Done 2026-12-18: a `scan` row without a colon names one file (`_parse_scan`, `scan_plan`). With the two rows the check
found two wrong paths, both in `plugins/dev-kit/claude-facts.md`, and they are fixed. A row naming a missing file is
passed over silently, as a row naming a missing folder is.

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD
