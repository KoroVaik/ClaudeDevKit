# Check: the idle move ends before the cache expires

Status: started 2026-12-10 by L: ClaudeDevKit.

BACKLOG item: «Check that the idle move's handoff turn ends before the cache expires at 60 minutes (not measured live).» Feature: docs/features/catch-wasted-work.md (line 88 criterion).

Way: from the watcher's own logs (servers.log of pc-kit) and the moved sessions' transcripts, take the real idle moves done so far (MOVE idle sent, handoff saved, the move done), and measure for each: the time from the session's last turn to the end of its handoff turn. Read-only; no live test with the owner.

Success criterion: a table of the real moves with those times and a verdict whether each ended before 60 minutes; the BACKLOG item ticked with the finding, or a defect filed when one did not. If no real move is in the logs, say so and leave the item open.

## Result (2026-12-10)

Source: `~/.claude/pc-kit/logs/servers.log` and `servers.log.old` (UTC). An idle move = a MOVE-ASKED line followed by a MOVE line of the same session. Time to end = idle minutes at the ask (floored, so up to +1 min) + gap from MOVE-ASKED to MOVE (the MOVE line is written after the handoff turn ended).

| Session | Asked (UTC) | Idle at ask | Move logged | Gap | Total |
|---|---|---|---|---|---|
| M: Чистка завершених планів 92c722d7 | 11-29 21:56:16 | 51 | 21:57:33 | 1.3 | 52-53 |
| same | 11-29 23:48:28 | 51 | 23:49:45 | 1.3 | 52-53 |
| same | 11-30 01:40:44 | 51 | 01:46:15 | 5.5 | 56-57 |
| same | 11-30 03:36:42 | 50 | 03:42:17 | 5.6 | 55-57 |
| Discuss: Відгуки в застосунку f4bfa819 | 12-07 00:19:10 | 50 | 00:25:05 | 5.9 | 56-57 |
| M: Відгуки в застосунку 4235c510 | 12-07 03:22:05 | 51 | 03:25:42 | 3.6 | 55-56 |

Verdict: every real idle move ended before 60 min; worst case about 57 min, a 3-minute margin. MOVE lines with no MOVE-ASKED before them (12-08, 12-09, 12-10) are moves the session started itself, not idle moves, and are left out. Most MOVE-ASKED lines for leads have no MOVE after them (no move happened); that is outside this check.

Spend: subscription only, no API calls.
