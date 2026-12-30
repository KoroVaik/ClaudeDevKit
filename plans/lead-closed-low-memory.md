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

## State

Not started.
