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

## Open

- The thresholds as one number: percent left divided by days left. At most 3 a day: saving; at most 1 a day: super saving. All his examples fit
  (10/5, 10/4, 5/4, 8/3 give saving; 3/4, 4/5, 3/3 super).
- Do the modes switch on by themselves or on his yes; what a session shows about the mode; the proof that nothing automatic spends.
