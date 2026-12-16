# The over-cap hint reaches the session

Status: done 2026-12-16; started 2026-12-16 by the Lead (BACKLOG defect found by «Retro: ClaudeDevKit», 2026-12-16, marked first).

BACKLOG item: the over-cap hint often never reaches the session; likely cause, not verified: `plugins/agent-kit/hooks/word-caps.py:283` reads the transcript at Stop before the last reply is written (`mistake-form.py` takes `last_assistant_message`).

Success criterion: the cause is checked; a reply over the word caps gets the hint at Stop every time (a test with the Stop input as the host sends it); hook tests green; the BACKLOG item is closed; agent-kit version bumped with its release mark.

## Result

- Cause: `word-caps.py` ignored the host's `last_assistant_message` in the Stop input and read only the transcript; the new tests (reply only in `last_assistant_message`) fail on the old code. That the transcript lags the last reply at Stop is not verified (no record), but the fix no longer depends on it.
- Fix: the hook takes `last_assistant_message` first, the transcript as fallback (as `mistake-form.py`). Two tests added; agent-kit 0.2.15.
- Spend: ~1% of the weekly limit, estimate; API: 0 USD
Full test suite hung over 14 min (stopped); word-caps and mistake-form tests green.
