# Defect: the custom compact takes too long

Status: started 2026-12-10 by the Lead (from L: Job, on the owner's ask).

## Owner's words

«Чому так довго? Передай Лідусі, що процес надто довгий.» (owner in «Discuss: Розклад без зайвих сесій», project Job,
session f25655f8-6c7c-4862-ad4e-bf4df517f616, 2026-12-10)

## What happened (L: Job's report)

`handoff save --go` at 15:55; at 15:57 the watcher log (C:/Users/korov/.claude/pc-kit/logs/servers.log) still showed no
HANDOFF-WAIT or MOVE for that session (last SIZE line 15:52:51). Second owner complaint in two days: «Discuss: Співбесіда
Google», 2026-12-09, moved 3 min after go (plan compact-wait-notice, merged in dev-kit 0.1.210, made the session tell the
owner and end its turn; it did not make the move faster). The owner finds the whole process (writing the handoff, then
waiting for idle) too long.

## Success criterion

Find from the watcher log and the session's transcript where the time goes, from the owner's ask to the first reply after
the move (handoff writing, the wait before the watcher sees go, the move itself, the load). Then cut it so an owner-asked
compact of an idle session starts its move within about 30 seconds of go, and the handoff writing is no longer than it must
be. Measure before and after on a real or replayed case. A change to the watcher script (plugins/pc-kit) is in scope.

## Spend line

(keep per `dev-kit:manager`, «Stating the cost of work»)
