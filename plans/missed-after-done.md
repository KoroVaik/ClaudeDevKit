# No `missed` line for a Manager that is done and waits on a review

Status: started 2026-12-17 by the Lead (defect from IDEAS.md entry «dev-kit-sessions check: no `missed` line for a Manager that is done and waits on a review»; owner words and evidence there).

Success criterion: `dev-kit-sessions check` sends no `missed` line for a Manager whose last report was ГОТОВО (it waits on a review or a merge); a test shows it; dev-kit bumped with its release mark; the IDEAS entry gets a `Verdict:` line.

Cause: `session_works` counted an idle Manager as working when a background run of its own was still open and its last letter was not ПИТАННЯ/ЗАСТРЯГ/ЧЕКАЮ; a ГОТОВО did not stop the clock.
Fix: ГОТОВО added to `NOT_WORKING_KINDS` (`plugins/dev-kit/scripts/sessions.py`); test in `tools/tests/test_sessions.py`; dev-kit 0.1.275.
Not covered: a Manager whose turn is busy after ГОТОВО still counts as working (real work, e.g. after a ВКАЗІВКА).
Spend: ~1% of the weekly limit, estimate; API: 0 USD
Status: done 2026-12-17.
