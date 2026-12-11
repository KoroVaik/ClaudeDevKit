# Watcher moves an overfull Lead

Status: started 2026-12-11 by L: ClaudeDevKit, a task line from «M: Витрата L: Job» (plans/job-lead-spend.md).

Cause found: L: Job never ran fill --self, so its context stayed at 254k-445k tokens all day and spent 2.0% of the weekly limit in one day (critical retro item). The rule «Restart the Lead» step 1 relies on the Lead running fill --self itself.

Task: the watcher (plugins/pc-kit/scripts/watch-servers.ps1) already logs SIZE lines per session; when a Lead's SIZE passes the fill limit 0.33 of its window, it sends the Lead the event line `handoff requested` on its own (or the idle-move ask), so the move does not depend on the Lead remembering fill --self. Keep the existing quiet-move and handshake rules of project-lead SKILL.md «Restart the Lead»; update that text where it says the Lead starts this.

Success criterion: a watcher test shows a Lead over 0.33 gets the line once, a Lead under it gets none; docs updated; release routine.

Done 2026-12-11: watch-servers.ps1 Invoke-FillAsk sends a lead event `FILL self: ...` (kind fillself, held in a talk, dropped on a move) once per session id when a Lead passes 0.33 with no handoff marker; the Lead does "Restart the Lead" step 1. Tests: tools/tests/test_watch_servers_fill.py (3 OK); wake harness defaults FillAsked for the lead. Watcher suite: 2 failures left, the MOVE ask line form (`--project` before `handoff`), not from this change, for «M: Тести наглядача». Releases: pc-kit 0.1.66, dev-kit 0.1.222 (routine).
Spend: ~2% of the weekly limit, estimate; API: 0 USD.
