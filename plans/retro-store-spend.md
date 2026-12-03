# Retro critical item: token spend of «M: Єдина база записів»

Status: started 2026-12-03 by L: ClaudeDevKit on `retro due: critical`.

The item (from `rules-kit items --project C:/Users/korov/MyRepositories/ClaudeDevKit`, section «Priority: token
problems»): `C--Users-korov-MyRepositories-ClaudeDevKit--claude-worktrees-record-store | M: Єдина база записів
(bace28ac) | token spend | 2026-12-02: spent 3.7% of the weekly limit (20.3M units); critical`.
The due line said «5 new»; the other new critical-looking lines in `rules-kit items` (experiment alarms) are the
retro's own work, not this task.

## What to do

Handle this one item as the retro would (`plugins/rules-kit/skills/retro/SKILL.md`: spend findings are ordinary
items with the numbers as evidence; the spend cap; approver and replay before a rule fix lands):
find where the units went in that session (its transcript and subagents; the store of records, `plugins/dev-kit/records.md`),
name the cause, and either fix the rule behind it (through `rules-kit:edit-rules`, approver, replay) or, for a
spend sign, set up the two-variant experiment the retro rules name. Mark the item with `rules-kit mark` at the end.

## Success criterion

- The cause is named with places (transcript lines, rule file:line).
- One fix landed on this branch with its approval, or the item is marked `no-fix` / `handed` with the reason.
- `rules-kit items` no longer lists the item as new.

## Result (2026-12-03)

- Cause: four `dev-kit:coder` runs on the experiment's sonnet-high variant took 11.0M of the session's 20.3M units
  (2.0-3.7M each, 77-110 calls, context growing to 260-360k); the four opus-low coder runs on sibling steps took 4.9M
  (0.9-1.5M each). Main session 0.6%, subagents 3.1%. Transcript: `bace28ac-...jsonl` launches at L190, L231, L368, L371,
  L668, L671, L1181; rule at fault `plugins/dev-kit/agents/coder.md:5-6` and the coder row of `manager/SKILL.md:181`.
- Fix: the coder experiment had its result (18 runs each: opus-low 712k units and 1.3 signs per run against 1.0M and
  1.7), so `spend-kit experiment decide --type dev-kit:coder --variant opus-low` (live at once through the hook) and
  the agent file plus every "`dev-kit:coder` (sonnet)" mention went to Opus (commit 982d413, item
  `dev-kit/coder-sonnet-spend`, approver: approve, replay: 1 problem part covers, 5 good parts ok).
- dev-kit 0.1.165 and web-kit 0.4.9, routine. The token line was moved from `new/` to `seen/` of the ClaudeDevKit and
  spend-kit sets by hand (only that line; `rules-kit done` would have moved every other finding too) and its point in
  the store marked fixed.

Spend: ~0.4% of the weekly limit, estimate; API: 0 USD
