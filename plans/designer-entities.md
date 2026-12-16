# The designer knows the screen's entities: main part and supplement

Status: started 2026-12-16 by the Lead (owner's ask via «Discuss: Картка нового типу страви», Zhratva).

Owner's words (2026-12-16): «Дизайнер повинен чітко розуміти, з якими сутностями він працює. Тоді йому буде легко розділяти, наприклад, цю ж картку, бо тут буде йому зрозуміло, що є найважливіша частина – це стейтмент, а деталі – це просто додаток, який іноді може знадобитися. Отже, він просто буде в тій же картці, але окремо під секцією, або розділено, відділено хоч якось і сховано по дефолту.» and «Я хочу, щоб це більш комплексно було розглянуто лідом, і щоб це стосувалось абсолютно всіх можливих компонентів. Коротше, це не тільки до карток відноситься нещасних, а й до всього на світі.»

What happened (that session): on the mockup of the «Перевірки» card each item had a collapsed «Деталі» (quotes) under its explanation with no divider; web-kit:designer missed it in several runs; the owner asked for a line himself and called it a designer defect. Cause on the rules side (that session's view, check it): web-kit designer.md (point 2 «Obvious visual defects») looks for crowding, uneven gaps, heavy blocks, but has no step «define the screen's entities: what is main, what is a supplement» and from it «a supplement is set apart from the main part and collapsed by default»; its briefs also narrowed it to tones and buttons. Mockup: C:/Users/korov/MyRepositories/Zhratva docs/mockups/admin/src/ai-disputes-fact-card.json (branch c/dish-type-card).

Scope: every component, not only cards: every agent and skill that designs or reviews a screen (web-kit designer and design-screen, unity-kit counterparts if any, dev-kit show-idea and design standards) gets one shared rule (rules-kit:edit-rules: one home, pointers): first name the entities of the screen or component and rank them (main, secondary, supplement); a supplement is visually set apart from the main part (a section, a divider, a gap) and hidden by default when it is needed only sometimes; the review checks it.

Success criterion: the rule lives in one home with pointers in each design and review step; replaying the designer on the Zhratva card mockup flags the undivided «Деталі»; versions bumped with release marks; lint and tests green.
Spend: ~2% of the weekly limit, estimate; API: 0 USD

## Done (2026-12-16)

- Home: `plugins/dev-kit/slots.md`, section "Screen parts by rank". Pointers: web-kit `agents/designer.md` check 2a,
  `catalogue/README.md` (progressive disclosure), `skills/design-screen/stage1-mockup.md` step 3 and `SKILL.md`
  (folded-by-default no longer asked), unity-kit `skills/scene-sketch/SKILL.md`.
- Replay: the approved board with the divider removed by CSS, narrow brief "tones and buttons". First run passed it
  (took the fold line as separation); after the rule said a fold line alone is no mark, the second run failed the
  board on the undivided «Деталі».
- Rule reviewer: findings fixed (section moved after slot mechanics, scope narrowed to steps that judge a look,
  supplement stays inside its component, design-screen question reconciled).
- Tests: all green except test_watch_servers_heal under the parallel run; alone it passes (65 s).
