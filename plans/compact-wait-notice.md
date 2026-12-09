# Defect: an owner-asked compact waits in silence

Status: started 2026-12-09 by the Lead (from L: Job, on the owner's ask).

## Owner's words

«І передай DevKit ліду про проблему, яка тільки що виникла із компактом.» (owner to L: Job, 2026-12-09)

## What happened (L: Job's report)

The owner asked «скомпактся» in «Discuss: Співбесіда Google» (session 9bb257e4-5593-4585-9cf3-fb054646504e) about 21:14.
It wrote the handoff and ran `dev-kit-sessions handoff save --session <id> --file 2026-12-09-2114-google-interview-prep.md --go`
(«handoff saved»; status `go ... 28`, then `go ... 63`). Several of its turns ended, no move came, so it told the owner the
compact failed and sent L: Job a problem report. Watcher log (C:/Users/korov/.claude/pc-kit/logs/servers.log): 21:16:10
HANDOFF-WAIT ... (busy), 21:17:27 MOVE - the move did happen, about 3 minutes after go.

Gap: an owner-asked compact of a session waits for idle with no word to the session or the owner; the session cannot
tell waiting from failure and alarmed the owner. L: Job's ideas (yours to judge): the session tells the owner the
compact comes in about 1-3 minutes once it stops, and ends its turn after `--go`; or the watcher moves it sooner or
reports HANDOFF-WAIT back.

## Success criterion

Find the cause (why it waited about 3 minutes: the watcher's idle rule, its loop period, the session's own turns), then
fix it so that after an owner-asked compact the session tells the owner what will happen and when, ends its turn, and
never calls a pending move a failure. Check on the transcript of that session or a replay.

## Spend line

(keep per `dev-kit:manager`, «Stating the cost of work»)

## Diagnosis (2026-12-09)

Not a watcher bug. The watcher polls every 60 s (`plugins/pc-kit/scripts/watch-servers.ps1:373`) and moves only an idle
session (`Get-TaskMoveWhy`, :2495-2499); HANDOFF-WAIT is only a log line (:2648-2653). After `--go` the session kept taking
turns (status polls), so it stayed busy; the move came the first round it was idle. Nothing told it so: `sessions.py:1741/1749`
print only «handoff saved / go», `manager/SKILL.md:70-75` says nothing about telling the owner or ending the turn, and the
local skill `continue-work-in-another-context` step 5 (outside the repo) gives a paste-a-command text and never mentions `--go`.

## Plan (one yes covers it)

1. `sessions.py`: `handoff ... --go` prints «move starts when this session is idle (about 1-3 min); end your turn now, do
   not poll; a pending move is not a failure». Test marked `Bug`.
2. `manager/SKILL.md` near :70-75: after `--go` the session tells the owner once «компакт буде за 1-3 хв, коли я зупинюсь»,
   ends its turn with no more calls, never calls a pending move a failure (via `rules-kit:edit-rules`).
3. Local skill `continue-work-in-another-context` step 5 is the owner's global skill, not this repo: needs the Lead's yes.
4. Not done: lowering the 60 s poll (trims little).

## Spend line

Subscription only; API 0 USD.

## Outcome (2026-12-09)

Done: `handoff ... --go` with `--session` prints GO_NOTE (Bug test added, 111+1 tests OK); manager rule after the MOVE
bullet; local skill step 5 exception (not committed: `skills` is gitignored in the local `.claude` repo). Lead excluded
from both (its own flow, reviewer finding). Step 4 not done. No plugin version bump.
