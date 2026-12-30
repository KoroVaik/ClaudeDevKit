# Time left on each running task

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The owner sees roughly how much time is left on each running task, and the Lead notices when a Manager hangs or does
needless work. Case: a Manager ran every test of the repository for a rules-kit-only change; the owner thought it hung,
and the Lead did not know.

## Rules
Why: owner, 2026-12-13, approved in «Discuss: Час виконання задач у статусах».

### Estimates
- Every Manager starts with an estimate of the task's active work: the registry takes the median of the project's past
  Manager tasks by itself (`dev-kit-sessions estimate-basis`), and the Lead gives its own number only when the task is
  clearly far from that median.
- Every clock counts the Manager's own work only: time it waits on the owner or the Lead is taken out; its own
  background run or helper counts as work, a command that only serves something (an app, a dev server) does not
  ([Session titles show open questions](session-titles-show-state.md)).
- Every estimate is stored with the task's real active time: the Manager's own turns, helper runs and background runs,
  with time covered twice counted once. A helper continued later counts only while it works, not the idle time between.
  The retro compares them and fixes the estimate rules when one misses by 2 times
  or more.

Known limits: the stored real time does not know a wait on the owner, so a background run that goes on during one counts
in it; the clock of the progress reports leaves that time out when the Manager's last message says it waits.

### Progress reports
- A task past 10 minutes of work: the Manager sends the Lead a «ПРОГРЕС» report with what it does and its own time
  left, and again after 30% of that time left (at least 10 minutes), and whenever its plan changes the time. A report with
  no growth does not wake the Lead ([mailbox](session-mailbox.md), «When a letter is read»).
- The Lead is never woken on a timer. When a report is due and does not come, the Watcher looks at the Manager's records,
  night included. No activity (no reply, tool call or tool result of its own or of a helper for 10 minutes, and no
  background command of its own running): it wakes the Lead at once. Activity: it wakes the Lead only at the third miss in a row. What the Manager
  says about itself does not count. Why: Lead's decision, 2026-12-30 (`plans/cheaper-upkeep.md`): 9 of 10 such wakes ended with nothing to do.

### What the owner sees
- The `працює` status line shows only the time left: «- **Працює:** «M: Тести rules-kit» - прогін тестів (~15 хв)»; while the
  Manager waits on the owner it shows `чекає на тебе`, with no time.
- When the time left grows to 1.5 times the previous estimate or more, the report says why and the Lead sends the
  owner a status line with that reason at once: `(~2 год: запустив усі тести репозиторію)`. The owner judges
  whether the work is needed.
- The retro checks every interaction that spends tokens, progress reports and the wakes they cause included.

## Acceptance criteria
- A Manager is registered with no estimate given: its first time left is the median active time of the project's past
  Manager tasks (Estimates).
- A Manager works past 10 minutes: a «ПРОГРЕС» with the time left waits for the Lead's next letter or turn with the owner, and the next one is due after 30% of
  that time, never sooner than 10 minutes of work (Progress reports).
- A Manager with no activity for 10 minutes is past a due report, also at night: the Lead is woken once for that due time. A
  Manager idle on the owner's answer wakes nobody (Estimates, Progress reports).
- A Manager goes on with its work but sends no report: the first two due times wake nobody, the third wakes the Lead (Progress reports).
- The time left grows from 20 minutes to 2 hours: the owner gets a status line with the new time and the reason at once,
  also while he talks with the Lead (What the owner sees).
- A task estimated at 10 minutes takes 20 minutes or more of active work, helpers and background runs included: the
  retro's query lists it as a miss (Estimates).

## Built in
- `plugins/dev-kit/scripts/sessions.py`: `add --estimate`, `estimate-basis`, `mail send` of a «ПРОГРЕС», and `check`,
  which prints the `missed` line, counts only working time and tells activity from silence (`shows_activity`).
- `plugins/dev-kit/scripts/report_clock.py`: when the next report is due, and what counts as a big growth.
- `plugins/dev-kit/scripts/message_kinds.py`: the «ПРОГРЕС» kind, its time left and the reason of a growth.
- `plugins/dev-kit/scripts/records/schema.sql` (table `task_estimates`), `plugins/dev-kit/scripts/records/views.sql`
  (views `active_spans`, `estimate_misses`), `plugins/dev-kit/scripts/records/sources.py` (the import of estimates),
  `plugins/dev-kit/scripts/records/transcripts.py` (marks a command that only serves something, by `standing_runs.py`).
- `plugins/pc-kit/scripts/watch-servers.ps1`: wakes the Lead on a `missed` line.
- Rules: `plugins/dev-kit/skills/manager/SKILL.md` ("Progress reports"), `plugins/dev-kit/skills/project-lead/SKILL.md`
  ("States", "Start a Manager", "Wake-up"), `plugins/dev-kit/messages.md`, `plugins/rules-kit/skills/retro/SKILL.md`
  ("Scope").
- Tests: `tools/tests/test_sessions.py`, `tools/tests/test_records_sources.py`, `tools/tests/test_records_transcripts.py`,
  `tools/tests/test_watch_servers_events.py`.
