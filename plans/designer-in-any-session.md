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

- design-kit 0.1.0 is in main and on for every session on the PC (2026-12-30). «Discuss: Моніторинг Claude» and «Discuss: Меню на кілька днів» were asked for a full new round by it.
- Next: when he has seen their results, ask him whether the new way also replaces the mockups of web projects; fix what those rounds show.
- Approved 2026-12-30, built in «Discuss: Дизайнер для будь-якої сесії». OpenUI is connected for all sessions on the PC (user scope, his sign-in).

## Found at the start of the talk (2026-12-30)

- The pages were hand-written HTML photographed headless; about nine new looks in an evening. By the session's reading, 12 of his 17 remarks were things a
  designer should catch before the show.
- The web-kit designer was played by `dev-kit:reviewer` reading `designer.md`: it judged finished pictures only. Nobody drew from the page's purpose until
  the round after «Тобі це подобається?», which began from five questions of the person who opens the page and two different concepts.
- web-kit enabled everywhere would also start its headless browser server and load its web checks in every session.

## First proposal (replaced by «Owner's approval» below)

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

## Owner's approval: the flow (2026-12-30, «Так.»)

Shown to him as five points: 2-3 variants first, each its own picture, with advice which to take; then one picture per answer with all remarks
handled; one helper draws, another checks, none of it in the chat; his «так» twice, to the idea and to the finished page; on «накидай швидко» two
variants at once with no search for examples. The question he answered: empty and alarm states reach him only when they need his decision.

- **Who.** The session he talks with owns the page's idea and writes every message. One helper draws; another, fresh one judges and never judged its own
  drawing: first "does the page answer the person's questions?", then defects. The web-kit designer stays the judge; the drawer is a new role.
- **Before drawing.** Who opens the page, when, and the 3-5 things it must answer, found in the talk and the data; one question to him only when they cannot be
  found. A few similar pages in OpenUI, then the gallery and the catalogue.
- **First show.** 2-3 numbered variants that differ in idea, on the same real data, each its own picture readable on a phone (the main section when the whole page is
  not), then what the page answers, the advised variant with its weak spot, one question.
- **After it.** One picture per answer of his, with all his remarks handled and the same flaw fixed elsewhere; a remark on the idea gets a redrawn page. No question under a
  fix he asked for. Order from big to small is the designer's own: he agrees to the idea, then to the finished page. Other states (empty, alarm, long data) are
  checked silently and shown only when they need his decision.
- **Silent work.** At most two redraws before a show; what is still weak is named in the caption.
- **Quick request** («накидай швидко»): purpose from his words with the assumption in one line, two variants, one check, no library search.
- **Kept.** The earlier version of the page (for «поверни як було») and a short list of what is agreed. The end: his «так», and the page is saved with its purpose.
- **Not taken:** one link that holds all variants (how it opens on his phone is not tested, and it puts his data online); an approval at each of four stages.
- **To reconcile at the build:** designer.md (never suggests variants), design-screen SKILL.md (the session only recommends), the rule of 3 levels for a vague
  direction in docs/features/design-a-screen.md, the two messages per item of «Design:» sessions, low-fidelity mockups in stage1-mockup.md.

## How it is built (the session's decisions)

- A new small plugin `design-kit`, enabled for every session on the PC (user scope): a skill that starts on «намалюй / накидай макап / дизайн сторінки», a drawing
  helper and a judging helper, the page-to-pictures script. No browser server and no session-start text, so an ordinary session pays only for the descriptions.
- web-kit keeps its own mockups, the check of the built screen, its sandbox, gallery and catalogue; the new plugin reads the last two.
- When the plugin works, this session itself writes to the open sessions that design something now, to use the new way (owner, 2026-12-30: «краще сам напишеш тим
  сесіям, щоб вони вже юзали цей новий підхід, да і все. Щоб я не морочив голову.»; it replaces his ask for a prompt he would paste). The message names the
  skill file's path, so it works in a session started before the plugin was enabled.
- That message also asks those sessions to rethink their designs and do one full new round by the new way (owner, 2026-12-30: «попросиш ці сесії переосмислити, зав'язати нові
  дизайни, новий підхід, щоб ще раз ітерацію по дизайну, щоб вони зробили повну. Цікаво, що з цього.»).

## Settled after the section check (the session)

- OpenUI, two trials: pictures are large and clear; search by a description gives nothing; an exact product name, then its set of screens, works (4-5 calls a page), and
  finds were only partly fitting. So it is one source among others, never a condition; generic words only, never his data.
- A third trial by the makers' own hints: one or two title words with a platform work and found a close page (Gemini, Usage limits); long descriptions, which the makers advise, find nothing.
- A list of finds with no pictures saves calls (owner, 2026-12-30: «щоб зменшити кількість реквестів»): id, product, kind of page, what is good.
- A trial of the drawer and the judge on a weekly limit page: three variants in 4 minutes, the judge failed two and called the best one weak, with real contradictions found.
- Judge: a new helper of design-kit; web-kit's designer keeps built screens. The judge reports what each variant answers and its weak spot, the session picks.
- The second «так» is asked once, when no remark is open. Files of a page live in the user's .claude folder, design-kit/<page>; an agreed page is copied to its project.
- Lessons in the designer's own words from his choices go to design-kit/lessons.md there (private, not in the public repo), as the session told him.
- Web projects keep their present boards until he answers whether the new way replaces them; he is asked after he has seen a result.

## What the first rounds show (to land together in design-kit 0.1.1)

- «Меню на кілька днів»: after two redraws the judge still finds trifles (a button against the edge), and the limit leaves no step for them. Change: after the last redraw one
  short fix of trifles that touches no idea or layout, checked by the drawer on its own shot, with no new judge.
