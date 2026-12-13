# PC Service's idle move

Owner's words (2026-12-13, «так» to the Lead's proposal): «Запустити нову сесію «M: Самоочищення PC Service»? (PC Service сам очищатиме свою розмову, коли простоює, як інші сесії)».

Links: BACKLOG.md item «PC Service's idle move»; [Catch wasted work](../docs/features/catch-wasted-work.md); the earlier check [plans/pc-service-compact.md](pc-service-compact.md) (result 2026-12-11: `/clear` then the handoff load line, typed in the Remote Control server session, keep the phone entry and clear the context; the watcher's `--bg --resume` move cannot do it).

Problem: the watcher has no way to type `/clear` into the PC Service server session, so PC Service never gets the idle move other sessions get.

Success criterion: when PC Service sits idle past the idle-move point, its context gets cleared and it continues from a handoff, with the same phone entry («RosPC korov») kept and no action by the owner; checked on one real or replayed move (state what was checked live and what was not).
Fallback if no way to type into the session is found: PC Service asks the owner once to type the two lines, and that is stated in the docs.

## Spend

(Manager keeps the task's spend line here.)
