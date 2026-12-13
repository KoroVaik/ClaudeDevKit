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

10. The retro checks every interaction that spends tokens, with no exceptions: the progress reports and the Lead's
    wakes on them included. This principle is written into the retro's rules (rules-kit retro skill; today it is not
    stated there). The message reader is told the progress report is a kind by design, so a regular report is not a
    «repeat» finding by itself; it still checks each report (time left given, reason on a big growth, needed at all).
    Owner's words: «ретро перевіряє абсолютно всі взаємодії, які тратять токени. Абсолютно всі, без виключень».

11. Every estimate is stored (the Lead's first one and each Manager report's) with the real end time of the task. The
    retro compares them and fixes the estimate rules when estimates miss by about 2 times or more (example: 20 min
    estimated, 2 hours real). Estimates learn from real past times, not guesses.

12. «лишилось ~N» counts only the Manager's own work. While it waits on the owner (open question, «чекає на тебе»)
    the clock stops and the status line shows «чекає на тебе» instead of a time. Data behind it: over 240 past Manager
    tasks the median wall time was 19 min but active work only 8 min; most wall time is waiting on the owner.

13. At night too (23:00-08:00) a missed report wakes the Lead to check the Manager: a task hung at 03:00 must not
    stand till morning. (Pushes to the owner keep their night rule.)

Settled by the closing check from the owner's words (2026-12-13):
- Every clock counts the Manager's work time only, waits on the owner taken out (from point 12): minute 10 (point 3),
  the 30% interval (point 4), the due time of a report (point 6), the Lead's first estimate (point 1) and the
  comparison with the real time (point 11). A background run or helper the Manager waits on counts as work, so a
  stuck long wait still makes a report overdue.
- Point 4: 30% of the time left in the Manager's latest report (owner's example: «приблизно 2 години» left, next
  report in about half an hour).
- Point 8's «about half again or more» and point 10's list of what the reader checks per report are build choices,
  not owner decisions; builders may tune them.
- Point 11 starts from data, not zero (owner: «вже є купа даних ... можна вже сформувати початкові дані»): the first
  estimate basis is seeded from past Manager runs per project, active time (analysis 2026-12-13 over 240 tasks:
  medians ClaudeDevKit 9 min, Zhratva 5, Job 2, Prishch 18; name words predicted little).

Builders' notes from the reviewer (2026-12-13; build decisions, not owner points):
- A missed report counts only while the Manager is working: not in «чекає», «чекає на тебе», an open question or
  «застряг», out of limit, or moving to a fresh context (`dev-kit-sessions check` already knows these states).
- An idle Manager cannot speak by itself: before a background wait (run, helper) longer than its next due report it
  states the expected wait in a report, and the due clock counts from it; a long helper runs in the background.
- The due time and the latest estimate live in the per-session registry or Watcher state, so they outlive a Lead
  restart and cover several Managers; each miss is reported once (like `stale`).
- No progress reports for a task under 10 minutes.
- Named exceptions needed: agent-kit duration ban (rules.md «Reply style»), project-lead «Wake-up» list (a new
  `report missed` event line) and the rule that a Manager's progress sends the owner nothing (point 8 overrides it);
  a big growth is not held by the mailbox.
- New message kind in messages.md, the Manager's kind list, message_kinds.py and hooks/message-form.py; the retro's
  repeat query and message-reader brief get the «by design» note; point 10 goes into the retro's scope section.
- Store each estimate with a task tag (project at least: the analysis found project the strongest signal; name words
  predicted little) so point 11 can compare like with like.

Builders' notes (from the talk's check of the code, not owner decisions): today the Lead never wakes by itself
(project-lead «Wake-up»), its status lines have no time field, there is no progress message kind, and agent-kit
«Reply style» bans stating a duration of agent work: these need the named exceptions and the new kind. Past session
run times are in the dev-kit records store (`session_overview`), a basis for the Lead's first estimate.

## Build design (Manager, 2026-12-13)

Spend: ~3% of the weekly limit, estimate; API: 0 USD.

- New kind `ПРОГРЕС` (Manager -> Lead), a mailbox kind: `ПРОГРЕС - лишилось ~N хв: <що роблю>`; on a big growth
  `...; виросло: <чому>`. Time as `~N хв` or `~N год`. Sent only by `dev-kit-sessions mail send`; optional
  `--next <min>` (at least 10) when a background wait runs longer than the next due report.
- `mail send` of a `ПРОГРЕС` parses the time left, stores it in the report clock and sets the next due to
  max(10 min, 30% of the left, `--next`) of work time. When the left grew to 1.5x the previous estimate or more
  (or the text has «виросло:»), the letter is delivered at once (wait 0), not held by a talk.
- `dev-kit-sessions add ... --estimate <min>`: the Lead's first estimate; the report clock starts at 10 min of work.
- Report clock file `report-clock.json` next to the registry: `{id: {left_s, at, estimate_min, due_key}}`. `check`
  runs it down only while the session works (a busy turn or a background run/helper of its own); waiting, waiting on
  the owner, a question, stuck, out of limit, a handoff stop it. At 0: event `missed | name | id | no report for
  N min of work (last estimate ~M min) | key`, once per due (the generic `mark` path). The Watcher passes `missed`
  at once, night included.
- Every estimate is a live event `estimate` (project, session, name, source lead|manager, minutes, reason) imported
  into records table `task_estimates`; view `estimate_misses` puts each task's estimates beside its real active time
  (sum of `turn_duration`) and flags a 2x miss. `dev-kit-sessions estimate-basis --project <p>`: median active
  minutes of the project's past Manager tasks, the Lead's seed for its first estimate.
- Rules: messages.md kind row; manager SKILL (when to send ПРОГРЕС); project-lead SKILL (estimate before start, status
  line `(лишилось ~N хв)` / `чекає на тебе`, growth sends the owner a status line at once with the reason, `missed`
  in Wake-up); agent-kit «Reply style» named exception; rules-kit retro scope (every token-spending interaction) and
  an estimate-miss query; message-reader «by design» note.
- Doers: code by `dev-kit:coder` (opus); rule text by the Manager through `rules-kit:edit-rules`; review by
  `dev-kit:reviewer` and the edit-rules rule reviewer.
