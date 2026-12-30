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

## Next step

A new Manager builds it after 2026-12-30 16:00: the weekly limit was at 96%, and the owner asked why the talk should stay open for the build.
The section check (`dev-kit:reviewer` over this file) was not run in the talk because of the limit: the Manager runs it first and sends the Lead only what it
cannot settle from «Owner's approval». Then: the retro skill, the `rules-kit` scripts with tests, both feature files. Rule text goes through
`rules-kit:edit-rules`; agree with «Discuss: Вигляд тексту в чаті» only if the build touches agent-kit rules.
