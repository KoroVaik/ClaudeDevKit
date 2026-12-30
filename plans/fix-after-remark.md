# A fix after the owner's remark removes the defect everywhere

Task of «M: Виправлення після зауваження», from [BACKLOG.md](../BACKLOG.md) (the item that starts «Write into dev-kit's rules for fixing a look»).

The owner, 2026-12-30, «Discuss: Моніторинг Claude» in MyLife, about a page with a dark upper and a light lower half whose fix only swapped the halves:
«Та блін, ти що знущаєшся? Поміняв шило на мило.» His yes to the rule: «Правило так.»

## What to write

A fix after his remark removes the defect he named, it does not move it elsewhere; before the new version is shown, it is checked for that defect in every part of
the result, not only where he saw it. It covers a look and any other result.

## How

- First read what `design-kit` (`plugins/design-kit/skills/design-page/SKILL.md`) already says about his remarks: do not write the rule a second time where it already holds.
- The home is picked through `rules-kit:edit-rules`. Candidates: `plugins/dev-kit/skills/project-lead/design.md`,
  `plugins/web-kit/skills/design-screen/stage2-sandbox.md`, or one shared place both load.
- Not in this task: whether design-kit replaces web-kit's mockups (the owner is asked later), and the backlog item on drawing a mockup from the page's purpose.

## Success criterion

One home, no clash, approved by the approver of the edit-rules slot; each skill where a session answers his remark on a look or a result reaches the rule. The backlog item is removed.

## Result

- The rule is one bullet in `plugins/agent-kit/rules.md`, "Verify before you claim". Every session loads it, so each skill where a session answers his remark reaches it with no copy.
- `design-kit` already held it for drawn pages, with its own judge; nothing changed there.
- The six parts of the start rules were full, so the new bullet pushed «Message forms» out. A part now holds 9,400 characters, not 9,000; a hook text of 9,592 was seen
  to reach a live session whole.
- The approver rejected the first version for that overflow.

After the merge, with the hash of the commit «Rule: a fix after the user's remark ...» on main:

```bash
rules-kit change --project C:/Users/korov/MyRepositories/ClaudeDevKit --file plugins/agent-kit/rules.md --commit <hash> --visible --asked \
  --title "Дефект переїхав замість зникнути" --where "усі сесії" \
  --why "ти сказав, що темний верх і світлий низ сторінки збивають, а сесія лише поміняла їх місцями" \
  --change "після твого зауваження названий дефект прибирають з усього результату і перевіряють це до показу" \
  --case "2026-12-30, «Discuss: Моніторинг Claude»: «Та блін, ти що знущаєшся? Поміняв шило на мило.»"
```

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
