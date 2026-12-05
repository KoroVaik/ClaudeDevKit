# Show where the weekly limit went

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

Status: built (`spend-kit stats`), 2026-11-25.

## Purpose
The owner asks the project lead «покажи статистику витрат» and gets, in chat, how the current weekly limit
split across projects, tasks, agents and skills, with past weeks kept for comparison.

## Rules
### Shown on request, as a chat table
- The owner asks the Lead (any project lead) in his own words; the Lead replies with a text table in chat. No new screen,
  page or push.
- Period: the current weekly limit window (its start and end dates in the header), shares as % of the weekly
  limit, the same base the Claude app shows.

- `spend-kit stats --json` prints the same numbers as one JSON object (shares as numbers, tasks with their project, agents
  with their model) for the retro's weekly report, which shows the last closed week in full (`--week -1`) and the current
  week's per cent in one line.

### Groups
- Before the groups, the spend by cause with last week's share: [Catch wasted work](catch-wasted-work.md).
- Projects: every project with a share, largest first.
- Tasks: the top 5 sessions by share, as «project · session title».
- Agents: subagent type and model, share and number of runs.
- Skills: marked «приблизно»; a skill's share is the units of the session turns from its launch to the
  turn's end. A skill works inside a session, so an exact split is not possible.

### Detailed report on request
When the owner asks for more («детальніше», «по всіх агентах», «скільки пішло на помічників»), the Lead shows the
asked group in full instead of the top 5: e.g. every subagent type with its model, share, number of runs and
usual units per run. Same data, no new tracking. The retro does not need it: it already gets spend-kit's
`table` (sessions, subagent types and models) with its findings.

### One project over the last N days, with a comparison
For the retro (and any Lead asked «що з'їв проєкт X за N днів»): `spend-kit stats --days N [--project NAME] [--compare]
[--json]`.
- `--days N` replaces the weekly window with the last N days up to now; `--project NAME` keeps one project (the name the
  Проєкти group shows; a worktree counts to its repository). Without `--project` every project counts. `--project` and
  `--compare` need `--days`; the view has no `--week` or `--detail`.
- Shown: the project's share of the weekly limit for that period (always units over the limit in units, so an estimate),
  its helpers (subagent type and model: share, runs, units per run), its skills (share, launches, units; roughly) and the
  biggest consumer (the helper or skill with the most units). `--json` gives the same as numbers.
- `--compare` adds the same numbers for the N days before and marks every helper whose units per run grew against that
  period (`зросло`); a helper that was not there before is shown as new, not as grown.
- Limit of the previous period: it is counted from the transcripts, which Claude deletes after about 30 days, so a
  previous period (days N to 2N back) is complete only when 2N is up to about 30 days; further back it is thin or empty
  and says so. The per-session spend files `sessions/<id>.json` last 60 days but hold no per-helper-run or per-skill
  split, so they do not extend it.
- A run of a helper is one subagent file with units in the period; a skill launch is one `/command` or Skill call that
  has units in the period. Cost per run is the mean (units over runs).

### Not done: week-over-week jumps in the retro
A retro finding «a task's or agent's share jumped versus last week» was dropped (owner «Ок», 2026-11-25): a
weekly share grows with the amount of work too, so the retro would chase noise; spend-kit already flags
long sessions, coder runs on Opus and token waste.

### Log everything, keep weekly totals forever
Owner: «логувати треба все що тіки можна, щоб потім бачити повну картину витрат». Claude deletes session
transcripts after 30 days and spend-kit keeps its own per-session totals for 14 days, so at each weekly limit
reset spend-kit stores that week's totals (projects, tasks, agents, skills) in a file that is never cut. The
table can then compare with past weeks («минулого тижня Zhratva 40%, цього 31%»).

The numbers come from the [store of records](ask-one-store-of-records.md) when it is there, with the same result as from
the transcripts; only transcripts that still exist are counted, as before.

Known limits: a week is stored only when `spend-kit stats` runs or a session ends, not at the reset itself, and a
week that ended more than 21 days ago is skipped (its transcripts are partly gone), so a week with no session end
and no `stats` run within 21 days after it is lost.

## Acceptance criteria
- The owner writes «покажи статистику витрат» to the Lead and gets the table below for the current limit week.
- Shares are % of the weekly limit and add up to the header's total, give or take rounding.
- After a weekly reset, the past week's totals stay readable after its transcripts are deleted.
- Skills are labelled «приблизно».
- Asked «покажи детальніше по агентах», the Lead lists every subagent type and model with share, runs and usual units per run.
- `stats --days N --project NAME --compare` prints that project's share of the weekly limit for the last N days, its
  helpers and skills with runs, cost per run with the grown helpers marked against the N days before, and the biggest consumer.

## Approved design
Mockup (the chat reply; numbers are made up):

```
Тиждень ліміту: 18.11 - 25.11, витрачено 95%

Проєкти
  ClaudeDevKit   52%
  Zhratva        31%
  PC Service           12%

Задачі (топ-5)
  ClaudeDevKit · Плавна зупинка при ліміті   14%
  Zhratva · Схвалення страви                  11%
  ClaudeDevKit · Lead                          9%
  PC Service · Перезапуск сесій                      7%
  Zhratva · Фото страв                         6%

Агенти
  coder · Sonnet          18%  (23 запуски)
  investigator · Sonnet    7%  (11)
  reviewer · Sonnet        4%  (9)
  core-engineer · Fable    6%  (1)

Скіли (приблизно)
  new-feature      22%
  discovery-round   8%
  fix-bug           6%
```

Acceptance criteria: the section above, written there at the approval.
User situation: the owner sees the limit run low and wants to know which work ate it, to decide what to cut
or run on a cheaper model.
State: built

## Built in
- The table, `--detail`, `--week` and `--json`: `plugins/spend-kit/scripts/spend.py` (`stats`, `render_stats`).
- The never-cut weekly totals: `plugins/spend-kit/scripts/spend.py` (`write-session --archive`, `weekly.jsonl`).
- What the Lead runs: `plugins/dev-kit/skills/project-lead/SKILL.md` («покажи статистику витрат»).
