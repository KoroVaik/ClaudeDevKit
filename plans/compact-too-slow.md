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

Owner's follow-up (via L: Job, 2026-12-10): «Отже, треба переробити логіку компакта, щоб він підтримував можливість
компактитися, коли йому сказали.» Context: the watcher moves a session only when idle, and each owner message wakes it,
so the move keeps being postponed. Goal: an owner-asked compact happens when he says so, not when the session is idle.

## Success criterion

Find from the watcher log and the session's transcript where the time goes, from the owner's ask to the first reply after
the move (handoff writing, the wait before the watcher sees go, the move itself, the load). Then cut it so an owner-asked
compact of an idle session starts its move within about 30 seconds of go, and the handoff writing is no longer than it must
be. Measure before and after on a real or replayed case. A change to the watcher script (plugins/pc-kit) is in scope.

## Spend line

(keep per `dev-kit:manager`, «Stating the cost of work»)

## Diagnosis (investigator, 2026-12-10)

- Watcher polls every 60 s (plugins/pc-kit/scripts/watch-servers.ps1:3019, :373); go is not pushed to it.
- `Get-TaskMoveWhy` (:2495) and `Get-HandoffWhy` (:2307) return `busy` for go like for any marker; each owner message
  makes the session busy, so the move retries every minute (case 12-09: go 21:14:39, MOVE 21:17:27, 3 owner messages).
- Case 12-10 (f25655f8): handoff writing 56 s (one 38 s model call); watcher silent after go, cause open.

## Plan (waits for the Lead's yes)

1. For kind go only: skip the idle test once the go marker is >= 30 s old; `Invoke-TaskMove` already stops the
   session first. Log MOVE-FORCED. Plain `saved` keeps the idle wait.
2. Poll every ~5 s while a go marker exists (target: move within ~30-40 s of go).
3. Find why the watcher logged nothing for f25655f8.
4. Test: replay a go on a busy test session; measure go-to-MOVE before/after. Bump pc-kit version.
Risk: a forced stop cuts a running turn; an owner message after go is not in the handoff.

Lead's yes (2026-12-10) with conditions: force only for an owner-asked go; the new session gets verbatim every owner
message after the handoff write and its own cut reply; check on a replay of a real case.

## Second cause (L: Job, 2026-12-10)

`handoff save --session f25655f8 --go` with the short id wrote handoff-f25655f8.json; status and the watcher read
handoff-<full id>.json, so nothing moved. Fix: resolve --session to the full id, exit 1 when unknown or ambiguous; Bug test.
