# The phone still shows «Pult» instead of «PC Service»

Status: built in «M: Назва PC Service на телефоні» (2026-12-05); both defects fixed live; the owner's phone check is open.
Spend: ~0.3% of the weekly limit, estimate; API: 0 USD

Owner, 2026-12-05: a phone screenshot of the Claude app session list after the change-over shows «Pult» (RosPC) and
no «PC Service». The owner's approval of the name (docs/epics/run-all-projects-from-the-phone.md): the phone session list must show «PC Service».

Success criterion: the phone session list shows «PC Service» for the hub and no live «Pult»; the fix lives in
pc-kit (start-servers.ps1 or the servers.psd1 entry), so a logon start gives the same name. The final phone check is
the owner's: ask the Lead to ask him.

## Defect 1: «Pult» title

Cause (checked): the running server `claude remote-control --continue --name "PC Service" ...` reattaches its own
Remote Control session created 2026-11-15 (session_0118yroEBxTPQb5shq5mh72D). GET on it gave title 'Pult': the title is
set once at the first connect and `--name` does not change it (claude-facts.md, "The app's session title is set once,
at the first Remote Control connect", extended).

Fix (built, no server restart needed):
- `resume-lib.ps1` `Get-ServerBridgeId`: the server's own session = its oldest child process with `--session-id cse_<id>`.
- `start-servers.ps1` `Sync-ServerTitle`: for a Remote Control server entry, after "Already running" (no wait) and after a
  start (waits up to 60 s for the session), runs `sync-app-titles.py --bridge <id> <name>`; TITLE lines go to the log.
- `sync-app-titles.py`: `--bridge <id> <name>` pairs besides plain lead names.
- Tests: `tools/tests/test_sync_app_titles.py` (new case), `tools/tests/test_server_bridge_id.py`.
- Applied live: `TITLE Pult -> PC Service session_0118yroEBxTPQb5shq5mh72D`, read back 'PC Service'.

## Defect 2: closed «M: Пульт лише для аварій і нові назви» still in the phone list

Added by the Lead 2026-12-05. Owner: «То я й питаю чому воно висить!!!!!»

Cause (checked by status, mechanism inferred): Claude's background service retired job 401c9329 by itself at 09:32
(daemon.log `bg retire 401c9329: settled, idle 8h`, `bg settled 401c9329 (done)`), before the Lead's `claude rm`. Its
Remote Control session session_0118yroFvP8g5YrKWh2hQhKr stayed status "active". The two Discuss sessions were stopped
by the Lead (`bg settled ... (killed)`) and then removed: their sessions are "archived". So `claude rm` archives the
Remote Control session only when it stops a still-running job. New claude-facts.md entry: "A background job retired by
Claude and then removed with `claude rm` keeps its Remote Control session active".

Removed live: `POST /v1/code/sessions/session_0118yroFvP8g5YrKWh2hQhKr/archive` answered 200; status now "archived".
Reversible (`/unarchive`).

What «Acceptance and merge» needs (project-lead SKILL.md, the `claude rm` step; not built here, the Lead's decision):
- Before `claude rm`, read the job's `~/.claude/jobs/<short id>/state.json` `bridgeSessionId`.
- After `claude rm`, GET that session; if its status is not "archived", POST `/archive` (body `{}`), read back.
- Proper form: a `dev-kit-sessions` command (for example in `end`, which runs before `claude rm`: store the bridge id in
  the record; a new `dev-kit-sessions archive --id <id>` after `claude rm` does the GET and POST) so the Lead does not
  call the API by hand. A small dev-kit change plus one rule line; a new task.
- Other sessions retired the same way may also still hang in the list; not checked (no list call known).

Review (dev-kit:reviewer, sonnet): fixed the docstring name and the per-server 60 s wait (now one shared wait after
all entries start). Recorded, not fixed (below threshold): if the server's own session process ends while a
phone-spawned session lives, the spawned one would be the oldest child and get the server's name.
