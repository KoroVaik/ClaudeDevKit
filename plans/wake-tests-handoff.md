# Two wake tests expect the wrong handoff command order

BACKLOG item (defect, picked by the Lead; no owner words): «two wake tests expect `dev-kit-sessions handoff save --project ...` while the watcher writes `dev-kit-sessions --project ... handoff save`; `tools/tests/test_watch_servers_wake.py:543` and `:655`.»

First check which order `dev-kit-sessions` really accepts. If the watcher's order works, fix the tests; if not, fix the watcher (plugins/pc-kit/scripts/watch-servers.ps1 or its lib) and keep the tests.

Success criterion: the wake tests pass and match the command the watcher really runs; the BACKLOG item is ticked.

## Spend

API: 0 USD (no paid calls).

## Result

Already fixed by commit 793fbc1 (2026-12-11): tests :543 and :655 expect `dev-kit-sessions --project "<folder>" handoff save ...`, the same order the watcher builds ($MoveLine/$FillLine, `{P}` before the subcommand; `--project` is a top-level option of sessions.py). Only the BACKLOG tick was missing.
