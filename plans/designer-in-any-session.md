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

- Waits for the owner's yes to a talk «Discuss: Дизайнер для будь-якої сесії».

## Found at the start of the talk (2026-12-30)

- The pages were hand-written HTML photographed headless; about nine new looks in an evening. By the session's reading, 12 of his 17 remarks were things a
  designer should catch before the show.
- The web-kit designer was played by `dev-kit:reviewer` reading `designer.md`: it judged finished pictures only. Nobody drew from the page's purpose until
  the round after «Тобі це подобається?», which began from five questions of the person who opens the page and two different concepts.
- web-kit enabled everywhere would also start its headless browser server and load its web checks in every session.

## Proposal (not approved)

- A designer that draws, not only judges: purpose and person first, real data, a few concepts of its own, its own choice, obvious flaws fixed before the show.
- A remark that hits the page's idea leads to a new page, not a patch.
- It needs no project: with a standard, feature file or sandbox it uses them, without them it takes real data and the shared gallery and catalogue.
- Where it lives (a small plugin on in every project, or another way) is the session's "how".
