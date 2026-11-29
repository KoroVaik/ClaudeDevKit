# spend-kit: numbered rounds of one task are not false repeats

Status: started 2026-11-29 by L: ClaudeDevKit, from a `task:` line of Retro: ClaudeDevKit (2026-11-29).

## Task

The retro's line: «у spend-kit додати same_task у signals.py (:92, :462, :521), бо нумеровані раунди дають хибні
повтори». Work split into numbered rounds of one task (for example «раунд 2», «step 3») is counted as repeated work.

## Success criterion

A test with numbered rounds of one task gives no repeat signal; a real repeat still gives one; tests and lint pass;
spend-kit version bumped with its release mark.

## Result

`same_task` in signals.py: same word Jaccard and the same numbers; used by redone and dup_launch. Tests added. spend-kit 0.1.7.

Spend: ~1% of the weekly limit, estimate; API: 0 USD
