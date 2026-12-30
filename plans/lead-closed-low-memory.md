# A lead was closed for low memory: why the memory queue did not prevent it

Owner, 2026-12-30: «сьогодні сесія оця Lead потухла через те, що не вистачило пам'яті, і відповідно Клод затушив рандомну сесію оцю. Виявилась вона оцею, могла бути
будь-яка інша, але суть в тому, що чомусь не спрацював механізм, який виділяє пам'ять. Коротше, треба буде теж розібратися.»
The feature: [Share the PC's memory between projects](../docs/features/share-pc-memory-between-projects.md).

## Seen by the Lead (logs of 2026-12-30, local time; daemon.log is one hour behind)

- `~/.claude/daemon.log`: Claude closed idle pinned sessions for low memory at 16:07 (932 MB free), 16:09, 16:11 (681 MB free at 16:12) and 16:20; L: ClaudeDevKit (e173b177) at 16:11 and 16:20.
- `~/.claude/pc-kit/logs/servers.log`: the owner's stop of everything ended at 16:00 and the weekly limit came back. From 16:00:50 to 16:12 `START-SCRIPT run` started or woke the
  leads one after another (LIMIT-BACK), L: Prishch at 16:12 with under 1 GB free. The returns after a close did wait (`HEAL-WAIT ... place 1 in the queue`).
- `~/.claude/pc-kit/memory/memory.log` has no STARTED line of those leads, and its first line of the day read so far is 16:29 (the ones from 16:00 were not looked for).
- Hypothesis, not checked: the starts of leads after a stop or a limit reset pass the queue or count as «carries its own memory»; or they were let through and then grew past the counted size;
  or the shortage came from what the queue does not count (Docker's `vmmemWSL` 2.8 GB, Chrome, `powershell` 2.9 GB in 22 processes at 16:25, 41-44 `claude` processes with 5-6.6 GB).

## What to do

1. Find the cause for each of the four closes: who took the memory between 16:00 and 16:21, which start did not ask, what the queue counted against what was really held.
2. Fix the cause so that a session at rest is not closed by Claude after a mass start (the end of a stop, a limit reset, a PC start). What cannot be prevented is named with its reason.
3. Tests that replay this start; the feature file and the README say what changed.

## Success criterion

- A replay of the starts of 16:00-16:12 with the memory of that time: the leads start one by one and at least 1.5 GB stays free after each, or they wait in the queue.
- Each of the four closes has its cause with a log line, or «not checked» with what is missing.

## Found (2026-12-30)

Free memory from the PC log (`~/PCLogs/pc-2026-12-30.csv`), starts from `~/.claude/pc-kit/memory/memory.log`, closes from `~/.claude/daemon.log`.

- The queue did run and did ask. The leads were not new starts: each `START-SCRIPT` was a restart of a running lead (`settled (killed)`, then `spawned`),
  which never asks by the agreed rule. The Lead's `STARTED` lines exist: from 16:01:43.
- From 16:01:43 to 16:03:45 the queue let 8 new sessions start (5 retros, 3 managers), a ninth at 16:04:54. Each was counted as 381 MB for 3 minutes: that is
  the Claude process alone. What a session at work runs (builds, node, python, test runs, Docker, the antivirus scan of them) was not counted.
- Free memory: 7.2 GB at 16:00:46, 2.5 GB at 16:04:17, 1.0 GB at 16:06:23. All `claude` processes together grew by only 1.5 GB of these 6.2 GB.

| Close | Free then | What took the memory (record) |
|---|---|---|
| 16:07:54, two sessions | 0.9 GB | the 9 starts at work: `MsMpEng` 1.5 GB, Docker 1.4 GB, builds and backend tests of a Zhratva helper from 16:06:32, a full test run of this repo from 16:06:56 |
| 16:09:54, L: MyLife | 1.0 GB | the same, plus Docker growing from 1.4 to 2.4 GB (integration tests, 16:07:31 to 16:12:23) |
| 16:11:54, L: ClaudeDevKit | 0.9 GB | the same: Docker 2.8 GB, a second full test run from 16:11:04 |
| 16:20:54, three leads | 1.1 GB at 16:20:24 | full test runs of this repo from 16:14:41 and 16:19:02 (`powershell` 1.6 GB), Docker 2.3 GB; two of the leads had come back at 16:09 and 16:14 |

How much each program gave of the shortage is not split further: the PC log keeps only the three largest.

## Fix (Lead's yes, 2026-12-30)

A new session (not a talk with the owner, not a return) counts as 1 GB for 10 minutes, in place of 0.4 GB for at most 3. A model of the same
starts on the PC log (growth per session assumed 450 to 690 MB, not measured apart): lowest free memory 1.5 GB in place of 0.4-0.5 GB; 3-4 sessions start at
once, the rest from 16:06 to 16:34.
Not prevented: a session at work may start a build or tests at any time, with no ask, and use up the memory by itself.

## State

Done: pc-kit 0.1.124 (the queue) and `tools/run-tests.py` (its own commits). The replay test fails with the old numbers (0.4-0.7 GB free) and passes with
the new ones (1.5 GB and more). A new session idle 2 minutes after its start gives its promise back.
The 1 GB is an assumption: no record holds a session's growth with its processes. One look at the PC on 2026-12-30 at 19:37 showed 260-700 MB for
sessions at work, without Docker and the antivirus.
A side effect: after a reset five sessions may wait at once, and then the agreed push about memory comes.
Not checked: a real mass start; the next weekly reset shows it (`memory.log`, `daemon.log`).
Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
