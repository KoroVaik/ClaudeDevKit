# Discuss: time estimates of tasks in the Lead's statuses

Owner, 2026-12-13 19:4x, in L: ClaudeDevKit: «Запусти дискашн про те, щоб лід перед запуском роботи оцінював час
виконання задачі приблизний і писав це в статусі сесії поряд із статусом, скільки приблизно часу залишилось на
виконання. Також, якщо задача працює більше 10 хвилин, то лід має кожні 10 хвилин перевіряти статус цього менеджера, як
в нього йде виконання задачі, скільки по його розрахункам лишилось часу. Тобто, давайте це обговоримо вже детальніше в
дискашені.»

Context: just before, the owner asked why a Manager's tests ran so long (a full repository test run of 13+ min for a
change in rules-kit only). Today's rules: agent-kit «Reply style» bans stating a duration for agent work (size only,
a time only when asked, marked «не виміряно»; a wait the user sits through gets its estimate); project-lead «Wake-up»:
the Lead does not wake by itself and never uses notify_when_idle; spend-kit records how long past tasks took
(check what is stored there before proposing how estimates are made).

## Owner's approval

(written by the talk session)

Goal (owner, 2026-12-13): the owner sees roughly how much time is left on each running task, and the Lead notices
when a Manager hangs or does needless work (case: a Manager ran every test of the repository for a rules-kit-only
change; the owner thought it hung, the Lead did not know).

1. Before starting a task session the Lead estimates its rough time; the status line of a running session shows
   roughly how much time is left.
2. The Manager reports itself to the Lead; the Lead does not poll it on a fixed timer (a fixed 10-minute check would
   wake the Lead all night on long tasks: API runs and the like).
3. A task over 10 minutes: the Manager sends its first progress report at minute 10 (what it does, its own estimate
   of the time left), and also whenever its plan changes the time.
4. Each next report comes after 30% of the Manager's latest estimate (example: the Lead estimated 20 min; at minute
   10 the Manager says about 2 hours; its next report comes in about half an hour).
5. Reports come no more often than once in 10 minutes (near the end 30% would shrink to a minute or two).
6. When a report is due and does not come, the Watcher wakes the Lead to check that Manager (hung or doing needless
   work); the Lead is not woken by anything else for progress.
7. Status line form: only the time left, no time of the next report, e.g.
   `- працює - «M: Тести rules-kit» (лишилось ~15 хв)`.
8. When a Manager's report makes its estimate grow a lot (example: 20 min became 2 hours; builders: about half again
   or more), the Lead sends the owner a status line at once: the point is that he sees the current time left.
9. No per-case rules for needless work: when the estimate grows a lot, the Manager's report says why, and the Lead
   puts that reason into the status line; the owner judges whether the work is needed, e.g.
   `- працює - «M: Тести rules-kit» (лишилось ~2 год: запустив усі тести репозиторію)`.

Builders' notes (from the talk's check of the code, not owner decisions): today the Lead never wakes by itself
(project-lead «Wake-up»), its status lines have no time field, there is no progress message kind, and agent-kit
«Reply style» bans stating a duration of agent work: these need the named exceptions and the new kind. Past session
run times are in the dev-kit records store (`session_overview`), a basis for the Lead's first estimate.
