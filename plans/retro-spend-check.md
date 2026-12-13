# Critical retro item: «M: Ретро - звіт і розбір сесій» spent 2.6% of the weekly limit in one day

Retro scan 2026-12-14 00:02 (sets ClaudeDevKit and spend-kit, `scan-2026-12-14-000204.md`): `M: Ретро - звіт і розбір
сесій (856362bf)`, worktree `.claude/worktrees/retro-build`, spent 2.6% of the weekly limit (16.3M units) on 2026-12-13;
critical. Transcript: C:/Users/korov/.claude/projects/C--Users-korov-MyRepositories-ClaudeDevKit--claude-worktrees-retro-build/856362bf*.jsonl
(large: read with helpers, `rules-kit` and `spend-kit session` commands first).

Do (rules-kit retro skill, «The Lead's part», `retro due: critical`): find where the spend went (which steps, helpers,
re-reads, test runs) and whether a rule line caused needless work; fix that rule through rules-kit:edit-rules with the
retro's approver and replay, or leave the item a record saying why no rule is at fault. Close the item as the retro
skill says.

Success: the cause is named with evidence (transcript lines or spend lines), and either a rule fix lands or the item
holds a «not a rule» record.

## Findings (2026-12-14)

`spend-kit session`: 2.6% = main 0.9% + 8 helpers 1.6%. Cache reads per run (from the transcript usage lines):
- coder `agent-a1a5fc6c` (opus): 318 turns, 63.0M cache read, context grew 13k -> ~300k with no reset; its brief
  bundled several independent plan points (A1, A2, ... of points 1, 2, 3, 7). Largest single consumer.
- main session: 266 turns, 54.5M (avg ~205k context; 23 own test runs).
- coders `a5a77591` 12.6M, `aec42312` 9.6M, `a73430be` 4.1M; reviewers 6.4M together.

Cause: the Manager's rule "A brief" set no limit on how many steps one coder carries, and "Continue a subagent that has
the context" pushed reuse. Each coder turn rereads its whole context, so one coder per step would cost about half.
The work itself (a 9-point build) was real, not needless.

Fix: `plugins/dev-kit/skills/manager/SKILL.md`, "A brief": one coder per step, independent steps to separate coders
(in turn when they share files); the "Continue a subagent" bullet limited to the same step.

Spend line: Spend: ~0.3% of the weekly limit, estimate; API: 0 USD

Approver: approve. Replay on packet 856362bf-agent-a1a5fc6c-L1: misses only because the packet carries no Manager rule lines (it is the coder's part, the brief came from the Manager); not a counter-sign.
