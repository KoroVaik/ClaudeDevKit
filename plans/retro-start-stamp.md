# Retro start: a stamp with no session blocks the retro

Source: BACKLOG.md entry «Retro start: a stamp with no session blocks the retro for 6 hours» (found by L: ClaudeDevKit, 2026-12-04).

Problem: `rules-kit start` stamps `retro_started` before `write_run_file` and `spawn`. A start cut off in between leaves
no `Retro: <project>` session, yet `retro_running` blocks every start for START_GUARD_HOURS.

Success criterion: a stamped `retro_started` with no live `Retro: <project>` session does not block `rules-kit start`
or the `retro` due reason; a live session still blocks. A test covers both. Remove the BACKLOG entry when done.
Also: the ClaudeDevKit retro is blocked right now by such a stamp (2026-12-04 19:15 UTC); after the fix the Lead's next due check starts it.

Status: done. `retro_running` past a 10-minute grace counts the stamp only while a `Retro: <project>` session is live
(or the list is unreadable); test `test_a_stamp_with_no_retro_session_does_not_block_a_start`.
Spend: ~1% of the weekly limit, estimate; API: 0 USD
