# Lead compact threshold before a long pause: two-variant experiment

Status: started 2026-12-13 by the Lead from a `task:` line of «Retro: ClaudeDevKit» (2026-12-13).

Retro's words: «task: two-variant experiment on the Lead compact threshold before a long pause (L: ClaudeDevKit spent 1.8% and 0.73% of the weekly limit in two days, cause not checked).»

Context: the Lead moves to a fresh context at the fill limit (0.33) and on the watcher's idle move ask (`MOVE idle`, 50 min idle, conversation grew); see dev-kit:project-lead «Restart the Lead» and «Move ask», docs/features/lead-keeps-running.md, docs/features/catch-wasted-work.md.

Steps: first check, from the store of records (plugins/dev-kit/records.md), where the Lead's spend in those two days went (wakes after pauses, cache misses, fill) and say whether the threshold is the cause. Only if it is, set up a two-variant experiment the way the paid-api slot's experiment tool runs others (spend-kit), with its success measure. If the cause is elsewhere, record it and propose the fix in the report instead.

Success criterion: a checked cause of the spend, and either a running experiment with a stated measure and end date, or a recorded other cause with its fix proposal.

## Result (2026-12-13)

Verdict: the fill threshold is not the cause. No experiment set up. Status: done, other cause recorded.

Checked from the store of records (`dev-kit-records sql`, views `spend_daily`, `message_cost`, `cold_cache`, `wakes`,
`moves`, `live_events`), Lead's own messages, 2026-12-10 to 2026-12-12 (limit base 607M units, the last weekly fit;
the retro's 1.8% / 0.73% were not matched to exact days, the same pattern holds):

| Day | Lead units | Share of week | Messages | Avg context | Cache read | 1h cache write | Output |
|---|---|---|---|---|---|---|---|
| 12-10 | 17.6M | 2.9% | 368 | 242k | 13.3M | 2.6M | 1.0M |
| 12-11 | 20.6M | 3.4% | 460 | 212k | 14.4M | 3.7M | 1.3M |
| 12-12 | 5.6M | 0.9% | 87 | 205k | 2.5M | 2.8M | 0.2M |

- The spend of a day follows the number of Lead messages (87 vs 460), not the context size (205k vs 212k average).
  Busy days had 22-29 mail wakes and 20+ owner turns; the quiet day had 4 mail wakes.
- Cache reads are 70-75% of a busy day. A fresh Lead starts at about 115k tokens (MOVE-BASE 124k-195k): system and
  tools 35k, global rules + skill listing + SessionStart hook about 95k chars, the `project-lead` skill 134k chars
  (about 35k tokens), the handoff. That fixed base is read at every message: on 12-11, 460 x 114k x 0.15 = 7.9M units,
  about 40% of the day.
- Context above the base is about 30% of cache reads. A cost model (base 115k, growth about 1.3k tokens a message, a
  move about 0.5M units) puts the best threshold near 210k (0.21 of 1M) and its saving at about 10-15% of the Lead's
  spend: a model, not measured. Too small and too noisy against a day-to-day spread of 4x to settle in a two-variant
  experiment within a week.
- The fill limit works as built: the FILL ask came within 4-8 minutes of passing 330k (12-10 23:50, 12-11 18:37).
- Long pauses already cost little: the 50-minute idle move keeps the cold rewrite after a pause at 115-170k context
  (about 0.4M units each, 2-3 a day).

Other cause and fix proposal (for L: ClaudeDevKit to decide, an `IDEAS.md`-level change, not built here):
1. Shrink the Lead's fixed start: the `project-lead` skill is loaded whole (134k chars) though most sections are used
   rarely (release, push requests, heal, Discuss, Interaction). Moving rare sections to on-demand docs that the skill
   points to would cut about 20-25k tokens off every Lead message: about 1.5-2M units on a busy day (0.25-0.3% of the
   week), more than the threshold change, and with no extra moves.
2. Fewer Lead turns per day: batch mail wakes (most of a busy day's turns are mail and task notices).

Hypotheses seen on the way, not checked:
- Idle clock vs cache clock: on 12-11 the Lead's last message was 16:28, its cache expired about 17:28, but the watcher
  counted only 31 idle minutes at 17:19 (`decision idle_short`); no move ask, and the 17:38 wake rewrote 190k (about
  0.57M units). Something between 16:28 and 16:48 reset the idle clock without using the cache.
- Double cold write: on 12-12 at 07:08 and 20:18 two messages in the same minute each wrote about 125k
  (`cold_cache` reason `previous_message_not_found`, 6 that day, 2.4M units).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
