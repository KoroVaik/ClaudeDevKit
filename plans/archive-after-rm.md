# Closed sessions keep hanging in the phone's session list

Status: built, waiting for the Lead's merge; was built in «M: Прибирання закритих сесій з телефона» (started 2026-12-05).

Owner, 2026-12-05, a phone screenshot of the Claude app session list with the closed «M: Пульт лише для аварій і нові
назви»: «Що то за мертва сесія», then «То я й питаю чому воно висить!!!!!».

Cause and fix found by «M: Назва PC Service на телефоні» (plans/pc-service-title.md, «What «Acceptance and merge» needs»):
`claude rm` archives the Remote Control session only when it stops a still-running job; a job Claude already retired
keeps its Remote Control session active, so it stays in the phone list (claude-facts.md, «A background job retired by
Claude and then removed with `claude rm` keeps its Remote Control session active»).

Build: `dev-kit-sessions end` stores the job's `bridgeSessionId` (from `~/.claude/jobs/<short id>/state.json`) in the
record; a new `dev-kit-sessions archive --id <id>` run after `claude rm` GETs that session and, if its status is not
«archived», POSTs `/archive` and reads back; one rule line in dev-kit:project-lead «Acceptance and merge» after the
`claude rm` step (and wherever else the skill runs `claude rm` or `claude stop` to close a session for good). Tests.
Bump dev-kit with its release mark. Rule edit through rules-kit:edit-rules.
Success: a closed session's line leaves the phone list; tests pass.

Done: `end` stores `bridge`; `dev-kit-sessions archive --id` (tools/tests/test_sessions_archive.py); Lead step after `claude rm`; dev-kit 0.1.187.
Not checked: a live archive of a real retired session (only the GET was tried live).
Spend: ~1% of the weekly limit, estimate; API: 0 USD
