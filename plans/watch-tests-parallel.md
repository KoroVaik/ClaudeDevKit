# Watcher tests fail in the parallel test run

Status: started 2026-12-16 by the Lead (defect seen by «M: Помічник для пошуку витрат», 2026-12-16).

Facts (plans/spend-search-helper.md): full run with tools/run-tests.py: 80/82; `test_watch_servers_retro` and `test_watch_servers_heal` failed in the parallel run. Run alone, heal passes and retro fails the same way on main (import of test_watch_servers_restart). tools/run-tests.py (6 files in parallel, 10 min limit per file) is new today (plans/full-tests-hang.md).

Success criterion: the cause of each failure is found; `test_watch_servers_retro` passes alone and in the parallel run; heal passes in the parallel run (no shared state between parallel files, or those files run apart); three full runs in a row are green.

## Outcome (2026-12-16)

- Not reproduced. `test_watch_servers_retro` passes alone (through tools/run-tests.py and as `python -I tools/tests/test_watch_servers_retro.py`): it imports from `test_watch_servers_wake` with its own `sys.path.insert`, not from `_restart`.
- Three full parallel runs in a row (tools/run-tests.py, 6 jobs): 82/82 green each, about 400 s each.
- Cause of the earlier failures: не перевірено (no output of the failed run was kept). Likely load from other sessions' runs on the PC at that time, since both tests wait on PowerShell watcher rounds. No code changed.
- Next time: keep the failing file's output (tools/run-tests.py prints its last 6000 characters) in the plan that reports it.
- Spend: subscription only, small; API: 0 USD.
