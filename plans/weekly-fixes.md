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

## Success criterion

Each confirmed item fixed with a test; the report on real data adds up and reads right; tests and lint pass; versions
bumped with release marks.
