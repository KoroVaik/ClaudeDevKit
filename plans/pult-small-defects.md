# Two small Pult defects

Status: started 2026-12-03 by L: ClaudeDevKit on its own (defects that are not large).

1. `docs/features/start-leads-at-logon-and-heal-them.md` (Open): `restart-leads.ps1 -Ask` does not ask a busy Lead for
   an extension-only change; `plugins/pult/scripts/restart-leads.ps1`.
2. `docs/features/lead-keeps-running.md` (Open): `test_clear_turn_that_does_not_end_in_time_falls_back_and_stops_the_session_first`
   recorded only the first fake `claude` call once under full-suite load, cause not checked; `tools/tests/` (`test_watch_servers_move`).

## Success criterion

- 1: a busy Lead gets the ask for an extension-only change too; a test covers it.
- 2: the cause of the flaky run is found and fixed (or, if it cannot be reproduced after a fair try, the test is made
  robust to load with the cause named as unknown).
- Both leave their Open lists; pult version bumped with its release mark; tests and lint pass.
- Never stop or restart a running Lead or the Pult watcher on this PC; tests use fakes only.
