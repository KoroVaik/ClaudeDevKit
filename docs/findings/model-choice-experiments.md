# Model choice experiments

Results that set a helper's model, reasoning level and start text. The rules they set: [Catch wasted work](../features/catch-wasted-work.md),
"Model choice without micromanagement"; [Keep common agent rules in agent-kit](../features/global-rules-plugin.md), "One resolved line, no placeholders".

## Investigator: Opus low

- Claim: after one research brief the owner said «Так» to the result; the run cost about 30% less on Opus low than
  on Sonnet high, both answering correctly (one sample, 2026-11-27).
- Consequence: `dev-kit:investigator` runs on Opus with low reasoning.

## Reviewer: Opus low

- Claim: 58 runs per variant; about 126k units per run on Opus low against 218k on Sonnet high, with fewer signs
  per run (0.57 against 0.71) (retro, 2026-12-08).
- Consequence: the `dev-kit:reviewer` experiment is decided; `plugins/dev-kit/agents/reviewer.md` sets Opus with low
  reasoning.

## Coder: Opus low

- Claim: 18 runs per variant, by 2026-12-03 (Opus 5.5); about 0.7M units per run on Opus low against 1.0M on Sonnet high,
  with fewer signs per run (1.3 against 1.7).
- Not repeated on Opus 5.6, where a coder run costs more: about 1.9M units (42 runs of 2026-12-22 to 2026-12-24, 79.3M).
- Claim: in «M: Єдина база записів» (2026-12-02) four Sonnet high coders took over half of the session's 3.7% of the
  weekly limit, each 2-3 times an Opus low coder there (retro, 2026-12-03).
- Consequence: the `dev-kit:coder` experiment is decided; `plugins/dev-kit/agents/coder.md` sets Opus with low
  reasoning.

## Rule reviewer: Sonnet high stays

Ten past briefs of 2026-12-30 were run again on 2026-12-31 at their old commits, once at medium and once at high (Sonnet 5.6). Two
reviewers on Opus compared each pair and the first run's answer without knowing which was which. A problem counts when a later
commit fixed it or the text plainly shows it.

| | Medium | High again |
|---|---|---|
| Confirmed problems found, of 94 | 45 | 59 |
| Of them critical or important, of 49 | 29 | 33 |
| Critical, of 4 | 3 | 4 |
| False problems | 4 | 5 |
| Units, ten runs | 2.19M | 2.75M |

- Claim: medium costs about 20% less and finds about 24% fewer confirmed problems. It missed a critical one that high found:
  a merge condition in parentheses that the script would have ignored.
- Claim: the gain would be about 26M units in four weeks (20% of 131M in 495 runs), about 0.6% of the limit a week.
- Limit: one run per setting and brief. Two runs at high differ a lot too, so one review never finds everything: high again found 59 of the 94.
- Consequence: `rules-kit:rule-reviewer` keeps high reasoning.

## Narrow helpers: the settings line only

Half of the runs of the helpers with a fixed output got agent-kit's settings line and its helper rules on start
(`full`), half the line alone (`line`), 2026-12-17 to 2026-12-18. One count per helper; a continued one counts once.

| Helper | Runs, full / line | Input tokens per run, full / line | Turns per run, full / line |
|---|---|---|---|
| `dev-kit:overlap-checker` | 3 / 3 | 29,141 / 24,552 | 2.0 / 2.0 |
| `dev-kit:question-reader` | 57 / 43 | 24,352 / 21,012 | 1.9 / 1.9 |
| `rules-kit:message-reader` | 25 / 26 | 30,507 / 26,059 | 2.0 / 2.0 |
| `rules-kit:part-reader` | 11 / 15 | 71,726 / 69,011 | 2.0 / 2.0 |
| `rules-kit:replayer` | 14 / 14 | 36,728 / 28,202 | 2.1 / 2.0 |
| `rules-kit:talk-reader` | 4 / 6 | 52,862 / 40,771 | 2.0 / 2.0 |
| a project's own scorer | 2 / 4 | 121,337 / 112,746 | 3.5 / 3.2 |
| `dev-kit:reviewer` | 11 / 18 | 673,543 / 463,898 | 7.4 / 6.0 |

- Claim: every type used fewer input tokens with the line alone, with no more turns. The types differ in size and
  fell unevenly into the halves, so only the rows compare, not a total.
- Claim: no quality loss was seen in the store of records. `rules-kit:replayer` had more `redone` signs with the line
  (8 of 14 runs against 2 of 14), but they mark batches started again for the next rule text, with both variants in
  the same batch and answers of the same form; they are not failed runs.
- Claim: `dev-kit:reviewer` was added on purpose later (agent-kit 0.2.26, retro item `reviewer-rules-weight`), and its
  result is open: its tokens follow the size of the diff, and of the findings checked in the code 5 of 6 (line) and 2 of 4
  (full) were real, the rest not checked. Three line runs ran scripts or wrote outside the job's folder, no checked full run
  did; the tasks differed, so the cause is not known.
- Consequence: the narrow helpers (`NARROW` in `plugins/agent-kit/hooks/session-line.py`) and those a project names in
  `narrow_helpers` always get the line alone. The types with no run in one half (`dev-kit:records-reader`,
  `dev-kit:mechanical-editor`, `spend-kit:run-reader`, `spend-kit:console-reader`) follow the group. So do
  `rules-kit:approver` and `web-kit:shot-taker`, added 2026-12-19 with no runs compared. The approver judges too, but its
  answer has a fixed form (`approve` or `reject: <why>`) and never goes to the owner; commit 2d984a96 records no other reason.
  `dev-kit:reviewer` works on judgment, its answer is free text, and it keeps the full rules.
- Claim: a trial of the line alone for `rules-kit:rule-reviewer` was dropped before it was built. In 118 runs
  (2026-12-17 to 2026-12-24) the rules text was about 1.6% of its own units and 0.18% of all helpers' units. Its runs
  differ so much in size (standard deviation 1.35 times the mean) that showing a 1.6% saving would take about 110,000
  runs per variant.
- Consequence: `rules-kit:rule-reviewer`, whose work is judgment too, keeps the full rules.

## Coder: the compaction window stays at the host's 400K

- Claim: on 2026-12-23 `dev-kit:coder` began to compact in the middle of its runs. Two causes, inferred from the data and
  not documented:
  - the 1M window saved for Opus 5.5 does not carry over to Opus 5.6. The behaviour and its measurements:
    [Claude facts](../../plugins/dev-kit/claude-facts.md), "Without a saved window, Opus 5.6 subagents auto-compact below 400K, not near 1M";
  - Opus 5.6 coders fill the context faster: 14.5K tokens a turn against 3.4K on Opus 5.5 (since 2026-12-10), with 5.6 tool calls
    a turn against 1.9. The median brief grew only from 2.5K to 3.8K characters.
- Not checked: how much of the faster growth is the model and how much the larger tasks of that day.
- Claim: an earlier compaction saves almost nothing. All 42 Opus 5.6 runs of 2026-12-22 to
  2026-12-24 were replayed by a script at other windows (at 400K it gives 80.1M units and 43 compactions, the real runs 79.3M and 42): 300K saves 1.6%, 250K 0.2%,
  200K costs 10% more, 150K 53% more, 1M 25% more.
- Claim: smaller steps cost more than a compaction. An Opus 5.6 coder spends a median of 375K units before its first edit
  and holds 175K of context by then; the first turn after a compaction costs 102K units and holds 82K.
- Not checked: whether a coder works worse after a compaction.
- Consequence: no experiment, no `autoCompactWindow` in `plugins/dev-kit/agents/coder.md`, the coder's step size stays.
  Setting the window back to 1M for Opus 5.6 would make coders dearer.
