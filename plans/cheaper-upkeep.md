# Cheaper upkeep: a proposal for the owner

Owner, 2026-12-30: «Так» to «25 грудня ти просив подумати, як менше витрачати на ретро й перевірку документів, але не тоді. Запустити нову сесію, яка все порахує й принесе
пропозицію?». Goal it serves: `docs/product.md`, «Поточна ціль».

## The item (moved from BACKLOG.md)

Later, not now (owner, 2026-12-25): a proposal to him on how to spend less on upkeep that is not work on his projects, with the saving of each step;
nothing is built or switched off without his yes. His words: «треба сказати DevKit ліду, щоб подумав, як зменшити витрати на цих ретро і
перевірку документів. Бо виглядає це як величезні витрати по 10% на день тільки на не бізнес роботу».
The figures (store, `message_cost`, list price, 2026-12-24 UTC; about 23 USD per weekly 1%, an estimate): leads 151 USD (about 6.5%), retros 39 (1.7%),
docs checks 23 (1%), the vacancies schedule 28 (1.2%); together about 10%. The leads are the biggest part, not the retros and the docs; how much of it
is upkeep and how much leads real tasks is not measured.

These figures were counted before the size of the limit was fixed (`docs/findings/token-weights-and-weekly-limit.md`, "The limit holds more units during a usage offer"): count anew.

## What to deliver

1. What upkeep costs per week, as a share of the weekly limit with the size of each day (`spend-kit limit --day`), over at least the last two whole weeks: the leads per project, the
   retros, the docs checks, the vacancies schedule (project Job), and what else shows up. For the leads: how much leads real tasks (merges, starts, answers to the owner) and how much is
   upkeep (event wakes, no-change turns, start checks, status messages).
2. A proposal: 3-6 steps, the largest saving first. Each has its saving (with how it was counted), what the owner would lose, and the size of the build. What is already cheaper since
   2026-12-24 (the saving modes, the 150k floor of a compact, one mailbox message per batch) is not counted twice.
3. For the Lead: one short text in Ukrainian it can show the owner, and each step worded as a question whose advice is yes.

Not in this task: building or switching off anything; paid API runs. Reading the store costs nothing: `dev-kit-records` (`plugins/dev-kit/records.md`).

## Success criterion

- Each figure names its query and how many cases it rests on; an independent helper recounts the two largest.
- The proposal stands here; a finding worth keeping stands in `docs/findings/`.

## What upkeep costs

Two whole weeks of the limit, 15:00 UTC to 15:00 UTC: A = 2026-12-16..23, B = 2026-12-23..30. A share takes the size the limit had at the
message's time: 730.3M units before 2026-12-21 19:00 UTC, 1112.8M after (`spend-kit limit --day 2026-12-18` and `--day 2026-12-29`). All spend by the
store: A 97.4%, B 116.4% (work went on after the meter stood at 99%). Real work ran on about 4 days of A and 3 of B, so a week with no pause costs more.

| Kind of upkeep | A, % | B, % | Cases (A / B) |
|---|---|---|---|
| Leads: upkeep turns (split below) | 9.5 | 7.6 | 453 / 576 turns |
| Retros («Retro: ...») | 6.8 | 4.5 | 17 / 15 runs |
| Docs checks («Docs: ...») | 0.9 | 1.4 | 3 / 5 sessions |
| Their follow-up tasks («M: Docs <date>») | 1.4 | 1.8 | 3 / 4 sessions |
| Tasks a retro handed over (by the first prompt, approximate) | 2.8 | 1.9 | 19 / 12 tasks |
| **Together** | **21.3** | **17.1** | |
| Beside it: leads' real work | 11.7 | 8.9 | |
| Beside it: «Scheduled: Вакансії» (Job; he talks there himself, 58 messages) | 1.9 | 2.5 | 4 / 4 sessions |

Leads per project, all their turns, A / B: ClaudeDevKit 8.8 / 7.2, Zhratva 8.9 / 4.0, Job 2.6 / 1.4, Prishch 0.8 / 2.4, MyLife 0 / 0.8, MyPC 0 / 0.5.

The leads by what started the turn (72 session ids, 7332 calls):

| Started by | A, % | B, % | Turns (A / B) |
|---|---|---|---|
| Real: the owner's message | 4.7 | 5.1 | 136 / 269 |
| Real: a letter with finished work, a question, a stuck session | 4.1 | 2.4 | 153 / 139 |
| Real: a direct answer, an order, a closed talk | 2.9 | 1.4 | 83 / 59 |
| Upkeep: start after a custom compact or a crash | 2.8 | 2.3 | 54 / 61 |
| Upkeep: start for a plugin update | 0.8 | 0.4 | 13 / 14 |
| Upkeep: retro due, the letters of retro and docs sessions | 1.4 | 0.9 | 45 / 49 |
| Upkeep: «no report from a Manager» (`missed`) | 0.8 | 0.7 | 68 / 67 |
| Upkeep: a letter with only progress or a wait | 0.6 | 0.5 | 49 / 64 |
| Upkeep: the hourly timer of L: Job | 0.6 | 0.4 | 51 / 49 |
| Upkeep: limit notices | 0.4 | 0.4 | 14 / 39 |
| Upkeep: moves, full contexts, handoffs | 0.9 | 1.4 | 51 / 111 |
| Upkeep: the rest (a session waits long, restart asks, other letters) | 0.4 | 0.1 | 16 / 9 |
| Upkeep: a hook sends the reply back; the host asks for visible output | 0.9 | 0.6 | 92 / 113 |

Queries. Sessions: `SELECT ... SUM(units) FROM message_cost WHERE ts in the week GROUP BY` the title's prefix. The lead split: every row of `turns`
(`is_result = 0`, `dup = 0`, main session) of the lead sessions, its text read at `files.path` + `pos`, sorted by who sent it and the event or letter
kind; each message of `message_units` counts to the last such turn before it, helpers too. A helper's result counts to the turn before it.
Weak spots: a letter batch with one real letter counts as real; tasks of the retro are found by words in the first prompt, and a few of them were
defects from the backlog.

## Proposal

Savings are shares of a weekly limit, the mean of weeks A and B. Not counted: progress letters alone (they wake no lead since 2026-12-24), the saving
modes (they act only near the end of the limit), the 150k floor of a compact.

| # | Step | Saves a week | He loses | Build |
|---|---|---|---|---|
| 1 | A project's retro at most once in 3 days (now after 100 messages too, so once or twice a day). Critical lines go at once as now | ~3.5% | a repeated agent mistake is fixed up to 3 days later | small |
| 2 | A script merges a Manager's finished branch and closes its session; the lead gets one short turn for the result, and the whole job only on a conflict, deleted files or a failed step | ~1% | the lead looks at the list of changed docs after the merge, not before | medium |
| 3 | Docs check once in two weeks, not every week | ~1% | a stale doc may stand a week longer | small |
| 4 | «No report» wakes the lead only when the Manager shows no activity, or at the third miss in a row | ~0.5% | needless work of a busy Manager is noticed later | small |
| 5 | The hourly check for interview invites runs as a script; L: Job wakes only when there is something to push | ~0.5% | nothing | small |

Together about 6.5% a week, about a third of the upkeep.

How each saving was counted:

1. Cost hardly follows the volume: over 57 runs since 2026-12-08 a run costs 2.5M units plus 0.5M per 100 messages (r2 0.21). With 3 days between
   runs 9 of the 32 stay. Taken at 4.9M units each, the mean of the four runs of 2026-12-30 after a gap of over 5 days (the average run is
   2.8M), they cost 2.4% a week, not 5.6%: 3.2% saved, plus about 0.4% of the leads' turns around them. The tasks retros hand over are not counted
   as saved. He asked for frequent runs on 2026-12-04 («Раз на тиждень це дуже рідко»), so the step stays at 3 days: a week would save about 1% more.
2. 161 turns with `ГОТОВО` cost 0.026% each, 2.1% a week; a short event turn costs 0.011% (135 `missed` turns). The difference is 1.2%; some branches still
   need the lead, so about 1%. A script that merges a talk's branch exists for the super saving mode (`dev-kit-autostart finish`).
3. Docs sessions and their tasks cost 2.7% a week, half is 1.3%; a rarer run reads more changes, so about 1%. The weakest estimate: 8 docs sessions and 7 tasks.
4. 122 of 135 `missed` turns ended with no message and no stop: 0.6% a week.
5. 98 of 100 timer turns pushed nothing: 0.5% a week.

Checked and left out:

- Leads compact earlier (at 200k or 230k tokens, not a third of the window): a simulation over the same calls gives +1.8 / -0.1% and +1.5 / +0.5%: no
  sure gain, and the lead forgets more.
- The hook that sends a lead's reply back for its form (0.25% a week): small, and it guards what he sees.
- The host's «no visible output» (0.4% a week): the host's own behaviour, not ours to switch.
- The leads' real work and the vacancies: not upkeep.

After 2027-01-04 the limit is back at the smaller size, so the same work takes about 1.5 times the share it took from 2026-12-21 on.

## Decided

- Step 1 (how often a retro runs) is talked over with the owner in «Discuss: Як часто робити ретро». Not part of the build below.
- Steps 2, 3, 4 and 5: build them, the Lead's decision of 2026-12-30. The owner on step 2: «Два, мабуть, окей, я не знаю, що ти там придумала»; then on all that goes on inside the
  sessions: «тільки лід відповідальний за сесії менеджерів, вони системні. Тобто я туди взагалі ніяким стосунком не відношусь.»
- Step 2: the script does only what "Acceptance and merge" of the Lead's skill lets the Lead do with no judgment. Any other case (a dirty main checkout, a file the branch deletes or
  renames, an overlap, a conflict, a branch of a talk or of `M: Docs`, a Manager a talk waits for) goes to the Lead as now. The Lead still gets one letter with the result, and the owner still sees it.
- Step 4: «shows no activity» is measured from the transcript and the running helpers and commands, never from the Manager's words.
- Step 5: build here only what any project needs (a script that decides whether a scheduled wake is due). The part in the Job project goes through its lead: tell the Lead what to pass on.

## State

Done 2026-12-30: counted and proposed, nothing built or switched off then.
Recount by two independent helpers from the store: the leads in all 21.2 / 16.5% (here 21.2 / 16.5), their event, move and timer turns 3.5 / 2.6% (here 3.4 / 2.9:
a helper's result counts to its turn here), the retros 6.8 / 4.5% (the same), 9 of 32 runs left with 3 days between them (the same).
The split of the leads' letters and restarts was not recounted.

## Build (steps 2-5)

- Step 3, built: `DOCS_DAYS` is 14 (`plugins/dev-kit/scripts/docs_weekly.py`). The files of rules-kit still say «weekly docs run»: another
  session edits them now; the word is only a name there.
- Step 4, built: `sessions.shows_activity`, `report_clock.pass_quietly`. Replayed over the 219 `missed` lines the leads got since 2026-12-13 (each
  Manager's transcript cut at the time of the line): 146 (67%) would have woken nobody, every one with no activity still wakes the lead. Of the
  17 where the lead then did something with that Manager, 6 still come at once or at the third miss; the other 11 were answers to
  other letters or a wait not reported. So the saving is about 0.4% a week, not 0.5%.
- Step 5, built: a line `every <N> min | run <command>` in `## schedule` (`plugins/dev-kit/scripts/scheduled_scripts.py`, run by the watcher). In the store 109 hourly checks of
  L: Job since 2026-12-16 printed no push line.
  For L: Job (its lead does it): add to `## schedule` of its `.claude/dev-kit.md` the line
  `- L: Job | every 60 min | run .venv/Scripts/python scripts/reviews.py alert-push | Interview invite push: кожен рядок після двокрапки надішли як PushNotification і покажи в чаті:`
  (several printed lines come joined by « / »), and delete the hourly CronCreate job and its rule in «Interview invite push».
- Step 2, built: `plugins/dev-kit/scripts/acceptance.py`. Of the 199 `ГОТОВО` letters of Managers kept in the mailboxes (the last two weeks) it would have taken
  91 (46%; ClaudeDevKit 48, Zhratva 37) after the review's fixes; the rest: a letter that asks for more or sets a condition (or is not worded as a bare «злити») 75, a deleted or renamed
  file 12, a session begun from another 5, a talk 8, a docs task 7, the owner wrote there 1. A main copy with unsaved changes at the time is not in the records, so the true share is lower: on 2026-12-30 the main copies
  of Job and Prishch had some. Files outside git that would be lost are not in the records either. The saving is then about 0.5% a week, not 1%. Replayed on a clone with the 12 newest merges of ClaudeDevKit's main: 9
  merged to exactly the commit the lead's merge gave, 3 left to the lead for a deleted file. The closing steps ran only in tests, with a fake `claude`.

After a week (from 2027-01-06), the saving:

- Step 2: the turns of the leads whose text holds `ГОТОВО`, split by «Скрипт злив» in it, and the units of each kind (was 161 turns in two weeks at 0.026% of
  the limit each).

- Step 3: `SELECT substr(started,1,10) AS day, name FROM registry WHERE name LIKE 'Docs:%' OR name LIKE 'M: Docs%'`, and the units of those sessions with
  `SELECT name, SUM(units) FROM message_cost JOIN sessions USING (session_id) WHERE ts >= '<from>' AND (name LIKE 'Docs:%' OR name LIKE 'M: Docs%') GROUP BY name`
  (was 2.3-3.2% a week; count over two weeks).
- Step 4: the turns of the leads whose text holds `missed: ` and `no report for` (`turns` with `is_result = 0`, read at `files.path` + `pos`): was
  67-68 a week.
- Step 5: `SELECT COUNT(*) FROM turns WHERE project = 'Job' AND wakeup_source = 'schedule_wakeup' AND dup = 0 AND ts >= '<from>'`: was about 50 a week.

Spend: ~0.1% of the weekly limit, estimate (the count); the build: ~0.5%; API: 0 USD.
