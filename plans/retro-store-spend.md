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
