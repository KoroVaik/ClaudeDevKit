# A session PC Service starts for the owner is not closed when idle

Status: built 2026-12-24, waits for the merge.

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

## Result

- `start-session.ps1` pins the session it starts (`Add-SessionPin`): reads the id from the `backgrounded` line, swaps the list in
  whole, reads the pin back. A failure prints `NOT-PINNED <name>: <why>`, exit 0; an empty or broken list is left alone.
- `start-servers.ps1` reads the list after its slow `claude agents` call (found in review: a pin added meanwhile was lost). The
  watcher reads and writes without a slow call between, so `watch-servers.ps1` is untouched.
- A pin does not bring a stopped session back: on 2026-12-24 the list held 195 ids, 12 of them live; 11 ids were listed by
  `claude agents --json --all` and stayed stopped. No live stop test was run.
- Checks: `tools/tests/test_start_session_pin.py` (4 of 5 fail on the old script); all 109 test files passed, and the start scripts'
  files again after the review fix; lint and docs check 0 errors. Not run: a real session start.
- Known limit: Claude may still close a pinned session on low memory, and nothing heals one that is not a lead or registered.

## «Ідеї»

PC Service can bring it back: `claude respawn 29ca2aad`. Its job folder, saved options (name, Remote Control, Opus, medium) and
transcript are all there; not tried. The respawn does not pin it, so it would be closed again after 8 h of waiting: the owner pins it
with Ctrl+T in `claude agents` (no script pins an already existing session).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
