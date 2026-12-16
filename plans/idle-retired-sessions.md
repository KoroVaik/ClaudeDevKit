# Sessions that vanish after hours without action

Status: started 2026-12-16 by the Lead (defect, owner's ask via «L: Job»).

Owner's words (via L: Job, 2026-12-16): «і ще нехай дев кіт розбереться з цими відключеннями сесій, бо набридло»; addition: «ти перезапустив сесію і вона зникла з припинених», «я на проблему вказав!!!!», «НЕ потрапляють».

Facts from L: Job (not checked here): «Discuss: Технічна співбесіда Google» (Job, sessionId a12ce66f-f34b-4f9e-9894-9675f59f68e9, job e4c20c1f) waited on the owner mid-talk. ~/.claude/daemon.log: «bg retire e4c20c1f: idle-prompt, idle 8h» 2026-12-14T15:14:55Z, brought back 15:16:22Z; «bg retire e4c20c1f: settled, idle 8h» 2026-12-15T05:33:01Z, back 05:34:40Z; «bg retire e4c20c1f: settled, idle 8h» 2026-12-15T13:35:01Z, not brought back. Its Lead learned only at its own start. Who brought it back before and why not the third time: not checked. L: Job then archived the old session itself (dev-kit-sessions archive + claude rm e4c20c1f) after starting b34b4dea, so what the owner's stopped list showed before is not checked.

Problems:
1. A background session that waits on the owner (Discuss:, Interaction:, a Lead, a Manager) is retired by Claude after 8 h idle and is not always brought back; nobody tells the owner or its Lead.
2. A session Claude retired this way does not show in the Claude app's list of stopped sessions, so the owner cannot resume it himself.

Success criterion: find the cause of both from records (daemon.log, the watcher's logs and code, claude-facts.md); a session retired for idleness is either kept, brought back, or at least shown to the owner (stopped list or a line from its Lead) so he can resume it; the fix is checked on a real or test retire where it can be.

## Diagnosis (2026-12-16, task session)

- Bring-back is pc-kit's watcher: `Invoke-TaskHeal` (`plugins/pc-kit/scripts/watch-servers.ps1`) runs `claude respawn` after 2 rounds closed (servers.log HEAL-TASK 12-14 16:16 and 12-15 06:34 local).
- Third retire (13:35Z) fell inside a stop-servers hold (HOLD on 13:55 local ... off 15:25); records show heal_task `hold`, then `waiting_second_round`, then nothing. During a hold the round count is zeroed; after the hold restart-leads ran and no heal row appears again. Why no later round reached it: not checked.
- Leads never retire because start-servers pins them in `~/.claude/jobs/pins.json` (claude-facts: pinned sessions are not retired except in a low-memory spell). Task sessions (Discuss:, Interaction:, Manager) are not pinned.
- Stopped list: a retired job ends in state `done`, not `stopped` (daemon `bg settled ... (done)`); how the app builds its stopped list: not checked. Not fixable from the kit; avoided by not retiring.

## Plan
1. Watcher: each round pin the short id of every live active task session in sessions.json (same pins.json as leads). Root fix: Claude no longer retires them for idleness.
2. Watcher: a hold no longer zeroes the closed-round count, so a retire during a hold is healed soon after.
3. Check: run the watcher's tests; on the live PC confirm pins.json gains the live task ids after one round.
Spend: subscription only, API 0 USD.

## Outcome (2026-12-16)
Fixed in pc-kit 0.1.85 (`watch-servers.ps1` Invoke-TaskHeal, Add-TaskPins; `rules/hub.md`): live active task sessions are pinned each round (a session its Lead ended is not active, so never pinned); a hold keeps the closed count; a session still closed 30 min after a `bg retire` gets RETIRED-IDLE, a PC Service event to the owner with `claude respawn <id>`. Tests: `tools/tests/test_watch_servers_heal.py` (2 new Bug tests, 17 pass). Not checked: a real retire on the live PC (needs 8 h idle); pins.json gaining task ids after the watcher takes the new code; how the app builds its stopped list (not in the kit's reach).
