# Two small backlog entries of 2026-12-06

Status: done 2026-12-06, started 2026-12-06 («M: Дрібні правки беклогу»).

Build these BACKLOG.md entries as written, then remove them in your branch:
1. «Tests with fixed dates that expire» - make fixed dates in tools/tests relative to today where an age window can expire them.
2. «new-feature still asks up to 3 numbered questions at once» - align plugins/dev-kit/skills/new-feature/SKILL.md with one question per message (a batch only for linked questions), as dev-kit:discovery-round and the owner's global rule say. Rule text goes through rules-kit:edit-rules steps 1-2 and 5-6; the owner's yes is his own global rule (no new idea).

Bump dev-kit (routine) for the skill change. «M: Пуш у main після «так»» also bumps dev-kit: pull main before handing in.
Success: tests green; the new-feature step asks one question, or a linked batch.

## Outcome (2026-12-06)

- Fixed dates in tests: no change needed. All tools/tests modules except the two watch_servers ones were run with today's date moved 120 days ahead; no failure came from a fixed date ageing past a window (the failures seen came from the faked clock vs real file mtimes). Every `time.time()` window compares file mtimes or recorded values. watch_servers_wake's fixed dates (STALE_KEY already past its 7 days; release and log stamps only written and read back) were judged safe by reading the code, not run. Not covered: SQLite `date('now')` in records views.
- new-feature: the design step asks one question per reply, most critical first, a batch only for linked questions; a show-idea «which one?» is then the reply's one question. rule-reviewer: no problems. dev-kit 0.1.193 (routine).
- Both entries removed from BACKLOG.md.
- Spend: ~0.1% of the weekly limit, estimate; API: 0 USD.
