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
