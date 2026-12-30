# The share of the weekly limit is told right while Claude counts usage at half

BACKLOG.md item: «Defect: a task's or session's share of the weekly limit is told about 1.5-2 times too high» (remove it there when done).
Goal it serves: `docs/product.md`, «Поточна ціль»: each kind of work gets a right cost figure.

## What is known

- From 2026-12-21 to 2027-01-04 01:00 local time Claude counts usage at half toward the 5-hour and weekly limits (help center article 19096155).
  The per cent Claude itself shows already holds it. DevKit's own shares («N% of the weekly limit» of a session or a task) do not:
  `weekly_limit()` of `plugins/spend-kit/scripts/spend.py` keeps one size of the limit.
- Rough check in the store: about 6.8M units per 1% before, 10-12M after. On 2026-12-30 `spend-kit session` still printed «limit 829M units (fit 2026-12-26)».
- The weekly limit was reset on 2026-12-30 16:00.

## Success criterion

- A session's or task's share for any day is counted with the size of the limit that held on that day: before 2026-12-21, during the offer and after 2027-01-04.
  Checked on past records: the summed shares of a whole week agree with the per cent Claude showed for that week within the error the fit states.
- The change of size is found from the records, or stands as one dated entry; no hand step is needed on 2027-01-04.
- Every place that tells a share uses it (`spend-kit session`, `spend-kit stats`, limit notices, whatever else calls `weekly_limit()`).
- What was told wrong before is not rewritten in old docs; a kept total that later work compares with is named here.

## State

Done 2026-12-30 (main merged, full test run: only test_no_addon.py fails, as on main): cause, fix, tests, docs; the two sizes and the check on whole weeks are in `docs/findings/token-weights-and-weekly-limit.md`,
"The limit holds more units during a usage offer".

- Changed: `spend.py` (`OFFERS`, `Limits`, `Share`, a fit per size, `spend-kit limit`), every share in it; three shares of the retro in rules-kit
  (they divided by a fixed 690M); the records reader and `records.md` of dev-kit (the brief gives the size of the day).
- Not touched: the limit notices (`limit_notices.py`) and the saving modes read Claude's own per cent.
- After the merge: the kept fit is still the mixed 829M until the first daily scan refits it by itself; `spend-kit calibrate` does it at once.
- Kept totals told wrong before, not rewritten: `limit_units` 828771064 of the week 2026-12-23..30 in `~/.claude/spend-kit/weekly.jsonl` (about
  1113M is right; its `pct` and units are right); `share_pct` and `limit_units` of the files `sessions/*.json` written 2026-12-21..30;
  shares in the retro's findings of those days. A later comparison by units is not affected.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
