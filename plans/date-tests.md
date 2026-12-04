# Tests that fail or hang on main

Status: started 2026-12-04 (M: Тести, що падають через дату), a defect the Lead starts itself.

Reported by three Managers on 2026-12-04 (plans/wait-estimates.md, plans/bg-permission-prompt.md, plans/api-balance.md): tools/tests test_retro and test_spend fail on main, likely because a fixed date in them has expired; the watch_servers tests (watch_servers_heal, wake) hang or fail.

Success criterion: the full test suite passes on main with no test tied to today's date (dates made relative or the clock pinned), and no test hangs; each failure's cause is named here.

## Outcome (2026-12-04)

- test_retro (old statuses read as new): the item's fixed seen date 2026-11-20 passed the 14-day expiry (`fixes.EXPIRE_DAYS`), so `items` marked it expired. Fix: the seen date is yesterday.
- test_spend (retro-titled session counts): the fixed stamp 2026-11-19 fell out of the 14 kept days (`DAILY_KEPT`), so its units were dropped. Fix: the stamp is now.
- watch_servers tests: no hang and no failure found. They are slow: restart about 3 min, wake about 4.5 min, heal under 1 min; the full suite took about 15 min. Run module by module (`-m unittest tools.tests.<name>`), heal and rename fail to import their sibling test module; use `discover`. One wake error was seen once in a run cut at 2 min; two later runs passed.
- Checks: the full suite (`unittest discover tools/tests`) passes, 920 s, one skip.
- Not done: other tests still carry fixed November dates; none fails today, but a path with a longer age window (30 or 60 days) could expire the same way later. Not swept.
- Spend: subscription only, no API calls.
