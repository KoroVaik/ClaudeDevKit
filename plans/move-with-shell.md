# A session with a background shell is moved after its go

Status: done, handed in 2026-12-24.

Spend: ~0.4% of the weekly limit, estimate; API: 0 USD

Defect, reported by L: Job, 2026-12-24. The owner noticed it himself in «Discuss: Навчальна гра» (Job,
019e2e80-a439-4cc7-9ec8-d8951ef8a3a3) and asked why its compact never came.

## What happened

`servers.log`, 2026-12-23 (as L: Job reports it): 19:56:46 FILL-ASKED, 21:34:23 HANDOFF-WAIT (busy), then nothing for 5 hours;
the go marker still stood.

## Cause (read in code by the Lead and L: Job, not reproduced)

- `plugins/pc-kit/scripts/watch-servers.ps1`, `Get-TaskMoveWhy`: a go marker is moved whatever the session does only when
  `Test-WatcherAskedGo` is false. For a fill ask that function answers true with no time limit, so the go waits for status `idle`.
- A session with a running background shell (a dev server, a file watcher) always shows `busy`
  (`plugins/dev-kit/claude-facts.md`, "A session with a background shell shows as busy"), so `idle` never comes.
- HANDOFF-WAIT is logged once and nobody is told.
- Not checked: whether the idle `MOVE` ask and a Lead's own move are hit the same way.

## Success

- A session whose go answers a watcher ask and that only has background shells running (no turn, no helper) is moved soon
  after its turn ends. A session in the middle of a turn or with a running helper is still not cut.
- A go that waits too long for any other reason reaches someone who can act (the session or its Lead), once.
- The same holds for the idle ask and for a Lead, if they are hit.
- What happens to the background shells of a moved session is known and stated; the new session learns which ones to start again.
- Watcher tests cover the cases; a test fails on the old code.

## Near this work

«Discuss: Увесь беклог» (branch `c/discuss-backlog`, `plans/discuss-backlog.md`, point 1) plans a later change of `Invoke-TaskMove`:
the new session stays paused after an automatic compact. Not part of this task; do not build it, and keep this change small.

## Checked

- The cause holds: `servers.log` has FILL-ASKED 19:56:46, HANDOFF-WAIT (busy) 21:34:23, no move until a new go at 02:41:48
  on 2026-12-24 (moved 02:42:08, when the session was idle). A throwaway session with a background command stays `busy` in
  `claude agents` after its turn; its process file says `shell`.
- A second defect beside it: background commands outlive `claude stop`, so after the `/clear` the list never says `idle`
  either. The move then waited 120 s and fell back with the old context kept (that session, 18:54:44, MOVE-FALLBACK).
- The Lead is hit the same way: a go that answers the idle ask, and a saved handoff. The idle ask itself is sent only to a
  session the list shows idle, so one with a server never gets it (not changed: it costs a cold wake, nothing is stuck).

## Built

- At rest = idle, or the turn is over and only background commands run (`Test-SessionAtRest` in `resume-lib.ps1`); used
  by both moves. The end of the `/clear` turn is seen with a command running too.
- The commands go on running in the moved session; the load prompt names each with its id (`Get-ShellNote`). Live: the
  moved session stopped its command by that id.
- A go that waits 15 minutes: MOVE-WAITS in the log and one line `move waits: ...` to the Lead (its own move: itself).
- The two asks say that a running server is no reason to wait.
