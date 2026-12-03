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

## Result

- 1: fixed; a busy Lead behind an extension-only change is asked like a dev-kit change (the request carries the
  installed dev-kit version, as the watcher already does). Test `test_busy_lead_stale_only_in_an_extension_is_asked`.
- 2: not reproduced (24 runs, 8 in parallel, all passed); cause unknown. The fake `claude` retries a refused
  `calls.txt` append (a concurrent `-p` sender call), and the assertion now carries the watcher log so a repeat
  names the step that stopped.
- pult 0.1.52 (routine). Full suite and lint pass.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
