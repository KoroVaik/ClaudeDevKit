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

## The new start conditions replayed

Measured 2026-12-30 on the finding files, items and the store of 2026-12-16 to 30, with the conditions of `retro_due.py` (3 days between runs; a cause
seen again; 7 days for any find; the weekly reading), a day as the smallest step.

| Project | Runs that were | Runs now | Started for |
|---|---|---|---|
| ClaudeDevKit | 10 | 5 | a cause seen again each time, once with the weekly reading |
| Zhratva | 10 | 5 | a cause seen again 3 times, the weekly reading twice |
| Job | 9 | 4 | a cause seen again each time, once with the weekly reading |
| Prishch | 6 | 3 | a cause seen again twice, once with the weekly reading |
| MyLife, MyPC | 1 each | 1 each | the first run of each is where its replay starts |

- Claim: 37 runs become 19. Of the 33 fixes landed in these days 27 would land later, by 2 days at the median and at most; 6 on the same day; none is lost.
- Claim: the daily read costs 48 thousand units on a real day of Zhratva (32 owner messages, 7 packets, 23 findings; 6 calls) and 129 thousand on the
  busiest kind of day of ClaudeDevKit (61 messages, 11 packets, 138 findings; 13 calls). The same Zhratva day cost 95 thousand
  with prompt caching on and the default reasoning: a single call writes a cache nobody reads.
- Estimate: about 30M units a week in place of 60M (in two weeks 19 runs of 2.7M with no weekly parts, 5 weekly readings of 1M, daily reads 0.3M a day).
- Weak spots: a cause is taken as known from its item's `seen:` lines, which a model wrote later; the first run of each project is the real one; a fix is taken to
  need the same work in the later run. Look again two weeks after it lands.
