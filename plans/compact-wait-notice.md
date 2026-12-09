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
