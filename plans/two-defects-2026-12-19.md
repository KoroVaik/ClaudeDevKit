# Two small defects of 2026-12-19

Both are the last two items of BACKLOG.md (remove each when fixed).

1. `spend-kit` counts different `dev-kit:question-reader` runs as one repeated launch: `signals.py` `same_task` compares
   only the agent type and the description, not the prompt. Success: a failing test first (two runs with the same type
   and description but different prompts are no repeat; a true repeat still counts), then it passes.
2. `tools/tests/test_no_addon.py` fails on main: the fact «A subagent can start another subagent» in
   `plugins/dev-kit/claude-facts.md` names an add-on's agent. Reword it with no add-on name (the file's only writer is
   `dev-kit:facts-keeper`). Success: that test file passes.

## Status

- Not started.