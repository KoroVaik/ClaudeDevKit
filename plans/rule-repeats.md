# Rules without repeats

Talk: «Discuss: Повтори в правилах», 2026-12-30.

Owner, 2026-12-30: «колись ми створювали підхід, де в правилах упоминаються референси на інші правила і коротенький опис про що там. Тобто, щоб уникати
різних повторів, які пишуться в декількох правилах одночасно. А цей skill dog maintenance, він покривається?» («dog maintenance»: `dev-kit:maintain-project-docs`)
and, to the Lead's offer of a backlog item: «запусти дискас, хочется обговорить.»

## What the Lead found (read in the files, 2026-12-30)

- The approach stands in `plugins/rules-kit/skills/edit-rules/SKILL.md`, step 2 ("Duplicates", "Home", "Readers"): one home per rule, other files get one line «X is set
  in <file>, section Y». It works only when a rule is edited.
- `plugins/dev-kit/skills/maintain-project-docs/SKILL.md`, "Two homes", looks for repeats, but its weekly scope (`plugins/dev-kit/scripts/docs_weekly.py`) leaves out rule
  text: `CLAUDE.md`, `.claude/`, `docs/standards/`, the folders `skills`, `agents`, `rules`, and a plugin's `docs/`, `rules.md`, `slots.md`, `messages.md`.
  An audit he asks for by hand may look at them.
- A repeat of rule text the docs run does meet goes to the retro (`plugins/rules-kit/skills/retro/SKILL.md`, "Findings from the docs run").
- So nobody looks regularly for repeats in old rules. Not measured: how many there are.

## Owner's approval

Owner, 2026-12-30: «звісно, це робота ретро, але [...] якщо знаходиться от така дублікація, там, наприклад, або невідповідність, то це просто
фікситься, там не треба саппортити цю зміну і перевіряти, чи добре вона вплинула». Asked «Хай ретро саме шукає повтори й невідповідності та виправляє їх
без подальшого стеження? (з однією перевіркою до правки)», he said: «Ну давай спробуємо.»

1. The retro itself looks for repeats and mismatches in old rule text. The docs cleanup keeps the project's documents; a repeat in rules it meets goes to
   the retro, as now.
2. A found one is fixed in the same run: one home stays, the other places get a link with a short description of what is there.
3. One check before the fix lands: no detail of either text is lost, and every reader of the removed copy still reaches the home.
4. No later check of the fix's effect. This is an exception to "Every rule edit is checked" in the retro skill and to «Three layers» in
   `docs/features/fix-agent-problems-in-the-retro.md`; it holds also for the repeats the docs cleanup hands over. Other rule edits are checked as before.

Builder decides: how many files a run takes (he was told "a few old files"; the docs cleanup takes the 5 not checked for the longest), where the record of checked files is kept,
how the existing approver does the check of point 3. A mismatch where the text does not show which side is right is not guessed: it is a
`question:` line of the retro's closing report.

Dropped: the search in the docs cleanup (rule text is the retro's); tracking the effect of such a fix.

## Success criterion

- On a rule set with one planted repeat that differs in a detail, a retro run leaves one home that holds the detail and a link in the other place.
- That fix never comes up in a later run's check of effects; an ordinary rule edit still does.
- The next run takes other files.

## Built (2026-12-30)

- `rules-kit rule-files`: the 5 rule files of the sets a project reviews that no run searched for the longest; `--checked` stamps them
  (`rules_checked` in the project's retro state). ClaudeDevKit has 104, so about 21 runs cover all.
- Search: one `rules-kit:rule-reviewer` in step 1 of the retro. An item of kind `repeat` (`docs-finding --repeat`, the docs cleanup too) is listed
  last, needs no second sighting, is outside the weekly cap and has no replay: the approver is the one check. Its fix is `settled`, which no later check reads.
- Kept as it was: a file outside a set's «May change itself» becomes a `task:`; the limits on the retro's own files.
- Trial on a scratch project with a planted repeat, step by step with the real helpers, not one whole retro session: the reviewer found it with every
  detail; the approver passed the merge and refused one that lost a detail; the landed fix was not in `check`, two ordinary edits were; `rule-files` gave
  the unchecked files first.
- Not tested: a whole «Retro:» session on Sonnet; a planted clash.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD

## Next step

The Lead merges `c/rule-repeats-build` (rules-kit release, routine), then this file goes.
