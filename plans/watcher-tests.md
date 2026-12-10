# Defect: pc-kit watcher tests fail on main

Status: started 2026-12-10 by L: ClaudeDevKit. BACKLOG.md entry «pc-kit watcher tests fail on main».

Four tests in tools/tests/test_watch_servers_move.py and test_watch_servers_wake.py (idle move asks, clear-turn fallback) fail. Likely after pc-kit 0.1.64 (idle move line now puts --project before the handoff subcommand) or 0.1.63 (wake resend); not checked.

Success criterion: find the cause; fix the code if the code is wrong, or the tests if they assert the old line; the whole tools/tests suite passes; BACKLOG entry ticked.
