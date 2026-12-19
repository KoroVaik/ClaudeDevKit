# Two small defects of 2026-12-19

Both are the last two items of BACKLOG.md (remove each when fixed).

1. `spend-kit` counts different `dev-kit:question-reader` runs as one repeated launch: `signals.py` `same_task` compares
   only the agent type and the description, not the prompt. Success: a failing test first (two runs with the same type
   and description but different prompts are no repeat; a true repeat still counts), then it passes.
2. `tools/tests/test_no_addon.py` fails on main: the fact «A subagent can start another subagent» in
   `plugins/dev-kit/claude-facts.md` names an add-on's agent. Reword it with no add-on name (the file's only writer is
   `dev-kit:facts-keeper`). Success: that test file passes.

## Status

- Done. 1: `same_launch` in `signals.py` compares the prompts too (Jaccard >= 0.6), for repeated launches and redone steps.
  The threshold rests on 1005 past pairs of launches with like descriptions: the question-reader pairs sampled
  shared 0.0-0.3 of their words, sampled reruns over 0.9. Left: partitions of one big job with near-equal prompts still count. New test failed before the fix, passes after.
- 2: the fact names no add-on; `test_no_addon` passes. Release: spend-kit 0.1.28 (a facts edit alone bumps nothing).
- Checks: lint 0 errors; the spend and no-addon test files pass. The whole test run was not done (weekly limit).
- Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
