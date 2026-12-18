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

Success criterion: a reader of the rules (a fresh helper given only them and the Zhratva case) names every step in order,
for Discuss to Design and back; the feature file says what the owner sees; the entry leaves IDEAS.md; lint and the
touched tests are green; dev-kit bumped once.
