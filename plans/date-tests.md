# Tests that fail or hang on main

Status: started 2026-12-04 (M: Тести, що падають через дату), a defect the Lead starts itself.

Reported by three Managers on 2026-12-04 (plans/wait-estimates.md, plans/bg-permission-prompt.md, plans/api-balance.md): tools/tests test_retro and test_spend fail on main, likely because a fixed date in them has expired; the watch_servers tests (watch_servers_heal, wake) hang or fail.

Success criterion: the full test suite passes on main with no test tied to today's date (dates made relative or the clock pinned), and no test hangs; each failure's cause is named here.
