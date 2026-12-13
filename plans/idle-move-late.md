# The idle-move ask reaches a session after its cache expired

BACKLOG item (defect, picked by the Lead; no owner words), verbatim:

- [ ] Defect: the idle-move ask reaches a session after its cache expired (L: Prishch be4b4984 L374-L381), cause unknown; `plugins/pc-kit/scripts/watch-servers.ps1`.

Related fact: all 6 real idle moves in servers.log ended 52-57 min after the last turn (plans/idle-move-timing.md). Find the cause read-only first (servers.log, the watcher code, the Prishch transcript lines named). Do not stop, move or resume any live session to test.

Success criterion: the cause is found and fixed with a test, or, if it cannot be found from records, the item is left open with what was ruled out and one cheap logging line added that will show it next time.

## Spend

(Manager keeps the spend line here.)
Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Result

Cause (confirmed from records): the watcher's idle clock was min(since last wake, since transcript LastWriteTime). On
2026-12-05 the last turn ended 15:48:33 UTC, the file's write time moved to ~16:16 with no new dated row, so the ask
went at 17:06 (78 min idle, cache miss logged). What touched the file is unknown (Claude Code most likely, assumed).
Fix: `Get-IdleInfo` takes the last row's `timestamp` from the transcript tail (`Get-LastRowTime`), the write time only
when no row has one; an `idle_info` decision logs wake/turn/write minutes. Test:
`test_idle_time_counts_from_the_last_turn_not_a_later_touch_of_the_transcript`. pc-kit 0.1.75.
