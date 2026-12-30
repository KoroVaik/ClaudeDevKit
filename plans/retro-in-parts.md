# The retro in parts

The owner's request, 2026-12-30, in «Discuss: Як часто робити ретро»: «треба знайти якусь оцю золоту середину, щоб не запускати кожні 3 дні ретро
на всіх проєктах, бо це дійсно дуже дорого. А запускати тільки ретро там, де це дійсно потрібно. Або якщо це дешево, то запускати
постійно. Тобто якось треба поділити ретро на якісь частини логічні».

What is agreed and how it is built: [discuss-rare-retro.md](discuss-rare-retro.md), «Owner's approval», point 2 (its last block, «Settled after the
check», wins where they differ). Figures: [What each part of the retro costs and gives](../docs/findings/retro-parts-cost-and-yield.md).

## Success criterion

- On the records of 2026-12-16 to 30 a replay shows when each project's fixing and reading runs would have started and why, next to the runs
  that really started; a project with no finds starts no fixing run.
- The daily read runs on a real day of messages of one project by a script, with no «Retro:» session, and its cost in units is measured.
- No find of those weeks that led to a fix is lost: it is only taken later, and the replay shows by how much.
- Every rule edit is still checked, by the script or by the reviewer, or has the honest status `closed-unchecked`.

## State

- 2026-12-30: started by the Lead. Built on c/retro-parts: `retro_daily.py` (daily read, causes), `retro_due.py` (when a run starts, facts lines),
  `retro_checks.py` (script verdicts on session edits), `claude_ask.py`, the skill, `edit-rules` step 7, the watcher's `news` line, docs, versions.
- Criterion 1 and 3: replay in the [finding](../docs/findings/retro-parts-cost-and-yield.md), «The new start conditions replayed»: 37 runs -> 19, no fix lost,
  27 of 33 later by at most 2 days.
- Criterion 2: a real day of Zhratva by the script alone: 48 thousand units (ClaudeDevKit: 129 thousand).
- Criterion 4: tests `test_retro_daily.py`, class `EditCheckTestCase`.
- Left: the answers of the approver (rule text) and the reviewer (scripts), the full test run, then merge main, remove the two finished plans as any
  finished plan, hand in.
- Choice beyond the design: the cause of a finding stands on its line in `new/` (`| cause: <key>`), an item file is still made only by a fixing run.
- After it lands, two weeks later: units a week, the delay of fixes, finds of calm sessions (over 35M a week: look at the conditions again).

Spend: ~1% of the weekly limit, estimate; API: 0 USD.
