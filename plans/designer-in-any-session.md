# A UI/UX designer that works in any session

The owner's request, passed by «Discuss: Моніторинг Claude» (project MyLife), 2026-12-30:

- «Блін, це печальна ситуація, бо часто треба щось, макап якийсь накидати, дизайн якоїсь сторінки зробити, і це не обов'язково має бути
  якийсь повноцінний проєкт. Відповідно, треба, щоб, скажи DevKit ліду, щоб подумав, як можна зробити generic дизайнера UI, UX.»
- Before it, on that session's mockups: «Тобі це подобається? Я хочу просто зрозуміти, якою логікою ти керуєшся, коли готуєш мені мокапи.
  Бо, втупу виконувати мої прохання, це, ти як модель, 3-річної давнини, тупа як пробка.»
- Earlier that day: «До речі, тут зараз ще з'явиться дизайнер із DevKit плагіна. Було б непогано, щоб він проглядав, давав свої поради. Бо мені
  ліньки кожен цей мінорну проблему, таку очевидну, обсасувати разом з тобою.»

It is a request to think, not an approved design.

## What went wrong in that talk (that session's own words, shortened)

- The mockup grew from his remarks, fixed one by one; nobody asked what the page must answer for the person who opens it.
- The check looked for defects (cut text, tone, captions) and said "done", while the page stayed a weak table.
- The session advised him a page it did not like itself, and had no opinion of its own on it.

## Facts (the Lead, 2026-12-30)

- The designer, the fresh user and the skill `design-screen` live in web-kit, enabled per project; MyLife has only dev-kit.
- `web-kit:designer` only judges ready pictures against a project's standard, feature file and mockup: it finds defects and never picks a
  winner or proposes a page of its own. So making it available everywhere alone would not cure the second and third points above.
- `design-screen` leans on a project: a mockups folder, a standard, a sandbox, a feature file. A page outside a project has none of them.

## Status

- 2026-12-30: the talk «Discuss: Дизайнер для будь-якої сесії» is open (owner: «Друге так»).
