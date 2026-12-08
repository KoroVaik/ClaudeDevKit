# UTF-8 hook breaks variable assignments

Status: done 2026-12-08 (dev-kit 0.1.203). Spend: ~1% of the weekly limit, estimate; API: 0 USD.

## Defect (BACKLOG.md)

The UTF-8 hook rewrites `P=/path/python.exe; $P x.py` into `P=/path/python.exe -X utf8; ...`, so `P` stays unset and
`-X` runs as a command; `plugins/dev-kit/hooks/windows-traps.py:32`.

## Success criterion

The hook adds `-X utf8` only where python is run, never inside a variable assignment; a unit test with that command
fails before the fix and passes after. Release with a version bump and its mark; close the BACKLOG entry.
