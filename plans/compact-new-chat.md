# A custom compact must not open a new chat in the Claude app

Status: in talk with the owner. Item: `BACKLOG.md`, last item (the defect of 2026-12-27).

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
