# A test that hangs the full suite

Status: started 2026-11-29 by L: ClaudeDevKit; owner «Так» to «запустити сесію «M: Тест, що зависає»? (повна перевірка
знову закінчуватиметься)».

## Task

On 2026-11-27 «M: Дублі в ретро» reported that the full test suite did not finish in 8 minutes: it hung in a test
outside the retro (which one was not checked; `plans/retro-dedupe.md`). Find the test that hangs, find why (a wait on
a process, a network call, a lock, a prompt), and fix the cause; add a time limit so one test cannot hang the run.

## Success criterion

The full suite (`tools/tests`, as the repo runs it) finishes with all tests passing; a test that would hang fails on
its time limit instead.

## Result (2026-11-29)

- No test hangs. The full suite just runs about 9-10 min (1046 tests, many start PowerShell), so an 8-10 min
  outer limit cut it mid-run, which looked like a hang in `test_watch_servers_wake`.
- Slowest test `test_idle_registry_session_is_asked_to_move_with_its_own_session_id` took 68 s: its "handoff
  marker" case waited the watcher's default 60 s stop wait. It now passes `-HandoffStopWaitSec 1`: 9 s.
- New `tools/tests/test_time_limit.py`: every test of the suite runs under a 180 s limit (env
  `DEV_KIT_TEST_LIMIT_SEC`, 0 = off); past it faulthandler prints the stacks and the run exits with an error.
  Checked with a sleeping test and a 3 s limit: exit 1.
- Full suite after the fix: 1047 tests OK in 552 s.
- Seen once under full-suite load, not reproduced (3 single runs and the next full run passed):
  `test_watch_servers_move...test_clear_turn_that_does_not_end_in_time_falls_back_and_stops_the_session_first`
  recorded only the first fake `claude` call. Possibly flaky under load; cause not checked.
- Spend: ~2% of the weekly limit, estimate; API: 0 USD.
