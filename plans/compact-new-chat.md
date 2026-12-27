# A custom compact must not open a new chat in the Claude app

Status: built and checked (branch c/compact-new-chat); waits for the merge and the watcher restart.

## The owner's words (2026-12-27)

- «тільки що я зробив кастомний компакт. Точніше, він автоматично зробився, і сесія прибралась із закріплених.»
- «Хоча, давай зараз. Може запустити інтерактивну сесію, дослідимо все, що потрібно, і пофіксиш. Не думаю, що це проблема.»

## Success criterion

After a custom compact the session keeps its Remote Control link (`bridgeSessionId`), so the owner's pin in the app stays. If the
host makes that impossible: the old chat leaves the list and the owner knows why.

## Known so far

- The move is made by the watcher (`plugins/pc-kit/scripts/watch-servers.ps1`, `resume-lib.ps1`): stop, resume with `/clear`, resume with the handoff.
- «Discuss: Технічна співбесіда Google» (b34b4dea), moves of 2026-12-27: 01:18 and 21:44 got a new link; 16:34, 17:32, 19:13 kept it.
  Evidence: `~/.claude/pc-kit/logs/servers.log` (MOVE lines), `~/.claude/daemon.log`, `~/.claude/jobs/b34b4dea/state.json`, the `bridgeSessionId`
  lines of the transcripts in `~/.claude/projects/*google-tech-interview/`.
- Clue, not proof: both new-link moves left a `<session id>.orphaned-*.jsonl`; the move of 2026-12-26 20:40 left one too and kept the link.
- Tokens at the start after a move are the same with either link.
- Facts: `plugins/dev-kit/claude-facts.md`, "A resume with `/clear` as its prompt clears the context and keeps the job and the Remote Control
  link" and "A background session that is killed and runs again may get a new Remote Control entry".

## Cause (2026-12-27)

After the `/clear` the session shows idle about 0.1 s before it has its app link again. The watcher stopped it in that gap, and a stop there drops the
link from the job. All 5 past moves with a new link carry the mark of it (two empty `bridge-session` lines at the end of the old transcript), none of the 31 that kept
it do. On throwaway sessions a stop 0-0.5 s after the `/clear` lost the link in 4 of 4, a stop 1 s or more after never did.

## Owner's approval

- «дослідимо все, що потрібно, і пофіксиш»: the cause is fixed in this talk.

## Built

- `Wait-LinkBack` (`plugins/pc-kit/scripts/resume-lib.ps1`), called before the stop that follows the `/clear`, for task sessions and leads; pc-kit 0.1.117.
- Live check with the real functions on a throwaway haiku session: 10 of 10 `/clear` moves kept the link.
- Tests `tools/tests/test_resume_link_back.py`, one each in `test_watch_servers_move.py` and `test_start_servers_handoff.py`. The running watcher takes the fix only after its restart (the Lead's step).

Spend: subscription only, throwaway haiku sessions, 0 USD of API.
