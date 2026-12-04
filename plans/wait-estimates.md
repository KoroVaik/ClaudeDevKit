# Wait estimates close to the real time

Status: talk started 2026-12-04 in «Discuss: Точніші оцінки часу».

Owner's words (2026-12-03, Zhratva «Discuss: Перевірка фото рецептів»): «передай ліду щоб додав в беклог розгояд оціночного часу виконання, бо похибка надто велика».
Owner's yes to the talk: 2026-12-04, «Так».

Source: BACKLOG.md, entry «Wait estimates far above the real time» (what, why, cheapest test).

## Accepted so far

- 2026-12-04, owner «Так»: the owner hears a realistic time (e.g. «близько 3 хвилин») taken from measurements of the same kind of work, not a padded upper bound.
- 2026-12-04, owner: «Треба придумать архфтектуру щоб логування і збір інфи були легкими і не ставали окремой задачой агента на яку тратяться токени». Measuring and collecting must cost the session no work and no tokens.

- 2026-12-04, owner «Ок» to: the records store takes wait times from transcripts by itself, and before a launch a hook gives the session a hint like «такі макети йшли 30-60 с»; the session only repeats that number to the owner.
- 2026-12-04, owner «Ок» (after asking «Тобто агент сам вирішуватиме скіки це часу приблизно?» and hearing: yes, only for a kind of work never measured; after the first run the measured time is used): with no measurement the session says its usual guess with no padding (e.g. «зазвичай кілька хвилин»); the padded bound stays only as the hard stop limit.

Checked for the design (2026-12-04): the dev-kit records store already imports each helper run's `subagent_type` and end time/`totalDurationMs` from transcripts with no hook or agent work (`transcripts.py:189-192`, `492-503`); it keeps no description text and does not pair a background shell command with its finish notice. A PreToolUse hook can add text to the session's context while allowing the call (`hookSpecificOutput.additionalContext`, code.claude.com/docs/en/hooks, "PreToolUse decision control").

## Checked facts (2026-12-04)

- Stated estimates in Zhratva ran 5-20 times the real time (mockup review «до 10 хв» took 15-40 s; walkthrough «до 20-25 хв» took 0.5-2 min; only the app start matched).
- No rule says where "measured times" come from; no store of durations by kind of wait exists. The dev-kit records store has timestamps but no kind of wait.
- Likely causes: the rule asks for an upper bound with no source; the helper's "stop after N min" cut-off is shown as the wait time (global CLAUDE.md, "Never block the conversation while waiting"); series totals add up padded steps.

Success criterion: the owner approves a short plan for how sessions state a wait (a mockup, a model run, a build) so the stated time is close to the real one; the plan is written in this file's «Owner's approval» section with every agreed point in builder detail.

## Build detail (draft, becomes «Owner's approval» on the owner's «так» to the short plan)

1. Records store importer (`plugins/dev-kit`, `transcripts.py`): for each helper run keep `subagent_type`, the call's `description` text (not only its hash) and the real duration (`totalDurationMs`, or launch time to its finish notice for a background run); for each background shell command keep its `description` and pair its finish notice with the call so it gets an end time. No hook, no session work: the importer already runs on every store query.
2. A "kind of wait" key: helper type plus the main words of the description (e.g. `web-kit designer` + «мокап»); for a shell command, its description. A small store command returns, for a key, the typical (median) time and the range of the last runs of that kind in the same project.
3. A dev-kit PreToolUse hook on Agent and Bash/PowerShell launches that run in the background: it queries the store for the kind and adds one line to the session's context (`hookSpecificOutput.additionalContext`), e.g. «такі запуски йшли 30-60 с, зазвичай 40 с»; with no runs of that kind it adds nothing. The hook only reads; it never blocks the call; it must be fast (a time limit inside it).
4. Rules: the owner's global rule «Never block the conversation while waiting» and its status-line lines (global `CLAUDE.md`, edited through `rules-kit:edit-rules`) and `dev-kit:manager` say: the stated time is the hint's typical time («близько 40 секунд»); with no hint, the session's own usual guess with no padding; the hard stop limit (about twice the estimate) and a helper's "stop after N min" stay internal and are never told to the owner as the wait time; a series is stated as the sum of its steps' typical times.
5. Check after build: on a few real waits in Zhratva, the stated time is within about 2 times of the real one (the store query from point 2 shows it).
