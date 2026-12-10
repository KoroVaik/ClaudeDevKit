# Watcher moves an overfull Lead

Status: started 2026-12-11 by L: ClaudeDevKit, a task line from «M: Витрата L: Job» (plans/job-lead-spend.md).

Cause found: L: Job never ran fill --self, so its context stayed at 254k-445k tokens all day and spent 2.0% of the weekly limit in one day (critical retro item). The rule «Restart the Lead» step 1 relies on the Lead running fill --self itself.

Task: the watcher (plugins/pc-kit/scripts/watch-servers.ps1) already logs SIZE lines per session; when a Lead's SIZE passes the fill limit 0.33 of its window, it sends the Lead the event line `handoff requested` on its own (or the idle-move ask), so the move does not depend on the Lead remembering fill --self. Keep the existing quiet-move and handshake rules of project-lead SKILL.md «Restart the Lead»; update that text where it says the Lead starts this.

Success criterion: a watcher test shows a Lead over 0.33 gets the line once, a Lead under it gets none; docs updated; release routine.
