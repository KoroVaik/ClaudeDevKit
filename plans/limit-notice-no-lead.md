# A limit notice is not lost when no Lead runs

Source: docs/features/wind-down-at-weekly-limit.md, "Open", first item. Owner's «+» on 2026-12-03 to
«Запустити нову сесію «M: Сповіщення про ліміт без Lead»? (інакше попередження про ліміт губиться, коли Lead вимкнений)».

## Success criterion
A limit notice that comes while a project's Lead is not running reaches that Lead when it starts (or is handled
some other agreed way), and is not reported twice; a test covers the stopped-Lead case.

## Status
done 2026-12-03 (pult 0.1.53)

## What was built
- The Pult watcher keeps the last notice of each limit (wake-state.json `LimitLast`) and the threshold each lead got
  (`LimitTold`). Every round `Invoke-LimitCatchUp` sends that last notice to each live lead that has not had it, while
  the reset is still ahead (log LIMIT-NOTICE-LATE). A lead restarted under its name already had it and is not told again.
- Also covered: a lead told of a limit but not live at its reset gets the reset line once it is live (`LimitBack`,
  log LIMIT-BACK-LATE), so the Managers it paused are still woken.
- Tests: three new cases in `tools/tests/test_watch_servers_wake.py` (late start, down at the reset, past the reset
  and the 8-day drop).
- Docs: the feature's acceptance criteria and "Built in", `plugins/pult/README.md` log lines.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
