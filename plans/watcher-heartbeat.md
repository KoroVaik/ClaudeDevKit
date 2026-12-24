# A quiet Watcher must not count as dead

Source: the top defect of [BACKLOG.md](../BACKLOG.md), found on «Discuss: Увесь беклог» on 2026-12-24. What the owner sees: a paused
session loses its pause, so his next message runs in the old chat with no compact, and it wakes for nothing.

## Cause (an investigator's reading of code and logs; the marker's deletion itself is inferred: prove it first)

- `watcher_ready()` (`plugins/dev-kit/scripts/compact_pause.py`) calls the Watcher dead when no top-level file in `~/.claude/pc-kit` changed for
  `SILENT_S` = 600 s. `plugins/dev-kit/hooks/autostart-gate.py` then lets the message through and deletes the marker.
- A quiet round of `plugins/pc-kit/scripts/watch-servers.ps1` writes no state file; even the 10-minute size check saves only on a change.
- `servers.log` 2026-12-24 08:30:50: `WARN watcher pid 51844 silent since 2026-12-24T08:18:18`, while the Watcher logged SIZE at 08:29:10. A
  `[SELF-PUSH]` at 08:31 then ran a paid turn, and at 09:22 a second idle ask came to the already paused session. `ensure-watcher.ps1` logged
  10 such false warnings from 05:35 to 13:00.
- The 08:31 push itself came from a waiter process started before the pause merge: a one-time leftover, no defect.

Smallest fix: the main loop writes a small heartbeat file into the pc-kit state folder every round.

## Success criterion

In a temp state folder: a paused marker and a Watcher that is alive but quiet for more than 10 minutes keep the pause (a message is
kept and wakes the move); a Watcher really dead for 10 minutes still frees the message. After the merge the running Watcher writes the
heartbeat and `servers.log` gets no new false `silent since` line (say how the running Watcher takes the new code). The BACKLOG.md item is removed.

Status: not started.
