# The stored active time counts only the Manager's own work

Source: the defect in [BACKLOG.md](../BACKLOG.md) (found by the docs run of 2026-12-24): the stored active time of a task
counts a server left running in the background as work, while every clock should count the Manager's own work only, so the
median estimate and the misses the retro sees come out too long.

Rule: [Time left on each running task](../docs/features/task-time-left.md), "Estimates": a command that only serves
something (an app, a dev server) does not count.

Place: the view `active_spans` in `plugins/dev-kit/scripts/records/views.sql`. The live clock already leaves such commands
out: `session_works` in `plugins/dev-kit/scripts/sessions.py`.

Success criterion: for a task with a server left running in the background, the stored active time leaves the server run
out and still counts its own turns, helpers and finite background runs (tests, builds); a test shows both. The median of
`dev-kit-sessions estimate-basis` and the view's speed on the real store are compared before and after. The "Known limits"
line of the feature file and the view's comment say what is true after the fix; the BACKLOG.md item is removed.

Out of scope: a wait on the owner during a background run (the other known limit).

Status: fixed on the branch; the whole test run goes on. On a copy of the real store the medians did not change (ClaudeDevKit 9.1 min, Zhratva 9.2 min):
no finished server run belongs to a Manager; 8 ended runs in "Discuss:" and probe sessions are now left out. The view reads in 0.24 s, as before; the one-time
marking of old calls takes 2 s. The long times come from helpers continued hours later: a new BACKLOG.md defect.
Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
