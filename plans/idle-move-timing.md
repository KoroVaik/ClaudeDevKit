# Check: the idle move ends before the cache expires

Status: started 2026-12-10 by L: ClaudeDevKit.

BACKLOG item: «Check that the idle move's handoff turn ends before the cache expires at 60 minutes (not measured live).» Feature: docs/features/catch-wasted-work.md (line 88 criterion).

Way: from the watcher's own logs (servers.log of pc-kit) and the moved sessions' transcripts, take the real idle moves done so far (MOVE idle sent, handoff saved, the move done), and measure for each: the time from the session's last turn to the end of its handoff turn. Read-only; no live test with the owner.

Success criterion: a table of the real moves with those times and a verdict whether each ended before 60 minutes; the BACKLOG item ticked with the finding, or a defect filed when one did not. If no real move is in the logs, say so and leave the item open.
