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

## Owner's words, 2026-12-30

- «Там бажано, щоб декілька варіантів завжди давалось для початкового макапа. А якщо вже просяться правки, то буде даватися тільки вже один варіант із
  найкращою правкою.» Settled: the first mockup always comes as several variants; a requested fix comes as one, the best.
- On a post about OpenUI (a library of 2100+ apps' screens): «було б круто юзати подібну тулу в дизайн, щоб це частина дизайнера була, щоб брало дизайни вже
  перевірені, надійні, або як мінімум навчити дизайнера на цих 1000 макапів.»

## Reference libraries, read on their own pages 2026-12-30

- OpenUI (openui.lol): agent connection `https://openui.lol/api/mcp`, OAuth sign-in with GitHub or Google. Its plans page gives the Free account 100 agent
  calls a day with all screens and flows (the post said a paid plan is needed); Plus $4.99 a month (half-price offer) gives 1,500. Quality not tried.
- Lazyweb: free account, 281k+ screens by its own count, iOS apps and marketing pages, no web-app flows yet; 2,000 calls a day.
- Mobbin: agent connection only from Pro, $10 a month billed yearly; 621,500+ screens by its own count; its terms ban caching and training on its material.

## Owner's words, 2026-12-30, on OpenUI and the flow

- On looking at similar pages in OpenUI before a new mockup, on its free account, with no bulk copying: «Оце як ти кажеш, хай воно так і працює, по ідеї.» Settled.
- «запусти саба, хай теж подумає, як це все організувати краще. Флоу цього дизайну і спілкування зі мною, щоб мені не висиралось купу сміття в
  переписці і купу скріншотів, щоб поступово все розроблялось.»

## Draft of the flow (the session's, not approved)

1. **Before drawing.** The designer finds in the talk and the data who opens the page, when, and the 3-5 things it must answer, in order. It asks him one
   question only when that cannot be found. It looks at a few similar pages in OpenUI, the gallery and the catalogue.
2. **First show.** 2-3 variants that differ in idea, on the same real data. One private page by link holds them all, with a switch; in the chat stands one
   picture (the advised variant), one line on what the page answers, its weak spot, and one question.
3. **One page at a time, from big to small:** the idea of the page, then its parts and words, then other states (empty, alarm, long data), then colours and sizes.
   A later step is not shown before the earlier one is agreed.
4. **A remark.** The designer looks for its cause; a remark on the idea gets a redrawn page, a small one gets the fix and the same flaw fixed elsewhere. The same
   link is updated; in the chat: one picture, one line. Several remarks in one message make one new picture.
5. **Silent work.** Drawing, checks and own fixes run in helpers and never reach the chat; a page the designer finds weak is redrawn first.
6. **The end.** His «так» fixes the page: file, purpose and decisions are saved, in the project's docs where there is a project.
