# Wait estimates close to the real time

Status: talk started 2026-12-04 in «Discuss: Точніші оцінки часу».

Owner's words (2026-12-03, Zhratva «Discuss: Перевірка фото рецептів»): «передай ліду щоб додав в беклог розгояд оціночного часу виконання, бо похибка надто велика».
Owner's yes to the talk: 2026-12-04, «Так».

Source: BACKLOG.md, entry «Wait estimates far above the real time» (what, why, cheapest test).

## Accepted so far

- 2026-12-04, owner «Так»: the owner hears a realistic time (e.g. «близько 3 хвилин») taken from measurements of the same kind of work, not a padded upper bound.

## Checked facts (2026-12-04)

- Stated estimates in Zhratva ran 5-20 times the real time (mockup review «до 10 хв» took 15-40 s; walkthrough «до 20-25 хв» took 0.5-2 min; only the app start matched).
- No rule says where "measured times" come from; no store of durations by kind of wait exists. The dev-kit records store has timestamps but no kind of wait.
- Likely causes: the rule asks for an upper bound with no source; the helper's "stop after N min" cut-off is shown as the wait time (global CLAUDE.md, "Never block the conversation while waiting"); series totals add up padded steps.

Success criterion: the owner approves a short plan for how sessions state a wait (a mockup, a model run, a build) so the stated time is close to the real one; the plan is written in this file's «Owner's approval» section with every agreed point in builder detail.
