# Dead sessions stay in the owner's phone list

Status: started 2026-12-11 by the Lead.

## Owner's words (2026-12-11, Lead chat, with two phone screenshots of the Code list)

«Подивись, чому тут купа якихось незрозумілих сесій відкрита. І деякі навіть без RC. Вже доволі сильно набридло, що
лишаються якісь мертві сесії.»

## Findings (investigator, 2026-12-11)

All entries are Remote Control sessions; the crossed icon means `connection_status: disconnected` with the session
still `active`. Dead entries found: the old «Scheduled: Вакансії» (job f133a480, retired by the daemon at 14:00
`idle-prompt, idle 8h`, later `claude rm` by L: Job), «RC Test» (a test server the «Discuss: Нові сесії з телефона»
session killed), «Factorio сервер з'єднання» (disconnected since 12-09, origin unknown). The Lead archived these three
by hand on 2026-12-11.

Gaps:
1. `plugins/dev-kit/scripts/sessions.py` `cmd_archive` (about 650-676) archives only when a bridge id is stored on the
   record or `job_bridge(id)` still finds the job; a job retired by the daemon and removed has no job left, so it prints
   `ARCHIVE-SKIP` with exit 0 and the entry stays. Known in claude-facts.md («A background job retired by Claude and then
   removed with `claude rm`...»).
2. A closed «Discuss:» of L: Job (e4c20c1f, state done) was never ended and archived; which step skipped it is not traced.
3. Sessions never in a registry (test servers, owner's own) have no archive owner. The «Discuss: Нові сесії з
   телефона» plan already discusses a Watcher sweep of old sessions: do not build that here.

## Task

Fix gaps 1 and 2 so every session a lead or the Watcher closes leaves the phone list: store the bridge id early enough
(at `add` or first `check`), or find it by title/cwd in `GET /v1/code/sessions` when no job is left; make a skipped
archive visible to the Lead. Trace gap 2. Tests. Do not touch other repos.

## Success criterion

A test of the retire-then-`rm` case and of a closed «Discuss:» shows the Remote Control session archived.

## Result (Manager, 2026-12-11)

- Gap 1 fixed in `sessions.py`: `add` (and `add --predecessor` for the replaced record), `check` (`fill_bridges`, each
  active record without one) and `end` store `bridge`; the source is the job state, else the newest
  `remote_session_change` url in the transcript, which outlives `claude rm`. `archive` uses the same chain and exits 4
  on `ARCHIVE-SKIP`; the Lead's close step now tells the owner of a skip like a failure.
- Gap 2 traced: e4c20c1f «Discuss: Технічна співбесіда Google» is not closed. Its record is `active`, job state `done`
  only means its turn ended; its last replies are «Без змін.» while it waits on the owner. Every ended Job session of
  12-10/12-11 read via GET is `archived`, incl. its predecessor f0d06738 and 46395c2c (no stored bridge; its id was in
  the transcript). So no skipped step to fix; the new transcript fallback covers records like 46395c2c.
- Tests: `tools/tests/test_sessions_archive.py` (retire-then-rm, closed «Discuss:» from transcript, check fill and
  predecessor).

Spend: ~2% of the weekly limit, estimate; API: 0 USD
