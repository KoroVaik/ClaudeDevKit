# What each part of the retro costs and gives

Measured 2026-12-30: cost from the store of records over the 37 runs since 2026-12-16 15:00 UTC (123.2M units); yield from the item files over the
349 causes first seen or fixed 2026-12-08 to 2026-12-30, 135 of them landed (a fix commit, not reverted). Totals are counted; the split of the reviewer, of
the main session and of the finds by source is estimated.

| Part | Units, M | A typical run, M | Landed finds |
|---|---|---|---|
| Script signs, docs cleanup finds | no model | 0 | 72 |
| Owner's messages (Haiku) | 2.8 | 0.05 | 13, and 6 of the 14 fixes he would notice |
| Session letters, talks with helpers, random actions | 6.4 | 0.08 (0.42 since 2026-12-24) | 10 |
| Worst conversation of each kind | 2.6 | 0.06 | 2 |
| Whole-session analysis | 4.6 | 0.03 | 1 |
| Part reader | 4.3 | 0.10 | 7 |
| Reviewer: causes of new finds / earlier edits / second looks | 30.8 / 11.4 / 3.0 | 0.70 / 0.23 / 0 | - |
| Fixes: approver, replay | 9.9 | 0.13 | - |
| Main session | 44.1 | 1.09 | - |

- Claim: about 80% of the cost is the main session, the reviewer and the fixes, and most of it is a base that hardly follows the volume. Consequence: fewer
  runs save, smaller inputs do not.
- Claim: choosing only suspicious sessions saves little: the best cheap filter tried (10 or more owner messages, or 3.45M units) keeps 86-91% of the useful finds,
  but its sessions still hold 75% of the spend. 14% of the finds came from sessions with no sign at all; half of those a script caught.
- Claim: what saves is a minimum gap between the expensive runs, not a clever starting condition. A replay of 2026-12-08..30 over four projects: with
  conditions alone 44 runs of 61 stay (-32% units), with a 3-day gap 20-21 (-54%), whichever condition is used. Only a quiet project gains from the condition.
- Claim: with that gap 57 of 96 fixes land later, by 2 days at the median and 6 at worst; of the 13 he would notice 7, by 1-5 days. Weekly only: 83 of 96, median 5 days.
- Weak spots: the replay knows the final cause of each find, so it assumes that repeats are recognised without a model; days with no real run count as blocked;
  the units per week are estimates; MyPC and MyLife are left out (one run each).
