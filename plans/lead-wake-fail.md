# Defect: the watcher's wake of L: ClaudeDevKit fails

Status: started 2026-12-10 by the Lead (BACKLOG.md defect found by «M: Перевірка скриньки наживо»).

## Item

The watcher's wake of L: ClaudeDevKit failed 27 times («No agent named 'ClaudeDevKit' is reachable», servers.log
2026-12-09), so letters waited 14-44 min; suspected the one-shot sender drops the «L: » prefix
(`plugins/pc-kit/scripts/watch-servers.ps1:227`), not checked. Measurements: docs/features/session-mailbox.md,
«Measured live (2026-12-10)».

## Success criterion

Find the cause in the log (C:/Users/korov/.claude/pc-kit/logs/servers.log) and the code, fix it so a wake reaches a Lead
whose name has the «L: » prefix (and any other name with «: » or non-ASCII letters), with a test marked Bug; check that
the same failure did not hit other leads or sessions. Tick the BACKLOG item.

## Spend line

(keep per `dev-kit:manager`, «Stating the cost of work»)
