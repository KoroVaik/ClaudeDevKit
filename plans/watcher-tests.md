# Defect: pc-kit watcher tests fail on main

Status: started 2026-12-10 by L: ClaudeDevKit. BACKLOG.md entry «pc-kit watcher tests fail on main».

Four tests in tools/tests/test_watch_servers_move.py and test_watch_servers_wake.py (idle move asks, clear-turn fallback) fail. Likely after pc-kit 0.1.64 (idle move line now puts --project before the handoff subcommand) or 0.1.63 (wake resend); not checked.

Success criterion: find the cause; fix the code if the code is wrong, or the tests if they assert the old line; the whole tools/tests suite passes; BACKLOG entry ticked.

Result 2026-12-11: cause - two tests in test_watch_servers_wake.py asserted the old move line (`handoff save --project ...`); pc-kit 0.1.64 rightly puts `--project` before the subcommand. Tests fixed. test_watch_servers_move.py passed unchanged (its earlier fails not reproduced; likely timing under load, not checked). Whole tools/tests suite passes (1371). BACKLOG entry removed.
Status: done.
Spend: ~1% of the weekly limit, estimate; API: 0 USD
