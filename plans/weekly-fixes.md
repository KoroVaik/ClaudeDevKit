# Weekly report defects

Status: started 2026-11-29 by L: ClaudeDevKit, from «Retro: тиждень» (a sonnet reviewer's findings, relayed on the
owner's request). The reviewer may have read code from before the merge of `plans/weekly-report.md`: check each item
against current main first; one that no longer holds is noted as such, not fixed.

## Findings (reviewer's words, line numbers may have moved)

1. Spend causes do not add up to the total: 63% of 74%, no «інше / звичайна робота» row. spend.py:1895, 1905. Sure.
2. «X% тижневого ліміту» next to a retro item sums the cost of all its sightings over all weeks, not this week.
   retro.py:1480, 1986. Sure.
3. «0%» prints both for zero cost and for unmeasured cost (a row with no cost counts as 0, cost_text); unmeasured items
   land last and break «most expensive first». retro.py:1491, 1497. Sure.
4. «підтверджено» never shows: done.jsonl has 0 «worked» rows for 3 «fixed». Confirmation comes only from the service
   retro's check; the report does not show whether that check runs. retro.py:1969. Find out whether it is broken or not
   due yet; fix if broken, else make the report say it is pending.
5. «Виправлено за тиждень» takes 7 days from the run day, not the heading's window; a skipped week or a late run loses
   fixes. retro.py:1953. Sure.
6. Grammar: «бачили N раз» wrong for 2-4 («рази») and 21-24 etc. retro.py:1986. Sure.
7. Experiments showed 0 runs on 27.11 because only finished days count; the report does not say «рахується з
   наступного дня», so 0 reads as broken. Not sure.

## Done (2026-11-29, rules-kit 0.1.5)

Checked against main after the template merge (`rules-kit weekly` on real data, `done.jsonl`, the code):

1. Holds (causes 42+10+7+<1+<1 of 100% of the week's units). Fixed: the causes table ends with
   «Решта (звичайна робота)» = 100% less the causes (with the previous week's when all its causes are known); left out
   when the causes reach 100%, since spend-kit's causes may overlap (`collect` doc). Real data: 40%.
2. Holds (`read_item` summed every sighting). Fixed: a spend row's share is the cost of its sightings dated in the
   report's window (`weekly_window`, `weekly_items(..., window)`).
3. Mostly gone after the template: the report already printed `-`, not `0%`, for an unmeasured item. Now: `0%` = costed
   only in other weeks, `-` = never costed, unmeasured rows sort last. `cost_text` stays for the agent-facing `items`.
4. Not broken: `done.jsonl` has 2 `worked` rows (2026-11-29) from the retro's post-change check. The template has no
   «підтверджено»: a confirmed fix drops off and an open one reads «виправлено, не перевірено», which already says it
   is pending. No change.
5. Holds. Fixed: a fix counts from the window's first day to today, so a late or skipped report loses none.
6. Gone: the template prints the count in a «Разів» column; no «бачили N раз» text left.
7. Not a defect: `experiment_runs` counts finished helper runs, not finished days; the report shows runs today. No
   change.

Tests: `test_the_causes_end_with_the_rest...`, `test_a_spend_share_counts_only_the_weeks_sightings...`,
`test_a_fix_counts_from_the_first_day_of_the_window...`; the template test now builds its week from today.

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD

## Success criterion

Each confirmed item fixed with a test; the report on real data adds up and reads right; tests and lint pass; versions
bumped with release marks.
