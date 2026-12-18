# Experiment: only the settings line on SubagentStart for narrow agents

Status: started 2026-12-17 by the Lead from a task line of the retro (Retro: ClaudeDevKit, 2026-12-17); no owner ask.

Task line: експеримент із двома варіантами: лише рядок налаштувань на SubagentStart для вузьких агентів, виміряти економію (item agent-kit/agent-start-rules-weight)

The item key is in brackets; pass it to `rules-kit change --item` as the retro skill says; the item record holds the evidence.

Success criterion: the change does what the task line says, with a test or a measured result, and the affected plugin bumped with its release mark.

## Build log

- Narrow helpers (`NARROW` in `plugins/agent-kit/scripts/rules_experiment.py`: overlap-checker, question-reader,
  records-reader, mechanical-editor, part-reader, message-reader, replayer, talk-reader, run-reader, console-reader)
  get one of two variants on SubagentStart, by a stable hash of the agent id: `full` (line and rules, as before) or
  `line` (the settings line only). Slot 0 logs each pick to `~/.claude/agent-kit/rules-experiment.jsonl`. Switch off:
  `"rules_experiment": false` in agent-kit.json. agent-kit 0.2.23.
- Measured before (static, 2026-12-17): the helper text is 5,832 chars, the line alone 278, so `line` drops ~5.5k
  chars (~1.4k tokens, chars/4, estimate) from every turn of a narrow helper. Past 7 days: 995 narrow launches of 1,946,
  2,014 assistant turns (one per message id), 37.1M input tokens; dropping ~1.4k tokens per turn is ~2.8M tokens, about 7.6% of the narrow
  helpers' input (most of it cache reads). Script: the job's `m.py`, method in this entry.
- Live result: `python plugins/agent-kit/scripts/rules_experiment.py report --days 7` gives launches, turns and input
  tokens per launch for each variant. Decide after ~100 launches of each: keep `line` if its tokens per launch drop
  and its turns per launch do not grow (a longer run would mean the helper missed a rule); the retro's signs on these
  types stay the quality check.

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Closing task (2026-12-18, «M: Короткі правила для вузьких помічників»)

The Lead's decision by the criterion above: `line` wins. Over 130 launches of each variant, input tokens per launch drop
in every helper type with runs of both, and turns per launch do not grow:

```text
full: 133 launches, 2.7 turns, 117,385 input tokens per launch
line: 131 launches, 2.6 turns, 101,489 input tokens per launch
dev-kit:overlap-checker full: 3 launches, 2.0 turns, 29,141 input tokens per launch
dev-kit:overlap-checker line: 3 launches, 2.0 turns, 24,552 input tokens per launch
dev-kit:question-reader full: 57 launches, 1.9 turns, 24,352 input tokens per launch
dev-kit:question-reader line: 43 launches, 1.9 turns, 21,012 input tokens per launch
dev-kit:records-reader full: 1 launches, 6.0 turns, 82,578 input tokens per launch
dev-kit:records-reader line: 0 launches, no runs
dev-kit:reviewer full: 16 launches, 8.0 turns, 720,886 input tokens per launch
dev-kit:reviewer line: 20 launches, 6.3 turns, 475,736 input tokens per launch
posting-scorer full: 2 launches, 3.5 turns, 121,337 input tokens per launch
posting-scorer line: 4 launches, 3.2 turns, 112,746 input tokens per launch
rules-kit:message-reader full: 25 launches, 2.0 turns, 30,507 input tokens per launch
rules-kit:message-reader line: 26 launches, 2.0 turns, 26,059 input tokens per launch
rules-kit:part-reader full: 11 launches, 2.0 turns, 71,726 input tokens per launch
rules-kit:part-reader line: 15 launches, 2.0 turns, 69,011 input tokens per launch
rules-kit:replayer full: 14 launches, 2.1 turns, 36,728 input tokens per launch
rules-kit:replayer line: 14 launches, 2.0 turns, 28,202 input tokens per launch
rules-kit:talk-reader full: 4 launches, 2.0 turns, 52,862 input tokens per launch
rules-kit:talk-reader line: 6 launches, 2.0 turns, 40,771 input tokens per launch
```

Do:

- Look once at quality before the change: the problems the store holds for these helper types (the retro's signs), `line`
  against `full` by the picks log. Clearly more problems with `line` for a type: that type keeps the full text.
- `dev-kit:reviewer` works on judgment, has few runs, and its tokens depend on the diff's size: say whether it was put
  in the experiment on purpose, and give it `line` only if its findings with `line` hold up (read a few of both); in
  doubt it keeps the full text.
- Make the result permanent: the types that won always get the settings line only; the random pick, its log and its
  setting go away (an old `"rules_experiment"` key in agent-kit.json does no harm). A type with too few runs to judge
  follows the result of the group.
- Write the result in [model choice](../docs/findings/model-choice-experiments.md), update the feature and tech docs that
  describe the experiment, remove the backlog item, close this plan.

Success criterion: a test gives a winning type the line alone every time and any other helper the full text; no code of
the random pick is left; agent-kit bumped with its release mark.

### Result (2026-12-18, agent-kit 0.2.30)

- Narrow helpers always get the settings line only; the random pick, its log, its script and its setting are gone.
- `dev-kit:reviewer` was in the experiment on purpose (added in 0.2.26, item `reviewer-rules-weight`). Its findings
  gave too little to tell, so it keeps the full text.
- The table above counts a continued helper twice (264 log rows, 257 helpers). Counted once, the line still wins in every
  type with runs of both; the numbers are in [model choice](../docs/findings/model-choice-experiments.md).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
