# Discuss: how often the retro runs

Owner, 2026-12-30: «Запусти дискашн по першому питанню.» The first question was: «Рідше ретро: 4 грудня ти просив часті ретро, але вони з'їдають ~6%
тижневого ліміту; рідше - повторні помилки агентів виправляться пізніше. Запускати ретро не частіше ніж раз на 3 дні, термінове одразу, і повернути ~3,5% ліміту?»
He has not said yes or no to it.

## Links

- The count and the proposal, step 1: [cheaper-upkeep.md](cheaper-upkeep.md), «Proposal»; the finding: [What upkeep costs](../docs/findings/upkeep-cost.md).
- The feature and his words of 2026-12-04 («Раз на тиждень це дуже рідко»): [Fix agent problems in the retro](../docs/features/fix-agent-problems-in-the-retro.md).
- What the retro is meant to become: [The retro finds patterns](../docs/features/retro-finds-patterns.md), [discuss-retro-architecture.md](discuss-retro-architecture.md).
- What makes a retro due today: `plugins/rules-kit/scripts/retro.py` (`DUE_MESSAGES`, `DUE_DAYS`, the docstring's "Due").

## Success criterion

- The owner decided how often the retro runs and what goes at once; it is built, tested and in the docs, or he chose to leave it as it is.
- The other four steps of the proposal are not in this talk: the Lead asks them.

## State

Talk open since 2026-12-30; the first question (at most one retro in 3 days per project) is put to him with the example below.

## Facts found for the talk

- The example shown: Job, lessons for the Google interview (item `Job/explanation-without-scheme`). Explanations came as plain words; seen 12-14 and 12-16, fixed 12-16; on the
  night of 12-17 he wrote «Ні, поки я не розумію. Ти мене тільки заплутав»; the retro of 12-17 evening reverted the fix and had a wider one made the same evening; checked as
  worked 12-30. With 3 days between runs the second fix would have come about 12-19, not 12-17.
- What makes a retro due (`retro_items.py`, `retro_reasons`): 100 messages or 3 days with no wait; else, 20 hours after the last run, 5 finding lines, a Claude news line, a revert
  request or a second try. A step of 3 days must say what each of these does.
- Critical lines start no retro even now: the Lead gives them to a helper at once. So "urgent at once" stays with no work.
- A loss the proposal did not name: some reading is a fixed number per run (up to 20 returned talks with helpers and 10 random ones, 2 random actions of each automatic kind, 2 whole
  sessions of each of the four kinds, the worst conversation of each kind). With 9 runs of 32 left it falls about 3.5 times, unless the numbers per run grow, which costs some of the saving.
  All owner messages are still read.
- To settle if he says yes: his «поверни» and the promise that Claude news are read within a day (`docs/features/claude-updates-news.md`).

Spend: not counted yet; API: 0 USD.
