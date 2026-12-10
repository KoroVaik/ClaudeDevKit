# Check: PC Service moves by a custom compact and keeps its phone link

Status: started 2026-12-11 by L: ClaudeDevKit; owner «Так» (2026-12-11 00:2x) to «Запустити нову сесію «M: Кастомний компакт PC Service»? (перевіримо, чи PC Service лишається у списку на телефоні після стиснення розмови (компакту))».

BACKLOG item: «Check whether PC Service (a Remote Control server session, not a --bg job) can move by a custom compact without losing the phone link; until then PC Service is not moved (Lead, 2026-11-27).» Feature: docs/features/catch-wasted-work.md.

Way: find how the watcher moves a session (/clear then the handoff prompt, plugins/pc-kit/scripts/watch-servers.ps1) and whether that works for the PC Service Remote Control server session (cwd = the home folder; its rules: plugins/pc-kit/rules/hub.md). Do one real move of PC Service at a quiet moment, with a handoff that keeps its state. The owner's part is only one look at the phone: send the Lead a ПИТАННЯ «PC Service ще є у списку сесій на телефоні і відповідає? + або -» right after the move; the Lead asks him.

Success criterion: the move done and the owner's answer recorded; BACKLOG item ticked with the finding, and if it works, PC Service gets the same idle move as other sessions (or a follow-up item filed).

## Findings (2026-12-11, investigator)

- The watcher's move (`claude stop` + `claude --bg --resume <job> -- /clear`, watch-servers.ps1:300-317) needs a `--bg` job id; PC Service is the interactive child of `claude remote-control` (start-servers.ps1:310-317), skipped by sessions.py:704 and excluded at watch-servers.ps1:137. So the existing move cannot run on it.
- A `--bg --resume` of it would make a separate copy, not the phone's «PC Service» entry (claude-facts.md:311).
- Untested route: PC Service saves its own handoff, then `/clear` and the load line are typed in its chat (phone). Unknown whether slash commands over Remote Control run in the server session.
- Proposed check: throwaway `claude remote-control` server in a scratch folder; type `/clear` + a prompt from the phone; does the same entry stay and the context clear?

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Result (2026-12-11)

Phone test on a throwaway `claude remote-control` server («Interaction: Проба PC Service з телефона», owner's hands): `/clear` and `/continue-work-in-another-context load handoff-test.md` typed from the phone ran as commands; the same entry stayed and answered; it knew the handoff's word and not the pre-clear one. So a custom compact keeps the phone link, but only when typed in the session; the watcher cannot inject it. Real PC Service not moved (not needed to settle it). Follow-up filed in BACKLOG.md. Note: a server in a never-opened folder hangs unseen on the trust prompt (first try under ~/.claude/jobs).

Status: done.
