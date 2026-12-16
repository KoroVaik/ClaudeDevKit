# A move ask lapses when the owner writes again

Status: started 2026-12-16 by the Lead (BACKLOG defect, from the 2026-12-16 ideas review).

BACKLOG item: a watcher move ask stays pending after the owner writes in that session again, so the session is moved mid-talk (Zhratva, «Discuss: Картка нового типу страви», 2026-12-15: asked 13:38 UTC, owner wrote 13:40-14:15, moved 14:26). The ask must lapse once the owner writes after it (`plugins/pc-kit/scripts/watch-servers.ps1`, MoveAsked, `Test-MoveAskDue` ~2169).

Success criterion: a test shows a move ask made before an owner message in that session is dropped (no move until a new ask); the watcher's tests stay green; the BACKLOG item is closed.
