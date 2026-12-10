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
