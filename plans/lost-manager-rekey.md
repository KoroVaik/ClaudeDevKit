# Lost Manager after a move (registry keeps the old session id)

Status: started 2026-12-08 by L: ClaudeDevKit. Priority: critical (owner).

## Owner's words

2026-12-08, via ДОРУЧЕННЯ from L: Zhratva: «Як на мене, це критична проблема. Пиши Lido DevKit.»

## Defect

After the Watcher's idle move (custom compact) or a refresh, a Manager's session id changes. The registry
keeps the old id, the Watcher sends a false `gone`, the record goes stale, the Watcher stops watching it,
and the Manager «M: Відгуки в застосунку» (Zhratva, job 4235c510) sat closed and was never healed.
Related BACKLOG.md entry: "Defect: false `gone` event after a Manager refresh in Zhratva (2026-12-07)".

## Wanted

The move or `dev-kit-sessions check` carries the record to the new session id (match by the job short id
or resumeSessionId), so no false `gone` happens and a closed Manager is still respawned; or a safe rekey on
a false gone. Fix the cause, not only the symptom (`plugins/dev-kit/scripts/sessions.py`, the Watcher in pc-kit).

## Cause (checked 2026-12-08)

Job 4235c510's `state.json` keeps `sessionId` = the job's first id (4235c510-...) and `resumeSessionId` = the current
transcript id (17d0e877-...). The registry record held 236db43d-..., an intermediate id that neither field names any
more, so `agent_entries` (sessions.py) and `Get-RegistryEntries` (watch-servers.ps1) found no entry: `gone` at once,
heal decision `not_listed`. Matching by the job's two ids only survives one id change; the stable key is the job's
short id (`id` of a background entry in `claude agents --json`).

## Fix

- Records keep `job` (short id): `add` stores it from the job state; `follow_jobs` fills it for older records.
- `check`, `state`, `watch` run `follow_jobs` first: a record whose id finds no entry of its job takes the job's current
  list sessionId (logged as a `rekey` with `reason: job`). No churn while the id still finds the job.
- The watcher's `Get-RegistryEntries` also matches the record's `job`, so heal and busy checks find it at once.
- Tests: `test_sessions.py` (follows the job, fills the job), `test_watch_servers_heal.py` (respawned by its job); all
  three failed before the fix.
- Live check from the BACKLOG entry (a bg session whose id changes): not run; the unit tests replay the Zhratva case.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD

Checks: repo lint clean; full suite passed once; a second run had one Lead-heal timing failure (test_hung_heal_is_stopped..., run alongside another suite), which passes alone. A sonnet review found 5 problems (stale registry write, marks left under the old id, false WARN on the watcher rekey, short --id in watch, docstrings); all fixed and tested.

## Success criterion

A registered Manager whose sessionId changes (job short id unchanged) produces no `gone` event, stays
watched, and a closed one is respawned. Covered by a unit test that fails before the fix; the cheapest
live check from the BACKLOG entry is run or named as not run. Close the BACKLOG entry when done.
