# The full test run of tools/tests hangs

Status: done 2026-12-16.

Facts (from Manager reports, 2026-12-16): «M: Розбір нових ідей плагінів» showed «Повний прогін тестів, ~3 хв» for over 10 min and stopped it; «M: Підказка про довгу відповідь»: «повний прогін tools/tests завис понад 14 хв (зупинив)». Earlier the same day «M: Визнання помилки за формою» passed a full run. Which test hangs and why: not checked.

Success criterion: the cause is found (the test or tests that hang, and why: a wait on a live server, a lock, a prompt, a missing timeout); the full run finishes in its usual time in a fresh worktree; a hanging test can no longer hang the whole run unseen (a per-test time limit or similar); tests green.

## Result (2026-12-16)

- Cause: no test hangs. The full run one file after another now takes over 20 min, not ~3: the watcher tests
  start PowerShell many times (`test_watch_servers_wake` ~5 min, `_restart` ~3.5 min, `_handoff` ~2 min, `_move`,
  `_heal`, `start_servers_handoff`, `_schedule` 1+ min each). Sessions stopped it at 10 and 14 min as "hung".
  Checked: each file alone, with verbose output; every file passes and keeps printing.
- Fix: `tools/run-tests.py` runs each file in its own process, 6 at once, the slow watcher files first, with a
  10 min limit per file (past it the file's process tree is stopped and the file is named). Output goes to temp
  files, so a leftover child holding a pipe cannot block the run. Full run in this worktree: 82 files in 400 s, OK.
- README "Develop" and the dev-kit manager skill now name it; dev-kit 0.1.266.
- Not changed: CI keeps `unittest discover` (Linux, no time pressure).
- Spend: subscription only, no API calls.
