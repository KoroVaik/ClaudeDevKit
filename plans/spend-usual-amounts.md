# Critical token spend: «M: Звичайні кількості в рецептах» (Zhratva)

Status: started 2026-12-17 by the Lead (retro due: critical, rules-kit item in the spend-kit set).

Item: `C--Users-korov-MyRepositories-Zhratva--claude-worktrees-usual-amounts | M: Звичайні кількості в рецептах (6a0ae462) | token spend | 2026-12-16: spent 2.1% of the weekly limit (13.3M units); critical`.

Task: find where that session's spend went (main session and its helpers: models, context size, repeated reads, long runs; spend-kit and the store of records, dev-kit:records-reader), decide whether it was needless, and fix the rule or check at fault with the retro's safeguards (rules-kit:retro step 4: the approver and the replay; spend cap), or record why the spend was justified. A cause in Zhratva's own rule set is not fixed here: route it to that set. Close the item with `rules-kit fixed` or the matching command (docstring of plugins/rules-kit/scripts/retro.py).

Success criterion: the cause of the spend named with figures; a fix landed through the approver and replay, or a recorded reason why none is needed; the item no longer critical.

## Result (2026-12-17)

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD.

Cause, with figures (store of records and transcripts, session 6a0ae462, 13.29M units, 2.1% of the weekly limit):
- recipe-worker helpers (sonnet): 7.11M, 53%. Round 4 was one Workflow of 8 workers, ~21 recipes each; every
  `usual-amounts open --recipe` printout (8-20k chars) stayed in the worker's context, so workers ran 31-55 turns
  at ~92k average context. The round itself was needed (the tool's own `needWork` list), the batch size was not.
- main session (opus): 3.48M, 26%; context grew 80k -> 217k with no compact, ~40 closing turns at ~200k.
- dev-kit:coder 1.40M, arbiters 0.90M, investigator, reviewer: the rest. No big outputs, rereads or polling.
- Median Zhratva «M:» task: 1.44M; this one is above all but 5 of 71.

Verdict: partly needless; the cause is in Zhratva's own rule set (`.claude/agents/recipe-worker.md` and the worker
brief: no cap on recipes per worker, no trim of `open` output). Not fixed here: routed with `rules-kit add --set
Zhratva` (new/add-2026-12-17-001320-57e40b.md, not critical). The spend-kit line moved to `seen/` with a `routed:`
note, so it no longer counts as critical. No plugin rule at fault, so no approver/replay run.
