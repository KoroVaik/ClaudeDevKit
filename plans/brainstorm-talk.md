# Talk: rethink dev-kit:brainstorm

Status: agreed 2026-12-07 («Discuss: Переосмислити брейншторм»): the owner said «Так» to the short plan; ready for a Manager to build.

Owner's words (2026-12-06, passed by «Discuss: Відгуки в застосунку» of Zhratva): «Передай DevKit ліду, що треба переосмислити ідею брейнсторму, бо щось вона дуже обмежує все.»
Context: in a design talk the owner asked whether `dev-kit:brainstorm` is used; the answer was «ні: брейншторм кладе ідеї в беклог нічого не вирішуючи, а тут погоджуємо один дизайн (discovery-round + web-kit:design-screen)». Owner: «брейншторм - це і є накидування ідей, і мокапи теж; дивно, що це не кавериться брейнштормом», «це ж основи, треба брейнстормити, як вона працюватиме».

Read: plugins/dev-kit/skills/brainstorm/SKILL.md, plugins/dev-kit/skills/discovery-round/SKILL.md, plugins/web-kit/skills/design-screen/SKILL.md, the show-idea slot (plugins/*/slots.md).

## Owner's approval

Agreed in the talk on 2026-12-07 (owner's words in quotes). Builders follow these points; how to wire them into the skills is the builder's call.

### Brainstorm is a conversation mode, used anywhere

- Brainstorm is a way of talking, not a file and not a separate step at the end. It starts in any session (a «Discuss:» talk, a new feature, a bug fix, any other task) whenever a new idea comes up or a non-trivial solution must be found. Owner: «Брейншторм має бути частиною любого розгляду ідеї, де б це не було... якщо це якась нова ідея, або треба знайти вирішення, якесь нетривіальне, має підхоплюватися брейншторм флоу... гнучка, дженерик штука.»
- It does not start for a trivial point with one obvious answer (a ping-pong there only slows the talk).
- The flow: the agent offers ideas one at a time, with mockups for anything visual (the show-idea slot), and the owner keeps, kills or twists them. Owner: «агент має мені подавати ідеї, а я їх відкидати або казати, що не нравиться». Mockups are part of brainstorm. Owner: «брейншторм - це і є накидування ідей, і мокапи теж».
- When the owner picks an idea, the same session records it as a decision at once: a product rule (and an approved mockup) in the feature file, or a task in «Беклог». No second talk to turn it into a decision. Ideas the owner kept but did not pick go to «Ідеї».
- Today's ban "write nothing but backlog entries, never decisions" (`brainstorm/SKILL.md`) is removed; the overlap with `dev-kit:discovery-round` (meaning) and the show-idea slot (look) is resolved by the builder so that one talk can go from ideas to an approved rule or mockup.

### Files on the path from idea to feature

In chat, files and conversation modes are never mixed in one list (owner, 2026-12-07: «не плутай мені файли і спосіб розмови»).

- «Ідеї» - raw ideas the owner has not agreed. Today's `BACKLOG.md` is renamed to it in every dev-kit project, since the docs standard sets one layout for all (owner: «Так»). In the plugin repo, change requests from agents of other projects go here too. An idea leaves «Ідеї» as today: when the owner agrees it (it becomes a task in «Беклог», a feature rule or a plan) or drops it; a plugin change request still needs the owner's yes after the Lead's verdict.
- «Беклог» - a new single queue of agreed tasks and defects, taken in order. The "Open" sections of feature and tech files move into it (agreed work not started and defects), in every project that uses dev-kit. Owner: «беклог — це фактично вже набір готових задач, готових ідей обдуманих, і з них по черзі вони беруться і перетворюються в фічі».
- Order in «Беклог»: the Lead sets and keeps it itself, as it picks the next work today; the owner does not maintain it. Owner: «Я ніколи й не лізв в беклог. До цього якось лід сам там все організовував.»
- A defect stays a fact, as today: an agent that finds one adds it to «Беклог» with no owner yes; an agreed task needs the owner's yes.
- Current goal: the product overview (`docs/product.md`) gets a line «Поточна ціль» - one concrete goal the project heads for now, set by the owner. The Lead orders «Беклог» by it: tasks that lead to the goal go first. When the goal is reached, or the line is empty, the Lead itself asks the owner for one. Owner: «в проєкті або хоча б на рівні епіка має бути конкретна ціль, до якої ми йдемо. І дивлячись на це, лід зможе легко організовувати пріоритетні задачі», «Нехай лід сам перепитує про ціль, коли попередня була завершена.»
- Plan - agreed work in flight and its steps; deleted when done (unchanged).
- Feature file - only the rules of how the feature works and its approved mockup (no "Open" section any more).
- Progress file - what is done, in flight, stuck, and the open questions to the owner (unchanged).
- Size: medium; the move of "Open" items touches every dev-kit project and the docs check tool that reads them.

Success: the owner approves what brainstorm covers (ideas, mockups, how a feature works) and the path of files from idea to feature.
