# Two trials from the search for useful practice

Task of «M: Перевірка застарілих правил». Source: [the trial run](discuss-useful-ideas.md), finds 1 and 2; both items stand at the top of [the backlog](../BACKLOG.md).
Goal it serves: the same quality of work for less of the weekly limit ([the product overview](../docs/product.md)).

## Trial 1: Claude Code's `/doctor prompt-audit` on our rules

It is said to only read and to find rules written for older models, dead paths and contradictions. Not checked by us: that it exists in the installed version, that it runs with no window, and that it changes nothing.

1. Check these three first on a throwaway copy of the rules, never on the real files. If it cannot run on one file, say so and stop this trial.
2. Run it on `plugins/agent-kit/rules.md` only. Judge every finding against the rule's reason (docs, git log): right, wrong, or right but not worth it.
3. Fix what is right through the edit-rules slot and its approver, one commit per edit. Nothing that loosens a guard or a hard ban.
4. Advise with figures whether the other rule files are worth it. At least 3 accepted findings: go on with the largest files; fewer: stop.

## Trial 2: medium reasoning for `rules-kit:rule-reviewer`

10 past briefs with a known result, each run again at medium. Compare the confirmed problems found and the cost. Change the agent's file only when no confirmed problem is missed. The gain is under 1% of the spend, so spend no
more on the trial than about a month of the gain; fewer briefs are fine if that is the limit.

## Success criterion

For each trial a table of what was found and what it cost, and either the change in main or a plain word that it is not worth it.

## State

Done, 2026-12-31. Branch `c/old-rules`.

- Trial 1: 9 findings, 2 accepted by the approver and fixed (agent-kit 0.2.87), 5 right but not worth it, 2 wrong for us. Under 3, so it stops: [the finding](../docs/findings/prompt-audit-of-the-rules.md).
- Trial 2: medium misses confirmed problems (45 against 59 for a second run at high) for 20% less; `rules-kit:rule-reviewer` keeps high: [the finding](../docs/findings/model-choice-experiments.md), "Rule reviewer: Sonnet high stays".
- After the merge (step 7 of `rules-kit:edit-rules`): record the rule edit for the retro's check, `rules-kit change --project . --file plugins/agent-kit/docs/process-mistakes.md --commit <hash of "the edit for a mistake you noticed yourself" on main>`.
- Spend: ~0.8% of the weekly limit, estimate; API: 0 USD.
