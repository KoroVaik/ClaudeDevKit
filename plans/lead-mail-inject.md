# Lead sees mailbox letters at every owner message; numbers in advice checked at source

Owner's yes (2026-12-13, «Okay.» to both) to two Lead questions:
1. «Записати: плагін сам показує Lead листи зі скриньки при кожному твоєму повідомленні? (плагін dev-kit, пряма правка) Рекомендую: так - готова робота більше не чекатиме, поки ти пишеш.»
2. «Записати: число з короткого звіту сесії Lead спершу звіряє в її файлі? (плагін dev-kit, пряма правка) Рекомендую: так - порада казатиме реальний виграш, а не загальну суму.»

Why 1: on 2026-12-13 a Manager's ГОТОВО waited in the mailbox while the owner talked with the Lead; the Lead did not run `dev-kit-sessions mail read` in that turn and the merge was late (owner: «Чого ти чекаєш, не зливаєш роботу?», «Отже, проблема з правилом.»).
Why 2: the Lead quoted a 40% gain from a session's report where the real gain of the proposed step was about 8-10%.

## Part 1: UserPromptSubmit hook (dev-kit)

A UserPromptSubmit hook in dev-kit, active only in a Lead session, that injects the waiting mailbox letters into the Lead's context (inject only, no `done`; the Lead still handles each letter). Reviewer's notes: reuse session_title from hooks/lead-reply-form.py (near line 67); mail_read in scripts/sessions.py (near 2397-2402); the Watcher drops read letters as MAIL-READ (watch-servers.ps1 near 210-211), so make sure the inject does not mark them read before the Lead handles them, or that this is safe. Update project-lead SKILL.md «Wake-up», the Mailbox paragraph, to match.

Success criterion: with a letter waiting, a prompt to a Lead session gets the letter text in the hook's added context; a non-Lead session gets nothing; tests cover both.

## Part 2: small rule edit (exact text from the reviewer)

In plugins/dev-kit/skills/project-lead/SKILL.md, «The question form», after «(... the Lead adds the recommendation a Manager did not give);» add: «a number in the reason taken from a session's report is first read at its source line in the task or plan file; the reason says what that number measures and quotes the gain of the proposed step, not a larger total around it.»

## Spend

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD

Done: hook `plugins/dev-kit/hooks/lead-mail-inject.py` + `tools/tests/test_lead_mail_inject.py`; SKILL.md both edits; docs/tech/hooks.md, docs/features/session-mailbox.md; dev-kit 0.1.247 (routine). Letters are shown unread, so the Watcher still delivers any the Lead does not read. Lint and full tests pass; rule reviewer found only the two doc pointers, fixed.
