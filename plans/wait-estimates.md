# Wait estimates close to the real time

Status: talk started 2026-12-04 in «Discuss: Точніші оцінки часу».

Owner's words (2026-12-03, Zhratva «Discuss: Перевірка фото рецептів»): «передай ліду щоб додав в беклог розгояд оціночного часу виконання, бо похибка надто велика».
Owner's yes to the talk: 2026-12-04, «Так».

Source: BACKLOG.md, entry «Wait estimates far above the real time» (what, why, cheapest test).

## Accepted so far

- 2026-12-04, owner «Так»: the owner hears a realistic time (e.g. «близько 3 хвилин») taken from measurements of the same kind of work, not a padded upper bound.
- 2026-12-04, owner: «Треба придумать архфтектуру щоб логування і збір інфи були легкими і не ставали окремой задачой агента на яку тратяться токени». Measuring and collecting must cost the session no work and no tokens.

- 2026-12-04, owner «Ок» to: the records store takes wait times from transcripts by itself, and before a launch a hook gives the session a hint like «такі макети йшли 30-60 с»; the session only repeats that number to the owner.

Checked for the design (2026-12-04): the dev-kit records store already imports each helper run's `subagent_type` and end time/`totalDurationMs` from transcripts with no hook or agent work (`transcripts.py:189-192`, `492-503`); it keeps no description text and does not pair a background shell command with its finish notice. A PreToolUse hook can add text to the session's context while allowing the call (`hookSpecificOutput.additionalContext`, code.claude.com/docs/en/hooks, "PreToolUse decision control").

## Checked facts (2026-12-04)

- Stated estimates in Zhratva ran 5-20 times the real time (mockup review «до 10 хв» took 15-40 s; walkthrough «до 20-25 хв» took 0.5-2 min; only the app start matched).
- No rule says where "measured times" come from; no store of durations by kind of wait exists. The dev-kit records store has timestamps but no kind of wait.
- Likely causes: the rule asks for an upper bound with no source; the helper's "stop after N min" cut-off is shown as the wait time (global CLAUDE.md, "Never block the conversation while waiting"); series totals add up padded steps.

Success criterion: the owner approves a short plan for how sessions state a wait (a mockup, a model run, a build) so the stated time is close to the real one; the plan is written in this file's «Owner's approval» section with every agreed point in builder detail.
