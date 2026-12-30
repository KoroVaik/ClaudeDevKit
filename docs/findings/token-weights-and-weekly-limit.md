# Token units and the weekly limit

Measured 2026-11-16..20 from the session transcripts under `~/.claude/projects` and from the owner's `/usage` meter.
The weights are in `plugins/spend-kit/scripts/spend.py` (`WEIGHTS`, `MODEL_WEIGHTS`, `WEEKLY_LIMIT_UNITS`).

## Raw tokens mislead

- Claim: cache reads are about 95% of raw tokens (2026-11-16..18), so a raw token sum says little; a unit sum
  with weights is needed. Subagents gave 78% of the output tokens in the same 3 days.
- Consequence: spend is counted in units (1 = one fresh Sonnet input token; output 5, cache read 0.1, cache write
  1.25 for 5 minutes and 2 for 1 hour), never in dollars (a subscription is not billed per token).
- One message id repeats on several lines with the same usage, and a resumed session file copies old lines with
  their old timestamps (12 of 18 cross-file repeats in 4 days). Consequence: the scan counts a message id once
  and skips lines dated before the previous scan started.

## The Opus weight is about 1.5, not 5

- Claim: one Opus token uses about 1.5 times a Sonnet token of the owner's subscription limit. Evidence
  (2026-11-20, readings of `/usage` on 2026-11-19 and 20): two 5-hour windows (22% with Opus 10.68M and Sonnet
  3.52M raw tokens, 61% with Opus 23.57M and Sonnet 18.61M) solve to 1.47; the meter's 1-point rounding gives
  1.2-1.8. Weight 5 puts the two windows 16% apart, weight 3 10% apart, weight 1.5 agrees. A cross-check from the
  API-equivalent split of one session (Opus 94% of 11.54 USD) gives about 2-2.3, also far below 5.
- Consequence: `MODEL_WEIGHTS` has Opus 1.5; the weekly limit is about 652M units (fit of 2026-12-18 over 5 weekly
  windows, which alone give about 530-750M, so uncertain by about 20%). `spend-kit` refits it from the status line log of the
  weekly per cent (`spend-kit-statusline`); the 690M in its code (hand fit, 2026-11-20) is only the seed for a PC with
  no log.
- Weak spots: the first window is short (1.6 hours, 14M units); the weights per kind (cache read 0.1, writes
  1.25 and 2) are assumed, not checked, and a different meter weighting would shift the fit; Haiku 1/3 and other
  models (Fable) are untested for lack of use. Anthropic does not publish how much faster Opus uses the limit;
  blogs say about 3x.

## The limit holds more units during a usage offer

- Claim: from 2026-12-21 19:00 to 2027-01-04 00:00 UTC Claude counts usage at half toward the 5-hour and weekly limits
  ([help center article](https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion)). The log shows it:
  about 7.3M units per 1% before (2026-12-02..20, 5.8-7.9 by day) and about 11.1M during it (2026-12-21..30, 9.6-12.4),
  so 1.5-1.6 times more, not 2; why it is not 2 is not checked.
- Consequence: the weekly limit has two sizes, about 730M and 1113M units (fits of 2026-12-30). One fit over both gave
  829M, which told shares during the offer 1.3-1.6 times too high (the fit kept moving) and before it too low. `spend-kit` keeps a fit per size
  and counts each message with the size of its time (`OFFERS` in `plugins/spend-kit/scripts/spend.py`).
- Check on whole weeks (our summed shares against the per cent Claude showed): 95.6 / 94, 101.1 / 98, 97.4 / 99, and 97.9 / 99
  for the week of 2026-12-23 up to its last reading. In that week work of 18% more went on after the meter stood at 99%
  (2026-12-25 to 30); what paid for it is not checked.
- Told wrong before the fix of 2026-12-30 and not rewritten: `limit_units` of the week 2026-12-23..30 in `weekly.jsonl` of the spend-kit data folder
  (829M, right is about 1113M; its `pct` and units are right), `share_pct` and `limit_units` of the session files of 2026-12-21..30 there, and the shares in the
  retro's findings of those days. A comparison by units is not affected.

## Habits that cost most

- Claim (2026-11-16..18): long sessions and the Opus coder runs of that time, at their default reasoning, carried the spend (3 days, 53 sessions; first real scan of one day,
  89 transcripts, 417M units). Evidence: Opus about 86-92% of units, subagents 17-25%; 4 of 53 sessions with 150+
  main turns hold 42% of the units, and the cost per turn triples from under 50 turns to over 200; 4-5 Opus coder
  runs hold 11% of all units, one run about 22x a Sonnet coder run (3-13x in the one-day scan). It does not hold for
  a coder on Opus with low reasoning, which is cheaper than Sonnet high: [model choice](model-choice-experiments.md),
  "Coder: Opus low".
- Not supported by the data: "the main model reads big files itself" (0.5% of units).
- Consequence: the scan raises `long session` (100+ main turns) and `opus coder` as findings, and a "% of
  usual" is shown only for a kind of work with 10+ runs, against the median, within one model.
