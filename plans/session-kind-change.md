# A session changes its kind through a fresh session

Owner (2026-12-18, «Discuss: Виправлення перед пілотом» of Zhratva): «Давай попросим ліда, щоб подумав як додати
можливість перекваліфікувать сесію в іншу. Тобто цю сесію було б правельно переробить в Design. І тут все фіксить в
сендбоксі а не передавать це ліду щоб він плодив сесії».
His «Добре» (2026-12-18, the Lead's chat) to: «Змінювати вид сесії через новий чат, який сам підхоплює розмову? (ти
переходиш за посиланням, старий закривається)».

Build the proposal of [ideas-1218.md](ideas-1218.md), «Item 6»: on the owner's word the session saves a handoff and asks
its Lead; the Lead starts the new kind in the folder that kind needs, with `load <file>`, registers it with
`--predecessor` and closes the old one after «picked up». Rule text in `discuss.md`, `design.md` and, where it fits,
`interaction.md` of `plugins/dev-kit/skills/project-lead/` (one home, the others point to it); no new command.
Also: the Lead picks «Design:» at the start when the owner's ask is fixing front-end things live and the project has a sandbox.

Added by the Lead, 2026-12-18 (the owner approved the entry the same day; IDEAS.md at commit dc39b8d5): a «Design:»
session's short chat form, two messages per item, «**Беру айтем:** <що>. <що зроблю>» and «**Пофіксив:** <що змінилось>,
бо <чому>», each with a shot; helpers launched together, once after the fix, with no launch or status line. Owner: «Тут
купа лишнього тексту»; «пишеш там, типу, беру роботу айтем такий-то, фікситиму це і скріншот. Далі пишеш, пофіксив ось
це, тому що то-то»; «подумай, як їх краще організувати, щоб воно не заважало»; «Не просто беру, а беру айтем». Cheapest
test: the next «Design:» session handles two items; count its messages per item (two, both with a shot) and helper lines
(none).

Success criterion: a reader of the rules (a fresh helper given only them and the Zhratva case) names every step in order,
for Discuss to Design and back; the feature file says what the owner sees; the entry leaves IDEAS.md; lint and the
touched tests are green; dev-kit bumped once.

## State

Built 2026-12-18. A fresh reader given only the rules named every step in order, both ways; the rule review's two findings
are fixed. Not tested live: a real change of kind and the first «Design:» session in the new form.
Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
