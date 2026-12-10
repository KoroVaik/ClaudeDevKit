# Check: PC Service moves by a custom compact and keeps its phone link

Status: started 2026-12-11 by L: ClaudeDevKit; owner «Так» (2026-12-11 00:2x) to «Запустити нову сесію «M: Кастомний компакт PC Service»? (перевіримо, чи PC Service лишається у списку на телефоні після стиснення розмови (компакту))».

BACKLOG item: «Check whether PC Service (a Remote Control server session, not a --bg job) can move by a custom compact without losing the phone link; until then PC Service is not moved (Lead, 2026-11-27).» Feature: docs/features/catch-wasted-work.md.

Way: find how the watcher moves a session (/clear then the handoff prompt, plugins/pc-kit/scripts/watch-servers.ps1) and whether that works for the PC Service Remote Control server session (cwd = the home folder; its rules: plugins/pc-kit/rules/hub.md). Do one real move of PC Service at a quiet moment, with a handoff that keeps its state. The owner's part is only one look at the phone: send the Lead a ПИТАННЯ «PC Service ще є у списку сесій на телефоні і відповідає? + або -» right after the move; the Lead asks him.

Success criterion: the move done and the owner's answer recorded; BACKLOG item ticked with the finding, and if it works, PC Service gets the same idle move as other sessions (or a follow-up item filed).
