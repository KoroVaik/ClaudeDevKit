# What upkeep costs

Measured 2026-12-30 from the store of records, for the limit weeks 2026-12-16..23 and 2026-12-23..30 (shares by the size of the limit at each message's
time, [token weights](token-weights-and-weekly-limit.md)).

- Claim: upkeep takes about 17-21% of a weekly limit: upkeep turns of the leads 8-9%, retros 5-7%, docs checks with their follow-up tasks 2-3%, tasks the
  retros hand over about 2-3%. A bit under half of the leads' spend is upkeep, the rest is his messages, finished work, questions and answers.
- Claim: the cost of a retro hardly follows its volume: about 2.5M units a run plus 0.5M per 100 messages (57 runs since 2026-12-08, r2 0.21).
  Consequence: fewer runs save nearly their whole cost; a smaller volume per run saves little.
- Claim: most turns of a lead on a late progress report (122 of 135) and on Job's hourly invite check (98 of 100) end with no message and no push. Consequence:
  a script can make these checks and wake the lead only when there is something to do.
- Claim: a lower compact limit for the leads gives no sure gain: a simulation over the same calls at 200k and 230k tokens gives from -0.1% to +1.8% a week.
- Weak spots: the weeks held 3-4 days of full work each, so a week without a pause costs more; tasks from a retro were found by words in the first prompt.
