# A shared scheduler for projects

Status: started 2026-12-10 by the Lead (request from L: Job; owner «+» in L: ClaudeDevKit).

## Owner's words

To L: Job («Discuss: Розклад без зайвих сесій», 2026-12-10): «не варто городити костилі, а треба попросити DevKit ліда,
щоб імплементив нормальний планувальник, на який можна підписуватися на якісь конкретні часові інтервали»; «Отже, треба
зробити скедлюнінг всього на рівні DevKit плагіна, щоб він давав таку можливість і підтримував це централізовано». Then
«так» to «Просимо DevKit Lead зробити загальний планувальник, а Job на нього підписується?», and «+» in L: ClaudeDevKit to
starting this session.

## What Job needs

Full points: C:/Users/korov/MyRepositories/Job/plans/schedule-talk.md, «Owner's approval», points 2, 5, 6, 10 (read only;
never edit Job).
- A project subscribes a duty to a time interval (Job: daily 9:00).
- The scheduler (PC Service's watcher, durable, like «retro due» in plugins/pc-kit/scripts/watch-servers.ps1:1853-1887)
  wakes the subscribed session directly (Job: a standing background session «Scheduled: Вакансії» that the Job Lead starts
  and restarts).
- A wake missed while the PC was off is caught up later.
- After the work the woken session writes an agreed code word in its chat (Job: `оновлено-<YYYY-MM-DD>`); the scheduler
  checks the transcript for it at no token cost; a missing word makes the project's Lead push the owner.
- How it is built is the plugin's call. Not checked: waking an idle background session by a message
  (plugins/dev-kit/claude-facts.md:475) - check it first, cheaply.

## Success criterion

A project declares a subscription in its profile (or the way you design), the watcher wakes the named session on time and
catches up a missed wake, the code-word check works without a model call, and a missing word reaches that project's Lead
as an event that pushes the owner. Tests cover the schedule maths, the catch-up and the code-word check; one live wake of a
test session. Docs: a feature file, the profile standard. When done, the Lead tells L: Job how Job subscribes.

## Spend line

(keep per `dev-kit:manager`, «Stating the cost of work»)

## Proposed design (for the Lead's go)

1. Profile section `## schedule` in a project's `.claude/dev-kit.md`, one line per duty:
   `- <session name> | daily 09:00 | word оновлено-{date} | check after 120 min | <wake text>`.
   Documented in `docs/tech/project-profile.md`; feature file `docs/features/scheduled-wakes.md`.
2. `dev-kit-sessions schedule due --project <root> --state <file>` (python, no model): reads the section, gives the slots
   that are due now, including the newest slot missed while the PC was off (one catch-up, not one per missed day), and the
   slots whose check time passed. Unit tests: schedule maths, catch-up, code-word check on a sample transcript.
3. Watcher `Invoke-Schedule` in `Invoke-WakePass` next to `Invoke-RetroDue`: for each project with a live Lead, a due slot
   is sent to the named session with `Send-Wake` (same path as other wakes); a stopped or missing session becomes an event
   line `schedule: <session> не запущена` for that Lead (the Lead restarts it, as Job's plan says). After the check delay
   the watcher reads the session transcript (`Test-TranscriptHas`, no model call) for the word, only in text written after
   the wake; missing -> event line `schedule missed: <session> <date>` for the Lead, who pushes the owner. State in
   wake-state.json `Schedule` (keys per slot, pruned after 3 days). Watcher test like test_watch_servers_retro.py.
4. First, a cheap live check: wake an idle throwaway haiku background session by `Send-Wake` and see it start a turn
   (claude-facts.md:475 open point); result goes to facts via dev-kit:facts-keeper. Then one live wake of a test session
   through the watcher.
5. Bump pc-kit and dev-kit versions with release marks.

## Spend line

Subscription only so far; no API spend (haiku one-shots for the live wake check run on the subscription).

## Outcome (2026-12-10)

Built as designed with the Lead's three refinements. Tests: full suite OK; new test_scheduled_wakes.py, test_watch_servers_schedule.py.
Live: an idle background session starts a turn on a SendMessage (claude-facts.md updated). Not done: a live wake through
the running watcher (needs a project with a `## schedule` line after the plugin update).
How Job subscribes: add to Job's `.claude/dev-kit.md`:
`## schedule` / `- Scheduled: Вакансії | daily 09:00 | word оновлено-{date} | check after 120 min | <wake text without the word>`.
Spend: subscription only, API 0 USD.
