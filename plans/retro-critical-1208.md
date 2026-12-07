# Retro critical items, 2026-12-08

Status: started 2026-12-08 by L: ClaudeDevKit.

## Source

`rules-kit due --project C:/Users/korov/MyRepositories/ClaudeDevKit --run-signals` printed:
`critical | 4 new; first: token spend: M: Відгуки в застосунку (a171f30a)`.

## Task

Handle the 4 new critical retro items of this project as `rules-kit:retro` says for critical items
(step 4 and "Spend cap": fix, approver, replay). Read them with `rules-kit items` / `rules-kit list`.
An item that cannot be fixed safely gets a record (`rules-kit` add/done as the retro does). An item caused
by the lost-Manager defect (registry keeps the old session id after a move) is handled by the parallel
session «M: Загублений Manager після переїзду»: only record the link, do not fix that code here.

## Success criterion

Each of the 4 items is fixed (approver approve, replay covers) or recorded as not fixable with the reason;
the task file lists each item with its outcome.

## Outcome

- The "4 new" critical lines are one finding (token spend of M: Відгуки в застосунку, a171f30a, 2.3% of the
  weekly limit), copied into several sets. A rule-reviewer (sonnet) read the 3 transcripts and 15 helpers:
  one-off big task, no ignored rule; the lost-Manager defect did not cause it (sessions ran one after another).
  Item `spend-kit/manager-big-context-loop` marked no-fix; critical marks stamped. No rule edit.
- Open doubt, below threshold: lowering the 0.33 context fill limit (project-lead/SKILL.md:1110) may save
  15-20%; unchecked, owner's earlier choice.
- Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
