# Self-push off/mark by name changes every record of that name

Status: started 2026-12-12 by the Lead (defect from «L: Job», ДО ВІДОМА 21:58).

Report (L: Job, verbatim): «dev-kit-self-push off --name бере перший файл стану з цією назвою, а їх буває кілька для однієї сесії. У Job «Discuss: Технічна співбесіда Google» має записи e4c20c1f-... (з ним працює hook, since/sent), 60f646c0-... (sessionId з claude agents) і старий f0d06738-... (попередник після кастомного компакту). off --name поставив off лише на 60f646c0, і власник, який сказав «Не кидай пуші», отримав ще один [SELF-PUSH] «чекаю 20 год». Обхід: off --session для кожного id. Пропозиція: off/mark --name мають змінювати всі записи з цією назвою (self_push.py, find()).»

Cause of the several records (checked in `~/.claude/dev-kit/self-push/`): all three were written by the hook (each
has a `waiter`; 60f646c0 has `sent: 0` and a waiter, so the hook once ran under that id too). A `/clear` resume (the
custom compact) gives the session a new id, and the hook may see either id (claude-facts, "A resume with `/clear` as its
prompt ..."); records are keyed by that id, so each id got its own record.

Fix (dev-kit 0.1.239): `off`/`mark --name` change every record of the title (`find` returns all); the first Stop under
a new id takes over the title's other records (latest one's fields, «off» if any, own waiter) and deletes them; an
owner message clears the wait of every record of the session's title. Tests: three new cases in
`tools/tests/test_self_push.py`.

Spend: ~1% of the weekly limit, estimate; API: 0 USD.

Success criterion: after `dev-kit-self-push off --name X` (and `mark --name X`), every state record named X is changed, and the hook sends no [SELF-PUSH] for any of them; a test covers several records of one name. Find the cause of the several records too (one session, three ids) and fix it if small.
