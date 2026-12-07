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

## Success criterion

A registered Manager whose sessionId changes (job short id unchanged) produces no `gone` event, stays
watched, and a closed one is respawned. Covered by a unit test that fails before the fix; the cheapest
live check from the BACKLOG entry is run or named as not run. Close the BACKLOG entry when done.
