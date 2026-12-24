# A session PC Service starts for the owner is not closed when idle

Status: in work.

Defect, reported by PC Service, 2026-12-24: the owner opened «Ідеї» on his phone and saw «Claude Code на вашому комп'ютері не
відповідає». PC Service had started that session (29ca2aad, folder MyRepositories/Ideas) for him with `start-session.ps1`.

## Cause (checked by the Lead)

- `~/.claude/daemon.log`: `2026-12-24T01:37:42Z bg retire 29ca2aad: idle-prompt, idle 8h`.
- A pinned session is not retired (`plugins/dev-kit/claude-facts.md`, "Pinned sessions are not closed when idle").
  `start-servers.ps1` (about line 410) pins the leads and `watch-servers.ps1` (`Add-TaskPins`) the task sessions;
  `plugins/pc-kit/scripts/start-session.ps1` pins nothing.

## Success

- A session started with `start-session.ps1` is in `~/.claude/jobs/pins.json` right after its start, and the other pins stay.
- A failed pin does not fail the start and is said in the script's output.
- When PC Service or a script ends such a session on purpose, its pin does not bring it back or keep it.
- A test covers it and fails on the old code. The doc of the feature says it.
- «Ідеї» itself: say in the report whether PC Service can bring that conversation back and how; do not start it.

## Bounds

The change stays out of `watch-servers.ps1`: «M: Компакт сесії з фоновим процесом» (branch `c/move-with-shell`) edits it now. If the
fix cannot do without that file, ask the Lead first.
