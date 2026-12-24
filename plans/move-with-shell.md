# A session with a background shell is moved after its go

Status: in work.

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
