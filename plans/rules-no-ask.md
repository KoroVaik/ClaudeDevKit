# Rule edits are approved by a helper, not by the owner

Everything agreed, with the owner's words and how it is built: [discuss-rare-retro.md](discuss-rare-retro.md), «Owner's approval», point 1. That file belongs to the open talk: only read it.

## Bounds from the Lead, 2026-12-30

- Files in the hands of «M: Менше службової роботи» (branches `c/less-upkeep`, `c/less-upkeep-small`) wait for its merge: `project-lead/SKILL.md` («Wake-up», «Acceptance and merge»),
  `project-lead/background.md`, `manager/SKILL.md`, `maintain-project-docs/SKILL.md`, `docs_weekly.py`, `sessions.py`, `docs/features/fix-agent-problems-in-the-retro.md`. The Lead tells when it is in main.
- What stays asked of the owner (money, a loosened guard or hard ban, his hand work, a hard-to-undo step) is no weaker than before; the approver cannot approve an edit of its own file.
- Until this is in main, a rule edit needs the yes of today's rules.

## Success criterion

- On «знову забагато тексту» a session changes the rule and writes one line «**Правило змінено:** ...», with no question; «поверни» takes that edit back and nothing else.
- Tests cover both, a reject, a mixed edit and a conflict on «поверни»; the approver was tried on five past edits the owner approved.

## State

2026-12-30, branch `c/rules-no-ask`. Built and committed: the owner's undo (`plugins/rules-kit/scripts/owner_undo.py`), agent-kit's "Rule edits" and its forms, the hooks
`mistake-form.py` and `lead-reply-form.py`, the approver and `edit-rules`, the free dev-kit files, docs, versions with release marks. Both reviews (text, code) are fixed.
- The approver on five past approved edits (86de7d4b, c9d49fb8, 2a80b329, a5d3c9f4, 41dd0ec8), sonnet: 3 approved and 2 rejected for a wider case not covered; after the text
  let such a gap pass with a `gap:` line, those 2 were approved too. A mixed control edit (plain words + a lower money limit) was rejected both times with "ask the owner".
Both parts are built: the second one (the Manager, the docs audit, the Lead's wake-up and closing, the docs) passed the approver after one mend.
Full test run on the merged state: 123 of 124 files passed; the failed one (`retro.py` over its line limit) is fixed by moving `migrate_items` to `retro_items.py`, and the retro tests were
run again. Not seen live yet: a real session that changes a rule and shows its line, and a real «поверни».
Spend: ~0.5% of the weekly limit, estimate; API: 0 USD.

After the merge, once, from the main checkout in the Bash tool:

    rules-kit change --commit 61e3e697 --asked --visible --file plugins/agent-kit/rules.md --file plugins/rules-kit/skills/edit-rules/SKILL.md --file plugins/rules-kit/agents/approver.md --title "Питання про правила" --where "усі сесії" --why "сесії щоразу питали твого «так» на зміну правил, і ти погоджувався не читаючи" --change "правки правил схвалює окремий помічник, а ти бачиш один рядок і можеш написати «поверни»"
