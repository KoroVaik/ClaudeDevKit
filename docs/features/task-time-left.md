# Time left on each running task

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The owner sees roughly how much time is left on each running task, and the Lead notices when a Manager hangs or does
needless work. Case: a Manager ran every test of the repository for a rules-kit-only change; the owner thought it hung,
and the Lead did not know.

## Rules
Why: owner, 2026-12-13, «Discuss: Час виконання задач у статусах» (`plans/discuss-task-time.md`, «Owner's approval»).

### Estimates
- Before starting a Manager the Lead estimates the task's time of active work, starting from the median of the
  project's past Manager tasks (`dev-kit-sessions estimate-basis`).
- Every clock counts the Manager's own work only: time it waits on the owner or the Lead is taken out; its own
  background run or helper counts as work.
- Every estimate is stored with the task's real active time; the retro compares them and fixes the estimate rules when
  one misses by 2 times or more.

### Progress reports
- A task past 10 minutes of work: the Manager sends the Lead a «ПРОГРЕС» report with what it does and its own time
  left, and again after 30% of that time left (at least 10 minutes), and whenever its plan changes the time.
- The Lead is never woken on a timer. When a report is due and does not come, the Watcher wakes the Lead to check that
  Manager, night included.

### What the owner sees
- The `працює` status line shows only the time left: «- **Працює:** «M: Тести rules-kit» - прогін тестів (~15 хв)»; while the
  Manager waits on the owner it shows `чекає на тебе`, with no time.
- When the time left grows to 1.5 times the previous estimate or more, the report says why and the Lead sends the
  owner a status line with that reason at once: `(~2 год: запустив усі тести репозиторію)`. The owner judges
  whether the work is needed.
- The retro checks every interaction that spends tokens, progress reports and the wakes they cause included.

## Where it lives
- Rules: `plugins/dev-kit/skills/manager/SKILL.md` («Progress reports»), `plugins/dev-kit/skills/project-lead/SKILL.md`
  («States», «Start a Manager», «Wake-up»), `plugins/dev-kit/messages.md`, `plugins/rules-kit/skills/retro/SKILL.md`
  («Scope»).
- Code: `plugins/dev-kit/scripts/sessions.py` (`mail send`, `add --estimate`, `check`, `estimate-basis`), the records
  store (`task_estimates`, `estimate_misses`), `plugins/pc-kit/scripts/watch-servers.ps1` (`missed` line).
