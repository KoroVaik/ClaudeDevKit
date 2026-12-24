# Two defects seen at the rename of MyPC to MyLife

Status: started 2026-12-25 by the Lead.

Both are items at the end of [BACKLOG.md](../BACKLOG.md).

1. The push waiter of a talk (`plugins/dev-kit/scripts/self_push.py`, `detached` / `start_waiter`) is started with the session's
   own folder as its working folder and outlives a stopped session: Windows then refuses to rename or delete that folder. Seen: process
   started 2026-12-24 23:58 in `MyPC/.claude/worktrees/knowledge-base`, alive after `claude stop`. `title_count.py` uses `detached` too.
2. After `claude respawn` a lead's job is named «(Z) L: MyPC», and the Watcher took it for a missing lead: `servers.log`, 2026-12-25,
   DOWN 00:30:39 (stopped on purpose, under a hold), HOLD off 00:33:35, HEAL and STARTED 00:34:53-54 while c73dfddf was live with that name.
   The cause is the Lead's reading of the log, not checked in the code (`plugins/pc-kit/scripts/watch-servers.ps1`, `resume-lib.ps1`
   `Test-LeadEntryName`): check it first, with the other title marks («(2) », «(>) », «(!?) ») and every other place that finds a session by its name.

## Success criterion

- A waiter started from a folder does not keep it: a test renames or deletes that folder while the waiter lives.
- A live lead with any title mark counts as running: no second one is started; a test covers each mark.
- Repository tests and lint pass; versions and release marks are set; both items leave BACKLOG.md.

## Spend

None yet.
