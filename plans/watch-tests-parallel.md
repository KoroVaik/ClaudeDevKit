# Watcher tests fail in the parallel test run

Status: started 2026-12-16 by the Lead (defect seen by «M: Помічник для пошуку витрат», 2026-12-16).

Facts (plans/spend-search-helper.md): full run with tools/run-tests.py: 80/82; `test_watch_servers_retro` and `test_watch_servers_heal` failed in the parallel run. Run alone, heal passes and retro fails the same way on main (import of test_watch_servers_restart). tools/run-tests.py (6 files in parallel, 10 min limit per file) is new today (plans/full-tests-hang.md).

Success criterion: the cause of each failure is found; `test_watch_servers_retro` passes alone and in the parallel run; heal passes in the parallel run (no shared state between parallel files, or those files run apart); three full runs in a row are green.
