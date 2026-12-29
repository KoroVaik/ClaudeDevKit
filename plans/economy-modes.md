# Two saving modes for the weekly limit

Talk: «Discuss: Накопичені дефекти», 2026-12-29. Build after the weekly reset (2026-12-30 16:00). It replaces the item «a full token-saving mode» of BACKLOG.md.

Owner, 2026-12-26: «щоб все працювало нормально, але не було автоматичних дорогих запусків, а були тільки ті, що як критичні або дуже дешеві».

Owner, 2026-12-29 (dictated, his main points word for word):
- «доведеться дуже детально перевірити, чи нічого автоматично не їсть токени в цьому режимі. Це саме важливе з усього»
- «можна тушити, щоб вони не займали пам'ять [...] особливо сесії системні, типу розробки, там, investigation [...] А те, з чим я спілкуюсь, можна лишати
  активним.»
- «режиму суперекономії, тобто, помимо того, що вимикається вся автоматизація, створюється ще обмеження на створення сесій [...] любе створення сесій
  потребуватиме апрува. Буде вказуватися, скільки там, яка модель, reasoning, і чому треба створити сесію, а не виконати в поточній.»
- «якщо лишилось там 10% [...] до резета там 4 дні, то включається режим економії. Якщо лишилось 4 дні, а лишилось тільки 3%, то включається режим
  суперекономії»; «не треба там якісь суперформули видумати [...] 5 днів і 10%, 4 дні і 5%, то це економія, а якщо менше 4%, то суперекономія [...] 3 дні і 8%, то
  економія, а 3% суперекономія»
- «тушаться навіть сесії, тобто створюється список сесій, які варто лишити, і я можу ще вказати там, які сесії лишити або прибрати [...] щоб не було навіть
  теоретичної можливості, що до сесії щось постукається, і вона проснеться і з'їсть токени на читання в кеш»
- «головна суть, що я можу мати якусь одну хоча б сесію і працювати з нею»
- «сесії повинні будуть знати, що у режимі суперекономії, що вони не мають права лізти до інших сесій [...] Тільки за конкретним апрувом. Але це не повинно нам
  роздуть правила там до безкінечності.»

## What it costs now (store of records, week 2026-12-17 to 24, an estimate; the shares sum to over 100%)

Lead turns not started by him 17.8% of the weekly limit (2,804 turns), retros 7.7% (17), docs 1.1% (6), the vacancies schedule 1.2% (3), compacts and
restarts 0.5%. Unlabelled turns in Manager sessions are not split.

## Owner's approval

- In the saving mode a Lead is woken only when work stands without it: finished work to merge, a question, a stuck session («Ну да»).
- The points of his words above.
- The thresholds: percent of the weekly limit left, divided by the days to its reset. At most 4.5 a day: saving; at most 1.5 a day: super saving («Так» to 3 and
  1, then «помножимо на 1,5 іще оці відсотки всі», as he had judged by the weeks of doubled limits).
- The saving mode switches on by itself, with a push; the super saving mode asks him first, and that request comes as a push too («Так, і [...] запит на
  суперекономію має надіслати push також»).
- Super saving mode: a session starts its helpers with no question, whatever the model; it asks only before more than two at once («питати є сенс, коли треба
  запустити [...] більше, ніж два»). A new session always needs his yes, with its model, reasoning and why the current session cannot do it.

## The doubled limits (Holiday 2026)

From 2026-12-21 to 2027-01-04 01:00 local time usage counts half toward the 5-hour and weekly limits, Max included (help center article 19096155, read
2026-12-29). The per cent Claude shows already holds it. DevKit's own shares («N% of the weekly limit» of a session or a task) do not: `weekly_limit()` of
`plugins/spend-kit/scripts/spend.py` keeps one size of the limit. Rough check in the store: about 6.8M units per 1% before, 10-12M after. The article was in
the collected list, but the benefit check never judged it: the known defect of `plans/limit-reset.md`, point 1.

## For the builder to decide

- What a session is told about the mode: short, from the script, no new rule text in the skills (his «не повинно нам роздуть правила»). The bans (letters, wakes, new
  sessions) are held by the hooks and scripts.
- In the saving mode a session that works alone is closed once it stands idle, never in the middle of its work.
- Both modes end by themselves at the weekly reset; the closed sessions come back then.
- The proof: after each switch and once a day, a check of the store that no turn ran without him; a turn that did is named to him.
