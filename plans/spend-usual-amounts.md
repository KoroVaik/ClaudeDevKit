# Critical token spend: «M: Звичайні кількості в рецептах» (Zhratva)

Status: started 2026-12-17 by the Lead (retro due: critical, rules-kit item in the spend-kit set).

Item: `C--Users-korov-MyRepositories-Zhratva--claude-worktrees-usual-amounts | M: Звичайні кількості в рецептах (6a0ae462) | token spend | 2026-12-16: spent 2.1% of the weekly limit (13.3M units); critical`.

Task: find where that session's spend went (main session and its helpers: models, context size, repeated reads, long runs; spend-kit and the store of records, dev-kit:records-reader), decide whether it was needless, and fix the rule or check at fault with the retro's safeguards (rules-kit:retro step 4: the approver and the replay; spend cap), or record why the spend was justified. A cause in Zhratva's own rule set is not fixed here: route it to that set. Close the item with `rules-kit fixed` or the matching command (docstring of plugins/rules-kit/scripts/retro.py).

Success criterion: the cause of the spend named with figures; a fix landed through the approver and replay, or a recorded reason why none is needed; the item no longer critical.
