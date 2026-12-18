# Drop the old `pult` forms

Task of the Lead, 2026-12-19, from the BACKLOG.md item "From 2026-12-19: drop the old `pult` forms kept for old messages
and logs". The yes to it was given with the rename; the date it waited for has come.
Feature: [Start leads at logon and heal them](../docs/features/start-leads-at-logon-and-heal-them.md).

## What to do

- Marked places: grep `remove after 2026-12-19` (`plugins/dev-kit/scripts/records/serverlog.py`,
  `plugins/pc-kit/scripts/watch-servers.ps1`, `tools/tests/test_records_sources.py`).
- Unmarked places: the `pult` set alias in rules-kit `subscriptions.py` (`SET_ALIASES`), the `~/.claude/pult` fallbacks in
  agent-kit `owner-scripts.py` (`old_ledger_paths`), dev-kit `records/sources.py` (`watcher_path`), pc-kit `state-lib.ps1` and
  `status-page.py` (`DEFAULT_OUT`), the one-off scripts of finished moves `plugins/pc-kit/scripts/move-from-pult.ps1` and
  `tools/enable-rules-spend-kit.py` with its test, and the `Pult server watcher:` event form in pc-kit `rules/hub.md` (three
  places).
- The Lead's yes to delete tracked files covers only the two one-off scripts above and the test of the second.

## Before removing a fallback

Check read-only that nothing live still needs it: data left only under `~/.claude/pult`, a set still named `pult` in a
project's subscription, a saved state item under an old name, a running session that still calls an old path. One that is
still needed stays: say so in the report. Nothing under `~/.claude` is deleted or moved.

## Out of scope

- The untracked folder `plugins/pult/` of the main checkout: leave it as it is.
- History text (releases.json reasons, findings, dated facts) keeps the old name.
- Restarting the watcher, servers or leads.

## Success criterion

No code reads or accepts a `pult` form except what the check above showed is still needed; the tests of the touched
places pass; the BACKLOG.md item and the Top priorities line of PROGRESS.md no longer name this cleanup.
