# Split the long watcher wake test

Task of the Lead, 2026-12-19, from the BACKLOG.md item "Split `tools/tests/test_watch_servers_wake.py`: it runs 481 s of the
600 s allowed (2026-12-18)". The full test run hit that limit on 2026-12-18.
Feature: [Wind down work near a usage limit](../docs/features/wind-down-at-weekly-limit.md).

## What to do

- Move the shared harness (the fake `claude`, `sessions.py` and sender, the constants, the setup) into one helper module
  that holds no tests, and the 70 or so tests into several files by theme, so the test runner runs them in parallel.
- `test_watch_servers_fill.py`, `test_watch_servers_retro.py` and `test_watch_servers_schedule.py` import that harness:
  point them at the helper module.
- Update the docs that name the old file (`docs/features/session-mailbox.md`, `start-leads-at-logon-and-heal-them.md`,
  `task-time-left.md`, the comments in other tests).
- First find how the full run starts the files (each alone, how many at once) and where the seconds go: a fixed wait that can
  be shorter without making the result less reliable may be cut too.

## Success criterion

The same tests run as before (the list of test names before and after is equal) and pass; no resulting file runs longer
than about 180 s in the full run; the full run passes; no change under `plugins/`; the item leaves BACKLOG.md.

## Out of scope

The watcher itself, new tests, dropping or weakening a test.

## Result

- The full run starts each file in its own process, 6 at once, 600 s each. The seconds go to process starts (PowerShell,
  Python, the fake sender) in nearly every test; no fixed wait was worth cutting.
- `tools/tests/watch_servers_harness.py` holds the harness; the 70 tests live in `test_watch_servers_events.py`, `_pushes`,
  `_records`, `_move_ask`, `_limit_resume`, `_limit_notices`, `_idle_lead` and `_mail`. Names and bodies are equal to the
  old file's (compared as syntax trees).
- Full run: 98 files in 336 s, all pass; the longest new file takes 88 s (`_limit_notices`). Lint: 0 errors. Not touched:
  `test_watch_servers_restart.py` is now the longest file (206 s).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
