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

## Result (2026-12-19)

- Check before removal, read-only: nothing live needs an old form. `~/.claude/pult` holds only an empty `relay` folder; the
  store has imported all old log files to the end; no saved wake item, rule set, subscription or `Retro-Item` trailer uses
  the old name; `pult@korov-dev` in the owner's settings is `false`; every running session started after the rename.
- Removed: every place listed above, plus the `pult` key in pc-kit `plugin-versions.ps1`. The pc-kit description in
  `plugin.json` and `marketplace.json` now says "PC Service session".
- Kept: history text, `known_gone_paths` in dev-kit `base-rules.json` (the docs check needs it for history notes), and
  `test_state_lib.py`, rewritten to prove the state folder is `pc-kit` and nothing is moved.
- Left for the owner, not touched: the empty folder `~/.claude/pult` and the `pult@korov-dev` line in his settings.
- Checks: lint 0 errors; the 28 affected test files and `test_watch_servers_wake.py` (70 tests, in four parts) pass; an
  independent review found no problems. Not run: the live watcher on the new code.
- Spend: ~0.2% of the weekly limit, estimate; API: 0 USD.
