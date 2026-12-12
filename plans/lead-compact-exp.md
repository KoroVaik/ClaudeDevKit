# Lead compact threshold before a long pause: two-variant experiment

Status: started 2026-12-13 by the Lead from a `task:` line of «Retro: ClaudeDevKit» (2026-12-13).

Retro's words: «task: two-variant experiment on the Lead compact threshold before a long pause (L: ClaudeDevKit spent 1.8% and 0.73% of the weekly limit in two days, cause not checked).»

Context: the Lead moves to a fresh context at the fill limit (0.33) and on the watcher's idle move ask (`MOVE idle`, 50 min idle, conversation grew); see dev-kit:project-lead «Restart the Lead» and «Move ask», docs/features/lead-keeps-running.md, docs/features/catch-wasted-work.md.

Steps: first check, from the store of records (plugins/dev-kit/records.md), where the Lead's spend in those two days went (wakes after pauses, cache misses, fill) and say whether the threshold is the cause. Only if it is, set up a two-variant experiment the way the paid-api slot's experiment tool runs others (spend-kit), with its success measure. If the cause is elsewhere, record it and propose the fix in the report instead.

Success criterion: a checked cause of the spend, and either a running experiment with a stated measure and end date, or a recorded other cause with its fix proposal.
