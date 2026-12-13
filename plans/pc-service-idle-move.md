# PC Service's idle move

Owner's words (2026-12-13, «так» to the Lead's proposal): «Запустити нову сесію «M: Самоочищення PC Service»? (PC Service сам очищатиме свою розмову, коли простоює, як інші сесії)».

Links: BACKLOG.md item «PC Service's idle move»; [Catch wasted work](../docs/features/catch-wasted-work.md); the earlier check [plans/pc-service-compact.md](pc-service-compact.md) (result 2026-12-11: `/clear` then the handoff load line, typed in the Remote Control server session, keep the phone entry and clear the context; the watcher's `--bg --resume` move cannot do it).

Problem: the watcher has no way to type `/clear` into the PC Service server session, so PC Service never gets the idle move other sessions get.

Success criterion: when PC Service sits idle past the idle-move point, its context gets cleared and it continues from a handoff, with the same phone entry («RosPC korov») kept and no action by the owner; checked on one real or replayed move (state what was checked live and what was not).
Fallback if no way to type into the session is found: PC Service asks the owner once to type the two lines, and that is stated in the docs.

## Spend

Spend: ~2% of the weekly limit, estimate; API: 0 USD

## Findings (2026-12-13, Manager)

- PC Service's process is `claude --print --sdk-url ... --input-format stream-json`, child of `claude remote-control`: its input comes only from the cloud session (the phone path), so the watcher cannot type into it locally.
- Every Remote Control server session has the tool `mcp__claude-code-remote__send_later` (seen in the tool list of PC Service and of the 2026-12-11 throwaway server): "Schedule a message to be delivered back into THIS SESSION at a future time", one-minute steps, waits for a running turn to end. It goes in by the same cloud path as a phone message.
- Plan: the watcher asks PC Service to move like other sessions (its own move line); PC Service saves a handoff, then calls `send_later` twice: `/clear` in 1 min and `/continue-work-in-another-context load <file>` in 2 min, and ends its turn.
- Unknown (needs one live run): whether a `send_later` message `/clear` runs as a command. Never used before (no tool call in any transcript).

## Result (2026-12-13)

- Built: the watcher asks PC Service to move ($ServiceMoveLine, same gates as a lead; its size baseline dropped 300 s after the ask); hub.md "Idle move" tells it to save a handoff and schedule `/clear` + the load line by `send_later`. Feature doc and BACKLOG updated; pc-kit 0.1.76.
- Checked: full test suite passes (new test for the PC Service ask); the tool schema has `delay_minutes`.
- Not checked live: the live probe on PC Service was not done - its old rules made it ask the owner first (in its own chat). The Lead chose to release and check the first real move (BACKLOG item).

## Live test failed (2026-12-13, ДОРУЧЕННЯ from PC Service, owner «Ок.»)

PC Service did hub.md "Idle move": `continue-work-in-another-context save`
(C:/Users/korov/.claude/handoffs/korov/pc-service-idle-move-test.md), then `send_later` "/clear" (1 min) and
"/continue-work-in-another-context load pc-service-idle-move-test.md" (2 min). Both arrived at 12:20 and 12:21 as plain
messages from the routine (trigger), not as commands: the context was NOT cleared and the load skill did not run. So
the `send_later` route does not work for `/clear`; the "Idle move" rule must change.

Task (Lead, 2026-12-13): find a route that really clears PC Service's context and keeps the phone entry «RosPC korov»
(the 2026-12-11 result: `/clear` typed in the session works; the watcher's `--bg --resume` move does not). If none is
found, stop PC Service's idle move (a stopgap, named so) and record the fact in claude-facts through the facts-keeper.
Also: this ДОРУЧЕННЯ is the first real relay from PC Service to a Lead (BACKLOG «Check a real relay from PC Service to
a Lead»): it arrived and the Lead acted on it.

## Route search (2026-12-13, Manager)

- Phone-typed `/clear` runs as a command (2026-12-11); `send_later` text comes as a routine trigger, not a command (live test above).
- The only other route seen: post the user event through the cloud API as the phone does (Claude Code's `sendEventToRemoteSession`, `POST .../events`). Its code says a session bound to this machine refuses an unsigned event and the sender "resends signed". Making the watcher sign and post owner-like messages means working around that guard; not tried.
- No local way: the session's input is only the cloud stream (Findings above).
